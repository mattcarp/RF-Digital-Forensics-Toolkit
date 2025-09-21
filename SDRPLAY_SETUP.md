# SDRplay Setup for Maritime Voice Scanning

## Overview
This guide helps you set up your SDRplay RSPdx/RSPduo for real maritime voice capture on macOS.

## Step 1: Install SDRplay API

1. **Download SDRplay API**:
   - Visit: https://www.sdrplay.com/downloads/
   - Download "RSP API Software for macOS" (latest version)
   - Install the .pkg file

2. **Verify API Installation**:
   ```bash
   ls /usr/local/lib/ | grep sdrplay
   # Should show libsdrplay_api.dylib
   ```

## Step 2: Install SoapySDR Module

```bash
# Install SoapySDRPlay3 module
git clone https://github.com/pothosware/SoapySDRPlay3.git
cd SoapySDRPlay3
mkdir build && cd build
cmake ..
make -j4
sudo make install
```

## Step 3: Test Connection

### Basic Connection Test
```bash
# Test if SDRplay is detected
SoapySDRUtil --find

# Should show something like:
# Found device 0
#   driver = sdrplay
#   label = SDRplay Dev0 RSPdx 1234567890
```

### Comprehensive Validation Suite
```bash
# Run comprehensive SDRPlay validation
python3 test_sdrplay_connection.py

# Generate JSON report for CI/CD integration
python3 test_sdrplay_connection.py --json-report sdrplay_validation.json
```

**Validation Tests:**
- ✅ SoapySDR connection and device detection
- ✅ Direct IQ sample capture capability
- ✅ ADC 14-bit depth validation and dynamic range analysis
- ✅ Frequency coverage testing (1 kHz - 2 GHz)
- ✅ RTL-SDR compatibility mode (optional)

## Step 4: Hardware Connection

1. **Connect SDRplay via USB**
2. **Attach maritime VHF antenna** (156-158 MHz optimized)
3. **Verify connection**:
   ```bash
   python3 -c "
   from maritime_aviation_capture import SDRPlayCapture
   sdr = SDRPlayCapture()
   print('SDRplay detected!' if sdr.test_soapy_sdrplay() else 'Not detected')
   "
   ```

## Step 5: Test Maritime Scanning

```bash
# Quick 2-minute test scan
echo "2" | python3 quick_maritime_scan.py
```

## Troubleshooting

### SDRplay Not Detected
```bash
# Check USB connection
system_profiler SPUSBDataType | grep -i sdr

# Restart SDRplay service (if needed)
sudo pkill sdrplay_apiService
# Service should auto-restart
```

### Permission Issues
```bash
# Add your user to dialout group (if exists)
sudo dseditgroup -o edit -a $USER -t user dialout
```

### Driver Version Issues
- Use SDRplay API v3.15 or later
- Ensure SoapySDRPlay3 (not SoapySDRPlay2)

## Maritime Frequency Reference

**High Priority Channels:**
- **Channel 16** (156.800 MHz) - International Emergency/Calling
- **Channel 09** (156.450 MHz) - Ship-to-Ship Calling
- **Channel 13** (156.650 MHz) - Bridge-to-Bridge Navigation
- **Channel 22A** (157.100 MHz) - Coast Guard Working

**Active Times:**
- **Best activity**: 08:00-18:00 local time
- **Emergency monitoring**: 24/7 on Channel 16
- **Commercial traffic**: Business hours

## Voice Processing Pipeline

Once maritime voices are captured:

1. **Raw RF Capture** → SDRplay IQ data
2. **FM Demodulation** → 48kHz audio WAV
3. **Voice Detection** → Advanced VAD algorithms
4. **Voice Isolation** → ElevenLabs noise removal
5. **Crystal Clear Speech** → Professional quality audio

Set `ELEVENLABS_API_KEY` for the complete pipeline.

## Expected Results

With properly configured SDRplay:
- **Channel 16**: Emergency calls, vessel check-ins
- **Channel 09**: Ship calling for harbor pilot, docking requests
- **Channel 13**: Navigation safety, bridge-to-bridge coordination
- **Coast Guard channels**: Official maritime communications

The system will automatically capture extended recordings when voice activity is detected.