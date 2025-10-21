#!/usr/bin/env python3
"""
Comprehensive tests for RF Digital Forensics Database
Tests ORM models, repositories, embeddings, and semantic search
"""
import pytest
import os
from datetime import datetime, timedelta
from uuid import uuid4

# Set test environment variables before imports
os.environ.setdefault("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/rf_forensics_test")
os.environ.setdefault("OPENAI_API_KEY", "test-key-not-used")

from database.config.database_settings import DatabaseSettings
from database.repositories.forensics_repository import ForensicsRepository
from database.services.embedding_service import EmbeddingService
from database.models.forensics_orm import (
    User,
    RFCapture,
    AudioRecording,
    ChainOfCustody,
    AuditLog,
)


@pytest.fixture(scope="session")
def database_settings():
    """Create test database settings"""
    return DatabaseSettings.from_env()


@pytest.fixture(scope="session")
def repository(database_settings):
    """Create repository with test database"""
    repo = ForensicsRepository(settings=database_settings)
    # Note: In real tests, you'd create/drop test database here
    yield repo


@pytest.fixture
def test_user_id():
    """Mock user ID for tests"""
    return uuid4()


class TestDatabaseSettings:
    """Test database configuration"""

    def test_settings_from_env(self, database_settings):
        """Test loading settings from environment"""
        assert database_settings.database_url is not None
        assert database_settings.pool_size > 0
        assert database_settings.vector_dimensions == 1536

    def test_settings_validation(self, database_settings):
        """Test settings validation"""
        assert database_settings.validate() is True


class TestRFCaptureOperations:
    """Test RF capture CRUD operations"""

    def test_create_rf_capture(self, repository, test_user_id):
        """Test creating an RF capture"""
        capture = repository.create_rf_capture(
            center_frequency_hz=156_800_000,  # Marine VHF Channel 16
            bandwidth_hz=25_000,
            sample_rate_hz=2_000_000,
            captured_by=test_user_id,
            modulation_type="NFM",
            power_dbfs=-20.5,
            location_name="Malta Rooftop Station",
            tags=["marine", "vhf", "emergency"],
            notes="Test capture on Channel 16",
        )

        assert capture.id is not None
        assert capture.capture_uuid is not None
        assert capture.center_frequency_hz == 156_800_000
        assert capture.modulation_type == "NFM"
        assert "marine" in capture.tags

    def test_get_rf_capture(self, repository, test_user_id):
        """Test retrieving an RF capture"""
        # Create a capture
        capture = repository.create_rf_capture(
            center_frequency_hz=121_500_000,  # Aviation Guard
            bandwidth_hz=25_000,
            sample_rate_hz=2_000_000,
            captured_by=test_user_id,
            modulation_type="AM",
        )

        # Retrieve it
        retrieved = repository.get_rf_capture(capture.id)

        assert retrieved is not None
        assert retrieved.id == capture.id
        assert retrieved.center_frequency_hz == 121_500_000

    def test_search_rf_captures_by_frequency(self, repository, test_user_id):
        """Test frequency range search"""
        # Create captures at different frequencies
        repository.create_rf_capture(
            center_frequency_hz=156_000_000,
            bandwidth_hz=25_000,
            sample_rate_hz=2_000_000,
            captured_by=test_user_id,
        )

        repository.create_rf_capture(
            center_frequency_hz=157_000_000,
            bandwidth_hz=25_000,
            sample_rate_hz=2_000_000,
            captured_by=test_user_id,
        )

        # Search VHF marine band (156-158 MHz)
        results = repository.search_rf_captures_by_frequency(
            min_freq_hz=156_000_000,
            max_freq_hz=158_000_000,
        )

        assert len(results) >= 2
        for capture in results:
            assert 156_000_000 <= capture.center_frequency_hz <= 158_000_000


class TestAudioRecordingOperations:
    """Test audio recording CRUD operations"""

    def test_create_audio_recording(self, repository, test_user_id):
        """Test creating an audio recording"""
        recording = repository.create_audio_recording(
            frequency_hz=156_800_000,
            duration_seconds=45.3,
            sample_rate_hz=48_000,
            format="mp3",
            recorded_by=test_user_id,
            content_type="voice",
            transcript="This is a test mayday call",
            emergency_keywords=["MAYDAY"],
            language_detected="en",
            tags=["emergency", "test"],
        )

        assert recording.id is not None
        assert recording.recording_uuid is not None
        assert recording.duration_seconds == 45.3
        assert "MAYDAY" in recording.emergency_keywords
        assert recording.content_type == "voice"

    def test_search_emergency_audio(self, repository, test_user_id):
        """Test emergency audio search"""
        # Create emergency recording
        repository.create_audio_recording(
            frequency_hz=156_800_000,
            duration_seconds=30.0,
            sample_rate_hz=48_000,
            format="wav",
            recorded_by=test_user_id,
            emergency_keywords=["MAYDAY", "PAN-PAN"],
        )

        # Search for emergency audio
        results = repository.search_emergency_audio(
            keywords=["MAYDAY"],
            hours_ago=1,
        )

        assert len(results) >= 1
        assert any("MAYDAY" in (r.emergency_keywords or []) for r in results)


