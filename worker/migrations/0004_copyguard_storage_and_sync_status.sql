-- Durable, queryable CopyGuard scan history and unified FLASH Sync outcomes.
CREATE TABLE IF NOT EXISTS copyguard_scans (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  repository TEXT NOT NULL,
  checked_at TEXT NOT NULL,
  status TEXT NOT NULL,
  counts_json TEXT NOT NULL DEFAULT '{}',
  timeline_point_json TEXT NOT NULL DEFAULT '{}',
  payload_json TEXT NOT NULL,
  UNIQUE(repository, checked_at)
);
CREATE INDEX IF NOT EXISTS idx_copyguard_scans_repository_checked
  ON copyguard_scans(repository, checked_at DESC);

CREATE TABLE IF NOT EXISTS copyguard_activity_events (
  event_id TEXT NOT NULL,
  repository TEXT NOT NULL,
  event_type TEXT NOT NULL,
  severity TEXT NOT NULL DEFAULT 'info',
  actor TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL,
  detected_at TEXT NOT NULL,
  url TEXT NOT NULL DEFAULT '',
  payload_json TEXT NOT NULL,
  PRIMARY KEY(repository,event_id)
);
CREATE INDEX IF NOT EXISTS idx_copyguard_activity_repository_detected
  ON copyguard_activity_events(repository, detected_at DESC);
CREATE INDEX IF NOT EXISTS idx_copyguard_activity_repository_type
  ON copyguard_activity_events(repository, event_type, detected_at DESC);
CREATE INDEX IF NOT EXISTS idx_copyguard_activity_actor_detected
  ON copyguard_activity_events(actor, detected_at DESC);

ALTER TABLE sync_runs ADD COLUMN copyguard_status TEXT NOT NULL DEFAULT 'pending';
ALTER TABLE sync_runs ADD COLUMN copyguard_error_summary TEXT NOT NULL DEFAULT '';
