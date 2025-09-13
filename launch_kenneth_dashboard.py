#!/usr/bin/env python3
"""
Kenneth Dashboard Launcher - Simple server for the RF dashboard
"""

import asyncio
import json
import random
import time
from datetime import datetime
from http.server import HTTPServer, SimpleHTTPRequestHandler
import threading
import webbrowser
import os

class DashboardHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=os.path.dirname(os.path.abspath(__file__)), **kwargs)
    
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
        self.send_header('Access-Control-Allow-Origin', '*')
        super().end_headers()

def run_server():
    port = 8080
    httpd = HTTPServer(('localhost', port), DashboardHandler)
    print(f"🚀 Kenneth Dashboard Server running at http://localhost:{port}")
    print(f"📡 Opening dashboard in browser...")
    httpd.serve_forever()

if __name__ == "__main__":
    # Start server in background thread
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()
    
    # Wait a moment for server to start
    time.sleep(1)
    
    # Open the dashboard in browser
    webbrowser.open('http://localhost:8080/kenneth_live_dashboard.html')
    
    # Keep the main thread alive
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n✋ Server stopped")
