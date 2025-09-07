#!/usr/bin/env python3
"""
Compare our FM demodulation with what SDR++ actually receives
This will prove if it's a demod problem or antenna/hardware problem
"""

import numpy as np
import subprocess
import os
from scipy import signal
import wave

def capture_raw_iq(freq_mhz=89.7, duration=5):
    """Capture raw IQ exactly as SDR++ would see it"""
    print(f"\n📡 Capturing {freq_mhz} MHz for {duration} seconds...")
    
    freq_hz = int(freq_mhz * 1e6)
    iq_file = f"/tmp/test_{freq_mhz}.iq"
    
    # EXACT settings that SDR++ uses for FM
    sample_rate = 2.4e6  # 2.4 MSPS standard for wideband FM
    
    cmd = [
        'hackrf_transfer',
        '-r', iq_file,
        '-f', str(freq_hz),
        '-s', str(int(sample_rate)),
        '-n', str(int(sample_rate * duration)),
        '-a', '1',   # RF amp ON (same as SDR++)
        '-l', '24',  # Medium LNA gain
        '-g', '24'   # Medium VGA gain
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if os.path.exists(iq_file):
        print(f"✅ Captured {os.path.getsize(iq_file)/1e6:.1f} MB of IQ data")
        return iq_file, sample_rate
    else:
        print("❌ Capture failed!")
        return None, None

def demodulate_fm_properly(iq_file, sample_rate):
    """FM demod EXACTLY like SDR++ does it"""
    print("\n🔧 Demodulating with proper FM algorithm...")
    
    # Read IQ data
    iq_raw = np.fromfile(iq_file, dtype=np.uint8)
    
    # Convert to complex exactly as SDR++ does
    i = (iq_raw[0::2].astype(np.float32) - 127.5) / 127.5
    q = (iq_raw[1::2].astype(np.float32) - 127.5) / 127.5
    iq_complex = i + 1j * q
    
    print(f"  Samples: {len(iq_complex)}")
    print(f"  Power: {np.mean(np.abs(iq_complex)**2):.4f}")
    
    # FM Demodulation - Quadrature method (what SDR++ uses)
    # Step 1: Compute instantaneous phase
    phase = np.angle(iq_complex)
    
    # Step 2: Unwrap phase to avoid discontinuities
    phase_unwrapped = np.unwrap(phase)
    
    # Step 3: Differentiate to get frequency
    freq_deviation = np.diff(phase_unwrapped) * sample_rate / (2 * np.pi)
    
    # Step 4: De-emphasis filter (used in FM broadcast)
    # 75 microsecond de-emphasis for US/Europe FM
    tau = 75e-6
    cutoff = 1 / (2 * np.pi * tau)
    
    # Create de-emphasis filter
    b, a = signal.butter(1, cutoff / (sample_rate/2), btype='low')
    audio_deemphasized = signal.filtfilt(b, a, freq_deviation)
    
    # Step 5: Decimate to audio rate
    audio_rate = 48000
    decimation = int(sample_rate / audio_rate)
    
    # Anti-aliasing filter before decimation
    audio_filtered = signal.decimate(audio_deemphasized, decimation)
    
    # Step 6: Normalize
    audio_normalized = audio_filtered / np.max(np.abs(audio_filtered))
    
    # Convert to 16-bit PCM
    audio_pcm = (audio_normalized * 32767).astype(np.int16)
    
    # Save
    output_file = iq_file.replace('.iq', '_demod.wav')
    with wave.open(output_file, 'w') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(audio_rate)
        wav.writeframes(audio_pcm.tobytes())
    
    print(f"✅ Demodulated audio saved: {output_file}")
    
    # Analyze quality
    analyze_audio_quality(audio_pcm, audio_rate)
    
    return output_file

def analyze_audio_quality(audio, sample_rate):
    """Check if demodulated audio actually contains speech/music"""
    print("\n📊 Audio Quality Analysis:")
    
    # FFT to check frequency content
    freqs = np.fft.rfftfreq(len(audio), 1/sample_rate)
    fft = np.abs(np.fft.rfft(audio))
    
    # Check different frequency bands
    bass = np.mean(fft[(freqs > 20) & (freqs < 250)])
    midrange = np.mean(fft[(freqs > 250) & (freqs < 4000)])
    treble = np.mean(fft[(freqs > 4000) & (freqs < 15000)])
    
    print(f"  Bass (20-250 Hz): {bass:.1f}")
    print(f"  Midrange (250-4000 Hz): {midrange:.1f}")
    print(f"  Treble (4-15 kHz): {treble:.1f}")
    
    if midrange > bass * 0.5 and midrange > treble * 0.5:
        print("  ✅ Frequency balance suggests speech/music present!")
    else:
        print("  ⚠️  Unusual frequency balance - might be noise")
    
    # Check for silence vs activity
    rms = np.sqrt(np.mean(audio**2))
    print(f"  RMS Level: {20*np.log10(rms/32768):.1f} dBFS")
    
    if rms > 1000:
        print("  ✅ Good signal level")
    else:
        print("  ⚠️  Very weak signal")

def main():
    print("="*60)
    print("🔬 FM DEMODULATION TEST")
    print("="*60)
    print("\n1. First, tune SDR++/CubicSDR to 89.7 MHz (Bay Radio)")
    print("2. Verify you can hear audio in SDR++")
    print("3. Then run this script to compare demodulation")
    
    input("\nPress Enter when SDR++ is receiving Bay Radio...")
    
    # Kill SDR++ to free the HackRF
    print("\n⏸️  Pausing SDR++ to capture with HackRF...")
    subprocess.run(['killall', 'CubicSDR'], capture_output=True)
    subprocess.run(['killall', 'sdrpp'], capture_output=True)
    
    # Capture
    iq_file, sample_rate = capture_raw_iq(89.7, 5)
    
    if iq_file:
        # Demodulate
        audio_file = demodulate_fm_properly(iq_file, sample_rate)
        
        # Play result
        print("\n🔊 Playing demodulated audio (3 seconds)...")
        subprocess.run(['afplay', '-t', '3', audio_file])
        
        print("\n" + "="*60)
        print("COMPARISON:")
        print("- If SDR++ had clear audio but this is noise: DEMOD PROBLEM")
        print("- If both have noise: ANTENNA/SIGNAL PROBLEM")
        print("- If both have clear audio: OUR DEMOD WORKS!")
        print("="*60)

if __name__ == "__main__":
    # Kill any zombies
    subprocess.run(['killall', 'hackrf_transfer'], capture_output=True)
    main()