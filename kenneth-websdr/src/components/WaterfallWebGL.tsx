'use client';

import { useEffect, useRef, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import OpenWebRXClient from '@/lib/openwebrx-client';

interface WaterfallWebGLProps {
  centerFreq: number;
  bandwidth: number;
  height?: number;
}

export default function WaterfallWebGL({ 
  centerFreq, 
  bandwidth,
  height = 400 
}: WaterfallWebGLProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [client, setClient] = useState<OpenWebRXClient | null>(null);
  const [connected, setConnected] = useState(false);
  const waterfallData = useRef<ImageData[]>([]);
  const gl = useRef<WebGL2RenderingContext | null>(null);
  
  useEffect(() => {
    // Initialize OpenWebRX+ client
    const openwebrx = new OpenWebRXClient({
      host: 'localhost',
      port: 8073
    });
    
    openwebrx.on('connected', () => {
      setConnected(true);
      console.log('Connected to OpenWebRX+');
    });
    
    openwebrx.on('disconnected', () => {
      setConnected(false);
      console.log('Disconnected from OpenWebRX+');
    });
    
    openwebrx.on('spectrum', (data) => {
      updateWaterfall(data.fft);
    });
    
    // Try to connect
    openwebrx.connect();
    setClient(openwebrx);
    
    return () => {
      openwebrx.disconnect();
    };
  }, []);
  
  useEffect(() => {
    if (!canvasRef.current) return;
    
    const canvas = canvasRef.current;
    const context = canvas.getContext('webgl2');
    
    if (!context) {
      console.error('WebGL2 not supported');
      return;
    }
    
    gl.current = context;
    initWebGL(context);
  }, []);
  
  const initWebGL = (context: WebGL2RenderingContext) => {
    // Basic WebGL setup for waterfall
    context.clearColor(0.0, 0.0, 0.0, 1.0);
    context.clear(context.COLOR_BUFFER_BIT);
    
    // Vertex shader for waterfall
    const vsSource = `
      attribute vec2 a_position;
      attribute vec2 a_texCoord;
      varying vec2 v_texCoord;
      
      void main() {
        gl_Position = vec4(a_position, 0.0, 1.0);
        v_texCoord = a_texCoord;
      }
    `;
    
    // Fragment shader with color mapping
    const fsSource = `
      precision mediump float;
      varying vec2 v_texCoord;
      uniform sampler2D u_image;
      
      vec3 getColor(float value) {
        // Kenneth mission colors: blue->cyan->yellow->red
        if (value < 0.25) {
          return mix(vec3(0.0, 0.0, 0.0), vec3(0.0, 0.0, 1.0), value * 4.0);
        } else if (value < 0.5) {
          return mix(vec3(0.0, 0.0, 1.0), vec3(0.0, 1.0, 1.0), (value - 0.25) * 4.0);
        } else if (value < 0.75) {
          return mix(vec3(0.0, 1.0, 1.0), vec3(1.0, 1.0, 0.0), (value - 0.5) * 4.0);
        } else {
          return mix(vec3(1.0, 1.0, 0.0), vec3(1.0, 0.0, 0.0), (value - 0.75) * 4.0);
        }
      }
      
      void main() {
        float intensity = texture2D(u_image, v_texCoord).r;
        gl_FragColor = vec4(getColor(intensity), 1.0);
      }
    `;
    
    // Compile shaders (simplified for brevity)
    // In production, add proper shader compilation
  };
  
  const updateWaterfall = (fftData: Float32Array) => {
    if (!canvasRef.current) return;
    
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    
    // Shift waterfall down
    const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height - 1);
    ctx.putImageData(imageData, 0, 1);
    
    // Draw new FFT line at top
    const width = canvas.width;
    const newLine = ctx.createImageData(width, 1);
    
    for (let i = 0; i < width; i++) {
      const fftIndex = Math.floor((i / width) * fftData.length);
      const power = fftData[fftIndex];
      
      // Convert power to color
      const normalized = (power + 120) / 120; // Normalize from -120 to 0 dBm
      const colorValue = Math.max(0, Math.min(1, normalized));
      
      // Apply Kenneth mission colors
      const idx = i * 4;
      if (colorValue < 0.25) {
        // Black to blue
        newLine.data[idx] = 0;
        newLine.data[idx + 1] = 0;
        newLine.data[idx + 2] = colorValue * 4 * 255;
      } else if (colorValue < 0.5) {
        // Blue to cyan
        newLine.data[idx] = 0;
        newLine.data[idx + 1] = (colorValue - 0.25) * 4 * 255;
        newLine.data[idx + 2] = 255;
      } else if (colorValue < 0.75) {
        // Cyan to yellow
        newLine.data[idx] = (colorValue - 0.5) * 4 * 255;
        newLine.data[idx + 1] = 255;
        newLine.data[idx + 2] = 255 - (colorValue - 0.5) * 4 * 255;
      } else {
        // Yellow to red
        newLine.data[idx] = 255;
        newLine.data[idx + 1] = 255 - (colorValue - 0.75) * 4 * 255;
        newLine.data[idx + 2] = 0;
      }
      newLine.data[idx + 3] = 255; // Alpha
    }
    
    ctx.putImageData(newLine, 0, 0);
  };
  
  return (
    <Card>
      <CardHeader>
        <div className="flex justify-between items-center">
          <CardTitle>RF Spectrum Waterfall</CardTitle>
          <div className="flex gap-2">
            <Badge variant={connected ? "default" : "secondary"}>
              {connected ? "Connected to OpenWebRX+" : "Connecting..."}
            </Badge>
            <Badge variant="outline">
              {centerFreq.toFixed(1)} MHz ± {(bandwidth/2).toFixed(1)} MHz
            </Badge>
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <div className="relative">
          <canvas
            ref={canvasRef}
            width={1024}
            height={height}
            className="w-full border border-gray-700 bg-black"
            style={{ imageRendering: 'pixelated' }}
          />
          
          {/* Frequency scale */}
          <div className="absolute bottom-0 left-0 right-0 flex justify-between text-xs text-gray-400 px-2">
            <span>{(centerFreq - bandwidth/2).toFixed(1)} MHz</span>
            <span className="font-bold">{centerFreq.toFixed(1)} MHz</span>
            <span>{(centerFreq + bandwidth/2).toFixed(1)} MHz</span>
          </div>
          
          {/* Power scale */}
          <div className="absolute top-0 right-2 text-xs text-gray-400">
            <div>0 dBm</div>
            <div className="mt-8">-60 dBm</div>
            <div className="mt-8">-120 dBm</div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
