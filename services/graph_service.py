"""
The Graph Protocol service for fetching DEX data
"""

import httpx
import asyncio
from typing import Dict, Any, Optional, List, Tuple
import logging
from config import (
    SUBGRAPH_ENDPOINTS, 
    GRAPH_TIMEOUT,
    WETH_ADDRESS,
    USDT_ADDRESS,
    USDC_ADDRESS,
    DEX_SPREADS
)
from utils.validators import validate_graphql_response, validate_price_data
from utils.cache import cached, pool_cache
from config import CACHE_TTL_SECONDS
from models.pool import PoolConfig
from services.amm_calculator import AMMCalculator

logger = logging.getLogger(__name__)

class GraphService:
    """Service for interacting with The Graph Protocol"""
    
    def __init__(self):
        self.endpoints = SUBGRAPH_ENDPOINTS
        self.client = None
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.client = httpx.AsyncClient(timeout=GRAPH_TIMEOUT)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.client:
            await self.client.aclose()
    
    def create_pool_query(self, pool_addresses: List[str], dex_type: str) -> str:
        """
        Create GraphQL query for specific pool addresses
        
        Args:
            pool_addresses: List of pool addresses
            dex_type: Type of DEX
            
        Returns:
            str: GraphQL query
        """
        # Convert addresses to lowercase for query
        formatted_addresses = [f'"{addr.lower()}"' for addr in pool_addresses]
        address_list = ', '.join(formatted_addresses)
        
        if dex_type in ["uniswap_v3", "sushiswap_v3"]:
            # V3 pools with official Uniswap fields for accurate calculations
            return f"""
            {{
              _meta {{
                block {{
                  number
                  timestamp
                }}
              }}
              pools(where: {{id_in: [{address_list}]}}) {{
                id
                token0Price
                token1Price
                sqrtPrice
                liquidity
                tick
                feeTier
                token0 {{
                  id
                  symbol
                  decimals
                }}
                token1 {{
                  id
                  symbol
                  decimals
                }}
                totalValueLockedUSD
              }}
            }}
            """
        else:  # V2 pairs - include reserves for accurate calculations
            return f"""
            {{
              _meta {{
                block {{
                  number
                  timestamp
                }}
              }}
              pairs(where: {{id_in: [{address_list}]}}) {{
                id
                token0Price
                token1Price
                reserve0
                reserve1
                token0 {{
                  id
                  symbol
                  decimals
                }}
                token1 {{
                  id
                  symbol
                  decimals
                }}
                reserveUSD
              }}
            }}
            """
    
    # Removed @cached decorator for real-time prices
    async def fetch_pool_data(
        self, 
        dex_type: str, 
        pool_configs: List[PoolConfig],
        current_eth_price: Optional[float] = None
    ) -> Optional[Tuple[Dict, Dict]]:
        """
        Fetch pool data from The Graph subgraph
        
        Args:
            dex_type: Type of DEX
            pool_configs: List of pool configurations
            current_eth_price: Current ETH price for calculations
            
        Returns:
            Tuple of (pool_data, block_info) or None
        """
        endpoint = self.endpoints.get(dex_type)
        if not endpoint:
            logger.error(f"No endpoint configured for {dex_type}")
            return None
        
        addresses = [pool.address for pool in pool_configs]
        query = self.create_pool_query(addresses, dex_type)
        
        try:
            if not self.client:
                async with httpx.AsyncClient(timeout=GRAPH_TIMEOUT) as client:
                    response = await client.post(
                        endpoint,
                        json={"query": query}
                    )
            else:
                response = await self.client.post(
                    endpoint,
                    json={"query": query}
                )
            
            response.raise_for_status()
            data = response.json()
            
            if not validate_graphql_response(data):
                logger.error(f"Invalid GraphQL response from {dex_type}")
                return None
            
            # Extract block information
            block_info = self._extract_block_info(data)
            
            # Process pool data
            pool_data = self._process_pool_data(
                data["data"],
                dex_type,
                pool_configs,
                current_eth_price
            )
            
            if pool_data:
                logger.info(f"Fetched {len(pool_data)} pools from {dex_type}")
                return (pool_data, block_info)
            
            return None
            
        except httpx.TimeoutException:
            logger.error(f"Timeout fetching from {dex_type}")
            return None
        except Exception as e:
            logger.error(f"Error fetching from {dex_type}: {e}")
            return None
    
    def _extract_block_info(self, data: Dict) -> Optional[Dict]:
        """Extract block information from GraphQL response"""
        try:
            if "_meta" in data["data"] and "block" in data["data"]["_meta"]:
                block_meta = data["data"]["_meta"]["block"]
                return {
                    "number": int(block_meta["number"]),
                    "timestamp": int(block_meta["timestamp"])
                }
        except (KeyError, ValueError) as e:
            logger.warning(f"Failed to extract block info: {e}")
        
        return None
    
    def _process_pool_data(
        self,
        data: Dict,
        dex_type: str,
        pool_configs: List[PoolConfig],
        current_eth_price: Optional[float]
    ) -> Dict:
        """Process pool/pair data from GraphQL response"""
        pool_data = {}
        
        # Get the appropriate data key (pools or pairs)
        data_key = "pools" if dex_type in ["uniswap_v3", "sushiswap_v3"] else "pairs"
        items = data.get(data_key, [])
        
        for item in items:
            item_id = item["id"].lower()
            
            # Find matching pool config
            pool_config = next((p for p in pool_configs if p.address == item_id), None)
            if not pool_config:
                continue
            
            # Calculate WETH amount with AMM formula
            weth_amount = self._calculate_weth_amount(item, pool_config.quantity, dex_type)
            if not weth_amount or not validate_price_data(weth_amount):
                logger.warning(f"Invalid price data for pool {item_id}")
                continue
            
            # Get spread for this DEX type
            spread = DEX_SPREADS.get(dex_type, 0.002)
            
            # Calculate buy/sell amounts with spread
            buy_weth = weth_amount * (1 - spread/2)   # Less WETH when selling altcoins
            sell_weth = weth_amount * (1 + spread/2)  # More WETH when buying altcoins
            
            # Determine decimal places for display
            decimal_places = 8 if weth_amount < 1 else 6 if weth_amount < 10 else 4
            
            # Get TVL field name
            tvl_field = "totalValueLockedUSD" if dex_type in ["uniswap_v3", "sushiswap_v3"] else "reserveUSD"
            
            pool_data[item_id] = {
                "buy_weth": round(buy_weth, decimal_places),
                "sell_weth": round(sell_weth, decimal_places),
                "mid_weth": round(weth_amount, decimal_places),
                "altcoin_quantity": pool_config.quantity,
                "spread": round(spread * 100, 1),
                "dex_type": dex_type,
                "address": item_id,
                "pool_name": pool_config.name,
                "token0": item["token0"]["symbol"],
                "token1": item["token1"]["symbol"],
                "tvl": float(item.get(tvl_field, 0))
            }
        
        return pool_data
    
    def _calculate_weth_amount(self, pool_data: Dict, altcoin_quantity: float, dex_type: str = None) -> Optional[float]:
        """
        Calculate WETH amount for given altcoin quantity using AMM formula
        
        Args:
            pool_data: Pool/pair data from GraphQL
            altcoin_quantity: Amount of altcoin to exchange
            dex_type: Type of DEX for fee calculation
            
        Returns:
            WETH amount or None
        """
        try:
            token0_symbol = pool_data["token0"]["symbol"]
            token1_symbol = pool_data["token1"]["symbol"]
            
            # Check if we have reserves for accurate V2 calculation
            has_reserves = 'reserve0' in pool_data and 'reserve1' in pool_data
            
            # Determine which token is WETH and which is altcoin
            if token0_symbol in ["WETH", "ETH"]:
                # WETH is token0, altcoin is token1
                weth_is_token0 = True
                
                if has_reserves and dex_type in ["uniswap_v2", "sushiswap_v2"]:
                    # Use AMM formula for accurate calculation
                    reserve_altcoin = float(pool_data['reserve1'])
                    reserve_weth = float(pool_data['reserve0'])
                    
                    # Calculate exact output using AMM formula
                    calculator = AMMCalculator()
                    weth_output = calculator.calculate_v2_output(
                        amount_in=altcoin_quantity,
                        reserve_in=reserve_altcoin,
                        reserve_out=reserve_weth,
                        fee=0.003  # 0.3% for V2
                    )
                    return weth_output
                else:
                    # Fallback to price-based calculation
                    token0_price = float(pool_data.get("token0Price", 0))
                    if token0_price > 0:
                        return altcoin_quantity * token0_price
                        
            elif token1_symbol in ["WETH", "ETH"]:
                # WETH is token1, altcoin is token0
                weth_is_token0 = False
                
                if has_reserves and dex_type in ["uniswap_v2", "sushiswap_v2"]:
                    # Use AMM formula for accurate calculation
                    reserve_altcoin = float(pool_data['reserve0'])
                    reserve_weth = float(pool_data['reserve1'])
                    
                    # Calculate exact output using AMM formula
                    calculator = AMMCalculator()
                    weth_output = calculator.calculate_v2_output(
                        amount_in=altcoin_quantity,
                        reserve_in=reserve_altcoin,
                        reserve_out=reserve_weth,
                        fee=0.003  # 0.3% for V2
                    )
                    return weth_output
                else:
                    # Fallback to price-based calculation
                    token1_price = float(pool_data.get("token1Price", 0))
                    if token1_price > 0:
                        return altcoin_quantity * token1_price
            
            # Handle V3 pools with official Uniswap math including price impact
            if 'sqrtPrice' in pool_data and 'liquidity' in pool_data:
                sqrt_price = pool_data.get('sqrtPrice')
                liquidity = pool_data.get('liquidity')
                fee_tier = int(pool_data.get('feeTier', 500))
                decimals0 = int(pool_data.get('token0', {}).get('decimals', 18))
                decimals1 = int(pool_data.get('token1', {}).get('decimals', 18))
                
                if sqrt_price and liquidity and float(sqrt_price) > 0 and float(liquidity) > 0:
                    # Convert sqrt_price string to integer (it comes as string from GraphQL)
                    sqrt_price_x96 = int(float(sqrt_price))
                    
                    calculator = AMMCalculator()
                    
                    if token0_symbol in ["WETH", "ETH"]:
                        # Selling altcoin (token1) for WETH (token0)
                        result = calculator.calculate_v3_output_with_impact(
                            amount_in=altcoin_quantity,
                            sqrt_price_x96=sqrt_price_x96,
                            liquidity=float(liquidity),
                            fee_tier=fee_tier,
                            token0_is_input=False,  # token1 (altcoin) is input
                            decimals0=decimals0,
                            decimals1=decimals1,
                            slippage_tolerance=0.001  # 0.1% like Uniswap UI
                        )
                        # Return execution output which matches Uniswap UI
                        return result['execution_output']
                        
                    elif token1_symbol in ["WETH", "ETH"]:
                        # Selling altcoin (token0) for WETH (token1)
                        result = calculator.calculate_v3_output_with_impact(
                            amount_in=altcoin_quantity,
                            sqrt_price_x96=sqrt_price_x96,
                            liquidity=float(liquidity),
                            fee_tier=fee_tier,
                            token0_is_input=True,  # token0 (altcoin) is input
                            decimals0=decimals0,
                            decimals1=decimals1,
                            slippage_tolerance=0.001  # 0.1% like Uniswap UI
                        )
                        # Return execution output which matches Uniswap UI
                        return result['execution_output']
            
            # Fallback to price-based calculation if V3 data incomplete
            elif 'feeTier' in pool_data:
                fee_tier = int(pool_data.get('feeTier', 500))
                token0_price = float(pool_data.get("token0Price", 0))
                token1_price = float(pool_data.get("token1Price", 0))
                
                if token0_symbol in ["WETH", "ETH"] and token0_price > 0:
                    fee = fee_tier / 1000000
                    return altcoin_quantity * token0_price * (1 - fee)
                elif token1_symbol in ["WETH", "ETH"] and token1_price > 0:
                    fee = fee_tier / 1000000
                    return altcoin_quantity * token1_price * (1 - fee)
            
        except (KeyError, ValueError, ZeroDivisionError) as e:
            logger.warning(f"Error calculating WETH amount: {e}")
        
        return None
    
    async def fetch_all_pools(
        self,
        pools_by_dex: Dict[str, List[PoolConfig]],
        current_eth_price: Optional[float] = None
    ) -> Tuple[Dict, Dict]:
        """
        Fetch data for all pools across multiple DEXes
        
        Args:
            pools_by_dex: Pools grouped by DEX type
            current_eth_price: Current ETH price
            
        Returns:
            Tuple of (all_pool_data, block_numbers)
        """
        tasks = []
        dex_types = []
        
        async with self:
            for dex_type, pools in pools_by_dex.items():
                if dex_type in self.endpoints:
                    tasks.append(self.fetch_pool_data(dex_type, pools, current_eth_price))
                    dex_types.append(dex_type)
            
            # Execute all queries in parallel
            results = await asyncio.gather(*tasks, return_exceptions=True)
        
        all_pool_data = {}
        block_numbers = {}
        
        for i, result in enumerate(results):
            dex_type = dex_types[i]
            
            if isinstance(result, Exception):
                logger.error(f"Exception for {dex_type}: {result}")
                continue
            
            if result is None:
                continue
            
            pool_data, block_info = result
            
            # Store block information
            if block_info:
                block_numbers[dex_type] = block_info
            
            # Merge pool data
            all_pool_data.update(pool_data)
        
        return all_pool_data, block_numbers