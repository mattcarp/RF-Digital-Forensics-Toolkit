#!/usr/bin/env python3
"""
Repository Layer for RF Digital Forensics Database
Provides clean interface for database operations with semantic search
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Tuple
from uuid import UUID

from sqlalchemy import create_engine, and_, or_, desc, func, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError

from ..config.database_settings import DatabaseSettings
from ..models.forensics_orm import (
    Base,
    User,
    Session as DBSession,
    RFCapture,
    AudioRecording,
    ChainOfCustody,
    AuditLog,
    AnalysisResult,
)
from ..services.embedding_service import get_embedding_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ForensicsRepository:
    """Repository for RF forensics database operations with semantic search"""

    def __init__(self, settings: Optional[DatabaseSettings] = None):
        """
        Initialize repository with database connection

        Args:
            settings: Database settings (loads from env if not provided)
        """
        self.settings = settings or DatabaseSettings.from_env()
        self.settings.validate()

        # Create engine
        self.engine = create_engine(
            self.settings.database_url,
            **self.settings.get_connection_params(),
        )

        # Create session factory
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine,
        )

        # Embedding service for semantic search
        self.embedding_service = get_embedding_service()

        logger.info("ForensicsRepository initialized")

    def get_session(self) -> Session:
        """Get a new database session"""
        return self.SessionLocal()

    def create_tables(self):
        """Create all database tables (use migrations in production!)"""
        Base.metadata.create_all(bind=self.engine)
        logger.info("Database tables created")

    # =====================================================
    # RF CAPTURES
    # =====================================================

    def create_rf_capture(
        self,
        center_frequency_hz: int,
        bandwidth_hz: int,
        sample_rate_hz: int,
        captured_by: Optional[UUID] = None,
        **kwargs,
    ) -> RFCapture:
        """
        Create a new RF capture record

        Args:
            center_frequency_hz: Center frequency in Hz
            bandwidth_hz: Bandwidth in Hz
            sample_rate_hz: Sample rate in Hz
            captured_by: User ID who captured this
            **kwargs: Additional fields (location, power_dbfs, metadata, etc.)

        Returns:
            Created RFCapture object
        """
        with self.get_session() as session:
            try:
                # Generate embedding from metadata if available
                embedding = None
                if self.settings.enable_vector_search:
                    metadata = {
                        "center_frequency_hz": center_frequency_hz,
                        "bandwidth_hz": bandwidth_hz,
                        "modulation_type": kwargs.get("modulation_type"),
                        "power_dbfs": kwargs.get("power_dbfs"),
                        "snr_db": kwargs.get("snr_db"),
                        "location_name": kwargs.get("location_name"),
                        "tags": kwargs.get("tags"),
                        "notes": kwargs.get("notes"),
                    }
                    embedding = self.embedding_service.embed_rf_signal_metadata(metadata)

                capture = RFCapture(
                    center_frequency_hz=center_frequency_hz,
                    bandwidth_hz=bandwidth_hz,
                    sample_rate_hz=sample_rate_hz,
                    captured_by=captured_by,
                    signal_embedding=embedding,
                    **kwargs,
                )

                session.add(capture)
                session.commit()
                session.refresh(capture)

                logger.info(f"Created RF capture: {capture.id} at {center_frequency_hz} Hz")
                return capture

            except SQLAlchemyError as e:
                session.rollback()
                logger.error(f"Failed to create RF capture: {e}")
                raise

    def get_rf_capture(self, capture_id: int) -> Optional[RFCapture]:
        """Get RF capture by ID"""
        with self.get_session() as session:
            return session.query(RFCapture).filter(RFCapture.id == capture_id).first()

    def search_rf_captures_by_frequency(
        self,
        min_freq_hz: int,
        max_freq_hz: int,
        limit: int = 100,
    ) -> List[RFCapture]:
        """Search RF captures by frequency range"""
        with self.get_session() as session:
            return (
                session.query(RFCapture)
                .filter(
                    and_(
                        RFCapture.center_frequency_hz >= min_freq_hz,
                        RFCapture.center_frequency_hz <= max_freq_hz,
                    )
                )
                .order_by(desc(RFCapture.captured_at))
                .limit(limit)
                .all()
            )

    def search_rf_captures_semantic(
        self,
        query: str,
        similarity_threshold: float = 0.7,
        limit: int = 10,
    ) -> List[Tuple[RFCapture, float]]:
        """
        Semantic search for RF captures using vector similarity

        Args:
            query: Natural language query
            similarity_threshold: Minimum similarity score (0.0 to 1.0)
            limit: Maximum number of results

        Returns:
            List of (RFCapture, similarity_score) tuples
        """
        # Generate query embedding
        query_embedding = self.embedding_service.embed_text(query)
        if not query_embedding:
            logger.warning("Could not generate query embedding")
            return []

        with self.get_session() as session:
            # Use PostgreSQL's vector cosine distance operator (<=>)
            # Cosine similarity = 1 - cosine distance
            query_text = text(
                """
                SELECT
                    id,
                    capture_uuid,
                    captured_at,
                    center_frequency_hz,
                    1 - (signal_embedding <=> :query_embedding) AS similarity
                FROM forensics.rf_captures
                WHERE signal_embedding IS NOT NULL
                  AND 1 - (signal_embedding <=> :query_embedding) > :threshold
                ORDER BY signal_embedding <=> :query_embedding
                LIMIT :limit
                """
            )

            results = session.execute(
                query_text,
                {
                    "query_embedding": str(query_embedding),
                    "threshold": similarity_threshold,
                    "limit": limit,
                },
            ).fetchall()

            # Fetch full RFCapture objects
            captures_with_scores = []
            for row in results:
                capture = session.query(RFCapture).filter(RFCapture.id == row.id).first()
                if capture:
                    captures_with_scores.append((capture, float(row.similarity)))

            logger.info(f"Semantic search found {len(captures_with_scores)} results")
            return captures_with_scores

    # =====================================================
    # AUDIO RECORDINGS
    # =====================================================

    def create_audio_recording(
        self,
        frequency_hz: int,
        duration_seconds: float,
        sample_rate_hz: int,
        format: str = "wav",
        recorded_by: Optional[UUID] = None,
        rf_capture_id: Optional[int] = None,
        **kwargs,
    ) -> AudioRecording:
        """
        Create a new audio recording record

        Args:
            frequency_hz: Frequency in Hz
            duration_seconds: Duration in seconds
            sample_rate_hz: Audio sample rate
            format: Audio format (wav, mp3, etc.)
            recorded_by: User ID who recorded this
            rf_capture_id: Associated RF capture ID
            **kwargs: Additional fields

        Returns:
            Created AudioRecording object
        """
        with self.get_session() as session:
            try:
                # Generate embeddings
                audio_embedding = None
                transcript_embedding = None

                if self.settings.enable_vector_search:
                    # Audio metadata embedding
                    metadata = {
                        "frequency_hz": frequency_hz,
                        "duration_seconds": duration_seconds,
                        "content_type": kwargs.get("content_type"),
                        "language_detected": kwargs.get("language_detected"),
                        "emergency_keywords": kwargs.get("emergency_keywords"),
                        "location_name": kwargs.get("location_name"),
                        "tags": kwargs.get("tags"),
                    }
                    audio_embedding = self.embedding_service.embed_audio_metadata(metadata)

                    # Transcript embedding
                    if transcript := kwargs.get("transcript"):
                        transcript_embedding = self.embedding_service.embed_text(transcript)

                recording = AudioRecording(
                    frequency_hz=frequency_hz,
                    duration_seconds=duration_seconds,
                    sample_rate_hz=sample_rate_hz,
                    format=format,
                    recorded_by=recorded_by,
                    rf_capture_id=rf_capture_id,
                    audio_embedding=audio_embedding,
                    transcript_embedding=transcript_embedding,
                    **kwargs,
                )

                session.add(recording)
                session.commit()
                session.refresh(recording)

                logger.info(f"Created audio recording: {recording.id} at {frequency_hz} Hz")
                return recording

            except SQLAlchemyError as e:
                session.rollback()
                logger.error(f"Failed to create audio recording: {e}")
                raise

    def search_audio_by_transcript_semantic(
        self,
        query: str,
        similarity_threshold: float = 0.7,
        limit: int = 10,
    ) -> List[Tuple[AudioRecording, float]]:
        """
        Semantic search for audio recordings by transcript content

        Args:
            query: Natural language query
            similarity_threshold: Minimum similarity score
            limit: Maximum number of results

        Returns:
            List of (AudioRecording, similarity_score) tuples
        """
        query_embedding = self.embedding_service.embed_text(query)
        if not query_embedding:
            return []

        with self.get_session() as session:
            query_text = text(
                """
                SELECT
                    id,
                    1 - (transcript_embedding <=> :query_embedding) AS similarity
                FROM forensics.audio_recordings
                WHERE transcript_embedding IS NOT NULL
                  AND 1 - (transcript_embedding <=> :query_embedding) > :threshold
                ORDER BY transcript_embedding <=> :query_embedding
                LIMIT :limit
                """
            )

            results = session.execute(
                query_text,
                {
                    "query_embedding": str(query_embedding),
                    "threshold": similarity_threshold,
                    "limit": limit,
                },
            ).fetchall()

            recordings_with_scores = []
            for row in results:
                recording = session.query(AudioRecording).filter(AudioRecording.id == row.id).first()
                if recording:
                    recordings_with_scores.append((recording, float(row.similarity)))

            return recordings_with_scores

    def search_emergency_audio(
        self,
        keywords: Optional[List[str]] = None,
        hours_ago: int = 24,
    ) -> List[AudioRecording]:
        """
        Search for emergency audio recordings

        Args:
            keywords: Emergency keywords to search for (e.g., ["MAYDAY", "PAN-PAN"])
            hours_ago: Search recordings from the last N hours

        Returns:
            List of AudioRecording objects
        """
        with self.get_session() as session:
            query = session.query(AudioRecording).filter(
                AudioRecording.recorded_at >= datetime.utcnow() - timedelta(hours=hours_ago)
            )

            if keywords:
                # Search for any of the keywords in emergency_keywords array
                query = query.filter(
                    or_(*[AudioRecording.emergency_keywords.contains([kw]) for kw in keywords])
                )

            return query.order_by(desc(AudioRecording.recorded_at)).all()

    # =====================================================
    # CHAIN OF CUSTODY
    # =====================================================

    def log_custody_event(
        self,
        evidence_type: str,
        evidence_id: str,
        action: str,
        actor_id: Optional[UUID],
        actor_name: str,
        **kwargs,
    ) -> ChainOfCustody:
        """
        Log a chain of custody event

        Args:
            evidence_type: Type of evidence (rf_capture, audio_recording, etc.)
            evidence_id: ID of the evidence
            action: Action performed (captured, transferred, analyzed, etc.)
            actor_id: User ID performing the action
            actor_name: Name of the actor
            **kwargs: Additional fields

        Returns:
            Created ChainOfCustody object
        """
        with self.get_session() as session:
            try:
                event = ChainOfCustody(
                    evidence_type=evidence_type,
                    evidence_id=evidence_id,
                    action=action,
                    actor_id=actor_id,
                    actor_name=actor_name,
                    **kwargs,
                )

                session.add(event)
                session.commit()
                session.refresh(event)

                logger.info(f"Logged custody event: {action} on {evidence_type}:{evidence_id}")
                return event

            except SQLAlchemyError as e:
                session.rollback()
                logger.error(f"Failed to log custody event: {e}")
                raise

    def get_custody_history(
        self,
        evidence_type: str,
        evidence_id: str,
    ) -> List[ChainOfCustody]:
        """Get complete custody history for a piece of evidence"""
        with self.get_session() as session:
            return (
                session.query(ChainOfCustody)
                .filter(
                    and_(
                        ChainOfCustody.evidence_type == evidence_type,
                        ChainOfCustody.evidence_id == evidence_id,
                    )
                )
                .order_by(ChainOfCustody.action_timestamp)
                .all()
            )

    # =====================================================
    # AUDIT LOG
    # =====================================================

    def log_audit_event(
        self,
        user_id: Optional[UUID],
        username: str,
        action_type: str,
        success: bool = True,
        **kwargs,
    ) -> AuditLog:
        """
        Log an audit event

        Args:
            user_id: User ID performing the action
            username: Username
            action_type: Type of action (login, query, export, etc.)
            success: Whether the action succeeded
            **kwargs: Additional fields

        Returns:
            Created AuditLog object
        """
        with self.get_session() as session:
            try:
                event = AuditLog(
                    user_id=user_id,
                    username=username,
                    action_type=action_type,
                    success=success,
                    **kwargs,
                )

                session.add(event)
                session.commit()

                return event

            except SQLAlchemyError as e:
                session.rollback()
                logger.error(f"Failed to log audit event: {e}")
                raise

    def get_audit_log(
        self,
        user_id: Optional[UUID] = None,
        action_type: Optional[str] = None,
        hours_ago: int = 24,
        limit: int = 100,
    ) -> List[AuditLog]:
        """
        Retrieve audit log entries

        Args:
            user_id: Filter by user ID
            action_type: Filter by action type
            hours_ago: Get entries from the last N hours
            limit: Maximum number of entries

        Returns:
            List of AuditLog objects
        """
        with self.get_session() as session:
            query = session.query(AuditLog).filter(
                AuditLog.timestamp >= datetime.utcnow() - timedelta(hours=hours_ago)
            )

            if user_id:
                query = query.filter(AuditLog.user_id == user_id)

            if action_type:
                query = query.filter(AuditLog.action_type == action_type)

            return query.order_by(desc(AuditLog.timestamp)).limit(limit).all()
