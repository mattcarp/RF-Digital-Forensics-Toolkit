#!/usr/bin/env python3
"""
Kenneth SDRplay Interface
Adapts SDRplay for use with Kenneth RF Forensics Toolkit
"""

import subprocess
import json
import time
import sys
import os
from datetime import datetime

class KennethSDRplayInterface:
    def __init__(self):
        self.api_version = "3.15.1"
        self.device_connected = False
        
        # Malta-specific frequency presets
        self.presets = {
            'bay_radio': {
                'name': 'Bay Radio Malta',
                'frequency': 89.7e6,
                'sample_rate': 2e6,
                'bandwidth': 200e3,
                'mode': 'FM'
            },
            'radju_malta': {
                'name': 'Radju Malta',
                'frequency': 93.0e6,
                'sample_rate': 2e6,
                'bandwidth': 200e3,
                'mode': 'FM'
            },
            'marine_ch16': {
                'name': 'Marine VHF Ch16 (Emergency)',
                'frequency': 156.8e6,
                'sample_rate': 1e6,
                'bandwidth': 25e3,
                'mode': 'NFM'
            },
            'aviation_emergency': {
                'name': 'Aviation Emergency',
                'frequency': 121.5e6,
                'sample_rate': 1e6,
                'bandwidth': 25e3,
                'mode': 'AM'
            }
        }
        
    def check_connection(self):
        """Verify SDRplay is connected and API is running"""
        print("🔍 Checking SDRplay connection...")
        
        # Check API service
        try:
            result = subprocess.run(['pgrep', 'sdrplay_apiService'], 
                                  capture_output=True, text=True)
            if result.stdout.strip():
                print(f"✅ API Service running (PID: {result.stdout.strip()})")
            else:
                print("❌ API Service not running")
                print("   Starting service...")
                subprocess.run(['sudo', f'/Library/SDRplayAPI/{self.api_version}/bin/sdrplay_apiService', '&'])
                time.sleep(2)
        except Exception as e:
            print(f"❌ Error checking API: {e}")
            return False        
        # Check USB connection
        try:
            result = subprocess.run(['system_profiler', 'SPUSBDataType'], 
                                  capture_output=True, text=True)
            if '0x1df7' in result.stdout:
                print("✅ SDRplay detected on USB")
                self.device_connected = True
            else:
                print("❌ No SDRplay device found on USB")
                return False
        except Exception as e:
            print(f"❌ Error checking USB: {e}")
            return False
            
        return True
    
    def start_rtl_tcp_bridge(self, port=1234):
        """
        Start an RTL-TCP compatible server for SDRplay
        This allows tools expecting RTL-SDR to work with SDRplay
        """
        print(f"\n📡 Starting RTL-TCP bridge on port {port}...")
        print("   This allows RTL-SDR software to use your SDRplay!")
        
        # Note: This would require rsp_tcp or similar bridge software
        # For now, we'll document the approach
        print("\n⚠️  To use SDRplay with RTL-SDR software:")
        print("   1. Install rsp_tcp: brew install rsp_tcp")
        print("   2. Run: rsp_tcp -p 1234")
        print("   3. Connect software to localhost:1234")
        
    def test_fm_reception(self, preset_name='bay_radio'):
        """Test FM reception with a known station"""
        preset = self.presets[preset_name]
        print(f"\n📻 Testing reception: {preset['name']}")
        print(f"   Frequency: {preset['frequency']/1e6:.1f} MHz")
        print(f"   Mode: {preset['mode']}")
        
        # Since we can't directly control SDRplay from Python without
        # complex ctypes bindings, we'll guide the user
        print("\n📋 Manual Test Steps:")
        print("   1. Open GQRX (already installed)")
        print("   2. Configure > I/O Devices")
        print("   3. Device: Other")
        print(f"   4. Device string: rtl_tcp=localhost:1234")
        print(f"   5. Tune to {preset['frequency']/1e6:.1f} MHz")
        print(f"   6. Set mode to {preset['mode']}")
        
    def launch_kenneth_dashboard(self):
        """Launch the Kenneth web dashboard"""
        print("\n🚀 Launching Kenneth Dashboard...")
        
        # Start the web server
        dashboard_path = "/Users/mattcarp/Documents/projects/rf-forensics-toolkit/kenneth_live_dashboard.html"
        
        if os.path.exists(dashboard_path):
            subprocess.run(['open', dashboard_path])
            print("✅ Dashboard opened in browser")
        else:
            print("❌ Dashboard not found")
            
def main():
    print("="*60)
    print("🔬 KENNETH SDRplay Integration")
    print("   RF Digital Forensics Toolkit")
    print("="*60)
    
    interface = KennethSDRplayInterface()
    
    if not interface.check_connection():
        print("\n❌ Failed to connect to SDRplay")
        sys.exit(1)
    
    print("\n" + "="*60)
    print("✅ SDRplay Ready for Kenneth Operations!")
    print("="*60)
    
    print("\n🎯 Available Options:")
    print("1. Test FM Reception")
    print("2. Start RTL-TCP Bridge")  
    print("3. Launch Kenneth Dashboard")
    print("4. Run OpenWebRX")
    
    # For now, let's test FM and show the dashboard
    interface.test_fm_reception('bay_radio')
    interface.launch_kenneth_dashboard()
    
    print("\n💡 TIP: For best results with SDRplay on macOS:")
    print("   Consider using a Windows VM or Linux for full compatibility")
    print("   Or use RTL-TCP bridge mode for broader software support")

if __name__ == "__main__":
    main()
