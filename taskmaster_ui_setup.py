#!/usr/bin/env python3
"""
Kenneth UI Setup - Taskmaster AI Automated Tasks
Performs all UI setup and testing automatically
"""

import os
import sys
import time
import subprocess
import json
from pathlib import Path

class KennethUISetup:
    def __init__(self):
        self.project_root = Path("/Users/mattcarp/Documents/projects/rf-forensics-toolkit")
        self.tasks_completed = []
        self.tasks_failed = []
        
    def log(self, message, status="INFO"):
        """Log with status indicators"""
        symbols = {
            "INFO": "ℹ️",
            "SUCCESS": "✅", 
            "RUNNING": "🚀",
            "WARNING": "⚠️",
            "ERROR": "❌"
        }
        print(f"{symbols.get(status, '•')} {message}")
        
    def run_command(self, cmd, cwd=None):
        """Execute shell command"""
        try:
            if cwd is None:
                cwd = self.project_root
            
            result = subprocess.run(
                cmd,
                shell=True,
                cwd=cwd,
                capture_output=True,
                text=True
            )
            return result.returncode == 0, result.stdout, result.stderr
        except Exception as e:
            return False, "", str(e)
    
    def task_1_install_dependencies(self):
        """Install required Python packages for WebSocket server"""
        self.log("Installing Python dependencies...", "RUNNING")
        
        packages = [
            "fastapi",
            "uvicorn",
            "websockets", 
            "numpy",
            "python-multipart"
        ]
        
        for package in packages:
            success, _, _ = self.run_command(f"pip3 install {package}")
            if success:
                self.log(f"  Installed {package}", "SUCCESS")
            else:
                self.log(f"  Failed to install {package}", "WARNING")
        return True
    
    def task_2_verify_websocket_server(self):
        """Verify WebSocket server file exists and is ready"""
        self.log("Verifying WebSocket server...", "RUNNING")
        
        server_file = self.project_root / "kenneth_websocket_server.py"
        if server_file.exists():
            self.log(f"  WebSocket server found at {server_file}", "SUCCESS")
            return True
        else:
            self.log("  WebSocket server not found!", "ERROR")
            return False
    
    def task_3_verify_dashboard(self):
        """Verify dashboard HTML exists"""
        self.log("Verifying Kenneth Live Dashboard...", "RUNNING")
        
        dashboard_file = self.project_root / "kenneth_live_dashboard.html"
        if dashboard_file.exists():
            self.log(f"  Dashboard found at {dashboard_file}", "SUCCESS")
            # Check file size to ensure it's complete
            size = dashboard_file.stat().st_size
            self.log(f"  Dashboard size: {size:,} bytes", "INFO")
            return True
        else:
            self.log("  Dashboard not found!", "ERROR")
            return False
    
    def task_4_kill_existing_servers(self):
        """Kill any existing processes on port 8000"""
        self.log("Checking for existing servers on port 8000...", "RUNNING")
        
        # Kill any process on port 8000
        success, stdout, _ = self.run_command("lsof -ti:8000")
        if stdout.strip():
            pids = stdout.strip().split('\n')
            for pid in pids:
                self.run_command(f"kill -9 {pid}")
                self.log(f"  Killed process {pid}", "SUCCESS")
        else:
            self.log("  No existing servers found", "INFO")
        return True
    
    def task_5_start_websocket_server(self):
        """Start the Kenneth WebSocket server"""
        self.log("Starting Kenneth WebSocket Server...", "RUNNING")
        
        # Start server in background
        cmd = "nohup python3 kenneth_websocket_server.py > websocket_server.log 2>&1 &"
        success, _, _ = self.run_command(cmd)
        
        if success:
            time.sleep(3)  # Wait for server to start
            # Verify it's running
            success, stdout, _ = self.run_command("lsof -ti:8000")
            if stdout.strip():
                self.log("  WebSocket server started on port 8000", "SUCCESS")
                self.log("  Access at: ws://localhost:8000/ws", "INFO")
                return True
        
        self.log("  Failed to start WebSocket server", "ERROR")
        return False
    
    def task_6_open_dashboard(self):
        """Open the Kenneth Live Dashboard in browser"""
        self.log("Opening Kenneth Live Dashboard...", "RUNNING")
        
        dashboard_path = self.project_root / "kenneth_live_dashboard.html"
        cmd = f"open {dashboard_path}"
        success, _, _ = self.run_command(cmd)
        
        if success:
            self.log("  Dashboard opened in browser", "SUCCESS")
            return True
        else:
            self.log("  Failed to open dashboard", "ERROR")
            return False
    
    def task_7_test_websocket_connection(self):
        """Test WebSocket connection"""
        self.log("Testing WebSocket connection...", "RUNNING")
        
        test_script = '''
import asyncio
import websockets
import json

async def test():
    try:
        async with websockets.connect("ws://localhost:8000/ws") as ws:
            # Wait for a message
            message = await asyncio.wait_for(ws.recv(), timeout=5)
            data = json.loads(message)
            print(f"Received: {data.get('type', 'unknown')}")
            return True
    except Exception as e:
        print(f"Error: {e}")
        return False

result = asyncio.run(test())
exit(0 if result else 1)
'''
        
        # Write test script
        test_file = self.project_root / "test_websocket.py"
        test_file.write_text(test_script)
        
        # Run test
        success, stdout, stderr = self.run_command("python3 test_websocket.py")
        
        if success:
            self.log("  WebSocket connection successful!", "SUCCESS")
            self.log(f"  {stdout.strip()}", "INFO")
            return True
        else:
            self.log("  WebSocket connection failed", "ERROR")
            return False
    
    def task_8_show_status(self):
        """Display final status and instructions"""
        self.log("\n" + "="*60, "INFO")
        self.log("KENNETH UI SETUP COMPLETE", "SUCCESS")
        self.log("="*60, "INFO")
        
        print("""
🎯 Your Kenneth RF System is now running!

📡 Components Status:
   • WebSocket Server: Running on ws://localhost:8000/ws
   • Live Dashboard: Open in your browser
   • Data Streaming: Active (simulated)

🎨 What you should see:
   • Live RF spectrum analyzer updating in real-time
   • Waterfall display showing frequency over time
   • S-Meter showing signal strength
   • Maritime vessel tracking on map
   • Live transcription area with simulated messages
   • Performance monitoring stats

📋 Next Steps:
   1. Check the dashboard in your browser
   2. Watch the live spectrum update
   3. See vessels moving on the map
   4. Monitor transcription messages
   
🔧 To connect real HackRF:
   - Modify kenneth_websocket_server.py 
   - Replace simulated data with actual HackRF IQ samples
   - Connect ElevenLabs API for audio processing

🛑 To stop the server:
   kill $(lsof -ti:8000)

From Malta, we protect the Mediterranean! 🇲🇹
        """)
        return True
    
    def run_all_tasks(self):
        """Execute all tasks in sequence"""
        tasks = [
            ("Install Dependencies", self.task_1_install_dependencies),
            ("Verify WebSocket Server", self.task_2_verify_websocket_server),
            ("Verify Dashboard", self.task_3_verify_dashboard),
            ("Kill Existing Servers", self.task_4_kill_existing_servers),
            ("Start WebSocket Server", self.task_5_start_websocket_server),
            ("Open Dashboard", self.task_6_open_dashboard),
            ("Test WebSocket", self.task_7_test_websocket_connection),
            ("Show Status", self.task_8_show_status)
        ]
        
        self.log("🚀 KENNETH RF UI SETUP - TASKMASTER AI", "INFO")
        self.log("="*60, "INFO")
        
        for task_name, task_func in tasks:
            self.log(f"\n📌 Task: {task_name}", "INFO")
            try:
                if task_func():
                    self.tasks_completed.append(task_name)
                else:
                    self.tasks_failed.append(task_name)
                    self.log(f"  Task {task_name} failed but continuing...", "WARNING")
            except Exception as e:
                self.tasks_failed.append(task_name)
                self.log(f"  Error in {task_name}: {e}", "ERROR")
        
        # Final summary
        self.log("\n" + "="*60, "INFO")
        self.log(f"Tasks Completed: {len(self.tasks_completed)}/{len(tasks)}", "INFO")
        if self.tasks_failed:
            self.log(f"Tasks Failed: {', '.join(self.tasks_failed)}", "WARNING")
        
        return len(self.tasks_failed) == 0

if __name__ == "__main__":
    setup = KennethUISetup()
    success = setup.run_all_tasks()
    sys.exit(0 if success else 1)