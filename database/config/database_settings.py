#!/usr/bin/env python3
"""
Enhanced Database Configuration for RF Digital Forensics Toolkit
Supports both maritime and general RF forensics operations
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class DatabaseSettings:
    """Comprehensive database settings for RF forensics"""

    # Supabase REST API (for SDK usage)
    supabase_url: str
    supabase_anon_key: str
    supabase_service_key: Optional[str] = None

    # Direct PostgreSQL connection
    database_url: str

    # Connection pool settings
    pool_size: int = 20
    max_overflow: int = 10
    pool_timeout: int = 30
    pool_recycle: int = 3600  # Recycle connections after 1 hour

    # Vector search settings
    vector_dimensions: int = 1536  # OpenAI ada-002 embedding size
    ivfflat_lists: int = 100  # IVFFlat index parameter

    # Feature flags
    enable_postgis: bool = True
    enable_vector_search: bool = True
    enable_encryption: bool = True

    @staticmethod
    def from_env() -> "DatabaseSettings":
        """Load database settings from environment variables"""

        # Get database URL from either SUPABASE_DB_URL or DATABASE_URL
        database_url = os.getenv("SUPABASE_DB_URL") or os.getenv("DATABASE_URL")

        if not database_url:
            logger.warning("No database URL found. Set SUPABASE_DB_URL or DATABASE_URL")
            database_url = "postgresql://postgres:postgres@localhost:5432/rf_forensics"

        supabase_url = os.getenv("SUPABASE_URL", "")
        supabase_anon_key = os.getenv("SUPABASE_ANON_KEY", "")

        return DatabaseSettings(
            supabase_url=supabase_url,
            supabase_anon_key=supabase_anon_key,
            supabase_service_key=os.getenv("SUPABASE_SERVICE_KEY"),
            database_url=database_url,
            pool_size=int(os.getenv("DB_POOL_SIZE", "20")),
            max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "10")),
            vector_dimensions=int(os.getenv("VECTOR_DIMENSIONS", "1536")),
            enable_postgis=os.getenv("ENABLE_POSTGIS", "true").lower() == "true",
            enable_vector_search=os.getenv("ENABLE_VECTOR_SEARCH", "true").lower() == "true",
            enable_encryption=os.getenv("ENABLE_ENCRYPTION", "true").lower() == "true",
        )

    def validate(self) -> bool:
        """Validate that required settings are present"""
        if not self.database_url:
            logger.error("DATABASE_URL is required")
            return False

        if self.enable_vector_search and self.vector_dimensions <= 0:
            logger.error("Invalid vector dimensions")
            return False

        logger.info(f"Database configuration validated: {self.database_url.split('@')[0]}@***")
        return True

    def get_connection_params(self) -> dict:
        """Get connection parameters for SQLAlchemy"""
        return {
            "pool_size": self.pool_size,
            "max_overflow": self.max_overflow,
            "pool_timeout": self.pool_timeout,
            "pool_recycle": self.pool_recycle,
            "pool_pre_ping": True,  # Verify connections before using
            "echo": os.getenv("DB_ECHO", "false").lower() == "true",
        }
