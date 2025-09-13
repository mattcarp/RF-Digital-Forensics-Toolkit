#!/bin/bash
# RF SIGINT API Server Launcher
# Full-spectrum intelligence platform

clear
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║     🌐 RF DIGITAL FORENSICS API SERVER v2.0                 ║"
echo "║          Full-Spectrum SIGINT Platform                      ║"
echo "║            Coverage: 1 MHz - 6 GHz                          ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""
echo "📍 Location: Valletta, Malta"
echo "🏛️ Note: Thick 500-year-old walls may affect reception"
echo ""

# Check for HackRF
echo -n "🔌 Checking HackRF One... "
if hackrf_info &>/dev/null; then
    echo "✅ Connected!"
    hackrf_info | grep "Serial\|Firmware" | head -2
else
    echo "⚠️  Not detected (API will run in demo mode)"
fi
echo ""

# Check Python dependencies
echo "📦 Checking dependencies..."
missing_deps=""

python3 -c "import fastapi" 2>/dev/null || missing_deps="$missing_deps fastapi"
python3 -c "import uvicorn" 2>/dev/null || missing_deps="$missing_deps uvicorn"
python3 -c "import numpy" 2>/dev/null || missing_deps="$missing_deps numpy"

if [ -n "$missing_deps" ]; then
    echo "⚠️  Missing dependencies:$missing_deps"
    echo ""
    echo "Install with:"
    echo "  pip3 install -r requirements.txt"
    echo ""
    echo "Or quick install:"
    echo "  pip3 install fastapi uvicorn numpy"
    echo ""
    read -p "Install now? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        pip3 install fastapi uvicorn numpy websockets python-multipart
    else
        echo "Exiting..."
        exit 1
    fi
fi

echo "✅ Dependencies OK"
echo ""

# Start the server
echo "════════════════════════════════════════════════════════════════"
echo "🚀 STARTING API SERVER"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "📚 API Documentation will be available at:"
echo ""
echo "   🌐 Swagger UI:  http://localhost:8000/docs"
echo "   📖 ReDoc:       http://localhost:8000/redoc"
echo "   🔧 OpenAPI:     http://localhost:8000/openapi.json"
echo ""
echo "📡 Example API calls:"
echo ""
echo "   # Capture FM radio signal"
echo "   curl -X POST http://localhost:8000/capture/signal \\"
echo "     -H 'Content-Type: application/json' \\"
echo "     -d '{\"frequency\": 103700000, \"duration\": 5}'"
echo ""
echo "   # Scan spectrum"
echo "   curl -X POST http://localhost:8000/spectrum/scan \\"
echo "     -H 'Content-Type: application/json' \\"
echo "     -d '{\"start_freq\": 88000000, \"stop_freq\": 108000000}'"
echo ""
echo "   # Get AIS vessels"
echo "   curl http://localhost:8000/maritime/ais"
echo ""
echo "   # Track aircraft"
echo "   curl http://localhost:8000/aviation/adsb"
echo ""
echo "Press Ctrl+C to stop the server"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Launch with auto-reload for development
cd "$(dirname "$0")"
python3 -m uvicorn api_server:app --reload --host 0.0.0.0 --port 8000
