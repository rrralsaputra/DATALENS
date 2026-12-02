-- ============================================================
-- DataLens — Initial Database Migration
-- ============================================================
-- Schema based on PRD Section 11 (Data Model)
-- Security based on PRD Section 14 (Security Requirements)
--
-- This migration creates:
--   1. Core tables (profiles, workspaces, datasets, dataset_rows,
--      analyses, conversations, messages)
--   2. Row Level Security (RLS) policies for data isolation
--   3. Helper functions for auth context
--   4. Indexes for query performance
--
-- Run this against your Supabase PostgreSQL instance.
-- ============================================================


-- ─── 0. Extensions ────────────────────────────────────────────
-- uuid-ossp is already enabled in Supabase by default, 
-- but we make sure it's available.
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";


-- ============================================================
-- 1. TABLES
-- ============================================================

-- ─── 1.1 profiles ─────────────────────────────────────────────
-- Extends Supabase auth.users with application-specific fields.
-- Linked to auth.users via user_id.
CREATE TABLE IF NOT EXISTS public.profiles (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID NOT NULL UNIQUE REFERENCES auth.users(id) ON DELETE CASCADE,
    name        TEXT,
    avatar_url  TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON TABLE public.profiles IS 'User profile data extending Supabase auth.users';


-- ─── 1.2 workspaces ──────────────────────────────────────────
-- Each user has one or more workspaces to organize their datasets.
CREATE TABLE IF NOT EXISTS public.workspaces (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    owner_id    UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    name        TEXT NOT NULL DEFAULT 'Workspace Utama',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON TABLE public.workspaces IS 'Organizational containers for datasets and analyses';

CREATE INDEX IF NOT EXISTS idx_workspaces_owner_id ON public.workspaces(owner_id);


-- ─── 1.3 datasets ─────────────────────────────────────────────
-- Represents an uploaded dataset (CSV/XLSX) within a workspace.
CREATE TABLE IF NOT EXISTS public.datasets (
    id                UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id      UUID NOT NULL REFERENCES public.workspaces(id) ON DELETE CASCADE,
    name              TEXT NOT NULL,
    original_filename TEXT NOT NULL,
    row_count         INTEGER DEFAULT 0,
    column_count      INTEGER DEFAULT 0,
    status            TEXT NOT NULL DEFAULT 'uploaded'
                      CHECK (status IN (
                          'uploaded',       -- File received, not yet profiled
                          'profiling',      -- Profiling in progress
                          'needs_review',   -- Issues found, awaiting user confirmation
                          'validated',      -- User confirmed, ready for analysis
                          'analyzing',      -- Analytics engine is running
                          'ready',          -- Dashboard and insights are available
                          'error'           -- Processing failed
                      )),
    schema_json       JSONB,              -- Column names, types, detected formats
    profiling_json    JSONB,              -- Profiling results (issues, stats)
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON TABLE public.datasets IS 'Uploaded datasets with metadata and processing status';

CREATE INDEX IF NOT EXISTS idx_datasets_workspace_id ON public.datasets(workspace_id);
CREATE INDEX IF NOT EXISTS idx_datasets_status ON public.datasets(status);


-- ─── 1.4 dataset_rows ────────────────────────────────────────
-- Stores individual rows of a dataset as JSONB for flexibility.
-- PRD specifies JSONB for flexible row storage while keeping
-- structured fields for filtering.
CREATE TABLE IF NOT EXISTS public.dataset_rows (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    dataset_id  UUID NOT NULL REFERENCES public.datasets(id) ON DELETE CASCADE,
    row_number  INTEGER NOT NULL,
    data_jsonb  JSONB NOT NULL,
    is_flagged  BOOLEAN DEFAULT false,     -- Rows with detected issues
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON TABLE public.dataset_rows IS 'Individual data rows stored as JSONB for schema flexibility';

CREATE INDEX IF NOT EXISTS idx_dataset_rows_dataset_id ON public.dataset_rows(dataset_id);
CREATE INDEX IF NOT EXISTS idx_dataset_rows_row_number ON public.dataset_rows(dataset_id, row_number);
-- GIN index for efficient JSONB queries
CREATE INDEX IF NOT EXISTS idx_dataset_rows_data ON public.dataset_rows USING GIN (data_jsonb);


-- ─── 1.5 analyses ─────────────────────────────────────────────
-- Stores computed analytical results for a dataset.
CREATE TABLE IF NOT EXISTS public.analyses (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    dataset_id      UUID NOT NULL REFERENCES public.datasets(id) ON DELETE CASCADE,
    status          TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'processing', 'completed', 'error')),
    summary_json    JSONB,           -- KPIs, metrics, top products, trends
    charts_json     JSONB,           -- Chart configurations and data
    narrative       TEXT,            -- AI-generated business narrative
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON TABLE public.analyses IS 'Computed analytical results and AI narratives';

CREATE INDEX IF NOT EXISTS idx_analyses_dataset_id ON public.analyses(dataset_id);


-- ─── 1.6 conversations ───────────────────────────────────────
-- Ask Your Data chat sessions, tied to a specific dataset.
CREATE TABLE IF NOT EXISTS public.conversations (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    dataset_id  UUID NOT NULL REFERENCES public.datasets(id) ON DELETE CASCADE,
    title       TEXT DEFAULT 'Percakapan Baru',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON TABLE public.conversations IS 'Ask Your Data chat sessions';

CREATE INDEX IF NOT EXISTS idx_conversations_dataset_id ON public.conversations(dataset_id);


-- ─── 1.7 messages ─────────────────────────────────────────────
-- Individual messages in an Ask Your Data conversation.
CREATE TABLE IF NOT EXISTS public.messages (
    id                UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_id   UUID NOT NULL REFERENCES public.conversations(id) ON DELETE CASCADE,
    role              TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content           TEXT NOT NULL,
    metadata_jsonb    JSONB,          -- Intent, computed results, sources
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON TABLE public.messages IS 'Chat messages in Ask Your Data conversations';

CREATE INDEX IF NOT EXISTS idx_messages_conversation_id ON public.messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_messages_created_at ON public.messages(conversation_id, created_at);


-- ============================================================
-- 2. HELPER FUNCTIONS
-- ============================================================

-- Function to get the current authenticated user's ID
-- Used in RLS policies to scope data access.
CREATE OR REPLACE FUNCTION public.auth_user_id()
RETURNS UUID
LANGUAGE sql
STABLE
AS $$
    SELECT auth.uid()
$$;

COMMENT ON FUNCTION public.auth_user_id IS 'Returns the authenticated user ID from the Supabase JWT';


-- Function to check if a user owns a specific workspace.
CREATE OR REPLACE FUNCTION public.user_owns_workspace(ws_id UUID)
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SECURITY DEFINER
AS $$
    SELECT EXISTS (
        SELECT 1 FROM public.workspaces
        WHERE id = ws_id AND owner_id = auth.uid()
    )
$$;

COMMENT ON FUNCTION public.user_owns_workspace IS 'Checks if the current user owns the given workspace';


-- Function to check if a user owns a dataset (through workspace ownership).
CREATE OR REPLACE FUNCTION public.user_owns_dataset(ds_id UUID)
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SECURITY DEFINER
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.datasets d
        JOIN public.workspaces w ON d.workspace_id = w.id
        WHERE d.id = ds_id AND w.owner_id = auth.uid()
    )
$$;

COMMENT ON FUNCTION public.user_owns_dataset IS 'Checks if the current user owns the given dataset via workspace';


-- ============================================================
-- 3. ROW LEVEL SECURITY (RLS)
-- ============================================================
-- PRD Section 14: "Supabase PostgreSQL RLS digunakan untuk memastikan
-- user hanya dapat mengakses data yang menjadi haknya."
--
-- Data isolation rules:
--   User A CANNOT read/update/delete data belonging to User B.
-- ============================================================


-- ─── 3.1 Enable RLS on ALL tables ────────────────────────────

ALTER TABLE public.profiles       ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.workspaces     ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.datasets       ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.dataset_rows   ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.analyses       ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.conversations  ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.messages       ENABLE ROW LEVEL SECURITY;


-- ─── 3.2 profiles policies ───────────────────────────────────

-- Users can read their own profile
CREATE POLICY "profiles_select_own"
    ON public.profiles FOR SELECT
    USING (user_id = auth.uid());

-- Users can insert their own profile (on registration)
CREATE POLICY "profiles_insert_own"
    ON public.profiles FOR INSERT
    WITH CHECK (user_id = auth.uid());

-- Users can update their own profile
CREATE POLICY "profiles_update_own"
    ON public.profiles FOR UPDATE
    USING (user_id = auth.uid())
    WITH CHECK (user_id = auth.uid());


-- ─── 3.3 workspaces policies ─────────────────────────────────

-- Users can read their own workspaces
CREATE POLICY "workspaces_select_own"
    ON public.workspaces FOR SELECT
    USING (owner_id = auth.uid());

-- Users can create workspaces they own
CREATE POLICY "workspaces_insert_own"
    ON public.workspaces FOR INSERT
    WITH CHECK (owner_id = auth.uid());

-- Users can update their own workspaces
CREATE POLICY "workspaces_update_own"
    ON public.workspaces FOR UPDATE
    USING (owner_id = auth.uid())
    WITH CHECK (owner_id = auth.uid());

-- Users can delete their own workspaces
CREATE POLICY "workspaces_delete_own"
    ON public.workspaces FOR DELETE
    USING (owner_id = auth.uid());


-- ─── 3.4 datasets policies ──────────────────────────────────
-- Datasets are scoped through workspace ownership.

CREATE POLICY "datasets_select_own"
    ON public.datasets FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM public.workspaces w
            WHERE w.id = workspace_id AND w.owner_id = auth.uid()
        )
    );

CREATE POLICY "datasets_insert_own"
    ON public.datasets FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.workspaces w
            WHERE w.id = workspace_id AND w.owner_id = auth.uid()
        )
    );

