#!/usr/bin/env python3
"""
Mission-Critical Scanner - Focuses on distress and threat detection
Aligned with project mission: Catch bad actors + Save lives
"""

import subprocess
import time
import os
import sys
import numpy as np
from datetime import datetime

# Mission-critical frequencies aligned with our goals
MISSION_FREQUENCIES = {
    # DISTRESS & EMERGENCY (Save Lives)
    "MARITIME_DISTRESS_CH16": 156.800,  # International distress/safety - PRIMARY TARGET
    "AVIATION_EMERGENCY": 121.500,      # Aircraft emergency, ELT beacons
    "DSC_DISTRESS": 156.525,           # Digital selective calling for automated distress
    
    # MALTA MARITIME CONTROL (Catch Bad Actors)
    "VALLETTA_PORT": 156.450,          # Port control - smuggling interdiction
    "MALTA_COAST_GUARD": 156.675,      # Malta Radio - search and rescue
    
    # VESSEL TRACKING (Both missions)
    "AIS_CHANNEL_1": 161.975,          # Automatic Identification System
    "AIS_CHANNEL_2": 162.025,          # AIS - detect spoofing/dark vessels
    
    # INTER-SHIP (Monitor suspicious activity)
    "SHIP_TO_SHIP_6": 156.300,         # Often used for coordination
    "BRIDGE_TO_BRIDGE": 156.650,       # Navigation safety
}

def scan_frequency(freq_mhz, duration=5, description=""):
    """Scan a specific frequency and return signal strength"""
    freq_hz = int(freq_mhz * 1e6)
    print(f"\n{'='*60}")
    print(f"🎯 SCANNING: {description}")
    print(f"📡 Frequency: {freq_mhz:.3f} MHz")
    print(f"⏱️  Duration: {duration} seconds")
    
    # Capture IQ data
    iq_file = f"/tmp/mission_{freq_mhz:.3f}.iq"
    samples = int(2.048e6 * duration)  # 2.048 MHz sample rate
    
    cmd = [
        'hackrf_transfer',
        '-r', iq_file,
        '-f', str(freq_hz),
        '-s', '2048000',
        '-n', str(samples),
        '-a', '1',   # RF amp on for better range
        '-l', '40',  # LNA gain increased for weak signals
        '-g', '30'   # VGA gain
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=duration+2)
        
        if os.path.exists(iq_file):
            # Analyze the capture
            signal_strength = analyze_capture(iq_file, freq_mhz, description)
            
            # Clean up
            os.remove(iq_file)
            return signal_strength
        else:
            print("❌ No capture file created")
            return -100
            
    except subprocess.TimeoutExpired:
        print("⏱️  Timeout during capture")
        return -100
    except Exception as e:
        print(f"❌ Error: {e}")
        return -100

def analyze_capture(iq_file, freq_mhz, description):
    """Analyze captured IQ data for intelligible signals"""
    try:
        # Read IQ data
        with open(iq_file, 'rb') as f:
            iq_data = np.fromfile(f, dtype=np.uint8)
        
        if len(iq_data) == 0:
            print("⚠️  Empty capture file")
            return -100
        
        # Convert to complex IQ
        iq_float = (iq_data - 127.5) / 127.5
        iq_complex = iq_float[0::2] + 1j * iq_float[1::2]
        
        # Calculate signal metrics
        signal_power = np.mean(np.abs(iq_complex) ** 2)
        signal_db = 10 * np.log10(signal_power + 1e-10)
        
        # Peak detection for activity
        peak_power = np.max(np.abs(iq_complex) ** 2)
        peak_db = 10 * np.log10(peak_power + 1e-10)
        
        # Variance indicates modulation/activity
        signal_variance = np.var(np.abs(iq_complex))
        
        print(f"📊 Signal Power: {signal_db:.1f} dB")
        print(f"📈 Peak Power: {peak_db:.1f} dB")
        print(f"📉 Variance: {signal_variance:.4f}")
        
        # Intelligibility thresholds
        if signal_db > -25 and signal_variance > 0.001:
            print(f"🔊 STRONG INTELLIGIBLE SIGNAL DETECTED!")
            print(f"⚠️  MISSION RELEVANT: {description}")
            
            # For voice channels, attempt demodulation
            if "AIS" not in description:
                demodulate_and_save(iq_complex, freq_mhz, description)
            
            return signal_db
        elif signal_db > -35:
            print(f"🔉 Moderate activity detected")
            return signal_db
        else:
            print(f"🔇 No significant activity")
            return signal_db
            
    except Exception as e:
        print(f"❌ Analysis error: {e}")
        return -100

def demodulate_and_save(iq_complex, freq_mhz, description):
    """Demodulate FM and save audio for mission-critical signals"""
    try:
        # FM demodulation
        phase = np.angle(iq_complex)
        demod = np.diff(np.unwrap(phase))
        
        # Check if there's actual audio content
        if np.max(np.abs(demod)) > 0:
            # Normalize
            demod_norm = demod / np.max(np.abs(demod))
            
            # Convert to audio
            audio = (demod_norm * 32767).astype(np.int16)
            
            # Save with mission context
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_desc = description.replace(" ", "_").replace("/", "_")
            audio_file = f"/tmp/MISSION_{safe_desc}_{timestamp}.wav"
            
            import wave
            with wave.open(audio_file, 'w') as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(48000)
                wav.writeframes(audio.tobytes())
            
            print(f"💾 MISSION AUDIO SAVED: {audio_file}")
            print(f"🎯 Ready for ElevenLabs processing and transcription")
            
    except Exception as e:
        print(f"❌ Demodulation error: {e}")

def main():
    """Main mission-critical scanning"""
    print("\n" + "="*60)
    print("🚨 MISSION-CRITICAL FREQUENCY SCANNER 🚨")
    print("="*60)
    print("📍 Location: Xaghra, Gozo - Mediterranean Monitoring")
    print("🎯 Mission: CATCH BAD ACTORS + SAVE LIVES")
    print(f"🕐 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)
    
    # Kill any zombie processes first
    subprocess.run(['killall', 'hackrf_transfer'], capture_output=True)
    time.sleep(1)
    
    results = {}
    
    # Scan each mission-critical frequency
    for name, freq in MISSION_FREQUENCIES.items():
        # Longer duration for critical frequencies
        if "DISTRESS" in name or "EMERGENCY" in name:
            duration = 7  # More time for distress channels
        else:
            duration = 4
        
        strength = scan_frequency(freq, duration, name)
        results[name] = strength
        
        # Brief pause between frequencies
        time.sleep(0.5)
    
    # Summary report
    print("\n" + "="*60)
    print("📊 MISSION SCAN SUMMARY")
    print("="*60)
    
    # Sort by signal strength
    sorted_results = sorted(results.items(), key=lambda x: x[1], reverse=True)
    
    active_signals = []
    for name, strength in sorted_results:
        if strength > -35:
            status = "🔴 ACTIVE"
            active_signals.append(name)
        elif strength > -50:
            status = "🟡 WEAK"
        else:
            status = "⚫ SILENT"
        
        print(f"{status} {name}: {strength:.1f} dB")
    
    if active_signals:
        print("\n⚠️  MISSION-CRITICAL SIGNALS DETECTED:")
        for signal in active_signals:
            print(f"  🎯 {signal}")
        print("\n📢 RECOMMEND: Process audio with ElevenLabs and transcribe")
    else:
        print("\n✅ No immediate threats or distress detected")
    
    print("="*60)

if __name__ == "__main__":
    main()