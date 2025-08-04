# Troubleshooting Guide

This guide helps you diagnose and fix common issues with the DEX Price Fetcher.

## Quick Diagnosis Commands

### Check System Status

```bash
# Backend health
curl http://localhost:8000/health

# Check if backend is running
ps aux | grep python

# Check port usage
sudo lsof -i :8000
sudo lsof -i :5173

# Test API endpoint
curl -s http://localhost:8000/prices | jq '.data_source'
```

### Check Logs

```bash
# Backend logs (if running with systemd)
sudo journalctl -u dex-fetcher -f

# Direct Python execution logs
python main.py 2>&1 | tee backend.log

# Frontend development logs
cd frontend && npm run dev 2>&1 | tee frontend.log
```

## Common Issues and Solutions

### 1. "No pools configured" Error

**Symptoms:**
- Frontend shows "No pools configured"
- API returns empty `prices` object
- Console shows: `⚠️ No pool configurations found`

**Diagnosis:**
```bash
# Check if pooladdress.txt exists
ls -la pooladdress.txt

# Check file contents
cat pooladdress.txt

# Test pool loading
python -c "
from main import read_pool_addresses
pools = read_pool_addresses()
print(f'Loaded {len(pools)} pools')
for p in pools: print(f'  {p.name}: {p.dex_type} - {p.address}')
"
```

**Solutions:**

1. **File doesn't exist:**
   ```bash
   # Create pooladdress.txt with sample configuration
   cat > pooladdress.txt << EOF
   # Sample configuration
   uniswap_v2:0xA2b04F8133fC25887A436812eaE384e32A8A84F2:COTI:10000
   EOF
   ```

2. **Invalid format:**
   ```bash
   # Check for common format errors
   grep -n "^[^#]" pooladdress.txt | head -5
   
   # Fix format: dex_type:pool_address:pool_name:quantity
   # Correct: uniswap_v2:0x1234...:token:1000
   # Wrong: uniswap_v2,0x1234...,token,1000
   ```

3. **Unsupported DEX type:**
   ```
   # Valid DEX types only:
   uniswap_v2, uniswap_v3, sushiswap_v2, sushiswap_v3
   ```

### 2. "Fallback Data" Instead of Real Data

**Symptoms:**
- `data_source: "fallback"` in API response
- Console shows: `⚠️ No prices fetched from The Graph, using fallback`
- Missing block information

**Diagnosis:**
```bash
# Test The Graph API key
export GRAPH_API_KEY="your_key_here"
curl -X POST "https://gateway.thegraph.com/api/$GRAPH_API_KEY/subgraphs/id/5zvR82QoaXYFyDEKLZ9t6v9adgnptxYpKpSbxtgVENFV" \
  -H "Content-Type: application/json" \
  -d '{"query": "{ _meta { block { number } } }"}'

# Test specific pool query
python -c "
from main import *
import asyncio
pools = read_pool_addresses()
if pools:
    pool = pools[0]
    query = create_pool_specific_query([pool.address], pool.dex_type)
    print('Query:', query)
"
```

**Solutions:**

1. **Invalid API key:**
   ```python
   # Update GRAPH_API_KEY in main.py
   GRAPH_API_KEY = "your_actual_api_key_here"
   ```

2. **Invalid pool addresses:**
   ```bash
   # Verify pool exists on Etherscan
   # Check address format: 42 characters, starts with 0x
   # Ensure address is lowercase
   ```

3. **Subgraph issues:**
   ```bash
   # Test individual subgraph endpoints
   curl -X POST "https://gateway.thegraph.com/api/YOUR_KEY/subgraphs/id/SUBGRAPH_ID" \
     -H "Content-Type: application/json" \
     -d '{"query": "{ _meta { block { number } } }"}'
   ```

### 3. Frontend Not Loading

**Symptoms:**
- White screen or loading forever
- Browser console errors
- Network errors in developer tools

**Diagnosis:**
```bash
# Check if frontend server is running
curl http://localhost:5173

# Check backend connectivity from frontend
curl http://localhost:8000/prices

# Browser console (F12) - look for:
# - CORS errors
# - Network errors
# - JavaScript errors
```

**Solutions:**

1. **Backend not running:**
   ```bash
   # Start backend first
   python main.py
   ```

2. **CORS errors:**
   ```python
   # Check CORS configuration in main.py
   app.add_middleware(
       CORSMiddleware,
       allow_origins=["*"],  # Should allow localhost:5173
       allow_credentials=True,
       allow_methods=["*"],
       allow_headers=["*"],
   )
   ```

3. **Wrong API URL:**
   ```javascript
   // Check API_BASE_URL in frontend/src/App.jsx
   const API_BASE_URL = 'http://localhost:8000'  // Should match backend
   ```

### 4. "Connection Error" or Timeout Issues

