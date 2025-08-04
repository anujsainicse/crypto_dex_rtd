# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

DEX Price Fetcher is a full-stack web application that displays real-time token prices and WETH exchange calculations from multiple decentralized exchanges (DEXes) using The Graph Protocol subgraphs. It consists of a FastAPI backend (`main.py`) and a React frontend (in `/frontend/`).

## Development Commands

### Backend (Python/FastAPI)
- **Start server**: `python main.py` (runs on http://localhost:8000)
- **Install dependencies**: `pip install -r requirements.txt`
- **API endpoints**: 
  - GET `/prices` - Main price data endpoint
  - GET `/` and `/health` - Health checks

### Frontend (React/Vite)
- **Start dev server**: `cd frontend && npm run dev` (runs on http://localhost:5173)
- **Install dependencies**: `cd frontend && npm install`
- **Build**: `cd frontend && npm run build`
- **Lint**: `cd frontend && npm run lint`
- **Preview build**: `cd frontend && npm run preview`

## Architecture Overview

### Backend Architecture (`main.py`)
- **FastAPI** server with async GraphQL queries to The Graph Protocol
- **Data Sources**: Multiple DEX subgraphs (Uniswap V2/V3, SushiSwap V2/V3)
- **Key Functions**:
  - `read_pool_addresses()` - Parses `pooladdress.txt` configuration
  - `create_pool_specific_query()` - Generates DEX-specific GraphQL queries
  - `fetch_pool_data_from_subgraph()` - Async data fetching from subgraphs
  - `extract_price_from_pool_data()` - Calculates WETH exchange amounts with spreads
  - `get_prices()` - Main API endpoint combining all pool data

### Frontend Architecture (`frontend/src/App.jsx`)
- **React 18** with Vite build system
- **Tailwind CSS** for styling
- **Axios** for API calls
- **Auto-refresh** every 5 seconds
- **PriceCard** component for individual pool display
- DEX-specific color schemes and spread calculations

### Configuration System
- **Pool Configuration**: `pooladdress.txt` defines which pools to track
- **Format**: `dex_type:pool_address:pool_name:altcoin_quantity`
- **Supported DEX types**: `uniswap_v2`, `uniswap_v3`, `sushiswap_v2`, `sushiswap_v3`

## Key Technical Details

### GraphQL Integration
- Uses The Graph Protocol with API key for decentralized data
- Different subgraph schemas for V2 (pairs) vs V3 (pools)
- Fallback system using CoinGecko API when subgraphs unavailable

### Price Calculation Logic
- **Mid Rate**: Direct token ratio from pool reserves
- **Buy/Sell Rates**: Adjusted for DEX-specific spreads (0.1%-0.3%)
- **WETH Amounts**: Calculates exact WETH received for specified altcoin quantities

### Data Flow
1. Backend reads pool config from `pooladdress.txt`
2. Generates GraphQL queries for each DEX type
3. Fetches concurrent data from multiple subgraphs
4. Calculates WETH exchange amounts with spreads
5. Frontend polls `/prices` endpoint every 5 seconds
6. Displays real-time data in responsive grid layout

## Important Files
- `main.py` - FastAPI backend with all business logic
- `frontend/src/App.jsx` - Main React component
- `pooladdress.txt` - Pool configuration (user-editable)
- `requirements.txt` - Python dependencies
- `frontend/package.json` - Node.js dependencies and scripts

## Security Notes
- API key is currently hardcoded in `main.py` (development setup)
- CORS enabled for all origins (development)
- No authentication required (public data only)