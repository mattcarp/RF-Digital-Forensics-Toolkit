#!/usr/bin/env python3
"""
SQLAlchemy ORM Models for RF Digital Forensics
Corresponds to database/schema/rf_forensics_complete.sql
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional, List
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    CheckConstraint,
    Index,
)
from sqlalchemy.dialects.postgresql import (
    ARRAY,
    INET,
    JSONB,
    UUID as PG_UUID,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from geoalchemy2 import Geography
from pgvector.sqlalchemy import Vector

Base = declarative_base()


# =====================================================
# AUTH SCHEMA
# =====================================================


class User(Base):
    """User accounts with role-based access"""

    __tablename__ = "users"
    __table_args__ = {"schema": "auth"}

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    email = Column(String, unique=True, nullable=False, index=True)
    username = Column(String, unique=True, nullable=False)
    full_name = Column(String)
    password_hash = Column(String, nullable=False)
    role = Column(
        String,
        CheckConstraint("role IN ('admin','analyst','operator','viewer')"),
        nullable=False,
        index=True,
    )
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    last_login = Column(DateTime(timezone=True))
    metadata_ = Column("metadata", JSONB, default={})

    # Relationships
    sessions = relationship("Session", back_populates="user", cascade="all, delete-orphan")
    rf_captures = relationship("RFCapture", back_populates="captured_by_user")
    audio_recordings = relationship("AudioRecording", back_populates="recorded_by_user")

    def __repr__(self):
        return f"<User(username='{self.username}', role='{self.role}')>"


class Session(Base):
    """User sessions with JWT tokens"""

    __tablename__ = "sessions"
    __table_args__ = {"schema": "auth"}

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("auth.users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String, unique=True, nullable=False)
    ip_address = Column(INET)
    user_agent = Column(Text)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    revoked = Column(Boolean, nullable=False, default=False)

    # Relationships
    user = relationship("User", back_populates="sessions")

    def __repr__(self):
        return f"<Session(user_id='{self.user_id}', expires_at='{self.expires_at}')>"


# =====================================================
# FORENSICS SCHEMA
# =====================================================


class RFCapture(Base):
    """RF signal captures with IQ data and embeddings"""

    __tablename__ = "rf_captures"
    __table_args__ = (
        Index("idx_rf_captures_time", "captured_at", postgresql_using="btree"),
        Index("idx_rf_captures_freq", "center_frequency_hz"),
        Index("idx_rf_captures_location", "location", postgresql_using="gist"),
        Index("idx_rf_captures_tags", "tags", postgresql_using="gin"),
        {"schema": "forensics"},
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    capture_uuid = Column(PG_UUID(as_uuid=True), unique=True, nullable=False, default=uuid4)

    # Time and Location
    captured_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    location = Column(Geography("POINT", srid=4326))
    location_name = Column(String)

    # RF Parameters
    center_frequency_hz = Column(BigInteger, nullable=False)
    bandwidth_hz = Column(Integer, nullable=False)
    sample_rate_hz = Column(Integer, nullable=False)
    gain_db = Column(Numeric(5, 2))
    antenna_port = Column(String)

    # Signal Characteristics
    power_dbfs = Column(Numeric(6, 2))
    snr_db = Column(Numeric(6, 2))
    modulation_type = Column(String)

    # Storage
    iq_data_url = Column(Text)
    iq_data_size_bytes = Column(BigInteger)
    spectrogram_url = Column(Text)

    # Vector Embedding
    signal_embedding = Column(Vector(1536))

    # Metadata
    hardware_info = Column(JSONB)
    processing_pipeline = Column(JSONB)
    tags = Column(ARRAY(String))
    notes = Column(Text)

    # Chain of Custody
    captured_by = Column(PG_UUID(as_uuid=True), ForeignKey("auth.users.id"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    # Relationships
    captured_by_user = relationship("User", back_populates="rf_captures")
    audio_recordings = relationship("AudioRecording", back_populates="rf_capture")
    analysis_results = relationship("AnalysisResult", back_populates="rf_capture", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<RFCapture(id={self.id}, freq={self.center_frequency_hz}Hz, captured_at='{self.captured_at}')>"


class AudioRecording(Base):
    """Demodulated audio recordings with transcripts"""

    __tablename__ = "audio_recordings"
    __table_args__ = (
        Index("idx_audio_recordings_time", "recorded_at", postgresql_using="btree"),
        Index("idx_audio_recordings_rf_capture", "rf_capture_id"),
        Index("idx_audio_recordings_freq", "frequency_hz"),
        Index("idx_audio_recordings_content_type", "content_type"),
        Index("idx_audio_recordings_emergency", "emergency_keywords", postgresql_using="gin"),
        {"schema": "forensics"},
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    recording_uuid = Column(PG_UUID(as_uuid=True), unique=True, nullable=False, default=uuid4)

    # Association
    rf_capture_id = Column(BigInteger, ForeignKey("forensics.rf_captures.id", ondelete="SET NULL"))

    # Time and Context
    recorded_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    duration_seconds = Column(Numeric(10, 3), nullable=False)

    # Audio Parameters
    sample_rate_hz = Column(Integer, nullable=False)
    channels = Column(Integer, nullable=False, default=1)
    bit_depth = Column(Integer, nullable=False, default=16)
    format = Column(String, nullable=False)

    # Processing
    raw_audio_url = Column(Text)
    processed_audio_url = Column(Text)
    transcript = Column(Text)

    # Metadata
    frequency_hz = Column(BigInteger, nullable=False)
    modulation_type = Column(String)
    location = Column(Geography("POINT", srid=4326))
    location_name = Column(String)

    # Classification
    content_type = Column(String)
    emergency_keywords = Column(ARRAY(String))
    language_detected = Column(String)

    # Vector Embeddings
    audio_embedding = Column(Vector(1536))
    transcript_embedding = Column(Vector(1536))

    # Chain of Custody
    recorded_by = Column(PG_UUID(as_uuid=True), ForeignKey("auth.users.id"))

    tags = Column(ARRAY(String))
    notes = Column(Text)
    metadata_ = Column("metadata", JSONB, default={})
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    # Relationships
    rf_capture = relationship("RFCapture", back_populates="audio_recordings")
    recorded_by_user = relationship("User", back_populates="audio_recordings")
    analysis_results = relationship("AnalysisResult", back_populates="audio_recording", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<AudioRecording(id={self.id}, freq={self.frequency_hz}Hz, duration={self.duration_seconds}s)>"


class ChainOfCustody(Base):
    """Complete audit trail of evidence handling"""

    __tablename__ = "chain_of_custody"
    __table_args__ = (
        Index("idx_custody_evidence", "evidence_type", "evidence_id"),
        Index("idx_custody_timestamp", "action_timestamp", postgresql_using="btree"),
        Index("idx_custody_actor", "actor_id"),
        {"schema": "forensics"},
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    event_uuid = Column(PG_UUID(as_uuid=True), unique=True, nullable=False, default=uuid4)

    # Evidence Reference
    evidence_type = Column(String, nullable=False)
    evidence_id = Column(String, nullable=False)

    # Event Details
    action = Column(String, nullable=False)
    action_timestamp = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    # Actor
    actor_id = Column(PG_UUID(as_uuid=True), ForeignKey("auth.users.id"))
    actor_name = Column(String, nullable=False)
    actor_role = Column(String)

    # Context
    from_location = Column(String)
    to_location = Column(String)
    method = Column(String)

    # Verification
    hash_before = Column(String)
    hash_after = Column(String)
    signature = Column(String)

    # Details
    reason = Column(Text)
    notes = Column(Text)
    metadata_ = Column("metadata", JSONB, default={})

    def __repr__(self):
        return f"<ChainOfCustody(evidence_type='{self.evidence_type}', evidence_id='{self.evidence_id}', action='{self.action}')>"


class AuditLog(Base):
    """System-wide audit log of all user actions"""

    __tablename__ = "audit_log"
    __table_args__ = (
        Index("idx_audit_log_timestamp", "timestamp", postgresql_using="btree"),
        Index("idx_audit_log_user", "user_id"),
        Index("idx_audit_log_action", "action_type"),
        Index("idx_audit_log_resource", "resource_type", "resource_id"),
        {"schema": "forensics"},
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)

    # Time and Actor
    timestamp = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("auth.users.id", ondelete="SET NULL"))
    username = Column(String)

    # Action
    action_type = Column(String, nullable=False)
    resource_type = Column(String)
    resource_id = Column(String)

    # Request Details
    ip_address = Column(INET)
    user_agent = Column(Text)
    session_id = Column(PG_UUID(as_uuid=True))

    # Changes
    changes = Column(JSONB)

    # Result
    success = Column(Boolean, nullable=False, default=True)
    error_message = Column(Text)

    metadata_ = Column("metadata", JSONB, default={})

    def __repr__(self):
        return f"<AuditLog(timestamp='{self.timestamp}', user='{self.username}', action='{self.action_type}')>"


class AnalysisResult(Base):
    """AI/ML analysis results for signals and audio"""

    __tablename__ = "analysis_results"
    __table_args__ = (
        Index("idx_analysis_rf_capture", "rf_capture_id"),
        Index("idx_analysis_audio", "audio_recording_id"),
        Index("idx_analysis_type", "analysis_type"),
        Index("idx_analysis_threat", "threat_level"),
        CheckConstraint("threat_level IN ('none','low','medium','high','critical')"),
        {"schema": "forensics"},
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    result_uuid = Column(PG_UUID(as_uuid=True), unique=True, nullable=False, default=uuid4)

    # Association
    rf_capture_id = Column(BigInteger, ForeignKey("forensics.rf_captures.id", ondelete="CASCADE"))
    audio_recording_id = Column(BigInteger, ForeignKey("forensics.audio_recordings.id", ondelete="CASCADE"))

    # Analysis Details
    analysis_type = Column(String, nullable=False)
    analyzer = Column(String, nullable=False)
    analyzer_version = Column(String)

    # Results
    confidence = Column(Numeric(4, 3))
    classification = Column(String)
    threat_level = Column(String)

    # Details
    findings = Column(JSONB, nullable=False)
    recommendations = Column(ARRAY(String))

    # Vector Embedding
    result_embedding = Column(Vector(1536))

    # Metadata
    analyzed_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    analyzed_by = Column(PG_UUID(as_uuid=True), ForeignKey("auth.users.id"))
    processing_time_ms = Column(Integer)

    notes = Column(Text)
    metadata_ = Column("metadata", JSONB, default={})

    # Relationships
    rf_capture = relationship("RFCapture", back_populates="analysis_results")
    audio_recording = relationship("AudioRecording", back_populates="analysis_results")

    def __repr__(self):
        return f"<AnalysisResult(id={self.id}, type='{self.analysis_type}', threat='{self.threat_level}')>"
