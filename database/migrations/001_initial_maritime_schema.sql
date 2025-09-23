-- Initial Maritime Forensics Migration
-- Applies schema, RLS, indexes, and extension setup for Supabase
BEGIN;

-- Ensure extensions (Supabase projects generally have these available)
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Include schema DDL (duplicated for idempotent migration)
\i ../schema/maritime_forensics.sql

COMMIT;
