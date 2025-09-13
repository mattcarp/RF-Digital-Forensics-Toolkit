#!/bin/bash
# Dead simple FM test - using hackrf_transfer directly to speakers

echo "===================="
echo "SUPER SIMPLE FM TEST"
echo "===================="
echo ""
echo "1. Unplug and replug your HackRF"
echo "2. Press Enter when ready"
read

# Test HackRF access
if hackrf_info; then
    echo "✅ HackRF ready!"
else
    echo "❌ HackRF not accessible. Unplug and replug it."
    exit 1
fi

echo ""
echo "📻 Recording 5 seconds of 103.7 MHz (Magic Malta)..."

# Simple capture
hackrf_transfer \
    -r /tmp/simple_fm.iq \
    -f 103700000 \
    -s 2000000 \
    -a 1 \
    -l 40 \
    -g 30 \
    -n 10000000

if [ ! -f /tmp/simple_fm.iq ]; then
    echo "❌ Capture failed!"
    exit 1
fi

SIZE=$(ls -lh /tmp/simple_fm.iq | awk '{print $5}')
echo "✅ Captured $SIZE of IQ data"

echo ""
echo "🔧 Attempting demodulation..."

# Use Python with numpy only (no scipy needed for basic test)
python3 << 'EOF'
import numpy as np
import struct
import wave

print("Loading IQ data...")
with open('/tmp/simple_fm.iq', 'rb') as f:
    raw = f.read()

# Convert to complex
iq_raw = np.frombuffer(raw, dtype=np.int8)
i = iq_raw[0::2].astype(np.float32) / 128.0
q = iq_raw[1::2].astype(np.float32) / 128.0
iq = i + 1j*q

print(f"Loaded {len(iq)} samples")
print(f"Signal power: {20*np.log10(np.mean(np.abs(iq))):.1f} dBfs")

# Ultra simple FM demod - just phase difference
phase = np.angle(iq)
demod = np.diff(np.unwrap(phase))

# Crude audio extraction
# Take every 40th sample to get approximately 50kHz audio
audio = demod[::40]

# Remove DC and normalize
audio = audio - np.mean(audio)
max_val = np.max(np.abs(audio))
if max_val > 0:
    audio = audio / max_val

# Save as WAV for macOS compatibility
sample_rate = 50000
audio_int16 = (audio * 32767 * 0.3).astype(np.int16)  # Scale down to avoid clipping

with wave.open('/tmp/simple_fm.wav', 'wb') as wav:
    wav.setnchannels(1)  # Mono
    wav.setsampwidth(2)  # 16-bit
    wav.setframerate(sample_rate)
    wav.writeframes(audio_int16.tobytes())

print(f"✅ Created {len(audio)/sample_rate:.1f} second WAV file")
EOF

if [ -f /tmp/simple_fm.wav ]; then
    echo ""
    echo "🔊 Playing audio (you should hear radio or at least modulated noise)..."
    afplay /tmp/simple_fm.wav
    echo ""
    echo "Did you hear:"
    echo "1. Music or voices (success!)"
    echo "2. Static/noise only (demod needs work)"
    echo "3. Nothing (audio system issue)"
else
    echo "❌ WAV creation failed"
fi
