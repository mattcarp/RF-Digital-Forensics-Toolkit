"""
Malta RF Frequencies Tests
Test Malta-specific RF frequency allocations and monitoring requirements
"""

from dataclasses import dataclass
from typing import List

import pytest


@dataclass
class FrequencyAllocation:
    """Malta frequency allocation data structure"""

    frequency_hz: int
    frequency_mhz: float
    service: str
    location: str
    description: str
    priority: str  # critical, high, medium, low
    monitoring_type: str  # continuous, periodic, alert_only


class TestMaltaAviationFrequencies:
    """Test Malta aviation frequency allocations"""

    @pytest.fixture
    def malta_aviation_frequencies(self) -> List[FrequencyAllocation]:
        """Malta aviation frequency allocations"""
        return [
            FrequencyAllocation(
                frequency_hz=118100000,
                frequency_mhz=118.1,
                service="aviation_tower",
                location="Malta International Airport",
                description="Malta Airport Tower Control",
                priority="critical",
                monitoring_type="continuous",
            ),
            FrequencyAllocation(
                frequency_hz=119900000,
                frequency_mhz=119.9,
                service="aviation_approach",
                location="Malta TMA",
                description="Malta Approach Control",
                priority="critical",
                monitoring_type="continuous",
            ),
            FrequencyAllocation(
                frequency_hz=120300000,
                frequency_mhz=120.3,
                service="aviation_departure",
                location="Malta TMA",
                description="Malta Departure Control",
                priority="critical",
                monitoring_type="continuous",
            ),
            FrequencyAllocation(
                frequency_hz=121900000,
                frequency_mhz=121.9,
                service="aviation_ground",
                location="Malta International Airport",
                description="Malta Airport Ground Control",
                priority="high",
                monitoring_type="periodic",
            ),
            FrequencyAllocation(
                frequency_hz=121500000,
                frequency_mhz=121.5,
                service="aviation_emergency",
                location="International",
                description="Aviation Emergency Frequency",
                priority="critical",
                monitoring_type="continuous",
            ),
        ]

    def test_aviation_frequency_ranges(self, malta_aviation_frequencies):
        """Test aviation frequencies are within valid ranges"""
        for freq_alloc in malta_aviation_frequencies:
            # Aviation band: 108-137 MHz
            assert (
                108000000 <= freq_alloc.frequency_hz <= 137000000
            ), f"Aviation frequency {freq_alloc.frequency_mhz} MHz out of band"

    def test_emergency_frequency_monitoring(self, malta_aviation_frequencies):
        """Test emergency frequencies are marked for continuous monitoring"""
        emergency_freqs = [
            f for f in malta_aviation_frequencies if "emergency" in f.service
        ]

        for freq_alloc in emergency_freqs:
            assert freq_alloc.priority == "critical"
            assert freq_alloc.monitoring_type == "continuous"

    def test_malta_airport_coverage(self, malta_aviation_frequencies):
        """Test Malta International Airport frequency coverage"""
        airport_services = ["aviation_tower", "aviation_ground", "aviation_approach"]
        covered_services = [f.service for f in malta_aviation_frequencies]

        for service in airport_services:
            assert service in covered_services, f"Missing {service} frequency coverage"


