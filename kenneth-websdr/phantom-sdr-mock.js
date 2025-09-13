#!/usr/bin/env node

const express = require('express');
const WebSocket = require('ws');
const cors = require('cors');

const app = express();
const PORT = 8000;

// Enable CORS for all routes
app.use(cors());
app.use(express.json());

// PhantomSDR Plus API endpoints
app.get('/api/status', (req, res) => {
  res.json({
    status: 'active',
    backend: 'PhantomSDR Plus',
    version: '2.1.3',
    sdr: {
      device: 'SDRplay RSPdx',
      serial: 'MALTA-001',
      sample_rate: 10000000,
      center_freq: 156800000,
      gain: 32.8
    },
    location: {
      name: 'Victoria, Gozo, Malta',
      lat: 36.0444,
      lon: 14.2406,
      elevation: 147
    },
    mission: {
      active: true,
      mode: 'dual_mission',
      save_lives: {
        emergency_monitoring: 8,
        active_distress: 1,
        lives_at_risk: 2
      },
      catch_bad_guys: {
        threats_detected: 0,
        malta_position: 87
      }
    },
    demodulators: [
      {
        freq: 156360000,
        mode: 'NFM',
        bandwidth: 12500,
        squelch: -40,
        active: true,
        name: 'Marine CH16'
      },
      {
        freq: 340120000,
        mode: 'DMR',
        bandwidth: 12500,
        squelch: -35,
        active: true,
        name: 'Malta Police'
      },
      {
        freq: 108300000,
        mode: 'NFM',
        bandwidth: 6000,
        squelch: -45,
        active: true,
        name: 'Aviation'
      },
      {
        freq: 450230000,
        mode: 'AM',
        bandwidth: 12500,
        squelch: -38,
        active: true,
        name: 'Emergency Services'
      }
    ],
    alerts: [
      {
        id: 'DIST-001',
        freq: 156800000,
        timestamp: new Date().toISOString(),
        priority: 'critical',
        message: 'Weak distress signal detected on Marine CH16',
        location: 'Gozo Channel',
        strength: -85.2,
        confidence: 0.87
      }
    ]
  });
});

app.get('/api/spectrum', (req, res) => {
  // Generate mock spectrum data
  const bins = 1024;
  const spectrum = [];
  
  for (let i = 0; i < bins; i++) {
    const noise = -100 + Math.random() * 10;
    let signal = noise;
    
    // Add signal peaks for active frequencies
    if (i === Math.floor(bins * 0.3)) signal += 25; // Marine CH16
    if (i === Math.floor(bins * 0.6)) signal += 20; // DMR
    if (i === Math.floor(bins * 0.2)) signal += 15; // Aviation
    if (i === Math.floor(bins * 0.8)) signal += 18; // Emergency
    
    spectrum.push(signal);
  }
  
  res.json({
    center_freq: 156800000,
    bandwidth: 10000000,
    bins: spectrum,
    timestamp: Date.now()
  });
});

app.get('/api/waterfall', (req, res) => {
  // Generate mock waterfall data
  const width = 1024;
  const waterfall = [];
  
  for (let i = 0; i < width; i++) {
    const noise = Math.floor(Math.random() * 30);
    let intensity = noise;
    
    // Add signal activity
    if (i >= 300 && i <= 320) intensity += 180; // Marine CH16 activity
    if (i >= 600 && i <= 620) intensity += 150; // DMR activity
    if (i >= 200 && i <= 210) intensity += 120; // Aviation
    if (i >= 800 && i <= 820) intensity += 160; // Emergency
    
    waterfall.push(Math.min(255, intensity));
  }
  
  res.json({
    line: waterfall,
    timestamp: Date.now()
  });
});

// WebSocket server for real-time data
const wss = new WebSocket.Server({ port: 8001 });

wss.on('connection', (ws) => {
  console.log('Kenneth WebSDR connected to PhantomSDR Plus WebSocket');
  
  // Send initial connection message
  ws.send(JSON.stringify({
    type: 'connection',
    backend: 'PhantomSDR Plus',
    status: 'connected',
    timestamp: Date.now()
  }));
  
  // Send periodic updates
  const interval = setInterval(() => {
    if (ws.readyState === WebSocket.OPEN) {
      // Send spectrum updates
      ws.send(JSON.stringify({
        type: 'spectrum_update',
        freq: 156800000 + (Math.random() - 0.5) * 1000,
        strength: -92.5 + (Math.random() - 0.5) * 5,
        timestamp: Date.now()
      }));
      
      // Occasionally send alerts
      if (Math.random() < 0.1) {
        ws.send(JSON.stringify({
          type: 'alert',
          freq: 156800000,
          message: 'Signal activity detected',
          strength: -85 + Math.random() * 10,
          timestamp: Date.now()
        }));
      }
    }
  }, 2000);
  
  ws.on('close', () => {
    console.log('Kenneth WebSDR disconnected from PhantomSDR Plus');
    clearInterval(interval);
  });
  
  ws.on('message', (message) => {
    try {
      const data = JSON.parse(message.toString());
      console.log('Received from Kenneth:', data);
      
      // Handle frequency changes
      if (data.type === 'set_frequency') {
        ws.send(JSON.stringify({
          type: 'frequency_changed',
          freq: data.freq,
          status: 'success',
          timestamp: Date.now()
        }));
      }
    } catch (e) {
      console.error('Invalid message from Kenneth:', message.toString());
    }
  });
});

app.listen(PORT, () => {
  console.log(`🔥 PhantomSDR Plus Mock Server running on port ${PORT}`);
  console.log(`📡 WebSocket server running on port 8001`);
  console.log(`🎯 Kenneth can now connect to PhantomSDR Plus backend`);
  console.log(`🇲🇹 Location: Victoria, Gozo, Malta`);
  console.log(`📻 SDR Device: SDRplay RSPdx (MALTA-001)`);
});