from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
import httpx
import asyncio
import os
import time
from typing import Dict, Any, Optional, List, NamedTuple

app = FastAPI(title="DEX Price Fetcher", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# The Graph API key and endpoints
GRAPH_API_KEY = "b23888021458378ece93ac9bf2c604d7"

SUBGRAPH_ENDPOINTS = {
    "sushiswap_v2": f"https://gateway.thegraph.com/api/{GRAPH_API_KEY}/subgraphs/id/6NUtT5mGjZ1tSshKLf5Q3uEEJtjBZJo1TpL5MXsUBqrT",  # SushiSwap V2
    "sushiswap_v3": f"https://gateway.thegraph.com/api/{GRAPH_API_KEY}/subgraphs/id/5nnoU1nUFeWqtXgbpC54L9PWdpgo7Y9HYinR3uTMsfzs",  # SushiSwap V3
    "uniswap_v3": f"https://gateway.thegraph.com/api/{GRAPH_API_KEY}/subgraphs/id/5zvR82QoaXYFyDEKLZ9t6v9adgnptxYpKpSbxtgVENFV", 
    "uniswap_v2": f"https://gateway.thegraph.com/api/{GRAPH_API_KEY}/subgraphs/id/EYCKATKGBKLWvSfwvBjzfCBmGwYNdVkduYXVivCsLRFu"
}

# Known token addresses (checksummed)
WETH_ADDRESS = "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"
USDT_ADDRESS = "0xdac17f958d2ee523a2206206994597c13d831ec7"
USDC_ADDRESS = "0xa0b86a33e6b2ed5ca4f4d8313dd2d831ec7fa3e7"

# Base ETH price for fallback (updated to current market price)
BASE_ETH_PRICE = 3765.0

class PoolConfig(NamedTuple):
    dex_type: str
    address: str
    name: str
    quantity: float

def read_pool_addresses(file_path: str = "pooladdress.txt") -> List[PoolConfig]:
    """Read pool addresses from configuration file"""
    pools = []
    
    if not os.path.exists(file_path):
        print(f"⚠️ Pool address file {file_path} not found, using default configuration")
        return []
    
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
                    print(f"⚠️ Invalid format on line {line_num}: {line}")
                    continue
                
                dex_type = parts[0].strip()
                address = parts[1].strip()
                name = parts[2].strip() if len(parts) > 2 else f"{dex_type}-{address[:8]}"
                quantity = float(parts[3].strip()) if len(parts) > 3 else 1.0
                
                # Validate DEX type
                if dex_type not in ['uniswap_v2', 'uniswap_v3', 'sushiswap_v2', 'sushiswap_v3']:
                    print(f"⚠️ Unsupported DEX type '{dex_type}' on line {line_num}. Available: uniswap_v2, uniswap_v3, sushiswap_v2, sushiswap_v3")
                    continue
                
                # Validate address format (basic check)
                if not address.startswith('0x') or len(address) != 42:
                    print(f"⚠️ Invalid address format on line {line_num}: {address}")
                    continue
                
                pools.append(PoolConfig(dex_type, address.lower(), name, quantity))
                
        print(f"✅ Loaded {len(pools)} pool configurations")
        for pool in pools:
            print(f"   {pool.name} ({pool.dex_type}): {pool.address} - Quantity: {pool.quantity}")
            
    except Exception as e:
        print(f"❌ Error reading pool addresses: {e}")
        return []
    
    return pools

def create_pool_specific_query(pool_addresses: List[str], dex_type: str) -> str:
    """Create GraphQL query for specific pool addresses"""
    
    # Convert addresses to lowercase for query
    formatted_addresses = [f'"{addr.lower()}"' for addr in pool_addresses]
    address_list = ', '.join(formatted_addresses)
    
    if dex_type in ["uniswap_v3", "sushiswap_v3"]:
        # Both Uniswap V3 and SushiSwap V3 use "pools"
        tvl_field = "totalValueLockedUSD"
        return f"""
        {{
          _meta {{
            block {{
              number
              timestamp
            }}
          }}
          pools(where: {{id_in: [{address_list}]}}) {{
            id
            token0Price
            token1Price
            token0 {{
              id
              symbol
              decimals
            }}
            token1 {{
              id
              symbol
              decimals
            }}
            {tvl_field}
          }}
        }}
        """
    else:  # uniswap_v2 or sushiswap_v2
        return f"""
        {{
          _meta {{
            block {{
              number
              timestamp
            }}
          }}
          pairs(where: {{id_in: [{address_list}]}}) {{
            id
            token0Price
            token1Price
            token0 {{
              id
              symbol
              decimals
            }}
            token1 {{
              id
              symbol
              decimals
            }}
            reserveUSD
          }}
        }}
        """

async def fetch_pool_data_from_subgraph(dex_type: str, endpoint: str, query: str, pool_configs: List[PoolConfig], current_eth_price: float = None) -> Optional[tuple]:
    """Fetch pool data and block info from The Graph subgraph"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                endpoint,
                json={"query": query},
                timeout=15.0
            )
            response.raise_for_status()
            
            data = response.json()
            
            if "errors" in data:
                print(f"❌ GraphQL error for {dex_type}: {data['errors']}")
                return None
                
            if "data" not in data:
                print(f"❌ No data returned from {dex_type}")
                return None
            
            # Extract block information
            block_info = None
            if "_meta" in data["data"] and "block" in data["data"]["_meta"]:
                block_meta = data["data"]["_meta"]["block"]
                block_info = {
                    "number": int(block_meta["number"]),
                    "timestamp": int(block_meta["timestamp"])
                }
            
            # Process pool data
            pool_data = {}
            if dex_type in ["uniswap_v2", "sushiswap_v2"]:
                # Uniswap V2 and SushiSwap V2 use "pairs"
                pairs = data["data"].get("pairs", [])
                for pair in pairs:
                    pair_id = pair["id"].lower()
                    # Find matching pool config
                    pool_config = next((p for p in pool_configs if p.address == pair_id), None)
                    if pool_config:
                        weth_amount = extract_price_from_pair_data(pair, current_eth_price, pool_config.quantity)
                        if weth_amount:
                            pool_data[pair_id] = {
                                "weth_amount": weth_amount,
                                "altcoin_quantity": pool_config.quantity,
                                "address": pair_id,
                                "pool_name": pool_config.name,
                                "token0": pair["token0"]["symbol"],
                                "token1": pair["token1"]["symbol"],
                                "tvl": float(pair.get("reserveUSD", 0))
                            }
            else:  # uniswap_v3 and sushiswap_v3 use "pools"
                pools = data["data"].get("pools", [])
                for pool in pools:
                    pool_id = pool["id"].lower()
                    # Find matching pool config
                    pool_config = next((p for p in pool_configs if p.address == pool_id), None)
                    if pool_config:
                        weth_amount = extract_price_from_pool_data(pool, current_eth_price, pool_config.quantity)
                        if weth_amount:
                            pool_data[pool_id] = {
                                "weth_amount": weth_amount,
                                "altcoin_quantity": pool_config.quantity,
                                "address": pool_id,
                                "pool_name": pool_config.name,
                                "token0": pool["token0"]["symbol"],
                                "token1": pool["token1"]["symbol"],
                                "tvl": float(pool.get("totalValueLockedUSD", 0))
                            }
            if pool_data:
                return (pool_data, block_info)
            else:
                return None
                
    except Exception as e:
        print(f"Error fetching from {dex_type}: {e}")
        return None

async def get_current_eth_price() -> float:
    """Get current ETH price from CoinGecko"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://api.coingecko.com/api/v3/simple/price?ids=ethereum&vs_currencies=usd",
                timeout=5.0
            )
            if response.status_code == 200:
                data = response.json()
                price = float(data["ethereum"]["usd"])
                print(f"📈 Current ETH price from CoinGecko: ${price:.2f}")
                return price
    except Exception as e:
        print(f"CoinGecko error: {e}")
    
    print(f"Using fallback ETH price: ${BASE_ETH_PRICE}")
    return BASE_ETH_PRICE