**Symptoms:**
- Intermittent data loading
- Console shows: `Error fetching from uniswap_v3: timeout`
- Long response times

**Diagnosis:**
```bash
# Test network connectivity
ping google.com

# Test The Graph endpoint
time curl -X POST "https://gateway.thegraph.com/api/YOUR_KEY/subgraphs/id/5zvR82QoaXYFyDEKLZ9t6v9adgnptxYpKpSbxtgVENFV" \
  -H "Content-Type: application/json" \
  -d '{"query": "{ _meta { block { number } } }"}'

# Check for rate limiting
curl -I "https://gateway.thegraph.com/api/YOUR_KEY/subgraphs/id/5zvR82QoaXYFyDEKLZ9t6v9adgnptxYpKpSbxtgVENFV"
```

**Solutions:**

1. **Increase timeout:**
   ```python
   # In main.py, increase timeout
   async with httpx.AsyncClient() as client:
       response = await client.post(
           endpoint,
           json={"query": query},
           timeout=30.0  # Increase from 15.0
       )
   ```

2. **Rate limiting:**
   ```python
   # Add delay between requests
   import asyncio
   await asyncio.sleep(0.1)  # 100ms delay
   ```

3. **Network issues:**
   ```bash
   # Check DNS resolution
   nslookup gateway.thegraph.com
   
   # Try different DNS
   echo "nameserver 8.8.8.8" | sudo tee /etc/resolv.conf
   ```

### 5. Pool Data Not Updating

**Symptoms:**
- Same data shown for long periods
- Timestamps not changing
- Block numbers not updating

**Diagnosis:**
```bash
# Check if auto-refresh is working
curl -s http://localhost:8000/prices | jq '.timestamp'
sleep 10
curl -s http://localhost:8000/prices | jq '.timestamp'

# Check for caching issues
curl -H "Cache-Control: no-cache" http://localhost:8000/prices
```

**Solutions:**

1. **Browser caching:**
   ```bash
   # Hard refresh browser: Ctrl+Shift+R
   # Or disable cache in DevTools (F12 -> Network tab -> Disable cache)
   ```

2. **API caching:**
   ```python
   # Ensure cache-busting headers in main.py
   response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
   response.headers["Pragma"] = "no-cache"
   response.headers["Expires"] = "0"
   ```

3. **Frontend not refreshing:**
   ```javascript
   // Check auto-refresh in App.jsx
   useEffect(() => {
       fetchPrices()
       const interval = setInterval(fetchPrices, 5000)  // Should be 5000ms
       return () => clearInterval(interval)
   }, [])
   ```

### 6. Price Calculation Errors

**Symptoms:**
- Unrealistic price values (too high/low)
- NaN or undefined values
- Negative WETH amounts

**Diagnosis:**
```bash
# Check token price data from subgraph
python -c "
from main import *
import asyncio

async def test_pool():
    pools = read_pool_addresses()
    if pools:
        pool = pools[0]
        endpoint = SUBGRAPH_ENDPOINTS[pool.dex_type]
        query = create_pool_specific_query([pool.address], pool.dex_type)
        result = await fetch_pool_data_from_subgraph(pool.dex_type, endpoint, query, [pool])
        print('Result:', result)

asyncio.run(test_pool())
"
```

**Solutions:**

1. **Token order issues:**
   ```python
   # Check token0/token1 order in price calculation
   # WETH should be correctly identified
   if token0_symbol in ["WETH", "ETH"]:
       # WETH is token0, calculate accordingly
   elif token1_symbol in ["WETH", "ETH"]:
       # WETH is token1, calculate accordingly
   ```

2. **Invalid pool data:**
   ```python
   # Add validation in extract_price_from_pool_data
   if not pool["token0Price"] or not pool["token1Price"]:
       print(f"Invalid price data for pool {pool['id']}")
       return None
   ```

3. **Decimal precision:**
   ```python
   # Handle very small or large numbers
   if weth_amount < 1e-10 or weth_amount > 1e10:
       print(f"Suspicious weth_amount: {weth_amount}")
       return None
   ```

### 7. High Memory/CPU Usage

**Symptoms:**
- System becoming slow
- High memory usage in Task Manager/htop
- Process killed by system

**Diagnosis:**
```bash
# Monitor resource usage
htop
ps aux | grep python
ps aux | grep node

# Check memory usage over time
watch -n 5 'ps -p $(pgrep python) -o pid,ppid,cmd,%mem,%cpu'
```

**Solutions:**

1. **Memory leaks:**
   ```python
   # Ensure proper cleanup of HTTP clients
   async with httpx.AsyncClient() as client:
       # Use context manager for automatic cleanup
   ```

2. **Too many pools:**
   ```bash
   # Reduce number of pools in pooladdress.txt
   # Start with 5-10 pools max
   ```

