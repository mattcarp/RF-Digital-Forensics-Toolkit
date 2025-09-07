#!/bin/bash

# Setup script for Taskmaster AI MCP Server
# RF Digital Forensics Toolkit - Malta Operations
# Created: 2025-08-30

echo "🎯 Setting up Taskmaster AI MCP Server..."
echo "Location: Victoria, Gozo, Malta"
echo ""

# Check if we're in the right directory
if [ ! -f "TASKMASTER_TODO.md" ]; then
    echo "❌ Error: Not in RF-Digital-Forensics-Toolkit directory"
    exit 1
fi

# Create MCP config directory if it doesn't exist
mkdir -p ~/.config/mcp

# Install MCP Python SDK if needed
echo "📦 Installing MCP Python SDK..."
pip3 install mcp-python-sdk 2>/dev/null || {
    echo "⚠️  MCP SDK not available yet, using custom implementation"
}

# Create MCP server configuration
echo "⚙️  Creating MCP server configuration..."
cat > mcp_server/mcp_config.json << 'EOF'
{
  "name": "taskmaster-rf-forensics",
  "version": "1.0.0",
  "description": "Taskmaster AI MCP for RF Digital Forensics - Malta Operations",
  "server": {
    "command": "python3",
    "args": ["mcp_server/taskmaster_ai_mcp.py"],
    "env": {
      "PYTHONPATH": ".",
      "RF_PROJECT_ROOT": "."
    }
  },
  "capabilities": {
    "tools": [
      {
        "name": "analyze_signal",
        "description": "Analyze RF signal with ensemble ML models"
      },
      {
        "name": "classify_threat",
        "description": "Classify potential security threats in RF spectrum"
      },
      {
        "name": "decode_maritime",
        "description": "Decode maritime AIS/VHF transmissions"
      },
      {
        "name": "track_aviation",
        "description": "Track aviation transponders and voice"
      },
      {
        "name": "hunt_anomalies",
        "description": "Hunt for anomalous RF patterns"
      },
      {
        "name": "generate_report",
        "description": "Generate intelligence report from findings"
      }
    ],
    "resources": [
      {
        "pattern": "rf://signals/*",
        "description": "Access to captured RF signals"
      },
      {
        "pattern": "rf://frequencies/*",
        "description": "Frequency allocation database"
      },
      {
        "pattern": "rf://threats/*",
        "description": "Threat intelligence database"
      }
    ]
  },
  "settings": {
    "location": "Malta",
    "frequency_range": "1MHz-6GHz",
    "hardware": "HackRF One",
    "ai_model": "Claude Opus 4.1"
  }
}
EOF

echo "✅ MCP configuration created"

# Create a launcher script
echo "🚀 Creating launcher script..."
cat > start_taskmaster.sh << 'EOF'
#!/bin/bash
# Start Taskmaster AI MCP Server

echo "🎯 Starting Taskmaster AI MCP Server..."
echo "📡 RF Digital Forensics Toolkit - Malta Operations"
echo ""

# Set environment
export PYTHONPATH="."
export RF_PROJECT_ROOT="."
export MCP_MODE="server"

# Start the server
python3 mcp_server/taskmaster_ai_mcp.py

EOF

chmod +x start_taskmaster.sh

echo ""
echo "✅ Setup complete!"
echo ""
echo "📝 Added to TODO list:"
echo "  - Real-time FFT spectrum analyzer"
echo "  - Interactive frequency tuning controls"
echo "  - Live API integration with api_server.py"
echo "  - AIS maritime data display"
echo "  - Signal strength indicators"
echo ""
echo "To start Taskmaster AI MCP:"
echo "  ./start_taskmaster.sh"
echo ""
echo "To view TODO list:"
echo "  cat TASKMASTER_TODO.md"
