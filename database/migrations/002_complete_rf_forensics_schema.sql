-- =====================================================
-- Migration 002: Complete RF Forensics Schema
-- =====================================================
-- Purpose: Deploy comprehensive forensics database schema
-- Date: 2025-10-21
-- Depends on: 001_initial_maritime_schema.sql
-- =====================================================

-- This migration adds comprehensive RF forensics capabilities
-- while preserving the existing maritime schema

BEGIN;

-- Required Extensions (idempotent)
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create forensics and auth schemas
CREATE SCHEMA IF NOT EXISTS forensics;
CREATE SCHEMA IF NOT EXISTS auth;

-- =====================================================
-- AUTH SCHEMA
-- =====================================================

CREATE TABLE IF NOT EXISTS auth.users (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email         text NOT NULL UNIQUE,
  username      text NOT NULL UNIQUE,
  full_name     text,
  password_hash text NOT NULL,
  role          text NOT NULL CHECK (role IN ('admin','analyst','operator','viewer')),
  is_active     boolean NOT NULL DEFAULT true,
  created_at    timestamptz NOT NULL DEFAULT now(),
  updated_at    timestamptz NOT NULL DEFAULT now(),
  last_login    timestamptz,
  metadata      jsonb DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_users_email ON auth.users(email);
CREATE INDEX IF NOT EXISTS idx_users_role ON auth.users(role);

CREATE TABLE IF NOT EXISTS auth.sessions (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id       uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  token_hash    text NOT NULL UNIQUE,
  ip_address    inet,
  user_agent    text,
  created_at    timestamptz NOT NULL DEFAULT now(),
  expires_at    timestamptz NOT NULL,
  revoked       boolean NOT NULL DEFAULT false
);

CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON auth.sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_expires ON auth.sessions(expires_at);

-- =====================================================
-- FORENSICS SCHEMA
-- =====================================================

CREATE TABLE IF NOT EXISTS forensics.rf_captures (
  id               bigserial PRIMARY KEY,
  capture_uuid     uuid NOT NULL DEFAULT gen_random_uuid() UNIQUE,
  captured_at      timestamptz NOT NULL DEFAULT now(),
  location         geography(Point, 4326),
  location_name    text,
  center_frequency_hz  bigint NOT NULL,
  bandwidth_hz         integer NOT NULL,
  sample_rate_hz       integer NOT NULL,
  gain_db              numeric(5,2),
  antenna_port         text,
  power_dbfs           numeric(6,2),
  snr_db               numeric(6,2),
  modulation_type      text,
  iq_data_url          text,
  iq_data_size_bytes   bigint,
  spectrogram_url      text,
  signal_embedding     vector(1536),
  hardware_info        jsonb,
  processing_pipeline  jsonb,
  tags                 text[],
  notes                text,
  captured_by          uuid REFERENCES auth.users(id),
  created_at           timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_rf_captures_time ON forensics.rf_captures(captured_at DESC);
CREATE INDEX IF NOT EXISTS idx_rf_captures_freq ON forensics.rf_captures(center_frequency_hz);
CREATE INDEX IF NOT EXISTS idx_rf_captures_location ON forensics.rf_captures USING GIST(location);
CREATE INDEX IF NOT EXISTS idx_rf_captures_embedding ON forensics.rf_captures USING ivfflat (signal_embedding vector_cosine_ops) WITH (lists = 100);
CREATE INDEX IF NOT EXISTS idx_rf_captures_tags ON forensics.rf_captures USING GIN(tags);

CREATE TABLE IF NOT EXISTS forensics.audio_recordings (
  id                   bigserial PRIMARY KEY,
  recording_uuid       uuid NOT NULL DEFAULT gen_random_uuid() UNIQUE,
  rf_capture_id        bigint REFERENCES forensics.rf_captures(id) ON DELETE SET NULL,
  recorded_at          timestamptz NOT NULL DEFAULT now(),
  duration_seconds     numeric(10,3) NOT NULL,
  sample_rate_hz       integer NOT NULL,
  channels             integer NOT NULL DEFAULT 1,
  bit_depth            integer NOT NULL DEFAULT 16,
  format               text NOT NULL,
  raw_audio_url        text,
  processed_audio_url  text,
  transcript           text,
  frequency_hz         bigint NOT NULL,
  modulation_type      text,
  location             geography(Point, 4326),
  location_name        text,
  content_type         text,
  emergency_keywords   text[],
  language_detected    text,
  audio_embedding      vector(1536),
  transcript_embedding vector(1536),
  recorded_by          uuid REFERENCES auth.users(id),
  tags                 text[],
  notes                text,
  metadata             jsonb DEFAULT '{}'::jsonb,
  created_at           timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_audio_recordings_time ON forensics.audio_recordings(recorded_at DESC);
CREATE INDEX IF NOT EXISTS idx_audio_recordings_rf_capture ON forensics.audio_recordings(rf_capture_id);
CREATE INDEX IF NOT EXISTS idx_audio_recordings_freq ON forensics.audio_recordings(frequency_hz);
CREATE INDEX IF NOT EXISTS idx_audio_recordings_content_type ON forensics.audio_recordings(content_type);
CREATE INDEX IF NOT EXISTS idx_audio_recordings_emergency ON forensics.audio_recordings USING GIN(emergency_keywords);
CREATE INDEX IF NOT EXISTS idx_audio_recordings_embedding ON forensics.audio_recordings USING ivfflat (audio_embedding vector_cosine_ops) WITH (lists = 100);
CREATE INDEX IF NOT EXISTS idx_audio_recordings_transcript_embedding ON forensics.audio_recordings USING ivfflat (transcript_embedding vector_cosine_ops) WITH (lists = 100);

CREATE TABLE IF NOT EXISTS forensics.chain_of_custody (
  id                   bigserial PRIMARY KEY,
  event_uuid           uuid NOT NULL DEFAULT gen_random_uuid() UNIQUE,
  evidence_type        text NOT NULL,
  evidence_id          text NOT NULL,
  action               text NOT NULL,
  action_timestamp     timestamptz NOT NULL DEFAULT now(),
  actor_id             uuid REFERENCES auth.users(id),
  actor_name           text NOT NULL,
  actor_role           text,
  from_location        text,
  to_location          text,
  method               text,
  hash_before          text,
  hash_after           text,
  signature            text,
  reason               text,
  notes                text,
  metadata             jsonb DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_custody_evidence ON forensics.chain_of_custody(evidence_type, evidence_id);
CREATE INDEX IF NOT EXISTS idx_custody_timestamp ON forensics.chain_of_custody(action_timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_custody_actor ON forensics.chain_of_custody(actor_id);

CREATE TABLE IF NOT EXISTS forensics.audit_log (
  id                   bigserial PRIMARY KEY,
  timestamp            timestamptz NOT NULL DEFAULT now(),
  user_id              uuid REFERENCES auth.users(id) ON DELETE SET NULL,
  username             text,
  action_type          text NOT NULL,
  resource_type        text,
  resource_id          text,
  ip_address           inet,
  user_agent           text,
  session_id           uuid,
  changes              jsonb,
  success              boolean NOT NULL DEFAULT true,
  error_message        text,
  metadata             jsonb DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_audit_log_timestamp ON forensics.audit_log(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_audit_log_user ON forensics.audit_log(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_action ON forensics.audit_log(action_type);
CREATE INDEX IF NOT EXISTS idx_audit_log_resource ON forensics.audit_log(resource_type, resource_id);

CREATE TABLE IF NOT EXISTS forensics.analysis_results (
  id                   bigserial PRIMARY KEY,
  result_uuid          uuid NOT NULL DEFAULT gen_random_uuid() UNIQUE,
  rf_capture_id        bigint REFERENCES forensics.rf_captures(id) ON DELETE CASCADE,
  audio_recording_id   bigint REFERENCES forensics.audio_recordings(id) ON DELETE CASCADE,
  analysis_type        text NOT NULL,
  analyzer             text NOT NULL,
  analyzer_version     text,
  confidence           numeric(4,3),
  classification       text,
  threat_level         text CHECK (threat_level IN ('none','low','medium','high','critical')),
  findings             jsonb NOT NULL,
  recommendations      text[],
  result_embedding     vector(1536),
  analyzed_at          timestamptz NOT NULL DEFAULT now(),
  analyzed_by          uuid REFERENCES auth.users(id),
  processing_time_ms   integer,
  notes                text,
  metadata             jsonb DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_analysis_rf_capture ON forensics.analysis_results(rf_capture_id);
CREATE INDEX IF NOT EXISTS idx_analysis_audio ON forensics.analysis_results(audio_recording_id);
CREATE INDEX IF NOT EXISTS idx_analysis_type ON forensics.analysis_results(analysis_type);
CREATE INDEX IF NOT EXISTS idx_analysis_threat ON forensics.analysis_results(threat_level);
CREATE INDEX IF NOT EXISTS idx_analysis_embedding ON forensics.analysis_results USING ivfflat (result_embedding vector_cosine_ops) WITH (lists = 100);

-- =====================================================
-- FUNCTIONS
-- =====================================================

CREATE OR REPLACE FUNCTION forensics.log_custody_event()
RETURNS TRIGGER AS $$
BEGIN
  INSERT INTO forensics.chain_of_custody (
    evidence_type,
    evidence_id,
    action,
    actor_name,
    method
  ) VALUES (
    TG_TABLE_NAME,
    COALESCE(NEW.capture_uuid::text, NEW.recording_uuid::text, NEW.id::text),
    CASE
      WHEN TG_OP = 'INSERT' THEN 'captured'
      WHEN TG_OP = 'UPDATE' THEN 'modified'
      WHEN TG_OP = 'DELETE' THEN 'deleted'
    END,
    COALESCE(current_setting('app.current_user_name', true), 'system'),
    'automated'
  );
  RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS rf_captures_custody_trigger ON forensics.rf_captures;
CREATE TRIGGER rf_captures_custody_trigger
  AFTER INSERT OR UPDATE OR DELETE ON forensics.rf_captures
  FOR EACH ROW
  EXECUTE FUNCTION forensics.log_custody_event();

DROP TRIGGER IF EXISTS audio_recordings_custody_trigger ON forensics.audio_recordings;
CREATE TRIGGER audio_recordings_custody_trigger
  AFTER INSERT OR UPDATE OR DELETE ON forensics.audio_recordings
  FOR EACH ROW
  EXECUTE FUNCTION forensics.log_custody_event();

CREATE OR REPLACE FUNCTION forensics.search_rf_captures_semantic(
  query_embedding vector(1536),
  match_threshold numeric DEFAULT 0.7,
  max_results integer DEFAULT 10
)
RETURNS TABLE (
  id bigint,
  capture_uuid uuid,
  captured_at timestamptz,
  center_frequency_hz bigint,
  similarity numeric
) AS $$
BEGIN
  RETURN QUERY
  SELECT
    rc.id,
    rc.capture_uuid,
    rc.captured_at,
    rc.center_frequency_hz,
    1 - (rc.signal_embedding <=> query_embedding) AS similarity
  FROM forensics.rf_captures rc
  WHERE rc.signal_embedding IS NOT NULL
    AND 1 - (rc.signal_embedding <=> query_embedding) > match_threshold
  ORDER BY rc.signal_embedding <=> query_embedding
  LIMIT max_results;
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- ROW LEVEL SECURITY
-- =====================================================

ALTER TABLE forensics.rf_captures ENABLE ROW LEVEL SECURITY;
ALTER TABLE forensics.audio_recordings ENABLE ROW LEVEL SECURITY;
ALTER TABLE forensics.chain_of_custody ENABLE ROW LEVEL SECURITY;
ALTER TABLE forensics.audit_log ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS rf_captures_read_all ON forensics.rf_captures;
CREATE POLICY rf_captures_read_all ON forensics.rf_captures
  FOR SELECT USING (true);

DROP POLICY IF EXISTS rf_captures_insert_authenticated ON forensics.rf_captures;
CREATE POLICY rf_captures_insert_authenticated ON forensics.rf_captures
  FOR INSERT WITH CHECK (true);

DROP POLICY IF EXISTS audio_recordings_read_all ON forensics.audio_recordings;
CREATE POLICY audio_recordings_read_all ON forensics.audio_recordings
  FOR SELECT USING (true);

DROP POLICY IF EXISTS audio_recordings_insert_authenticated ON forensics.audio_recordings;
CREATE POLICY audio_recordings_insert_authenticated ON forensics.audio_recordings
  FOR INSERT WITH CHECK (true);

DROP POLICY IF EXISTS audit_log_read_all ON forensics.audit_log;
CREATE POLICY audit_log_read_all ON forensics.audit_log
  FOR SELECT USING (true);

DROP POLICY IF EXISTS audit_log_insert_system ON forensics.audit_log;
CREATE POLICY audit_log_insert_system ON forensics.audit_log
  FOR INSERT WITH CHECK (true);

-- =====================================================
-- SEED DATA
-- =====================================================

INSERT INTO auth.users (email, username, full_name, password_hash, role)
VALUES (
  'admin@rf-forensics.local',
  'admin',
  'System Administrator',
  crypt('changeme', gen_salt('bf')),
  'admin'
) ON CONFLICT (email) DO NOTHING;

-- Add comments for documentation
COMMENT ON SCHEMA forensics IS 'RF Digital Forensics - Evidence and analysis data';
COMMENT ON SCHEMA auth IS 'Authentication and authorization';
COMMENT ON TABLE forensics.rf_captures IS 'Raw RF signal captures with IQ data and embeddings';
COMMENT ON TABLE forensics.audio_recordings IS 'Demodulated audio recordings with transcripts and embeddings';
COMMENT ON TABLE forensics.chain_of_custody IS 'Complete audit trail of evidence handling';
COMMENT ON TABLE forensics.audit_log IS 'System-wide audit log of all user actions';
COMMENT ON TABLE forensics.analysis_results IS 'AI/ML analysis results for signals and audio';

COMMIT;
