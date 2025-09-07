#!/bin/bash
# Alternative SDR Solutions for RSPdx-R2
# Since direct download requires GitHub login

echo "============================================================"
echo "🎯 QUICK SDR SOLUTIONS FOR RSPDX-R2"
echo "============================================================"
echo ""

echo "Since SDR++ nightly builds require GitHub login, here are alternatives:"
echo ""

echo "OPTION 1: SDRconnect (BEST FOR RSPDX)"
echo "----------------------------------------"
echo "This is the official SDRplay software - perfect for your RSPdx-R2!"
echo ""
echo "Opening download page..."
open https://www.sdrplay.com/sdrconnect/
echo ""
echo "1. Download the Mac version"
echo "2. Install the .dmg file"
echo "3. Launch SDRconnect"
echo "4. Your RSPdx-R2 will be immediately recognized!"
echo ""
echo "Press ENTER to continue..."
read

echo ""
echo "OPTION 2: CubicSDR from SDRplay"
echo "----------------------------------------"
echo "SDRplay provides a custom CubicSDR build that works with RSPdx"
echo ""
echo "Opening SDRplay downloads page..."
open https://www.sdrplay.com/downloads/
echo ""
echo "1. Click 'Mac' tab"
echo "2. Download CubicSDR"
echo "3. Install and run"
echo ""
echo "Press ENTER to continue..."
read

echo ""
echo "OPTION 3: Build SDR++ from Source (Advanced)"
echo "----------------------------------------"
echo "If you want SDR++, we can build it:"
echo ""
echo "Would you like to build SDR++ from source? (y/n)"
read BUILD_CHOICE

if [ "$BUILD_CHOICE" = "y" ]; then
    echo "Installing dependencies..."
    brew install cmake fftw glfw libusb portaudio
    
    echo "Cloning SDR++..."
    cd ~/Documents/projects/rf-forensics-toolkit
    git clone https://github.com/AlexandreRouma/SDRPlusPlus.git
    cd SDRPlusPlus
    
    echo "Building for Apple Silicon..."
    mkdir build
    cd build
    cmake .. -DOPT_BUILD_SDRPLAY_SOURCE=ON \
             -DOPT_BUILD_PORTAUDIO_SINK=ON \
             -DOPT_BUILD_NEW_PORTAUDIO_SINK=ON \
             -DOPT_BUILD_AUDIO_SINK=OFF \
             -DUSE_BUNDLE_DEFAULTS=ON \
             -DCMAKE_BUILD_TYPE=Release
    
    make -j$(sysctl -n hw.logicalcpu)
    
    echo "Creating app bundle..."
    cd ..
    sh make_macos_bundle.sh ./build ./SDR++.app
    
    echo "✅ SDR++ built! Run with:"
    echo "   ./SDR++.app/Contents/MacOS/sdrpp"
fi

echo ""
echo "============================================================"
echo "📡 RECOMMENDED: Use SDRconnect!"
echo "============================================================"
echo "It's the official SDRplay software and will work immediately"
echo "with your RSPdx-R2, no configuration needed!"
echo "============================================================"