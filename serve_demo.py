#!/usr/bin/env python3
"""
Serve the RF SIGINT demo with working audio files
Run this to view the demo with all audio samples working
"""

import http.server
import os
import socketserver
import webbrowser
from pathlib import Path

# Change to the project directory
os.chdir(Path(__file__).parent)

PORT = 8888
DEMO_FILE = "sigint_demo_updated.html"


class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        # Add CORS headers for audio files
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET")
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        super().end_headers()


print(
    f"""
╔════════════════════════════════════════════════════════════╗
║            RF SIGINT Demo Server - Kenneth                 ║
╠════════════════════════════════════════════════════════════╣
║  Starting local server for demo with audio samples...      ║
║                                                            ║
║  Server running at: http://localhost:{PORT}/              ║
║  Demo page: http://localhost:{PORT}/{DEMO_FILE}   ║
║                                                            ║
║  Press Ctrl+C to stop the server                          ║
╚════════════════════════════════════════════════════════════╝
"""
)

# Auto-open the demo in default browser
webbrowser.open(f"http://localhost:{PORT}/{DEMO_FILE}")

# Start the server
with socketserver.TCPServer(("", PORT), MyHTTPRequestHandler) as httpd:
    print(f"✅ Server active on port {PORT}")
    print("📡 Audio samples will now play correctly!")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Server stopped")
