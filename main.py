"""
DEX Price Fetcher API - Refactored with security and performance improvements
"""

from fastapi import FastAPI, HTTPException, Response, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import time
import logging
from typing import Dict, Any
from contextlib import asynccontextmanager

# Import configuration
from config import (
    HOST, PORT, ENVIRONMENT, IS_PRODUCTION,
    ALLOWED_ORIGINS, RATE_LIMIT_PER_MINUTE,
    validate_config
)

# Import services
from services.graph_service import GraphService
from services.price_service import PriceService

# Import models
from models.pool import PoolConfigReader

# Import utilities
from utils.cache import get_cache_info, pool_cache, eth_price_cache

# Setup logging
logger = logging.getLogger(__name__)

# Create rate limiter
limiter = Limiter(key_func=get_remote_address)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application lifecycle
    """
    # Startup
    logger.info(f"Starting DEX Price Fetcher in {ENVIRONMENT} mode")
    validate_config()
    
    # Periodic cache cleanup (every 60 seconds)
    import asyncio
    
    async def cleanup_caches():
        while True:
            await asyncio.sleep(60)
            pool_cache.cleanup_expired()
            eth_price_cache.cleanup_expired()
    
    # Start background task
    cleanup_task = asyncio.create_task(cleanup_caches())
    
    yield
    
    # Shutdown
    cleanup_task.cancel()
    logger.info("Shutting down DEX Price Fetcher")

# Create FastAPI app
app = FastAPI(
    title="DEX Price Fetcher",
    version="2.0.0",
    description="Secure and optimized DEX price fetcher with caching",
    lifespan=lifespan
)

# Add CORS middleware with proper configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS if IS_PRODUCTION else ["*"],
    allow_credentials=True,
    allow_methods=["GET", "OPTIONS"],
    allow_headers=["*"],
    max_age=3600  # Cache preflight requests for 1 hour
)

# Add rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Error handler for better error responses
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Custom HTTP exception handler"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "timestamp": int(time.time())
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """General exception handler"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    
    # Don't expose internal errors in production
    if IS_PRODUCTION:
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal server error",
                "status_code": 500,
                "timestamp": int(time.time())
            }
        )
    else:
        return JSONResponse(
            status_code=500,
            content={
                "error": str(exc),
                "status_code": 500,
                "timestamp": int(time.time())
            }
        )

@app.get("/prices")
@limiter.limit(f"{RATE_LIMIT_PER_MINUTE}/minute")
async def get_prices(request: Request, response: Response) -> Dict[str, Any]:
    """
    Get current prices from configured DEX pools
    
    Returns:
        Dict containing price data, block information, and metadata
    """
    # Add cache-busting headers
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    
    try:
        # Get current ETH price (with caching)
        price_service = PriceService()
        current_eth_price = await price_service.get_current_eth_price()
        
        # Load pool configurations
        pool_reader = PoolConfigReader()
        pool_configs = pool_reader.read_pool_addresses()
        
        if not pool_configs:
            logger.warning("No pool configurations found")
            fallback_data = price_service.generate_fallback_prices(current_eth_price)
            return {
                "prices": fallback_data,
                "blocks": {},
                "data_source": "fallback",
                "timestamp": int(time.time()),
                "eth_price": current_eth_price
            }
        
        # Group pools by DEX type
        pools_by_dex = pool_reader.group_pools_by_dex(pool_configs)
        
        # Fetch data from The Graph (with caching)
        graph_service = GraphService()
        all_pool_data, block_numbers = await graph_service.fetch_all_pools(
            pools_by_dex,
            current_eth_price
        )
        
        # If no data was fetched, use fallback
        if not all_pool_data:
            logger.warning("No data fetched from The Graph, using fallback")
            fallback_data = price_service.generate_fallback_prices(current_eth_price)
            return {
                "prices": fallback_data,
                "blocks": {},
                "data_source": "fallback",
                "timestamp": int(time.time()),
                "eth_price": current_eth_price
            }
        
        logger.info(f"Successfully fetched {len(all_pool_data)} pools")
        
        return {
            "prices": all_pool_data,
            "blocks": block_numbers,
            "data_source": "the_graph",
            "timestamp": int(time.time()),
            "eth_price": current_eth_price,
            "pools_fetched": len(all_pool_data)
        }
        
    except Exception as e:
        logger.error(f"Error in get_prices: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch prices")

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": "DEX Price Fetcher API",
        "version": "2.0.0",
        "status": "running",
        "environment": ENVIRONMENT,
        "endpoints": {
            "/": "API information",
            "/prices": "Get current DEX prices",
            "/health": "Health check",
            "/cache/stats": "Cache statistics"
        }
    }

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": int(time.time()),
        "environment": ENVIRONMENT
    }

@app.get("/cache/stats")
async def cache_stats():
    """Get cache statistics (only in development)"""
    if IS_PRODUCTION:
        raise HTTPException(status_code=403, detail="Cache stats not available in production")
    
    return {
        "cache_info": get_cache_info(),
        "timestamp": int(time.time())
    }

if __name__ == "__main__":
    import uvicorn
    
    # Log startup information
    logger.info(f"Starting server on {HOST}:{PORT}")
    logger.info(f"Environment: {ENVIRONMENT}")
    logger.info(f"CORS origins: {ALLOWED_ORIGINS}")
    
    # Run the server
    uvicorn.run(
        app,
        host=HOST,
        port=PORT,
        log_level="info" if IS_PRODUCTION else "debug"
    )