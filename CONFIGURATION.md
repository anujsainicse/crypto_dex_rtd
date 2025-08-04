# Configuration Guide

This guide explains how to configure the DEX Price Fetcher for your specific needs.

## Pool Configuration (`pooladdress.txt`)

The main configuration file that defines which pools to track and monitor.

### File Format

```
# Comments start with #
# Format: dex_type:pool_address:pool_name:altcoin_quantity

# Example configurations
uniswap_v2:0xA2b04F8133fC25887A436812eaE384e32A8A84F2:COTI:10000
uniswap_v3:0x95A45A87Dd4d3A1803039072f37E075F37B23D75:virtual:500
sushiswap_v2:0x795065dCc9f64b5614C407a6EFDC400DA6221FB0:sushi:5000
sushiswap_v3:0x87c7056bbe6084f03304196be51c6b90b6d85aa2:sushi:5000
```

### Configuration Parameters

| Parameter | Description | Requirements | Example |
|-----------|-------------|--------------|---------|
| `dex_type` | DEX version identifier | Must be: `uniswap_v2`, `uniswap_v3`, `sushiswap_v2`, `sushiswap_v3` | `uniswap_v3` |
| `pool_address` | Ethereum contract address | 42 characters, starts with `0x`, lowercase | `0x1234...abcd` |
| `pool_name` | Display name for the pool | Any string, used for UI display | `USDC`, `sushi`, `ETH` |
| `altcoin_quantity` | Amount of altcoins to exchange | Positive number, supports decimals | `1000`, `500.5` |

### Supported DEX Types

#### Uniswap V2 (`uniswap_v2`)
- **Protocol**: Uniswap V2
- **Schema**: Uses `pairs` in GraphQL queries
- **Spread**: 0.2%
- **Fee Structure**: 0.3% trading fee
- **TVL Field**: `reserveUSD`

#### Uniswap V3 (`uniswap_v3`)
- **Protocol**: Uniswap V3
- **Schema**: Uses `pools` in GraphQL queries  
- **Spread**: 0.1% (more efficient)
- **Fee Structure**: Variable fees (0.05%, 0.3%, 1%)
- **TVL Field**: `totalValueLockedUSD`

#### SushiSwap V2 (`sushiswap_v2`)
- **Protocol**: SushiSwap V2
- **Schema**: Uses `pairs` in GraphQL queries
- **Spread**: 0.3% (highest spread)
- **Fee Structure**: 0.3% trading fee
- **TVL Field**: `reserveUSD`

#### SushiSwap V3 (`sushiswap_v3`)
- **Protocol**: SushiSwap V3
- **Schema**: Uses `pools` in GraphQL queries
- **Spread**: 0.1% (efficient like Uniswap V3)
- **Fee Structure**: Variable fees
- **TVL Field**: `totalValueLockedUSD`

## Finding Pool Addresses

### Method 1: DEX Interface

1. **Visit the DEX website**:
   - Uniswap: https://app.uniswap.org/
   - SushiSwap: https://www.sushi.com/swap

2. **Find your token pair** (e.g., SUSHI/WETH)

3. **Get pool information**:
   - Look for "Pool" or "Analytics" links
   - Copy the contract address

### Method 2: Etherscan

1. **Go to Etherscan.io**
2. **Search for your token** (e.g., "SUSHI token")
3. **Check the "Holders" tab**
4. **Look for Uniswap/SushiSwap pool contracts**
5. **Verify it's a WETH pair**

### Method 3: The Graph Explorer

1. **Visit**: https://thegraph.com/explorer
2. **Search for DEX subgraphs**
3. **Query for pools/pairs**:

```graphql
# For V3 pools
{
  pools(where: {token0: "0xtoken", token1: "0xweth"}) {
    id
    token0 { symbol }
    token1 { symbol }
  }
}

# For V2 pairs  
{
  pairs(where: {token0: "0xtoken", token1: "0xweth"}) {
    id
    token0 { symbol }
    token1 { symbol }
  }
}
```

### Method 4: DeFiPulse/DeFiLlama

1. **Visit DeFiPulse or DeFiLlama**
2. **Search for your token**
3. **Check liquidity pools**
4. **Copy pool addresses**

## Example Configurations

### High-Volume Trading

