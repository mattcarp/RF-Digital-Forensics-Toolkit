#!/bin/bash
# Quick RSPdx-R2 Test Script

echo "🔍 Checking RSPdx-R2 Setup..."
echo "=============================="

# Check if API service is installed
if [ -f "/usr/local/bin/sdrplay_apiService" ]; then
    echo "✅ SDRplay API found"
    
    # Check if service is running
    if pgrep -x "sdrplay_apiService" > /dev/null; then
        echo "✅ API Service is running"
    else
        echo "⚠️ Starting API Service..."
        sudo /usr/local/bin/sdrplay_apiService &
        sleep 2
    fi
else
    echo "❌ SDRplay API not installed"
    echo "   Download from: https://www.sdrplay.com/api/"
    exit 1
fi

# Test with SoapySDR if installed
if command -v SoapySDRUtil &> /dev/null; then
    echo ""
    echo "Testing with SoapySDR..."
    SoapySDRUtil --find="driver=sdrplay"
else
    echo ""
    echo "Installing SoapySDR..."
    brew install soapysdr
    brew install soapysdrplay3
fi

echo ""
echo "=============================="
echo "If RSPdx-R2 is detected above, you're ready!"
echo "Next: Configure OpenWebRX+ to use it!"