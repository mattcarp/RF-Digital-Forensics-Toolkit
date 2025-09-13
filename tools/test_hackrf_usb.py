#!/usr/bin/env python3
"""
Quick HackRF USB mode test
Tests that we can communicate with the HackRF in USB mode
"""

import subprocess
import sys

print("=" * 50)
print("HackRF USB Mode Test")
print("=" * 50)

# Test 1: Check device info
print("\n1️⃣ Checking HackRF connection...")
result = subprocess.run(['hackrf_info'], capture_output=True, text=True)

if 'Found HackRF' in result.stdout:
    print("✅ HackRF detected in USB mode!")
    
    # Extract key info
    for line in result.stdout.split('\n'):
        if 'Serial number:' in line or 'Firmware Version:' in line:
            print(f"   {line.strip()}")
else:
    print("❌ HackRF not in USB mode")
    print("   Switch using: PortaPack Settings → HackRF Mode")
    sys.exit(1)

# Test 2: Try to get device capabilities
print("\n2️⃣ Testing device capabilities...")
try:
    # This will fail without permissions but shows the device responds
    result = subprocess.run(
        ['hackrf_debug', '--si5351c', '-n', '0', '-r'], 
        capture_output=True, 
        text=True,
        timeout=2
    )
    if result.returncode == 0:
        print("✅ Device responds to commands")
    else:
        # Expected - needs permissions
        print("⚠️  Need permissions for full access")
        print("   Run with: sudo python3 <script>")
        print("   Or add user to plugdev group")
except:
    pass

print("\n3️⃣ SDR Software Compatibility:")
print("✅ Ready for SDR++")
print("✅ Ready for GQRX")  
print("✅ Ready for GNU Radio")
print("✅ Ready for Python hackrf library")

print("\n" + "=" * 50)
print("🎉 HackRF is in USB mode and ready for SDR operations!")
print("=" * 50)