```
# Focus on high-liquidity pools with small quantities for frequent trading
uniswap_v3:0x1d42064Fc4Beb5F8aAF85F4617AE8b3b5B8Bd801:ETH:1
uniswap_v3:0x8ad599c3A0ff1De082011EFDDc58f1908eb6e6D8:USDC:1000
sushiswap_v3:0x87c7056bbe6084f03304196be51c6b90b6d85aa2:sushi:100
```

### Large Position Analysis

```  
# Track large quantities to understand slippage
uniswap_v2:0xA2b04F8133fC25887A436812eaE384e32A8A84F2:COTI:100000
sushiswap_v2:0x795065dCc9f64b5614C407a6EFDC400DA6221FB0:sushi:50000
```

### Multi-DEX Comparison

```
# Same token across different DEXes for arbitrage analysis
uniswap_v2:0x25647E01Bd0967C1B9599FA3521939871D1d0888:super:1000
uniswap_v3:0x95A45A87Dd4d3A1803039072f37E075F37B23D75:super:1000  
sushiswap_v2:0x795065dCc9f64b5614C407a6EFDC400DA6221FB0:super:1000
sushiswap_v3:0x87c7056bbe6084f03304196be51c6b90b6d85aa2:super:1000
```

## Backend Configuration (`main.py`)

### The Graph API Key

```python
# Update this with your API key from The Graph
GRAPH_API_KEY = "your_api_key_here"
```

**Getting an API Key**:
1. Visit https://thegraph.com/
2. Create an account
3. Generate an API key
4. Update the configuration

### Subgraph Endpoints

```python
SUBGRAPH_ENDPOINTS = {
    "sushiswap_v2": f"https://gateway.thegraph.com/api/{GRAPH_API_KEY}/subgraphs/id/6NUtT5mGjZ1tSshKLf5Q3uEEJtjBZJo1TpL5MXsUBqrT",
    "sushiswap_v3": f"https://gateway.thegraph.com/api/{GRAPH_API_KEY}/subgraphs/id/5nnoU1nUFeWqtXgbpC54L9PWdpgo7Y9HYinR3uTMsfzs",
    "uniswap_v3": f"https://gateway.thegraph.com/api/{GRAPH_API_KEY}/subgraphs/id/5zvR82QoaXYFyDEKLZ9t6v9adgnptxYpKpSbxtgVENFV",
    "uniswap_v2": f"https://gateway.thegraph.com/api/{GRAPH_API_KEY}/subgraphs/id/EYCKATKGBKLWvSfwvBjzfCBmGwYNdVkduYXVivCsLRFu"
}
```

### Fallback ETH Price

```python
# Base ETH price for fallback calculations
BASE_ETH_PRICE = 3765.0  # Update based on current market
```

### Known Token Addresses

```python  
# Add more token addresses for better price detection
WETH_ADDRESS = "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"
USDT_ADDRESS = "0xdac17f958d2ee523a2206206994597c13d831ec7"  
USDC_ADDRESS = "0xa0b86a33e6b2ed5ca4f4d8313dd2d831ec7fa3e7"
```

## Frontend Configuration (`frontend/src/App.jsx`)

### API Base URL

```javascript
const API_BASE_URL = 'http://localhost:8000'  // Update for production
```

### Update Frequency

```javascript
// Auto-refresh interval in milliseconds
const interval = setInterval(fetchPrices, 5000)  // 5 seconds
```

### DEX Styling

```javascript
const dexColors = {
  sushiswap_v2: 'from-pink-400 to-purple-500',
  sushiswap_v3: 'from-pink-500 to-purple-600', 
  uniswap_v2: 'from-pink-400 to-red-500',
  uniswap_v3: 'from-purple-500 to-indigo-600'
}

const dexNames = {
  sushiswap_v2: 'SushiSwap V2',
  sushiswap_v3: 'SushiSwap V3',
  uniswap_v2: 'Uniswap V2',
  uniswap_v3: 'Uniswap V3'
}
```

## Environment-Specific Configurations

### Development

```python
# main.py - Development settings
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)  # Local development
```

### Production

```python
# Production CORS settings
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],  # Specific domains only
    allow_credentials=True,
    allow_methods=["GET"],  # Limit methods
    allow_headers=["*"],
)

# Production server
uvicorn.run(app, host="0.0.0.0", port=8000, workers=4)
```

## Advanced Configuration