def extract_price_from_pool_data(pool, current_eth_price: float = None, altcoin_quantity: float = 1.0) -> Optional[float]:
    """Extract price from Uniswap V3 pool data - returns WETH amount for given altcoin quantity"""
    token0_price = float(pool["token0Price"]) if pool["token0Price"] else 0
    token1_price = float(pool["token1Price"]) if pool["token1Price"] else 0
    
    token0_symbol = pool["token0"]["symbol"]
    token1_symbol = pool["token1"]["symbol"]
    
    # Check if token0 is WETH and token1 is stablecoin (return ETH/USD price)
    if token0_symbol in ["WETH", "ETH"] and token1_symbol in ["USDT", "USDC"]:
        price = token1_price if token1_price > 1000 else (1.0 / token0_price if token0_price > 0 else None)
        if price and 1000 < price < 10000:
            return price
    # Check if token1 is WETH and token0 is stablecoin (return ETH/USD price)
    elif token1_symbol in ["WETH", "ETH"] and token0_symbol in ["USDT", "USDC"]:
        price = token0_price if token0_price > 1000 else (1.0 / token1_price if token1_price > 0 else None)
        if price and 1000 < price < 10000:
            return price
    # For altcoin/WETH pairs, calculate WETH amount for given altcoin quantity
    elif token0_symbol in ["WETH", "ETH"]:
        # WETH is token0, altcoin is token1
        # token0Price = altcoin per WETH, so WETH per altcoin = 1 / token0Price
        # WETH amount = altcoin_quantity / token0Price
        if token0_price > 0:
            weth_amount = altcoin_quantity * token0_price
            return weth_amount
    elif token1_symbol in ["WETH", "ETH"]:
        # WETH is token1, altcoin is token0
        # token1Price = altcoin per WETH, so WETH per altcoin = 1 / token1Price
        # WETH amount = altcoin_quantity / token1Price
        if token1_price > 0:
            weth_amount = altcoin_quantity * token1_price
            return weth_amount
    
    return None

