#!/bin/bash
# Live FM Radio Streaming - Direct from HackRF to your speakers!
# No GQRX crashes, no USB lockups, just pure signal

STATION=${1:-103700000}  # Default: Magic Malta 103.7 MHz
STATION_MHZ=$(echo "scale=1; $STATION/1000000" | bc)

echo "═══════════════════════════════════════════════"
echo "   🎯 HackRF Live FM Radio - Valletta Edition"
echo "═══════════════════════════════════════════════"
echo ""
echo "📻 Tuning to: $STATION_MHZ MHz"
echo "📡 Location: Central Valletta, Malta"
echo ""
echo "Popular Maltese Stations:"
echo "  89.7  MHz - One Radio (Pop)"
echo "  92.7  MHz - Kiss FM"
echo "  93.7  MHz - Radju Malta (Public)"
echo "  98.9  MHz - Vibe FM"
echo "  103.5 MHz - BayEasy"
echo "  103.7 MHz - Magic Malta (Current)"
echo "  105.0 MHz - XFM Malta"
echo ""
echo "Usage: $0 [frequency_in_hz]"
echo "Example: $0 98900000  (for Vibe FM)"
echo ""
echo "Press Ctrl+C to stop"
echo "═══════════════════════════════════════════════"
echo ""

# Stream directly to audio using csdr for DSP
if command -v csdr &> /dev/null; then
    echo "🎵 Streaming with CSDR demodulation..."
    hackrf_transfer -r - -f $STATION -s 2000000 -a 1 -l 40 -g 20 | \
    csdr convert_i8_f | \
    csdr fmdemod_quadri_cf | \
    csdr limit_ff | \
    csdr deemphasis_nfm_ff 48000 | \
    csdr fastagc_ff | \
    csdr convert_f_s16 | \
    play -t raw -r 48000 -b 16 -c 1 -e signed -
else
    echo "⚠️  CSDR not found. Installing for better streaming..."
    echo "Run: brew install csdr"
    echo ""
    echo "Using basic capture mode instead..."
    
    # Fallback to capture and play
    while true; do
        hackrf_transfer -r /tmp/fm_live.iq -f $STATION -s 2000000 -a 1 -l 40 -g 20 -n 4000000
        
        python3 -c "
import numpy as np
raw = open('/tmp/fm_live.iq', 'rb').read()
iq = np.frombuffer(raw, dtype=np.int8).astype(np.float32) / 128.0
iq_complex = iq[0::2] + 1j * iq[1::2]
phase = np.angle(iq_complex)
demod = np.diff(np.unwrap(phase))
demod = demod / (np.max(np.abs(demod)) + 0.001)
demod[::40].astype(np.float32).tofile('/tmp/fm_live.raw')
        " 2>/dev/null
        
        play -q -t raw -r 50000 -b 32 -c 1 -e float /tmp/fm_live.raw 2>/dev/null &
    done
fi
