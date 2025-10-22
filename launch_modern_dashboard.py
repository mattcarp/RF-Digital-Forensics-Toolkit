#!/usr/bin/env python3
"""
Launch script for the modern Kenneth RF Intelligence Dashboard
Serves the dashboard HTML and opens it in the default browser
"""

import http.server
import os
import socketserver
import threading
import time
import webbrowser

PORT = 8080


class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        # Add CORS headers for local development
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()


def serve_dashboard():
    """Start the HTTP server to serve the dashboard"""
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    with socketserver.TCPServer(("", PORT), MyHTTPRequestHandler) as httpd:
        print(f"🚀 Modern Dashboard Server running at http://localhost:{PORT}")
        print(
            f"📡 Open http://localhost:{PORT}/kenneth_modern_dashboard.html in your browser"
        )
        print("Press Ctrl+C to stop the server")
        httpd.serve_forever()


if __name__ == "__main__":
    # Start server in a separate thread
    server_thread = threading.Thread(target=serve_dashboard, daemon=True)
    server_thread.start()

    # Give server time to start
    time.sleep(1)

    # Open the dashboard in the default browser
    url = f"http://localhost:{PORT}/kenneth_modern_dashboard.html"
    print(f"Opening {url} in your browser...")
    webbrowser.open(url)

    # Keep the main thread alive
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n👋 Dashboard server stopped")