def extract_price_from_pair_data(pair, current_eth_price: float = None, altcoin_quantity: float = 1.0) -> Optional[float]:
    """Extract price from Uniswap V2/SushiSwap pair data - returns WETH amount for given altcoin quantity"""
    token0_price = float(pair["token0Price"]) if pair["token0Price"] else 0
    token1_price = float(pair["token1Price"]) if pair["token1Price"] else 0
    
    token0_symbol = pair["token0"]["symbol"]  
    token1_symbol = pair["token1"]["symbol"]
    
    # Check if token0 is WETH and token1 is stablecoin (return ETH/USD price)
    if token0_symbol in ["WETH", "ETH"] and token1_symbol in ["USDT", "USDC"]:
        price = token0_price if token0_price > 1000 else (1.0 / token1_price if token1_price > 0 else None)
        if price and 1000 < price < 10000:
            return price
    # Check if token1 is WETH and token0 is stablecoin (return ETH/USD price)
    elif token1_symbol in ["WETH", "ETH"] and token0_symbol in ["USDT", "USDC"]:
        price = token1_price if token1_price > 1000 else (1.0 / token0_price if token0_price > 0 else None)
        if price and 1000 < price < 10000:
            return price
    # For altcoin/WETH pairs, calculate WETH amount for given altcoin quantity
    elif token0_symbol in ["WETH", "ETH"]:
        # WETH is token0, altcoin is token1
        # token0Price = altcoin per WETH, so WETH per altcoin = 1 / token0Price
        # WETH amount = altcoin_quantity / token0Price
        if token0_price > 0:
            weth_amount = altcoin_quantity * token0_price
            return weth_amount
    elif token1_symbol in ["WETH", "ETH"]:
        # WETH is token1, altcoin is token0
        # token1Price = altcoin per WETH, so WETH per altcoin = 1 / token1Price
        # WETH amount = altcoin_quantity / token1Price
        if token1_price > 0:
            weth_amount = altcoin_quantity * token1_price
            return weth_amount
            
    return None

