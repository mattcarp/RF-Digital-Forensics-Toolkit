#!/bin/bash
# RSPdx-R2 Setup Script for macOS
# Kenneth RF Forensics - Malta Operations

echo "============================================================"
echo "📡 RSPdx-R2 SETUP FOR KENNETH RF FORENSICS"
echo "============================================================"
echo ""
echo "This script will guide you through setting up your RSPdx-R2"
echo ""

# Step 1: Download SDRplay API
echo "📋 STEP 1: Download SDRplay API"
echo "----------------------------------------"
echo "1. Go to: https://www.sdrplay.com/downloads"
echo "2. Select 'Mac' tab"
echo "3. Download 'API/HW Driver v3.15' (or latest)"
echo "4. The file will be named like: SDRplay_RSP_API-MacOSX-3.15.pkg"
echo ""
echo "Press ENTER when download is complete..."
read

# Step 2: Install API
echo "📋 STEP 2: Install SDRplay API"
echo "----------------------------------------"
echo "1. Open the downloaded .pkg file"
echo "2. Follow the installation wizard"
echo "3. You may need to allow it in System Settings > Privacy & Security"
echo ""
echo "Press ENTER when installation is complete..."
read

# Step 3: Verify installation
echo "📋 STEP 3: Verifying Installation"
echo "----------------------------------------"

# Check if API is installed - check multiple paths
SERVICE_PATH=""
if ls /Library/SDRplayAPI/*/bin/sdrplay_apiService 2>/dev/null | head -1 | read path; then
    SERVICE_PATH="$path"
elif [ -f "/usr/local/bin/sdrplay_apiService" ]; then
    SERVICE_PATH="/usr/local/bin/sdrplay_apiService"
fi

if [ -n "$SERVICE_PATH" ]; then
    echo "✅ SDRplay API found at: $SERVICE_PATH"

    # Check service status
    if pgrep -x "sdrplay_apiService" > /dev/null; then
        echo "✅ SDRplay API Service is running"
    else
        echo "⚠️ Starting SDRplay API Service..."
        sudo "$SERVICE_PATH" &
        sleep 2
    fi
else
    echo "❌ SDRplay API not found. Please install it first."
    echo "   Install from: https://www.sdrplay.com/downloads/"
    exit 1
fi

# Step 4: Install SoapySDR module
echo ""
echo "📋 STEP 4: Install SoapySDRPlay Module"
echo "----------------------------------------"
echo "Installing via Homebrew..."

brew install soapysdr
brew install soapysdrplay3

echo ""
echo "📋 STEP 5: Test RSPdx Detection"
echo "----------------------------------------"

# Test with SoapySDR
echo "Testing with SoapySDR..."
SoapySDRUtil --probe="driver=sdrplay"

echo ""
echo "============================================================"
echo "🎯 NEXT STEPS FOR OPENWEBRX+"
echo "============================================================"
echo ""
echo "Your RSPdx-R2 is now ready! To use with OpenWebRX+:"
echo ""
echo "1. Start SoapySDR Server on host:"
echo "   SoapySDRServer --bind='0.0.0.0:55132'"
echo ""
echo "2. Configure OpenWebRX+ for SoapyRemote:"
echo "   Edit: ~/kenneth-openwebrx-config/config_webrx.py"
echo ""
echo "3. Add this configuration:"
cat << 'EOF'

"sdrs": {
    "rspdx": {
        "name": "RSPdx-R2 Malta",
        "type": "soapy",
        "device": "driver=remote,remote=tcp://host.docker.internal:55132,remote:driver=sdrplay",
        "antenna": "Antenna A",
        "profiles": {
            "Malta_FM": {
                "name": "Malta FM Broadcast",
                "center_freq": 98000000,
                "samp_rate": 2000000,
                "rf_gain": "IFGR=40",
                "start_mod": "wfm"
            },
            "Marine_VHF": {
                "name": "Maritime Band",
                "center_freq": 156800000,
                "samp_rate": 2000000,
                "rf_gain": "IFGR=40",
                "start_mod": "nfm"
            },
            "Aviation": {
                "name": "Aviation Band",
                "center_freq": 121500000,
                "samp_rate": 2000000,
                "rf_gain": "IFGR=40",
                "start_mod": "am"
            },
            "HF_20m": {
                "name": "20m Ham Band",
                "center_freq": 14200000,
                "samp_rate": 2000000,
                "rf_gain": "IFGR=40",
                "start_mod": "usb"
            }
        }
    }
}

EOF

echo ""
echo "4. Restart Docker container:"
echo "   docker restart kenneth-websdr"
echo ""
echo "============================================================"
echo "📡 Your RSPdx-R2 is a POWERFUL receiver!"
echo "   - 14-bit ADC (vs 8-bit HackRF)"
echo "   - 1kHz to 2GHz continuous coverage"
echo "   - Multiple antenna ports"
echo "   - HDR mode for strong signal environments"
echo "============================================================"