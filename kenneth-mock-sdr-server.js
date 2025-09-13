#!/usr/bin/env node

/**
 * Kenneth Mock SDR WebSocket Server
 * Streams realistic RF data without hardware
 * YOLO MODE ACTIVATED!
 */

import { WebSocketServer } from 'ws';
import { MockDataGenerator } from '../kenneth-websdr/src/lib/mock-data-generator.js';

const PORT = 8089;
const generator = new MockDataGenerator();

// Create WebSocket server
const wss = new WebSocketServer({ port: PORT });

console.log(`
╔═══════════════════════════════════════════════════════════╗
║     Kenneth Mock SDR Server - YOLO Edition 🚀             ║
║     Streaming realistic maritime RF data on port ${PORT}    ║
╠═══════════════════════════════════════════════════════════╣
║     Frequencies:                                          ║
║     • CH16: 156.800 MHz (Distress & Calling)             ║
║     • CH70: 156.525 MHz (Digital Selective Calling)      ║
║     • AIS:  161.975 MHz (Vessel Tracking)                ║
║     • GUARD: 121.500 MHz (Aviation Emergency)            ║
╚═══════════════════════════════════════════════════════════╝
`);

let clients = new Set();
let scenario = 'normal';

// Broadcast data to all clients
function broadcast(data) {
  const message = JSON.stringify(data);
  clients.forEach(client => {
    if (client.readyState === 1) { // WebSocket.OPEN
      client.send(message);
    }
  });
}

// Generate and stream data
setInterval(() => {
  const centerFreq = 156.8; // Marine band center
  const bandwidth = 2.0; // 2 MHz bandwidth
  
  // Generate spectrum data
  const data = generator.generateSpectrum(centerFreq, bandwidth);
  
  // Send waterfall data
  broadcast({
    type: 'waterfall',
    centerFreq,
    bandwidth,
    spectrum: Array.from(data.spectrum),
    timestamp: data.timestamp,
    signals: data.signals
  });
  
  // Send IQ samples
  const iqSamples = generator.generateIQSamples(2048);
  broadcast({
    type: 'iq',
    I: Array.from(iqSamples.I),
    Q: Array.from(iqSamples.Q),
    sampleRate: 2048000,
    centerFreq
  });
  
  // Check for distress signals
  const distressSignal = data.signals.find(s => s.distress);
  if (distressSignal) {
    broadcast({
      type: 'alert',
      level: 'critical',
      message: `DISTRESS SIGNAL on ${distressSignal.label} (${distressSignal.frequency} MHz)`,
      emotionLevel: distressSignal.emotionLevel,
      timestamp: Date.now()
    });
  }
  
}, 100); // 10Hz update rate

// Scenario changes every 30 seconds
setInterval(() => {
  const scenarios = ['normal', 'busy', 'quiet', 'distress'];
  scenario = scenarios[Math.floor(Math.random() * scenarios.length)];
  generator.generateScenario(scenario);
  
  console.log(`📡 Scenario changed to: ${scenario.toUpperCase()}`);
  broadcast({
    type: 'scenario',
    name: scenario,
    timestamp: Date.now()
  });
}, 30000);

// Handle WebSocket connections
wss.on('connection', (ws, req) => {
  const clientIp = req.socket.remoteAddress;
  console.log(`✅ Client connected from ${clientIp}`);
  clients.add(ws);
  
  // Send welcome message
  ws.send(JSON.stringify({
    type: 'welcome',
    message: 'Kenneth Mock SDR Server',
    version: '1.0.0',
    scenario,
    timestamp: Date.now()
  }));
  
  // Handle messages from client
  ws.on('message', (message) => {
    try {
      const data = JSON.parse(message.toString());
      
      switch (data.type) {
        case 'tune':
          console.log(`🎚️  Client tuned to ${data.frequency} MHz`);
          break;
          
        case 'scenario':
          if (data.scenario) {
            generator.generateScenario(data.scenario);
            scenario = data.scenario;
            console.log(`🎭 Scenario manually set to: ${scenario}`);
          }
          break;
          
        case 'ping':
          ws.send(JSON.stringify({ type: 'pong', timestamp: Date.now() }));
          break;
      }
    } catch (e) {
      console.error('Error parsing message:', e);
    }
  });
  
  // Handle disconnection
  ws.on('close', () => {
    console.log(`❌ Client disconnected from ${clientIp}`);
    clients.delete(ws);
  });
  
  ws.on('error', (error) => {
    console.error(`WebSocket error from ${clientIp}:`, error.message);
  });
});

// Handle server errors
wss.on('error', (error) => {
  console.error('WebSocket server error:', error);
});

// Graceful shutdown
process.on('SIGINT', () => {
  console.log('\n👋 Shutting down Mock SDR Server...');
  
  // Close all connections
  clients.forEach(client => {
    client.send(JSON.stringify({
      type: 'shutdown',
      message: 'Server shutting down',
      timestamp: Date.now()
    }));
    client.close();
  });
  
  wss.close(() => {
    console.log('✅ Server shut down gracefully');
    process.exit(0);
  });
});

console.log('🚀 Mock SDR Server is running!');
console.log('📡 Generating realistic maritime RF signals...');
console.log('🌊 Connect WebSocket clients to ws://localhost:8089');
