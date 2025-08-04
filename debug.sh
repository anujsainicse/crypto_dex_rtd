#!/bin/bash

# Debug script for DEX Fetcher
echo "🔍 DEX Fetcher Debug Information"
echo "==============================="

echo ""
echo "📋 System Check:"
echo "  Python3: $(python3 --version 2>/dev/null || echo 'Not found')"
echo "  Node.js: $(node --version 2>/dev/null || echo 'Not found')"
echo "  npm: $(npm --version 2>/dev/null || echo 'Not found')"

echo ""
echo "🔌 Port Status:"
echo "  Port 8000 (Backend): $(lsof -ti:8000 > /dev/null && echo 'In use' || echo 'Available')"
echo "  Port 5173 (Frontend): $(lsof -ti:5173 > /dev/null && echo 'In use' || echo 'Available')"
echo "  Port 5174 (Frontend Alt): $(lsof -ti:5174 > /dev/null && echo 'In use' || echo 'Available')"

echo ""
echo "📁 File Check:"
echo "  main.py: $([ -f main.py ] && echo '✅ Found' || echo '❌ Missing')"
echo "  requirements.txt: $([ -f requirements.txt ] && echo '✅ Found' || echo '❌ Missing')"
echo "  pooladdress.txt: $([ -f pooladdress.txt ] && echo '✅ Found' || echo '❌ Missing')"
echo "  frontend/package.json: $([ -f frontend/package.json ] && echo '✅ Found' || echo '❌ Missing')"
echo "  frontend/node_modules: $([ -d frontend/node_modules ] && echo '✅ Found' || echo '❌ Missing')"

echo ""
echo "🌐 API Test:"
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo "  Backend Health: ✅ OK"
    
    echo "  Testing /prices endpoint..."
    PRICE_RESPONSE=$(curl -s http://localhost:8000/prices)
    if echo "$PRICE_RESPONSE" | jq . > /dev/null 2>&1; then
        echo "  Prices API: ✅ Valid JSON response"
        DATA_SOURCE=$(echo "$PRICE_RESPONSE" | jq -r '.data_source // "unknown"')
        PRICE_COUNT=$(echo "$PRICE_RESPONSE" | jq '.prices | length // 0')
        echo "  Data Source: $DATA_SOURCE"
        echo "  Price Entries: $PRICE_COUNT"
    else
        echo "  Prices API: ❌ Invalid JSON response"
        echo "  Response: $PRICE_RESPONSE"
    fi
else
    echo "  Backend Health: ❌ Not responding"
fi

if curl -s http://localhost:5173 > /dev/null 2>&1; then
    echo "  Frontend (5173): ✅ Responding"
elif curl -s http://localhost:5174 > /dev/null 2>&1; then
    echo "  Frontend (5174): ✅ Responding"
else
    echo "  Frontend: ❌ Not responding"
fi

echo ""
echo "📝 Log Files:"
if [ -f backend.log ]; then
    echo "  Backend Log (last 5 lines):"
    tail -5 backend.log | sed 's/^/    /'
else
    echo "  Backend Log: Not found"
fi

if [ -f frontend.log ]; then
    echo "  Frontend Log (last 5 lines):"
    tail -5 frontend.log | sed 's/^/    /'
else
    echo "  Frontend Log: Not found"
fi

echo ""
echo "🏥 Pool Configuration:"
if [ -f pooladdress.txt ]; then
    echo "  Pool count: $(grep -v '^#' pooladdress.txt | grep -v '^$' | wc -l | tr -d ' ')"
    echo "  Configured pools:"
    grep -v '^#' pooladdress.txt | grep -v '^$' | sed 's/^/    /'
else
    echo "  ❌ pooladdress.txt not found"
fi

echo ""
echo "💡 Next Steps:"
echo "  1. Run './start.sh' to start both servers"
echo "  2. Open http://localhost:5173 in your browser"
echo "  3. Check browser console for any JavaScript errors"
echo "  4. If issues persist, check the log files mentioned above"