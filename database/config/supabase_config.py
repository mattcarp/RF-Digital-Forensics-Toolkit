#!/usr/bin/env python3
"""
Supabase/Postgres configuration for Maritime Forensics DB
"""
from __future__ import annotations

import os
import time
import logging
from dataclasses import dataclass
from typing import Optional

import psycopg
from psycopg.rows import dict_row

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class SupabaseSettings:
    url: str
    anon_key: str
    service_key: Optional[str] = None
    pg_connstring: Optional[str] = None  # e.g. postgres://user:pass@host:5432/db

    @staticmethod
    def from_env() -> "SupabaseSettings":
        return SupabaseSettings(
            url=os.getenv("SUPABASE_URL", ""),
            anon_key=os.getenv("SUPABASE_ANON_KEY", ""),
            service_key=os.getenv("SUPABASE_SERVICE_KEY"),
            pg_connstring=os.getenv("SUPABASE_DB_URL") or os.getenv("DATABASE_URL"),
        )


def get_pg_connection(settings: Optional[SupabaseSettings] = None, attempts: int = 5):
    settings = settings or SupabaseSettings.from_env()
    if not settings.pg_connstring:
        raise RuntimeError("Missing SUPABASE_DB_URL/DATABASE_URL for Postgres connection")

    delay = 1
    for i in range(attempts):
        try:
            conn = psycopg.connect(settings.pg_connstring, autocommit=True, row_factory=dict_row)
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                _ = cur.fetchone()
            logger.info("Connected to Postgres")
            return conn
        except Exception as e:
            logger.warning(f"DB connection failed (attempt {i+1}/{attempts}): {e}")
            time.sleep(delay)
            delay = min(delay * 2, 8)

    raise RuntimeError("Could not connect to Postgres after multiple attempts")
