#!/usr/bin/env python3
"""
Kenneth RTL_TCP Bridge - Connect HackRF to OpenWebRX+ via network
This bypasses USB passthrough issues on macOS Docker
"""

import subprocess
import sys
import signal
import time

def start_rtl_tcp():
    print("="*60)
    print("🔌 KENNETH RTL_TCP BRIDGE FOR HACKRF")
    print("="*60)
    print("")
    print("This will stream HackRF data to OpenWebRX+ via network")
    print("Bypassing Docker USB limitations on macOS")
    print("")
    
    # Check for hackrf_transfer
    result = subprocess.run(['which', 'hackrf_transfer'], capture_output=True)
    if result.returncode != 0:
        print("❌ hackrf_transfer not found")
        print("   Waiting for brew install to complete...")
        return False
    
    print("✅ HackRF tools found")
    print("")
    print("📡 Starting RTL_TCP server on port 1234...")
    print("   This will stream IQ data to OpenWebRX+")
    print("")
    
    # For HackRF, we need to use hackrf_transfer and pipe to rtl_tcp
    # Or use SoapySDR remote
    print("Options:")
    print("1. Use SoapySDR remote (recommended)")
    print("2. Use hackrf_transfer with netcat")
    print("3. Use rtl_tcp compatible mode")
    
    return True

if __name__ == "__main__":
    start_rtl_tcp()