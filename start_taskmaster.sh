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

