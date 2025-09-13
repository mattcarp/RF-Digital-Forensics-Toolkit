#!/usr/bin/env python3
"""
Diagnose why HackRF captures sound like white noise
Find out if signal is present but not demodulated correctly
"""

import numpy as np
import subprocess
import os
from scipy import signal as scipy_signal
from datetime import datetime

def capture_and_analyze(freq_mhz, duration=5):
    """Capture RF and analyze if there's actually a signal present"""
    
    print(f"\n{'='*60}")
    print(f"🔍 DIAGNOSTIC CAPTURE at {freq_mhz} MHz")
    print(f"{'='*60}")
    
    freq_hz = int(freq_mhz * 1e6)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # File paths
    iq_file = f"/tmp/diagnostic_{freq_mhz}MHz_{timestamp}.iq"
    
    # CRITICAL PARAMETERS FOR MALTA FM
    sample_rate = 2.4e6  # 2.4 MHz for FM broadcast (200 kHz channel)
    
    print("\n📡 CAPTURE PARAMETERS:")
    print(f"   Frequency: {freq_mhz} MHz ({freq_hz} Hz)")
    print(f"   Sample Rate: {sample_rate/1e6} MHz")
    print(f"   Duration: {duration} seconds")
    
    # Step 1: Capture with PROPER gain settings
    cmd = [
        'hackrf_transfer',
        '-r', iq_file,
        '-f', str(freq_hz),
        '-s', str(int(sample_rate)),
        '-n', str(int(sample_rate * duration)),
        '-a', '1',   # RF amp ON
        '-l', '32',  # LNA gain (0-40, use 32 for strong FM)
        '-g', '20'   # VGA gain (0-62, use 20 for FM)
    ]
    
    print("\n🎯 Capturing IQ data...")
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=duration+5)
    
    if not os.path.exists(iq_file):
        print("❌ Capture failed!")
        return None
    
    # Step 2: Analyze the IQ data
    print("\n📊 SIGNAL ANALYSIS:")
    print("-" * 40)
    
    # Read IQ data
    with open(iq_file, 'rb') as f:
        iq_raw = np.fromfile(f, dtype=np.uint8)
    
    # Convert to complex IQ
    iq_float = (iq_raw - 127.5) / 127.5
    iq_complex = iq_float[0::2] + 1j * iq_float[1::2]
    
    print(f"✓ Captured {len(iq_complex)} samples")
    
    # Check signal power
    signal_power = np.mean(np.abs(iq_complex) ** 2)
    signal_db = 10 * np.log10(signal_power + 1e-10)
    print(f"✓ Average Power: {signal_db:.1f} dB")
    
    # Check if signal is centered (carrier present)
    fft_data = np.fft.fft(iq_complex[:8192])
    fft_shifted = np.fft.fftshift(fft_data)
    fft_mag = np.abs(fft_shifted)
    
    center_idx = len(fft_mag) // 2
    carrier_power = fft_mag[center_idx]
    avg_power = np.mean(fft_mag)
    
    if carrier_power > avg_power * 3:
        print(f"✓ CARRIER DETECTED at center frequency!")
        carrier_present = True
    else:
        print(f"⚠️  No strong carrier - might be off-frequency")
        carrier_present = False
    
    # Step 3: Try FM demodulation
    print("\n🔊 FM DEMODULATION TEST:")
    print("-" * 40)
    
    # Method 1: Phase difference (standard FM demod)
    phase = np.angle(iq_complex)
    demod_fm = np.diff(np.unwrap(phase))
    
    # Check if demodulated audio has structure
    demod_power = np.var(demod_fm)
    print(f"✓ Demodulated variance: {demod_power:.6f}")
    
    if demod_power > 0.001:
        print("✓ Audio modulation detected!")
        
        # Downsample to audio rate
        decimation = int(sample_rate / 48000)
        audio = scipy_signal.decimate(demod_fm, decimation)
        
        # Normalize
        audio = audio / np.max(np.abs(audio))
        audio_16bit = (audio * 32767).astype(np.int16)
        
        # Save audio
        import wave
        audio_file = f"/tmp/diagnostic_{freq_mhz}MHz_{timestamp}.wav"
        with wave.open(audio_file, 'w') as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(48000)
            wav.writeframes(audio_16bit.tobytes())
        
        print(f"✓ Audio saved: {audio_file}")
        
        # Check audio spectrum
        audio_fft = np.fft.rfft(audio_16bit)
        freqs = np.fft.rfftfreq(len(audio_16bit), 1/48000)
        
        # Check for speech frequencies (300-3400 Hz)
        speech_band = np.where((freqs > 300) & (freqs < 3400))[0]
        speech_power = np.mean(np.abs(audio_fft[speech_band]))
        
        if speech_power > 100:
            print(f"✓ SPEECH FREQUENCIES PRESENT! Power: {speech_power:.0f}")
            return audio_file
        else:
            print(f"⚠️  Weak speech content. Power: {speech_power:.0f}")
    else:
        print("❌ No FM modulation detected - pure carrier or noise")
    
    # Cleanup
    os.remove(iq_file)
    
    return None

def test_known_stations():
    """Test with known strong FM stations in Malta"""
    
    print("\n" + "="*60)
    print("🎯 TESTING KNOWN MALTA FM STATIONS")
    print("="*60)
    
    # Strong FM stations in Malta
    test_freqs = [
        ("Bay Radio", 89.7),
        ("ONE Radio", 92.7),
        ("NET FM", 96.6),
        ("Radio Malta", 93.7),
        ("Magic Malta", 91.7),
    ]
    
    results = []
    
    for name, freq in test_freqs:
        print(f"\n📻 Testing {name} at {freq} MHz...")
        audio_file = capture_and_analyze(freq, duration=3)
        
        if audio_file:
            print(f"✅ SUCCESS! {name} captured with audio")
            # Play a snippet
            subprocess.run(['afplay', '-t', '2', audio_file], capture_output=True)
            results.append((name, freq, True))
        else:
            print(f"❌ FAILED to capture {name}")
            results.append((name, freq, False))
    
    # Summary
    print("\n" + "="*60)
    print("📋 DIAGNOSTIC SUMMARY")
    print("="*60)
    
    success_count = sum(1 for _, _, success in results if success)
    
    if success_count == 0:
        print("❌ NO STATIONS CAPTURED SUCCESSFULLY")
        print("\nPOSSIBLE ISSUES:")
        print("1. Antenna not connected properly")
        print("2. Wrong antenna for FM band (88-108 MHz)")
        print("3. Inside building with poor reception")
        print("4. Gain settings too low/high")
        print("5. HackRF hardware issue")
        print("\nTRY:")
        print("- Move to window or outside")
        print("- Check antenna connection")
        print("- Use a proper FM antenna (not the stock telescopic)")
    elif success_count < 3:
        print(f"⚠️  PARTIAL SUCCESS: {success_count}/{len(test_freqs)} stations")
        print("Signal is weak - try better antenna position")
    else:
        print(f"✅ SUCCESS: {success_count}/{len(test_freqs)} stations captured!")
        print("Your HackRF setup is working correctly")
    
    return results

if __name__ == "__main__":
    # Kill any zombies first
    subprocess.run(['killall', 'hackrf_transfer'], capture_output=True)
    import time
    time.sleep(1)
    
    test_known_stations()