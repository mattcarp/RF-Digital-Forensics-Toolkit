'use client';

import { useEffect, useRef, useState } from 'react';
import { Activity, AlertTriangle } from 'lucide-react';

interface WaterfallProps {
  width?: number;
  height?: number;
  centerFreq: number;
  bandwidth: number;
}

export default function Waterfall({ 
  width = 1024, 
  height = 400,
  centerFreq = 103.7,
  bandwidth = 2.0 
}: WaterfallProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [isConnected, setIsConnected] = useState(false);
  const animationRef = useRef<number>(0);
  const waterfallData = useRef<Uint8ClampedArray[]>([]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    // Initialize with black background
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, width, height);

    // Start demo animation if no hardware connected
    const animate = () => {
      if (!isConnected) {
        // Generate demo spectrum data
        const spectrumLine = new Uint8ClampedArray(width * 4);
        
        for (let i = 0; i < width; i++) {
          // Create some demo peaks
          let intensity = Math.random() * 30;
          
          // Add some stronger signals at specific frequencies
          const relativePos = i / width;
          if (Math.abs(relativePos - 0.3) < 0.02) intensity += 150;
          if (Math.abs(relativePos - 0.7) < 0.01) intensity += 180;
          if (Math.abs(relativePos - 0.5) < 0.03) intensity += 100;
          
          // Add noise floor
          intensity = Math.max(20, Math.min(255, intensity));
          
          // Convert to color (blue -> cyan -> yellow -> red)
          const idx = i * 4;
          if (intensity < 64) {
            // Black to blue
            spectrumLine[idx] = 0;
            spectrumLine[idx + 1] = 0;
            spectrumLine[idx + 2] = intensity * 4;
          } else if (intensity < 128) {
            // Blue to cyan
            const t = (intensity - 64) / 64;
            spectrumLine[idx] = 0;
            spectrumLine[idx + 1] = t * 255;
            spectrumLine[idx + 2] = 255;
          } else if (intensity < 192) {
            // Cyan to yellow
            const t = (intensity - 128) / 64;
            spectrumLine[idx] = t * 255;
            spectrumLine[idx + 1] = 255;
            spectrumLine[idx + 2] = 255 - t * 255;
          } else {
            // Yellow to red
            const t = (intensity - 192) / 63;
            spectrumLine[idx] = 255;
            spectrumLine[idx + 1] = 255 - t * 255;
            spectrumLine[idx + 2] = 0;
          }
          spectrumLine[idx + 3] = 255; // Alpha
        }

        // Shift existing data down
        const imageData = ctx.getImageData(0, 0, width, height - 1);
        ctx.putImageData(imageData, 0, 1);

        // Draw new line at top
        const newLine = new ImageData(spectrumLine, width, 1);
        ctx.putImageData(newLine, 0, 0);
      }

      animationRef.current = requestAnimationFrame(animate);
    };

    // Start animation
    animate();

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, [width, height, isConnected]);

  return (
    <div className="relative">
      {/* Frequency Scale */}
      <div className="absolute top-0 left-0 right-0 h-8 bg-gray-900/80 backdrop-blur flex items-center justify-between px-2 text-xs text-gray-400">
        <span>{(centerFreq - bandwidth/2).toFixed(1)} MHz</span>
        <span className="font-bold text-white">{centerFreq.toFixed(1)} MHz</span>
        <span>{(centerFreq + bandwidth/2).toFixed(1)} MHz</span>
      </div>

      {/* Canvas */}
      <canvas
        ref={canvasRef}
        width={width}
        height={height}
        className="w-full border border-gray-800 bg-black"
        style={{ imageRendering: 'pixelated' }}
      />

      {/* Power Scale */}
      <div className="absolute top-8 right-2 bottom-0 w-12 flex flex-col justify-between text-xs text-gray-400">
        <span>0 dB</span>
        <span>-30 dB</span>
        <span>-60 dB</span>
        <span>-90 dB</span>
        <span>-120 dB</span>
      </div>

      {/* Status Indicator */}
      <div className="absolute top-10 left-2 flex items-center gap-2 bg-gray-900/80 backdrop-blur px-2 py-1 rounded">
        {isConnected ? (
          <>
            <Activity className="w-4 h-4 text-green-500" />
            <span className="text-xs text-green-500">Live</span>
          </>
        ) : (
          <>
            <AlertTriangle className="w-4 h-4 text-yellow-500" />
            <span className="text-xs text-yellow-500">Demo Mode</span>
          </>
        )}
      </div>

      {/* Mission Mode Indicator */}
      <div className="absolute bottom-2 left-2 bg-gray-900/80 backdrop-blur px-2 py-1 rounded">
        <div className="text-xs">
          <span className="text-red-500">● Threat Detection</span>
          <span className="mx-2 text-gray-600">|</span>
          <span className="text-blue-500">● Distress Monitoring</span>
        </div>
      </div>
    </div>
  );
}
