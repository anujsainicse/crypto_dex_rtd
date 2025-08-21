import React, { useState, useEffect } from 'react'
import axios from 'axios'

const API_BASE_URL = 'http://localhost:8000'

function PriceCard({ poolName, priceData, blockInfo, isLoading }) {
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

  const dexType = priceData?.dex_type || 'unknown'
  const colorScheme = dexColors[dexType] || 'from-gray-500 to-gray-600'

  return (
    <div className={`relative p-6 rounded-xl shadow-lg bg-gradient-to-br ${colorScheme} text-white transform transition-all duration-300 hover:scale-105`}>
      
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-xl font-bold">{poolName}</h3>
          <div className="text-sm opacity-75">{dexNames[dexType] || dexType}</div>
        </div>
        <div className="text-right">
          <div className="text-sm opacity-75">
            {priceData ? `${priceData.token0}/${priceData.token1}` : 'ETH/USDT'}
          </div>
          {blockInfo && (
            <div className="text-xs opacity-60">
              Block #{blockInfo.number.toLocaleString()}
            </div>
          )}
          {priceData?.address && (
            <div className="text-xs opacity-50 mt-1">
              {priceData.address.slice(0, 6)}...{priceData.address.slice(-4)}
            </div>
          )}
        </div>
      </div>
      
      <div className="space-y-3">
        {isLoading ? (
          <div className="animate-pulse">
            <div className="h-6 bg-white bg-opacity-30 rounded mb-2"></div>
            <div className="h-6 bg-white bg-opacity-30 rounded mb-2"></div>
            <div className="text-sm opacity-75 text-center">Loading...</div>
          </div>
        ) : priceData ? (
          <>
            {/* Altcoin Input */}
            <div className="bg-white bg-opacity-20 rounded-lg p-3">
              <div className="flex justify-between items-center">
                <span className="text-sm font-medium opacity-90">Input Amount</span>
                <span className="text-lg font-bold">
                  {priceData.altcoin_quantity?.toLocaleString()} {priceData.token0 === 'WETH' ? priceData.token1 : priceData.token0}
                </span>
              </div>
            </div>

            {/* Buy WETH (when selling altcoins) */}
            <div className="bg-white bg-opacity-20 rounded-lg p-3">
              <div className="flex justify-between items-center">
                <span className="text-sm font-medium opacity-90">You Get (Sell)</span>
                <span className="text-lg font-bold">
                  {priceData.buy_weth?.toFixed(6)} WETH
                </span>
              </div>
            </div>
            
            {/* Sell WETH (when buying altcoins) */}
            <div className="bg-white bg-opacity-20 rounded-lg p-3">
              <div className="flex justify-between items-center">
                <span className="text-sm font-medium opacity-90">You Get (Buy)</span>
                <span className="text-lg font-bold">
                  {priceData.sell_weth?.toFixed(6)} WETH
                </span>
              </div>
            </div>
            
            {/* Spread Info */}
            <div className="text-center pt-2 border-t border-white border-opacity-30">
              <div className="text-xs opacity-75">
                Spread: {priceData.spread}% | Mid: {priceData.mid_weth?.toFixed(6)} WETH
              </div>
              {priceData?.tvl && (
                <div className="text-xs opacity-60 mt-1">
                  TVL: ${(priceData.tvl / 1000000).toFixed(1)}M
                </div>
              )}
            </div>
          </>
        ) : (
          <div className="text-red-200 text-center">
            <div className="text-lg font-semibold">Error</div>
            <div className="text-sm">Failed to fetch</div>
          </div>
        )}
      </div>
    </div>
  )
}

