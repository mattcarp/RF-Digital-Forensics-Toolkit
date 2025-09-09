/**
 * Kenneth Mock Data Generator
 * Realistic RF signal simulation for testing without hardware
 * YOLO MODE: Maximum realism, maximum fun!
 */

export interface Signal {
  frequency: number;
  bandwidth: number;
  strength: number;
  modulation: 'AM' | 'FM' | 'NFM' | 'USB' | 'LSB' | 'CW' | 'DIGITAL';
  label: string;
  active: boolean;
  distress?: boolean;
  emotionLevel?: number; // 0-100 stress level
}

export interface WaterfallData {
  spectrum: Float32Array;
  timestamp: number;
  signals: Signal[];
}

export class MockDataGenerator {
  private time = 0;
  private maritimeChannels = [
    { freq: 156.025, label: 'CH60', modulation: 'NFM' as const },
    { freq: 156.050, label: 'CH01', modulation: 'NFM' as const },
    { freq: 156.300, label: 'CH06', modulation: 'NFM' as const }, // Ship-to-ship
    { freq: 156.375, label: 'CH67', modulation: 'NFM' as const },
    { freq: 156.525, label: 'CH70', modulation: 'DIGITAL' as const }, // DSC
    { freq: 156.650, label: 'CH13', modulation: 'NFM' as const }, // Navigation safety
    { freq: 156.800, label: 'CH16', modulation: 'NFM' as const }, // Distress & calling
    { freq: 161.975, label: 'AIS1', modulation: 'DIGITAL' as const },
    { freq: 162.025, label: 'AIS2', modulation: 'DIGITAL' as const },
  ];
  
  private aviationFreqs = [
    { freq: 121.500, label: 'GUARD', modulation: 'AM' as const }, // Emergency
    { freq: 118.100, label: 'TOWER', modulation: 'AM' as const },
    { freq: 125.850, label: 'APPROACH', modulation: 'AM' as const },
  ];
  
  private activeTransmissions: Map<string, {
    startTime: number;
    duration: number;
    strength: number;
    emotionLevel: number;
  }> = new Map();
  
  constructor(private fftSize = 2048, private sampleRate = 2048000) {}
  
  /**
   * Generate realistic spectrum data with maritime signals
   */
  generateSpectrum(centerFreq: number, bandwidth: number): WaterfallData {
    this.time += 0.016; // 60fps
    const spectrum = new Float32Array(this.fftSize);
    const signals: Signal[] = [];
    
    // Add noise floor
    for (let i = 0; i < this.fftSize; i++) {
      spectrum[i] = -110 + (Math.random() - 0.5) * 10; // -110 dBm noise floor
    }
    
    // Calculate frequency range
    const startFreq = centerFreq - bandwidth / 2;
    const endFreq = centerFreq + bandwidth / 2;
    const freqPerBin = bandwidth / this.fftSize;
    
    // Update active transmissions
    this.updateTransmissions();
    
    // Add maritime signals
    for (const channel of this.maritimeChannels) {
      if (channel.freq >= startFreq && channel.freq <= endFreq) {
        const active = this.isChannelActive(channel.label);
        
        if (active) {
          const binIndex = Math.floor((channel.freq - startFreq) / freqPerBin);
          const transmission = this.activeTransmissions.get(channel.label);
          const strength = transmission?.strength || -60;
          const emotionLevel = transmission?.emotionLevel || 10;
          
          // Add signal to spectrum
          this.addSignalToSpectrum(spectrum, binIndex, strength, 
            channel.modulation === 'NFM' ? 12.5 : 25);
          
          signals.push({
            frequency: channel.freq,
            bandwidth: channel.modulation === 'NFM' ? 12.5 : 25,
            strength,
            modulation: channel.modulation,
            label: channel.label,
            active: true,
            distress: channel.label === 'CH16' && emotionLevel > 70,
            emotionLevel
          });
        }
      }
    }
    
    // Add aviation signals
    for (const freq of this.aviationFreqs) {
      if (freq.freq >= startFreq && freq.freq <= endFreq) {
        const active = Math.random() > 0.8; // 20% chance of activity
        
        if (active) {
          const binIndex = Math.floor((freq.freq - startFreq) / freqPerBin);
          const strength = -50 - Math.random() * 30;
          
          this.addSignalToSpectrum(spectrum, binIndex, strength, 25);
          
          signals.push({
            frequency: freq.freq,
            bandwidth: 25,
            strength,
            modulation: freq.modulation,
            label: freq.label,
            active: true,
            distress: freq.label === 'GUARD' && Math.random() > 0.95
          });
        }
      }
    }
    
    // Add some interference
    if (Math.random() > 0.95) {
      const interferenceFreq = startFreq + Math.random() * bandwidth;
      const binIndex = Math.floor((interferenceFreq - startFreq) / freqPerBin);
      this.addWideNoise(spectrum, binIndex, -40, 100);
    }
    
    // Add pagers/data bursts
    if (Math.random() > 0.9) {
      const burstFreq = startFreq + Math.random() * bandwidth;
      const binIndex = Math.floor((burstFreq - startFreq) / freqPerBin);
      this.addDataBurst(spectrum, binIndex, -30);
    }
    
    return {
      spectrum,
      timestamp: Date.now(),
      signals
    };
  }
  
