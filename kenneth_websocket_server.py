#!/usr/bin/env python3
"""
Kenneth WebSocket Server - Real-time data streaming for live dashboard
Connects HackRF → Processing Pipeline → Web Dashboard
"""

import asyncio
import json
import numpy as np
from datetime import datetime
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from typing import Dict, List
import random
import time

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

# Simulated RF data generator (replace with real HackRF data)
async def generate_rf_spectrum_data():
    """Generate simulated FFT spectrum data"""
    frequencies = np.linspace(88e6, 108e6, 1024)  # FM band
    while True:
        # Simulate spectrum with some signals
        spectrum = np.random.randn(1024) * 10 - 80  # Noise floor at -80dBm        
        # Add some signals
        for freq in [89.7e6, 93.7e6, 95.1e6, 100.2e6]:  # Malta FM stations
            idx = np.argmin(np.abs(frequencies - freq))
            spectrum[idx-5:idx+5] = -20 + np.random.randn(10) * 2
        
        data = {
            "type": "spectrum",
            "timestamp": datetime.now().isoformat(),
            "frequencies": frequencies.tolist(),
            "power": spectrum.tolist(),
            "center_freq": 98e6,
            "sample_rate": 20e6
        }
        await manager.broadcast_json(data)
        await asyncio.sleep(0.1)  # 10 Hz update rate

async def generate_audio_data():
    """Generate simulated audio levels and transcription"""
    keywords = ["emergency", "mayday", "help", "vessel", "position"]
    while True:
        data = {
            "type": "audio",
            "timestamp": datetime.now().isoformat(),
            "level": random.uniform(-40, 0),
            "transcription": f"Test transmission at {datetime.now().strftime('%H:%M:%S')}",
            "threat_level": random.uniform(0, 5),
            "keywords_detected": random.sample(keywords, k=random.randint(0, 2))
        }
        await manager.broadcast_json(data)
        await asyncio.sleep(2)
async def generate_vessel_data():
    """Generate simulated AIS vessel data for Malta waters"""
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
    print(f"Client connected: {websocket.client}")
    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print(f"Client disconnected")
@app.get("/")
async def get():
    html = """
    <html>
        <head>
            <title>Kenneth WebSocket Server</title>
        </head>
        <body>
            <h1>Kenneth RF WebSocket Server Running</h1>
            <p>WebSocket endpoint: ws://localhost:8000/ws</p>
            <p>Dashboard: Open kenneth_live_dashboard.html in your browser</p>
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
    print("🚀 Kenneth WebSocket Server Started")
    print("📡 Streaming RF data on ws://localhost:8000/ws")
    print("🎯 Open kenneth_live_dashboard.html to view")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)