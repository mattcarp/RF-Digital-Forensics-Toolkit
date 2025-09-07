#!/bin/bash
# Kenneth SDRplay Test Script

echo "🔍 Testing SDRplay with available tools..."

# Test 1: Check if SoapySDR can see the device
if command -v SoapySDRUtil &> /dev/null; then
    echo "Testing with SoapySDR..."
    SoapySDRUtil --find 2>/dev/null | grep -i sdr
fi

# Test 2: Try RTL_TCP mode (if available)
if command -v rtl_tcp &> /dev/null; then
    echo "Starting RTL_TCP server..."
    echo "Connect GQRX to: rtl_tcp=127.0.0.1:1234"
    rtl_tcp -a 127.0.0.1 -p 1234
fi

echo "No compatible bridge found."
echo "For best SDRplay support on macOS, consider:"
echo "1. Using SDRuno (Windows via Parallels/VMware)"
echo "2. Linux VM with proper SDRplay support"
echo "3. Building SoapySDRPlay from source"
