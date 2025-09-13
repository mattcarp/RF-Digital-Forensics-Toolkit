#!/usr/bin/env python3
"""
PROPER FM Demodulator using correct DSP
This time, we'll do it right!
"""

import numpy as np
from scipy import signal as scipy_signal
from scipy.io import wavfile
import subprocess
import os

def proper_fm_demodulation():
    """
    Correctly demodulate FM using proper DSP techniques
    """
    print("📡 Using existing capture at /tmp/fm_capture.iq")
    
    if not os.path.exists('/tmp/fm_capture.iq'):
        print("❌ No capture file found. Run a capture first!")
        return False
    
    # Read the IQ data
    print("📖 Reading IQ data...")
    with open('/tmp/fm_capture.iq', 'rb') as f:
        raw = f.read()
    
    # Convert to complex float
    iq_raw = np.frombuffer(raw, dtype=np.int8)
    iq_float = iq_raw.astype(np.float32) / 128.0
    iq = iq_float[0::2] + 1j * iq_float[1::2]
    
    print(f"✅ Loaded {len(iq)} samples")
    print(f"📊 Signal power: {20*np.log10(np.mean(np.abs(iq))):.1f} dBfs")
    
    # Parameters
    fs = 2000000  # 2 MHz sample rate
    audio_fs = 48000  # Target audio rate
    
    # Step 1: Proper FM demodulation using arctan method
    print("🔧 Demodulating FM (proper method)...")
    
    # Method 1: Polar discriminator (more robust)
    # Calculate instantaneous phase
    z = iq * np.conj(np.roll(iq, 1))  # Multiply by conjugate of delayed signal
    demod = np.angle(z[1:])  # Extract phase (this IS the frequency)
    
    # Alternative Method 2: Classic differentiation
    # phase = np.unwrap(np.angle(iq))
    # demod = np.diff(phase) * fs / (2 * np.pi)
    
    # Step 2: Low-pass filter to audio bandwidth (15 kHz for FM broadcast)
    print("🎛️ Filtering to audio bandwidth...")
    cutoff = 15000  # 15 kHz for broadcast FM
    nyquist = fs / 2
    
    # Design a proper low-pass filter
    order = 5
    sos = scipy_signal.butter(order, cutoff/nyquist, btype='low', output='sos')
    audio_filtered = scipy_signal.sosfilt(sos, demod)
    
    # Step 3: Proper decimation to audio rate
    print("📉 Resampling to 48kHz...")
    decimation_factor = fs // audio_fs
    
    # Anti-aliasing filter before decimation
    audio_decimated = scipy_signal.decimate(audio_filtered, decimation_factor, ftype='fir')
    
    # Step 4: De-emphasis filter (CRITICAL for broadcast FM!)
    print("🎚️ Applying de-emphasis (European 50µs)...")
    
    # De-emphasis: H(f) = 1 / (1 + j*2*pi*f*tau)
    tau = 50e-6  # 50 microseconds for Europe
    
    # Create de-emphasis filter
    # This is a first-order low-pass with fc = 1/(2*pi*tau)
    fc = 1.0 / (2.0 * np.pi * tau)
    w = 2 * np.pi * fc / audio_fs
    
    # Bilinear transform for digital filter
    b_de = [1-np.exp(-w), 0]
    a_de = [1, -np.exp(-w)]
    
    audio_deemphasized = scipy_signal.lfilter(b_de, a_de, audio_decimated)
    
    # Step 5: Final audio processing
    print("🎵 Final audio processing...")
    
    # Remove DC offset
    audio_final = audio_deemphasized - np.mean(audio_deemphasized)
    
    # Normalize without clipping
    max_val = np.max(np.abs(audio_final))
    if max_val > 0:
        audio_final = audio_final / max_val * 0.8  # Leave headroom
    
    # Convert to 16-bit PCM
    audio_int16 = (audio_final * 32767).astype(np.int16)
    
    # Save as WAV
    output_file = '/tmp/fm_proper_demod.wav'
    wavfile.write(output_file, audio_fs, audio_int16)
    
    print(f"✅ Saved {len(audio_int16)/audio_fs:.1f} seconds to {output_file}")
    
    # Play it
    print("🔊 Playing demodulated audio...")
    subprocess.run(['afplay', output_file])
    
    return True

def test_with_tone():
    """
    Generate a test tone to verify audio playback works
    """
    print("🎵 Generating test tone to verify audio...")
    fs = 48000
    duration = 2
    frequency = 440  # A4 note
    
    t = np.linspace(0, duration, int(fs * duration))
    tone = np.sin(2 * np.pi * frequency * t)
    tone_int16 = (tone * 32767 * 0.3).astype(np.int16)
    
    wavfile.write('/tmp/test_tone.wav', fs, tone_int16)
    print("Playing 440Hz test tone (should be clear)...")
    subprocess.run(['afplay', '/tmp/test_tone.wav'])

if __name__ == "__main__":
    print("=" * 60)
    print("    PROPER FM DEMODULATOR WITH CORRECT DSP")
    print("=" * 60)
    print()
    
    print("Testing audio first...")
    test_with_tone()
    
    print("\nNow demodulating FM...")
    if not proper_fm_demodulation():
        print("\n⚠️ Make sure you have a capture at /tmp/fm_capture.iq")
        print("Run: hackrf_transfer -r /tmp/fm_capture.iq -f 103700000 -s 2000000 -a 1 -l 40 -g 30 -n 10000000")