def extract_eth_price_from_pairs(pairs) -> Optional[float]:
    """Extract ETH price from Uniswap V2/SushiSwap pair data"""
    for pair in pairs:
        token0 = pair["token0"]
        token1 = pair["token1"]
        token0_price = float(pair["token0Price"]) if pair["token0Price"] else 0
        token1_price = float(pair["token1Price"]) if pair["token1Price"] else 0
        
        # Check if token0 is WETH and token1 is stablecoin
        if token0["id"].lower() == WETH_ADDRESS.lower():
            if token1["id"].lower() in [USDT_ADDRESS.lower(), USDC_ADDRESS.lower()] or token1["symbol"] in ["USDT", "USDC"]:
                # WETH is token0, price in terms of stablecoin
                eth_price = token0_price if token0_price > 1000 else (1.0 / token1_price if token1_price > 0 else None)
                if eth_price and 1000 < eth_price < 10000:
                    print(f"✅ Found WETH/{token1['symbol']} pair: ${eth_price:.2f}")
                    return eth_price
                    
        # Check if token1 is WETH and token0 is stablecoin
        elif token1["id"].lower() == WETH_ADDRESS.lower():
            if token0["id"].lower() in [USDT_ADDRESS.lower(), USDC_ADDRESS.lower()] or token0["symbol"] in ["USDT", "USDC"]:
                # WETH is token1, price in terms of stablecoin
                eth_price = token1_price if token1_price > 1000 else (1.0 / token0_price if token0_price > 0 else None)
                if eth_price and 1000 < eth_price < 10000:
                    print(f"✅ Found {token0['symbol']}/WETH pair: ${eth_price:.2f}")
                    return eth_price
            
    return None

def extract_eth_price_from_pools(pools) -> Optional[float]:
    """Extract ETH price from Uniswap V3 pool data"""
    for pool in pools:
        token0 = pool["token0"]
        token1 = pool["token1"]
        token0_price = float(pool["token0Price"]) if pool["token0Price"] else 0
        token1_price = float(pool["token1Price"]) if pool["token1Price"] else 0
        
        # For Uniswap V3, the prices are often inversed 
        # If token0 is WETH and token1 is stablecoin, token1Price gives WETH price in stablecoin
        if token0["id"].lower() == WETH_ADDRESS.lower():
            if token1["id"].lower() in [USDT_ADDRESS.lower(), USDC_ADDRESS.lower()] or token1["symbol"] in ["USDT", "USDC"]:
                # token1Price should give us the WETH price in terms of the stablecoin
                eth_price = token1_price if token1_price > 1000 else (1.0 / token0_price if token0_price > 0 else None)
                if eth_price and 1000 < eth_price < 10000:
                    print(f"✅ Found WETH/{token1['symbol']} pool: ${eth_price:.2f}")
                    return eth_price
                    
        # If token1 is WETH and token0 is stablecoin, token0Price gives WETH price in stablecoin  
        elif token1["id"].lower() == WETH_ADDRESS.lower():
            if token0["id"].lower() in [USDT_ADDRESS.lower(), USDC_ADDRESS.lower()] or token0["symbol"] in ["USDT", "USDC"]:
                # token0Price should give us the WETH price in terms of the stablecoin
                eth_price = token0_price if token0_price > 1000 else (1.0 / token1_price if token1_price > 0 else None)
                if eth_price and 1000 < eth_price < 10000:
                    print(f"✅ Found {token0['symbol']}/WETH pool: ${eth_price:.2f}")
                    return eth_price
            
    return None

