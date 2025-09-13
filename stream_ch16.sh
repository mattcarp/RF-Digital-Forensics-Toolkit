#!/bin/bash

echo "=================================================="
echo "🚢 CHANNEL 16 CONTINUOUS MONITOR"
echo "📡 156.800 MHz - Maritime Distress/Calling"
echo "📍 Walk around roof for best reception"
echo "=================================================="
echo ""
echo "Press Ctrl+C to stop"
echo ""

# Kill any existing hackrf processes
killall hackrf_transfer 2>/dev/null
sleep 1

# Stream Channel 16 directly to audio output
# Using rtl_fm style pipeline
hackrf_transfer -r - -f 156800000 -s 2000000 -a 1 -l 24 -g 20 | \
  sox -t raw -r 2000000 -b 8 -c 2 -e unsigned - -t raw -r 48000 -b 16 -c 1 -e signed - | \
  play -t raw -r 48000 -b 16 -c 1 -e signed - 

# Alternative if sox doesn't work - save to file and play
# hackrf_transfer -r /tmp/ch16_stream.iq -f 156800000 -s 2000000 -a 1 -l 24 -g 20