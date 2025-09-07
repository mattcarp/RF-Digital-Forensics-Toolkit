#!/usr/bin/env python3
"""
THE ACTUAL WORKING FM DEMODULATOR
Uses proper quadrature demod like GNU Radio
"""

import numpy as np
import subprocess
import sys
from scipy import signal

def capture_fm(freq_mhz, duration=5):
    """Capture IQ samples"""
    print(f"📡 Capturing {duration}s at {freq_mhz} MHz...")
    
    # Kill existing
    subprocess.run("killall hackrf_transfer 2>/dev/null", shell=True)
    
    # Capture with good settings
    cmd = f"hackrf_transfer -r /tmp/fm.iq -f {int(freq_mhz*1e6)} -s 2400000 -n {int(2400000*duration)} -a 1 -l 32 -g 20"
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    # Check signal strength
    for line in result.stderr.split('\n'):
        if "average power" in line:
            print(f"📊 {line.strip()}")
    
    return "/tmp/fm.iq"

def demodulate_wbfm(iq_file, audio_file="/tmp/fm_audio.wav"):
    """Wide-band FM demodulation - GNU Radio style"""
    print("🔧 Demodulating FM (proper WBFM method)...")
    
    # Read IQ data
    with open(iq_file, 'rb') as f:
        raw = f.read()
    
    # Convert to complex float
    iq = np.frombuffer(raw, dtype=np.int8).astype(np.float32) / 128.0
    I = iq[0::2]
    Q = iq[1::2]
    complex_signal = I + 1j*Q
    
    # PROPER WBFM DEMODULATION
    # This is the GNU Radio method that actually works!
    
    # Step 1: Quadrature demodulation
    # The instantaneous frequency is the derivative of the phase
    quadrature = complex_signal[1:] * np.conj(complex_signal[:-1])
    demod = np.angle(quadrature)
    
    # Step 2: Scale by the FM deviation
    # For WBFM, deviation is 75kHz, sample rate is 2.4MHz
    deviation = 75000
    sample_rate = 2400000
    demod = demod * sample_rate / (2.0 * np.pi * deviation)
    
    # Step 3: Low-pass filter to 15kHz (audio bandwidth)
    audio_cutoff = 15000
    nyquist = sample_rate / 2
    b, a = signal.butter(6, audio_cutoff/nyquist, btype='low')
    audio_filtered = signal.filtfilt(b, a, demod)
    
    # Step 4: Decimate to 48kHz
    decimation = int(sample_rate / 48000)
    audio_48k = signal.decimate(audio_filtered, decimation, ftype='iir', zero_phase=True)
    
    # Step 5: De-emphasis (50us for Europe)
    # H(f) = 1/(1 + j*f/f_c) where f_c = 1/(2*pi*tau)
    tau = 50e-6
    f_c = 1.0 / (2.0 * np.pi * tau)
    w_c = 2.0 * np.pi * f_c / 48000  # Normalized frequency
    b_de = [1-np.exp(-w_c)]
    a_de = [1, -np.exp(-w_c)]
    audio_final = signal.lfilter(b_de, a_de, audio_48k)
    
    # Step 6: Normalize and save
    audio_final = audio_final / np.max(np.abs(audio_final)) * 0.9
    audio_int16 = (audio_final * 32767).astype(np.int16)
    
    # Write WAV
    import wave
    with wave.open(audio_file, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2) 
        w.setframerate(48000)
        w.writeframes(audio_int16.tobytes())
    
    print(f"✅ Saved to {audio_file}")
    print(f"📊 Peak level: {np.max(np.abs(audio_int16))/32767*100:.0f}%")
    
    # Check if we got real audio or noise
    # Real audio has more dynamic range
    rms = np.sqrt(np.mean(audio_int16**2))
    peak = np.max(np.abs(audio_int16))
    crest_factor = peak / rms if rms > 0 else 0
    
    if crest_factor > 3:
        print("🎵 Looks like real audio (not just noise)!")
    else:
        print("⚠️  Might be noise - try a different frequency")
    
    return audio_file

if __name__ == "__main__":
    freq = float(sys.argv[1]) if len(sys.argv) > 1 else 103.7
    
    print("\n" + "="*60)
    print(f"   📻 FM RADIO RECEIVER - {freq} MHz")
    print("="*60 + "\n")
    
    # Capture
    iq_file = capture_fm(freq, 5)
    
    # Demodulate
    audio_file = demodulate_wbfm(iq_file)
    
    # Play
    print("\n🔊 Playing FM audio...")
    subprocess.run(f"play {audio_file}", shell=True)
    
    print("\n💡 If you hear white noise, try:")
    print("   - Different frequency: python3 fm_working_final.py 89.7")
    print("   - Move antenna")
    print("   - Check signal with: hackrf_transfer -r - -f 103700000 -s 2000000 -n 1000000 2>&1 | grep power")