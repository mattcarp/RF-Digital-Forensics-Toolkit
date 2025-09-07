#!/usr/bin/env python3
"""
Simple FM Listener for Malta - Direct Audio Output
Tunes to Magic Malta 103.7 MHz
"""

import subprocess
import sys
import os
import signal

def signal_handler(sig, frame):
    print('\n✋ Stopping FM reception...')
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)

# Magic Malta frequency
FREQ = 103700000  # 103.7 MHz in Hz

print("=" * 60)
print("   📻 MALTA FM RADIO RECEIVER")
print("   📡 Tuning to Magic Malta 103.7 MHz")
print("   📍 Broadcasting from Victoria, Gozo")
print("=" * 60)
print()

# Check for required tools
print("🔍 Checking tools...")

# Check HackRF
result = subprocess.run(['which', 'hackrf_transfer'], capture_output=True)
if result.returncode != 0:
    print("❌ hackrf_transfer not found!")
    sys.exit(1)

# Check sox
result = subprocess.run(['which', 'sox'], capture_output=True)
if result.returncode != 0:
    print("❌ sox not found! Install with: brew install sox")
    sys.exit(1)

print("✅ Tools ready!")
print()

print("🎵 Starting FM reception...")
print("   Note: If you hear static, the signal might be weak")
print("   Press Ctrl+C to stop")
print()

# Method 1: Direct pipe to audio
cmd1 = f"""hackrf_transfer -r - -f {FREQ} -s 2000000 -a 1 -l 32 -g 40 2>/dev/null | \
sox -t raw -r 2000000 -e signed -b 8 -c 2 - \
-t coreaudio -r 48000 -c 1 - \
deemph gain -10"""

# Method 2: Save to file first (more reliable)
cmd2 = f"""
echo "📡 Capturing 5 seconds of FM signal..."
hackrf_transfer -r /tmp/fm_capture.raw -f {FREQ} -s 2000000 -a 1 -l 32 -g 40 -n 10000000 2>/dev/null
echo "🔊 Playing captured audio..."
sox -t raw -r 2000000 -e signed -b 8 -c 2 /tmp/fm_capture.raw -t coreaudio deemph
"""

print("Attempting Method 1: Live streaming...")
print(f"Command: {cmd1[:100]}...")
print()

try:
    # Try live streaming
    result = os.system(cmd1)
    
    if result != 0:
        print("\n⚠️  Live streaming failed. Trying Method 2: Capture and play...")
        os.system(cmd2)
        
except Exception as e:
    print(f"\n❌ Error: {e}")
    print("\n💡 Alternative: Use SDR++ for better results:")
    print("   1. Open SDR++ application")
    print("   2. Select HackRF as source")
    print("   3. Tune to 103.7 MHz")
    print("   4. Select WFM (Wide FM) mode")

print("\n✅ FM reception ended")
