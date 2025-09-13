#!/usr/bin/env python3
"""
FM Demodulator for Malta Radio
Works with captured IQ data from HackRF
"""

import numpy as np
from scipy import signal
from scipy.io import wavfile
import sys
import os

print("=" * 60)
print("   🎭 MAGIC MALTA FM DEMODULATOR")
print("   103.7 MHz - Victoria, Gozo")
print("=" * 60)
print()

# First capture some data
freq = 103700000  # Magic Malta
print(f"📡 Capturing FM signal at {freq/1e6:.1f} MHz...")

# Capture 3 seconds
cmd = f"hackrf_transfer -r /tmp/malta_fm.raw -f {freq} -s 2000000 -a 1 -l 40 -g 30 -n 6000000 2>/dev/null"
result = os.system(cmd)

if result != 0:
    print("⚠️  Need permissions to capture. Trying with existing file...")
    # Check if we have any previous captures
    if not os.path.exists('/tmp/malta_fm.raw'):
        print("❌ No capture file found")
        sys.exit(1)

print("🔧 Demodulating FM signal...")

try:
    # Read the raw IQ data
    with open('/tmp/malta_fm.raw', 'rb') as f:
        raw = f.read()
    
    # Convert to complex IQ
    iq_raw = np.frombuffer(raw, dtype=np.int8)
    iq = (iq_raw[0::2] + 1j * iq_raw[1::2]).astype(np.float32) / 128.0
    
    print(f"   Samples: {len(iq):,}")
    
    # FM demodulation using phase difference
    phase = np.angle(iq)
    phase_diff = np.diff(np.unwrap(phase))
    
    # Low-pass filter and decimate
    fs = 2000000  # 2 MHz sample rate
    audio_fs = 48000  # 48 kHz audio
    
    # Design filter
    nyquist = fs / 2
    cutoff = 15000  # 15 kHz for FM audio
    sos = signal.butter(5, cutoff/nyquist, btype='low', output='sos')
    
    # Apply filter
    filtered = signal.sosfilt(sos, phase_diff)
    
    # Decimate to audio rate
    decimation = fs // audio_fs
    audio = signal.decimate(filtered, decimation, ftype='fir')
    
    # Apply de-emphasis filter (50 microseconds for EU)
    tau = 50e-6
    fc = 1/(2*np.pi*tau)
    b = [1-np.exp(-2*np.pi*fc/audio_fs), 0]
    a = [1, -np.exp(-2*np.pi*fc/audio_fs)]
    audio = signal.lfilter(b, a, audio)
    
    # Normalize
    audio = audio - np.mean(audio)
    max_val = np.max(np.abs(audio))
    if max_val > 0:
        audio = audio / max_val * 0.8
    
    # Save as WAV
    audio_int16 = (audio * 32767).astype(np.int16)
    wavfile.write('/tmp/malta_fm.wav', audio_fs, audio_int16)
    
    duration = len(audio) / audio_fs
    print(f"✅ Demodulated {duration:.1f} seconds of audio")
    print()
    
    # Play the audio
    print("🔊 Playing Magic Malta FM...")
    os.system('afplay /tmp/malta_fm.wav')
    
    print()
    print("🎉 Success! You just heard Magic Malta from Gozo!")
    print("💡 For live radio, use SDR++ with these settings:")
    print("   - Frequency: 103.7 MHz")
    print("   - Mode: WFM (Wide FM)")
    print("   - Bandwidth: 200 kHz")
    
except Exception as e:
    print(f"❌ Error: {e}")
    print("\n💡 Try using SDR++ for live FM reception")
