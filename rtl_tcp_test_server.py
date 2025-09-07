#!/usr/bin/env python3
"""
SDRplay to RTL-TCP Bridge Attempt
This creates a TCP server that GQRX can connect to
"""

import socket
import struct
import time
import subprocess
import sys

def create_rtl_tcp_server():
    """
    Create a fake RTL-TCP server for testing
    This will generate noise that GQRX can receive
    """
    print("🚀 Starting RTL-TCP test server on port 1234...")
    print("   This will generate test signals for GQRX")
    
    # RTL-TCP header (12 bytes)
    # Magic bytes for RTL-TCP protocol
    RTL_TCP_MAGIC = b'RTL0'
    
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        server.bind(('127.0.0.1', 1234))
        server.listen(1)
        
        print("\n📡 Server listening on 127.0.0.1:1234")
        print("\n📋 Now in GQRX:")
        print("   1. Configure I/O Devices")
        print("   2. Device: RTL-SDR RTL2832U") 
        print("   3. Device string: rtl_tcp=127.0.0.1:1234")
        print("   4. Click OK")
        print("\n⏳ Waiting for GQRX connection...")
        
        client, addr = server.accept()
        print(f"✅ GQRX connected from {addr}")
        
        # Send RTL-TCP dongle info
        dongle_info = struct.pack('>4sII', RTL_TCP_MAGIC, 1, 2)
        client.send(dongle_info)
        
        print("📻 Sending test data to GQRX...")
        print("   You should see noise in the waterfall!")
        
        # Generate and send IQ data
        import random
        while True:
            # Generate random IQ samples (noise)
            # RTL-SDR format: interleaved 8-bit IQ
            samples = bytes([random.randint(0, 255) for _ in range(512)])
            try:
                client.send(samples)
                time.sleep(0.001)  # Small delay
            except BrokenPipeError:
                print("❌ GQRX disconnected")
                break
                
    except KeyboardInterrupt:
        print("\n👋 Stopping server...")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        server.close()

if __name__ == "__main__":
    print("="*60)
    print("🔧 RTL-TCP Bridge for SDRplay Testing")
    print("="*60)
    create_rtl_tcp_server()