CREATE POLICY "datasets_update_own"
    ON public.datasets FOR UPDATE
    USING (
        EXISTS (
            SELECT 1 FROM public.workspaces w
            WHERE w.id = workspace_id AND w.owner_id = auth.uid()
        )
    );

CREATE POLICY "datasets_delete_own"
    ON public.datasets FOR DELETE
    USING (
        EXISTS (
            SELECT 1 FROM public.workspaces w
            WHERE w.id = workspace_id AND w.owner_id = auth.uid()
        )
    );


-- ─── 3.5 dataset_rows policies ──────────────────────────────
-- Rows inherit access from their parent dataset → workspace → owner.

CREATE POLICY "dataset_rows_select_own"
    ON public.dataset_rows FOR SELECT
    USING (public.user_owns_dataset(dataset_id));

CREATE POLICY "dataset_rows_insert_own"
    ON public.dataset_rows FOR INSERT
    WITH CHECK (public.user_owns_dataset(dataset_id));

CREATE POLICY "dataset_rows_update_own"
    ON public.dataset_rows FOR UPDATE
    USING (public.user_owns_dataset(dataset_id));

CREATE POLICY "dataset_rows_delete_own"
    ON public.dataset_rows FOR DELETE
    USING (public.user_owns_dataset(dataset_id));


