#!/usr/bin/env python3
"""
RTL-FM style demodulator - Simple and works!
"""

import subprocess
import numpy as np
import sys

print("="*60)
print("   🎵 SIMPLE FM RADIO - NO BULLSHIT")
print("="*60)

# The trick: Use hackrf_transfer to stream, demod on the fly
freq = float(sys.argv[1]) if len(sys.argv) > 1 else 103.7

print(f"\n📻 Tuning to {freq} MHz")
print("Press Ctrl+C to stop\n")

# Kill any existing processes
subprocess.run("killall hackrf_transfer 2>/dev/null", shell=True)

# Simple approach: capture, convert to audio directly
cmd = f"""hackrf_transfer -r - -f {int(freq*1e6)} -s 2000000 -a 1 -l 40 -g 40 2>/dev/null | \
python3 -c "
import sys
import numpy as np
import struct

CHUNK = 262144  # Process in chunks
sample_rate = 2000000
audio_rate = 48000

while True:
    # Read chunk of IQ data
    chunk = sys.stdin.buffer.read(CHUNK)
    if not chunk or len(chunk) < 2:
        break
    
    # Convert to complex
    iq = np.frombuffer(chunk, dtype=np.int8).astype(np.float32) / 128.0
    if len(iq) % 2 != 0:
        iq = iq[:-1]
    iq_complex = iq[0::2] + 1j * iq[1::2]
    
    # Simple FM demod - just phase difference
    phase = np.angle(iq_complex)
    audio = np.diff(phase)
    
    # Quick downsample - just take every Nth sample
    decimation = sample_rate // audio_rate
    audio_down = audio[::decimation]
    
    # Scale and clip
    audio_down = np.clip(audio_down * 5000, -32767, 32767)
    
    # Output raw audio
    sys.stdout.buffer.write(audio_down.astype(np.int16).tobytes())
    sys.stdout.buffer.flush()
" | play -t raw -r 48000 -b 16 -c 1 -e signed - 2>/dev/null
"""

try:
    subprocess.run(cmd, shell=True)
except KeyboardInterrupt:
    print("\n\n✅ Radio stopped")
    subprocess.run("killall hackrf_transfer 2>/dev/null", shell=True)