#!/bin/bash
# Direct FM Radio Reception Script for Malta
# This will capture and play FM radio directly

echo "================================================"
echo "   🎭 MALTA FM RADIO - DIRECT CAPTURE"
echo "   📻 Station: Magic Malta 103.7 MHz"
echo "   📍 Location: Victoria, Gozo"
echo "================================================"

# Check if HackRF is connected
if ! hackrf_info > /dev/null 2>&1; then
    echo "❌ HackRF not detected!"
    exit 1
fi
echo "✅ HackRF detected!"

echo ""
echo "🎯 Option 1: Direct streaming with rtl_fm style"
echo "   This should give you audio immediately..."
echo ""

# Method 1: Direct demodulation and play
echo "📡 Tuning to 103.7 MHz..."
echo "🔊 Audio should start playing..."
echo "   Press Ctrl+C to stop"
echo ""

hackrf_transfer -r - -f 103700000 -s 2000000 -a 1 -l 40 -g 50 2>/dev/null | \
sox -t raw -r 2000000 -e signed -b 8 -c 2 - -t raw -r 48000 -e signed -b 16 -c 1 - 2>/dev/null | \
play -t raw -r 48000 -e signed -b 16 -c 1 - 2>/dev/null

echo ""
echo "✅ Stopped"
