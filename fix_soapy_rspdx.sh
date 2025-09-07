#!/bin/bash
# Fix SoapySDR Detection for RSPdx-R2
# This will enable web-based solutions like OpenWebRX+

echo "============================================================"
echo "🔧 FIXING SOAPYSDR FOR RSPDX-R2"
echo "============================================================"
echo ""

# Check if we should proceed
echo "This will build SoapySDRPlay3 from source."
echo "Only needed if you want web-based SDR solutions."
echo ""
echo "Press ENTER to continue or Ctrl+C to skip..."
read

# Clone and build
cd /tmp
git clone https://github.com/pothosware/SoapySDRPlay3.git
cd SoapySDRPlay3

echo "Building SoapySDRPlay3..."
mkdir build
cd build
cmake .. -DSDRPLAY_API_VERSION=3.15
make -j4

echo ""
echo "Installing (will need password)..."
sudo make install

echo ""
echo "Testing detection..."
SoapySDRUtil --find="driver=sdrplay"

echo ""
echo "If RSPdx is detected, you can now use:"
echo "• OpenWebRX+"
echo "• CubicSDR"
echo "• GNU Radio"
echo "• Any SoapySDR-compatible software"