#!/bin/bash
# Capture FM with frequency search
# This will find and lock onto the actual FM carrier

echo "======================================="
echo "   FM STATION FINDER & DEMODULATOR"
echo "======================================="
echo ""
echo "First, make sure HackRF is connected:"

if ! hackrf_info > /dev/null 2>&1; then
    echo "❌ HackRF not detected! Please connect it."
    exit 1
fi

echo "✅ HackRF connected!"
echo ""

STATION_BASE=103700000  # Magic Malta nominal frequency
echo "🔍 Searching for actual carrier near 103.7 MHz..."

# Method 1: Search in steps
for OFFSET in 0 -100000 100000 -200000 200000 -300000 300000 -400000 400000 -500000 500000; do
    FREQ=$((STATION_BASE + OFFSET))
    echo "Testing $(echo "scale=3; $FREQ/1000000" | bc) MHz..."
    
    # Quick capture
    hackrf_transfer -r /tmp/search_$OFFSET.iq -f $FREQ -s 2000000 -a 1 -l 40 -g 30 -n 1000000 2>/dev/null
    
    # Check signal strength
    POWER=$(python3 -c "
import numpy as np
with open('/tmp/search_$OFFSET.iq', 'rb') as f:
    raw = f.read()
iq = np.frombuffer(raw, dtype=np.int8).astype(np.float32) / 128.0
iq_complex = iq[0::2] + 1j * iq[1::2]
print(f'{20*np.log10(np.mean(np.abs(iq_complex))):.1f}')
" 2>/dev/null)
    
    echo "  Power: $POWER dBfs"
    
    # Track best frequency
    if [[ -z "$BEST_POWER" ]] || (( $(echo "$POWER > $BEST_POWER" | bc -l) )); then
        BEST_POWER=$POWER
        BEST_FREQ=$FREQ
        BEST_OFFSET=$OFFSET
    fi
done

echo ""
echo "🎯 Best signal at $(echo "scale=3; $BEST_FREQ/1000000" | bc) MHz"
echo "   Power: $BEST_POWER dBfs"
echo ""

echo "📡 Capturing at optimal frequency..."
hackrf_transfer -r /tmp/fm_tuned.iq -f $BEST_FREQ -s 2000000 -a 1 -l 40 -g 30 -n 10000000

echo "🔧 Demodulating with proper center frequency..."
python3 << 'EOF'
import numpy as np
from scipy import signal
from scipy.io import wavfile

print("Processing properly tuned signal...")
with open('/tmp/fm_tuned.iq', 'rb') as f:
    raw = f.read()

# Convert to complex
iq_raw = np.frombuffer(raw, dtype=np.int8)
iq = (iq_raw[0::2] + 1j * iq_raw[1::2]).astype(np.float32) / 128.0

# FM demodulation - polar discriminator
z = iq * np.conj(np.roll(iq, 1))
demod = np.angle(z[1:])

# Filter and decimate
fs = 2000000
audio_fs = 48000
sos = signal.butter(5, 15000/(fs/2), btype='low', output='sos')
filtered = signal.sosfilt(sos, demod)
audio = signal.decimate(filtered, fs//audio_fs, ftype='fir')

# De-emphasis
tau = 50e-6
fc = 1/(2*np.pi*tau)
b = [1-np.exp(-2*np.pi*fc/audio_fs), 0]
a = [1, -np.exp(-2*np.pi*fc/audio_fs)]
audio = signal.lfilter(b, a, audio)

# Normalize
audio = audio - np.mean(audio)
audio = audio / (np.max(np.abs(audio)) + 0.001) * 0.8

# Save
audio_int16 = (audio * 32767).astype(np.int16)
wavfile.write('/tmp/fm_tuned.wav', audio_fs, audio_int16)
print(f"✅ Saved {len(audio)/audio_fs:.1f} seconds")
EOF

echo ""
echo "🔊 Playing properly tuned FM audio..."
afplay /tmp/fm_tuned.wav

echo ""
echo "You should now hear actual radio, not white noise!"