class TestChainOfCustody:
    """Test chain of custody tracking"""

    def test_log_custody_event(self, repository, test_user_id):
        """Test logging a custody event"""
        event = repository.log_custody_event(
            evidence_type="rf_capture",
            evidence_id="test-capture-123",
            action="transferred",
            actor_id=test_user_id,
            actor_name="Test Analyst",
            actor_role="analyst",
            from_location="Malta Station",
            to_location="Central Archive",
            method="secure_transfer",
        )

        assert event.id is not None
        assert event.evidence_type == "rf_capture"
        assert event.action == "transferred"
        assert event.actor_name == "Test Analyst"

    def test_get_custody_history(self, repository, test_user_id):
        """Test retrieving custody history"""
        evidence_id = str(uuid4())

        # Log multiple events
        repository.log_custody_event(
            evidence_type="rf_capture",
            evidence_id=evidence_id,
            action="captured",
            actor_id=test_user_id,
            actor_name="Operator 1",
        )

        repository.log_custody_event(
            evidence_type="rf_capture",
            evidence_id=evidence_id,
            action="analyzed",
            actor_id=test_user_id,
            actor_name="Analyst 1",
        )

        # Get history
        history = repository.get_custody_history(
            evidence_type="rf_capture",
            evidence_id=evidence_id,
        )

        assert len(history) == 2
        assert history[0].action == "captured"
        assert history[1].action == "analyzed"


class TestAuditLog:
    """Test audit logging"""

    def test_log_audit_event(self, repository, test_user_id):
        """Test logging an audit event"""
        event = repository.log_audit_event(
            user_id=test_user_id,
            username="test_user",
            action_type="query",
            resource_type="rf_capture",
            resource_id="123",
            success=True,
        )

        assert event.id is not None
        assert event.action_type == "query"
        assert event.success is True

    def test_get_audit_log(self, repository, test_user_id):
        """Test retrieving audit log"""
        # Log some events
        repository.log_audit_event(
            user_id=test_user_id,
            username="test_user",
            action_type="query",
            success=True,
        )

        repository.log_audit_event(
            user_id=test_user_id,
            username="test_user",
            action_type="export",
            success=True,
        )

        # Get log
        log_entries = repository.get_audit_log(
            user_id=test_user_id,
            hours_ago=1,
        )

        assert len(log_entries) >= 2


class TestEmbeddingService:
    """Test vector embedding generation"""

    def test_embed_text(self):
        """Test basic text embedding"""
        service = EmbeddingService(api_key=None)  # Won't actually call API

        # Test with mock
        # In real tests, you'd mock the OpenAI API
        # For now, just test that the service initializes
        assert service.model == "text-embedding-3-small"
        assert service.dimensions == 1536

    def test_embed_rf_signal_metadata(self):
        """Test RF signal metadata embedding"""
        service = EmbeddingService(api_key=None)

        metadata = {
            "center_frequency_hz": 156_800_000,
            "bandwidth_hz": 25_000,
            "modulation_type": "NFM",
            "power_dbfs": -20.5,
            "location_name": "Malta",
            "tags": ["marine", "vhf"],
            "notes": "Emergency channel monitoring",
        }

        # This would generate an embedding if API key was valid
        # For testing purposes, we just verify the method exists
        assert callable(service.embed_rf_signal_metadata)

    def test_compute_similarity(self):
        """Test similarity computation"""
        service = EmbeddingService()

        # Create test vectors
        vec1 = [1.0] * 1536
        vec2 = [1.0] * 1536
        vec3 = [-1.0] * 1536

        # Identical vectors should have similarity ~1.0
        sim1 = service.compute_similarity(vec1, vec2)
        assert 0.99 <= sim1 <= 1.01

        # Opposite vectors should have similarity ~-1.0
        sim2 = service.compute_similarity(vec1, vec3)
        assert -1.01 <= sim2 <= -0.99


class TestIntegration:
    """Integration tests for complete workflows"""

    def test_complete_capture_workflow(self, repository, test_user_id):
        """Test a complete RF capture workflow"""
        # 1. Create RF capture
        capture = repository.create_rf_capture(
            center_frequency_hz=156_800_000,
            bandwidth_hz=25_000,
            sample_rate_hz=2_000_000,
            captured_by=test_user_id,
            modulation_type="NFM",
            location_name="Malta Rooftop",
            tags=["test", "integration"],
        )

        assert capture.id is not None

        # 2. Create associated audio recording
        recording = repository.create_audio_recording(
            frequency_hz=156_800_000,
            duration_seconds=30.0,
            sample_rate_hz=48_000,
            format="wav",
            rf_capture_id=capture.id,
            recorded_by=test_user_id,
            transcript="Test audio transcript",
        )

        assert recording.id is not None
        assert recording.rf_capture_id == capture.id

        # 3. Log audit event
        audit = repository.log_audit_event(
            user_id=test_user_id,
            username="test_analyst",
            action_type="capture",
            resource_type="rf_capture",
            resource_id=str(capture.id),
            success=True,
        )

        assert audit.id is not None

        # 4. Verify everything is linked
        retrieved_capture = repository.get_rf_capture(capture.id)
        assert retrieved_capture is not None
        assert len(retrieved_capture.audio_recordings) >= 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
