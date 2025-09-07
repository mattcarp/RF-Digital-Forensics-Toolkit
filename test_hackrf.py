#!/usr/bin/env python3
"""
Simple HackRF Test - Check if device is connected
"""

import subprocess
import sys
import os

def check_hackrf_command():
    """Check if hackrf_info command exists"""
    commands = ['hackrf_info', '/opt/homebrew/bin/hackrf_info', '/usr/local/bin/hackrf_info']
    
    for cmd in commands:
        if os.path.exists(cmd) or subprocess.run(['which', cmd], capture_output=True).returncode == 0:
            return cmd
    return None

def test_hackrf():
    print("="*60)
    print("🎯 KENNETH HACKRF CONNECTION TEST")
    print("="*60)
    
    # Find hackrf_info command
    hackrf_cmd = check_hackrf_command()
    
    if not hackrf_cmd:
        print("❌ HackRF tools not found")
        print("📦 Installing via: brew install hackrf")
        print("   This may take a few minutes...")
        return False
    
    print(f"✅ Found HackRF tools at: {hackrf_cmd}")
    
    # Run hackrf_info
    try:
        result = subprocess.run([hackrf_cmd], capture_output=True, text=True, timeout=5)
        
        print("\n📡 HackRF Info:")
        print("-"*40)
        print(result.stdout)
        
        if 'Found HackRF' in result.stdout:
            print("✅ HackRF One is connected and ready!")
            
            # Parse details
            for line in result.stdout.split('\n'):
                if 'Serial number' in line:
                    serial = line.split(':')[1].strip()
                    print(f"🔢 Serial: {serial}")
                elif 'Firmware Version' in line:
                    version = line.split(':')[1].strip()
                    print(f"📟 Firmware: {version}")
                elif 'Part ID' in line:
                    part = line.split(':')[1].strip()
                    print(f"🏷️ Part ID: {part}")
            
            return True
        else:
            print("❌ HackRF not detected")
            print("Please check:")
            print("  1. HackRF is plugged into USB")
            print("  2. HackRF is in 'hackrf' mode (not portapack)")
            print("  3. USB cable is data-capable (not charge-only)")
            return False
            
    except subprocess.TimeoutExpired:
        print("⚠️ Command timed out")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    if test_hackrf():
        print("\n🚀 Ready to capture RF signals!")
        print("Next: Run kenneth_hackrf_interface.py to start capturing")
    else:
        print("\n⚠️ Fix the issues above and try again")