  /**
   * Update active transmissions with realistic patterns
   */
  private updateTransmissions() {
    // Check for new transmissions
    if (Math.random() > 0.98) { // 2% chance per frame
      const channel = this.maritimeChannels[
        Math.floor(Math.random() * this.maritimeChannels.length)
      ];
      
      if (!this.activeTransmissions.has(channel.label)) {
        // Simulate different types of transmissions
        let duration = 2 + Math.random() * 10; // 2-12 seconds
        let emotionLevel = 10 + Math.random() * 30; // Normal stress
        
        // Channel 16 distress simulation
        if (channel.label === 'CH16' && Math.random() > 0.95) {
          duration = 15 + Math.random() * 30; // Longer transmission
          emotionLevel = 70 + Math.random() * 30; // High stress!
        }
        
        this.activeTransmissions.set(channel.label, {
          startTime: this.time,
          duration,
          strength: -40 - Math.random() * 40,
          emotionLevel
        });
      }
    }
    
    // Remove finished transmissions
    for (const [label, transmission] of this.activeTransmissions.entries()) {
      if (this.time - transmission.startTime > transmission.duration) {
        this.activeTransmissions.delete(label);
      }
    }
  }
  
  private isChannelActive(label: string): boolean {
    return this.activeTransmissions.has(label);
  }
  
  private addSignalToSpectrum(
    spectrum: Float32Array, 
    centerBin: number, 
    strength: number, 
    bandwidthKHz: number
  ) {
    const binWidth = this.sampleRate / this.fftSize / 1000; // kHz per bin
    const numBins = Math.floor(bandwidthKHz / binWidth);
    
    for (let i = -numBins / 2; i < numBins / 2; i++) {
      const bin = Math.floor(centerBin + i);
      if (bin >= 0 && bin < spectrum.length) {
        // Gaussian shape for realistic signal
        const rolloff = Math.exp(-Math.pow(i / (numBins / 4), 2));
        spectrum[bin] = Math.max(spectrum[bin], strength * rolloff);
      }
    }
  }
  
  private addWideNoise(
    spectrum: Float32Array,
    centerBin: number,
    strength: number,
    widthBins: number
  ) {
    for (let i = -widthBins / 2; i < widthBins / 2; i++) {
      const bin = Math.floor(centerBin + i);
      if (bin >= 0 && bin < spectrum.length) {
        spectrum[bin] = Math.max(spectrum[bin], strength + Math.random() * 10);
      }
    }
  }
  
  private addDataBurst(
    spectrum: Float32Array,
    centerBin: number,
    strength: number
  ) {
    // Digital signal - flat top with sharp edges
    for (let i = -2; i <= 2; i++) {
      const bin = Math.floor(centerBin + i);
      if (bin >= 0 && bin < spectrum.length) {
        spectrum[bin] = strength;
      }
    }
  }
  
  /**
   * Generate IQ samples for SDR simulation
   */
  generateIQSamples(numSamples: number): { I: Float32Array; Q: Float32Array } {
    const I = new Float32Array(numSamples);
    const Q = new Float32Array(numSamples);
    
    // Generate complex baseband signal
    for (let i = 0; i < numSamples; i++) {
      const sample = { real: 0, imag: 0 };
      
      // Add active signals
      for (const [label, transmission] of this.activeTransmissions.entries()) {
        const channel = this.maritimeChannels.find(ch => ch.label === label);
        if (channel) {
          const freq = (channel.freq - 156.8) * 1e6; // Offset from center
          const phase = 2 * Math.PI * freq * i / this.sampleRate;
          const amplitude = Math.pow(10, transmission.strength / 20);
          
          // Add modulation
          if (channel.modulation === 'NFM') {
            // Simple FM modulation
            const modIndex = Math.sin(2 * Math.PI * 1000 * i / this.sampleRate);
            sample.real += amplitude * Math.cos(phase + modIndex);
            sample.imag += amplitude * Math.sin(phase + modIndex);
          } else {
            // AM or digital
            sample.real += amplitude * Math.cos(phase);
            sample.imag += amplitude * Math.sin(phase);
          }
        }
      }
      
      // Add noise
      sample.real += (Math.random() - 0.5) * 0.001;
      sample.imag += (Math.random() - 0.5) * 0.001;
      
      I[i] = sample.real;
      Q[i] = sample.imag;
    }
    
    return { I, Q };
  }
  
  /**
   * Generate maritime scenario data
   */
  generateScenario(type: 'normal' | 'distress' | 'busy' | 'quiet' = 'normal') {
    switch (type) {
      case 'distress':
        // Simulate distress scenario on CH16
        this.activeTransmissions.set('CH16', {
          startTime: this.time,
          duration: 60, // 1 minute emergency
          strength: -20, // Strong signal
          emotionLevel: 95 // Extreme stress
        });
        break;
        
      case 'busy':
        // Multiple simultaneous transmissions
        ['CH06', 'CH13', 'CH16', 'AIS1', 'AIS2'].forEach(label => {
          this.activeTransmissions.set(label, {
            startTime: this.time + Math.random() * 2,
            duration: 5 + Math.random() * 10,
            strength: -40 - Math.random() * 30,
            emotionLevel: 20 + Math.random() * 30
          });
        });
        break;
        
      case 'quiet':
        // Clear all transmissions
        this.activeTransmissions.clear();
        break;
        
      default:
        // Normal maritime traffic pattern
        if (Math.random() > 0.7) {
          const channels = ['CH06', 'CH13', 'CH16'];
          const selected = channels[Math.floor(Math.random() * channels.length)];
          this.activeTransmissions.set(selected, {
            startTime: this.time,
            duration: 3 + Math.random() * 7,
            strength: -50 - Math.random() * 30,
            emotionLevel: 15 + Math.random() * 25
          });
        }
    }
  }
}

// Export singleton instance
export const mockDataGenerator = new MockDataGenerator();
