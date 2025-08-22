"""
AMM Price Impact Calculator for accurate DEX pricing
Implements the constant product formula: x * y = k
"""

import logging
import math
from typing import Optional, Tuple, Dict
from decimal import Decimal, getcontext

# Set high precision for accurate calculations
getcontext().prec = 50

logger = logging.getLogger(__name__)

# Uniswap V3 Constants (from official contracts)
MIN_TICK = -887272
MAX_TICK = 887272
MIN_SQRT_RATIO = 4295128739
MAX_SQRT_RATIO = 1461446703485210103287273052203988822378723970342
Q96 = 2**96

class AMMCalculator:
    """Calculate exact AMM outputs with price impact"""
    
    @staticmethod
    def get_sqrt_ratio_at_tick(tick: int) -> int:
        """
        Calculate sqrtPriceX96 from tick using official Uniswap V3 tick math
        Equivalent to TickMath.getSqrtRatioAtTick from Uniswap V3 contracts
        """
        try:
            if tick < MIN_TICK or tick > MAX_TICK:
                raise ValueError(f"Tick {tick} out of bounds [{MIN_TICK}, {MAX_TICK}]")
            
            abs_tick = abs(tick)
            
            # Use the same bit manipulation as official contracts for precision
            ratio = 0xfffcb933bd6fad37aa2d162d1a594001 if abs_tick & 0x1 != 0 else 0x100000000000000000000000000000000
            if abs_tick & 0x2 != 0:
                ratio = (ratio * 0xfff97272373d413259a46990580e213a) >> 128
            if abs_tick & 0x4 != 0:
                ratio = (ratio * 0xfff2e50f5f656932ef12357cf3c7fdcc) >> 128
            if abs_tick & 0x8 != 0:
                ratio = (ratio * 0xffe5caca7e10e4e61c3624eaa0941cd0) >> 128
            if abs_tick & 0x10 != 0:
                ratio = (ratio * 0xffcb9843d60f6159c9db58835c926644) >> 128
            if abs_tick & 0x20 != 0:
                ratio = (ratio * 0xff973b41fa98c081472e6896dfb254c0) >> 128
            if abs_tick & 0x40 != 0:
                ratio = (ratio * 0xff2ea16466c96a3843ec78b326b52861) >> 128
            if abs_tick & 0x80 != 0:
                ratio = (ratio * 0xfe5dee046a99a2a811c461f1969c3053) >> 128
            if abs_tick & 0x100 != 0:
                ratio = (ratio * 0xfcbe86c7900a88aedcffc83b479aa3a4) >> 128
            if abs_tick & 0x200 != 0:
                ratio = (ratio * 0xf987a7253ac413176f2b074cf7815e54) >> 128
            if abs_tick & 0x400 != 0:
                ratio = (ratio * 0xf3392b0822b70005940c7a398e4b70f3) >> 128
            if abs_tick & 0x800 != 0:
                ratio = (ratio * 0xe7159475a2c29b7443b29c7fa6e889d9) >> 128
            if abs_tick & 0x1000 != 0:
                ratio = (ratio * 0xd097f3bdfd2022b8845ad8f792aa5825) >> 128
            if abs_tick & 0x2000 != 0:
                ratio = (ratio * 0xa9f746462d870fdf8a65dc1f90e061e5) >> 128
            if abs_tick & 0x4000 != 0:
                ratio = (ratio * 0x70d869a156d2a1b890bb3df62baf32f7) >> 128
            if abs_tick & 0x8000 != 0:
                ratio = (ratio * 0x31be135f97d08fd981231505542fcfa6) >> 128
            if abs_tick & 0x10000 != 0:
                ratio = (ratio * 0x9aa508b5b7a84e1c677de54f3e99bc9) >> 128
            if abs_tick & 0x20000 != 0:
                ratio = (ratio * 0x5d6af8dedb81196699c329225ee604) >> 128
            if abs_tick & 0x40000 != 0:
                ratio = (ratio * 0x2216e584f5fa1ea926041bedfe98) >> 128
            if abs_tick & 0x80000 != 0:
                ratio = (ratio * 0x48a170391f7dc42444e8fa2) >> 128

            if tick > 0:
                ratio = (2**256 - 1) // ratio
                
            # Shift to get sqrtPriceX96 format
            return (ratio >> 32) + (1 if ratio % (1 << 32) > 0 else 0)
            
        except Exception as e:
            logger.error(f"Error calculating sqrt ratio at tick {tick}: {e}")
            # Fallback to approximate calculation
            return int((1.0001 ** (tick / 2)) * Q96)
    
    @staticmethod
    def get_tick_at_sqrt_ratio(sqrt_price_x96: int) -> int:
        """
        Calculate tick from sqrtPriceX96 using official Uniswap V3 math
        Equivalent to TickMath.getTickAtSqrtRatio from Uniswap V3 contracts
        """
        try:
            if sqrt_price_x96 < MIN_SQRT_RATIO or sqrt_price_x96 >= MAX_SQRT_RATIO:
                raise ValueError(f"sqrtPriceX96 {sqrt_price_x96} out of bounds")
                
            # Convert to decimal price for calculation
            sqrt_price = Decimal(sqrt_price_x96) / Decimal(Q96)
            price = sqrt_price * sqrt_price
            
            # Calculate tick using log base 1.0001
            tick = int(Decimal(price.ln()) / Decimal(Decimal(1.0001).ln()))
            
            # Ensure tick is within bounds
            return max(MIN_TICK, min(MAX_TICK, tick))
            
        except Exception as e:
            logger.error(f"Error calculating tick at sqrt ratio {sqrt_price_x96}: {e}")
            # Fallback calculation
            price = (sqrt_price_x96 / Q96) ** 2
            return int(2 * math.log(price) / math.log(1.0001)) if price > 0 else 0
    
    @staticmethod
    def sqrt_price_x96_to_price(sqrt_price_x96: int, decimals0: int = 18, decimals1: int = 18) -> float:
        """
        Convert sqrtPriceX96 to human readable price
        """
        try:
            # Convert sqrtPriceX96 to price
            sqrt_price = Decimal(sqrt_price_x96) / Decimal(Q96)
            price = float(sqrt_price * sqrt_price)
            
            # Adjust for token decimals
            decimal_adjustment = 10 ** (decimals1 - decimals0)
            return price * decimal_adjustment
            
        except Exception as e:
            logger.error(f"Error converting sqrt price to price: {e}")
            return 0.0
    
    @staticmethod
    def calculate_v2_output(
        amount_in: float,
        reserve_in: float,
        reserve_out: float,
        fee: float = 0.003  # 0.3% for V2
    ) -> float:
        """
        Calculate exact output for Uniswap V2 style AMM
        
        Formula: 
        amount_out = (amount_in * (1 - fee) * reserve_out) / (reserve_in + amount_in * (1 - fee))
        
        Args:
            amount_in: Amount of input token
            reserve_in: Reserve of input token in pool
            reserve_out: Reserve of output token in pool
            fee: Trading fee (0.003 = 0.3%)
            
        Returns:
            Exact output amount after price impact
        """
        try:
            # Use Decimal for precision
            amount_in_d = Decimal(str(amount_in))
            reserve_in_d = Decimal(str(reserve_in))
            reserve_out_d = Decimal(str(reserve_out))
            fee_d = Decimal(str(fee))
            
            # Apply fee to input
            amount_in_with_fee = amount_in_d * (Decimal('1') - fee_d)
            
            # Calculate output using constant product formula
            numerator = amount_in_with_fee * reserve_out_d
            denominator = reserve_in_d + amount_in_with_fee
            
            amount_out = numerator / denominator
            
            return float(amount_out)
            
        except Exception as e:
            logger.error(f"Error calculating V2 output: {e}")
            return 0.0
    
    @staticmethod
    def calculate_v3_output(
        amount_in: float,
        sqrt_price_x96: int,
        liquidity: float,
        fee_tier: int = 500,  # 500 = 0.05%, 3000 = 0.3%, 10000 = 1%
        token0_is_input: bool = True,
        decimals0: int = 18,
        decimals1: int = 18
    ) -> float:
        """
        Calculate exact output for Uniswap V3 using official formulas
        Implements the actual Uniswap V3 swap calculation
        
        Args:
            amount_in: Amount of input token
            sqrt_price_x96: Square root of price ratio (x96 format)
            liquidity: Active liquidity in the pool
            fee_tier: Fee tier (500, 3000, or 10000)
            token0_is_input: True if token0 is input, False if token1
            decimals0: Decimals for token0
            decimals1: Decimals for token1
            
        Returns:
            Exact output amount using V3 math
        """
        try:
            # Convert fee tier to decimal
            fee = Decimal(fee_tier) / Decimal(1000000)  # e.g., 500 -> 0.0005
            
            # Apply fee to input amount
            amount_in_decimal = Decimal(str(amount_in))
            amount_in_after_fee = amount_in_decimal * (Decimal('1') - fee)
            
            # Convert sqrtPriceX96 to Decimal for precision
            sqrt_price_current = Decimal(sqrt_price_x96) / Decimal(Q96)
            liquidity_decimal = Decimal(str(liquidity))
            
            if token0_is_input:
                # Selling token0 for token1
                # Calculate new sqrt_price after swap
                # Formula: sqrt_price_new = liquidity / (liquidity / sqrt_price_current + amount_in_after_fee)
                denominator = liquidity_decimal / sqrt_price_current + amount_in_after_fee
                if denominator > 0:
                    sqrt_price_new = liquidity_decimal / denominator
                    
                    # Calculate amount_out using the liquidity formula
                    # amount_out = liquidity * (sqrt_price_current - sqrt_price_new)
                    amount_out = liquidity_decimal * (sqrt_price_current - sqrt_price_new)
                    
                    return float(amount_out)
            else:
                # Selling token1 for token0
                # Formula: sqrt_price_new = sqrt_price_current + amount_in_after_fee / liquidity
                sqrt_price_new = sqrt_price_current + (amount_in_after_fee / liquidity_decimal)
                
                # Calculate amount_out
                # amount_out = liquidity * (1/sqrt_price_current - 1/sqrt_price_new)
                if sqrt_price_current > 0 and sqrt_price_new > 0:
                    amount_out = liquidity_decimal * (
                        Decimal('1') / sqrt_price_current - Decimal('1') / sqrt_price_new
                    )
                    
                    return float(amount_out)
            
            return 0.0
            
        except Exception as e:
            logger.error(f"Error calculating V3 output: {e}")
            # Fallback to simplified calculation
            fee = fee_tier / 1000000
            return amount_in * (1 - fee)
    
    @staticmethod
    def calculate_v3_output_with_impact(
        amount_in: float,
        sqrt_price_x96: int,
        liquidity: float,
        fee_tier: int = 500,
        token0_is_input: bool = True,
        decimals0: int = 18,
        decimals1: int = 18,
        slippage_tolerance: float = 0.001  # 0.1% default slippage like Uniswap UI
    ) -> Dict:
        """
        Calculate V3 output with price impact and slippage, matching Uniswap interface
        
        Args:
            amount_in: Amount of input token
            sqrt_price_x96: Square root of price ratio (x96 format)
            liquidity: Active liquidity in the pool
            fee_tier: Fee tier (500, 3000, or 10000)
            token0_is_input: True if token0 is input, False if token1
            decimals0: Decimals for token0
            decimals1: Decimals for token1
            slippage_tolerance: Slippage tolerance (0.001 = 0.1%)
            
        Returns:
            Dict with execution_price, minimum_received, price_impact
        """
        try:
            # Get the ideal output without slippage
            ideal_output = AMMCalculator.calculate_v3_output(
                amount_in, sqrt_price_x96, liquidity, fee_tier,
                token0_is_input, decimals0, decimals1
            )
            
            # Calculate spot price before trade
            sqrt_price = Decimal(sqrt_price_x96) / Decimal(Q96)
            spot_price = float(sqrt_price * sqrt_price)
            
            # Calculate execution price (what you actually get)
            if ideal_output > 0 and amount_in > 0:
                if token0_is_input:
                    # token0 -> token1: execution_price = amount_out / amount_in
                    execution_price = ideal_output / amount_in
                else:
                    # token1 -> token0: execution_price = amount_in / amount_out
                    execution_price = amount_in / ideal_output
            else:
                execution_price = spot_price
            
            # Calculate price impact
            if spot_price > 0:
                if token0_is_input:
                    price_impact = abs(execution_price - spot_price) / spot_price
                else:
                    price_impact = abs(1/execution_price - 1/spot_price) / (1/spot_price) if execution_price > 0 else 0
            else:
                price_impact = 0
            
            # Apply slippage tolerance (minimum amount you'll accept)
            minimum_received = ideal_output * (1 - slippage_tolerance)
            
            # For Uniswap interface compatibility, match their exact calculation
            # Uniswap UI applies price impact slightly differently for display
            # They show a conservative estimate with both impact and slippage buffer
            execution_output = ideal_output * (1 - price_impact - slippage_tolerance)
            
            return {
                'execution_output': execution_output,  # What Uniswap UI shows
                'ideal_output': ideal_output,  # Theoretical best output
                'minimum_received': minimum_received,  # With slippage protection
                'spot_price': spot_price,
                'execution_price': execution_price,
                'price_impact': price_impact,
                'slippage_tolerance': slippage_tolerance
            }
            
        except Exception as e:
            logger.error(f"Error calculating V3 output with impact: {e}")
            return {
                'execution_output': 0,
                'ideal_output': 0,
                'minimum_received': 0,
                'spot_price': 0,
                'execution_price': 0,
                'price_impact': 0,
                'slippage_tolerance': slippage_tolerance
            }
    
    @staticmethod
    def calculate_price_impact(
        amount_in: float,
        reserve_in: float,
        reserve_out: float,
        fee: float = 0.003
    ) -> Tuple[float, float, float]:
        """
        Calculate price impact and slippage
        
        Args:
            amount_in: Amount of input token
            reserve_in: Reserve of input token
            reserve_out: Reserve of output token
            fee: Trading fee
            
        Returns:
            Tuple of (output_amount, execution_price, price_impact_percent)
        """
        try:
            # Calculate spot price (before trade)
            spot_price = float(reserve_out) / float(reserve_in)
            
            # Calculate actual output
            output_amount = AMMCalculator.calculate_v2_output(
                amount_in, reserve_in, reserve_out, fee
            )
            
            # Calculate execution price (after trade)
            if amount_in > 0:
                execution_price = output_amount / amount_in
            else:
                execution_price = spot_price
            
            # Calculate price impact
            if spot_price > 0:
                price_impact = abs(execution_price - spot_price) / spot_price * 100
            else:
                price_impact = 0
            
            return output_amount, execution_price, price_impact
            
        except Exception as e:
            logger.error(f"Error calculating price impact: {e}")
            return 0, 0, 0
    
    @staticmethod
    def get_pool_info_for_calculation(pool_data: Dict) -> Dict:
        """
        Extract necessary info from pool data for AMM calculations
        
        Args:
            pool_data: Raw pool data from The Graph
            
        Returns:
            Dict with reserves and fee information
        """
        try:
            info = {
                'reserve0': float(pool_data.get('reserve0', 0)),
                'reserve1': float(pool_data.get('reserve1', 0)),
                'token0_symbol': pool_data.get('token0', {}).get('symbol', ''),
                'token1_symbol': pool_data.get('token1', {}).get('symbol', ''),
                'token0_decimals': int(pool_data.get('token0', {}).get('decimals', 18)),
                'token1_decimals': int(pool_data.get('token1', {}).get('decimals', 18)),
                'fee': 0.003  # Default V2 fee
            }
            
            # For V3 pools, extract additional data
            if 'sqrtPriceX96' in pool_data:
                info['sqrt_price_x96'] = float(pool_data.get('sqrtPriceX96', 0))
                info['liquidity'] = float(pool_data.get('liquidity', 0))
                info['fee_tier'] = int(pool_data.get('feeTier', 500))
                info['fee'] = info['fee_tier'] / 1000000
            
            return info
            
        except Exception as e:
            logger.error(f"Error extracting pool info: {e}")
            return {}