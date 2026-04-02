-- ViralGen AI - Supabase Table Setup
-- Run this in Supabase SQL Editor (Dashboard -> SQL Editor -> New Query)
-- These tables replace the old MongoDB collections

-- 1. Processing History table (replaces MongoDB 'processing_history' collection)
CREATE TABLE IF NOT EXISTS processing_history (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    user_email TEXT DEFAULT '',
    original_filename TEXT DEFAULT '',
    processed_filename TEXT DEFAULT '',
    filter_used TEXT DEFAULT 'none',
    tool_used TEXT DEFAULT 'single_process',
    quality_score INTEGER DEFAULT 0,
    platform TEXT DEFAULT 'original',
    creative_mode TEXT DEFAULT 'none',
    category TEXT DEFAULT 'none',
    features_used JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 2. Bulk Jobs table (replaces MongoDB 'bulk_jobs' collection)
CREATE TABLE IF NOT EXISTS bulk_jobs (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    filenames JSONB DEFAULT '[]'::jsonb,
    operation TEXT DEFAULT '',
    status TEXT DEFAULT 'completed',
    count INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 3. Indexes for performance
CREATE INDEX IF NOT EXISTS idx_processing_history_user_id ON processing_history(user_id);
CREATE INDEX IF NOT EXISTS idx_processing_history_created_at ON processing_history(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_bulk_jobs_user_id ON bulk_jobs(user_id);

-- 4. Enable Row Level Security (RLS) - IMPORTANT for Supabase
ALTER TABLE processing_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE bulk_jobs ENABLE ROW LEVEL SECURITY;

-- 5. RLS Policies - Allow all operations via service_role key
-- Since we're using the service_role key from Django backend, 
-- we allow all operations. The Django app handles auth via sessions.
CREATE POLICY "Allow all for service role" ON processing_history
    FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "Allow all for service role" ON bulk_jobs
    FOR ALL USING (true) WITH CHECK (true);

-- ============================================================
-- 6. USERS demo table (required for Supabase JS client demo)
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Enable RLS
ALTER TABLE users ENABLE ROW LEVEL SECURITY;

-- Allow ALL operations for anon key (frontend JS client)
CREATE POLICY "Allow anon all" ON users
    FOR ALL TO anon USING (true) WITH CHECK (true);
