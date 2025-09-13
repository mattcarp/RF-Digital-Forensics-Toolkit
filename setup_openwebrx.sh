#!/bin/bash
# Kenneth OpenWebRX+ Setup Script
# Integrates OpenWebRX+ with HackRF for Malta operations

echo "============================================================"
echo "🎯 KENNETH OPENWEBRX+ SETUP"
echo "============================================================"

# Check if OpenWebRX+ is installed
if command -v openwebrx &> /dev/null; then
    echo "✅ OpenWebRX+ found"
else
    echo "📦 Installing OpenWebRX+..."
    
    # macOS installation
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # Install dependencies
        brew install python3 csdr soapysdr soapyhackrf
        
        # Clone OpenWebRX+
        cd /opt
        sudo git clone https://github.com/jketterl/openwebrx.git
        cd openwebrx
        
        # Install Python requirements
        pip3 install --user -r requirements.txt
    fi
fi

# Create Kenneth configuration
mkdir -p ~/kenneth-websdr
cat > ~/kenneth-websdr/config.json << 'EOF'
{
    "receiver": {
        "name": "Kenneth Malta",
        "location": "Valletta, Malta",
        "coordinates": [35.8989, 14.5146],
        "altitude": 50,
        "admin": "Kenneth RF Forensics"
    },
    "sdrs": [{
        "name": "HackRF One",
        "type": "hackrf",
        "serial": "0000000000000000d63861dc2e2a5353",
        "ppm": 0,
        "profiles": [
            {
                "name": "Malta Maritime",
                "center_freq": 156800000,
                "sample_rate": 2000000,
                "rf_gain": 30
            },
            {
                "name": "FM Broadcast",
                "center_freq": 98000000,
                "sample_rate": 2000000,
                "rf_gain": 40
            },
            {
                "name": "Aviation",
                "center_freq": 121500000,
                "sample_rate": 2000000,
                "rf_gain": 35
            }
        ]
    }],
    "features": {
        "ais_decoder": true,
        "pocsag_decoder": true,
        "emergency_detection": true,
        "recording": true
    }
}
EOF

echo ""
echo "📋 NEXT STEPS:"
echo "1. Run OpenWebRX+: openwebrx"
echo "2. Access at: http://localhost:8073"
echo "3. Select HackRF source"
echo "4. Start monitoring!"
echo ""
echo "🌐 Or use online OpenWebRX+ servers:"
echo "   https://www.websdr.org"
echo "   https://kiwisdr.com/public"
echo ""
echo "============================================================"