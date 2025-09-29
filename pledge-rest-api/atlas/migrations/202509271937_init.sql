-- Atlas migration: regenerated initial schema for wellness-pledge
-- Created at: 2025-09-27 19:37:00

-- Enum types
CREATE TYPE evaluation_criterion AS ENUM (
  'running_distance',
  'running_time',
  'cycling_distance',
  'cycling_time',
  'strength_sessions',
  'recovery_score',
  'sleep_hours'
);

CREATE TYPE pledge_status AS ENUM (
  'active',
  'completed',
  'failed',
  'expired',
  'cancelled'
);

-- Users table
CREATE TABLE IF NOT EXISTS users (
  id BIGSERIAL PRIMARY KEY,
  username TEXT NOT NULL,
  email TEXT NOT NULL,
  whoop_user_id TEXT NULL,
  whoop_access_token TEXT NULL,
  whoop_refresh_token TEXT NULL,
  whoop_token_expires_at TIMESTAMPTZ NULL,
  whoop_connected BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Unique constraints / indexes for users
CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email ON users (email);
CREATE UNIQUE INDEX IF NOT EXISTS uq_users_username ON users (username);
-- Partial unique index to enforce uniqueness when whoop_user_id is provided
CREATE UNIQUE INDEX IF NOT EXISTS uq_users_whoop_user_id_not_null ON users (whoop_user_id) WHERE whoop_user_id IS NOT NULL;

-- Pledges table
CREATE TABLE IF NOT EXISTS pledges (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  amount NUMERIC(10,2) NOT NULL CHECK (amount > 0),
  task TEXT NOT NULL,
  deadline TIMESTAMPTZ NOT NULL,
  status pledge_status NOT NULL DEFAULT 'active',
  evaluation_criterion evaluation_criterion NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for pledges
CREATE INDEX IF NOT EXISTS idx_pledges_user_id ON pledges (user_id);
CREATE INDEX IF NOT EXISTS idx_pledges_status ON pledges (status);
CREATE INDEX IF NOT EXISTS idx_pledges_evalcrit ON pledges (evaluation_criterion);
CREATE INDEX IF NOT EXISTS idx_pledges_deadline ON pledges (deadline);
CREATE INDEX IF NOT EXISTS idx_pledges_created_at ON pledges (created_at);
CREATE INDEX IF NOT EXISTS idx_pledges_amount ON pledges (amount);

-- Pledge evaluations table
CREATE TABLE IF NOT EXISTS pledge_evaluations (
  id BIGSERIAL PRIMARY KEY,
  pledge_id BIGINT NOT NULL REFERENCES pledges (id) ON DELETE CASCADE,
  evaluated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  completed BOOLEAN NOT NULL,
  notes TEXT NULL,
  data_snapshot JSONB NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for pledge_evaluations
CREATE INDEX IF NOT EXISTS idx_pledge_evals_pledge_id ON pledge_evaluations (pledge_id);
CREATE INDEX IF NOT EXISTS idx_pledge_evals_created_at ON pledge_evaluations (created_at);
