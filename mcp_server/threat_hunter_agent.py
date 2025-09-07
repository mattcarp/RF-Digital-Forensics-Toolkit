#!/usr/bin/env python3
"""
Threat Hunter Agent - Security Threat Detection Specialist
Part of the RF Digital Forensics Toolkit
Specializes in vulnerability detection, anomaly identification, and threat assessment
"""

import numpy as np
import logging
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import hashlib

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('ThreatHunterAgent')

class ThreatType(Enum):
    """Types of RF security threats"""
    JAMMING = "jamming"
    SPOOFING = "spoofing"
    REPLAY_ATTACK = "replay_attack"
    ROGUE_TRANSMITTER = "rogue_transmitter"
    EAVESDROPPING = "eavesdropping"
    SIDE_CHANNEL = "side_channel"
    PROTOCOL_EXPLOIT = "protocol_exploit"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    
@dataclass
class ThreatIndicator:
    """Detailed threat indicator information"""
    threat_type: ThreatType
    confidence: float  # 0.0 to 1.0
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW
    location: Optional[Tuple[float, float]] = None  # Lat, Lon
    frequency: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    evidence: List[str] = field(default_factory=list)
    recommended_response: List[str] = field(default_factory=list)
    
    def risk_score(self) -> float:
        """Calculate overall risk score"""
        severity_weights = {"CRITICAL": 1.0, "HIGH": 0.75, "MEDIUM": 0.5, "LOW": 0.25}
        return self.confidence * severity_weights.get(self.severity, 0.5)