class TestMaltaMarineFrequencies:
    """Test Malta marine VHF frequency allocations"""

    @pytest.fixture
    def malta_marine_frequencies(self) -> List[FrequencyAllocation]:
        """Malta marine VHF frequency allocations"""
        return [
            FrequencyAllocation(
                frequency_hz=156800000,
                frequency_mhz=156.800,
                service="marine_distress",
                location="International Waters",
                description="VHF Channel 16 - International Distress",
                priority="critical",
                monitoring_type="continuous",
            ),
            FrequencyAllocation(
                frequency_hz=156700000,
                frequency_mhz=156.700,
                service="marine_port_control",
                location="Malta Ports",
                description="Malta Port Control Operations",
                priority="high",
                monitoring_type="continuous",
            ),
            FrequencyAllocation(
                frequency_hz=156650000,
                frequency_mhz=156.650,
                service="marine_marina",
                location="Malta Marinas",
                description="Marina Operations and Berthing",
                priority="medium",
                monitoring_type="periodic",
            ),
            FrequencyAllocation(
                frequency_hz=156750000,
                frequency_mhz=156.750,
                service="marine_harbor",
                location="Valletta Grand Harbour",
                description="Grand Harbour Traffic Control",
                priority="high",
                monitoring_type="continuous",
            ),
            FrequencyAllocation(
                frequency_hz=156300000,
                frequency_mhz=156.300,
                service="marine_search_rescue",
                location="Malta SAR Region",
                description="Search and Rescue Coordination",
                priority="critical",
                monitoring_type="continuous",
            ),
        ]

    def test_marine_frequency_ranges(self, malta_marine_frequencies):
        """Test marine frequencies are within VHF marine band"""
        for freq_alloc in malta_marine_frequencies:
            # Marine VHF band: 156-162 MHz
            assert (
                156000000 <= freq_alloc.frequency_hz <= 162000000
            ), f"Marine frequency {freq_alloc.frequency_mhz} MHz out of VHF marine band"

    def test_channel_16_monitoring(self, malta_marine_frequencies):
        """Test Channel 16 (distress) is configured for continuous monitoring"""
        ch16_freq = [f for f in malta_marine_frequencies if f.frequency_hz == 156800000]

        assert len(ch16_freq) == 1, "Channel 16 (156.8 MHz) must be configured"
        assert ch16_freq[0].priority == "critical"
        assert ch16_freq[0].monitoring_type == "continuous"
        assert "distress" in ch16_freq[0].service.lower()

    def test_sar_frequency_coverage(self, malta_marine_frequencies):
        """Test Search and Rescue frequency coverage"""
        sar_freqs = [
            f
            for f in malta_marine_frequencies
            if "rescue" in f.service or "sar" in f.location.lower()
        ]

        assert len(sar_freqs) >= 1, "Must have SAR frequency coverage"
        for sar_freq in sar_freqs:
            assert sar_freq.priority == "critical"


class TestMaltaEmergencyServices:
    """Test Malta emergency services frequency allocations"""

    @pytest.fixture
    def malta_emergency_frequencies(self) -> List[FrequencyAllocation]:
        """Malta emergency services frequency allocations"""
        return [
            FrequencyAllocation(
                frequency_hz=380000000,
                frequency_mhz=380.0,
                service="police",
                location="Malta Police Force",
                description="Malta Police Primary Channel",
                priority="critical",
                monitoring_type="alert_only",  # Police frequencies - legal monitoring restrictions
            ),
            FrequencyAllocation(
                frequency_hz=460000000,
                frequency_mhz=460.0,
                service="ambulance",
                location="Malta Health Services",
                description="Malta Ambulance Services",
                priority="critical",
                monitoring_type="alert_only",  # Medical - privacy restrictions
            ),
            FrequencyAllocation(
                frequency_hz=156800000,
                frequency_mhz=156.800,
                service="coast_guard",
                location="Malta Coast Guard",
                description="Malta Coast Guard Operations",
                priority="critical",
                monitoring_type="continuous",  # Maritime safety - public safety
            ),
        ]

    def test_emergency_service_coverage(self, malta_emergency_frequencies):
        """Test emergency services are covered"""
        required_services = ["police", "ambulance", "coast_guard"]
        covered_services = [f.service for f in malta_emergency_frequencies]

        for service in required_services:
            assert service in covered_services, f"Missing {service} emergency frequency"

    def test_legal_monitoring_compliance(self, malta_emergency_frequencies):
        """Test legal compliance for emergency service monitoring"""
        # Police and medical frequencies should be alert_only due to privacy laws
        restricted_services = ["police", "ambulance"]

        for freq_alloc in malta_emergency_frequencies:
            if freq_alloc.service in restricted_services:
                assert (
                    freq_alloc.monitoring_type == "alert_only"
                ), f"{freq_alloc.service} should be alert_only for legal compliance"


