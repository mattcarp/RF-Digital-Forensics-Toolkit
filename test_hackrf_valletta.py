#!/usr/bin/env python3
"""
Real-time HackRF signal test for Valletta rooftop
Shows current frequency and signal strength
"""

import subprocess
import numpy as np
import sys
import time

def test_hackrf_capture(freq_mhz, duration=2):
    """Quick capture to test signal at specific frequency"""
    freq_hz = int(freq_mhz * 1e6)
    sample_rate = 2000000
    
    print(f"\n📡 Testing {freq_mhz} MHz for {duration} seconds...")
    
    cmd = [
        "hackrf_transfer",
        "-r", "-",
        "-f", str(freq_hz),
        "-s", str(sample_rate),
        "-a", "1",  # Amp on
        "-l", "40",  # LNA gain
        "-g", "40",  # VGA gain  
        "-n", str(int(sample_rate * duration))
    ]
    
    try:
        result = subprocess.run(cmd, 
                              stdout=subprocess.PIPE, 
                              stderr=subprocess.PIPE,
                              timeout=duration+2)
        
        # Check stderr for actual frequency confirmation
        stderr_output = result.stderr.decode('utf-8')
        if "freq" in stderr_output.lower():
            for line in stderr_output.split('\n'):
                if "freq" in line.lower():
                    print(f"   ✅ {line.strip()}")
        
        # Analyze captured data
        raw_data = result.stdout
        if len(raw_data) > 1000:
            # Convert to IQ
            iq_data = np.frombuffer(raw_data[:100000], dtype=np.int8)
            if len(iq_data) > 0:
                iq_complex = iq_data[0::2] + 1j * iq_data[1::2]
                iq_complex = iq_complex.astype(np.float32) / 128.0
                
                # Calculate power
                power = np.mean(np.abs(iq_complex)**2)
                power_db = 10 * np.log10(power + 1e-10) if power > 0 else -100
                
                # Calculate peak
                peak = np.max(np.abs(iq_complex))
                
                print(f"   📊 Signal Power: {power_db:.1f} dB")
                print(f"   📈 Peak Level: {peak:.3f}")
                
                if power_db > -30:
                    print(f"   🟢 STRONG SIGNAL DETECTED!")
                    return True, power_db
                elif power_db > -50:
                    print(f"   🟡 Moderate signal present")
                    return True, power_db
                else:
                    print(f"   🔴 Weak/No signal")
                    return False, power_db
        else:
            print("   ❌ No data captured")
            return False, -100
            
    except subprocess.TimeoutExpired:
        print("   ⏱️ Capture timeout")
        return False, -100
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False, -100

def main():
    print("="*60)
    print("   🎯 HACKRF SIGNAL TEST - VALLETTA ROOFTOP")
    print("   📍 Perfect location for Mediterranean signals!")
    print("="*60)
    
    # First, check if HackRF is available
    print("\n🔍 Checking HackRF status...")
    try:
        result = subprocess.run(["hackrf_info"], 
                              stdout=subprocess.PIPE, 
                              stderr=subprocess.PIPE)
        output = result.stdout.decode() + result.stderr.decode()
        
        if "Found HackRF" in output:
            print("✅ HackRF detected!")
            # Extract serial number
            for line in output.split('\n'):
                if "Serial" in line:
                    print(f"   {line.strip()}")
        elif "Access denied" in output:
            print("⚠️  HackRF is in use (probably by SDR++)")
            print("   Close SDR++ first to run this test")
            return
        else:
            print("❌ HackRF not found!")
            return
    except:
        print("❌ hackrf_info command failed")
        return
    
    # Test frequencies that MUST have signals in Valletta
    test_freqs = [
        (103.7, "Magic Malta FM - STRONGEST"),
        (89.7, "Radio Malta FM"),
        (156.800, "Marine Ch 16 - Ships"),
        (162.025, "AIS - Ship positions"),
        (118.120, "Malta Airport Tower"),
        (446.00625, "PMR446 Ch1 - Walkie talkies"),
        (433.920, "ISM band - IoT devices"),
    ]
    
    print("\n" + "="*60)
    print("   TESTING KEY FREQUENCIES")
    print("="*60)
    
    strong_signals = []
    
    for freq, description in test_freqs:
        print(f"\n📻 {description}")
        found, power = test_hackrf_capture(freq, duration=1)
        if found:
            strong_signals.append((freq, description, power))
        time.sleep(0.5)  # Brief pause between tests
    
    # Summary
    print("\n" + "="*60)
    print("   📊 SCAN RESULTS FROM VALLETTA ROOFTOP")
    print("="*60)
    
    if strong_signals:
        print(f"\n🎯 Found {len(strong_signals)} active frequencies!\n")
        for freq, desc, power in sorted(strong_signals, key=lambda x: x[2], reverse=True):
            bar = "█" * int((power + 60) / 3)
            print(f"   {freq:7.3f} MHz: {bar} {power:.1f} dB")
            print(f"           {desc}")
        
        print("\n💡 NEXT STEPS:")
        print(f"   1. Capture the strongest: {strong_signals[0][0]} MHz")
        print(f"      hackrf_transfer -r capture.iq -f {int(strong_signals[0][0]*1e6)} -s 2000000")
        print(f"   2. Or use SDR++ tuned to {strong_signals[0][0]} MHz")
    else:
        print("\n⚠️  No strong signals detected!")
        print("\n🔧 TROUBLESHOOTING:")
        print("   1. Is the ANTENNA connected to the HackRF?")
        print("   2. Make sure SDR++ is CLOSED")
        print("   3. Try moving the antenna around")
        print("   4. Check PortaPack is in USB mode, not standalone")
        
    print("\n" + "="*60)
    print("   From a Valletta rooftop, you should see LOTS of signals!")
    print("   Ships, planes, FM radio - the Mediterranean is busy!")
    print("="*60)

if __name__ == "__main__":
    main()