function App() {
  const [prices, setPrices] = useState({})
  const [blocks, setBlocks] = useState({})
  const [dataSource, setDataSource] = useState('unknown')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [lastUpdate, setLastUpdate] = useState(null)

  const fetchPrices = async () => {
    setLoading(true)
    setError(null)
    
    try {
      const response = await axios.get(`${API_BASE_URL}/prices`, {
        timeout: 10000, // 10 second timeout
        headers: {
          'Accept': 'application/json',
        }
      })
      const data = response.data
      
      // Handle new API response format
      if (data.prices) {
        setPrices(data.prices)
        setBlocks(data.blocks || {})
        setDataSource(data.data_source || 'unknown')
      } else {
        // Fallback for old format
        setPrices(data)
        setBlocks({})
        setDataSource('legacy')
      }
      
      setLastUpdate(new Date())
      setError(null) // Clear any previous errors
    } catch (err) {
      // Enhanced error handling
      let errorMessage = 'Failed to fetch prices'
      
      if (err.code === 'ECONNABORTED') {
        errorMessage = 'Request timeout - server took too long to respond'
      } else if (err.response) {
        // Server responded with error
        if (err.response.status === 429) {
          errorMessage = 'Too many requests - please wait a moment'
        } else if (err.response.status === 500) {
          errorMessage = 'Server error - please try again later'
        } else if (err.response.data?.error) {
          errorMessage = err.response.data.error
        } else if (err.response.data?.detail) {
          errorMessage = err.response.data.detail
        }
      } else if (err.request) {
        // Request made but no response
        errorMessage = 'Cannot connect to server - please check if backend is running'
      }
      
      setError(errorMessage)
      console.error('Error fetching prices:', err)
      
      // Don't clear existing data on error - keep showing stale data
      // This provides better UX during temporary failures
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchPrices()
    const interval = setInterval(fetchPrices, 5000)
    return () => clearInterval(interval)
  }, [])


  // Helper function to format block timestamp
  const formatBlockTime = (timestamp) => {
    const date = new Date(timestamp * 1000)
    return date.toLocaleTimeString()
  }

  // Get latest block number across all DEX types
  const getLatestBlock = () => {
    const blockNumbers = Object.values(blocks).map(b => b?.number).filter(Boolean)
    return blockNumbers.length > 0 ? Math.max(...blockNumbers) : null
  }

  // Get block info for a specific pool based on its DEX type
  const getBlockInfoForPool = (poolData) => {
    if (!poolData?.dex_type) return null
    return blocks[poolData.dex_type] || null
  }

  const latestBlock = getLatestBlock()

  return (
    <div className="min-h-screen bg-gray-100 py-8">
      <div className="container mx-auto px-4">
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold text-gray-800 mb-2">
            WETH Exchange Calculator
          </h1>
          <p className="text-gray-600 mb-4">
            Calculate WETH output for your specified altcoin quantities
          </p>
          
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-4">
            {lastUpdate && (
              <div className="inline-flex items-center gap-2 bg-white px-4 py-2 rounded-full shadow-sm">
                <div className={`w-2 h-2 rounded-full ${loading ? 'bg-yellow-400 animate-pulse' : 'bg-green-400'}`}></div>
                <span className="text-sm text-gray-600">
                  Last updated: {lastUpdate.toLocaleTimeString()}
                </span>
              </div>
            )}
            
            {latestBlock && (
              <div className="inline-flex items-center gap-2 bg-blue-50 px-4 py-2 rounded-full shadow-sm border border-blue-200">
                <div className="w-2 h-2 rounded-full bg-blue-500"></div>
                <span className="text-sm text-blue-700 font-medium">
                  Block: #{latestBlock.toLocaleString()}
                </span>
              </div>
            )}
            
            <div className={`inline-flex items-center gap-2 px-4 py-2 rounded-full shadow-sm ${
              dataSource === 'the_graph' ? 'bg-green-50 border border-green-200' : 'bg-orange-50 border border-orange-200'
            }`}>
              <div className={`w-2 h-2 rounded-full ${
                dataSource === 'the_graph' ? 'bg-green-500' : 'bg-orange-500'
              }`}></div>
              <span className={`text-sm font-medium ${
                dataSource === 'the_graph' ? 'text-green-700' : 'text-orange-700'
              }`}>
                {dataSource === 'the_graph' ? 'The Graph' : 'Fallback Data'}
              </span>
            </div>
          </div>
        </div>

        {error && (
          <div className="max-w-md mx-auto mb-6 p-4 bg-red-100 border border-red-300 text-red-700 rounded-lg text-center">
            <div className="font-semibold">Error</div>
            <div className="text-sm">{error}</div>
            <button 
              onClick={fetchPrices}
              className="mt-2 px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700 transition-colors"
            >
              Retry
            </button>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 max-w-6xl mx-auto">
          {Object.entries(prices).map(([poolAddress, priceData]) => (
            <PriceCard
              key={poolAddress}
              poolName={priceData.pool_name || 'Unknown'}
              priceData={priceData}
              blockInfo={getBlockInfoForPool(priceData)}
              isLoading={loading && !priceData}
            />
          ))}
        </div>

        {Object.keys(prices).length === 0 && !loading && (
          <div className="text-center py-12">
            <div className="text-gray-500 text-lg mb-2">No pools configured</div>
            <div className="text-gray-400 text-sm">
              Please add pool addresses to pooladdress.txt file
            </div>
          </div>
        )}


        <div className="text-center mt-8 text-gray-500 text-sm">
          <p>Exchange rates update automatically every 5 seconds</p>
          <p>Configure quantities in pooladdress.txt • Data from The Graph Protocol</p>
        </div>
      </div>
    </div>
  )
}

export default App