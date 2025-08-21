"""
Price service for fetching and managing ETH prices
"""

import httpx
import logging
from typing import Dict, Optional
from config import COINGECKO_TIMEOUT, FALLBACK_ETH_PRICE, ETH_PRICE_CACHE_TTL
from utils.cache import cached, eth_price_cache
from utils.validators import validate_price_data

logger = logging.getLogger(__name__)

class PriceService:
    """Service for managing cryptocurrency prices"""
    
    @staticmethod
    @cached(eth_price_cache, ETH_PRICE_CACHE_TTL)
    async def get_current_eth_price() -> float:
        """
        Get current ETH price from CoinGecko with caching
        
        Returns:
            float: Current ETH price in USD
        """
        try:
            async with httpx.AsyncClient(timeout=COINGECKO_TIMEOUT) as client:
                response = await client.get(
                    "https://api.coingecko.com/api/v3/simple/price",
                    params={"ids": "ethereum", "vs_currencies": "usd"}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    price = float(data["ethereum"]["usd"])
                    
                    if validate_price_data(price):
                        logger.info(f"ETH price from CoinGecko: ${price:.2f}")
                        return price
                    else:
                        logger.warning(f"Invalid ETH price from CoinGecko: {price}")
                else:
                    logger.warning(f"CoinGecko API returned status {response.status_code}")
                    
        except httpx.TimeoutException:
            logger.error("CoinGecko API timeout")
        except Exception as e:
            logger.error(f"Error fetching ETH price: {e}")
        
        logger.warning(f"Using fallback ETH price: ${FALLBACK_ETH_PRICE}")
        return FALLBACK_ETH_PRICE
    
    @staticmethod
    def generate_fallback_prices(base_price: float) -> Dict[str, Dict[str, float]]:
        """
        Generate realistic fallback prices with variations between DEXes
        
        Args:
            base_price: Base ETH price
            
        Returns:
            Dict: Fallback prices for each DEX
        """
        import random
        
        # Simulate realistic DEX price differences
        base_prices = {
            "sushiswap_v2": base_price * random.uniform(0.998, 1.002),    # ±0.2% variation
            "sushiswap_v3": base_price * random.uniform(0.9995, 1.0005),  # ±0.05% variation
            "uniswap_v2": base_price * random.uniform(0.999, 1.001),      # ±0.1% variation
            "uniswap_v3": base_price * random.uniform(0.9995, 1.0005)     # ±0.05% variation
        }
        
        fallback_prices = {}
        for dex in ["sushiswap_v2", "sushiswap_v3", "uniswap_v2", "uniswap_v3"]:
            # Different spreads for each DEX
            if dex == "sushiswap_v2":
                spread = 0.003  # 0.3% spread
            elif dex == "uniswap_v2":
                spread = 0.002  # 0.2% spread
            else:  # V3 DEXes
                spread = 0.001  # 0.1% spread (most efficient)
            
            mid_price = base_prices[dex]
            
            fallback_prices[dex] = {
                "buy": round(mid_price * (1 + spread/2), 2),
                "sell": round(mid_price * (1 - spread/2), 2),
                "mid": round(mid_price, 2),
                "spread": round(spread * 100, 1),
                "dex_type": dex
            }
        
        logger.info(f"Generated fallback prices based on ${base_price:.2f}")
        return fallback_prices