class ThreatHunterAgent:
    """Specialized agent for RF threat detection and security analysis"""
    
    def __init__(self):
        self.threat_database = self._load_threat_database()
        self.vulnerability_patterns = self._load_vulnerability_patterns()
        self.mediterranean_threats = self._load_mediterranean_threats()
        self.detection_algorithms = self._initialize_detection_algorithms()
        logger.info("🔍 Threat Hunter Agent initialized")
        
    def _load_threat_database(self) -> Dict[str, Any]:
        """Load known RF threat signatures and patterns"""
        return {
            "jamming_patterns": {
                "wideband_noise": {
                    "bandwidth": ">1MHz",
                    "power": ">-40dBm",
                    "modulation": "noise"
                },
                "swept_jamming": {
                    "pattern": "frequency_sweep",
                    "rate": "10-100Hz",
                    "bandwidth": "variable"
                },
                "pulse_jamming": {
                    "pattern": "pulsed",
                    "duty_cycle": "10-50%",
                    "pulse_rate": "100-1000Hz"
                }
            },
            "spoofing_signatures": {
                "ais_spoofing": [
                    "mmsi_mismatch",
                    "impossible_speed",
                    "teleportation",
                    "duplicate_mmsi"
                ],
                "gps_spoofing": [
                    "signal_strength_anomaly",
                    "timing_inconsistency",
                    "position_jump"                ]
            },
            "known_exploits": {
                "key_fob_replay": {
                    "frequencies": [315e6, 433.92e6],
                    "modulation": "ASK/FSK",
                    "vulnerability": "no_rolling_code"
                },
                "rfid_cloning": {
                    "frequencies": [125e3, 13.56e6],
                    "vulnerability": "weak_encryption"
                }
            }
        }
    
    def _load_vulnerability_patterns(self) -> Dict[str, List[str]]:
        """Load patterns indicating security vulnerabilities"""
        return {
            "weak_encryption": [
                "no_encryption",
                "wep_usage",
                "predictable_keys",
                "static_iv"
            ],
            "protocol_weaknesses": [
                "no_authentication",
                "cleartext_transmission",
                "no_integrity_check",
                "replay_vulnerable"
            ],            "implementation_flaws": [
                "timing_side_channel",
                "power_analysis_leak",
                "predictable_prng",
                "insufficient_randomness"
            ]
        }
    
    def _load_mediterranean_threats(self) -> Dict[str, Any]:
        """Mediterranean-specific threat intelligence"""
        return {
            "smuggling_indicators": {
                "frequency_patterns": [433e6, 446e6, 868e6],
                "encryption": "custom_rolling_code",
                "transmission_patterns": "burst_at_irregular_intervals",
                "typical_locations": ["malta_sicily_channel", "libya_malta_route"]
            },
            "illegal_fishing": {
                "ais_manipulation": ["position_spoofing", "identity_switching"],
                "frequencies": [156.525e6, 156.575e6],
                "patterns": ["night_only_transmission", "border_crossing_anomalies"]
            },
            "terrorism_indicators": {
                "drone_control": [2.4e9, 5.8e9, 433e6],
                "encrypted_comms": [446e6, 868e6],
                "jamming_precursor": True
            }        }
    
    def _initialize_detection_algorithms(self) -> Dict[str, callable]:
        """Initialize threat detection algorithms"""
        return {
            ThreatType.JAMMING: self._detect_jamming,
            ThreatType.SPOOFING: self._detect_spoofing,
            ThreatType.REPLAY_ATTACK: self._detect_replay,
            ThreatType.ROGUE_TRANSMITTER: self._detect_rogue_transmitter,
            ThreatType.SIDE_CHANNEL: self._detect_side_channel
        }
    
    async def hunt_threats(self, rf_data: Dict[str, Any]) -> List[ThreatIndicator]:
        """Main threat hunting function"""
        threats_detected = []
        
        # Run all detection algorithms
        for threat_type, detector in self.detection_algorithms.items():
            indicator = await detector(rf_data)
            if indicator and indicator.confidence > 0.3:
                threats_detected.append(indicator)
                logger.warning(f"⚠️ Threat detected: {threat_type.value} "
                             f"(confidence: {indicator.confidence:.1%})")
        
        # Sort by risk score
        threats_detected.sort(key=lambda x: x.risk_score(), reverse=True)
        return threats_detected    
    async def _detect_jamming(self, rf_data: Dict[str, Any]) -> Optional[ThreatIndicator]:
        """Detect jamming attacks"""
        signal_data = rf_data.get('signal_data', np.array([]))
        
        if len(signal_data) == 0:
            return None
        
        # Check for wideband noise characteristics
        bandwidth = rf_data.get('bandwidth', 0)
        signal_strength = rf_data.get('signal_strength_dbm', -100)
        snr = rf_data.get('snr_db', 30)
        
        confidence = 0.0
        evidence = []
        
        if bandwidth > 1e6 and signal_strength > -50:
            confidence += 0.4
            evidence.append("Wideband high-power signal detected")
        
        if snr < 10:
            confidence += 0.3
            evidence.append("Low SNR indicating noise jamming")
        
        # Check for sweep patterns
        if 'frequency_variation' in rf_data and rf_data['frequency_variation'] > 100e3:
            confidence += 0.3
            evidence.append("Frequency sweep pattern detected")
                
        if confidence > 0.3:
            severity = "CRITICAL" if confidence > 0.7 else "HIGH"
            return ThreatIndicator(
                threat_type=ThreatType.JAMMING,
                confidence=min(confidence, 1.0),
                severity=severity,
                frequency=rf_data.get('center_frequency', 0),
                evidence=evidence,
                recommended_response=[
                    "Locate jamming source via triangulation",
                    "Switch to backup frequencies",
                    "Alert security forces",
                    "Document for legal action"
                ]
            )
        return None
    
    async def _detect_spoofing(self, rf_data: Dict[str, Any]) -> Optional[ThreatIndicator]:
        """Detect spoofing attacks"""
        confidence = 0.0
        evidence = []
        
        # Check for AIS spoofing indicators
        if 'protocol' in rf_data and 'AIS' in rf_data['protocol']:
            if 'position_jump' in rf_data:
                confidence += 0.5
                evidence.append("Impossible position change detected")            
            if 'duplicate_mmsi' in rf_data:
                confidence += 0.4
                evidence.append("Duplicate MMSI detected")
        
        # Check signal characteristics for anomalies
        if 'signal_strength_anomaly' in rf_data:
            confidence += 0.3
            evidence.append("Signal strength inconsistent with claimed position")
        
        if confidence > 0.3:
            return ThreatIndicator(
                threat_type=ThreatType.SPOOFING,
                confidence=min(confidence, 1.0),
                severity="HIGH" if confidence > 0.6 else "MEDIUM",
                frequency=rf_data.get('center_frequency', 0),
                evidence=evidence,
                recommended_response=[
                    "Verify identity through secondary channel",
                    "Cross-check with radar/visual",
                    "Alert maritime authorities"
                ]
            )
        return None
    
    async def _detect_replay(self, rf_data: Dict[str, Any]) -> Optional[ThreatIndicator]:
        """Detect replay attacks"""
        # Simplified replay detection
        if 'repeated_pattern' in rf_data and rf_data['repeated_pattern']:
            return ThreatIndicator(
                threat_type=ThreatType.REPLAY_ATTACK,
                confidence=0.7,
                severity="HIGH",
                frequency=rf_data.get('center_frequency', 0),
                evidence=["Identical signal pattern repeated"],
                recommended_response=["Update encryption keys", "Enable rolling codes"]
            )
        return None
    
    async def _detect_rogue_transmitter(self, rf_data: Dict[str, Any]) -> Optional[ThreatIndicator]:
        """Detect unauthorized transmitters"""
        if rf_data.get('unauthorized_frequency', False):
            return ThreatIndicator(
                threat_type=ThreatType.ROGUE_TRANSMITTER,
                confidence=0.8,
                severity="HIGH",
                frequency=rf_data.get('center_frequency', 0),
                evidence=["Transmission on restricted frequency"],
                recommended_response=["Triangulate position", "Notify authorities"]
            )
        return None
    
    async def _detect_side_channel(self, rf_data: Dict[str, Any]) -> Optional[ThreatIndicator]:
        """Detect side-channel leaks"""
        if rf_data.get('unintended_emissions', False):
            return ThreatIndicator(
                threat_type=ThreatType.SIDE_CHANNEL,
                confidence=0.6,
                severity="MEDIUM",
                frequency=rf_data.get('center_frequency', 0),
                evidence=["Unintended RF emissions detected"],
                recommended_response=["Shield sensitive equipment", "Review TEMPEST compliance"]
            )
        return None
    
    async def assess_maritime_threat(self, rf_data: Dict[str, Any]) -> Dict[str, Any]:
        """Specialized Mediterranean maritime threat assessment"""
        assessment = {
            "threat_level": "LOW",
            "maritime_specific": [],
            "recommended_actions": []
        }
        
        frequency = rf_data.get('center_frequency', 0)
        location = rf_data.get('location', '')
        
        # Check for smuggling indicators
        for smuggling_freq in self.mediterranean_threats['smuggling_indicators']['frequency_patterns']:
            if abs(frequency - smuggling_freq) < 1e6:
                assessment['threat_level'] = "HIGH"
                assessment['maritime_specific'].append("Frequency associated with smuggling operations")
                assessment['recommended_actions'].append("Alert Maltese Maritime Squadron")
                
        # Check for illegal fishing patterns
        if 'night_only' in str(rf_data.get('transmission_pattern', '')):
            assessment['threat_level'] = "MEDIUM"
            assessment['maritime_specific'].append("Suspicious night-only transmission pattern")
            assessment['recommended_actions'].append("Monitor vessel identification")
        
        # Check critical infrastructure proximity
        if 'valletta' in location.lower() or 'malta_airport' in location.lower():
            if assessment['threat_level'] != "LOW":
                assessment['threat_level'] = "CRITICAL"
                assessment['recommended_actions'].append("Priority security response required")
        
        return assessment

# Main interface
async def main():
    agent = ThreatHunterAgent()
    logger.info("🎯 Threat Hunter Agent activated")
    
    # Test threat detection
    test_rf_data = {
        'signal_data': np.random.randn(1024),
        'center_frequency': 156.8e6,
        'bandwidth': 2e6,
        'signal_strength_dbm': -45,
        'snr_db': 8,
        'protocol': 'Maritime_VHF',        'location': 'Malta-Sicily Channel'
    }
    
    threats = await agent.hunt_threats(test_rf_data)
    
    if threats:
        logger.warning(f"🚨 {len(threats)} threats detected!")
        for threat in threats:
            logger.info(f"  Type: {threat.threat_type.value}")
            logger.info(f"  Confidence: {threat.confidence:.1%}")
            logger.info(f"  Severity: {threat.severity}")
            logger.info(f"  Risk Score: {threat.risk_score():.2f}")
    else:
        logger.info("✅ No immediate threats detected")
    
    # Maritime threat assessment
    maritime_assessment = await agent.assess_maritime_threat(test_rf_data)
    logger.info(f"🚢 Maritime threat level: {maritime_assessment['threat_level']}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
