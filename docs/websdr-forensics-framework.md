# Complete OpenWebRX+ implementation guide for RF signal forensics

## System architecture overview

Your RF signal forensics system leverages **OpenWebRX+** (https://github.com/luarvique/openwebrx) - the modern, open-source fork with superior HackRF support and open API access. The architecture combines real-time SDR processing with automated signal detection, classification, and transcription capabilities, scaling from single-channel HackRF to multi-channel KrakenSDR deployment.

The recommended implementation stack consists of OpenWebRX+ for the web interface, Universal Radio Hacker (URH) for protocol analysis, Python-based signal processing with automated frequency hopping, PostgreSQL/TimescaleDB for data storage, and OpenAI Whisper for transcription. This configuration provides comprehensive forensic capabilities while maintaining chain of custody requirements for legal evidence.

## HackRF One initial setup on macOS

### Installing required software and drivers

For macOS with Apple Silicon (M1/M2 Mac Mini), install the HackRF toolchain using MacPorts to avoid Homebrew complications. Execute these commands:

```bash
# Install MacPorts for Apple Silicon
sudo port install hackrf gr-osmosdr +full gqrx

# Verify HackRF connection
hackrf_info

# Update firmware if needed
hackrf_spiflash -w hackrf_one_usb.bin
```

Configure the powered USB hub to prevent power issues with multiple SDRs. The HackRF requires stable 500mA supply, which your powered hub provides. Connect the Scout 1m marine VHF antenna for maritime monitoring (156-162 MHz) or the discone for wideband coverage (25-1300 MHz).

### OpenWebRX+ configuration for forensics

Install OpenWebRX+ (https://github.com/luarvique/openwebrx) for superior HackRF integration:

```bash
# Clone OpenWebRX+ repository from official source
git clone https://github.com/luarvique/openwebrx.git
cd openwebrx

# Install Python dependencies
pip3 install -r requirements.txt

# Configure for HackRF
cat > config_webrx.py << EOF
receivers = {
    "HackRF Maritime": {
        "type": "hackrf",
        "ppm": 0,
        "antenna": "Scout 1m Marine VHF",
        "profiles": {
            "Marine VHF": {
                "center_freq": 156800000,
                "samp_rate": 2048000,
                "start_freq": 156000000,
                "start_mod": "nfm",
            }
        }
    }
}

# Enable forensic features
recording_enabled = True
background_decoding = True
services_enabled = ["ais", "pocsag", "aprs"]
EOF

# Start server
python3 openwebrx.py
```

The system now provides web-based spectrum display, demodulation, and recording capabilities accessible at http://localhost:8073.
## Automated frequency hopping implementation

### Core scanning engine with signal detection

This Python implementation provides intelligent frequency hopping with automatic dwelling on active signals:

```python
import numpy as np
from python_hackrf import pyhackrf
from scipy import signal, fft
import asyncio
import time

class ForensicScanner:
    def __init__(self):
        pyhackrf.pyhackrf_init()
        self.sdr = pyhackrf.pyhackrf_open()
        self.sdr.pyhackrf_set_sample_rate(10e6)
        self.sdr.pyhackrf_set_lna_gain(30)  # 0-40 dB
        self.sdr.pyhackrf_set_vga_gain(30)  # 0-62 dB
        
        # Frequency lists for monitoring
        self.maritime_vhf = {
            'emergency': 156800000,  # Channel 16
            'dsc': 156525000,        # Channel 70
            'ais1': 161975000,       # AIS Channel 1
            'ais2': 162025000,       # AIS Channel 2
            'intership': [156300000, 156450000, 156650000]
        }