#!/usr/bin/env python3
"""
Kenneth Simple Server - Just opens the dashboard
"""

import http.server
import os
import socketserver
import webbrowser

PORT = 8000
project_root = "/Users/mattcarp/Documents/projects/rf-forensics-toolkit"


class KennethHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=project_root, **kwargs)


print("\n" + "=" * 60)
print("🚀 KENNETH RF DASHBOARD LAUNCHER")
print("=" * 60)
print(f"📡 Starting simple HTTP server on port {PORT}")
print(f"📂 Serving from: {project_root}")
print("=" * 60 + "\n")

# Open the dashboard
dashboard_path = os.path.join(project_root, "kenneth_live_dashboard.html")
print(f"🎯 Opening dashboard: {dashboard_path}")
webbrowser.open(f"file://{dashboard_path}")

with socketserver.TCPServer(("", PORT), KennethHandler) as httpd:
    print(f"✅ Server running at http://localhost:{PORT}/")
    print(f"🎨 Dashboard at: http://localhost:{PORT}/kenneth_live_dashboard.html")
    print("\n🛑 Press Ctrl+C to stop")
    httpd.serve_forever()
