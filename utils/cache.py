"""
Caching utilities for DEX Price Fetcher
Simple in-memory cache with TTL support
"""

import time
from typing import Any, Optional, Dict
from functools import wraps
import logging
import hashlib
import json

logger = logging.getLogger(__name__)

class SimpleCache:
    """Simple in-memory cache with TTL support"""
    
    def __init__(self):
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'evictions': 0
        }
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found/expired
        """
        if key in self._cache:
            entry = self._cache[key]
            if time.time() < entry['expires_at']:
                self._stats['hits'] += 1
                logger.debug(f"Cache hit for key: {key}")
                return entry['value']
            else:
                # Expired entry, remove it
                del self._cache[key]
                self._stats['evictions'] += 1
                logger.debug(f"Cache expired for key: {key}")
        
        self._stats['misses'] += 1
        return None
    
    def set(self, key: str, value: Any, ttl: int = 30) -> None:
        """
        Set value in cache with TTL
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds
        """
        self._cache[key] = {
            'value': value,
            'expires_at': time.time() + ttl,
            'created_at': time.time()
        }
        self._stats['sets'] += 1
        logger.debug(f"Cache set for key: {key}, TTL: {ttl}s")
    
    def delete(self, key: str) -> bool:
        """
        Delete key from cache
        
        Args:
            key: Cache key
            
        Returns:
            bool: True if key was deleted
        """
        if key in self._cache:
            del self._cache[key]
            return True
        return False
    
    def clear(self) -> None:
        """Clear all cache entries"""
        self._cache.clear()
        logger.info("Cache cleared")
    
    def cleanup_expired(self) -> int:
        """
        Remove expired entries
        
        Returns:
            int: Number of entries removed
        """
        current_time = time.time()
        expired_keys = [
            key for key, entry in self._cache.items()
            if current_time >= entry['expires_at']
        ]
        
        for key in expired_keys:
            del self._cache[key]
            self._stats['evictions'] += 1
        
        if expired_keys:
            logger.debug(f"Cleaned up {len(expired_keys)} expired cache entries")
        
        return len(expired_keys)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        total_requests = self._stats['hits'] + self._stats['misses']
        hit_rate = (self._stats['hits'] / total_requests * 100) if total_requests > 0 else 0
        
        return {
            **self._stats,
            'size': len(self._cache),
            'hit_rate': round(hit_rate, 2)
        }
    
    def __len__(self) -> int:
        """Get number of items in cache"""
        return len(self._cache)

# Global cache instances
pool_cache = SimpleCache()
eth_price_cache = SimpleCache()

def cache_key_from_params(*args, **kwargs) -> str:
    """
    Generate cache key from function parameters
    
    Args:
        *args: Positional arguments
        **kwargs: Keyword arguments
        
    Returns:
        str: Cache key
    """
    # Create a string representation of arguments
    key_data = {
        'args': args,
        'kwargs': kwargs
    }
    
    # Convert to JSON string and hash it
    key_str = json.dumps(key_data, sort_keys=True, default=str)
    key_hash = hashlib.md5(key_str.encode()).hexdigest()
    
    return key_hash

def cached(cache_instance: SimpleCache, ttl: int = 30):
    """
    Decorator for caching function results
    
    Args:
        cache_instance: Cache instance to use
        ttl: Time to live in seconds
        
    Returns:
        Decorated function
    """
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = f"{func.__name__}:{cache_key_from_params(*args, **kwargs)}"
            
            # Try to get from cache
            cached_value = cache_instance.get(cache_key)
            if cached_value is not None:
                return cached_value
            
            # Call function and cache result
            result = await func(*args, **kwargs)
            if result is not None:
                cache_instance.set(cache_key, result, ttl)
            
            return result
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = f"{func.__name__}:{cache_key_from_params(*args, **kwargs)}"
            
            # Try to get from cache
            cached_value = cache_instance.get(cache_key)
            if cached_value is not None:
                return cached_value
            
            # Call function and cache result
            result = func(*args, **kwargs)
            if result is not None:
                cache_instance.set(cache_key, result, ttl)
            
            return result
        
        # Return appropriate wrapper based on function type
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator

def invalidate_pool_cache():
    """Invalidate all pool cache entries"""
    pool_cache.clear()
    logger.info("Pool cache invalidated")

def invalidate_eth_price_cache():
    """Invalidate ETH price cache"""
    eth_price_cache.clear()
    logger.info("ETH price cache invalidated")

def get_cache_info() -> Dict[str, Any]:
    """Get information about all caches"""
    return {
        'pool_cache': pool_cache.get_stats(),
        'eth_price_cache': eth_price_cache.get_stats()
    }