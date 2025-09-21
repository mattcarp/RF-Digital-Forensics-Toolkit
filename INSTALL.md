# RF Digital Forensics Toolkit - Installation Guide

Complete setup guide for Mac Mini and other macOS systems with modular installation options.

## 1. Clone the Repository
```bash
git clone https://github.com/mattcarp/RF-Digital-Forensics-Toolkit.git
cd RF-Digital-Forensics-Toolkit
```

## 2. Install Dependencies

### System Package Prerequisites

#### macOS (Homebrew)
```bash
# Install Homebrew if not already installed
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install SDR hardware support and signal processing tools
brew install hackrf soapysdr soapysdrplay3 csdr gnuradio sox
```

#### Ubuntu/Debian
```bash
# Install SDR hardware support and signal processing tools
sudo apt-get update
sudo apt-get install hackrf libhackrf-dev soapysdr-tools libsoapysdr-dev soapysdr-module-rtlsdr csdr gnuradio sox
```

### Python Dependencies - Installation Options

#### Option A: Full Installation (Recommended)
Install all dependencies for complete functionality:
```bash
pip3 install -r requirements.txt
```

#### Option B: Modular Installation
Choose specific component sets based on your needs:

**Core Only** (Essential packages for basic functionality):
```bash
pip3 install -r requirements-core.txt
```

**Core + Machine Learning** (Core + AI/ML signal analysis):
```bash
pip3 install -r requirements-core.txt -r requirements-ml.txt
```

**Core + Hardware** (Core + SDR hardware support):
```bash
pip3 install -r requirements-core.txt -r requirements-hw.txt
```

**Core + Development Tools** (Core + testing and code quality):
```bash
pip3 install -r requirements-core.txt -r requirements-dev.txt
```

#### Option C: Common Combinations

**RF Analysis Setup** (Core + Hardware + ML):
```bash
pip3 install -r requirements-core.txt -r requirements-hw.txt -r requirements-ml.txt
```

**Development Setup** (Core + Hardware + Development):
```bash
pip3 install -r requirements-core.txt -r requirements-hw.txt -r requirements-dev.txt
```

**Research Setup** (Core + ML + Development):
```bash
pip3 install -r requirements-core.txt -r requirements-ml.txt -r requirements-dev.txt
```

## 3. Frontend Setup (Kenneth WebSDR)
```bash
cd kenneth-websdr
npm install
npm run dev  # Runs on port 4000
```

## 4. API Server Setup
```bash
# Make scripts executable
chmod +x start_api.sh
chmod +x *.sh

# Start API server
./start_api.sh
# Or directly: python3 -m uvicorn api_server:app --reload --host 0.0.0.0 --port 8000
```

## 5. Hardware Verification
```bash
# Test HackRF connection
hackrf_info

# If you have PortaPack, check serial connection
ls /dev/cu.* | grep -i transceiver
```

## 6. Environment Variables
```bash
# Add to ~/.zshrc or ~/.bash_profile
export ELEVENLABS_API_KEY='your_key_here'  # Get from elevenlabs.io
```

## Hardware Requirements
- HackRF One with PortaPack H2/H4 (Mayhem firmware)
- tinySA Ultra+ Spectrum Analyzer (100kHz - 7.3GHz)
- Mac with USB ports for hardware connections

## Verification Commands
```bash
# Test hardware connections
python tests/test_hardware.py

# Start API server (runs on port 8000, includes Swagger UI)
./start_api.sh

# Frontend Development (ALWAYS use port 4000, not 3000)
cd kenneth-websdr
npm run dev

# Run tests
pytest tests/
```

## API Documentation
When server is running:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- OpenAPI spec: http://localhost:8000/openapi.json