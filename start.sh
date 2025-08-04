#!/bin/bash

# DEX Fetcher Startup Script
# This script starts both the backend and frontend servers simultaneously

set -e

echo "🚀 Starting DEX Fetcher Application..."
echo "=================================="

# Function to cleanup background processes on exit
cleanup() {
    echo ""
    echo "🛑 Shutting down servers..."
    # Kill all child processes
    pkill -P $$ 2>/dev/null || true
    # Kill specific processes
    lsof -ti:8000 | xargs kill -9 2>/dev/null || true
    lsof -ti:5173 | xargs kill -9 2>/dev/null || true
    lsof -ti:5174 | xargs kill -9 2>/dev/null || true
    exit 0
}

# Set trap to cleanup on script exit
trap cleanup SIGINT SIGTERM EXIT

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 is not installed. Please install Python 3.8+ and try again."
    exit 1
fi

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is not installed. Please install Node.js 16+ and try again."
    exit 1
fi

# Check if npm is installed
if ! command -v npm &> /dev/null; then
    echo "❌ npm is not installed. Please install npm and try again."
    exit 1
fi

echo "✅ Prerequisites check passed"
echo ""

# Clean up any existing processes on our ports
echo "🧹 Cleaning up existing processes..."
lsof -ti:8000 | xargs kill -9 2>/dev/null || true
lsof -ti:5173 | xargs kill -9 2>/dev/null || true
lsof -ti:5174 | xargs kill -9 2>/dev/null || true
sleep 1

# Install Python dependencies if requirements.txt exists
if [ -f "requirements.txt" ]; then
    echo "📦 Installing Python dependencies..."
    python3 -m pip install -r requirements.txt > /dev/null 2>&1
    echo "✅ Python dependencies installed"
else
    echo "⚠️  requirements.txt not found, skipping Python dependency installation"
fi

# Install Node.js dependencies
echo "📦 Installing Node.js dependencies..."
cd frontend
if [ ! -d "node_modules" ]; then
    npm install > /dev/null 2>&1
    echo "✅ Node.js dependencies installed"
else
    echo "✅ Node.js dependencies already installed"
fi
cd ..

echo ""
echo "🚀 Starting servers..."
echo "======================"

# Start backend server in background
echo "🐍 Starting Python backend on http://localhost:8000..."
python3 main.py > backend.log 2>&1 &
BACKEND_PID=$!

# Wait for backend to be ready
echo "⏳ Waiting for backend to start..."
for i in {1..30}; do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo "✅ Backend is ready!"
        break
    fi
    sleep 1
    if [ $i -eq 30 ]; then
        echo "❌ Backend failed to start. Check backend.log for errors."
        cat backend.log
        exit 1
    fi
done

# Test the prices endpoint
echo "🧪 Testing prices API..."
PRICE_TEST=$(curl -s http://localhost:8000/prices)
if echo "$PRICE_TEST" | grep -q "prices\|fallback"; then
    echo "✅ Prices API is working!"
    # Show sample data
    echo "$PRICE_TEST" | jq -r '.data_source // "unknown"' | xargs -I {} echo "📊 Data source: {}"
else
    echo "⚠️  Prices API returned unexpected response"
fi

# Start frontend server in background
echo "⚛️  Starting React frontend..."
cd frontend
npm run dev > ../frontend.log 2>&1 &
FRONTEND_PID=$!
cd ..

# Wait for frontend to be ready
echo "⏳ Waiting for frontend to start..."
for i in {1..30}; do
    if curl -s http://localhost:5173 > /dev/null 2>&1 || curl -s http://localhost:5174 > /dev/null 2>&1; then
        FRONTEND_PORT=$(curl -s http://localhost:5173 > /dev/null 2>&1 && echo "5173" || echo "5174")
        echo "✅ Frontend is ready on port $FRONTEND_PORT!"
        break
    fi
    sleep 1
    if [ $i -eq 30 ]; then
        echo "⚠️  Frontend may still be starting. Check frontend.log for details."
        break
    fi
done

echo ""
echo "🎉 Application is running!"
echo "========================="
echo "🐍 Backend API: http://localhost:8000"
echo "⚛️  Frontend UI: http://localhost:${FRONTEND_PORT:-5173}"
echo "📊 API Health: http://localhost:8000/health"
echo "💰 Price Data: http://localhost:8000/prices"
echo ""
echo "🔍 Debugging info:"
echo "   - Backend logs: backend.log"
echo "   - Frontend logs: frontend.log"
echo ""
echo "💡 The frontend should automatically display live price data"
echo "🔄 Price data updates every 5 seconds"
echo "⏹️  Press Ctrl+C to stop both servers"
echo ""

# Wait for both processes
wait