3. **Infinite loops:**
   ```python
   # Add timeouts and limits
   for attempt in range(3):  # Max 3 retries
       try:
           # ... network request
           break
       except Exception as e:
           if attempt == 2:
               raise e
           await asyncio.sleep(1)
   ```

## Error Messages Guide

### Backend Error Messages

| Error Message | Cause | Solution |
|---------------|-------|----------|
| `⚠️ Pool address file pooladdress.txt not found` | Missing config file | Create `pooladdress.txt` |
| `⚠️ Invalid format on line X` | Wrong file format | Fix line format: `dex:address:name:qty` |
| `⚠️ Unsupported DEX type 'X'` | Invalid DEX type | Use: `uniswap_v2`, `uniswap_v3`, `sushiswap_v2`, `sushiswap_v3` |
| `⚠️ Invalid address format` | Bad Ethereum address | Use 42-char hex address with `0x` prefix |
| `❌ GraphQL error for X` | Subgraph query failed | Check API key and subgraph availability |
| `Error fetching from X: timeout` | Network timeout | Increase timeout or check connectivity |
| `CoinGecko error: X` | ETH price fetch failed | Check internet connection |

### Frontend Error Messages

| Error Message | Cause | Solution |
|---------------|-------|----------|
| `Failed to fetch prices` | Backend unavailable | Start backend on port 8000 |
| `Network Error` | CORS or connectivity | Check CORS settings |
| `Loading...` (forever) | API timeout | Check backend response time |
| White screen | JavaScript error | Check browser console (F12) |

## Performance Troubleshooting

### Slow Response Times

1. **Check query complexity:**
   ```python
   # Limit number of pools in single query
   MAX_POOLS_PER_QUERY = 10
   ```

2. **Profile the application:**
   ```python
   import time
   start_time = time.time()
   # ... your code
   print(f"Operation took {time.time() - start_time:.2f} seconds")
   ```

3. **Network optimization:**
   ```python
   # Use connection pooling
   async with httpx.AsyncClient(
       limits=httpx.Limits(max_keepalive_connections=5)
   ) as client:
       # Reuse connections
   ```

### High Resource Usage

1. **Memory profiling:**
   ```bash
   pip install memory-profiler
   python -m memory_profiler main.py
   ```

2. **CPU profiling:**
   ```bash
   pip install py-spy
   py-spy top --pid $(pgrep python)
   ```

## Development Troubleshooting

### Hot Reload Not Working

```bash
# Frontend hot reload
cd frontend
rm -rf node_modules
npm install
npm run dev

# Backend auto-reload
pip install watchdog
uvicorn main:app --reload
```

### Dependencies Issues

```bash
# Backend dependencies
pip install --upgrade pip
pip install -r requirements.txt --force-reinstall

# Frontend dependencies
cd frontend
rm package-lock.json
rm -rf node_modules
npm install
```

### Port Conflicts

```bash
# Find process using port
sudo lsof -i :8000
sudo kill -9 <PID>

# Or use different ports
python main.py --port 8001
npm run dev -- --port 5174
```

## Getting Help

### Collecting Debug Information

Before seeking help, collect this information:

```bash
# System info
uname -a
python --version
node --version

# Application info
git log --oneline -5
ls -la pooladdress.txt
head pooladdress.txt

# Error logs
tail -50 /var/log/dex-fetcher.log

# API test
curl -v http://localhost:8000/health
curl -s http://localhost:8000/prices | jq keys
```

### Log Analysis

1. **Enable debug logging:**
   ```python
   import logging
   logging.basicConfig(level=logging.DEBUG)
   ```

2. **Structured error reporting:**
   ```python
   try:
       # ... your code
   except Exception as e:
       print(f"Error in function_name: {e}")
       print(f"Pool: {pool.name}, DEX: {pool.dex_type}")
       print(f"Query: {query}")
       raise
   ```

### Useful Debug Commands

```bash
# Test individual components
python -c "from main import read_pool_addresses; print(read_pool_addresses())"
python -c "from main import get_current_eth_price; import asyncio; print(asyncio.run(get_current_eth_price()))"

# Network debugging
dig gateway.thegraph.com
traceroute gateway.thegraph.com
curl -I https://api.coingecko.com/api/v3/ping

# File permissions
ls -la main.py pooladdress.txt
stat pooladdress.txt
```

### When to Restart Services

Restart when you see:
- Memory usage constantly increasing
- Response times getting slower
- "Too many open files" errors
- Database connection errors
- Stale data that won't refresh

```bash
# Restart commands
sudo systemctl restart dex-fetcher
docker-compose restart
pm2 restart dex-fetcher
```

Remember: When troubleshooting, always check the simplest things first (is it running? are files present? is network working?) before diving into complex debugging.