@app.get("/prices")
async def get_prices(response: Response) -> Dict[str, Any]:
    # Add cache-busting headers
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    """Get ETH buy/sell prices from pools defined in pooladdress.txt"""
    try:
        # Get current ETH price for calculations
        current_eth_price = await get_current_eth_price()
        
        # Load pool configurations from file
        pool_configs = read_pool_addresses()
        
        if not pool_configs:
            print("⚠️ No pool configurations found, using fallback")
            fallback_data = await get_fallback_prices_with_base(current_eth_price)
            return {
                "prices": fallback_data,
                "blocks": {},
                "data_source": "fallback",
                "timestamp": int(time.time())
            }
        
        # Group pools by DEX type
        pools_by_dex = {}
        for pool in pool_configs:
            if pool.dex_type not in pools_by_dex:
                pools_by_dex[pool.dex_type] = []
            pools_by_dex[pool.dex_type].append(pool)
        
        # Create tasks for each DEX type
        tasks = []
        dex_types = []
        
        for dex_type, pools in pools_by_dex.items():
            endpoint = SUBGRAPH_ENDPOINTS.get(dex_type)
            if not endpoint:
                print(f"⚠️ No endpoint configured for {dex_type}")
                continue
                
            addresses = [pool.address for pool in pools]
            query = create_pool_specific_query(addresses, dex_type)
            
            tasks.append(fetch_pool_data_from_subgraph(dex_type, endpoint, query, pools, current_eth_price))
            dex_types.append(dex_type)
        
        # Execute all queries in parallel
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        prices = {}
        block_numbers = {}
        successful_fetches = 0
        
        for i, result in enumerate(results):
            dex_type = dex_types[i]
            
            if isinstance(result, Exception):
                print(f"❌ Exception for {dex_type}: {result}")
                continue
            
            if result is None:
                continue
            
            # Parse result tuple (pool_data, block_info)
            pool_data, block_info = result
            successful_fetches += 1
            
            # Store block information for this DEX type
            if block_info:
                block_numbers[dex_type] = block_info
            
            # Process each pool's data
            for pool_address, pool_info in pool_data.items():
                weth_amount = pool_info["weth_amount"]
                altcoin_quantity = pool_info["altcoin_quantity"]
                pool_name = pool_info["pool_name"]
                
                # Calculate realistic spreads based on DEX type
                if dex_type in ["uniswap_v3", "sushiswap_v3"]:
                    spread = 0.001  # 0.1% spread (most efficient)
                elif dex_type == "sushiswap_v2":
                    spread = 0.003  # 0.3% spread
                else:  # uniswap_v2
                    spread = 0.002  # 0.2% spread
                
                # Calculate buy (ask) and sell (bid) WETH amounts
                buy_weth = weth_amount * (1 - spread/2)  # Less WETH when buying (worse rate)
                sell_weth = weth_amount * (1 + spread/2)  # More WETH when selling (better rate)
                
                # Use appropriate decimal places for WETH amounts
                decimal_places = 8 if weth_amount < 1 else 6 if weth_amount < 10 else 4
                
                prices[pool_address] = {
                    "buy_weth": round(buy_weth, decimal_places),      # WETH you get when selling altcoins (worse rate)
                    "sell_weth": round(sell_weth, decimal_places),    # WETH you get when buying altcoins (better rate)
                    "mid_weth": round(weth_amount, decimal_places),   # Mid WETH amount
                    "altcoin_quantity": altcoin_quantity,
                    "spread": round(spread * 100, 1),
                    "dex_type": dex_type,
                    "address": pool_info["address"],
                    "pool_name": pool_name,
                    "token0": pool_info["token0"],
                    "token1": pool_info["token1"],
                    "tvl": pool_info["tvl"]
                }
                
                block_str = f" (Block: {block_info['number']})" if block_info else ""
                print(f"✅ {pool_name} ({dex_type}): {altcoin_quantity} → {weth_amount:.6f} WETH{block_str}")
        
        # If no prices were fetched successfully, use fallback
        if successful_fetches == 0:
            print("⚠️ No prices fetched from The Graph, using fallback")
            fallback_data = await get_fallback_prices_with_base(current_eth_price)
            return {
                "prices": fallback_data,
                "blocks": {},
                "data_source": "fallback",
                "timestamp": int(time.time())
            }
        
        return {
            "prices": prices,
            "blocks": block_numbers,
            "data_source": "the_graph",
            "timestamp": int(time.time())
        }
        
    except Exception as e:
        print(f"Error in get_prices: {e}")
        fallback_data = get_fallback_prices()
        return {
            "prices": fallback_data, 
            "blocks": {},
            "data_source": "fallback"
        }

