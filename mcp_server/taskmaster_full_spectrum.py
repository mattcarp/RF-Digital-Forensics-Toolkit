#!/usr/bin/env python3
"""
TASKMASTER AI MCP SERVER - FULL SPECTRUM SIGINT EDITION
Covers ENTIRE HackRF One range: 1 MHz to 6 GHz
All-spectrum intelligence gathering and analysis
Location: Victoria, Gozo, Malta - Global SIGINT Hub
"""

import asyncio
import json
import logging
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import numpy as np
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('TaskmasterAI')

class AgentType(Enum):
    """Enhanced AI agents for full-spectrum SIGINT"""
    CLAUDE_OPUS = "claude_opus_4_1"        # Complex reasoning, investigation
    CLAUDE_CODE = "claude_code"             # Implementation, testing
    RF_ANALYST = "rf_analyst"               # Signal analysis specialist
    THREAT_HUNTER = "threat_hunter"         # Security threat detection
    MARITIME_INTEL = "maritime_intel"       # Maritime communications
    AVIATION_INTEL = "aviation_intel"       # Aviation communications
    CELLULAR_ANALYST = "cellular_analyst"   # GSM/LTE/5G analysis
    SATELLITE_INTEL = "satellite_intel"     # Satellite communications
    IOT_HUNTER = "iot_hunter"               # IoT device detection
    BROADCAST_ANALYST = "broadcast_analyst" # TV/FM/AM analysis
    EMERGENCY_MONITOR = "emergency_monitor" # Emergency services
    CRYPTO_ANALYST = "crypto_analyst"       # Encryption analysis
    SPECTRUM_MAPPER = "spectrum_mapper"     # Full spectrum survey
    REPORT_WRITER = "report_writer"         # Documentation

class SignalCategory(Enum):
    """Signal categories across the spectrum"""
    MARITIME = "maritime"           # 156-174 MHz
    AVIATION = "aviation"           # 108-137 MHz, 960-1215 MHz
    CELLULAR = "cellular"           # 450-2700 MHz
    SATELLITE = "satellite"         # 1.2-1.7 GHz, 2.3-2.5 GHz
    BROADCAST = "broadcast"         # AM: 0.5-1.7 MHz, FM: 88-108 MHz
    EMERGENCY = "emergency"         # Various bands
    IOT = "iot"                    # 433/868/915 MHz, 2.4/5.8 GHz
    AMATEUR = "amateur"            # Multiple bands
    MILITARY = "military"          # Classified frequencies
    UNKNOWN = "unknown"            # Unidentified signals
