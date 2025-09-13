#!/bin/bash
# Kenneth OpenWebRX+ Docker Setup - RECOMMENDED APPROACH
# Much easier and more reliable than native installation on macOS

echo "============================================================"
echo "🐳 KENNETH OPENWEBRX+ DOCKER INSTALLATION"
echo "============================================================"
echo ""

# Check if Docker is installed
if command -v docker &> /dev/null; then
    echo "✅ Docker is installed"
    docker --version
else
    echo "❌ Docker not found!"
    echo "📦 Please install Docker Desktop for Mac:"
    echo "   https://www.docker.com/products/docker-desktop/"
    echo ""
    echo "After installing Docker Desktop:"
    echo "   1. Open Docker Desktop app"
    echo "   2. Wait for it to start"
    echo "   3. Run this script again"
    exit 1
fi

echo ""
echo "🚀 PULLING OPENWEBRX+ DOCKER IMAGE"
echo "----------------------------------------"

# Pull the latest OpenWebRX+ image
docker pull jketterl/openwebrx:latest

echo ""
echo "📁 CREATING KENNETH CONFIGURATION DIRECTORY"
echo "----------------------------------------"

# Create config directory
CONFIG_DIR="$HOME/kenneth-openwebrx-config"
mkdir -p "$CONFIG_DIR"

# Create initial configuration for Malta
cat > "$CONFIG_DIR/config_webrx.py" << 'EOF'
# Kenneth RF Forensics - Malta Configuration
# Location: Valletta, Malta (35.8989°N, 14.5146°E)

config = {
    "receiver_name": "Kenneth Malta SIGINT",
    "receiver_location": "Valletta, Malta",
    "receiver_gps": (35.8989, 14.5146),
    "receiver_asl": 50,
    "receiver_admin": "Kenneth RF Forensics <kenneth@malta-rf.local>",
    
    "waterfall_scheme": "turbo",  # Professional colors
    "fft_size": 4096,
    "waterfall_levels": {"min": -80, "max": -20},
    
    "sdrs": {
        "hackrf": {
            "name": "HackRF One - Malta Operations",
            "type": "hackrf",
            "ppm": 0,
            "profiles": {
                "Marine_Emergency": {
                    "name": "Marine VHF Emergency",
                    "center_freq": 156800000,
                    "samp_rate": 2400000,
                    "start_freq": 156800000,
                    "start_mod": "nfm",
                    "rf_gain": 30,
                },
                "Aviation": {
                    "name": "Aviation Band",  
                    "center_freq": 121500000,
                    "samp_rate": 2400000,
                    "start_freq": 121500000,
                    "start_mod": "am",
                    "rf_gain": 35,
                },
                "Malta_FM": {
                    "name": "Malta FM Broadcast",
                    "center_freq": 98000000,
                    "samp_rate": 2400000,
                    "start_freq": 89700000,
                    "start_mod": "wfm",
                    "rf_gain": 40,
                },
                "AIS_Ships": {
                    "name": "AIS Ship Tracking",
                    "center_freq": 162000000,
                    "samp_rate": 2400000,
                    "start_freq": 161975000,
                    "start_mod": "nfm",
                    "rf_gain": 45,
                }
            },
        },
    },
    
    "services": {
        "ais": True,
        "packet": True,
        "pocsag": True,
        "js8": True,
        "ft8": True,
    },
    
    "bookmarks": [
        {"name": "Marine Ch16", "frequency": 156800000, "modulation": "nfm"},
        {"name": "Marine Ch70 DSC", "frequency": 156525000, "modulation": "nfm"},
        {"name": "Aviation Emergency", "frequency": 121500000, "modulation": "am"},
        {"name": "Malta Airport", "frequency": 118100000, "modulation": "am"},
        {"name": "Magic Malta FM", "frequency": 89700000, "modulation": "wfm"},
    ]
}
EOF

echo "✅ Configuration created at: $CONFIG_DIR/config_webrx.py"
echo ""
echo "🐳 STARTING KENNETH OPENWEBRX+ CONTAINER"
echo "----------------------------------------"

# Stop any existing container
docker stop kenneth-websdr 2>/dev/null
docker rm kenneth-websdr 2>/dev/null

# Run OpenWebRX+ with HackRF support
docker run -d \
    --name kenneth-websdr \
    --restart unless-stopped \
    -p 8073:8073 \
    --privileged \
    --device /dev/bus/usb \
    -v "$CONFIG_DIR:/etc/openwebrx" \
    -e OPENWEBRX_ADMIN=kenneth@malta-rf.local \
    jketterl/openwebrx:latest

echo ""
echo "⏳ Waiting for container to start..."
sleep 5

# Check if container is running
if docker ps | grep -q kenneth-websdr; then
    echo ""
    echo "============================================================"
    echo "✅ SUCCESS! OPENWEBRX+ IS RUNNING!"
    echo "============================================================"
    echo ""
    echo "🌐 Access Kenneth WebSDR at:"
    echo "   http://localhost:8073"
    echo ""
    echo "📡 Available Profiles:"
    echo "   • Marine VHF Emergency (156.8 MHz)"
    echo "   • Aviation Band (121.5 MHz)"
    echo "   • Malta FM Broadcast (98 MHz)"
    echo "   • AIS Ship Tracking (162 MHz)"
    echo ""
    echo "🔧 Useful Commands:"
    echo "   View logs:    docker logs -f kenneth-websdr"
    echo "   Stop:         docker stop kenneth-websdr"
    echo "   Start:        docker start kenneth-websdr"
    echo "   Restart:      docker restart kenneth-websdr"
    echo "   Shell access: docker exec -it kenneth-websdr /bin/bash"
    echo ""
    echo "📁 Configuration: $CONFIG_DIR/config_webrx.py"
    echo "   Edit config, then: docker restart kenneth-websdr"
    echo ""
    echo "🎯 Mission: Catch Bad Guys | Save Lives"
    echo "📍 Location: Malta, Mediterranean"
    echo "============================================================"
    
    # Open browser
    echo ""
    echo "🌐 Opening browser..."
    open http://localhost:8073
else
    echo ""
    echo "❌ Container failed to start!"
    echo "Check logs with: docker logs kenneth-websdr"
    echo ""
    echo "Common issues:"
    echo "  • Docker Desktop not running"
    echo "  • Port 8073 already in use"
    echo "  • USB permissions for HackRF"
fi