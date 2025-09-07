#!/bin/bash
# SDR++ Launcher for RF Forensics Toolkit
# Nightly build installed via GitHub

echo "🎯 RF Forensics Toolkit - SDR++"
echo "================================"
echo "Hardware: RSPdx-R2 + HackRF One"
echo ""
echo "🚀 Launching SDR++ nightly build..."
echo ""

cd "$(dirname "$0")"

# Launch SDR++
./SDR++.app/Contents/MacOS/sdrpp

echo ""
echo "✅ SDR++ closed"