class FrequencyDatabase:
    """Comprehensive frequency database for 1 MHz - 6 GHz"""
    
    @staticmethod
    def get_full_spectrum():
        return {
            # HF Band (1-30 MHz)
            "hf_bands": {
                "amateur_radio": [
                    (1.8e6, 2.0e6),    # 160m band
                    (3.5e6, 4.0e6),    # 80m band
                    (7.0e6, 7.3e6),    # 40m band
                    (14.0e6, 14.35e6), # 20m band
                    (21.0e6, 21.45e6), # 15m band
                    (28.0e6, 29.7e6)   # 10m band
                ],
                "shortwave_broadcast": [
                    (5.9e6, 6.2e6),    # 49m band
                    (9.4e6, 9.9e6),    # 31m band
                    (11.6e6, 12.1e6),  # 25m band
                    (15.1e6, 15.8e6),  # 19m band
                ],
                "cb_radio": (26.965e6, 27.405e6),
                "military_hf": [(4.0e6, 4.8e6), (6.2e6, 6.8e6)]
            },            
            # VHF Band (30-300 MHz)
            "vhf_bands": {
                "fm_broadcast": (88e6, 108e6),
                "aviation_nav": (108e6, 118e6),     # VOR/ILS
                "aviation_comms": (118e6, 137e6),   # Air Traffic Control
                "amateur_2m": (144e6, 148e6),
                "maritime_vhf": (156e6, 174e6),
                "emergency": {
                    "fire": [154.0e6, 154.6e6],
                    "police": [155.0e6, 156.0e6],
                    "ems": [155.2e6, 155.5e6]
                },
                "satellites": {
                    "noaa_weather": [137.1e6, 137.9125e6],
                    "amateur_sats": [145.8e6, 146.0e6]
                }
            },            
            # UHF Band (300 MHz - 3 GHz)
            "uhf_bands": {
                "tv_broadcast": [(470e6, 698e6)],  # Digital TV
                "cellular": {
                    "gsm900": [(890e6, 960e6)],
                    "gsm1800": [(1710e6, 1885e6)],
                    "umts": [(1920e6, 2170e6)],
                    "lte": [
                        (700e6, 800e6),   # Band 12/13/14/17
                        (850e6, 900e6),   # Band 5
                        (1800e6, 1900e6), # Band 3
                        (2500e6, 2700e6)  # Band 7
                    ]
                },
                "iot_ism": {
                    "lora": [433e6, 868e6, 915e6],
                    "zigbee": [868e6, 915e6, 2.4e9],
                    "bluetooth": (2.4e9, 2.4835e9),
                    "wifi_2.4": (2.412e9, 2.484e9)
                },
                "amateur_70cm": (430e6, 440e6),
                "amateur_23cm": (1.24e9, 1.3e9),
                "gps_gnss": {
                    "gps_l1": 1.57542e9,
                    "gps_l2": 1.2276e9,
                    "glonass": 1.602e9,
                    "galileo": 1.575e9
                },                "aviation": {
                    "dme": (960e6, 1215e6),
                    "ads-b": 1090e6,
                    "uav_control": [433e6, 915e6, 2.4e9, 5.8e9]
                }
            },
            
            # SHF Band (3-30 GHz) - HackRF covers up to 6 GHz
            "shf_bands": {
                "wifi_5ghz": {
                    "unii_1": (5.15e9, 5.25e9),
                    "unii_2": (5.25e9, 5.35e9),
                    "unii_2e": (5.47e9, 5.725e9),
                    "unii_3": (5.725e9, 5.85e9)
                },
                "satellite_c_band": (3.7e9, 4.2e9),
                "weather_radar": (5.6e9, 5.65e9),
                "amateur_5cm": (5.65e9, 5.925e9)
            },            
            # Special Interest Frequencies
            "special_interest": {
                "emergency_beacons": {
                    "marine_epirb": 406.025e6,
                    "aviation_elt": 121.5e6,
                    "personal_plb": 406.0e6
                },
                "time_signals": {
                    "wwvb": 60e3,
                    "dcf77": 77.5e3,
                    "msf": 60e3
                },
                "military_crypto": {
                    "havequick": [(225e6, 400e6)],
                    "sincgars": [(30e6, 88e6)],
                    "link16": [(960e6, 1215e6)]
                },
                "illegal_common": {
                    "jammers": [433e6, 868e6, 915e6, 1.575e9, 2.4e9],
                    "spy_devices": [433e6, 900e6, 1.2e9, 2.4e9, 5.8e9]
                }
            },            
            # Mediterranean Specific (Your Location!)
            "mediterranean_specific": {
                "malta_airport": [118.12e6, 121.9e6, 125.5e6, 1090e6],
                "shipping_lanes": [156.8e6, 161.975e6, 162.025e6],
                "italy_sicily": [156.55e6, 156.6e6],
                "libya_traffic": [156.45e6, 156.5e6],
                "tunisia_fishing": [156.525e6, 156.575e6],
                "smuggling_common": [433e6, 446e6, 868e6]
            }
        }
