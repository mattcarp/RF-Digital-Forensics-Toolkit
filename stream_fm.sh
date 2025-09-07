#!/bin/bash
# Simple continuous FM radio streamer
# Tunes to strongest Maltese stations

FREQ=${1:-103700000}  # Default: Magic Malta
FREQ_MHZ=$(echo "scale=1; $FREQ/1000000" | bc)

echo "════════════════════════════════════════════════════════"
echo "    📻 CONTINUOUS FM STREAMER - VALLETTA"
echo "════════════════════════════════════════════════════════"
echo ""
echo "Tuning to: $FREQ_MHZ MHz"
echo "Streaming audio through your 500-year-old walls! 🏰"
echo ""
echo "Quick tune commands:"
echo "  ./stream_fm.sh 89700000   # Bay Radio"
echo "  ./stream_fm.sh 93700000   # Radju Malta"
echo "  ./stream_fm.sh 103700000  # Magic Malta"
echo "  ./stream_fm.sh 105000000  # XFM"
echo ""
echo "Press Ctrl+C to stop"
echo "════════════════════════════════════════════════════════"
echo ""

# Continuous streaming loop
while true; do
    # Capture 2 seconds of IQ data
    hackrf_transfer -r /tmp/stream.iq -f $FREQ -s 2000000 -a 1 -l 40 -g 30 -n 4000000 2>/dev/null
    
    # Quick Python FM demod
    python3 -c "
import numpy as np
try:
    with open('/tmp/stream.iq', 'rb') as f:
        raw = f.read()
    if len(raw) > 1000:
        iq = np.frombuffer(raw, dtype=np.int8).astype(np.float32) / 128.0
        iq_complex = iq[0::2] + 1j * iq[1::2]
        phase = np.angle(iq_complex)
        demod = np.diff(np.unwrap(phase))
        demod = demod / (np.max(np.abs(demod)) + 0.001)
        audio = demod[::40]  # Downsample
        audio.astype(np.float32).tofile('/tmp/stream_audio.raw')
        print('📡', end='', flush=True)
except:
    pass
    " 2>/dev/null
    
    # Play audio in background (non-blocking)
    play -q -t raw -r 50000 -b 32 -c 1 -e float /tmp/stream_audio.raw gain 25 2>/dev/null &
    
    # Small delay to prevent overlap
    sleep 0.5
done
