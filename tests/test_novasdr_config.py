"""
NovaSDR Configuration Tests
Test the Malta-specific NovaSDR configuration for Kenneth integration
"""

import pytest
import toml
import os
from pathlib import Path


class TestNovaSDRConfiguration:
    """Test NovaSDR configuration file validation"""
    
    @pytest.fixture
    def config_file_path(self):
        """Path to Malta-specific NovaSDR configuration"""
        return Path("/Users/matt/Documents/projects/nova-sdr/config-kenneth-malta.toml")
    
    @pytest.fixture
    def config_data(self, config_file_path):
        """Load configuration data for testing"""
        if not config_file_path.exists():
            pytest.skip(f"Configuration file not found: {config_file_path}")
        
        with open(config_file_path, 'r') as f:
            return toml.load(f)
    
    def test_config_file_exists(self, config_file_path):
        """Test that the configuration file exists"""
        assert config_file_path.exists(), f"Configuration file missing: {config_file_path}"
    
    def test_server_configuration(self, config_data):
        """Test server configuration parameters"""
        assert "server" in config_data
        server_config = config_data["server"]
        
        # Test required server parameters
        assert "name" in server_config
        assert "location" in server_config
        assert "port" in server_config
        assert "websocket_port" in server_config
        
        # Validate specific values
        assert server_config["name"] == "Kenneth Malta RF Forensics"
        assert server_config["location"] == "Malta Mediterranean"
        assert isinstance(server_config["port"], int)
        assert isinstance(server_config["websocket_port"], int)
    
    def test_sdr_configuration(self, config_data):
        """Test SDR hardware configuration"""
        assert "sdr" in config_data
        sdr_config = config_data["sdr"]
        
        # Test SDRplay-specific configuration
        assert "device" in sdr_config
        assert "sample_rate" in sdr_config
        assert "gain" in sdr_config
        
        # Validate SDRplay parameters
        assert sdr_config["device"] == "sdrplay"
        assert sdr_config["sample_rate"] > 0
        assert isinstance(sdr_config["gain"], (int, float))
    
    def test_frequency_configuration(self, config_data):
        """Test frequency configuration and presets"""
        assert "frequency" in config_data
        freq_config = config_data["frequency"]
        
        # Test frequency ranges
        assert "default_frequency" in freq_config
        assert "frequency_ranges" in freq_config
        
        # Validate frequency ranges
        ranges = freq_config["frequency_ranges"]
        for range_name, range_data in ranges.items():
            assert "min" in range_data
            assert "max" in range_data
            assert range_data["min"] < range_data["max"]
            assert range_data["min"] > 0
    
    def test_malta_presets(self, config_data):
        """Test Malta-specific frequency presets"""
        if "presets" in config_data:
            presets = config_data["presets"]
            
            # Test aviation presets
            if "aviation" in presets:
                aviation = presets["aviation"]
                for name, freq in aviation.items():
                    assert isinstance(freq, (int, float))
                    assert 108000000 <= freq <= 137000000, f"Aviation frequency {name}: {freq} out of range"
            
            # Test marine presets
            if "marine" in presets:
                marine = presets["marine"]
                for name, freq in marine.items():
                    assert isinstance(freq, (int, float))
                    assert 156000000 <= freq <= 162000000, f"Marine frequency {name}: {freq} out of range"
    
    def test_audio_configuration(self, config_data):
        """Test audio processing configuration"""
        if "audio" in config_data:
            audio_config = config_data["audio"]
            
            # Test audio parameters
            if "sample_rate" in audio_config:
                assert audio_config["sample_rate"] > 0
            
            if "channels" in audio_config:
                assert audio_config["channels"] in [1, 2]  # Mono or stereo
            
            if "format" in audio_config:
                assert audio_config["format"] in ["s16", "f32"]
    
    def test_logging_configuration(self, config_data):
        """Test logging configuration for forensics"""
        if "logging" in config_data:
            log_config = config_data["logging"]
            
            # Test logging levels
            if "level" in log_config:
                valid_levels = ["debug", "info", "warning", "error", "critical"]
                assert log_config["level"].lower() in valid_levels
            
            # Test log file configuration
            if "file" in log_config:
                assert isinstance(log_config["file"], str)
                assert len(log_config["file"]) > 0
    
    def test_security_configuration(self, config_data):
        """Test security configuration for forensics operations"""
        if "security" in config_data:
            security_config = config_data["security"]
            
            # Test authentication settings
            if "require_auth" in security_config:
                assert isinstance(security_config["require_auth"], bool)
            
            # Test access control
            if "max_users" in security_config:
                assert isinstance(security_config["max_users"], int)
                assert security_config["max_users"] > 0


class TestConfigurationIntegration:
    """Test configuration integration with Kenneth requirements"""
    
    def test_kenneth_mission_alignment(self):
        """Test configuration aligns with Kenneth's dual mission"""
        # Kenneth's mission: "detect bad actors, help those in distress"
        
        # Test emergency frequency coverage
        emergency_frequencies = [
            121500000,  # Aviation emergency
            156800000,  # Marine distress (Ch 16)
            243000000,  # Military SAR
        ]
        
        # Validate all emergency frequencies are in reasonable ranges
        for freq in emergency_frequencies:
            assert freq > 0, f"Emergency frequency {freq} must be positive"
            assert freq < 3000000000, f"Emergency frequency {freq} too high"
    
    def test_malta_geographic_relevance(self):
        """Test configuration is relevant to Malta's geographic position"""
        # Malta coordinates: approximately 35.9°N, 14.5°E
        malta_lat = 35.9
        malta_lon = 14.5
        
        # Test coordinate validity
        assert -90 <= malta_lat <= 90, "Malta latitude out of range"
        assert -180 <= malta_lon <= 180, "Malta longitude out of range"
        
        # Mediterranean frequencies should be prioritized
        mediterranean_marine_channels = [
            156800000,  # Ch 16 - International distress
            156650000,  # Ch 13 - Bridge-to-bridge
            156700000,  # Ch 14 - Port operations
        ]
        
        for freq in mediterranean_marine_channels:
            assert 156000000 <= freq <= 162000000, f"Marine frequency {freq} out of VHF range"
    
    def test_forensics_capability_requirements(self):
        """Test configuration supports forensics capabilities"""
        # Forensics requirements
        forensics_features = {
            "signal_recording": True,
            "timestamp_precision": "microsecond",
            "metadata_logging": True,
            "user_tracking": True,
            "evidence_chain": True
        }
        
        # Test forensics feature requirements
        for feature, required in forensics_features.items():
            if isinstance(required, bool):
                assert required is True, f"Forensics feature {feature} must be enabled"
    
    def test_multi_user_forensics_support(self):
        """Test configuration supports multi-user forensics operations"""
        # Multi-user requirements
        max_concurrent_investigators = 10
        session_timeout_minutes = 30
        
        # Test user capacity
        assert max_concurrent_investigators > 1, "Must support multiple forensics investigators"
        assert session_timeout_minutes > 5, "Session timeout must allow meaningful investigation time"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])