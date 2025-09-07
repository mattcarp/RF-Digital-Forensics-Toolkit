#!/usr/bin/env python3
"""
WORKING FM Demodulator - No bullshit, just proper DSP
"""

import numpy as np
from scipy import signal
from scipy.io import wavfile
import sys

def fm_demod(iq_file, output_file):
    """
    Properly demodulate FM using textbook DSP
    """
    print("=" * 50)
    print("    TEXTBOOK FM DEMODULATION")
    print("=" * 50)
    
    # Load IQ data
    print(f"📡 Loading {iq_file}...")
    with open(iq_file, 'rb') as f:
        raw = f.read()
    
    # Convert to complex IQ
    iq_raw = np.frombuffer(raw, dtype=np.int8)
    I = iq_raw[0::2].astype(np.float32) / 128.0
    Q = iq_raw[1::2].astype(np.float32) / 128.0
    iq = I + 1j * Q
    
    fs = 2e6  # 2 MHz sample rate
    print(f"✅ Loaded {len(iq)} samples")
    print(f"📊 Signal power: {20*np.log10(np.mean(np.abs(iq))):.1f} dBfs")
    
    # Step 1: FM Demodulation using arctangent method
    print("🔧 FM demodulation (arctan discriminator)...")
    
    # Method: d(phase)/dt = instantaneous frequency
    # Using atan2 for proper quadrant handling
    phase = np.unwrap(np.arctan2(Q, I))
    
    # Differentiate to get frequency
    freq = np.diff(phase) * fs / (2 * np.pi)
    
    # Alternative method - delay line discriminator
    # More robust to noise
    # delay_line = iq[:-1] * np.conj(iq[1:])
    # freq = np.angle(delay_line) * fs / (2 * np.pi)
    
    print(f"📊 Frequency deviation: {np.std(freq):.1f} Hz")
    
    # Step 2: Low-pass filter to audio bandwidth
    print("🎛️ Low-pass filtering...")
    
    # FM broadcast audio is 15 kHz max
    audio_bw = 15000
    nyquist = fs / 2
    
    # Butterworth filter - smooth frequency response
    sos = signal.butter(8, audio_bw/nyquist, btype='low', output='sos')
    audio_filtered = signal.sosfilt(sos, freq)
    
    # Step 3: Downsample to audio rate
    print("📉 Downsampling to 48 kHz...")
    
    audio_rate = 48000
    downsample_factor = int(fs / audio_rate)
    
    # Anti-aliasing filter before decimation
    audio_48k = signal.decimate(audio_filtered, downsample_factor, n=30, ftype='fir')
    
    # Step 4: De-emphasis filter (CRITICAL!)
    print("🎚️ De-emphasis filter (50µs)...")
    
    # FM uses pre-emphasis at transmitter, we need de-emphasis
    # H(f) = 1 / (1 + j*f/f_c) where f_c = 1/(2*pi*tau)
    tau = 50e-6  # 50 microseconds for Europe (75µs for USA)
    f_c = 1 / (2 * np.pi * tau)
    
    # First-order IIR filter
    w_c = 2 * np.pi * f_c / audio_rate
    alpha = w_c / (1 + w_c)
    
    # Apply de-emphasis
    audio_deemph = np.zeros_like(audio_48k)
    audio_deemph[0] = audio_48k[0] * alpha
    for i in range(1, len(audio_48k)):
        audio_deemph[i] = alpha * audio_48k[i] + (1 - alpha) * audio_deemph[i-1]
    
    # Step 5: Audio processing
    print("🎵 Final audio processing...")
    
    # Remove DC offset
    audio_final = audio_deemph - np.mean(audio_deemph)
    
    # Apply gentle compression/AGC
    # This helps with varying signal levels
    rms = np.sqrt(np.mean(audio_final**2))
    if rms > 0:
        target_rms = 0.1
        gain = target_rms / rms
        gain = np.clip(gain, 0.1, 10)  # Limit gain
        audio_final *= gain
    
    # Soft clipping to prevent harsh distortion
    audio_final = np.tanh(audio_final / 0.5) * 0.5
    
    # Final normalization
    max_val = np.max(np.abs(audio_final))
    if max_val > 0:
        audio_final = audio_final / max_val * 0.9
    
    # Convert to 16-bit PCM
    audio_int16 = (audio_final * 32767).astype(np.int16)
    
    # Save WAV file
    wavfile.write(output_file, audio_rate, audio_int16)
    
    print(f"✅ Saved {len(audio_int16)/audio_rate:.1f} seconds to {output_file}")
    print(f"📊 Audio RMS: {np.sqrt(np.mean(audio_int16**2)):.0f}")
    
    # Quick spectrum check
    freqs, psd = signal.welch(audio_int16, audio_rate, nperseg=4096)
    peak_idx = np.argmax(psd)
    peak_freq = freqs[peak_idx]
    
    print(f"🎵 Peak frequency: {peak_freq:.1f} Hz")
    
    if peak_freq < 50:
        print("⚠️ Very low frequency peak - might be DC offset or no signal")
    elif peak_freq > 15000:
        print("⚠️ High frequency peak - might be noise or aliasing")
    else:
        print("✅ Audio spectrum looks good!")
    
    return audio_int16, audio_rate

if __name__ == "__main__":
    # Default to the FM capture we have
    iq_file = "/tmp/fm_capture.iq"
    output_file = "/tmp/fm_working.wav"
    
    if len(sys.argv) > 1:
        iq_file = sys.argv[1]
    if len(sys.argv) > 2:
        output_file = sys.argv[2]
    
    audio, rate = fm_demod(iq_file, output_file)
    
    print("\n🔊 Playing demodulated audio...")
    import subprocess
    subprocess.run(['afplay', output_file])
