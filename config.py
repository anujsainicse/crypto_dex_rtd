"""
Configuration module for DEX Price Fetcher
Handles environment variables and application settings
"""

import os
from typing import List, Optional
from pathlib import Path
from dotenv import load_dotenv
import logging

# Load environment variables
env_path = Path('.') / '.env'
load_dotenv(dotenv_path=env_path)

# Logging Configuration
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# API Keys and Secrets
GRAPH_API_KEY = os.getenv('GRAPH_API_KEY')
if not GRAPH_API_KEY:
    logger.warning("GRAPH_API_KEY not found in environment variables. Using demo key (not for production!)")
    GRAPH_API_KEY = "demo_key_replace_with_real_key"

# Server Configuration
HOST = os.getenv('HOST', '0.0.0.0')
PORT = int(os.getenv('PORT', 8000))
ENVIRONMENT = os.getenv('ENVIRONMENT', 'development')
IS_PRODUCTION = ENVIRONMENT == 'production'

# CORS Configuration
ALLOWED_ORIGINS_STR = os.getenv('ALLOWED_ORIGINS', 'http://localhost:5173,http://localhost:3000')
ALLOWED_ORIGINS = [origin.strip() for origin in ALLOWED_ORIGINS_STR.split(',')]

# In production, don't allow wildcard origins
if IS_PRODUCTION and '*' in ALLOWED_ORIGINS:
    raise ValueError("Wildcard origins not allowed in production")

# Cache Configuration
CACHE_TTL_SECONDS = int(os.getenv('CACHE_TTL_SECONDS', 10))  # Reduced from 30s to 10s for fresher prices
ETH_PRICE_CACHE_TTL = int(os.getenv('ETH_PRICE_CACHE_TTL', 60))
USE_CACHE = os.getenv('USE_CACHE', 'true').lower() == 'true'

# Rate Limiting
RATE_LIMIT_PER_MINUTE = int(os.getenv('RATE_LIMIT_PER_MINUTE', 60))

# The Graph Endpoints
SUBGRAPH_ENDPOINTS = {
    "sushiswap_v2": f"https://gateway.thegraph.com/api/{GRAPH_API_KEY}/subgraphs/id/6NUtT5mGjZ1tSshKLf5Q3uEEJtjBZJo1TpL5MXsUBqrT",
    "sushiswap_v3": f"https://gateway.thegraph.com/api/{GRAPH_API_KEY}/subgraphs/id/5nnoU1nUFeWqtXgbpC54L9PWdpgo7Y9HYinR3uTMsfzs",
    "uniswap_v3": f"https://gateway.thegraph.com/api/{GRAPH_API_KEY}/subgraphs/id/5zvR82QoaXYFyDEKLZ9t6v9adgnptxYpKpSbxtgVENFV",
    "uniswap_v2": f"https://gateway.thegraph.com/api/{GRAPH_API_KEY}/subgraphs/id/EYCKATKGBKLWvSfwvBjzfCBmGwYNdVkduYXVivCsLRFu"
}

# Known Token Addresses (checksummed)
WETH_ADDRESS = "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"
USDT_ADDRESS = "0xdac17f958d2ee523a2206206994597c13d831ec7"
USDC_ADDRESS = "0xa0b86991e0c5ca4f4d8313dd2d831ec7fa3e7"

# Fallback Configuration
FALLBACK_ETH_PRICE = float(os.getenv('FALLBACK_ETH_PRICE', 3765.0))

# Request Timeouts
GRAPH_TIMEOUT = 15.0
COINGECKO_TIMEOUT = 5.0

# DEX Spread Configuration (in decimal, not percentage)
# These represent the actual trading fees on each DEX
DEX_SPREADS = {
    "uniswap_v3": 0.0005,      # 0.05% - most common V3 fee tier
    "sushiswap_v3": 0.0005,     # 0.05% - most common V3 fee tier
    "uniswap_v2": 0.003,       # 0.3% - fixed V2 fee
    "sushiswap_v2": 0.003,     # 0.3% - fixed V2 fee
}

# Pool Configuration File
POOL_CONFIG_FILE = "pooladdress.txt"

# Validation Settings
MAX_POOL_ADDRESSES = 200  # Maximum number of pools to process
MIN_ALTCOIN_QUANTITY = 0.0001
MAX_ALTCOIN_QUANTITY = 1e12

# Security Settings
ENABLE_REQUEST_VALIDATION = True
ENABLE_ADDRESS_VALIDATION = True
MAX_REQUEST_SIZE = 1024 * 1024  # 1MB

def validate_config():
    """Validate configuration on startup"""
    errors = []
    
    if not GRAPH_API_KEY or GRAPH_API_KEY == "demo_key_replace_with_real_key":
        errors.append("Valid GRAPH_API_KEY required for production")
    
    if IS_PRODUCTION:
        if not ALLOWED_ORIGINS or '*' in ALLOWED_ORIGINS:
            errors.append("Specific ALLOWED_ORIGINS required for production")
        
        if LOG_LEVEL == 'DEBUG':
            logger.warning("DEBUG logging enabled in production")
    
    if errors and IS_PRODUCTION:
        raise ValueError(f"Configuration errors: {'; '.join(errors)}")
    
    logger.info(f"Configuration loaded for {ENVIRONMENT} environment")
    logger.info(f"CORS origins: {ALLOWED_ORIGINS}")
    logger.info(f"Cache TTL: {CACHE_TTL_SECONDS}s, ETH price TTL: {ETH_PRICE_CACHE_TTL}s")
    
    return True

# Validate configuration on import
if __name__ != "__main__":
    validate_config()