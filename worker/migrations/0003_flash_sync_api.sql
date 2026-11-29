-- Unified FLASH Sync API orchestration history and cross-trigger lock.
CREATE TABLE IF NOT EXISTS sync_runs (
  run_id TEXT PRIMARY KEY,
  request_id TEXT UNIQUE,
  trigger TEXT NOT NULL CHECK (trigger IN ('cron', 'api')),
  started_at TEXT NOT NULL,
  finished_at TEXT,
  status TEXT NOT NULL CHECK (status IN ('running', 'healthy', 'degraded', 'stale')),
  duration_ms INTEGER,
  profile_status TEXT NOT NULL DEFAULT 'pending',
  repositories_status TEXT NOT NULL DEFAULT 'pending',
  public_events_status TEXT NOT NULL DEFAULT 'pending',
  events_7d INTEGER NOT NULL DEFAULT 0,
  pushes_7d INTEGER NOT NULL DEFAULT 0,
  configured_peers INTEGER NOT NULL DEFAULT 0,
  pending_events INTEGER NOT NULL DEFAULT 0,
  error_summary TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_sync_runs_started_at
  ON sync_runs(started_at DESC);
CREATE INDEX IF NOT EXISTS idx_sync_runs_status_started
  ON sync_runs(status, started_at DESC);

CREATE TABLE IF NOT EXISTS sync_locks (
  lock_key TEXT PRIMARY KEY,
  owner_id TEXT NOT NULL,
  expires_at TEXT NOT NULL
);
