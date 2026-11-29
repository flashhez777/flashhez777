CREATE TABLE IF NOT EXISTS telemetry_snapshots (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  collected_at TEXT NOT NULL,
  followers INTEGER NOT NULL DEFAULT 0,
  public_repositories INTEGER NOT NULL DEFAULT 0,
  stars INTEGER NOT NULL DEFAULT 0,
  forks INTEGER NOT NULL DEFAULT 0,
  events_7d INTEGER NOT NULL DEFAULT 0,
  pushes_7d INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'unknown',
  payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_telemetry_snapshots_collected_at ON telemetry_snapshots(collected_at);
CREATE TABLE IF NOT EXISTS telemetry_events (
  event_key TEXT PRIMARY KEY,
  delivery_id TEXT,
  event_type TEXT NOT NULL,
  action TEXT NOT NULL DEFAULT '',
  repository TEXT NOT NULL DEFAULT '',
  actor TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL,
  received_at TEXT NOT NULL,
  summary TEXT NOT NULL,
  url TEXT NOT NULL DEFAULT '',
  source TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_telemetry_events_created_at ON telemetry_events(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_telemetry_events_type_created ON telemetry_events(event_type,created_at DESC);
CREATE INDEX IF NOT EXISTS idx_telemetry_events_repository ON telemetry_events(repository,created_at DESC);
CREATE TABLE IF NOT EXISTS webhook_deliveries (
  delivery_id TEXT PRIMARY KEY,
  event_name TEXT NOT NULL,
  received_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_webhook_deliveries_received_at ON webhook_deliveries(received_at DESC);
CREATE TABLE IF NOT EXISTS service_state (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