### Custom Spreads

Modify spread calculations in `main.py`:

```python
# Custom spread logic
def get_custom_spread(dex_type, tvl, volume_24h):
    base_spreads = {
        "uniswap_v3": 0.001,
        "sushiswap_v3": 0.001,
        "uniswap_v2": 0.002,
        "sushiswap_v2": 0.003
    }
    
    base_spread = base_spreads.get(dex_type, 0.002)
    
    # Adjust based on liquidity
    if tvl < 1000000:  # Low liquidity
        return base_spread * 1.5
    elif tvl > 10000000:  # High liquidity  
        return base_spread * 0.8
    
    return base_spread
```

### Multiple Networks

Add support for other networks:

```python
NETWORKS = {
    "ethereum": {
        "chain_id": 1,
        "subgraphs": {
            "uniswap_v3": "5zvR82QoaXYFyDEKLZ9t6v9adgnptxYpKpSbxtgVENFV"
        }
    },
    "polygon": {
        "chain_id": 137, 
        "subgraphs": {
            "uniswap_v3": "3hCPRGf4z88VC5rsBKU5AA9FBBq5nF3jbKJG7VZCbhjm"
        }
    }
}
```

## Validation and Testing

### Configuration Validation

The system automatically validates:
- DEX type is supported
- Pool address format (42 chars, starts with 0x)
- Quantity is a positive number
- Pool exists and returns data

### Testing Configuration

```bash
# Test pool configuration loading
python -c "
from main import read_pool_addresses
pools = read_pool_addresses()
for pool in pools:
    print(f'{pool.name}: {pool.dex_type} - {pool.address}')
"

# Test individual pool query
curl -s "http://localhost:8000/prices" | jq '.prices | keys'
```

## Troubleshooting Configuration

### Common Issues

1. **Pool not found**:
   ```
   ⚠️ No prices fetched from The Graph, using fallback
   ```
   - Verify pool address exists
   - Check DEX type matches the actual pool
   - Ensure pool has WETH as one of the tokens

2. **Invalid DEX type**:
   ```
   ⚠️ Unsupported DEX type 'sushiswap' on line 1
   ```
   - Use exact DEX type names
   - Check for typos in configuration

3. **Address format error**:
   ```
   ⚠️ Invalid address format on line 1: 0x123
   ```
   - Ensure address is exactly 42 characters
   - Include the '0x' prefix
   - Use lowercase for consistency

### Debug Mode

Enable detailed logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Add debug prints in main.py
print(f"✅ Loaded {len(pools)} pool configurations")
for pool in pools:
    print(f"   {pool.name} ({pool.dex_type}): {pool.address}")
```

## Best Practices

1. **Start Small**: Begin with 1-2 pools and expand gradually
2. **Test Addresses**: Verify pool addresses on Etherscan before adding
3. **Monitor Data Source**: Check that `data_source: "the_graph"` in responses
4. **Regular Updates**: Update pool addresses if they become inactive
5. **Backup Configuration**: Keep backup copies of working configurations
6. **Performance**: Limit to 10-15 pools for optimal performance

## Configuration Templates

### Template 1: Basic Setup
```
uniswap_v3:0x1d42064Fc4Beb5F8aAF85F4617AE8b3b5B8Bd801:WETH_USDC:1000
sushiswap_v3:0x87c7056bbe6084f03304196be51c6b90b6d85aa2:SUSHI:5000
```

### Template 2: Multi-DEX Comparison
```
uniswap_v2:0x25647E01Bd0967C1B9599FA3521939871D1d0888:SUPER:1000
uniswap_v3:0x95A45A87Dd4d3A1803039072f37E075F37B23D75:SUPER:1000
sushiswap_v2:0x795065dCc9f64b5614C407a6EFDC400DA6221FB0:SUPER:1000
sushiswap_v3:0x87c7056bbe6084f03304196be51c6b90b6d85aa2:SUPER:1000
```

### Template 3: High Volume Trading
```
uniswap_v3:0x8ad599c3A0ff1De082011EFDDc58f1908eb6e6D8:USDC:10000
uniswap_v3:0x1d42064Fc4Beb5F8aAF85F4617AE8b3b5B8Bd801:ETH:10
sushiswap_v3:0x87c7056bbe6084f03304196be51c6b90b6d85aa2:SUSHI:1000
```