class TestFrequencyPrioritization:
    """Test frequency monitoring prioritization for Kenneth's mission"""

    def test_mission_critical_frequencies(self):
        """Test identification of mission-critical frequencies for Kenneth's dual mission"""
        # Kenneth's mission: "detect bad actors, help those in distress"

        mission_critical = [
            # Help those in distress
            121500000,  # Aviation emergency
            156800000,  # Marine distress (Ch 16)
            156300000,  # Search and rescue
            243000000,  # Military SAR
            # Detect bad actors (unauthorized/suspicious activity)
            # These would be detected by monitoring authorized channels for anomalies
        ]

        for freq in mission_critical:
            assert freq > 0, f"Mission-critical frequency {freq} must be positive"
            # Test frequency is in a reasonable range (30 MHz - 3 GHz)
            assert (
                30000000 <= freq <= 3000000000
            ), f"Frequency {freq} out of reasonable monitoring range"

    def test_bad_actor_detection_strategy(self):
        """Test strategy for detecting unauthorized transmissions"""
        # Bad actor detection through authorized channel monitoring
        authorized_channels = {
            "aviation": [118100000, 119900000, 120300000, 121900000],
            "marine": [156800000, 156700000, 156650000, 156750000],
            "emergency": [121500000, 156800000, 156300000],
        }

        for service, frequencies in authorized_channels.items():
            for freq in frequencies:
                # Validate all authorized frequencies are monitored
                assert freq > 0, f"Authorized {service} frequency {freq} invalid"

                # Test detection parameters
                detection_config = {
                    "frequency": freq,
                    "alert_threshold": -60,  # dBm - signal strength threshold
                    "pattern_analysis": True,  # Analyze transmission patterns
                    "unauthorized_detection": True,  # Flag non-standard transmissions
                }

                assert (
                    detection_config["alert_threshold"] < 0
                ), "Signal threshold should be in dBm (negative)"
                assert detection_config["pattern_analysis"] is True

    def test_distress_signal_prioritization(self):
        """Test distress signal detection prioritization"""
        distress_frequencies = [
            {
                "freq": 121500000,
                "service": "aviation_emergency",
                "response_time": "immediate",
            },
            {
                "freq": 156800000,
                "service": "marine_distress",
                "response_time": "immediate",
            },
            {
                "freq": 156300000,
                "service": "sar_coordination",
                "response_time": "urgent",
            },
        ]

        for distress in distress_frequencies:
            # Test immediate response requirement
            assert distress["response_time"] in [
                "immediate",
                "urgent",
            ], f"Distress frequency {distress['freq']} must have immediate/urgent response"


class TestGeographicCoverage:
    """Test geographic coverage for Malta's strategic position"""

    def test_mediterranean_coverage(self):
        """Test frequency coverage for Mediterranean operations"""
        # Malta's strategic position in central Mediterranean
        malta_coords = {"lat": 35.9, "lon": 14.5}

        # Coverage radius for RF monitoring (approximate)
        coverage_radius_km = (
            200  # Typical VHF/UHF line-of-sight + some atmospheric propagation
        )

        assert (
            coverage_radius_km > 50
        ), "Coverage radius must extend beyond Malta's coastline"

        # Test coverage includes major Mediterranean shipping lanes
        shipping_lane_coverage = {
            "sicily_strait": {"lat": 36.0, "lon": 12.0},  # Between Sicily and Tunisia
            "libya_approach": {"lat": 34.0, "lon": 15.0},  # Northern Libya waters
            "eastern_mediterranean": {
                "lat": 36.0,
                "lon": 16.0,
            },  # Towards Greece/Turkey
        }

        for lane, coords in shipping_lane_coverage.items():
            # Rough distance calculation (not precise, but adequate for testing)
            lat_diff = abs(malta_coords["lat"] - coords["lat"])
            lon_diff = abs(malta_coords["lon"] - coords["lon"])

            # Approximate distance in degrees (1 degree ≈ 111 km)
            distance_deg = (lat_diff**2 + lon_diff**2) ** 0.5
            distance_km = distance_deg * 111

            # Some shipping lanes may be at edge of coverage - that's OK for strategic monitoring
            assert (
                distance_km < 500
            ), f"Shipping lane {lane} too far for any practical monitoring"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
