#!/usr/bin/env python3
"""
Kenneth Intelligent Scanner - Mission-aware frequency hopping
Mission: 1. Detect bad actors, 2. Help those in distress
Location: Malta - Mediterranean Watch
"""

import json
import logging
import re
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import numpy as np

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@dataclass
class ScanResult:
    frequency: float
    timestamp: datetime
    signal_strength: float
    modulation: str
    transcript: str
    distress_score: float
    threat_score: float
    action_taken: str


class KennethScanner:
    """Intelligent frequency scanner with mission awareness"""

    def __init__(self):
        # Malta-specific frequency priorities
        self.priority_frequencies = {
            156.800: {"name": "Marine Ch 16", "priority": 10, "type": "distress"},
            121.500: {"name": "Aviation Emergency", "priority": 10, "type": "distress"},
            156.525: {"name": "DSC Ch 70", "priority": 9, "type": "digital_distress"},
            161.975: {"name": "AIS 1", "priority": 8, "type": "tracking"},
            162.025: {"name": "AIS 2", "priority": 8, "type": "tracking"},
            156.375: {"name": "Malta Port Control", "priority": 7, "type": "maritime"},
            156.650: {"name": "Malta SAR", "priority": 9, "type": "rescue"},
            243.000: {"name": "Military Guard", "priority": 8, "type": "military"},
            103.700: {"name": "Magic Malta FM", "priority": 3, "type": "broadcast"},
            91.000: {"name": "Calypso Radio Gozo", "priority": 3, "type": "broadcast"},
        }

        # Distress patterns (explicit and implicit)
        self.distress_patterns = {
            "explicit": [
                "mayday",
                "pan pan",
                "securite",
                "emergency",
                "help",
                "distress",
                "SOS",
                "rescue",
                "sinking",
                "fire",
            ],
            "implicit": [
                "taking on water",
                "engine failure",
                "lost",
                "can't find",
                "running out of fuel",
                "medical emergency",
                "injured",
                "heart attack",
                "can't breathe",
                "drowning",
            ],
            "behavioral": [
                "confused speech",
                "heavy breathing",
                "crying",
                "panic in voice",
                "multiple attempts",
                "no response",
            ],
        }

        # Threat patterns
        self.threat_patterns = {
            "keywords": [
                "smuggling",
                "drugs",
                "weapons",
                "trafficking",
                "illegal",
                "contraband",
                "border",
                "evade",
            ],
            "suspicious": [
                "encrypted",
                "coded language",
                "unusual timing",
                "frequency hopping",
                "jamming",
                "interference",
            ],
        }

        self.scan_history: List[ScanResult] = []
        self.active_alerts: Dict[float, str] = {}

    def assess_distress(self, transcript: str, audio_features: Dict) -> float:
        """
        Assess distress level from 0-10
        Considers explicit calls, implicit patterns, and audio features
        """
        score = 0.0
        transcript_lower = transcript.lower()

        # Check explicit distress calls (high weight)
        for pattern in self.distress_patterns["explicit"]:
            if pattern in transcript_lower:
                score += 8.0
                logger.warning(f"EXPLICIT DISTRESS: '{pattern}' detected")
                break

        # Check implicit distress patterns (medium weight)
        for pattern in self.distress_patterns["implicit"]:
            if pattern in transcript_lower:
                score += 5.0
                logger.info(f"Implicit distress: '{pattern}' detected")

        # Check audio features (from S2S emotional analysis)
        if audio_features.get("stress_level", 0) > 0.7:
            score += 3.0
        if audio_features.get("panic_detected", False):
            score += 4.0
        if audio_features.get("crying_detected", False):
            score += 2.0

        # Check repetition patterns
        words = transcript_lower.split()
        if len(words) > 3:
            unique_ratio = len(set(words)) / len(words)
            if unique_ratio < 0.5:  # High repetition
                score += 2.0

        return min(score, 10.0)

    def assess_threat(self, transcript: str, metadata: Dict) -> float:
        """
        Assess threat level from 0-10
        Considers keywords, patterns, and metadata
        """
        score = 0.0
        transcript_lower = transcript.lower()

        # Check threat keywords
        for keyword in self.threat_patterns["keywords"]:
            if keyword in transcript_lower:
                score += 4.0
                logger.warning(f"THREAT KEYWORD: '{keyword}' detected")

        # Check for encryption or unusual patterns
        if metadata.get("encrypted", False):
            score += 3.0
        if metadata.get("frequency_hopping", False):
            score += 2.0

        # Check transmission patterns
        if metadata.get("transmission_time") and (
            metadata["transmission_time"] < "05:00"
            or metadata["transmission_time"] > "23:00"
        ):
            score += 1.0  # Unusual hours

        # Check for coded language patterns
        if re.search(r"\b[A-Z]{3,}\b", transcript):  # Multiple acronyms
            score += 1.0
        if re.search(r"\d{4,}", transcript):  # Number sequences
            score += 1.0

        return min(score, 10.0)

    def prioritize_frequencies(self) -> List[Tuple[float, Dict]]:
        """
        Create prioritized scan list based on time of day and conditions
        """
        current_hour = datetime.now().hour
        frequencies = []

        for freq, info in self.priority_frequencies.items():
            # Adjust priority based on time
            priority = info["priority"]

            # Boost emergency frequencies at night
            if info["type"] in ["distress", "rescue"] and (
                current_hour < 6 or current_hour > 20
            ):
                priority += 2

            # Boost maritime during fishing hours
            if info["type"] == "maritime" and (current_hour < 8 or current_hour > 16):
                priority += 1

            frequencies.append((freq, {**info, "adjusted_priority": priority}))

        # Sort by adjusted priority (highest first)
        frequencies.sort(key=lambda x: x[1]["adjusted_priority"], reverse=True)

        return frequencies

    def scan_frequency(
        self, frequency: float, duration: float = 2.0
    ) -> Optional[ScanResult]:
        """
        Scan a single frequency for signals
        In production, this would interface with HackRF/OpenWebRX+
        """
        # Simulated scan for demo
        # In production, this would:
        # 1. Tune HackRF to frequency
        # 2. Capture audio
        # 3. Run through S2S API for emotional analysis
        # 4. Transcribe with Whisper

        logger.info(f"Scanning {frequency:.3f} MHz")
        time.sleep(duration)

        # Simulate finding a signal (30% chance)
        if np.random.random() < 0.3:
            signal_strength = -120 + np.random.random() * 60  # -120 to -60 dBm

            # Simulate transcript (would come from Whisper/S2S)
            sample_transmissions = [
                "Malta Port Control, vessel approaching from the south",
                "This is fishing vessel Lucky Star, returning to port",
                "Mayday, mayday, this is yacht Serenity, taking on water",
                "Flight Malta 203, requesting weather update",
                "[Static] ...help... [static] ...position unknown...",
                "Cargo manifest: 200 containers, ETA 0600 hours",
            ]
            transcript = np.random.choice(sample_transmissions)

            # Simulate audio features (would come from S2S emotional analysis)
            audio_features = {
                "stress_level": np.random.random(),
                "panic_detected": np.random.random() < 0.1,
                "crying_detected": np.random.random() < 0.05,
            }

            # Assess the transmission
            distress_score = self.assess_distress(transcript, audio_features)
            threat_score = self.assess_threat(
                transcript, {"transmission_time": datetime.now().strftime("%H:%M")}
            )

            # Determine action
            action = "Monitor"
            if distress_score > 7:
                action = "ALERT: Distress detected - Immediate response required"
                self.handle_distress(frequency, transcript, distress_score)
            elif threat_score > 7:
                action = "ALERT: Threat detected - Investigation required"
                self.handle_threat(frequency, transcript, threat_score)
            elif distress_score > 4 or threat_score > 4:
                action = "FLAG: Suspicious activity - Enhanced monitoring"

            result = ScanResult(
                frequency=frequency,
                timestamp=datetime.now(),
                signal_strength=signal_strength,
                modulation=self.priority_frequencies.get(frequency, {}).get(
                    "type", "unknown"
                ),
                transcript=transcript,
                distress_score=distress_score,
                threat_score=threat_score,
                action_taken=action,
            )

            self.scan_history.append(result)
            return result

        return None

    def handle_distress(self, frequency: float, transcript: str, score: float):
        """Handle detected distress signal"""
        logger.critical(
            f"""
        ========== DISTRESS ALERT ==========
        Frequency: {frequency:.3f} MHz
        Score: {score:.1f}/10
        Transcript: {transcript}
        Time: {datetime.now().isoformat()}
        Action: Notifying Malta SAR, Recording audio, Triangulating position
        ====================================
        """
        )

        # In production:
        # 1. Send alert to Malta SAR
        # 2. Start continuous recording
        # 3. Attempt triangulation
        # 4. Check AIS for nearby vessels
        # 5. Alert nearby vessels on Ch 16

        self.active_alerts[frequency] = f"DISTRESS: {transcript[:50]}..."

    def handle_threat(self, frequency: float, transcript: str, score: float):
        """Handle detected threat"""
        logger.warning(
            f"""
        ========== THREAT DETECTED ==========
        Frequency: {frequency:.3f} MHz
        Score: {score:.1f}/10
        Transcript: {transcript}
        Time: {datetime.now().isoformat()}
        Action: Logging for analysis, Pattern matching, Recording
        ====================================
        """
        )

        # In production:
        # 1. Log to forensics database
        # 2. Pattern match against known criminals
        # 3. Record full transmission
        # 4. Cross-reference with AIS/radar
        # 5. Alert authorities if high confidence

        self.active_alerts[frequency] = f"THREAT: {transcript[:50]}..."

    def intelligent_scan_loop(self, duration_minutes: int = 60):
        """
        Main scanning loop with intelligent frequency hopping
        """
        logger.info(
            f"Starting Kenneth Intelligent Scanner for {duration_minutes} minutes"
        )
        logger.info("Mission: 1. Detect bad actors, 2. Help those in distress")

        start_time = time.time()
        end_time = start_time + (duration_minutes * 60)
        scan_count = 0

        while time.time() < end_time:
            # Get prioritized frequency list
            freq_list = self.prioritize_frequencies()

            for freq, info in freq_list:
                if time.time() >= end_time:
                    break

                # Spend more time on high-priority frequencies
                scan_duration = 2.0 if info["adjusted_priority"] > 7 else 1.0

                result = self.scan_frequency(freq, scan_duration)
                scan_count += 1

                if result:
                    logger.info(f"Signal detected on {freq:.3f} MHz: {info['name']}")
                    logger.info(
                        f"  Distress: {result.distress_score:.1f}/10, Threat: {result.threat_score:.1f}/10"
                    )
                    logger.info(f"  Action: {result.action_taken}")

                # If high-priority alert, stay on frequency longer
                if result and (result.distress_score > 7 or result.threat_score > 7):
                    logger.info(
                        f"High priority alert - Extended monitoring on {freq:.3f} MHz"
                    )
                    time.sleep(10)  # Monitor for 10 more seconds

        # Summary report
        logger.info(
            f"""
        ========== SCAN COMPLETE ==========
        Duration: {duration_minutes} minutes
        Frequencies scanned: {scan_count}
        Signals detected: {len(self.scan_history)}
        Active alerts: {len(self.active_alerts)}
        
        Alert Summary:
        """
        )
        for freq, alert in self.active_alerts.items():
            logger.info(f"  {freq:.3f} MHz: {alert}")

        return self.scan_history


def main():
    """Main entry point"""
    scanner = KennethScanner()

    print(
        """
    ╔══════════════════════════════════════════╗
    ║         KENNETH INTELLIGENT SCANNER       ║
    ║                                          ║
    ║  Mission: 1. Detect bad actors          ║
    ║          2. Help those in distress      ║
    ║                                          ║
    ║  Location: Malta - Mediterranean Watch   ║
    ╚══════════════════════════════════════════╝
    """
    )

    try:
        # Run for 5 minutes in demo mode
        results = scanner.intelligent_scan_loop(duration_minutes=5)

        # Save results
        with open("scan_results.json", "w") as f:
            json.dump(
                [
                    {
                        "frequency": r.frequency,
                        "timestamp": r.timestamp.isoformat(),
                        "signal_strength": r.signal_strength,
                        "transcript": r.transcript,
                        "distress_score": r.distress_score,
                        "threat_score": r.threat_score,
                        "action": r.action_taken,
                    }
                    for r in results
                ],
                f,
                indent=2,
            )

        logger.info("Results saved to scan_results.json")

    except KeyboardInterrupt:
        logger.info("Scanner stopped by user")
    except Exception as e:
        logger.error(f"Scanner error: {e}")


if __name__ == "__main__":
    main()
