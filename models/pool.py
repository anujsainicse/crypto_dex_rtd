"""
Pool data models for DEX Price Fetcher
"""

from typing import NamedTuple, List, Optional
from dataclasses import dataclass
import logging
from pathlib import Path
from utils.validators import validate_pool_config, sanitize_pool_name

logger = logging.getLogger(__name__)

class PoolConfig(NamedTuple):
    """Configuration for a single pool"""
    dex_type: str
    address: str
    name: str
    quantity: float

@dataclass
class PoolData:
    """Processed pool data with prices"""
    address: str
    pool_name: str
    dex_type: str
    token0: str
    token1: str
    altcoin_quantity: float
    buy_weth: float
    sell_weth: float
    mid_weth: float
    spread: float
    tvl: float

class PoolConfigReader:
    """Reader for pool configuration files"""
    
    @staticmethod
    def read_pool_addresses(file_path: str = "pooladdress.txt") -> List[PoolConfig]:
        """
        Read pool addresses from configuration file
        
        Args:
            file_path: Path to configuration file
            
        Returns:
            List of PoolConfig objects
        """
        pools = []
        
        if not Path(file_path).exists():
            logger.warning(f"Pool configuration file {file_path} not found")
            return pools
        
        try:
            with open(file_path, 'r') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    
                    # Skip empty lines and comments
                    if not line or line.startswith('#'):
                        continue
                    
                    # Parse format: dex_type:pool_address:pool_name:quantity
                    parts = line.split(':')
                    if len(parts) < 2:
                        logger.warning(f"Invalid format on line {line_num}: {line}")
                        continue
                    
                    dex_type = parts[0].strip()
                    address = parts[1].strip().lower()  # Always lowercase addresses
                    name = sanitize_pool_name(parts[2].strip()) if len(parts) > 2 else f"{dex_type}-{address[:8]}"
                    
                    try:
                        quantity = float(parts[3].strip()) if len(parts) > 3 else 1.0
                    except ValueError:
                        logger.warning(f"Invalid quantity on line {line_num}, using default 1.0")
                        quantity = 1.0
                    
                    # Validate configuration
                    is_valid, error_msg = validate_pool_config(dex_type, address, name, quantity)
                    if not is_valid:
                        logger.warning(f"Line {line_num}: {error_msg}")
                        continue
                    
                    pools.append(PoolConfig(dex_type, address, name, quantity))
            
            logger.info(f"Loaded {len(pools)} valid pool configurations")
            
        except Exception as e:
            logger.error(f"Error reading pool configuration: {e}")
        
        return pools
    
    @staticmethod
    def group_pools_by_dex(pools: List[PoolConfig]) -> dict:
        """
        Group pools by DEX type
        
        Args:
            pools: List of pool configurations
            
        Returns:
            Dict with DEX types as keys and lists of pools as values
        """
        pools_by_dex = {}
        for pool in pools:
            if pool.dex_type not in pools_by_dex:
                pools_by_dex[pool.dex_type] = []
            pools_by_dex[pool.dex_type].append(pool)
        
        return pools_by_dex