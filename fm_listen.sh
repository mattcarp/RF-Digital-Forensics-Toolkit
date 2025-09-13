#!/bin/bash
# Direct FM Radio reception - no bullshit GUI needed!
# Tunes to Magic Malta 103.7 MHz in Valletta

echo "🎯 HackRF FM Radio Receiver - Command Line Style"
echo "📻 Tuning to Magic Malta 103.7 MHz..."
echo "🏛️ Perfect signal strength in central Valletta!"
echo ""
echo "Press Ctrl+C to stop"

# Record 5 seconds of IQ data
hackrf_transfer -r /tmp/fm_capture.iq \
    -f 103700000 \
    -s 2000000 \
    -a 1 \
    -l 32 \
    -g 20 \
    -n 10000000

echo "📡 Captured! Now demodulating..."

# Use Python to quickly demod without extra libraries
python3 << 'EOF'
import numpy as np
import sys

# Read the IQ file
with open('/tmp/fm_capture.iq', 'rb') as f:
    raw = f.read()

# Convert to complex
iq = np.frombuffer(raw, dtype=np.int8).astype(np.float32) / 128.0
iq_complex = iq[0::2] + 1j * iq[1::2]

# Simple FM demod - phase difference
phase = np.angle(iq_complex)
demod = np.diff(np.unwrap(phase))

# Normalize
demod = demod / np.max(np.abs(demod))

# Save as raw audio (downsample crudely)
demod[::40].astype(np.float32).tofile('/tmp/fm_audio.raw')

print("✅ Demodulated! Audio ready.")
EOF

# Play with sox or afplay
echo "🎵 Playing audio..."
if command -v sox &> /dev/null; then
    sox -t raw -r 50000 -b 32 -c 1 -e float /tmp/fm_audio.raw -d
elif command -v afplay &> /dev/null; then
    # Convert for macOS afplay
    sox -t raw -r 50000 -b 32 -c 1 -e float /tmp/fm_audio.raw /tmp/fm_audio.wav 2>/dev/null || \
    ffmpeg -f f32le -ar 50000 -ac 1 -i /tmp/fm_audio.raw /tmp/fm_audio.wav -y 2>/dev/null
    afplay /tmp/fm_audio.wav
else
    echo "❌ No audio player found. Raw audio saved to /tmp/fm_audio.raw"
fi
