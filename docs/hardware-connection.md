# Hardware Connection Documentation

## HackRF One Connection States

### Device Identification
- **Serial Number**: 0000000000000000d63861dc2e2a5353
- **Board ID**: 2 (HackRF One)
- **Hardware Revision**: r10
- **Firmware**: n_250820 (API:1.08)

### Connection Modes

#### Mode 1: Standard HackRF USB Mode
When the HackRF One is connected without PortaPack or with PortaPack in passthrough:

```bash
$ hackrf_info
hackrf_info version: 2024.02.1
libhackrf version: 2024.02.1 (0.9)
Found HackRF
Index: 0
Serial number: 0000000000000000d63861dc2e2a5353
Board ID Number: 2 (HackRF One)
Firmware Version: n_250820 (API:1.08)
```

This mode is used for:
- SDR++ operations
- GQRX operations
- GNU Radio integrations
- Python hackrf library direct control

#### Mode 2: PortaPack Serial Transceiver Mode
When PortaPack H2/H4 with Mayhem firmware is active:

```bash
# Device appears at:
/dev/cu.usbmodemTransceiver1  (macOS read/write)
/dev/tty.usbmodemTransceiver1 (macOS terminal)

# Verify connection:
$ ls -la /dev/cu.usbmodemTransceiver1
crw-rw-rw-  1 root  wheel  0x9000007 Aug 28 04:28 /dev/cu.usbmodemTransceiver1
```

This mode is used for:
- PortaPack standalone operations
- Serial communication with Mayhem firmware
- Touchscreen UI control
- Field operations without computer

### Quick Detection Script

```python
#!/usr/bin/env python3
import subprocess
import serial
import serial.tools.list_ports

def detect_hackrf():
    # Check USB mode
    try:
        result = subprocess.run(['hackrf_info'], capture_output=True, text=True)
        if 'Found HackRF' in result.stdout:
            print("✅ HackRF detected in USB mode")
            print(result.stdout)
            return "USB"
    except:
        pass
    
    # Check Serial mode
    ports = ['/dev/cu.usbmodemTransceiver1', '/dev/tty.usbmodemTransceiver1']
    for port in ports:
        try:
            ser = serial.Serial(port, 115200, timeout=0.1)
            ser.close()
            print(f"✅ HackRF detected in PortaPack mode at {port}")
            return "SERIAL"
        except:
            continue
    
    print("❌ No HackRF detected")
    return None

if __name__ == "__main__":
    mode = detect_hackrf()
```

### Switching Between Modes

#### To Switch from PortaPack to USB Mode:
1. On PortaPack touchscreen: Settings → HackRF Mode
2. Or power cycle without PortaPack attached
3. Or use the passthrough option in Mayhem firmware

#### To Switch from USB to PortaPack Mode:
1. Ensure PortaPack is attached
2. Power cycle the device
3. PortaPack should boot into Mayhem firmware

### Troubleshooting Connection Issues

#### Problem: "No HackRF boards found"
**Solutions:**
1. Check if in PortaPack mode: `ls /dev/cu.usbmodem*`
2. Try different USB cable (use USB 2.0 cable for stability)
3. Check USB power: `system_profiler SPUSBDataType`
4. Power cycle device

#### Problem: Serial port not appearing
**Solutions:**
1. Install CH340 drivers if needed (some PortaPack clones)
2. Check System Information → USB for device
3. Reset SMC on Mac: Shut down, press Shift-Control-Option on left + power for 10s

#### Problem: Intermittent disconnections
**Solutions:**
1. Use powered USB hub for stable power
2. Avoid USB 3.0 ports (use USB 2.0 for HackRF)
3. Check cable quality (avoid cables > 6 feet)

### Platform-Specific Notes

#### macOS (Current Platform)
- Serial ports appear as both `/dev/cu.*` and `/dev/tty.*`
- Use `/dev/cu.*` for general communication
- May need to grant Terminal/app USB access in System Preferences → Security & Privacy

#### Linux
- Serial ports appear as `/dev/ttyUSB*` or `/dev/ttyACM*`
- May need to add user to `dialout` group: `sudo usermod -a -G dialout $USER`

#### Windows
- Serial ports appear as `COM*`
- Install Zadig drivers for USB mode
- Install CH340 drivers for some PortaPack serial modes

### Performance Optimization

#### For Signal Capture:
- USB 2.0 provides adequate bandwidth (up to 20 MHz sample rate)
- Use short, high-quality USB cables
- Avoid USB hubs when possible
- Dedicated USB controller preferred

#### For PortaPack Operations:
- Serial baudrate: 115200 (standard)
- Can operate standalone with battery pack
- MicroSD card for captures and firmware

---
*Last Updated: August 28, 2025*
*Location: Victoria, Gozo, Malta*
*Hardware: HackRF One r10 + PortaPack H2/H4 with Mayhem firmware*