class TaskmasterAI:
    """Enhanced Taskmaster for full-spectrum SIGINT operations"""
    
    def __init__(self):
        self.active_tasks: Dict[str, Any] = {}
        self.agent_capabilities = self._initialize_agent_capabilities()
        self.workflow_patterns = self._load_workflow_patterns()
        self.frequency_db = FrequencyDatabase.get_full_spectrum()
        self.task_counter = 0
        logger.info("🚀 FULL SPECTRUM TASKMASTER AI INITIALIZED")
        logger.info("📡 Coverage: 1 MHz to 6 GHz")
        logger.info("📍 Operating from Malta - Global SIGINT Hub")        
    def _initialize_agent_capabilities(self) -> Dict[AgentType, List[str]]:
        """Define capabilities for all spectrum agents"""
        return {
            AgentType.CLAUDE_OPUS: [
                "complex_reasoning", "pattern_correlation", 
                "multi_source_fusion", "threat_assessment",
                "strategic_planning", "investigation_orchestration"
            ],
            AgentType.AVIATION_INTEL: [
                "ads-b_decoding", "acars_analysis", "vhf_voice",
                "transponder_tracking", "emergency_detection",
                "flight_path_analysis", "aircraft_identification"
            ],
            AgentType.CELLULAR_ANALYST: [
                "imsi_catching", "base_station_mapping",
                "protocol_analysis", "sms_interception",
                "call_detection", "data_session_analysis",
                "5g_nr_analysis", "handover_tracking"
            ],
            AgentType.SATELLITE_INTEL: [
                "satellite_identification", "orbit_determination",
                "downlink_analysis", "weather_sat_decode",
                "amateur_sat_tracking", "gnss_analysis"
            ],
            AgentType.IOT_HUNTER: [
                "device_enumeration", "protocol_reverse_engineering",
                "vulnerability_scanning", "firmware_extraction",
                "zigbee_analysis", "bluetooth_sniffing",
                "lora_decoding", "smart_meter_reading"
            ],            AgentType.CRYPTO_ANALYST: [
                "encryption_identification", "key_extraction",
                "side_channel_analysis", "protocol_weaknesses",
                "rolling_code_analysis", "prng_analysis"
            ],
            AgentType.SPECTRUM_MAPPER: [
                "wideband_survey", "signal_cataloging",
                "interference_mapping", "occupancy_analysis",
                "anomaly_detection", "baseline_establishment"
            ],
            AgentType.EMERGENCY_MONITOR: [
                "p25_decoding", "tetra_analysis",
                "emergency_dispatch", "disaster_monitoring",
                "search_rescue_ops", "critical_alerts"
            ]
        }    
    def _load_workflow_patterns(self) -> Dict[str, List[AgentType]]:
        """Workflow patterns for different signal types"""
        return {
            "full_spectrum_survey": [
                AgentType.SPECTRUM_MAPPER,    # Initial sweep
                AgentType.RF_ANALYST,         # Signal classification
                AgentType.CLAUDE_OPUS,        # Pattern analysis
                AgentType.REPORT_WRITER       # Documentation
            ],
            "aviation_investigation": [
                AgentType.AVIATION_INTEL,     # Aviation-specific
                AgentType.THREAT_HUNTER,      # Security assessment
                AgentType.CLAUDE_OPUS,        # Complex reasoning
                AgentType.REPORT_WRITER       # Report generation
            ],
            "cellular_intercept": [
                AgentType.CELLULAR_ANALYST,   # Cell tower analysis
                AgentType.CRYPTO_ANALYST,     # Encryption assessment
                AgentType.THREAT_HUNTER,      # Security implications
                AgentType.CLAUDE_OPUS         # Strategic analysis
            ],
            "iot_vulnerability_scan": [
                AgentType.IOT_HUNTER,         # Device discovery
                AgentType.CRYPTO_ANALYST,     # Security analysis
                AgentType.THREAT_HUNTER,      # Vulnerability assessment
                AgentType.REPORT_WRITER       # Security report
            ],            "emergency_response": [
                AgentType.EMERGENCY_MONITOR,  # Emergency comms
                AgentType.AVIATION_INTEL,     # Air support
                AgentType.MARITIME_INTEL,     # Sea operations
                AgentType.CLAUDE_OPUS         # Coordination
            ],
            "maritime_threat_detection": [
                AgentType.MARITIME_INTEL,     # Maritime-specific
                AgentType.RF_ANALYST,         # Signal classification
                AgentType.THREAT_HUNTER,      # Security assessment
                AgentType.CLAUDE_OPUS         # Strategic analysis
            ],
            "unknown_signal_deep_dive": [
                AgentType.RF_ANALYST,         # Initial analysis
                AgentType.SPECTRUM_MAPPER,    # Context mapping
                AgentType.CRYPTO_ANALYST,     # Decode attempts
                AgentType.THREAT_HUNTER,      # Threat assessment
                AgentType.CLAUDE_OPUS,        # Investigation lead
                AgentType.REPORT_WRITER       # Full report
            ]
        }    
    def identify_signal_category(self, frequency: float) -> SignalCategory:
        """Identify signal category based on frequency"""
        freq_mhz = frequency / 1e6
        
        if 88 <= freq_mhz <= 108:
            return SignalCategory.BROADCAST
        elif 108 <= freq_mhz <= 137:
            return SignalCategory.AVIATION
        elif 156 <= freq_mhz <= 174:
            return SignalCategory.MARITIME
        elif 850 <= freq_mhz <= 2700:
            return SignalCategory.CELLULAR
        elif freq_mhz in [433, 868, 915] or 2400 <= freq_mhz <= 2500:
            return SignalCategory.IOT
        elif 1200 <= freq_mhz <= 1700:
            return SignalCategory.SATELLITE
        else:
            return SignalCategory.UNKNOWN    
    async def create_sigint_task(
        self,
        frequency: float,
        bandwidth: float,
        signal_data: Optional[np.ndarray] = None,
        location: str = "Malta",
        custom_params: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Create a SIGINT task for any frequency in HackRF range"""
        
        # Validate frequency range (HackRF One: 1 MHz - 6 GHz)
        if not (1e6 <= frequency <= 6e9):
            return {"error": f"Frequency {frequency/1e6:.2f} MHz outside HackRF range (1-6000 MHz)"}
        
        # Identify signal category
        category = self.identify_signal_category(frequency)
        
        # Select appropriate workflow
        workflow_map = {
            SignalCategory.AVIATION: "aviation_investigation",
            SignalCategory.MARITIME: "maritime_threat_detection",
            SignalCategory.CELLULAR: "cellular_intercept",
            SignalCategory.IOT: "iot_vulnerability_scan",
            SignalCategory.UNKNOWN: "unknown_signal_deep_dive"
        }
        
        workflow_type = workflow_map.get(category, "full_spectrum_survey")
        workflow = self.workflow_patterns[workflow_type]        
        # Create task
        self.task_counter += 1
        task_id = f"SIGINT-{self.task_counter:05d}"
        
        task = {
            "task_id": task_id,
            "frequency": frequency,
            "frequency_mhz": frequency / 1e6,
            "bandwidth": bandwidth,
            "category": category.value,
            "workflow": workflow_type,
            "assigned_agents": [agent.value for agent in workflow],
            "location": location,
            "created": datetime.now().isoformat(),
            "custom_params": custom_params or {},
            "status": "active"
        }
        
        self.active_tasks[task_id] = task
        
        logger.info(f"🎯 SIGINT Task {task_id} created")
        logger.info(f"📡 Frequency: {frequency/1e6:.3f} MHz")
        logger.info(f"📊 Category: {category.value}")
        logger.info(f"🔄 Workflow: {workflow_type}")
        logger.info(f"🤖 Agents: {[a.value for a in workflow]}")
        
        return task
# Example usage showing full spectrum capabilities
async def demo_full_spectrum():
    """Demonstrate full spectrum SIGINT capabilities"""
    
    taskmaster = TaskmasterAI()
    
    print("\n" + "="*60)
    print("FULL SPECTRUM SIGINT DEMONSTRATION")
    print("HackRF One Coverage: 1 MHz - 6 GHz")
    print("="*60)
    
    # Test various frequencies across the spectrum
    test_signals = [
        (14.230e6, 3e3, "Amateur Radio - 20m band"),
        (121.5e6, 25e3, "Aviation Emergency"),
        (156.8e6, 25e3, "Maritime VHF Channel 16"),
        (433.92e6, 250e3, "ISM Band - IoT Devices"),
        (868e6, 125e3, "European ISM - LoRa"),
        (935.2e6, 200e3, "GSM Downlink"),
        (1090e6, 2e6, "ADS-B Aircraft Transponders"),
        (1.57542e9, 2e6, "GPS L1 Civilian"),
        (2.437e9, 20e6, "WiFi Channel 6"),
        (5.8e9, 40e6, "5GHz WiFi / Drone Video")
    ]
    
    print("\nCreating SIGINT tasks for various signals:\n")    
    for freq, bw, description in test_signals:
        print(f"\n📡 {description}")
        print(f"   Frequency: {freq/1e6:.3f} MHz")
        print(f"   Bandwidth: {bw/1e3:.1f} kHz")
        
        task = await taskmaster.create_sigint_task(
            frequency=freq,
            bandwidth=bw,
            location="Victoria, Gozo, Malta"
        )
        
        if "error" not in task:
            print(f"   ✅ Task: {task['task_id']}")
            print(f"   📂 Category: {task['category']}")
            print(f"   🔄 Workflow: {task['workflow']}")
            print(f"   🤖 Agents: {len(task['assigned_agents'])} assigned")
    
    print("\n" + "="*60)
    print(f"TOTAL ACTIVE TASKS: {len(taskmaster.active_tasks)}")
    print("="*60)
    
    # Show frequency coverage statistics
    print("\n📊 FREQUENCY COVERAGE ANALYSIS:")
    categories = {}
    for task_id, task in taskmaster.active_tasks.items():
        cat = task['category']
        categories[cat] = categories.get(cat, 0) + 1    
    for category, count in sorted(categories.items()):
        print(f"   {category.upper()}: {count} signals")

if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║          TASKMASTER AI - FULL SPECTRUM SIGINT               ║
    ║                  1 MHz to 6 GHz Coverage                    ║
    ║              Powered by Claude Opus 4.1                     ║
    ║         RF Digital Forensics & Intelligence Suite           ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    asyncio.run(demo_full_spectrum())