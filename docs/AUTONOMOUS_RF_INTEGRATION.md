# Autonomous RF Integration Guide

Complete guide for installation, operation, VAD tuning, and troubleshooting of the Autonomous RF Voice Hunter system with real SDRplay hardware integration.

## Table of Contents

1. [Installation](#installation)
2. [Hardware Setup](#hardware-setup)
3. [Operation](#operation)
4. [VAD Tuning](#vad-tuning)
5. [Configuration](#configuration)
6. [Troubleshooting](#troubleshooting)
7. [Performance Optimization](#performance-optimization)
8. [Session Management](#session-management)

## Installation

### Prerequisites

**System Requirements:**
- Python 3.8 or higher
- macOS, Linux, or Windows (macOS preferred for SDRplay)
- 4GB+ RAM recommended for extended sessions
- 20GB+ storage for RF captures

**Required Python Packages:**
```bash
pip install numpy scipy soundfile pathlib dataclasses
```

**SDRplay Hardware Requirements:**
- SDRplay RSPdx, RSPduo, or compatible device
- USB 3.0 connection (USB 2.0 works but with reduced performance)
- SDRplay API v3.x installed
- SoapySDR with SDRplay module

### SDRplay Installation

1. **Install SDRplay API:**
   ```bash
   # Download from https://www.sdrplay.com/downloads/
   # Install the appropriate version for your platform
   ```

2. **Install SoapySDR:**
   ```bash
   # macOS
   brew install soapysdr soapysdrplay3

   # Ubuntu/Debian
   sudo apt-get install soapysdr-tools soapysdr-module-sdrplay3

   # Windows - use PothosSDR installer
   ```

3. **Verify Installation:**
   ```bash
   SoapySDRUtil --find
   # Should show SDRplay device

   SoapySDRUtil --probe="driver=sdrplay"
   # Should show detailed device information
   ```

### RF Toolkit Installation

```bash
git clone <repository-url>
cd RF-Digital-Forensics-Toolkit

# Install dependencies
pip install -r requirements.txt

# Create configuration
python config/autonomous_hunter_config.py create

# Run hardware validation
python real_autonomous_voice_hunter_test.py
```

## Hardware Setup

### SDRplay Connection

1. **Connect Hardware:**
   - Connect SDRplay via USB 3.0
   - Attach appropriate antenna for frequency range
   - Ensure good ground connection

2. **Antenna Selection:**
   - **Maritime (156-158 MHz):** VHF marine antenna, 1/4 wave whip
   - **Aviation (118-137 MHz):** VHF aircraft antenna, discone
   - **General Use:** Wideband discone or log-periodic

3. **Hardware Validation:**
   ```bash
   python -c "from maritime_aviation_capture import SDRPlayCapture; sdr = SDRPlayCapture(); print(sdr.validate_hardware_setup())"
   ```

### Signal Environment Considerations

- **Location:** Higher elevation improves VHF reception
- **Interference:** Avoid proximity to computers, LED lights, switching power supplies
- **Grounding:** Proper ground plane reduces noise
- **Antenna Positioning:** Clear line of sight for VHF communications

## Operation

### Quick Start

```bash
# Basic autonomous hunt (12 hours, default settings)
python scripts/run_autonomous_rf_hunt.py

# Short test session (1 hour, simulation mode)
python scripts/run_autonomous_rf_hunt.py --simulation --runtime-hours 1

# Custom voice threshold and gain
python scripts/run_autonomous_rf_hunt.py --voice-threshold 0.15 --gain 45
```

### Command Line Options

```bash
python scripts/run_autonomous_rf_hunt.py [OPTIONS]

Options:
  --session-name NAME      Custom session name
  --config-file PATH       Use custom configuration file
  --runtime-hours HOURS    Maximum runtime (default: 12)
  --voice-threshold VALUE  Voice detection threshold (0.05-0.3)
  --gain DB                SDR gain in dB (20-59)
  --output-dir PATH        Output directory
  --simulation             Force simulation mode
  --skip-preflight         Skip preflight checks
  --list-sessions          List recent sessions
  --show-session NAME      Show session details
```

### Session Management

**List Recent Sessions:**
```bash
python scripts/run_autonomous_rf_hunt.py --list-sessions
```

**Show Session Details:**
```bash
python scripts/run_autonomous_rf_hunt.py --show-session rf_hunt_20231201_120000
```

**Session Directory Structure:**
```
rf_captures/
└── rf_hunt_20231201_120000/
    ├── session_info.json          # Session metadata
    ├── rf_hunt_20231201_120000.log # Detailed logs
    ├── rf_hunt_20231201_120000_summary.json # Final statistics
    ├── VOICE_CAPTURE_CH16_156.800MHz_20231201_120305.wav
    ├── VOICE_CONTINUED_CH16_156.800MHz_20231201_120405.wav
    └── ... (additional captures)
```

## VAD Tuning

### Understanding Voice Activity Detection

The VAD system uses multiple metrics to identify human speech:

1. **RMS Energy:** Overall signal power
2. **Spectral Analysis:** Energy distribution in voice frequency band (300-3400 Hz)
3. **Modulation Depth:** Variation in signal envelope (speech modulates heavily)
4. **Zero Crossing Rate:** Frequency of signal polarity changes

### Default VAD Parameters

```python
# Voice detection threshold (primary tuning parameter)
voice_threshold = 0.12  # Range: 0.05 (sensitive) to 0.3 (strict)

# Frequency band for voice detection
voice_freq_min = 300    # Hz
voice_freq_max = 3400   # Hz

# Weighting factors for combined score
energy_weight = 1.5
spectral_weight = 2.5
modulation_weight = 1.0
zcr_weight = 0.5
```

### Tuning Guidelines

**Too Many False Positives (detecting noise as voice):**
- Increase `voice_threshold` (try 0.15-0.20)
- Reduce `energy_weight` to de-emphasize signal power
- Increase `modulation_weight` to require more speech-like patterns

**Missing Real Voice (false negatives):**
- Decrease `voice_threshold` (try 0.08-0.10)
- Increase `energy_weight` for weak signals
- Adjust `voice_freq_min/max` for non-standard voice characteristics

**Environment-Specific Tuning:**
```python
# High-noise maritime environment
voice_threshold = 0.15
modulation_weight = 1.5

# Quiet aviation environment
voice_threshold = 0.10
energy_weight = 2.0

# Weak signal conditions
voice_threshold = 0.08
spectral_weight = 3.0
```

### Testing VAD Performance

```bash
# Run VAD performance tests
python real_autonomous_voice_hunter_test.py TestPerformanceBenchmarks.test_vad_performance

# Test on real hardware captures
python real_autonomous_voice_hunter_test.py TestVoiceActivityDetection.test_vad_ch16_real_capture
```

## Configuration

### Configuration File Format

The system uses `config/autonomous_hunter.json` for persistent configuration:

```json
{
  "hardware": {
    "use_real_rf": true,
    "sdr_gain": 40,
    "sample_rate": 250000,
    "fallback_to_simulation": true
  },
  "vad": {
    "voice_threshold": 0.12,
    "quick_sample_duration": 8,
    "extended_capture_duration": 60
  },
  "frequencies": {
    "high_priority_maritime": ["CH16", "CH13", "CH09"],
    "high_priority_aviation": ["EMERGENCY_121.5", "GUARD_243.0"],
    "digital_only_channels": ["CH70"]
  },
  "session": {
    "max_runtime_hours": 12.0,
    "summary_interval_minutes": 30,
    "output_base_dir": "rf_captures"
  }
}
```

### Environment Variable Overrides

```bash
# Override hardware settings
export RF_USE_REAL_HARDWARE=true
export RF_SDR_GAIN=45

# Override VAD settings
export RF_VOICE_THRESHOLD=0.15

# Override session settings
export RF_MAX_RUNTIME_HOURS=24
export RF_OUTPUT_DIR="/data/rf_captures"

# ElevenLabs API for voice isolation
export ELEVENLABS_API_KEY="your_api_key_here"
```

### Creating Custom Configurations

```python
from config.autonomous_hunter_config import ConfigManager

# Load and modify configuration
manager = ConfigManager("my_custom_config.json")
config = manager.load_config()

# Customize VAD settings
manager.update_vad(
    voice_threshold=0.15,
    extended_capture_duration=90
)

# Customize hardware settings
manager.update_hardware(
    sdr_gain=45,
    use_real_rf=True
)

# Use custom config
python scripts/run_autonomous_rf_hunt.py --config-file my_custom_config.json
```

## Troubleshooting

### Hardware Issues

**SDRplay Not Detected:**
```bash
# Check USB connection
lsusb | grep SDRplay  # Linux
system_profiler SPUSBDataType | grep SDRplay  # macOS

# Restart SDRplay service
sudo killall sdrplay_apiService  # Service should auto-restart

# Verify SoapySDR installation
SoapySDRUtil --info
```

**Poor Signal Quality:**
- Check antenna connections
- Verify antenna is appropriate for frequency range
- Try different gain settings (30-50 dB typical)
- Move antenna away from noise sources
- Check for proper grounding

**"Could not receive audio signal" Errors:**
- This message indicates SDR hardware is not available or functioning
- Check SDRplay USB connection and driver installation
- Verify SoapySDR and SDRplay module are properly installed
- Use `--simulation` flag to test without hardware

**Capture Failures:**
```python
# Debug capture process
from maritime_aviation_capture import SDRPlayCapture
sdr = SDRPlayCapture()
is_valid, message = sdr.validate_hardware_setup()
print(f"Hardware status: {is_valid}, {message}")

# Test basic capture
try:
    capture_file = sdr.quick_capture(156.800e6, duration_s=5)
    print(f"Test capture: {capture_file}")
except Exception as e:
    print(f"Capture error: {e}")
```

### VAD Issues

**Too Sensitive (false positives):**
- Increase voice threshold: `--voice-threshold 0.18`
- Check for local interference sources
- Verify antenna positioning
- Review captured audio files for noise characteristics

**Missing Voice (false negatives):**
- Decrease voice threshold: `--voice-threshold 0.08`
- Check signal strength (may need higher gain)
- Verify frequency accuracy
- Test with known active frequencies

**Inconsistent Detection:**
- Check for intermittent hardware issues
- Monitor system resources (CPU, memory)
- Review error logs for patterns
- Consider environmental factors (time of day, propagation)

### Performance Issues

**High CPU Usage:**
- Reduce sample rate if possible
- Increase pause between frequencies
- Monitor system load during operation
- Close unnecessary applications

**Memory Issues:**
- Reduce extended capture duration
- Clear old session files regularly
- Monitor available disk space
- Restart sessions periodically for long runs

**Slow Processing:**
- Check ElevenLabs API response times
- Disable audio processing for speed testing
- Monitor network connectivity
- Use local preprocessing only if needed

### Error Recovery

**Hardware Disconnection:**
- System shows "Could not receive audio signal" error messages
- Individual frequency scans fail gracefully and continue to next frequency
- Use --simulation flag for testing without hardware
- Manual hardware reconnection and restart may be needed for USB issues

**API Failures (ElevenLabs):**
- Check API key and quota
- Verify network connectivity
- System continues without processing if API fails
- Raw captures are preserved for later processing

**File System Issues:**
- Check disk space regularly
- Ensure write permissions to output directory
- Monitor for filesystem corruption
- Use reliable storage for long sessions

## Performance Optimization

### System Tuning

**For Extended Sessions (24+ hours):**
```python
# Optimized configuration
config.session.summary_interval_minutes = 60  # Longer intervals
config.session.pause_between_freqs = 2.0      # Faster scanning
config.vad.extended_capture_duration = 45     # Shorter captures
```

**For High Activity Areas:**
```python
# Focus on high-priority frequencies
config.frequencies.high_priority_weight = 5   # More weight
config.vad.lock_extension_time = 45           # Longer monitoring
```

**For Low-Power Systems:**
```python
# Reduced processing load
config.session.enable_elevenlabs_processing = False  # Disable API calls
config.vad.quick_sample_duration = 5                 # Shorter samples
```

### Monitoring and Alerts

**System Health Monitoring:**
```bash
# Monitor session progress
tail -f rf_captures/session_name/session_name.log

# Check system resources
top -p $(pgrep -f autonomous_voice_hunter)

# Monitor disk usage
du -sh rf_captures/
```

**Automated Monitoring:**
```python
# Custom monitoring script
import time
import psutil
from pathlib import Path

def monitor_session(session_dir):
    while True:
        # Check CPU usage
        cpu_percent = psutil.cpu_percent(interval=1)

        # Check disk space
        disk_usage = psutil.disk_usage(session_dir)
        free_gb = disk_usage.free / (1024**3)

        # Check session files
        log_file = session_dir / "session.log"
        if log_file.exists():
            size_mb = log_file.stat().st_size / (1024**2)

        print(f"CPU: {cpu_percent}%, Free Disk: {free_gb:.1f}GB, Log: {size_mb:.1f}MB")
        time.sleep(300)  # Check every 5 minutes
```

## Advanced Usage

### Custom Frequency Lists

```python
# Add custom frequencies to config
custom_maritime = {
    "PORT_AUTHORITY": 156.675,  # MHz
    "PILOT_STATION": 156.725,
    "HARBOR_PATROL": 157.100
}

config.frequencies.maritime_frequencies.update(custom_maritime)
config.frequencies.high_priority_maritime.extend(["PORT_AUTHORITY", "PILOT_STATION"])
```

### Integration with External Systems

**Database Integration:**
```python
import sqlite3
from autonomous_voice_hunter import AutonomousVoiceHunter

class DatabaseIntegration:
    def __init__(self, db_path):
        self.conn = sqlite3.connect(db_path)
        self.setup_tables()

    def log_detection(self, session_name, frequency, timestamp, file_path):
        self.conn.execute("""
            INSERT INTO voice_detections
            (session_name, frequency, timestamp, file_path)
            VALUES (?, ?, ?, ?)
        """, (session_name, frequency, timestamp, str(file_path)))
        self.conn.commit()
```

**Alert System:**
```python
import smtplib
from email.mime.text import MIMEText

class AlertSystem:
    def __init__(self, smtp_server, username, password):
        self.smtp_server = smtp_server
        self.username = username
        self.password = password

    def send_voice_alert(self, frequency, timestamp, file_path):
        message = f"Voice detected on {frequency} at {timestamp}\nFile: {file_path}"
        msg = MIMEText(message)
        msg['Subject'] = 'RF Voice Detection Alert'
        msg['From'] = self.username
        msg['To'] = 'alerts@example.com'

        with smtplib.SMTP(self.smtp_server) as server:
            server.login(self.username, self.password)
            server.send_message(msg)
```

### Batch Processing

```python
# Process multiple frequency lists
from maritime_aviation_capture import SDRPlayCapture

sdr = SDRPlayCapture()

frequency_batch = [
    {'name': 'CH16', 'frequency': 156.800e6},
    {'name': 'CH09', 'frequency': 156.450e6},
    {'name': 'EMERGENCY', 'frequency': 121.500e6}
]

results = sdr.batch_capture(
    frequency_batch,
    duration_s=10,
    output_dir="batch_captures",
    file_prefix="batch_test"
)

for result in results:
    print(f"{result['name']}: {'Success' if result['success'] else 'Failed'}")
```

This documentation provides comprehensive coverage of the Autonomous RF Voice Hunter system. For additional support, check the test suite output and log files for detailed diagnostic information.