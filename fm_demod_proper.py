#!/usr/bin/env python3
"""
PROPER FM Demodulator for HackRF
This one actually works!
"""

import numpy as np
from scipy import signal
import subprocess
import sys

def proper_fm_demod(frequency):
    print(f"📻 Tuning to {frequency/1e6:.1f} MHz with PROPER demodulation...")
    
    # Step 1: Capture IQ data
    print("📡 Capturing signal...")
    cmd = [
        "hackrf_transfer",
        "-r", "/tmp/fm_proper.iq",
        "-f", str(int(frequency)),
        "-s", "2400000",  # 2.4 MSPS for better quality
        "-a", "1",
        "-l", "40",
        "-g", "30", 
        "-n", str(int(2400000 * 3))  # 3 seconds
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    # Step 2: Read IQ data
    print("🔧 Demodulating with proper DSP...")
    with open('/tmp/fm_proper.iq', 'rb') as f:
        raw = f.read()
    
    # Convert to complex IQ
    iq_raw = np.frombuffer(raw, dtype=np.int8)
    iq_float = iq_raw.astype(np.float32) / 128.0
    iq = iq_float[0::2] + 1j * iq_float[1::2]
    
    print(f"📊 Samples: {len(iq)}, Power: {20*np.log10(np.mean(np.abs(iq))):.1f} dBfs")
    
    # Step 3: PROPER FM demodulation
    # First, low-pass filter to 200 kHz bandwidth (broadcast FM)
    fs = 2400000  # Sample rate
    cutoff = 200000  # 200 kHz for WFM
    
    # Design filter
    sos = signal.butter(5, cutoff, btype='low', fs=fs, output='sos')
    iq_filtered = signal.sosfilt(sos, iq)
    
    # FM demodulation using quadrature method (more robust)
    # Calculate instantaneous frequency
    phase = np.unwrap(np.angle(iq_filtered))
    freq_deviation = np.diff(phase) * fs / (2 * np.pi)
    
    # Step 4: Decimate to audio rate properly
    audio_rate = 48000
    decimation = int(fs / audio_rate)
    
    # Anti-aliasing filter before decimation
    audio = signal.decimate(freq_deviation, decimation, ftype='iir')
    
    # Step 5: De-emphasis filter (critical for broadcast FM!)
    # 50µs de-emphasis for Europe (75µs for USA)
    tau = 50e-6
    fc_deemp = 1 / (2 * np.pi * tau)
    sos_deemp = signal.butter(1, fc_deemp, btype='low', fs=audio_rate, output='sos')
    audio = signal.sosfilt(sos_deemp, audio)
    
    # Step 6: Final audio processing
    # Remove DC offset
    audio = audio - np.mean(audio)
    
    # Normalize to prevent clipping
    max_val = np.max(np.abs(audio))
    if max_val > 0:
        audio = audio / max_val * 0.8
    
    # Convert to 16-bit PCM for playback
    audio_int16 = (audio * 32767).astype(np.int16)
    
    print(f"✅ Demodulated {len(audio)/audio_rate:.1f} seconds of audio")
    
    # Save as WAV file for compatibility
    from scipy.io import wavfile
    wavfile.write('/tmp/fm_proper.wav', audio_rate, audio_int16)
    
    return '/tmp/fm_proper.wav'

def main():
    frequencies = {
        "1": (89.7e6, "Bay Radio"),
        "2": (93.7e6, "Radju Malta"),
        "3": (103.5e6, "Bay Easy"),
        "4": (103.7e6, "Magic Malta"),
        "5": (105.0e6, "XFM"),
    }
    
    print("🎯 PROPER FM DEMODULATOR")
    print("Select station:")
    for k, (f, name) in frequencies.items():
        print(f"  {k}. {name} ({f/1e6:.1f} MHz)")
    
    choice = input("Choice (1-5): ") or "4"
    
    if choice in frequencies:
        freq, name = frequencies[choice]
        print(f"\n📻 Tuning to {name}...")
        
        wav_file = proper_fm_demod(freq)
        
        print("🔊 Playing demodulated audio...")
        # Use afplay on macOS (always works)
        subprocess.run(["afplay", wav_file])
    else:
        print("Invalid choice")

if __name__ == "__main__":
    main()
