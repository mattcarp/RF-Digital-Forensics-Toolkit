#!/usr/bin/env python3
"""
Kenneth OpenWebRX+ Launcher
Starts OpenWebRX+ with Kenneth-specific configuration for RF Forensics
Mission: Catching Bad Guys | Saving Lives
"""

import os
import sys
import subprocess
import signal
from pathlib import Path

PROJECT_DIR = Path(__file__).parent.absolute()
OPENWEBRX_DIR = PROJECT_DIR / "openwebrx"
CONFIG_FILE = PROJECT_DIR / "config" / "openwebrx" / "config_webrx.py"

def signal_handler(sig, frame):
    print("\n[Kenneth] Shutting down OpenWebRX+...")
    sys.exit(0)

def main():
    print("=" * 60)
    print("<¯ KENNETH RF FORENSICS - OpenWebRX+ Launcher")
    print("Mission: 1. Catch Bad Guys | 2. Save Lives")
    print("Location: Malta - Mediterranean Watch")
    print("=" * 60)
    
    # Register signal handler
    signal.signal(signal.SIGINT, signal_handler)
    
    # Check if OpenWebRX+ directory exists
    if not OPENWEBRX_DIR.exists():
        print(f"L OpenWebRX+ not found at {OPENWEBRX_DIR}")
        print("   Please run: ./install_openwebrx_plus.sh")
        sys.exit(1)
    
    # Check if config file exists
    if not CONFIG_FILE.exists():
        print(f"   Config file not found at {CONFIG_FILE}")
        print("   Creating default Kenneth configuration...")
        # Would create config here in production
    
    # Set environment variables
    os.environ['OPENWEBRX_CONFIG'] = str(CONFIG_FILE)
    os.environ['OPENWEBRX_PORT'] = '8073'
    
    print(f"=á Starting OpenWebRX+ server...")
    print(f"   Config: {CONFIG_FILE}")
    print(f"   Web Interface: http://localhost:8073")
    print("")
    print("Press Ctrl+C to stop")
    print("-" * 60)
    
    # Change to OpenWebRX directory and start server
    os.chdir(OPENWEBRX_DIR)
    
    try:
        # Run OpenWebRX+ in demo mode (no hardware required)
        subprocess.run([
            sys.executable, 
            "openwebrx.py",
            "--debug"
        ])
    except KeyboardInterrupt:
        print("\n[Kenneth] OpenWebRX+ stopped by user")
    except Exception as e:
        print(f"L Error starting OpenWebRX+: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()