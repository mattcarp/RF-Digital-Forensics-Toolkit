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

  // Generate realistic spectrum line for waterfall with Malta maritime enhancements
  const generateSpectrumLine = (centerFreq: number): number[] => {
    const bins = width;
    const freqSpan = sampleRate; // MHz
    const startFreq = centerFreq - freqSpan / 2;
    const spectrumLine: number[] = new Array(bins).fill(-115); // Noise floor

    // Diurnal variation: slightly better propagation / lower noise at night
    const hours = new Date().getHours();
    const nightFactor = (hours >= 20 || hours < 6) ? 1.5 : 1.0;

    // Simulated weather effect (randomized per minute) influencing noise and signal strength
    const weatherSeed = Math.floor(Date.now() / 60000); // changes each minute
    const weatherTypeIndex = weatherSeed % 5; // 5 pseudo states
    // Map to conditions
    const weatherProfiles = [
      { name: 'Calm', noiseDelta: 0, signalBoost: 0 },
      { name: 'Windy', noiseDelta: 2, signalBoost: -2 },
      { name: 'Haze', noiseDelta: 1, signalBoost: 1 },
      { name: 'Storm', noiseDelta: 4, signalBoost: 3 },
      { name: 'Clear', noiseDelta: -2, signalBoost: 2 }
    ];
    const weather = weatherProfiles[weatherTypeIndex];

    // Add noise variations
    for (let i = 0; i < bins; i++) {
      spectrumLine[i] += (Math.random() - 0.5) * 8 + weather.noiseDelta; // ±4dB noise + weather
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

    // Marine VHF signals with Malta-specific modeling
    if (centerFreq >= 156 && centerFreq <= 163) {
      // Core monitored channels
      const marineChannels = [
        { freq: 156.8, base: -70, activity: 0.55, bandwidth: 0.025 },   // CH16 Distress
        { freq: 156.525, base: -80, activity: 0.08, bandwidth: 0.01 },  // DSC CH70 narrow bursts
        { freq: 156.3, base: -78, activity: 0.18, bandwidth: 0.025 },   // SAR / Working
        { freq: 156.7, base: -76, activity: 0.22, bandwidth: 0.025 },   // Coast Guard
        { freq: 156.75, base: -74, activity: 0.25, bandwidth: 0.025 },  // Grand Harbour VTS
        { freq: 156.85, base: -79, activity: 0.15, bandwidth: 0.025 },  // Ferry Ops
        { freq: 161.975, base: -82, activity: 0.4, bandwidth: 0.010 },  // AIS 1 (digital bursts)
        { freq: 162.025, base: -82, activity: 0.4, bandwidth: 0.010 }   // AIS 2
      ];

      marineChannels.forEach(ch => {
        // Activity influenced by day/night (slightly more traffic daytime except DSC/AIS constant)
        const diurnalFactor = (hours >= 7 && hours <= 19) ? 1.0 : 0.8;
        const effectiveActivity = ch.activity * diurnalFactor * (ch.freq === 156.8 ? 1.2 : 1.0);
        if (Math.random() < effectiveActivity) {
          const freqBin = Math.round(((ch.freq - startFreq) / freqSpan) * bins);
          const bandwidthBins = Math.max(2, Math.round((ch.bandwidth / freqSpan) * bins));
          const peakStrength = (ch.base + weather.signalBoost + (Math.random() * 6 - 3)) / (1/nightFactor);

          for (let i = -bandwidthBins/2; i <= bandwidthBins/2; i++) {
            const bin = freqBin + i;
            if (bin >= 0 && bin < bins) {
              const distance = Math.abs(i) / (bandwidthBins/2);
              const shaping = ch.bandwidth < 0.015 ? Math.pow(distance, 2.2) * 20 : Math.pow(distance, 1.4) * 30;
              const level = peakStrength - shaping;
              spectrumLine[bin] = Math.max(spectrumLine[bin], level);
            }
          }

          // Add DSC/AIS burst spikes (short, strong narrow lines)
          if (ch.freq === 156.525 || ch.freq === 161.975 || ch.freq === 162.025) {
            if (Math.random() > 0.7) {
              const spikeOffset = Math.round(Math.random() * 2 - 1);
              const spikeBin = freqBin + spikeOffset;
              if (spikeBin >= 0 && spikeBin < bins) {
                spectrumLine[spikeBin] = Math.max(spectrumLine[spikeBin], peakStrength + 8);
              }
            }
          }
        }
      });

      // Rare emergency flares: sudden strong Channel 16 or SAR spikes (visual highlight)
      if (Math.random() > 0.995) {
        const ch16Bin = Math.round(((156.8 - startFreq) / freqSpan) * bins);
        if (ch16Bin >= 0 && ch16Bin < bins) {
          spectrumLine[ch16Bin] = -40 + (Math.random() * 5 - 2.5); // Very strong
        }
      }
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

    // Add occasional weak digital or beacon signals (EPIRB test, etc.)
    if (Math.random() > 0.93) {
      const digitalFreq = startFreq + Math.random() * freqSpan;
      const freqBin = Math.round(((digitalFreq - startFreq) / freqSpan) * bins);
      if (freqBin >= 0 && freqBin < bins) {
        const strength = -95 + Math.random() * 20;
        const bandwidthBins = 2 + Math.round(Math.random() * 2); // Very narrow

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

    // Highlight Channel 16 & DSC if visible
    const highlightFreqs: { freq: number; color: string; label: string }[] = [
      { freq: 156.8, color: '#ef4444', label: 'CH16' },
      { freq: 156.525, color: '#3b82f6', label: 'CH70' },
      { freq: 161.975, color: '#8b5cf6', label: 'AIS1' },
      { freq: 162.025, color: '#8b5cf6', label: 'AIS2' }
    ];

    highlightFreqs.forEach(hf => {
      if (hf.freq >= startFreq && hf.freq <= startFreq + freqSpan) {
        const x = ((hf.freq - startFreq) / freqSpan) * width;
        ctx.strokeStyle = hf.color;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, height);
        ctx.stroke();
        ctx.fillStyle = hf.color;
        ctx.font = '9px monospace';
        ctx.fillText(hf.label, x + 2, 10);
      }
    });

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