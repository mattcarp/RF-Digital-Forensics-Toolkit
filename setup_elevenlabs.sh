#!/bin/bash

# Setup script for ElevenLabs integration with RF Digital Forensics Toolkit

echo "🚀 Setting up ElevenLabs Audio Processing for RF Forensics"
echo "=========================================================="

# Check if in project directory
if [ ! -f "elevenlabs_integration.py" ]; then
    echo "❌ Please run this script from the RF-Digital-Forensics-Toolkit directory"
    exit 1
fi

# Install Python dependencies
echo "📦 Installing core Python dependencies..."
pip3 install -r requirements-core.txt

# Optional SDR hardware support
read -p "Install SDR hardware support? (y/n) " -n 1 -r; echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "📦 Installing SDR hardware dependencies..."
    pip3 install -r requirements-hw.txt
fi

# Optional but recommended ElevenLabs-specific enhancements for audio processing
echo "📦 Installing optional audio processing libraries (ElevenLabs-specific enhancements)..."
pip3 install noisereduce librosa soundfile

# Create necessary directories
echo "📁 Creating project directories..."
mkdir -p captures
mkdir -p processed_audio
mkdir -p ~/.rf_forensics/audio_cache

# Check for API key
if [ -z "$ELEVENLABS_API_KEY" ]; then
    echo ""
    echo "⚠️  ELEVENLABS_API_KEY not set!"
    echo ""
    echo "To set your API key, add this to your ~/.zshrc:"
    echo "  export ELEVENLABS_API_KEY='your_api_key_here'"
    echo ""
    echo "Get your API key from: https://elevenlabs.io/app/settings/api-keys"
else
    echo "✅ ElevenLabs API key found"
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "📡 Next steps:"
echo "  1. Place captured audio files in: ./captures/"
echo "  2. Run test: python3 test_elevenlabs.py"
echo "  3. Process RF captures: python3 elevenlabs_integration.py"
echo ""
echo "🎯 Example HackRF capture for testing:"
echo "  hackrf_transfer -r capture.iq -f 156800000 -s 2000000 -n 10000000"
echo "  python3 fm_demodulator_malta.py  # Convert IQ to audio"
echo "  python3 test_elevenlabs.py       # Clean with ElevenLabs"
