#!/usr/bin/env python3
"""
Kenneth WebSocket Server - Simplified version without numpy
Real-time data streaming for live dashboard
"""

import asyncio
import json
import random
from datetime import datetime
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from typing import List

app = FastAPI(title="Kenneth RF WebSocket Server")

# CORS for dashboard
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast_json(self, data: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(data)
            except:
                pass

manager = ConnectionManager()

async def generate_rf_spectrum_data():
    """Generate simulated FFT spectrum data without numpy"""
    while True:
        # Create frequency points from 88 MHz to 108 MHz
        frequencies = [88e6 + i * (20e6/1024) for i in range(1024)]
        
        # Generate random spectrum data
        spectrum = []
        for i in range(1024):
            # Base noise floor at -80dBm
            val = -80 + random.gauss(0, 10)            
            # Add signals at Malta FM frequencies
            freq = frequencies[i]
            if abs(freq - 89.7e6) < 50000:  # 89.7 MHz
                val = -20 + random.gauss(0, 2)
            elif abs(freq - 93.7e6) < 50000:  # 93.7 MHz
                val = -20 + random.gauss(0, 2)
            elif abs(freq - 95.1e6) < 50000:  # 95.1 MHz
                val = -20 + random.gauss(0, 2)
            elif abs(freq - 100.2e6) < 50000:  # 100.2 MHz
                val = -20 + random.gauss(0, 2)
                
            spectrum.append(val)
        
        data = {
            "type": "spectrum",
            "timestamp": datetime.now().isoformat(),
            "frequencies": frequencies,
            "power": spectrum,
            "center_freq": 98e6,
            "sample_rate": 20e6
        }
        await manager.broadcast_json(data)
        await asyncio.sleep(0.1)  # 10 Hz update rate

async def generate_audio_data():
    """Generate simulated audio and transcription data"""
    keywords = ["emergency", "mayday", "help", "vessel", "position", "Malta"]
    transcripts = [
        "Malta Coast Guard this is cargo vessel requesting approach",
        "Valletta Port Control, ferry approaching from Sicily",
        "Position report: 35.9 North, 14.5 East",
        "Request pilot assistance for harbor entry",
        "Weather conditions moderate, visibility good"
    ]    
    while True:
        data = {
            "type": "audio",
            "timestamp": datetime.now().isoformat(),
            "level": random.uniform(-40, 0),
            "transcription": random.choice(transcripts),
            "threat_level": random.uniform(0, 5),
            "keywords_detected": random.sample(keywords, k=random.randint(0, 2))
        }
        await manager.broadcast_json(data)
        await asyncio.sleep(2)

async def generate_vessel_data():
    """Generate simulated AIS vessel data"""
    vessels = [
        {"mmsi": "229857000", "name": "SEABREEZE", "lat": 35.9, "lon": 14.5},
        {"mmsi": "215789000", "name": "MEDITERRANEO", "lat": 35.85, "lon": 14.4},
        {"mmsi": "249047000", "name": "PHOENIX", "lat": 35.95, "lon": 14.45},
    ]
    
    while True:
        for vessel in vessels:
            # Simulate movement
            vessel["lat"] += random.uniform(-0.001, 0.001)
            vessel["lon"] += random.uniform(-0.001, 0.001)
            
        data = {
            "type": "vessels",
            "timestamp": datetime.now().isoformat(),
            "vessels": vessels
        }
        await manager.broadcast_json(data)
        await asyncio.sleep(5)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    print(f"✅ Client connected")
    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print(f"❌ Client disconnected")

@app.get("/")
async def get():
    html = """
    <html>
        <head>
            <title>Kenneth WebSocket Server</title>
            <style>
                body { 
                    font-family: monospace; 
                    background: #0f0f23; 
                    color: #00ff00; 
                    padding: 50px;
                }
                h1 { text-shadow: 0 0 10px #00ff00; }
                a { color: #00ffff; }
            </style>
        </head>
        <body>
            <h1>🚀 Kenneth RF WebSocket Server Running</h1>
            <p>📡 WebSocket endpoint: ws://localhost:8000/ws</p>
            <p>🎨 Dashboard: <a href="file:///Users/mattcarp/Documents/projects/rf-forensics-toolkit/kenneth_live_dashboard.html">Open Kenneth Live Dashboard</a></p>
            <hr/>
            <p>From Malta, we protect the Mediterranean 🇲🇹</p>
        </body>
    </html>
    """
    return HTMLResponse(html)

@app.on_event("startup")
async def startup_event():
    # Start background tasks
    asyncio.create_task(generate_rf_spectrum_data())
    asyncio.create_task(generate_audio_data())
    asyncio.create_task(generate_vessel_data())
    print("\n" + "="*60)
    print("🚀 KENNETH RF WEBSOCKET SERVER STARTED")
    print("="*60)
    print("📡 Streaming RF data on ws://localhost:8000/ws")
    print("🎯 Open http://localhost:8000 in browser for status")
    print("🎨 Dashboard: kenneth_live_dashboard.html")
    print("="*60 + "\n")

if __name__ == "__main__":
    print("Starting Kenneth WebSocket Server...")
    uvicorn.run(app, host="0.0.0.0", port=8000)