#!/usr/bin/env python3
"""
FM Radio Receiver for HackRF One
Let's hear some actual signals!
Tunes to Malta FM stations and plays audio through your computer
"""

import subprocess
import sys
import os
import signal
import time

class FMRadioReceiver:
    """Simple FM Radio receiver using HackRF"""
    
    # Malta FM Stations
    MALTA_STATIONS = {
        "89.7": "Campus FM",
        "93.7": "Radio Malta 1",
        "94.5": "Calypso Radio", 
        "96.3": "Magic Malta",
        "98.9": "Bay Radio",
        "100.2": "XFM Malta",
        "101.0": "Smash Radio",
        "103.5": "Radio 103",
        "105.5": "Vibe FM"
    }
    
    def __init__(self):
        self.current_process = None
        self.current_freq = None        
    def check_hackrf(self):
        """Check if HackRF is connected"""
        try:
            result = subprocess.run(['hackrf_info'], 
                                  capture_output=True, 
                                  text=True)
            if 'Serial number' in result.stdout:
                print("✅ HackRF One detected!")
                print(result.stdout)
                return True
            else:
                print("❌ HackRF One not detected")
                return False
        except FileNotFoundError:
            print("❌ hackrf_info not found. Installing...")
            self.install_hackrf_tools()
            return False
    
    def install_hackrf_tools(self):
        """Install HackRF tools via Homebrew"""
        print("📦 Installing HackRF tools...")
        os.system('brew install hackrf')
        os.system('brew install sox')  # For audio
        os.system('brew install gqrx')  # GUI option    
    def test_simple_receive(self):
        """Just test basic receiving to see if we get data"""
        print("\n🧪 TEST: Basic HackRF receive test...")
        print("This will capture 1 second of data at 93.7 MHz")
        
        cmd = [
            'hackrf_transfer',
            '-r', 'test_capture.iq',  # Save to file
            '-f', '93700000',  # 93.7 MHz
            '-s', '2000000',  # 2 MHz sample rate
            '-n', '2000000',  # 1 second of samples
            '-g', '40',  # IF gain
            '-l', '32',  # LNA gain
            '-a', '1'  # Amp on
        ]
        
        try:
            print("📡 Capturing...")
            result = subprocess.run(cmd, capture_output=True, text=True)
            print(result.stdout)
            
            if os.path.exists('test_capture.iq'):
                size = os.path.getsize('test_capture.iq')
                print(f"✅ Captured {size/1024:.1f} KB of data!")
                print("RF receiving is working!")
                os.remove('test_capture.iq')
                return True
            else:
                print("❌ No data captured")
                return False
        except Exception as e:
            print(f"❌ Error: {e}")
            return False    
    def launch_gqrx(self):
        """Launch GQRX - the easy GUI way to hear signals"""
        print("\n🚀 Launching GQRX - GUI SDR Application")
        print("This is the EASIEST way to hear signals!")
        print("\nIn GQRX:")
        print("1. Device: Select 'HackRF One'")
        print("2. Frequency: Type 93.7 MHz")
        print("3. Mode: Select 'WFM' (Wide FM)")
        print("4. Click the PLAY button")
        print("5. You should hear Radio Malta immediately!\n")
        
        try:
            # Check if GQRX is installed
            subprocess.run(['which', 'gqrx'], check=True, capture_output=True)
            # Launch GQRX
            subprocess.Popen(['gqrx'])
            print("✅ GQRX launched!")
        except:
            print("📦 GQRX not installed. Installing now...")
            print("This might take a few minutes...\n")
            os.system('brew install --cask gqrx')
            print("\n✅ GQRX installed! Launching...")
            subprocess.Popen(['open', '-a', 'Gqrx'])
    
    def simple_fm_command(self):
        """Generate simple command to test FM reception"""
        print("\n📻 SIMPLE FM RADIO TEST")
        print("Run this command in Terminal:\n")
        
        cmd = """hackrf_transfer -r - -f 93700000 -s 2000000 -g 40 -l 32 -a 1 | play -t raw -r 2000000 -e signed -b 8 -c 2 -"""
        
        print(f"  {cmd}\n")
        print("This should play FM radio directly!")
        print("Press Ctrl+C to stop\n")
        
        run = input("Run it now? (y/n): ")
        if run.lower() == 'y':
            os.system(cmd)
def main():
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║              🎧 HACKRF FM RADIO RECEIVER 🎧                 ║
    ║           Let's Finally Hear Some Signals!                  ║
    ║                  Malta Edition 🇲🇹                           ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    receiver = FMRadioReceiver()
    
    # First check if HackRF is connected
    print("🔍 Checking HackRF connection...")
    if not receiver.check_hackrf():
        print("\n⚠️  Please make sure:")
        print("   1. HackRF is connected via USB")
        print("   2. PortaPack is NOT in DFU mode")
        print("   3. You might need to unplug and replug it")
        return
    
    print("\n✨ CHOOSE YOUR METHOD TO HEAR FM RADIO:\n")
    print("  [1] 🖥️  Launch GQRX (EASIEST - Visual GUI)")
    print("  [2] 🧪  Test basic receive (verify RF works)")
    print("  [3] 📻  Command line FM radio")
    print("  [4] 🔧  Show manual command")
    print("  [Q] Quit\n")
    
    choice = input("Select option: ").strip().upper()
    
    if choice == '1':
        receiver.launch_gqrx()
    elif choice == '2':
        receiver.test_simple_receive()
    elif choice == '3':
        receiver.simple_fm_command()
    elif choice == '4':
        print("\n📝 Manual commands you can try:\n")
        print("Basic test:")
        print("  hackrf_info")
        print("\nCapture FM to file:")
        print("  hackrf_transfer -r fm.iq -f 93700000 -s 2000000 -g 40")
        print("\nDirect FM audio (if sox installed):")
        print("  hackrf_transfer -r - -f 93700000 -s 2000000 | play -t raw -r 2000000 -e signed -b 8 -c 2 -")
    else:
        print("Goodbye!")

if __name__ == "__main__":
    main()