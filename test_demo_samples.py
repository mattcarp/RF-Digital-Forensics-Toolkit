#!/usr/bin/env python3
"""
Test the working demo samples - before and after ElevenLabs processing
Shows what we're aiming for with new captures
"""

import subprocess
import time

samples = [
    (
        "📻 ONE Radio Malta (106.0 MHz)",
        "audio_samples/one_radio_before.wav",
        "audio_samples/one_radio_after.mp3",
    ),
    (
        "📡 Radio Malta",
        "audio_samples/radio_malta_before_PROPER.wav",
        "audio_samples/radio_malta_after_PROPER.mp3",
    ),
    (
        "🎵 NET FM (96.6 MHz)",
        "audio_samples/net_fm_before_PROPER.wav",
        "audio_samples/net_fm_after_PROPER.mp3",
    ),
]

print("\n" + "=" * 60)
print("🎧 DEMO SAMPLES - BEFORE & AFTER PROCESSING")
print("=" * 60)
print("\nThese are the working samples from 2 nights ago:")
print("- Raw HackRF captures (WAV) with static/noise")
print("- ElevenLabs processed (MP3) with crystal clear speech")
print("=" * 60)

for title, before, after in samples:
    print(f"\n{title}")
    print("-" * 40)

    print("▶️  BEFORE (Raw HackRF capture):")
    subprocess.run(["afplay", before])

    time.sleep(1)

    print("▶️  AFTER (ElevenLabs processed):")
    subprocess.run(["afplay", after])

    input("\nPress Enter for next sample...")

print("\n✅ That's what we need to achieve with new captures!")
print("The key: Find FM stations with SPEECH, not just music.")
