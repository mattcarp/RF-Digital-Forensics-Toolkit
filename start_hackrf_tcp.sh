#!/bin/bash
# Kenneth HackRF to RTL_TCP Bridge
# Makes HackRF accessible to Docker OpenWebRX+

echo "============================================================"
echo "🔌 KENNETH HACKRF NETWORK BRIDGE"
echo "============================================================"
echo ""

# Check if rtl_tcp is available
if command -v rtl_tcp &> /dev/null; then
    echo "✅ rtl_tcp found"
    echo "📡 Starting RTL_TCP server on port 1234..."
    echo "   OpenWebRX+ will connect to this"
    echo ""
    echo "⚠️  Note: rtl_tcp is for RTL-SDR, not HackRF"
    echo "   We need hackrf_tcp or SoapySDR remote instead"
fi

# Check for hackrf_transfer
if command -v hackrf_transfer &> /dev/null; then
    echo "✅ hackrf_transfer found"
    
    # Option 1: Use socat to create TCP server
    echo ""
    echo "📡 STARTING HACKRF TCP STREAM"
    echo "----------------------------------------"
    echo "Streaming HackRF IQ data to TCP port 1234"
    echo "Frequency: 98 MHz (Malta FM)"
    echo "Sample Rate: 2.4 MHz"
    echo ""
    
    # Start streaming
    echo "Press Ctrl+C to stop"
    hackrf_transfer -f 98000000 -s 2400000 -r - | nc -l 1234
    
else
    echo "❌ HackRF tools not ready yet"
    echo ""
    echo "Alternative: Install rtl_tcp for testing"
    echo "   brew install librtlsdr"
    echo ""
    echo "Or wait for hackrf tools to complete installation"
fi