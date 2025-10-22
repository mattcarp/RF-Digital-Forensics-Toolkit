#!/usr/bin/env python3
"""
Quick Speech Scanner - Find talk radio/news in Malta
"""

import os
import subprocess
import time

import numpy as np

# Malta stations likely to have speech/news
SPEECH_STATIONS = {
    89.7: "Radio Malta - NEWS/TALK",
    93.7: "Radio Malta 2 - NEWS",
    100.3: "NET FM - NEWS/TALK",
    103.5: "Magic Malta - MUSIC+NEWS",
    106.0: "ONE Radio - NEWS/TALK",
}

print("=" * 60)
print("   🎙️  MALTA SPEECH CONTENT SCANNER")
print("   Looking for news/talk radio...")
print("=" * 60)
print()


def capture_fm(freq_mhz, duration=10):
    """Capture FM radio"""
    freq_hz = int(freq_mhz * 1e6)
    iq_file = f"/tmp/fm_{freq_mhz}.iq"

    print(f"📻 Capturing {freq_mhz} MHz for {duration} seconds...")

    cmd = [
        "hackrf_transfer",
        "-r",
        iq_file,
        "-f",
        str(freq_hz),
        "-s",
        "2000000",
        "-a",
        "1",
        "-l",
        "32",
        "-g",
        "20",
        "-n",
        str(2000000 * duration),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if os.path.exists(iq_file):
        # Quick FM demod
        print("   Demodulating...")
        with open(iq_file, "rb") as f:
            raw = f.read()

        iq = np.frombuffer(raw, dtype=np.int8).astype(np.float32) / 128.0
        iq_complex = iq[0::2] + 1j * iq[1::2]

        # FM demod
        phase = np.unwrap(np.angle(iq_complex))
        fm_demod = np.diff(phase)

        # Downsample to audio
        audio = fm_demod[::40]

        # Save audio
        audio_file = f"/tmp/fm_{freq_mhz}_audio.raw"
        audio.astype(np.float32).tofile(audio_file)

        # Quick energy check
        energy = np.mean(np.abs(audio))
        print(f"   Signal energy: {energy:.4f}")

        if energy > 0.001:
            print("   ✅ Active signal detected!")
            # Play a snippet
            subprocess.run(
                f"play -q -t raw -r 50000 -b 32 -c 1 -e float {audio_file} trim 0 3",
                shell=True,
            )
            return audio_file
        else:
            print("   ❌ Weak/no signal")
            return None
    else:
        print("   ❌ Capture failed")
        return None


# Scan speech stations
print("Scanning for speech content...")
print()

captured_files = []
for freq, name in SPEECH_STATIONS.items():
    print(f"Station: {name}")
    audio_file = capture_fm(freq, duration=5)
    if audio_file:
        captured_files.append((freq, name, audio_file))
    print()
    time.sleep(1)

print("=" * 60)
print(f"Found {len(captured_files)} active stations with potential speech:")
for freq, name, file in captured_files:
    print(f"  {freq} MHz - {name}")
    print(f"    File: {file}")

if captured_files:
    print()
    print("🎯 Next step: Process with ElevenLabs for noise removal!")
    print("   python3 process_rf_capture.py <audio_file>")
