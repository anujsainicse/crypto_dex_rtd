# DEX Price Fetcher

A full-stack web application that displays real-time token prices and WETH exchange calculations from multiple decentralized exchanges (DEXes) using The Graph Protocol subgraphs.

## Features

- **Real-time Price Tracking**: Fetches live token prices from multiple DEXes every 5 seconds
- **WETH Exchange Calculator**: Calculate how much WETH you'll receive for specified altcoin quantities
- **Multi-DEX Support**: Supports Uniswap V2/V3 and SushiSwap V2/V3
- **Pool-Specific Tracking**: Configure specific pool addresses for accurate pricing
- **Bid/Ask Spreads**: Shows realistic buy/sell prices with DEX-specific spreads
- **Block Information**: Displays block numbers and timestamps for data freshness
- **TVL Display**: Shows Total Value Locked for each pool
- **Responsive UI**: Clean, modern interface built with React and Tailwind CSS

## Architecture

### Backend (FastAPI)
- **Framework**: FastAPI with async support
- **Data Source**: The Graph Protocol subgraphs
- **API Endpoints**: RESTful API for price data
- **Real-time Updates**: Async GraphQL queries with caching

### Frontend (React + Vite)
- **Framework**: React 18 with Vite
- **Styling**: Tailwind CSS
- **State Management**: React hooks
- **Auto-refresh**: Updates every 5 seconds

## Quick Start

### Prerequisites
- Python 3.8+
- Node.js 16+
- The Graph API key

### Backend Setup

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure API key**:
   - Update `GRAPH_API_KEY` in `main.py` with your The Graph API key

3. **Configure pools**:
   - Edit `pooladdress.txt` with your desired pool addresses and quantities

4. **Start the server**:
   ```bash
   python main.py
   ```
   Server runs on `http://localhost:8000`

### Frontend Setup

1. **Navigate to frontend directory**:
   ```bash
   cd frontend
   ```

2. **Install dependencies**:
   ```bash
   npm install
   ```

3. **Start development server**:
   ```bash
   npm run dev
   ```
   Frontend runs on `http://localhost:5173`

## Configuration

### Pool Configuration (`pooladdress.txt`)

Configure which pools to track using the following format:

```
# Format: dex_type:pool_address:pool_name:altcoin_quantity
# Supported dex_types: uniswap_v2, uniswap_v3, sushiswap_v2, sushiswap_v3

uniswap_v2:0xA2b04F8133fC25887A436812eaE384e32A8A84F2:COTI:10000
uniswap_v2:0x25647E01Bd0967C1B9599FA3521939871D1d0888:super:1000
uniswap_v3:0x95A45A87Dd4d3A1803039072f37E075F37B23D75:virtual:500
sushiswap_v3:0x87c7056bbe6084f03304196be51c6b90b6d85aa2:sushi:5000
sushiswap_v2:0x795065dCc9f64b5614C407a6EFDC400DA6221FB0:sushi:5000
```

**Parameters**:
- `dex_type`: DEX version (uniswap_v2, uniswap_v3, sushiswap_v2, sushiswap_v3)
- `pool_address`: Ethereum contract address of the liquidity pool
- `pool_name`: Display name for the pool
- `altcoin_quantity`: Amount of altcoins to calculate WETH exchange for

### Supported DEX Types

| DEX Type | Description | Spread | Subgraph Schema |
|----------|-------------|--------|-----------------|
| `uniswap_v2` | Uniswap V2 pools | 0.2% | pairs |
| `uniswap_v3` | Uniswap V3 pools | 0.1% | pools |
| `sushiswap_v2` | SushiSwap V2 pools | 0.3% | pairs |
| `sushiswap_v3` | SushiSwap V3 pools | 0.1% | pools |

## API Reference

### GET `/prices`

Returns real-time price data for all configured pools.

**Response Format**:
```json
{
  "prices": {
    "0x1234...": {
      "buy_weth": 1.096102,
      "sell_weth": 1.099395,
      "mid_weth": 1.097748,
      "altcoin_quantity": 5000.0,
      "spread": 0.3,
      "dex_type": "sushiswap_v2",
      "address": "0x1234...",
      "pool_name": "sushi",
      "token0": "SUSHI",
      "token1": "WETH",
      "tvl": 3383626.78
    }
  },
  "blocks": {
    "sushiswap_v2": {
      "number": 23039036,
      "timestamp": 1753964315
    }
  },
  "data_source": "the_graph",
  "timestamp": 1753964325
}
```

**Response Fields**:
- `buy_weth`: WETH amount when selling altcoins (worse rate due to spread)
- `sell_weth`: WETH amount when buying altcoins (better rate due to spread)
- `mid_weth`: Mid-market WETH amount
- `altcoin_quantity`: Input altcoin amount
- `spread`: DEX spread percentage
- `dex_type`: DEX version identifier
- `pool_name`: Display name
- `token0/token1`: Token symbols in the pool
- `tvl`: Total Value Locked in USD

