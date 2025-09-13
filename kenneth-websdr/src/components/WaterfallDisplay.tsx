'use client';

import { useEffect, useRef } from 'react';

interface WaterfallDisplayProps {
  frequency: number; // Center frequency in MHz
  sampleRate?: number; // Sample rate in MSPS
  width?: number;
  height?: number;
  className?: string;
}

export default function WaterfallDisplay({
  frequency,
  sampleRate = 2.0,
  width = 800,
  height = 200,
  className = ""
}: WaterfallDisplayProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const waterfallDataRef = useRef<ImageData[]>([]);

  // Color mapping for signal strength (dB to RGB)
  const dbToColor = (db: number): [number, number, number] => {
    // Map -120dB to -20dB to blue->green->yellow->red
    const normalizedDb = Math.max(0, Math.min(1, (db + 120) / 100));

    if (normalizedDb < 0.25) {
      // Blue to cyan
      const t = normalizedDb * 4;
      return [0, Math.floor(t * 100), Math.floor(150 + t * 105)];
    } else if (normalizedDb < 0.5) {
      // Cyan to green
      const t = (normalizedDb - 0.25) * 4;
      return [0, Math.floor(100 + t * 155), Math.floor(255 - t * 255)];
    } else if (normalizedDb < 0.75) {
      // Green to yellow
      const t = (normalizedDb - 0.5) * 4;
      return [Math.floor(t * 255), 255, 0];
    } else {
      // Yellow to red
      const t = (normalizedDb - 0.75) * 4;
      return [255, Math.floor(255 - t * 255), 0];
    }
  };

  // Generate realistic spectrum line for waterfall
  const generateSpectrumLine = (centerFreq: number): number[] => {
    const bins = width;
    const freqSpan = sampleRate; // MHz
    const startFreq = centerFreq - freqSpan / 2;
    const spectrumLine: number[] = new Array(bins).fill(-115); // Noise floor

    // Add noise variations
    for (let i = 0; i < bins; i++) {
      spectrumLine[i] += (Math.random() - 0.5) * 8; // ±4dB noise
    }

    // Malta FM stations (if in range)
    if (centerFreq >= 88 && centerFreq <= 108) {
      const fmStations = [
        { freq: 89.7, strength: -45 },
        { freq: 91.0, strength: -52 },
        { freq: 103.7, strength: -38 },
        { freq: 105.5, strength: -48 }
      ];

      fmStations.forEach(station => {
        const freqBin = Math.round(((station.freq - startFreq) / freqSpan) * bins);
        if (freqBin >= 0 && freqBin < bins) {
          // FM signal with some bandwidth
          const bandwidthBins = Math.round((0.2 / freqSpan) * bins); // 200kHz
          const strength = station.strength + (Math.random() - 0.5) * 6;

          for (let i = -bandwidthBins/2; i <= bandwidthBins/2; i++) {
            const bin = freqBin + i;
            if (bin >= 0 && bin < bins) {
              const distance = Math.abs(i) / (bandwidthBins/2);
              const signalLevel = strength - Math.pow(distance, 1.5) * 35;
              spectrumLine[bin] = Math.max(spectrumLine[bin], signalLevel);
            }
          }
        }
      });
    }

    // Marine VHF signals
    if (centerFreq >= 156 && centerFreq <= 162) {
      const marineChannels = [
        { freq: 156.8, strength: -65, active: Math.random() > 0.7 }, // CH16 sometimes active
        { freq: 156.525, strength: -72, active: Math.random() > 0.95 }, // DSC rarely active
      ];

      marineChannels.forEach(channel => {
        if (!channel.active) return;

        const freqBin = Math.round(((channel.freq - startFreq) / freqSpan) * bins);
        if (freqBin >= 0 && freqBin < bins) {
          const bandwidthBins = Math.round((0.025 / freqSpan) * bins); // 25kHz
          const strength = channel.strength + (Math.random() - 0.5) * 10;

          for (let i = -bandwidthBins/2; i <= bandwidthBins/2; i++) {
            const bin = freqBin + i;
            if (bin >= 0 && bin < bins) {
              spectrumLine[bin] = Math.max(spectrumLine[bin], strength);
            }
          }
        }
      });
    }

    // Aviation band
    if (centerFreq >= 118 && centerFreq <= 137) {
      if (Math.random() > 0.8) { // Occasional aviation traffic
        const aviationFreq = 121.5 + (Math.random() - 0.5) * 16; // Random aviation freq
        const freqBin = Math.round(((aviationFreq - startFreq) / freqSpan) * bins);
        if (freqBin >= 0 && freqBin < bins) {
          const strength = -70 + (Math.random() - 0.5) * 20;
          const bandwidthBins = Math.round((0.025 / freqSpan) * bins);

          for (let i = -bandwidthBins/2; i <= bandwidthBins/2; i++) {
            const bin = freqBin + i;
            if (bin >= 0 && bin < bins) {
              spectrumLine[bin] = Math.max(spectrumLine[bin], strength);
            }
          }
        }
      }
    }

    // Add occasional weak digital signals
    if (Math.random() > 0.9) {
      const digitalFreq = startFreq + Math.random() * freqSpan;
      const freqBin = Math.round(((digitalFreq - startFreq) / freqSpan) * bins);
      if (freqBin >= 0 && freqBin < bins) {
        const strength = -90 + Math.random() * 15;
        const bandwidthBins = 3; // Narrow digital signal

        for (let i = -bandwidthBins; i <= bandwidthBins; i++) {
          const bin = freqBin + i;
          if (bin >= 0 && bin < bins) {
            spectrumLine[bin] = Math.max(spectrumLine[bin], strength);
          }
        }
      }
    }

    return spectrumLine;
  };

  const drawWaterfall = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    // Generate new spectrum line
    const spectrumLine = generateSpectrumLine(frequency);

    // Convert spectrum to color data
    const imageData = ctx.createImageData(width, 1);
    const data = imageData.data;

    for (let x = 0; x < width; x++) {
      const db = spectrumLine[x];
      const [r, g, b] = dbToColor(db);
      const index = x * 4;
      data[index] = r;     // Red
      data[index + 1] = g; // Green
      data[index + 2] = b; // Blue
      data[index + 3] = 255; // Alpha
    }

    // Store the line data
    waterfallDataRef.current.unshift(imageData);

    // Keep only the lines we can display
    if (waterfallDataRef.current.length > height) {
      waterfallDataRef.current = waterfallDataRef.current.slice(0, height);
    }

    // Clear canvas
    ctx.fillStyle = '#0f172a';
    ctx.fillRect(0, 0, width, height);

    // Draw all waterfall lines
    waterfallDataRef.current.forEach((lineData, index) => {
      ctx.putImageData(lineData, 0, index);
    });

    // Draw frequency markers at bottom
    ctx.fillStyle = '#64748b';
    ctx.font = '10px monospace';

    const freqSpan = sampleRate;
    const startFreq = frequency - freqSpan / 2;
    const freqMarkers = 5;

    for (let i = 0; i <= freqMarkers; i++) {
      const x = (i / freqMarkers) * width;
      const freq = startFreq + (i / freqMarkers) * freqSpan;
      ctx.fillText(`${freq.toFixed(1)}`, x - 15, height - 2);
    }

    // Draw time markers on right side
    const timeMarkers = [0, 30, 60, 90]; // seconds
    timeMarkers.forEach((seconds, index) => {
      const y = (seconds / 90) * height;
      if (y < height - 15) {
        ctx.fillText(`-${seconds}s`, width - 30, y + 3);
      }
    });
  };

  useEffect(() => {
    // Clear waterfall data when frequency changes
    waterfallDataRef.current = [];
  }, [frequency]);

  useEffect(() => {
    // Initial draw
    drawWaterfall();

    const interval = setInterval(drawWaterfall, 250); // 4 FPS for waterfall

    return () => clearInterval(interval);
  }, [frequency, sampleRate, width, height]);

  return (
    <canvas
      ref={canvasRef}
      width={width}
      height={height}
      className={className}
    />
  );
}