#!/bin/bash
# Canonical OpenWebRX+ Installation Script for Kenneth RF Forensics
# Platform: https://github.com/luarvique/openwebrx
# Hardware: HackRF One (Serial: 0000000000000000457863c82e2a5353)

set -e  # Exit on any error

echo "🎯 Installing OpenWebRX+ for Kenneth RF Forensics"
echo "Mission: Catching Bad Actors | Helping Those in Distress"
echo "Location: Malta - Mediterranean Watch"
echo "Hardware: HackRF One SDR"
echo ""

# Set project directory
PROJECT_DIR="/Users/matt/Documents/projects/RF-Digital-Forensics-Toolkit"
cd "$PROJECT_DIR"

# Function to check command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to print error and exit
error_exit() {
    echo "❌ ERROR: $1" >&2
    exit 1
}

echo "📋 Checking system requirements..."

# Check for Homebrew (macOS)
if [[ "$OSTYPE" == "darwin"* ]]; then
    if ! command_exists brew; then
        error_exit "Homebrew is required. Install from https://brew.sh"
    fi
    echo "✅ Homebrew found"
else
    error_exit "This installer is designed for macOS. Linux support coming soon."
fi

# Check for Python 3
if ! command_exists python3; then
    error_exit "Python 3 is required. Install with: brew install python3"
fi
echo "✅ Python 3 found: $(python3 --version)"

# Check for pip3
if ! command_exists pip3; then
    error_exit "pip3 is required. Install with: brew install python3"
fi
echo "✅ pip3 found: $(pip3 --version)"

echo ""
echo "📦 Installing system dependencies..."

# Install system dependencies with error checking
echo "Installing: python3 csdr liquid-dsp fftw soapysdr soapyhackrf hackrf..."
if ! brew install python3 csdr liquid-dsp fftw soapysdr soapyhackrf hackrf; then
    error_exit "Failed to install system dependencies. Try: brew update && brew doctor"
fi
echo "✅ System dependencies installed"

echo ""
echo "📦 Installing Python requirements..."

# Install Python requirements from local requirements.txt
if [ -f "requirements.txt" ]; then
    echo "Installing Python requirements from requirements.txt..."
    if ! pip3 install --user -r requirements.txt; then
        echo "⚠️  Some Python requirements may have failed to install"
        echo "   This is often due to conflicting versions or missing system libraries"
        echo "   OpenWebRX+ should still work with its own requirements.txt"
    else
        echo "✅ Python requirements installed"
    fi
else
    echo "ℹ️  No requirements.txt found, skipping Python requirements"
fi

echo ""
echo "📡 Setting up OpenWebRX+..."

# Check if already installed
if [ -d "openwebrx" ]; then
    echo "⚠️  OpenWebRX+ directory already exists"
    read -p "Update existing installation? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        cd openwebrx
        git pull
        pip3 install -r requirements.txt
        cd ..
        echo "✅ OpenWebRX+ updated"
    else
        echo "ℹ️  Skipping OpenWebRX+ installation"
    fi
else
    echo "Cloning OpenWebRX+ from luarvique/openwebrx..."
    if ! git clone https://github.com/luarvique/openwebrx.git; then
        error_exit "Failed to clone OpenWebRX+ repository"
    fi

    cd openwebrx
    echo "Installing Python dependencies..."
    if ! pip3 install -r requirements.txt; then
        error_exit "Failed to install Python dependencies"
    fi
    cd ..
    echo "✅ OpenWebRX+ installation complete"
fi

echo ""
echo "🔍 Verifying hardware detection..."

HARDWARE_OK=true

# Check HackRF detection
if command_exists hackrf_info; then
    echo "Running hackrf_info..."
    if hackrf_info | grep -q "Found HackRF"; then
        echo "✅ HackRF detected via hackrf_info"
    else
        echo "❌ HackRF not detected via hackrf_info"
        HARDWARE_OK=false
    fi
else
    echo "❌ hackrf_info command not available"
    echo "   Install with: brew install hackrf"
    HARDWARE_OK=false
fi

# Check SoapySDR detection
if command_exists SoapySDRUtil; then
    echo "Running SoapySDRUtil probe..."
    if SoapySDRUtil --probe="driver=hackrf" 2>/dev/null | grep -q "HackRF"; then
        echo "✅ HackRF detected via SoapySDR"
        # Check for specific serial number
        if SoapySDRUtil --probe="driver=hackrf" 2>/dev/null | grep -q "457863c82e2a5353"; then
            echo "✅ Target HackRF (Serial: 0000000000000000457863c82e2a5353) detected"
        else
            echo "⚠️  Different HackRF serial detected (expected: 0000000000000000457863c82e2a5353)"
            echo "   This may still work, but check your device serial"
        fi
    else
        echo "❌ HackRF not detected via SoapySDR"
        echo "   Remediation steps:"
        echo "   1. Check USB connection"
        echo "   2. Try different USB port"
        echo "   3. Run: sudo hackrf_info"
        echo "   4. Reset USB device: sudo killall hackrf_info; sleep 2"
        echo "   5. Check dmesg: dmesg | grep -i hackrf"
        HARDWARE_OK=false
    fi
else
    echo "❌ SoapySDRUtil not available"
    echo "   Install with: brew install soapysdr"
    HARDWARE_OK=false
fi

# Final hardware check
if [ "$HARDWARE_OK" = false ]; then
    echo ""
    echo "❌ HARDWARE VERIFICATION FAILED"
    echo ""
    echo "🔧 Hardware Troubleshooting:"
    echo "   1. Ensure HackRF One is connected via USB"
    echo "   2. Try a different USB cable/port"
    echo "   3. Run: lsusb | grep -i hackrf  (if available)"
    echo "   4. Check system log: dmesg | tail -20"
    echo "   5. Try: sudo hackrf_info"
    echo ""
    echo "⚠️  Installation completed but hardware not detected!"
    echo "   You can still run verification: python3 verify_kenneth_setup.py"
    exit 1
fi

echo ""
echo "📁 Creating directory structure..."

# Create required directories
mkdir -p config/openwebrx
mkdir -p captures
mkdir -p logs

echo "✅ Directory structure created"

echo ""
echo "🎉 INSTALLATION COMPLETE!"
echo ""
echo "📋 Next Steps:"
echo "1. Verify setup: python3 verify_kenneth_setup.py"
echo "2. Start Kenneth: python3 start_kenneth_websdr.py"
echo "3. Access WebSDR: http://localhost:8073"
echo ""
echo "📁 Important Files:"
echo "   Configuration: $PROJECT_DIR/config/openwebrx/config_webrx.py"
echo "   Recordings:    $PROJECT_DIR/captures/"
echo "   Logs:         $PROJECT_DIR/logs/"
echo ""
echo "🔧 Troubleshooting:"
echo "   - If HackRF not detected: sudo hackrf_info"
echo "   - If SoapySDR issues: SoapySDRUtil --find"
echo "   - Run verification: python3 verify_kenneth_setup.py"
echo ""
echo "📚 Documentation:"
echo "   OpenWebRX+: https://github.com/luarvique/openwebrx"
echo "   HackRF: https://hackrf.readthedocs.io/"
echo ""