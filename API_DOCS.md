# DEX Price Fetcher API Documentation

## Overview

The DEX Price Fetcher API provides real-time token price data and WETH exchange calculations from multiple decentralized exchanges through The Graph Protocol.

**Base URL**: `http://localhost:8000`

## Authentication

No authentication required. The API uses The Graph Protocol with a configured API key.

## Endpoints

### GET `/prices`

Retrieves real-time price data for all configured pools.

**Response**: `200 OK`

```json
{
  "prices": {
    "0x25647e01bd0967c1b9599fa3521939871d1d0888": {
      "buy_weth": 0.2107139,
      "sell_weth": 0.21113575,
      "mid_weth": 0.21092483,
      "altcoin_quantity": 1000.0,
      "spread": 0.2,
      "dex_type": "uniswap_v2",
      "address": "0x25647e01bd0967c1b9599fa3521939871d1d0888",
      "pool_name": "super",
      "token0": "WETH",
      "token1": "SUPER",
      "tvl": 8722267.21
    }
  },
  "blocks": {
    "uniswap_v2": {
      "number": 23039084,
      "timestamp": 1753964891
    }
  },
  "data_source": "the_graph",
  "timestamp": 1753964904
}
```

**Response Fields**:

| Field | Type | Description |
|-------|------|-------------|
| `prices` | Object | Pool data keyed by pool address |
| `blocks` | Object | Block information per DEX type |
| `data_source` | String | Data source (`"the_graph"` or `"fallback"`) |
| `timestamp` | Integer | Unix timestamp of response |

**Price Object Fields**:

| Field | Type | Description |
|-------|------|-------------|
| `buy_weth` | Number | WETH amount when selling altcoins |
| `sell_weth` | Number | WETH amount when buying altcoins |
| `mid_weth` | Number | Mid-market WETH amount |
| `altcoin_quantity` | Number | Input altcoin quantity |
| `spread` | Number | DEX spread percentage |
| `dex_type` | String | DEX identifier |
| `address` | String | Pool contract address |
| `pool_name` | String | Display name for pool |
| `token0` | String | First token symbol |
| `token1` | String | Second token symbol |
| `tvl` | Number | Total Value Locked in USD |

**Block Object Fields**:

| Field | Type | Description |
|-------|------|-------------|
| `number` | Integer | Ethereum block number |
| `timestamp` | Integer | Block timestamp |

### GET `/`

Health check endpoint.

**Response**: `200 OK`

```json
{
  "message": "DEX Price Fetcher API",
  "status": "running"
}
```

### GET `/health`

System health status.

**Response**: `200 OK`

```json
{
  "status": "healthy"
}
```

## Error Handling

The API uses standard HTTP status codes and returns JSON error responses.

### Error Response Format

```json
{
  "detail": "Error message description"
}
```

### Common Error Codes

| Code | Description |
|------|-------------|
| `500` | Internal server error |
| `404` | Endpoint not found |
| `422` | Invalid request parameters |

## Data Sources

### Primary: The Graph Protocol

The API queries The Graph's decentralized network using these subgraphs:

- **Uniswap V2**: `EYCKATKGBKLWvSfwvBjzfCBmGwYNdVkduYXVivCsLRFu`
- **Uniswap V3**: `5zvR82QoaXYFyDEKLZ9t6v9adgnptxYpKpSbxtgVENFV`
- **SushiSwap V2**: `6NUtT5mGjZ1tSshKLf5Q3uEEJtjBZJo1TpL5MXsUBqrT`
- **SushiSwap V3**: `5nnoU1nUFeWqtXgbpC54L9PWdpgo7Y9HYinR3uTMsfzs`

### Fallback: CoinGecko + Simulation

When The Graph is unavailable:
- ETH price from CoinGecko API
- Simulated price variations
- Realistic spread calculations

## Rate Limits

- No explicit rate limiting implemented
- The Graph Protocol has its own rate limits
- Recommended: 1 request per 5 seconds for real-time updates

## CORS

CORS is enabled for all origins in development mode:

```python
allow_origins=["*"]
allow_credentials=True
allow_methods=["*"]
allow_headers=["*"]
```

## Cache Headers

The API sets cache-busting headers for real-time data:

```http
Cache-Control: no-cache, no-store, must-revalidate
Pragma: no-cache
Expires: 0
```