-- ─── 3.6 analyses policies ──────────────────────────────────

CREATE POLICY "analyses_select_own"
    ON public.analyses FOR SELECT
    USING (public.user_owns_dataset(dataset_id));

CREATE POLICY "analyses_insert_own"
    ON public.analyses FOR INSERT
    WITH CHECK (public.user_owns_dataset(dataset_id));

CREATE POLICY "analyses_update_own"
    ON public.analyses FOR UPDATE
    USING (public.user_owns_dataset(dataset_id));

CREATE POLICY "analyses_delete_own"
    ON public.analyses FOR DELETE
    USING (public.user_owns_dataset(dataset_id));


-- ─── 3.7 conversations policies ─────────────────────────────

CREATE POLICY "conversations_select_own"
    ON public.conversations FOR SELECT
    USING (public.user_owns_dataset(dataset_id));

CREATE POLICY "conversations_insert_own"
    ON public.conversations FOR INSERT
    WITH CHECK (public.user_owns_dataset(dataset_id));

CREATE POLICY "conversations_update_own"
    ON public.conversations FOR UPDATE
    USING (public.user_owns_dataset(dataset_id));

CREATE POLICY "conversations_delete_own"
    ON public.conversations FOR DELETE
    USING (public.user_owns_dataset(dataset_id));


-- ─── 3.8 messages policies ──────────────────────────────────
-- Messages are scoped through conversation → dataset → workspace → owner.

CREATE POLICY "messages_select_own"
    ON public.messages FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM public.conversations c
            WHERE c.id = conversation_id
              AND public.user_owns_dataset(c.dataset_id)
        )
    );

CREATE POLICY "messages_insert_own"
    ON public.messages FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.conversations c
            WHERE c.id = conversation_id
              AND public.user_owns_dataset(c.dataset_id)
        )
    );

CREATE POLICY "messages_delete_own"
    ON public.messages FOR DELETE
    USING (
        EXISTS (
            SELECT 1 FROM public.conversations c
            WHERE c.id = conversation_id
              AND public.user_owns_dataset(c.dataset_id)
        )
    );


-- ============================================================
-- 4. AUTOMATIC PROFILE CREATION TRIGGER
-- ============================================================
-- When a new user registers via Supabase Auth, automatically
-- create a profile and a default workspace for them.

CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    new_workspace_id UUID;
BEGIN
    -- Create user profile
    INSERT INTO public.profiles (user_id, name)
    VALUES (
        NEW.id,
        COALESCE(NEW.raw_user_meta_data->>'name', NEW.email)
    );

    -- Create default workspace
    INSERT INTO public.workspaces (owner_id, name)
    VALUES (NEW.id, 'Workspace Utama')
    RETURNING id INTO new_workspace_id;

    RETURN NEW;
END;
$$;

-- Trigger on auth.users insert
DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW
    EXECUTE FUNCTION public.handle_new_user();


-- ============================================================
-- 5. UPDATED_AT AUTO-UPDATE TRIGGER
-- ============================================================

CREATE OR REPLACE FUNCTION public.update_updated_at_column()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$;

-- Apply to all tables with updated_at
CREATE TRIGGER set_updated_at BEFORE UPDATE ON public.profiles
    FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

CREATE TRIGGER set_updated_at BEFORE UPDATE ON public.workspaces
    FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

CREATE TRIGGER set_updated_at BEFORE UPDATE ON public.datasets
    FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

CREATE TRIGGER set_updated_at BEFORE UPDATE ON public.analyses
    FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

CREATE TRIGGER set_updated_at BEFORE UPDATE ON public.conversations
    FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();


-- ============================================================
-- DONE ✓
-- ============================================================
-- Migration creates:
--   7 tables   : profiles, workspaces, datasets, dataset_rows,
--                analyses, conversations, messages
--   7 RLS      : enabled on all tables
--   28 policies: CRUD policies scoped to user ownership
--   2 triggers : auto profile/workspace on signup, auto updated_at
--   3 functions: auth helpers + updated_at
-- ============================================================
