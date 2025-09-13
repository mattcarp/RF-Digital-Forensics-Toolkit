#!/bin/bash
# Kenneth RSPdx-R2 Diagnostic & Solution Script

echo "============================================================"
echo "🔍 KENNETH RSPDX-R2 DIAGNOSTIC & SOLUTION"
echo "============================================================"
echo ""

# 1. Check USB connection
echo "1️⃣ USB Device Check:"
echo "--------------------"
USB_CHECK=$(system_profiler SPUSBDataType | grep -c "0x1df7")
if [ "$USB_CHECK" -gt 0 ]; then
    echo "✅ RSPdx-R2 connected via USB (Vendor: 0x1df7)"
else
    echo "❌ RSPdx-R2 not detected in USB"
    echo "   Please check cable and connection"
    exit 1
fi

# 2. Check API installation
echo ""
echo "2️⃣ SDRplay API Check:"
echo "--------------------"
if [ -f "/Library/SDRplayAPI/3.15.1/bin/sdrplay_apiService" ]; then
    echo "✅ API v3.15.1 installed"
else
    echo "❌ API not found"
fi

# 3. Check service
echo ""
echo "3️⃣ API Service Status:"
echo "----------------------"
if pgrep -f "sdrplay_apiService" > /dev/null; then
    echo "✅ Service is running"
    ps aux | grep sdrplay_apiService | grep -v grep
else
    echo "⚠️ Service not running. Starting..."
    echo "Run: sudo /Library/SDRplayAPI/3.15.1/bin/sdrplay_apiService"
fi

# 4. Test with API diagnostic
echo ""
echo "4️⃣ Testing RSPdx Detection:"
echo "--------------------------"
echo "Running SDRplay diagnostic..."

# Try the API test utility if it exists
if [ -f "/Library/SDRplayAPI/3.15.1/bin/sdrplay_test" ]; then
    /Library/SDRplayAPI/3.15.1/bin/sdrplay_test
fi

echo ""
echo "============================================================"
echo "🚀 RECOMMENDED SOLUTION: Use SDR++ or SDRconnect"
echo "============================================================"
echo ""
echo "Since SoapySDR isn't detecting the RSPdx, use native apps:"
echo ""
echo "OPTION 1: SDR++ (Best overall)"
echo "   brew install --cask sdrplusplus"
echo "   - Native macOS performance"
echo "   - Direct RSPdx support"
echo "   - Professional waterfall"
echo ""
echo "OPTION 2: SDRconnect (Official SDRplay)"
echo "   Download: https://www.sdrplay.com/sdrconnect/"
echo "   - Optimized for RSPdx"
echo "   - All features supported"
echo ""
echo "OPTION 3: CubicSDR"
echo "   brew install --cask cubicsdr"
echo "   - Simple and reliable"
echo ""
echo "For web-based solution, we'll need to fix SoapySDR detection."
echo "This might require:"
echo "   brew reinstall soapysdrplay3"
echo "   or manual compilation from source"
echo ""
echo "============================================================"