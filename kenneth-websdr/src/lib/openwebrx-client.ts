// WebSocket connection to OpenWebRX+
// src/lib/openwebrx-client.ts

import { EventEmitter } from 'events';

export interface OpenWebRXConfig {
  host: string;
  port: number;
  secure?: boolean;
}

export interface SpectrumData {
  frequency: number;
  bandwidth: number;
  fft: Float32Array;
  timestamp: number;
}

export class OpenWebRXClient extends EventEmitter {
  private ws: WebSocket | null = null;
  private config: OpenWebRXConfig;
  private reconnectTimer: NodeJS.Timeout | null = null;
  
  constructor(config: OpenWebRXConfig = { host: 'localhost', port: 8073 }) {
    super();
    this.config = config;
  }
  
  connect() {
    const protocol = this.config.secure ? 'wss' : 'ws';
    const url = `${protocol}://${this.config.host}:${this.config.port}/ws/`;
    
    // Only log the first connection attempt
    if (!this.reconnectTimer) {
      console.log(`Connecting to OpenWebRX+ at ${url}`);
    }
    
    this.ws = new WebSocket(url);
    
    this.ws.onopen = () => {
      console.log('Connected to OpenWebRX+');
      this.emit('connected');
      
      // Request spectrum data
      this.send({ type: 'start', params: { spectrum: true } });
    };
    
    this.ws.onmessage = (event) => {
      this.handleMessage(event.data);
    };
    
    this.ws.onerror = () => {
      // Suppress all errors silently - OpenWebRX+ is optional
      // No error emitting to prevent unhandled errors
    };
    
    this.ws.onclose = () => {
      // Only log disconnect if we were previously connected
      if (this.ws?.readyState === WebSocket.OPEN) {
        console.log('Disconnected from OpenWebRX+');
      }
      this.emit('disconnected');
      this.reconnect();
    };
  }
  
  private handleMessage(data: string | Blob) {
    try {
      // OpenWebRX+ can send binary data (FFT) or JSON
      if (data instanceof Blob) {
        // Binary FFT data
        data.arrayBuffer().then((buffer: ArrayBuffer) => {
          const fftData = new Float32Array(buffer);
          this.emit('spectrum', {
            frequency: 156800000, // Default, should come from server
            bandwidth: 2000000,
            fft: fftData,
            timestamp: Date.now()
          } as SpectrumData);
        });
      } else if (typeof data === 'string') {
        // JSON messages
        const msg = JSON.parse(data);
        
        if (msg.type === 'spectrum') {
          this.emit('spectrum', msg.data);
        } else if (msg.type === 'audio') {
          this.emit('audio', msg.data);
        } else if (msg.type === 'status') {
          this.emit('status', msg.data);
        } else {
          this.emit('message', msg);
        }
      }
    } catch (error) {
      console.error('Error handling OpenWebRX+ message:', error);
    }
  }
  
  private send(data: Record<string, unknown>) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data));
    }
  }
  
  private reconnect() {
    if (this.reconnectTimer) return;
    
    this.reconnectTimer = setTimeout(() => {
      // Silent reconnection attempts
      this.reconnectTimer = null;
      this.connect();
    }, 30000); // Retry every 30 seconds instead of 5
  }
  
  disconnect() {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }
  
  setFrequency(freq: number) {
    this.send({ type: 'tune', frequency: freq });
  }
  
  setMode(mode: string) {
    this.send({ type: 'mode', mode: mode });
  }
  
  setBandwidth(bw: number) {
    this.send({ type: 'bandwidth', bandwidth: bw });
  }
}

export default OpenWebRXClient;