async def get_coingecko_price() -> float:
    """Get current ETH price from CoinGecko as base price"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://api.coingecko.com/api/v3/simple/price?ids=ethereum&vs_currencies=usd",
                timeout=5.0
            )
            if response.status_code == 200:
                data = response.json()
                price = float(data["ethereum"]["usd"])
                print(f"📈 Current ETH price from CoinGecko: ${price:.2f}")
                return price
    except Exception as e:
        print(f"CoinGecko error: {e}")
    
    return BASE_ETH_PRICE

async def get_fallback_prices_with_base(base_price: float) -> Dict[str, Dict[str, float]]:
    """Generate realistic fallback prices with small variations between DEXes"""
    import random
    
    # Simulate realistic DEX price differences
    base_prices = {
        "sushiswap_v2": base_price * random.uniform(0.998, 1.002),  # ±0.2% variation
        "sushiswap_v3": base_price * random.uniform(0.9995, 1.0005), # ±0.05% variation
        "uniswap_v2": base_price * random.uniform(0.999, 1.001), # ±0.1% variation  
        "uniswap_v3": base_price * random.uniform(0.9995, 1.0005) # ±0.05% variation (most efficient)
    }
    
    fallback_prices = {}
    for dex in ["sushiswap_v2", "sushiswap_v3", "uniswap_v2", "uniswap_v3"]:
        # Different spreads for each DEX
        if dex == "sushiswap_v2":
            spread = 0.003  # 0.3% spread
        elif dex == "uniswap_v2":
            spread = 0.002  # 0.2% spread
        else:  # uniswap_v3 or sushiswap_v3
            spread = 0.001  # 0.1% spread (most efficient)
            
        mid_price = base_prices[dex]
        
        fallback_prices[dex] = {
            "buy": round(mid_price * (1 + spread/2), 2),
            "sell": round(mid_price * (1 - spread/2), 2),
            "mid": round(mid_price, 2),
            "spread": round(spread * 100, 1)
        }
    
    print(f"💡 Using enhanced fallback prices based on ${base_price:.2f} with realistic DEX variations")
    return fallback_prices

def get_fallback_prices() -> Dict[str, Dict[str, float]]:
    """Generate fallback prices using base price"""
    import random
    
    base_prices = {
        "sushiswap_v2": BASE_ETH_PRICE * random.uniform(0.998, 1.002),
        "sushiswap_v3": BASE_ETH_PRICE * random.uniform(0.9995, 1.0005),
        "uniswap_v2": BASE_ETH_PRICE * random.uniform(0.999, 1.001),
        "uniswap_v3": BASE_ETH_PRICE * random.uniform(0.9995, 1.0005)
    }
    
    fallback_prices = {}
    for dex in ["sushiswap_v2", "sushiswap_v3", "uniswap_v2", "uniswap_v3"]:
        spread = 0.003 if dex == "sushiswap_v2" else (0.002 if dex == "uniswap_v2" else 0.001)
        mid_price = base_prices[dex]
        
        fallback_prices[dex] = {
            "buy": round(mid_price * (1 + spread/2), 2),
            "sell": round(mid_price * (1 - spread/2), 2),
            "mid": round(mid_price, 2),
            "spread": round(spread * 100, 1)
        }
    
    print(f"💡 Using fallback prices with realistic variations")
    return fallback_prices

@app.get("/")
async def root():
    return {"message": "DEX Price Fetcher API", "status": "running"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)