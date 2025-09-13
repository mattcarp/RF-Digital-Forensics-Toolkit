#!/usr/bin/env python3
"""
RF Analyst Agent - Signal Analysis Specialist
Part of the RF Digital Forensics Toolkit
Specializes in signal classification, modulation analysis, and fingerprinting
"""

import numpy as np
import scipy.signal as signal
import logging
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('RFAnalystAgent')

@dataclass
class SignalCharacteristics:
    """Detailed RF signal characteristics"""
    center_frequency: float
    bandwidth: float
    sample_rate: float
    modulation_type: str
    signal_strength_dbm: float
    snr_db: float
    peak_frequency: float
    spectral_peaks: List[float]
    phase_noise: float
    frequency_stability: float
    timestamp: datetime
    device_fingerprint: Optional[str] = None

class RFAnalystAgent:
    """Specialized agent for RF signal analysis and classification"""
    
    def __init__(self):
        self.known_protocols = self._load_protocol_database()
        self.modulation_detectors = self._initialize_modulation_detectors()
        self.mediterranean_frequencies = self._load_mediterranean_frequencies()
        logger.info("📡 RF Analyst Agent initialized")
        
    def _load_protocol_database(self) -> Dict[str, Dict]:
        """Load known RF protocols and their characteristics"""
        return {
            "AIS": {
                "frequency": [161.975e6, 162.025e6],
                "modulation": "GMSK",
                "bandwidth": 25e3,
                "data_rate": 9600
            },
            "Maritime_VHF": {
                "frequency": [156e6, 174e6],
                "modulation": "FM",
                "bandwidth": 25e3,
                "channels": 88
            },
            "Aviation_VHF": {
                "frequency": [118e6, 137e6],
                "modulation": "AM",
                "bandwidth": 25e3,                "spacing": 25e3
            },
            "GSM900": {
                "frequency": [890e6, 960e6],
                "modulation": "GMSK",
                "bandwidth": 200e3,
                "data_rate": 270833
            },
            "WiFi_2.4GHz": {
                "frequency": [2.4e9, 2.5e9],
                "modulation": ["OFDM", "DSSS"],
                "bandwidth": 20e6,
                "channels": 14
            }
        }
    
    def _initialize_modulation_detectors(self) -> Dict[str, callable]:
        """Initialize modulation detection algorithms"""
        return {
            "AM": self._detect_am,
            "FM": self._detect_fm,
            "GMSK": self._detect_gmsk,
            "OFDM": self._detect_ofdm,
            "FSK": self._detect_fsk,
            "PSK": self._detect_psk
        }
    
    def _load_mediterranean_frequencies(self) -> Dict[str, List[float]]:
        """Mediterranean-specific frequency allocations"""
        return {            "malta_maritime": [156.3e6, 156.8e6, 161.975e6, 162.025e6],
            "sicily_channel_traffic": [156.55e6, 156.6e6],
            "fishing_fleet": [156.525e6, 156.575e6, 156.625e6],
            "malta_airport": [118.12e6, 121.9e6, 125.5e6],
            "emergency": [156.8e6, 121.5e6, 243e6]
        }
    
    async def analyze_signal(self, iq_data: np.ndarray, 
                            sample_rate: float,
                            center_frequency: float) -> SignalCharacteristics:
        """Perform comprehensive signal analysis"""
        
        # Calculate power spectral density
        freqs, psd = signal.welch(iq_data, sample_rate, nperseg=1024)
        
        # Find peak frequency
        peak_idx = np.argmax(psd)
        peak_frequency = freqs[peak_idx] + center_frequency
        
        # Estimate bandwidth (3dB points)
        peak_power = psd[peak_idx]
        bandwidth_mask = psd > (peak_power / 2)  # -3dB points
        bandwidth = np.sum(bandwidth_mask) * (sample_rate / len(freqs))
        
        # Calculate signal strength
        signal_power = np.mean(np.abs(iq_data) ** 2)
        signal_strength_dbm = 10 * np.log10(signal_power) + 30
                
        # Detect modulation type
        modulation_type = await self._detect_modulation(iq_data, sample_rate)
        
        # Calculate SNR
        noise_floor = np.percentile(psd, 10)
        snr_db = 10 * np.log10(peak_power / noise_floor)
        
        # Extract spectral peaks for fingerprinting
        peaks, _ = signal.find_peaks(psd, height=peak_power * 0.1)
        spectral_peaks = [freqs[p] + center_frequency for p in peaks[:5]]
        
        # Calculate phase noise and frequency stability
        phase = np.angle(iq_data)
        phase_noise = np.std(np.diff(phase))
        
        instantaneous_freq = np.diff(phase) * sample_rate / (2 * np.pi)
        frequency_stability = np.std(instantaneous_freq)
        
        # Generate device fingerprint
        fingerprint = self._generate_fingerprint(
            spectral_peaks, phase_noise, frequency_stability
        )
        
        return SignalCharacteristics(
            center_frequency=center_frequency,
            bandwidth=bandwidth,
            sample_rate=sample_rate,            modulation_type=modulation_type,
            signal_strength_dbm=signal_strength_dbm,
            snr_db=snr_db,
            peak_frequency=peak_frequency,
            spectral_peaks=spectral_peaks,
            phase_noise=phase_noise,
            frequency_stability=frequency_stability,
            timestamp=datetime.now(),
            device_fingerprint=fingerprint
        )
    
    async def _detect_modulation(self, iq_data: np.ndarray, sample_rate: float) -> str:
        """Detect modulation type using multiple techniques"""
        # This is simplified - in production would use ML models
        
        # Calculate instantaneous amplitude and phase
        amplitude = np.abs(iq_data)
        phase = np.angle(iq_data)
        
        # Check amplitude variance (AM vs constant envelope)
        amp_variance = np.var(amplitude) / np.mean(amplitude)
        
        if amp_variance > 0.3:
            return "AM"
        
        # Check phase continuity for FM/GMSK
        phase_diff = np.diff(np.unwrap(phase))
        phase_variance = np.var(phase_diff)
                
        if phase_variance < 0.1:
            return "GMSK"
        elif phase_variance < 0.5:
            return "FM"
        
        # Default to FSK for now
        return "FSK"
    
    def _generate_fingerprint(self, peaks: List[float], 
                            phase_noise: float, 
                            freq_stability: float) -> str:
        """Generate unique device fingerprint"""
        # Create hash from device characteristics
        fingerprint_data = f"{peaks}{phase_noise:.6f}{freq_stability:.6f}"
        return f"DEV-{hash(fingerprint_data) & 0xFFFFFFFF:08X}"
    
    # Modulation detection helper methods
    def _detect_am(self, iq_data): return np.var(np.abs(iq_data)) > 0.3
    def _detect_fm(self, iq_data): return np.var(np.diff(np.angle(iq_data))) < 0.5
    def _detect_gmsk(self, iq_data): return np.var(np.diff(np.angle(iq_data))) < 0.1
    def _detect_ofdm(self, iq_data): return False  # Placeholder
    def _detect_fsk(self, iq_data): return True  # Default
    def _detect_psk(self, iq_data): return False  # Placeholder
    
    async def identify_protocol(self, characteristics: SignalCharacteristics) -> str:
        """Identify the protocol based on signal characteristics"""
        
        for protocol_name, protocol_info in self.known_protocols.items():
            # Check frequency range
            freq_range = protocol_info['frequency']
            if isinstance(freq_range, list) and len(freq_range) == 2:
                if freq_range[0] <= characteristics.center_frequency <= freq_range[1]:
                    # Check modulation type
                    if protocol_info['modulation'] == characteristics.modulation_type:
                        # Check bandwidth
                        if abs(protocol_info['bandwidth'] - characteristics.bandwidth) < 5e3:
                            logger.info(f"✅ Protocol identified: {protocol_name}")
                            return protocol_name
        
        # Check if it's a Mediterranean-specific frequency
        for region, frequencies in self.mediterranean_frequencies.items():
            for freq in frequencies:
                if abs(freq - characteristics.center_frequency) < 1e6:
                    logger.info(f"📍 Mediterranean signal detected: {region}")
                    return f"Mediterranean_{region}"
        
        return "Unknown"
    
    async def assess_threat_level(self, characteristics: SignalCharacteristics,
                                 protocol: str) -> Dict[str, Any]:
        """Assess potential security threats from signal"""        
        threat_indicators = []
        threat_level = "LOW"
        
        # Check for anomalies
        if characteristics.signal_strength_dbm > -40:
            threat_indicators.append("Unusually strong signal - possible nearby rogue transmitter")
            threat_level = "MEDIUM"
        
        if characteristics.frequency_stability > 100:
            threat_indicators.append("Poor frequency stability - possible illegal equipment")
        
        if protocol == "Unknown":
            threat_indicators.append("Unidentified protocol - requires investigation")
            threat_level = "HIGH" if characteristics.signal_strength_dbm > -60 else "MEDIUM"
        
        # Check for jamming indicators
        if characteristics.bandwidth > 1e6 and characteristics.snr_db < 10:
            threat_indicators.append("Possible jamming signal detected")
            threat_level = "CRITICAL"
        
        return {
            "threat_level": threat_level,
            "indicators": threat_indicators,
            "recommended_actions": self._get_recommended_actions(threat_level),
            "fingerprint": characteristics.device_fingerprint
        }
        
    def _get_recommended_actions(self, threat_level: str) -> List[str]:
        """Get recommended actions based on threat level"""
        actions = {
            "CRITICAL": [
                "Immediate investigation required",
                "Alert security team",
                "Begin geolocation triangulation",
                "Record all transmissions for evidence"
            ],
            "HIGH": [
                "Monitor continuously",
                "Perform detailed signal analysis",
                "Cross-reference with known threats",
                "Prepare incident report"
            ],
            "MEDIUM": [
                "Schedule regular monitoring",
                "Collect signal samples",
                "Update threat database"
            ],
            "LOW": [
                "Log for future reference",
                "Routine monitoring sufficient"
            ]
        }
        return actions.get(threat_level, ["Continue monitoring"])

# Example usage
async def main():
    agent = RFAnalystAgent()
    logger.info("🚀 RF Analyst Agent ready for signal analysis")    
    # Simulate signal analysis
    test_iq = np.random.randn(1024) + 1j * np.random.randn(1024)
    
    characteristics = await agent.analyze_signal(
        iq_data=test_iq,
        sample_rate=2e6,
        center_frequency=156.8e6
    )
    
    protocol = await agent.identify_protocol(characteristics)
    threat_assessment = await agent.assess_threat_level(characteristics, protocol)
    
    logger.info(f"📊 Analysis complete:")
    logger.info(f"   Protocol: {protocol}")
    logger.info(f"   Threat Level: {threat_assessment['threat_level']}")
    logger.info(f"   Device Fingerprint: {characteristics.device_fingerprint}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
