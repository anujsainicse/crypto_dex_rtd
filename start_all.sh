#!/bin/bash
# Start script for DEX Price Fetcher

echo "🚀 Starting DEX Price Fetcher..."
echo "================================"

# Kill any existing processes on ports
echo "📍 Cleaning up existing processes..."
lsof -ti:8000 | xargs kill -9 2>/dev/null
lsof -ti:5173 | xargs kill -9 2>/dev/null
sleep 2

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found!"
    echo "Creating from template..."
    cp .env.example .env
    echo "Please update .env with your API key and run again."
    exit 1
fi

# Check for API key
if grep -q "your_graph_api_key_here" .env; then
    echo "⚠️  Please update GRAPH_API_KEY in .env file!"
    exit 1
fi

# Start backend
echo ""
echo "🔧 Starting backend server..."
python main.py &
BACKEND_PID=$!
echo "Backend PID: $BACKEND_PID"

# Wait for backend to start
sleep 3

# Test backend
echo ""
echo "🧪 Testing backend..."
if curl -s http://localhost:8000/health | grep -q "healthy"; then
    echo "✅ Backend is healthy!"
else
    echo "❌ Backend failed to start"
    kill $BACKEND_PID 2>/dev/null
    exit 1
fi

# Start frontend
echo ""
echo "🎨 Starting frontend..."
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..
echo "Frontend PID: $FRONTEND_PID"

# Wait for frontend
sleep 3

echo ""
echo "================================"
echo "✨ DEX Price Fetcher is running!"
echo ""
echo "📊 Backend:  http://localhost:8000"
echo "🖥️  Frontend: http://localhost:5173"
echo "📈 Prices:   http://localhost:8000/prices"
echo "🔍 Cache:    http://localhost:8000/cache/stats"
echo ""
echo "Press Ctrl+C to stop all services"
echo "================================"

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "🛑 Stopping services..."
    kill $BACKEND_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    lsof -ti:8000 | xargs kill -9 2>/dev/null
    lsof -ti:5173 | xargs kill -9 2>/dev/null
    echo "✅ All services stopped"
    exit 0
}

# Set up trap for clean exit
trap cleanup INT TERM

# Keep script running
wait