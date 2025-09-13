#!/bin/bash
# Install OpenWebRX+ for Kenneth Project
# Platform: https://github.com/luarvique/openwebrx

echo "🎯 Installing OpenWebRX+ for Kenneth RF Forensics"
echo "Mission: Catching Bad Guys | Saving Lives"
echo "Location: Malta - Mediterranean Watch"
echo ""

# Set project directory
PROJECT_DIR="/Users/matt/Documents/projects/RF-Digital-Forensics-Toolkit"
cd "$PROJECT_DIR"

# Check if already installed
if [ -d "openwebrx" ]; then
    echo "✅ OpenWebRX+ already installed"
    echo "   To update: cd openwebrx && git pull"
else
    echo "📡 Cloning OpenWebRX+ from official repository..."
    git clone https://github.com/luarvique/openwebrx.git
    
    echo "📦 Installing Python dependencies..."
    cd openwebrx
    pip3 install -r requirements.txt
    
    echo "✅ OpenWebRX+ installation complete!"
fi

echo ""
echo "Configuration file location:"
echo "  $PROJECT_DIR/config/openwebrx/config_webrx.py"
echo ""
echo "To start OpenWebRX+:"
echo "  cd $PROJECT_DIR"
echo "  python3 start_kenneth_openwebrx.py"
echo ""
echo "Web interface will be available at:"
echo "  http://localhost:8073"
echo ""
echo "Official OpenWebRX+ repository:"
echo "  https://github.com/luarvique/openwebrx"
