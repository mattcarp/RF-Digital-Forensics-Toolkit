-- =====================================================
-- RF Digital Forensics - Complete Database Schema
-- =====================================================
-- Purpose: Comprehensive forensics database for RF signal analysis,
--          chain of custody, user management, and semantic search
-- Date: 2025-10-21
-- Extensions: postgis, vector (pgvector), pgcrypto
-- =====================================================

-- Required Extensions
CREATE EXTENSION IF NOT EXISTS postgis;        -- Geospatial data
CREATE EXTENSION IF NOT EXISTS vector;         -- pgvector for embeddings
CREATE EXTENSION IF NOT EXISTS pgcrypto;       -- Encryption functions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";    -- UUID generation

-- Schemas
CREATE SCHEMA IF NOT EXISTS forensics;
CREATE SCHEMA IF NOT EXISTS maritime;          -- Keep existing maritime schema
CREATE SCHEMA IF NOT EXISTS auth;

-- =====================================================
-- AUTH SCHEMA: Users and Sessions
-- =====================================================

CREATE TABLE IF NOT EXISTS auth.users (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email         text NOT NULL UNIQUE,
  username      text NOT NULL UNIQUE,
  full_name     text,
  password_hash text NOT NULL,  -- bcrypt hash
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
  token_hash    text NOT NULL UNIQUE,  -- JWT token hash
  ip_address    inet,
  user_agent    text,
  created_at    timestamptz NOT NULL DEFAULT now(),
  expires_at    timestamptz NOT NULL,
  revoked       boolean NOT NULL DEFAULT false
);

CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON auth.sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_expires ON auth.sessions(expires_at);

-- =====================================================
-- FORENSICS SCHEMA: Core Evidence Tables
-- =====================================================

