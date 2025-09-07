#!/bin/bash
# OpenWebRX+ Optimal Setup for RSPdx-R2
# Using SoapyRemote for best compatibility

echo "============================================================"
echo "🌐 OPENWEBRX+ SETUP FOR RSPDX-R2"
echo "============================================================"
echo ""

setup_soapy_remote() {
    echo "📡 Setting up SoapySDR Remote Server..."
    echo "---------------------------------------"
    
    # Kill any existing SoapySDR servers
    pkill -f SoapySDRServer 2>/dev/null
    
    echo "Starting SoapySDR Server for RSPdx-R2..."
    echo ""
    echo "Run this in a separate terminal:"
    echo ""
    echo "  SoapySDRServer --bind='0.0.0.0:55132'"
    echo ""
    echo "Press ENTER after starting the server..."
    read
    
    # Create optimized OpenWebRX config
    cat > ~/kenneth-openwebrx-config/config_webrx.py << 'EOF'
config_webrx = {
    "version": "1.2.0",
    "receiver_name": "Kenneth Malta SIGINT - RSPdx-R2",
    "receiver_location": "Valletta, Malta",
    "receiver_gps": {"lat": 35.8989, "lon": 14.5146},
    "receiver_asl": 50,
    "receiver_admin": "Kenneth RF Forensics",
    
    "photo_title": "Malta Mediterranean Intelligence",
    "photo_desc": "Catching Bad Guys | Saving Lives<br/>RSPdx-R2 14-bit Professional SDR",
    
    "waterfall_scheme": "turbo",
    "fft_size": 8192,
    "fft_fps": 15,
    
    "sdrs": {
        "rspdx": {
            "name": "RSPdx-R2 Primary",
            "type": "soapy",
            "device": "driver=remote,remote=tcp://host.docker.internal:55132,remote:driver=sdrplay",
            "antenna": "Antenna A",
            "enabled": True,
            "profiles": {
                "Maritime": {
                    "name": "Maritime Band",
                    "center_freq": 156800000,
                    "samp_rate": 2048000,
                    "start_freq": 156800000,
                    "start_mod": "nfm",
                    "rf_gain": "IFGR=40",
                    "services": ["packet", "ais"]
                },
                "Aviation": {
                    "name": "Aviation Band",
                    "center_freq": 121500000,
                    "samp_rate": 2048000,
                    "start_freq": 121500000,
                    "start_mod": "am",
                    "rf_gain": "IFGR=40"
                },
                "FM_Broadcast": {
                    "name": "FM Broadcast",
                    "center_freq": 98000000,
                    "samp_rate": 2048000,
                    "start_freq": 89700000,
                    "start_mod": "wfm",
                    "rf_gain": "IFGR=30"
                },
                "HF_20m": {
                    "name": "20m Ham Band",
                    "center_freq": 14200000,
                    "samp_rate": 2048000,
                    "start_freq": 14200000,
                    "start_mod": "usb",
                    "rf_gain": "IFGR=50"
                },
                "AIS": {
                    "name": "AIS Ship Tracking",
                    "center_freq": 162000000,
                    "samp_rate": 2048000,
                    "start_freq": 161975000,
                    "start_mod": "nfm",
                    "rf_gain": "IFGR=40",
                    "services": ["ais"]
                }
            }
        }
    },
    
    "services_enabled": True,
    "services_decoders": ["packet", "ais", "pocsag"],
    
    "bookmarks": [
        {"name": "🚢 Marine Ch16", "frequency": 156800000, "modulation": "nfm"},
        {"name": "🚢 Marine Ch70 DSC", "frequency": 156525000, "modulation": "nfm"},
        {"name": "✈️ Aviation Emergency", "frequency": 121500000, "modulation": "am"},
        {"name": "✈️ Malta Airport", "frequency": 118100000, "modulation": "am"},
        {"name": "🚢 AIS-A", "frequency": 161975000, "modulation": "nfm"},
        {"name": "🚢 AIS-B", "frequency": 162025000, "modulation": "nfm"},
        {"name": "📻 Magic Malta", "frequency": 89700000, "modulation": "wfm"},
        {"name": "📻 ONE Radio", "frequency": 92700000, "modulation": "wfm"},
        {"name": "📻 RTK", "frequency": 93700000, "modulation": "wfm"}
    ]
}
EOF
    
    echo "✅ Configuration created!"
    echo ""
    echo "Restarting Docker container..."
    docker restart kenneth-websdr
    
    echo ""
    echo "🌐 Access OpenWebRX+ at: http://localhost:8073"
}

# Alternative: Native SDR++ (Recommended)
setup_sdrpp() {
    echo "📡 Setting up SDR++ (Native Performance)..."
    echo "-----------------------------------------"
    
    if ! command -v sdrpp &> /dev/null; then
        echo "Installing SDR++..."
        brew install --cask sdrplusplus
    fi
    
    echo "✅ SDR++ installed!"
    echo ""
    echo "To configure for RSPdx-R2:"
    echo "1. Open SDR++"
    echo "2. Source -> SoapySDR"
    echo "3. Device: sdrplay"
    echo "4. Set sample rate: 2 MHz"
    echo "5. Enable RSP-specific features"
    echo ""
    echo "SDR++ provides:"
    echo "• Better performance than web-based"
    echo "• Native RSPdx HDR mode support"
    echo "• Multiple demodulators"
    echo "• Recording capabilities"
}

echo "Choose setup method:"
echo "1. OpenWebRX+ with Docker (Web-based)"
echo "2. SDR++ Native (Recommended for performance)"
echo ""
read -p "Choice (1-2): " choice

case $choice in
    1) setup_soapy_remote ;;
    2) setup_sdrpp ;;
    *) echo "Invalid choice" ;;
esac