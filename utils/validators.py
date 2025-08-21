"""
Input validation utilities for DEX Price Fetcher
"""

import re
from typing import Optional, List, Tuple
import logging

logger = logging.getLogger(__name__)

def validate_eth_address(address: str) -> bool:
    """
    Validate Ethereum address format
    
    Args:
        address: Ethereum address to validate
        
    Returns:
        bool: True if valid, False otherwise
    """
    if not address:
        return False
    
    # Check basic format: 0x followed by 40 hex characters
    if not re.match(r'^0x[a-fA-F0-9]{40}$', address):
        return False
    
    # Convert to lowercase for checksum validation
    address_lower = address.lower()
    
    # Additional validation could include EIP-55 checksum validation
    # For now, we'll accept any properly formatted address
    
    return True

def validate_dex_type(dex_type: str) -> bool:
    """
    Validate DEX type
    
    Args:
        dex_type: DEX type to validate
        
    Returns:
        bool: True if valid, False otherwise
    """
    valid_types = ['uniswap_v2', 'uniswap_v3', 'sushiswap_v2', 'sushiswap_v3']
    return dex_type in valid_types

def validate_quantity(quantity: float, min_val: float = 0.0001, max_val: float = 1e12) -> bool:
    """
    Validate altcoin quantity
    
    Args:
        quantity: Quantity to validate
        min_val: Minimum allowed value
        max_val: Maximum allowed value
        
    Returns:
        bool: True if valid, False otherwise
    """
    try:
        if not isinstance(quantity, (int, float)):
            return False
        
        if quantity <= 0:
            return False
            
        if quantity < min_val or quantity > max_val:
            logger.warning(f"Quantity {quantity} outside valid range [{min_val}, {max_val}]")
            return False
            
        return True
    except (ValueError, TypeError):
        return False

def sanitize_pool_name(name: str) -> str:
    """
    Sanitize pool name to prevent injection attacks
    
    Args:
        name: Pool name to sanitize
        
    Returns:
        str: Sanitized pool name
    """
    # Remove any HTML/script tags
    name = re.sub(r'<[^>]*>', '', name)
    
    # Limit length
    name = name[:50]
    
    # Allow only alphanumeric, spaces, and common punctuation
    name = re.sub(r'[^a-zA-Z0-9\s\-_/]', '', name)
    
    return name.strip()

def validate_pool_config(dex_type: str, address: str, name: str, quantity: float) -> Tuple[bool, Optional[str]]:
    """
    Validate complete pool configuration
    
    Args:
        dex_type: DEX type
        address: Pool address
        name: Pool name
        quantity: Altcoin quantity
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if not validate_dex_type(dex_type):
        return False, f"Invalid DEX type: {dex_type}"
    
    if not validate_eth_address(address):
        return False, f"Invalid Ethereum address: {address}"
    
    if not validate_quantity(quantity):
        return False, f"Invalid quantity: {quantity}"
    
    if not name or len(name) > 100:
        return False, f"Invalid pool name length: {len(name) if name else 0}"
    
    return True, None

def validate_graphql_response(data: dict) -> bool:
    """
    Validate GraphQL response structure
    
    Args:
        data: GraphQL response data
        
    Returns:
        bool: True if valid response structure
    """
    if not isinstance(data, dict):
        return False
    
    if "errors" in data:
        logger.error(f"GraphQL errors: {data['errors']}")
        return False
    
    if "data" not in data:
        return False
    
    return True

def validate_price_data(price: float) -> bool:
    """
    Validate price data is within reasonable bounds
    
    Args:
        price: Price value to validate
        
    Returns:
        bool: True if price seems reasonable
    """
    # Check for reasonable price bounds (not 0, not infinite, not negative)
    if price <= 0 or price > 1e10:
        return False
    
    return True