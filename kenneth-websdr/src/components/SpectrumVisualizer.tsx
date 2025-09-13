'use client';

import { useEffect, useRef } from 'react';

interface SpectrumVisualizerProps {
  frequency: number; // Center frequency in MHz
  sampleRate?: number; // Sample rate in MSPS
  width?: number;
  height?: number;
  className?: string;
}

interface SignalGenerator {
  freq: number; // Frequency in MHz
  strength: number; // Signal strength in dB
  bandwidth: number; // Signal bandwidth in kHz
  type: 'FM' | 'AM' | 'Digital' | 'CW' | 'Noise';
  name: string;
}

export default function SpectrumVisualizer({
  frequency,
  sampleRate = 2.0, // 2 MSPS default
  width = 800,
  height = 200,
  className = ""
}: SpectrumVisualizerProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  // Malta-specific signals and realistic RF environment
  const generateRealisticSignals = (centerFreq: number): SignalGenerator[] => {
    const signals: SignalGenerator[] = [];

    // Add noise floor (always present)
    signals.push({
      freq: centerFreq,
      strength: -110,
      bandwidth: sampleRate * 1000, // Full bandwidth noise
      type: 'Noise',
      name: 'Noise Floor'
    });

    // Malta FM Radio Stations (if in VHF range)
    if (centerFreq >= 88 && centerFreq <= 108) {
      const fmStations = [
        { freq: 89.7, name: 'Radio Malta', strength: -45 },
        { freq: 91.0, name: 'Calypso Radio', strength: -52 },
        { freq: 103.7, name: 'Magic Malta', strength: -38 },
        { freq: 105.5, name: 'RTK FM', strength: -48 }
      ];

      fmStations.forEach(station => {
        if (Math.abs(station.freq - centerFreq) < sampleRate) {
          signals.push({
            freq: station.freq,
            strength: station.strength + (Math.random() - 0.5) * 8, // ±4dB variation
            bandwidth: 200, // 200kHz FM channel
            type: 'FM',
            name: station.name
          });
        }
      });
    }

    // Marine VHF (if in marine band)
    if (centerFreq >= 156 && centerFreq <= 162) {
      const marineChannels = [
        { freq: 156.8, name: 'Marine CH16', strength: -65 },
        { freq: 156.525, name: 'DSC CH70', strength: -72 },
        { freq: 157.1, name: 'Marine CH21A', strength: -68 }
      ];

      marineChannels.forEach(channel => {
        if (Math.abs(channel.freq - centerFreq) < sampleRate) {
          signals.push({
            freq: channel.freq,
            strength: channel.strength + (Math.random() - 0.5) * 10,
            bandwidth: 25, // 25kHz marine channel
            type: 'FM',
            name: channel.name
          });
        }
      });
    }

    // Aviation band (if in aviation range)
    if (centerFreq >= 118 && centerFreq <= 137) {
      const aviationChannels = [
        { freq: 121.5, name: 'Aviation Guard', strength: -70 },
        { freq: 132.45, name: 'Malta Tower', strength: -58 }
      ];

      aviationChannels.forEach(channel => {
        if (Math.abs(channel.freq - centerFreq) < sampleRate) {
          signals.push({
            freq: channel.freq,
            strength: channel.strength + (Math.random() - 0.5) * 12,
            bandwidth: 25, // 25kHz aviation channel
            type: 'AM',
            name: channel.name
          });
        }
      });
    }

    // Add some weak digital signals
    if (Math.random() > 0.7) {
      signals.push({
        freq: centerFreq + (Math.random() - 0.5) * sampleRate,
        strength: -85 + Math.random() * 20,
        bandwidth: 12.5,
        type: 'Digital',
        name: 'Digital Signal'
      });
    }

    return signals;
  };

  const drawSpectrum = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    // Clear canvas with dark background
    ctx.fillStyle = '#0f172a';
    ctx.fillRect(0, 0, width, height);

    // Generate realistic signal environment
    const signals = generateRealisticSignals(frequency);

    // Create frequency bins
    const bins = width;
    const freqSpan = sampleRate; // MHz
    const startFreq = frequency - freqSpan / 2;

    // Calculate spectrum data
    const spectrumData: number[] = new Array(bins).fill(-120); // Start with very low noise floor

    signals.forEach(signal => {
      const signalFreq = signal.freq;
      const centerBin = Math.round(((signalFreq - startFreq) / freqSpan) * bins);
      const bandwidthBins = Math.round((signal.bandwidth / 1000 / freqSpan) * bins);

      if (signal.type === 'Noise') {
        // Add noise across all bins
        for (let i = 0; i < bins; i++) {
          spectrumData[i] = Math.max(spectrumData[i], signal.strength + (Math.random() - 0.5) * 6);
        }
      } else {
        // Add signal peak with realistic shape
        const peakStrength = signal.strength;
        const halfBandwidth = bandwidthBins / 2;

        for (let i = -halfBandwidth; i <= halfBandwidth; i++) {
          const bin = centerBin + i;
          if (bin >= 0 && bin < bins) {
            // Create realistic signal shape (raised cosine-ish)
            const normalizedDist = Math.abs(i) / halfBandwidth;
            let signalLevel;

            switch (signal.type) {
              case 'FM':
                // FM has characteristic shape with some splatter
                signalLevel = peakStrength - Math.pow(normalizedDist, 1.5) * 40 + (Math.random() - 0.5) * 3;
                break;
              case 'AM':
                // AM has sharper cutoff
                signalLevel = peakStrength - Math.pow(normalizedDist, 3) * 50 + (Math.random() - 0.5) * 2;
                break;
              case 'Digital':
                // Digital has sharp rectangular-ish shape
                signalLevel = normalizedDist < 0.8 ? peakStrength - 5 : peakStrength - 40;
                signalLevel += (Math.random() - 0.5) * 4;
                break;
              case 'CW':
                // CW is very narrow
                signalLevel = normalizedDist < 0.1 ? peakStrength : peakStrength - 60;
                break;
              default:
                signalLevel = peakStrength - normalizedDist * 30;
            }

            spectrumData[bin] = Math.max(spectrumData[bin], signalLevel);
          }
        }
      }
    });

    // Draw spectrum with realistic colors
    ctx.strokeStyle = '#10b981'; // Green for main spectrum
    ctx.lineWidth = 1;
    ctx.beginPath();

    for (let i = 0; i < bins; i++) {
      const dbValue = spectrumData[i];
      // Convert dB to screen Y coordinate (-120dB to -20dB range)
      const normalizedValue = Math.max(0, Math.min(1, (dbValue + 120) / 100));
      const y = height - (normalizedValue * height * 0.9 + height * 0.05);

      if (i === 0) {
        ctx.moveTo(i, y);
      } else {
        ctx.lineTo(i, y);
      }
    }
    ctx.stroke();

    // Add signal strength markers and labels
    ctx.fillStyle = '#64748b';
    ctx.font = '10px monospace';

    // Draw dB scale on the left
    const dbLevels = [-40, -60, -80, -100];
    dbLevels.forEach(db => {
      const y = height - ((db + 120) / 100 * height * 0.9 + height * 0.05);
      ctx.fillText(`${db}dB`, 5, y - 2);

      // Draw grid line
      ctx.strokeStyle = '#1e293b';
      ctx.lineWidth = 0.5;
      ctx.beginPath();
      ctx.moveTo(40, y);
      ctx.lineTo(width, y);
      ctx.stroke();
    });

    // Draw frequency scale at bottom
    ctx.fillStyle = '#64748b';
    const freqMarkers = 5;
    for (let i = 0; i <= freqMarkers; i++) {
      const x = (i / freqMarkers) * width;
      const freq = startFreq + (i / freqMarkers) * freqSpan;
      ctx.fillText(`${freq.toFixed(1)}`, x - 15, height - 5);
    }
  };

  useEffect(() => {
    // Initial draw
    drawSpectrum();

    const interval = setInterval(drawSpectrum, 200); // 5 FPS for realistic update rate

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