-- RF Signal Captures (time-series)
CREATE TABLE IF NOT EXISTS forensics.rf_captures (
  id               bigserial PRIMARY KEY,
  capture_uuid     uuid NOT NULL DEFAULT gen_random_uuid() UNIQUE,

  -- Time and Location
  captured_at      timestamptz NOT NULL DEFAULT now(),
  location         geography(Point, 4326),  -- GPS coordinates
  location_name    text,  -- e.g., "Malta Rooftop Station"

  -- RF Parameters
  center_frequency_hz  bigint NOT NULL,
  bandwidth_hz         integer NOT NULL,
  sample_rate_hz       integer NOT NULL,
  gain_db              numeric(5,2),
  antenna_port         text,  -- A, B, C for RSPdx

  -- Signal Characteristics
  power_dbfs           numeric(6,2),
  snr_db               numeric(6,2),
  modulation_type      text,  -- FM, AM, SSB, CW, DIGITAL, UNKNOWN

  -- Storage
  iq_data_url          text,  -- S3/local path to IQ data
  iq_data_size_bytes   bigint,
  spectrogram_url      text,

  -- Vector Embedding for Semantic Search
  signal_embedding     vector(1536),  -- OpenAI ada-002 or similar

  -- Metadata
  hardware_info        jsonb,  -- SDR model, firmware, etc.
  processing_pipeline  jsonb,  -- Processing steps applied
  tags                 text[],
  notes                text,

  -- Chain of Custody
  captured_by          uuid REFERENCES auth.users(id),

  created_at           timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_rf_captures_time ON forensics.rf_captures(captured_at DESC);
CREATE INDEX IF NOT EXISTS idx_rf_captures_freq ON forensics.rf_captures(center_frequency_hz);
CREATE INDEX IF NOT EXISTS idx_rf_captures_location ON forensics.rf_captures USING GIST(location);
CREATE INDEX IF NOT EXISTS idx_rf_captures_embedding ON forensics.rf_captures USING ivfflat (signal_embedding vector_cosine_ops) WITH (lists = 100);
CREATE INDEX IF NOT EXISTS idx_rf_captures_tags ON forensics.rf_captures USING GIN(tags);

-- Audio Recordings (demodulated audio from RF)
CREATE TABLE IF NOT EXISTS forensics.audio_recordings (
  id                   bigserial PRIMARY KEY,
  recording_uuid       uuid NOT NULL DEFAULT gen_random_uuid() UNIQUE,

  -- Association
  rf_capture_id        bigint REFERENCES forensics.rf_captures(id) ON DELETE SET NULL,

  -- Time and Context
  recorded_at          timestamptz NOT NULL DEFAULT now(),
  duration_seconds     numeric(10,3) NOT NULL,

  -- Audio Parameters
  sample_rate_hz       integer NOT NULL,
  channels             integer NOT NULL DEFAULT 1,
  bit_depth            integer NOT NULL DEFAULT 16,
  format               text NOT NULL,  -- WAV, MP3, FLAC

  -- Processing
  raw_audio_url        text,  -- Original demodulated audio
  processed_audio_url  text,  -- After Kenneth/ElevenLabs processing
  transcript           text,  -- Speech-to-text transcript

  -- Metadata
  frequency_hz         bigint NOT NULL,
  modulation_type      text,
  location             geography(Point, 4326),
  location_name        text,

  -- Classification
  content_type         text,  -- voice, data, noise, music, emergency
  emergency_keywords   text[],  -- ["MAYDAY", "PAN-PAN", etc.]
  language_detected    text,

  -- Vector Embedding
  audio_embedding      vector(1536),  -- For semantic search of audio content
  transcript_embedding vector(1536),  -- For semantic search of transcripts

  -- Chain of Custody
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

-- Chain of Custody Events
CREATE TABLE IF NOT EXISTS forensics.chain_of_custody (
  id                   bigserial PRIMARY KEY,
  event_uuid           uuid NOT NULL DEFAULT gen_random_uuid() UNIQUE,

  -- Evidence Reference
  evidence_type        text NOT NULL,  -- rf_capture, audio_recording, analysis_result
  evidence_id          text NOT NULL,  -- UUID or ID of evidence

  -- Event Details
  action               text NOT NULL,  -- captured, transferred, analyzed, exported, archived, deleted
  action_timestamp     timestamptz NOT NULL DEFAULT now(),

  -- Actor
  actor_id             uuid REFERENCES auth.users(id),
  actor_name           text NOT NULL,  -- Human-readable name
  actor_role           text,

  -- Context
  from_location        text,
  to_location          text,
  method               text,  -- manual, automated, api

  -- Verification
  hash_before          text,  -- SHA-256 of evidence before action
  hash_after           text,  -- SHA-256 of evidence after action
  signature            text,  -- Digital signature

  -- Details
  reason               text,
  notes                text,
  metadata             jsonb DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_custody_evidence ON forensics.chain_of_custody(evidence_type, evidence_id);
CREATE INDEX IF NOT EXISTS idx_custody_timestamp ON forensics.chain_of_custody(action_timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_custody_actor ON forensics.chain_of_custody(actor_id);

-- Audit Log (all user actions)
CREATE TABLE IF NOT EXISTS forensics.audit_log (
  id                   bigserial PRIMARY KEY,

  -- Time and Actor
  timestamp            timestamptz NOT NULL DEFAULT now(),
  user_id              uuid REFERENCES auth.users(id) ON DELETE SET NULL,
  username             text,

  -- Action
  action_type          text NOT NULL,  -- login, logout, query, export, delete, modify, view
  resource_type        text,  -- rf_capture, audio_recording, user, etc.
  resource_id          text,

  -- Request Details
  ip_address           inet,
  user_agent           text,
  session_id           uuid,

  -- Changes
  changes              jsonb,  -- Before/after for modifications

  -- Result
  success              boolean NOT NULL DEFAULT true,
  error_message        text,

  metadata             jsonb DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_audit_log_timestamp ON forensics.audit_log(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_audit_log_user ON forensics.audit_log(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_action ON forensics.audit_log(action_type);
CREATE INDEX IF NOT EXISTS idx_audit_log_resource ON forensics.audit_log(resource_type, resource_id);

-- Analysis Results (AI/ML analysis of signals/audio)
CREATE TABLE IF NOT EXISTS forensics.analysis_results (
  id                   bigserial PRIMARY KEY,
  result_uuid          uuid NOT NULL DEFAULT gen_random_uuid() UNIQUE,

  -- Association
  rf_capture_id        bigint REFERENCES forensics.rf_captures(id) ON DELETE CASCADE,
  audio_recording_id   bigint REFERENCES forensics.audio_recordings(id) ON DELETE CASCADE,

  -- Analysis Details
  analysis_type        text NOT NULL,  -- signal_classification, threat_detection, anomaly_detection
  analyzer             text NOT NULL,  -- Model/tool name
  analyzer_version     text,

  -- Results
  confidence           numeric(4,3),  -- 0.0 to 1.0
  classification       text,
  threat_level         text CHECK (threat_level IN ('none','low','medium','high','critical')),

  -- Details
  findings             jsonb NOT NULL,  -- Detailed analysis results
  recommendations      text[],

  -- Vector Embedding
  result_embedding     vector(1536),  -- For semantic search of analysis results

  -- Metadata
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
-- HELPER FUNCTIONS
-- =====================================================

-- Function to automatically log custody events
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

-- Trigger for RF captures
CREATE TRIGGER rf_captures_custody_trigger
  AFTER INSERT OR UPDATE OR DELETE ON forensics.rf_captures
  FOR EACH ROW
  EXECUTE FUNCTION forensics.log_custody_event();

-- Trigger for audio recordings
CREATE TRIGGER audio_recordings_custody_trigger
  AFTER INSERT OR UPDATE OR DELETE ON forensics.audio_recordings
  FOR EACH ROW
  EXECUTE FUNCTION forensics.log_custody_event();

-- Function for semantic search over RF captures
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
-- ROW LEVEL SECURITY (RLS)
-- =====================================================

-- Enable RLS on sensitive tables
ALTER TABLE forensics.rf_captures ENABLE ROW LEVEL SECURITY;
ALTER TABLE forensics.audio_recordings ENABLE ROW LEVEL SECURITY;
ALTER TABLE forensics.chain_of_custody ENABLE ROW LEVEL SECURITY;
ALTER TABLE forensics.audit_log ENABLE ROW LEVEL SECURITY;

-- Example policies (adjust based on your auth system)
CREATE POLICY rf_captures_read_all ON forensics.rf_captures
  FOR SELECT USING (true);

CREATE POLICY rf_captures_insert_authenticated ON forensics.rf_captures
  FOR INSERT WITH CHECK (true);

CREATE POLICY audio_recordings_read_all ON forensics.audio_recordings
  FOR SELECT USING (true);

CREATE POLICY audio_recordings_insert_authenticated ON forensics.audio_recordings
  FOR INSERT WITH CHECK (true);

-- Audit log is read-only for most users
CREATE POLICY audit_log_read_all ON forensics.audit_log
  FOR SELECT USING (true);

CREATE POLICY audit_log_insert_system ON forensics.audit_log
  FOR INSERT WITH CHECK (true);

-- =====================================================
-- SEED DATA
-- =====================================================

-- Create default admin user (change password immediately!)
INSERT INTO auth.users (email, username, full_name, password_hash, role)
VALUES (
  'admin@rf-forensics.local',
  'admin',
  'System Administrator',
  crypt('changeme', gen_salt('bf')),  -- CHANGE THIS PASSWORD!
  'admin'
) ON CONFLICT (email) DO NOTHING;

COMMENT ON TABLE forensics.rf_captures IS 'Raw RF signal captures with IQ data and embeddings';
COMMENT ON TABLE forensics.audio_recordings IS 'Demodulated audio recordings with transcripts and embeddings';
COMMENT ON TABLE forensics.chain_of_custody IS 'Complete audit trail of evidence handling';
COMMENT ON TABLE forensics.audit_log IS 'System-wide audit log of all user actions';
COMMENT ON TABLE forensics.analysis_results IS 'AI/ML analysis results for signals and audio';
