#!/usr/bin/env python3
"""
True Intelligibility Analyzer for RF Captures
Measures actual speech intelligibility, not just signal strength
"""

import numpy as np
import wave
from scipy import signal
from scipy.fft import fft, fftfreq
import os

class IntelligibilityAnalyzer:
    """Analyze if captured audio contains intelligible human speech"""
    
    def __init__(self):
        # Human speech characteristics
        self.speech_fund_freq_range = (85, 255)  # Hz - fundamental frequency
        self.speech_formant_range = (300, 3400)  # Hz - main speech energy
        self.vad_energy_threshold = 0.01  # Voice activity detection
        
    def analyze_audio_file(self, audio_file):
        """Analyze a WAV file for speech intelligibility"""
        try:
            # Read audio
            with wave.open(audio_file, 'r') as wav:
                frames = wav.readframes(wav.getnframes())
                audio_data = np.frombuffer(frames, dtype=np.int16)
                sample_rate = wav.getframerate()
            
            # Normalize
            audio_norm = audio_data / np.max(np.abs(audio_data) + 1)
            
            # Multiple intelligibility metrics
            metrics = {
                'has_speech_frequencies': self._check_speech_frequencies(audio_norm, sample_rate),
                'voice_activity_ratio': self._calculate_vad_ratio(audio_norm),
                'snr_estimate': self._estimate_snr(audio_norm),
                'zero_crossing_rate': self._calculate_zcr(audio_norm),
                'spectral_entropy': self._calculate_spectral_entropy(audio_norm, sample_rate),
                'formant_clarity': self._check_formant_structure(audio_norm, sample_rate)
            }
            
            # Calculate overall intelligibility score (0-100)
            score = self._calculate_intelligibility_score(metrics)
            
            return {
                'intelligibility_score': score,
                'classification': self._classify_intelligibility(score),
                'metrics': metrics,
                'recommendation': self._get_recommendation(score, metrics)
            }
            
        except Exception as e:
            return {
                'intelligibility_score': 0,
                'classification': 'ERROR',
                'error': str(e)
            }
    
    def _check_speech_frequencies(self, audio, sample_rate):
        """Check if audio contains typical speech frequencies"""
        # FFT to frequency domain
        n = len(audio)
        yf = fft(audio)
        xf = fftfreq(n, 1/sample_rate)[:n//2]
        power = 2.0/n * np.abs(yf[0:n//2])
        
        # Check power in speech range
        speech_indices = np.where((xf >= self.speech_formant_range[0]) & 
                                 (xf <= self.speech_formant_range[1]))[0]
        
        if len(speech_indices) > 0:
            speech_power = np.mean(power[speech_indices])
            total_power = np.mean(power)
            
            # Speech should dominate the spectrum
            return speech_power / (total_power + 1e-10) > 0.3
        return False
    
    def _calculate_vad_ratio(self, audio):
        """Calculate ratio of frames with voice activity"""
        frame_length = 1024
        hop_length = 512
        
        # Energy-based VAD
        energy = []
        for i in range(0, len(audio) - frame_length, hop_length):
            frame = audio[i:i+frame_length]
            frame_energy = np.sum(frame ** 2) / frame_length
            energy.append(frame_energy)
        
        energy = np.array(energy)
        threshold = np.mean(energy) * 0.5
        
        # Ratio of high-energy frames
        voice_frames = np.sum(energy > threshold)
        return voice_frames / len(energy) if len(energy) > 0 else 0
    
    def _estimate_snr(self, audio):
        """Estimate signal-to-noise ratio"""
        # Simple SNR estimation using high vs low energy frames
        frame_length = 1024
        energies = []
        
        for i in range(0, len(audio) - frame_length, frame_length):
            frame = audio[i:i+frame_length]
            energies.append(np.var(frame))
        
        if len(energies) > 0:
            energies = np.array(energies)
            # Assume lowest 20% is noise, highest 20% is signal
            noise_level = np.percentile(energies, 20)
            signal_level = np.percentile(energies, 80)
            
            if noise_level > 0:
                snr = 10 * np.log10(signal_level / noise_level)
                return max(0, min(30, snr))  # Clip to reasonable range
        return 0
    
    def _calculate_zcr(self, audio):
        """Calculate zero crossing rate (indicates speech vs noise)"""
        # Speech has moderate ZCR, pure noise has high ZCR
        zero_crossings = np.sum(np.abs(np.diff(np.sign(audio)))) / 2
        zcr = zero_crossings / len(audio)
        
        # Speech typically 0.02-0.05, return score based on this
        if 0.02 <= zcr <= 0.05:
            return 1.0
        elif zcr < 0.02:
            return 0.5  # Too low, might be tonal
        else:
            return max(0, 1.0 - (zcr - 0.05) * 10)  # Too high, likely noise
    
    def _calculate_spectral_entropy(self, audio, sample_rate):
        """Calculate spectral entropy (organized speech vs random noise)"""
        # Lower entropy = more organized (speech), higher = random (noise)
        nperseg = min(1024, len(audio) // 4)
        freqs, psd = signal.periodogram(audio, sample_rate, nperseg=nperseg)
        
        # Normalize PSD
        psd_norm = psd / np.sum(psd)
        
        # Calculate entropy
        entropy = -np.sum(psd_norm * np.log2(psd_norm + 1e-10))
        max_entropy = np.log2(len(psd_norm))
        
        # Return inverted normalized entropy (higher = more speech-like)
        return 1.0 - (entropy / max_entropy)
    
    def _check_formant_structure(self, audio, sample_rate):
        """Check for formant structure typical of speech"""
        # Use LPC to find formants
        try:
            # Simple formant detection using spectral peaks
            nperseg = min(2048, len(audio) // 2)
            freqs, psd = signal.periodogram(audio, sample_rate, nperseg=nperseg)
            
            # Find peaks in speech frequency range
            speech_range = (freqs >= 200) & (freqs <= 4000)
            speech_psd = psd[speech_range]
            
            if len(speech_psd) > 0:
                # Look for distinct peaks (formants)
                peaks, _ = signal.find_peaks(speech_psd, height=np.max(speech_psd)*0.1)
                
                # Good speech has 3-5 clear formants
                if 2 <= len(peaks) <= 6:
                    return 1.0
                elif len(peaks) > 0:
                    return 0.5
            return 0.0
        except:
            return 0.0
    
    def _calculate_intelligibility_score(self, metrics):
        """Combine metrics into overall intelligibility score 0-100"""
        weights = {
            'has_speech_frequencies': 20,
            'voice_activity_ratio': 20,
            'snr_estimate': 25,  # SNR is critical
            'zero_crossing_rate': 10,
            'spectral_entropy': 15,
            'formant_clarity': 10
        }
        
        score = 0
        for metric, weight in weights.items():
            if metric == 'snr_estimate':
                # SNR already in 0-30 range, normalize to 0-1
                value = metrics.get(metric, 0) / 30
            elif metric == 'has_speech_frequencies':
                value = 1.0 if metrics.get(metric, False) else 0.0
            else:
                value = metrics.get(metric, 0)
            
            score += value * weight
        
        return min(100, max(0, score))
    
    def _classify_intelligibility(self, score):
        """Classify intelligibility based on score"""
        if score >= 70:
            return "EXCELLENT - Clear speech"
        elif score >= 50:
            return "GOOD - Intelligible with some noise"
        elif score >= 30:
            return "FAIR - Partially intelligible"
        elif score >= 15:
            return "POOR - Mostly unintelligible"
        else:
            return "UNINTELLIGIBLE - No clear speech"
    
    def _get_recommendation(self, score, metrics):
        """Recommend processing based on analysis"""
        if score >= 70:
            return "Ready for transcription"
        elif score >= 30:
            return "Process with ElevenLabs Audio Isolation first"
        elif metrics.get('voice_activity_ratio', 0) > 0.1:
            return "Heavy noise reduction needed - try ElevenLabs"
        else:
            return "No speech detected - may be data or empty carrier"

def analyze_captures():
    """Analyze all captured mission files"""
    import glob
    
    analyzer = IntelligibilityAnalyzer()
    captures = glob.glob("/tmp/MISSION_*.wav")
    
    print("\n" + "="*60)
    print("📊 TRUE INTELLIGIBILITY ANALYSIS")
    print("="*60)
    
    results = []
    
    for capture in captures:
        name = os.path.basename(capture).replace("MISSION_", "").split("_202")[0]
        print(f"\n🎯 Analyzing: {name}")
        
        result = analyzer.analyze_audio_file(capture)
        score = result['intelligibility_score']
        
        print(f"   Score: {score:.1f}/100")
        print(f"   Classification: {result['classification']}")
        if 'recommendation' in result:
            print(f"   Recommendation: {result['recommendation']}")
        if 'error' in result:
            print(f"   Error: {result['error']}")
        
        if 'metrics' in result:
            m = result['metrics']
            print(f"   Speech Frequencies: {'YES' if m.get('has_speech_frequencies') else 'NO'}")
            print(f"   Voice Activity: {m.get('voice_activity_ratio', 0)*100:.1f}%")
            print(f"   SNR Estimate: {m.get('snr_estimate', 0):.1f} dB")
        
        results.append((name, score, result))
    
    # Summary
    print("\n" + "="*60)
    print("📋 SUMMARY - FILES READY FOR INTELLIGENCE EXTRACTION:")
    print("="*60)
    
    # Sort by score
    results.sort(key=lambda x: x[1], reverse=True)
    
    for name, score, result in results:
        if score >= 30:
            print(f"✅ {name}: {score:.1f}/100 - {result['recommendation']}")
        else:
            print(f"❌ {name}: {score:.1f}/100 - {result['classification']}")
    
    return results

if __name__ == "__main__":
    analyze_captures()