## GraphQL Queries

The API generates GraphQL queries based on DEX type:

### V3 Pools Query (Uniswap V3, SushiSwap V3)

```graphql
{
  _meta {
    block {
      number
      timestamp
    }
  }
  pools(where: {id_in: ["0x1234..."]}) {
    id
    token0Price
    token1Price
    token0 {
      id
      symbol
      decimals
    }
    token1 {
      id
      symbol
      decimals
    }
    totalValueLockedUSD
  }
}
```

### V2 Pairs Query (Uniswap V2, SushiSwap V2)

```graphql
{
  _meta {
    block {
      number
      timestamp
    }
  }
  pairs(where: {id_in: ["0x1234..."]}) {
    id
    token0Price
    token1Price
    token0 {
      id
      symbol
      decimals
    }
    token1 {
      id
      symbol
      decimals
    }
    reserveUSD
  }
}
```

## Price Calculation Logic

### WETH Amount Calculation

For altcoin/WETH pairs:

```python
# If WETH is token0
if token0_symbol in ["WETH", "ETH"]:
    weth_amount = altcoin_quantity * token0_price

# If WETH is token1  
elif token1_symbol in ["WETH", "ETH"]:
    weth_amount = altcoin_quantity * token1_price
```

### Spread Application

```python
# DEX-specific spreads
spreads = {
    "uniswap_v3": 0.001,    # 0.1%
    "sushiswap_v3": 0.001,  # 0.1%
    "uniswap_v2": 0.002,    # 0.2%
    "sushiswap_v2": 0.003   # 0.3%
}

# Apply spread
buy_weth = mid_weth * (1 - spread/2)   # Worse rate
sell_weth = mid_weth * (1 + spread/2)  # Better rate
```

## Configuration

Pool configuration is read from `pooladdress.txt`:

```
# Format: dex_type:pool_address:pool_name:altcoin_quantity
uniswap_v2:0x1234...:TokenName:1000
```

**Validation Rules**:
- DEX type must be supported
- Address must be 42 characters starting with `0x`
- Quantity must be a valid number

## Monitoring

### Health Indicators

Monitor these fields in the `/prices` response:

- `data_source`: Should be `"the_graph"` for live data
- `timestamp`: Should be recent (within 30 seconds)
- `blocks.*.number`: Should be current Ethereum block numbers

### Error Conditions

- `data_source: "fallback"`: The Graph unavailable
- Empty `prices` object: No pools configured or all failed
- Missing block data: Subgraph synchronization issues

## Examples

### JavaScript/Fetch

```javascript
async function fetchPrices() {
  try {
    const response = await fetch('http://localhost:8000/prices');
    const data = await response.json();
    
    console.log('Data source:', data.data_source);
    
    Object.entries(data.prices).forEach(([address, pool]) => {
      console.log(`${pool.pool_name}: ${pool.altcoin_quantity} → ${pool.mid_weth} WETH`);
    });
  } catch (error) {
    console.error('Failed to fetch prices:', error);
  }
}
```

### Python/Requests

```python
import requests

def fetch_prices():
    try:
        response = requests.get('http://localhost:8000/prices')
        data = response.json()
        
        print(f"Data source: {data['data_source']}")
        
        for address, pool in data['prices'].items():
            print(f"{pool['pool_name']}: {pool['altcoin_quantity']} → {pool['mid_weth']} WETH")
            
    except requests.RequestException as error:
        print(f"Failed to fetch prices: {error}")
```

### cURL

```bash
# Get all prices
curl -X GET http://localhost:8000/prices | jq '.'

# Check health
curl -X GET http://localhost:8000/health

# Pretty print prices only
curl -s http://localhost:8000/prices | jq '.prices'
```

## Development

### Adding New Endpoints

1. Define route in `main.py`
2. Add async function with proper error handling
3. Return consistent JSON format
4. Update this documentation

### Testing

```bash
# Test endpoint availability
curl -f http://localhost:8000/health

# Validate response format
curl -s http://localhost:8000/prices | jq '.prices | keys'

# Check data freshness
curl -s http://localhost:8000/prices | jq '.timestamp'
```

## Changelog

### v1.0.0
- Initial API implementation
- Support for 4 DEX types
- Real-time price fetching
- WETH exchange calculations
- Block information tracking