### GET `/`

Health check endpoint.

### GET `/health`

System health status.

## Data Sources

### The Graph Protocol Subgraphs

The application uses The Graph's decentralized network with the following subgraph endpoints:

| DEX | Subgraph ID |
|-----|-------------|
| Uniswap V2 | `EYCKATKGBKLWvSfwvBjzfCBmGwYNdVkduYXVivCsLRFu` |
| Uniswap V3 | `5zvR82QoaXYFyDEKLZ9t6v9adgnptxYpKpSbxtgVENFV` |
| SushiSwap V2 | `6NUtT5mGjZ1tSshKLf5Q3uEEJtjBZJo1TpL5MXsUBqrT` |
| SushiSwap V3 | `5nnoU1nUFeWqtXgbpC54L9PWdpgo7Y9HYinR3uTMsfzs` |

### Fallback Data

If The Graph is unavailable, the system uses:
- CoinGecko API for current ETH price
- Simulated price variations between DEXes
- Realistic spread calculations

## Understanding the Exchange Calculator

The system calculates WETH amounts you would receive when exchanging altcoins:

### Example Calculation

For a SushiSwap V2 pool with 5000 SUSHI:

1. **Mid Rate**: 5000 SUSHI = 1.097748 WETH
2. **Buy Rate** (selling SUSHI): 1.096102 WETH (0.15% less due to spread)
3. **Sell Rate** (buying SUSHI): 1.099395 WETH (0.15% more due to spread)

### Spread Logic

```javascript
spread = 0.3% // SushiSwap V2 spread
buy_weth = mid_weth * (1 - spread/2)   // Worse rate when selling
sell_weth = mid_weth * (1 + spread/2)  // Better rate when buying
```

## Development

### Project Structure

```
dex_fetcher/
├── main.py                 # FastAPI backend
├── requirements.txt        # Python dependencies
├── pooladdress.txt        # Pool configuration
├── frontend/
│   ├── src/
│   │   ├── App.jsx        # Main React component
│   │   ├── main.jsx       # React entry point
│   │   └── index.css      # Tailwind styles
│   ├── package.json       # Node.js dependencies
│   └── vite.config.js     # Vite configuration
└── README.md              # This file
```

### Key Components

**Backend (`main.py`)**:
- `read_pool_addresses()`: Parses pool configuration
- `create_pool_specific_query()`: Generates GraphQL queries
- `fetch_pool_data_from_subgraph()`: Fetches data from The Graph
- `extract_price_from_pool_data()`: Calculates WETH amounts
- `get_prices()`: Main API endpoint

**Frontend (`App.jsx`)**:
- `PriceCard`: Individual pool display component
- `fetchPrices()`: API data fetching
- Auto-refresh every 5 seconds
- Responsive grid layout

### Adding New DEX Support

1. **Add subgraph endpoint** in `SUBGRAPH_ENDPOINTS`
2. **Update validation** in `read_pool_addresses()`
3. **Add query logic** in `create_pool_specific_query()`
4. **Update spread calculations** in price processing
5. **Add frontend styling** in `dexColors` and `dexNames`

## Troubleshooting

### Common Issues

1. **"No pools configured"**:
   - Check `pooladdress.txt` format
   - Ensure pool addresses are valid (42 characters, start with 0x)
   - Verify DEX types are supported

2. **"Fallback Data" showing**:
   - Check The Graph API key
   - Verify pool addresses exist on the specified DEX
   - Check network connectivity

3. **Frontend not updating**:
   - Check backend is running on port 8000
   - Verify CORS configuration
   - Check browser console for errors

### Error Messages

- `⚠️ Unsupported DEX type`: Use supported DEX types only
- `⚠️ Invalid address format`: Ensure addresses are 42 characters with 0x prefix
- `❌ GraphQL error`: Check The Graph API key and subgraph availability

### Debugging

Enable detailed logging by checking the backend console output:
- Pool loading status
- GraphQL query results
- Price calculations
- Block information

## Security Considerations

- API keys are visible in source code (development setup)
- No authentication required (public data)
- CORS enabled for all origins (development)
- Rate limiting not implemented

For production deployment:
- Use environment variables for API keys
- Implement proper CORS policy
- Add rate limiting
- Use HTTPS

## Performance

- **Update Frequency**: 5 seconds
- **Concurrent Requests**: Async processing for all DEXes
- **Caching**: Browser-level caching disabled for real-time data
- **Timeout**: 15 seconds for subgraph queries

## License

This project is for educational and development purposes.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## Support

For issues and questions:
- Check the troubleshooting section
- Review error messages in browser console
- Verify pool addresses and configuration