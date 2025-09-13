#!/bin/bash
# Kenneth RSPdx-R2 Setup with SDR++
# Following the artifact recommendations

echo "============================================================"
echo "🎯 KENNETH RSPDX-R2 SETUP - SDR++ INSTALLATION"
echo "============================================================"
echo ""

# Step 1: Create working directory
KENNETH_DIR="$HOME/Documents/projects/rf-forensics-toolkit/sdr_software"
mkdir -p "$KENNETH_DIR"
cd "$KENNETH_DIR"

echo "📁 Working directory: $KENNETH_DIR"
echo ""

# Step 2: Download SDR++ for Apple Silicon
echo "📥 Downloading SDR++ Nightly Build for Apple Silicon..."
echo ""
echo "Please download from the GitHub page that just opened:"
echo "   File: sdrpp_macos_arm64.zip"
echo "   Save to: $KENNETH_DIR"
echo ""
echo "Press ENTER once downloaded..."
read

# Step 3: Extract and prepare
if [ -f "sdrpp_macos_arm64.zip" ]; then
    echo "📦 Extracting SDR++..."
    unzip -q sdrpp_macos_arm64.zip
    echo "✅ Extracted successfully"
else
    echo "❌ Download not found. Please download manually:"
    echo "   https://github.com/AlexandreRouma/SDRPlusPlus/releases/tag/nightly"
    echo "   Look for: sdrpp_macos_arm64.zip"
    exit 1
fi

# Step 4: Create launch script
cat > launch_sdrpp.sh << 'EOF'
#!/bin/bash
# SDR++ Launcher for Kenneth Project
echo "🚀 Launching SDR++ for RSPdx-R2..."
cd "$(dirname "$0")"
./SDR++.app/Contents/MacOS/sdrpp
EOF

chmod +x launch_sdrpp.sh

echo ""
echo "✅ SDR++ is ready!"
echo ""
echo "============================================================"
echo "📡 CONFIGURING SDR++ FOR RSPDX-R2"
echo "============================================================"
echo ""
echo "To launch SDR++, run:"
echo "   $KENNETH_DIR/launch_sdrpp.sh"
echo ""
echo "Once SDR++ opens:"
echo ""
echo "1️⃣  SOURCE SELECTION:"
echo "   • Click 'Source' dropdown"
echo "   • Select 'SDRplay RSP'"
echo "   • Your RSPdx-R2 should appear"
echo ""
echo "2️⃣  RSPDX-R2 SETTINGS:"
echo "   • Sample Rate: 2 MHz (good balance)"
echo "   • IF Mode: Zero-IF"
echo "   • AGC: Enable initially"
echo "   • Antenna: Start with 'Antenna A'"
echo ""
echo "3️⃣  MALTA FREQUENCIES TO MONITOR:"
echo "   🚢 156.800 MHz - Marine Ch16 Emergency"
echo "   ✈️ 121.500 MHz - Aviation Emergency"
echo "   🚢 162.000 MHz - AIS Ship Tracking"
echo "   📻 89.700 MHz - Magic Malta FM"
echo ""
echo "4️⃣  FEATURES TO EXPLORE:"
echo "   • Recording: Click REC button"
echo "   • Decoders: Radio → Enable decoders"
echo "   • Network: Use SDR++ Server module"
echo ""
echo "============================================================"
echo "🔥 RSPDX-R2 ADVANTAGES:"
echo "============================================================"
echo "• 14-bit ADC (vs HackRF 8-bit)"
echo "• HDR mode for <2MHz"
echo "• 3 antenna ports"
echo "• 10 MHz bandwidth capability"
echo "============================================================"