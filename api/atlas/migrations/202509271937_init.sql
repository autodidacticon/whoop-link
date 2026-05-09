-- Atlas migration: regenerated initial schema for wellness-pledge
-- Created at: 2025-09-27 19:37:00
-- Updated at: 2026-03-11 (evaluation preset redesign)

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
CREATE UNIQUE INDEX IF NOT EXISTS uq_users_whoop_user_id_not_null ON users (whoop_user_id) WHERE whoop_user_id IS NOT NULL;

-- Evaluation presets table
-- Each row defines HOW a pledge type is evaluated: what data to fetch,
-- what metric to extract, how to aggregate, and how to compare.
CREATE TABLE IF NOT EXISTS evaluation_presets (
  id TEXT PRIMARY KEY,
  label TEXT NOT NULL,
  description TEXT,
  data_source TEXT NOT NULL CHECK (data_source IN ('workout', 'recovery', 'sleep')),
  sport_filter TEXT,  -- NULL means all sports; e.g., 'running', 'cycling', 'strength'
  metric TEXT NOT NULL,
  aggregation TEXT NOT NULL DEFAULT 'sum'
    CHECK (aggregation IN ('sum', 'average', 'count', 'max', 'min', 'count_above')),
  comparison TEXT NOT NULL DEFAULT 'gte'
    CHECK (comparison IN ('gte', 'lte')),
  default_unit TEXT NOT NULL,
  unit_type TEXT NOT NULL
    CHECK (unit_type IN ('distance', 'duration', 'duration_ms', 'energy', 'count', 'score')),
  default_target DOUBLE PRECISION,
  aggregation_threshold DOUBLE PRECISION,  -- For count_above: the threshold value
  step DOUBLE PRECISION NOT NULL DEFAULT 1,
  min_value DOUBLE PRECISION NOT NULL DEFAULT 0,
  sort_order INT NOT NULL DEFAULT 0,
  active BOOLEAN NOT NULL DEFAULT TRUE
);

-- Pledges table
CREATE TABLE IF NOT EXISTS pledges (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  amount NUMERIC(10,2) NOT NULL CHECK (amount > 0),
  task TEXT NOT NULL,
  target_value DOUBLE PRECISION NOT NULL CHECK (target_value > 0),
  target_unit TEXT NOT NULL,
  starts_at TIMESTAMPTZ,  -- NULL defaults to created_at for evaluation window
  deadline TIMESTAMPTZ NOT NULL,
  status TEXT NOT NULL DEFAULT 'active'
    CHECK (status IN ('active', 'completed', 'failed', 'expired', 'cancelled', 'paid')),
  evaluation_criterion TEXT NOT NULL REFERENCES evaluation_presets (id),
  is_public BOOLEAN NOT NULL DEFAULT TRUE,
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
  actual_value DOUBLE PRECISION NULL,
  actual_unit TEXT NULL,
  notes TEXT NULL,
  data_snapshot JSONB NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for pledge_evaluations
CREATE INDEX IF NOT EXISTS idx_pledge_evals_pledge_id ON pledge_evaluations (pledge_id);
CREATE INDEX IF NOT EXISTS idx_pledge_evals_created_at ON pledge_evaluations (created_at);

-- Seed evaluation presets
INSERT INTO evaluation_presets (id, label, description, data_source, sport_filter, metric, aggregation, comparison, default_unit, unit_type, default_target, aggregation_threshold, step, min_value, sort_order) VALUES
  ('running_distance',             'Running Distance',    'Total running distance tracked by WHOOP over the pledge period.',                              'workout',  'running',  'distance_meter',                'sum',     'gte', 'km',       'distance',    5,    NULL, 0.5,  0.5,  1),
  ('running_duration',             'Running Duration',    'Total time spent running during the pledge period.',                                           'workout',  'running',  'duration_seconds',              'sum',     'gte', 'minutes',  'duration',    30,   NULL, 5,    5,    2),
  ('cycling_distance',             'Cycling Distance',    'Total cycling distance recorded during the pledge period.',                                    'workout',  'cycling',  'distance_meter',                'sum',     'gte', 'km',       'distance',    10,   NULL, 1,    1,    3),
  ('cycling_duration',             'Cycling Duration',    'Total time spent cycling during the pledge period.',                                           'workout',  'cycling',  'duration_seconds',              'sum',     'gte', 'minutes',  'duration',    30,   NULL, 5,    5,    4),
  ('strength_training_sessions',   'Strength Sessions',   'Number of strength training sessions logged on WHOOP.',                                       'workout',  'strength', 'session_count',                 'sum',     'gte', 'sessions', 'count',       3,    NULL, 1,    1,    5),
  ('recovery_score',               'Recovery Score',      'Average WHOOP recovery score over the pledge period (0-100).',                                 'recovery', NULL,       'recovery_score',                'average', 'gte', '%',        'score',       70,   NULL, 1,    0,    6),
  ('sleep_score',                  'Sleep Score',         'Average sleep performance percentage over the pledge period (0-100).',                         'sleep',    NULL,       'sleep_performance_percentage',  'average', 'gte', '%',        'score',       70,   NULL, 1,    0,    7),
  ('heart_rate_zones',             'Heart Rate Zones',    'Time spent in high-intensity heart rate zones (4-5) across all workouts.',                     'workout',  NULL,       'high_zone_duration_ms',         'sum',     'gte', 'minutes',  'duration_ms', 30,   NULL, 5,    5,    8),
  ('calories_burned',              'Calories Burned',     'Total calories burned across all workouts during the pledge period.',                          'workout',  NULL,       'kilojoule',                     'sum',     'gte', 'kcal',     'energy',      500,  NULL, 50,   50,   9)
ON CONFLICT (id) DO NOTHING;

-- Insert evaluator service account
INSERT INTO users (username, email, whoop_connected, created_at, updated_at)
VALUES (
  'evaluator-service',
  'evaluator@system.internal',
  FALSE,
  NOW(),
  NOW()
)
ON CONFLICT (username) DO NOTHING;
