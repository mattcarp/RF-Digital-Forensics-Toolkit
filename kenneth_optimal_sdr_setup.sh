#!/bin/bash
# KENNETH RF FORENSICS - Best SDR Solution Setup
# RSPdx-R2 + Modern SDR Software for Malta SIGINT Operations

echo "============================================================"
echo "🎯 KENNETH RF FORENSICS - OPTIMAL SDR SETUP"
echo "📡 RSPdx-R2 Professional SDR Integration"
echo "📍 Malta Mediterranean Intelligence Operations"
echo "============================================================"
echo ""

# Function to check prerequisites
check_prerequisites() {
    echo "📋 Checking Prerequisites..."
    echo "----------------------------"
    
    # Check SDRplay API
    if [ -f "/usr/local/bin/sdrplay_apiService" ]; then
        echo "✅ SDRplay API installed"
        
        # Ensure service is running
        if ! pgrep -x "sdrplay_apiService" > /dev/null; then
            echo "   Starting API service..."
            sudo /usr/local/bin/sdrplay_apiService &
            sleep 2
        fi
    else
        echo "❌ SDRplay API not found"
        echo "   Download from: https://www.sdrplay.com/api/"
        return 1
    fi
    
    # Check SoapySDR
    if command -v SoapySDRUtil &> /dev/null; then
        echo "✅ SoapySDR installed"
    else
        echo "📦 Installing SoapySDR..."
        brew install soapysdr soapysdrplay3
    fi
    
    echo ""
    return 0
}

# Function to detect RSPdx
detect_rspdx() {
    echo "🔍 Detecting RSPdx-R2..."
    echo "------------------------"
    
    # Test with SoapySDR
    DEVICE_CHECK=$(SoapySDRUtil --probe="driver=sdrplay" 2>&1 | grep -i "serial")
    
    if [ -n "$DEVICE_CHECK" ]; then
        echo "✅ RSPdx-R2 detected!"
        echo "$DEVICE_CHECK"
        return 0
    else
        echo "⚠️ RSPdx-R2 not detected. Checking USB..."
        system_profiler SPUSBDataType | grep -i "sdr\|rsp" || echo "No SDRplay device in USB list"
        return 1
    fi
}

# Main menu
show_options() {
    echo ""
    echo "🚀 RECOMMENDED SDR SOLUTIONS FOR KENNETH:"
    echo "=========================================="
    echo ""
    echo "1️⃣  SDR++ (BEST OVERALL)"
    echo "   • Native macOS app with RSPdx support"
    echo "   • Professional waterfall & demodulation"
    echo "   • Recording capabilities"
    echo "   • Multi-VFO support"
    echo ""
    echo "2️⃣  OpenWebRX+ with SoapyRemote (WEB-BASED)"
    echo "   • Browser-based access"
    echo "   • Multiple user support"
    echo "   • Decoder plugins (AIS, ACARS, etc)"
    echo "   • Works with Docker"
    echo ""
    echo "3️⃣  CubicSDR (SIMPLE & RELIABLE)"
    echo "   • Native macOS performance"
    echo "   • Clean interface"
    echo "   • Good for monitoring"
    echo ""
    echo "4️⃣  GNU Radio + GQRX (ADVANCED)"
    echo "   • Complete signal processing"
    echo "   • Custom decoders"
    echo "   • Research capabilities"
    echo ""
    echo "5️⃣  SDRplay SDRconnect (OFFICIAL)"
    echo "   • Optimized for RSPdx"
    echo "   • All RSPdx features supported"
    echo "   • Cross-platform"
    echo ""
    
    echo "Enter choice (1-5): "
}

# Check prerequisites
if ! check_prerequisites; then
    echo "❌ Please install prerequisites first"
    exit 1
fi

# Detect device
detect_rspdx

# Show options
show_options
read -r CHOICE

case $CHOICE in
    1)
        echo "📡 Setting up SDR++ for Kenneth..."
        echo "Download from: https://www.sdrplusplus.org/"
        echo "Or install via brew: brew install --cask sdrplusplus"
        ;;
    2)
        echo "🌐 Setting up OpenWebRX+ with SoapyRemote..."
        ./setup_openwebrx_soapy.sh
        ;;
    3)
        echo "📻 Installing CubicSDR..."
        brew install --cask cubicsdr
        ;;
    4)
        echo "🔧 Installing GNU Radio + GQRX..."
        brew install gnuradio gqrx
        ;;
    5)
        echo "📡 Download SDRconnect from:"
        echo "https://www.sdrplay.com/sdrconnect/"
        ;;
esac

echo ""
echo "============================================================"
echo "🎯 KENNETH MISSION FREQUENCIES - MALTA"
echo "============================================================"
echo "• 156.800 MHz - Marine VHF Ch16 (Emergency)"
echo "• 121.500 MHz - Aviation Emergency"
echo "• 162.000 MHz - AIS Ship Tracking"
echo "• 89.7-108 MHz - FM Broadcast"
echo "• 118.100 MHz - Malta Airport"
echo "============================================================"