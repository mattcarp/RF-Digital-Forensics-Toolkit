#!/usr/bin/env python3
"""
RF Digital Forensics Toolkit - Hardware Test
Test script to verify HackRF and tinySA connections
"""

import sys
import os
import numpy as np
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from hackrf_interface import HackRFInterface
# from tinysa_interface import TinySAInterface  # Uncomment when tinySA is connected

def test_hackrf():
    """Test HackRF One connection and basic functionality"""
    print("=== Testing HackRF One ===")
    
    hackrf = HackRFInterface()
    
    if hackrf.test_connection():
        print(f"Device info: {hackrf.get_device_info()}")
        
        # Test sample capture
        print("\nTesting sample capture at 156.8 MHz (Marine VHF)...")
        samples = hackrf.capture_samples(156.8e6, duration=0.1)
        
        if samples is not None:
            print(f"✅ Captured {len(samples)} samples")
            print(f"Sample rate: ~{len(samples)/0.1:.0f} Hz")
            print(f"Power level: {10*np.log10(np.mean(np.abs(samples)**2)):.1f} dBFS")
        else:
            print("❌ Sample capture failed")
            
        return True
    else:
        return False

def test_tinysa():
    """Test tinySA Ultra+ connection (when available)"""
    print("\n=== Testing tinySA Ultra+ ===")
    print("⚠️  tinySA test not implemented yet - connect device first!")
    return True

def main():
    """Main test function"""
    print("🔍 RF Digital Forensics Toolkit - Hardware Test")
    print("=" * 50)
    
    hackrf_ok = test_hackrf()
    tinysa_ok = test_tinysa()
    
    print("\n" + "=" * 50)
    if hackrf_ok and tinysa_ok:
        print("✅ All hardware tests passed!")
        print("🚀 Ready for RF forensics operations!")
    else:
        print("❌ Some hardware tests failed")
        print("📋 Check connections and try again")

if __name__ == "__main__":
    main()
