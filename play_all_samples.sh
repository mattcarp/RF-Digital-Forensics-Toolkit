#!/bin/bash

echo "================================================"
echo "🎧 PLAYING ALL AUDIO SAMPLES - BEFORE & AFTER"
echo "================================================"

echo -e "\n📻 ONE RADIO MALTA (106.0 MHz)"
echo "--------------------------------"
echo "BEFORE (raw capture with noise):"
afplay -t 3 audio_samples/one_radio_before.wav

echo "AFTER (ElevenLabs processed):"
afplay -t 3 audio_samples/one_radio_after.mp3

echo -e "\n📡 RADIO MALTA"
echo "--------------------------------"
echo "BEFORE (raw capture):"
afplay -t 3 audio_samples/radio_malta_before_PROPER.wav

echo "AFTER (ElevenLabs processed):"
afplay -t 3 audio_samples/radio_malta_after_PROPER.mp3

echo -e "\n🎵 NET FM (96.6 MHz)"
echo "--------------------------------"
echo "BEFORE (raw capture):"
afplay -t 3 audio_samples/net_fm_before_PROPER.wav

echo "AFTER (ElevenLabs processed):"
afplay -t 3 audio_samples/net_fm_after_PROPER.mp3

echo -e "\n🚢 NEW CAPTURES FROM GOZO"
echo "--------------------------------"

# Check for processed files
if [ -f "/tmp/MISSION_MARITIME_DISTRESS_CH16_20250830_180658_CLEANED.mp3" ]; then
    echo "Maritime Distress Ch16 - BEFORE:"
    afplay -t 3 /tmp/MISSION_MARITIME_DISTRESS_CH16_20250830_180658.wav
    
    echo "Maritime Distress Ch16 - AFTER:"
    afplay -t 3 /tmp/MISSION_MARITIME_DISTRESS_CH16_20250830_180658_CLEANED.mp3
fi

echo -e "\n✅ All samples played!"