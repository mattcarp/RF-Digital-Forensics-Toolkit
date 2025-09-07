#!/usr/bin/env python3
"""
Switch PortaPack to HackRF passthrough mode
This allows the HackRF to be used with SDR software
"""

import serial
import time
import sys

def switch_to_hackrf_mode():
    """Attempt to switch PortaPack to HackRF passthrough mode"""
    
    port_path = '/dev/cu.usbmodemTransceiver1'
    
    print(f"🔄 Attempting to switch PortaPack to HackRF mode...")
    print(f"📡 Connecting to {port_path}")
    
    try:
        # Open serial connection
        port = serial.Serial(
            port_path,
            baudrate=115200,
            timeout=2,
            write_timeout=2
        )
        
        print("✅ Connected to PortaPack")
        
        # Common commands to switch to HackRF mode
        # These vary by firmware version
        commands = [
            b'hackrf_mode\r\n',  # Generic command
            b'passthrough\r\n',  # Alternative command
            b'HACKRF\r\n',       # Mayhem firmware command
            b'\x03',             # Ctrl+C to interrupt current mode
            b'reboot\r\n'        # Last resort - reboot
        ]
        
        for cmd in commands:
            print(f"📤 Sending: {cmd.strip()}")
            port.write(cmd)
            time.sleep(0.5)
            
            # Check for response
            if port.in_waiting:
                response = port.read(port.in_waiting)
                print(f"📥 Response: {response}")
                if b'hackrf' in response.lower() or b'passthrough' in response.lower():
                    print("✅ Mode switch command acknowledged")
                    break
        
        port.close()
        print("\n⏰ Waiting for device to switch modes...")
        time.sleep(3)
        
        return True
        
    except serial.SerialException as e:
        print(f"❌ Serial error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def check_hackrf_usb():
    """Check if HackRF is available via USB"""
    import subprocess
    
    try:
        result = subprocess.run(
            ['hackrf_info'], 
            capture_output=True, 
            text=True,
            timeout=5
        )
        if 'Found HackRF' in result.stdout:
            print("\n✅ SUCCESS! HackRF is now in USB mode!")
            print(result.stdout)
            return True
        else:
            print("\n⚠️  HackRF not detected in USB mode yet")
            return False
    except:
        print("\n⚠️  Could not run hackrf_info")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("HackRF PortaPack → USB Mode Switcher")
    print("=" * 50)
    
    # Try to switch modes
    switched = switch_to_hackrf_mode()
    
    if switched:
        # Check if it worked
        if check_hackrf_usb():
            print("\n🎉 HackRF is ready for SDR software!")
            print("You can now use: SDR++, GQRX, GNU Radio, etc.")
        else:
            print("\n💡 Manual intervention may be needed:")
            print("1. Use PortaPack touchscreen: Settings → HackRF Mode")
            print("2. Or disconnect PortaPack from HackRF")
            print("3. Or power cycle the device")
    else:
        print("\n💡 Could not switch automatically. Please try:")
        print("1. Use PortaPack touchscreen: Settings → HackRF Mode")
        print("2. Or physically disconnect the PortaPack")
        print("3. Or power cycle without PortaPack attached")
