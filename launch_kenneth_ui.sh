#!/bin/bash

# Kenneth RF Live Dashboard Launcher
# Starts WebSocket server and opens dashboard

echo "🚀 KENNETH RF DIGITAL FORENSICS SYSTEM"
echo "📡 Starting WebSocket Server..."
echo "=================================="

# Check if required packages are installed
if ! python3 -c "import fastapi" 2>/dev/null; then
    echo "⚠️  Installing required packages..."
    pip3 install fastapi uvicorn websockets numpy
fi

# Kill any existing server on port 8000
lsof -ti:8000 | xargs kill -9 2>/dev/null

# Start the WebSocket server in background
echo "Starting Kenneth WebSocket Server on port 8000..."
python3 kenneth_websocket_server.py &
SERVER_PID=$!

# Wait for server to start
sleep 2

# Open the dashboard in default browser
echo "🎯 Opening Kenneth Live Dashboard..."
open kenneth_live_dashboard.html

echo ""
echo "✅ Kenneth System Running!"
echo "=================================="
echo "📡 WebSocket Server: ws://localhost:8000/ws"
echo "🎨 Dashboard: kenneth_live_dashboard.html"
echo "🛑 To stop: Press Ctrl+C"
echo ""
echo "From Malta, we protect the Mediterranean 🇲🇹"
echo ""

# Keep script running and handle shutdown
trap "echo '🛑 Shutting down Kenneth...'; kill $SERVER_PID 2>/dev/null; exit" INT TERM

# Wait for server process
wait $SERVER_PID