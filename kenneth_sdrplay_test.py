#!/usr/bin/env python3
"""
Kenneth Quick FM Test using available tools
Tests SDRplay by trying different approaches
"""

import subprocess
import os
import sys
import time

def test_with_gqrx():
    """Configure GQRX for SDRplay"""
    print("\n📡 GQRX Configuration for SDRplay")
    print("="*50)
    print("\nGQRX is running. Please configure it manually:")
    print("\n1. Click the 'DSP' or settings icon (wrench/gear)")
    print("2. In 'Configure I/O devices' dialog:")
    print("   - Device: Try these options in order:")
    print("     a) 'Other'")
    print("     b) 'Complex Sampled (I/Q) File'")
    print("     c) 'RTL-SDR RTL2832U'")
    print("\n3. For 'Other' device, try these device strings:")
    print("   - soapy=0,driver=sdrplay")
    print("   - file=/dev/stdin,freq=89.7e6,rate=2e6,repeat=false,throttle=true")
    print("\n4. Set Input Rate: 2000000")
    print("5. Click OK/Start")
    print("\n6. In the main window:")
    print("   - Set frequency: 89.700.000 Hz (89.7 MHz)")
    print("   - Mode: WFM (Wide FM) for broadcast")
    print("   - Filter width: ~200 kHz")
    
def create_test_script():
    """Create a test script for later use"""
    script = """#!/bin/bash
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
"""
    
    path = "/Users/mattcarp/Documents/projects/rf-forensics-toolkit/test_sdrplay_bridge.sh"
    with open(path, 'w') as f:
        f.write(script)
    os.chmod(path, 0o755)
    print(f"\n✅ Created test script: {path}")

def main():
    print("="*60)
    print("🔬 KENNETH SDRplay Quick Test")
    print("="*60)
    
    # Check GQRX is running
    result = subprocess.run(['pgrep', '-x', 'gqrx'], 
                          capture_output=True, text=True)
    
    if result.stdout.strip():
        print("✅ GQRX is running")
        test_with_gqrx()
    else:
        print("❌ GQRX not running")
        print("\nStarting GQRX...")
        subprocess.Popen(['open', '/Applications/Gqrx.app'])
        time.sleep(3)
        test_with_gqrx()
    
    create_test_script()
    
    print("\n" + "="*60)
    print("🎯 ALTERNATIVE: Web-based SDR")
    print("="*60)
    print("\nWhile we work on local SDRplay support, try:")
    print("1. WebSDR: http://websdr.org")
    print("2. KiwiSDR: http://kiwisdr.com/public")
    print("3. OpenWebRX: https://www.receiverbook.de")
    print("\nLook for Malta or Mediterranean stations!")
    
    print("\n💡 For your Kenneth project:")
    print("Consider using RTL-SDR dongles (~$30) which have")
    print("much better macOS compatibility than SDRplay.")

if __name__ == "__main__":
    main()
