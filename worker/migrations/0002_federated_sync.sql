-- Durable, idempotent multi-node telemetry federation.
ALTER TABLE telemetry_events ADD COLUMN instance_url TEXT NOT NULL DEFAULT '';
ALTER TABLE telemetry_events ADD COLUMN origin_node TEXT NOT NULL DEFAULT '';

CREATE INDEX IF NOT EXISTS idx_telemetry_events_instance_created
  ON telemetry_events(instance_url, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_telemetry_events_origin_created
  ON telemetry_events(origin_node, created_at DESC);

CREATE TABLE IF NOT EXISTS sync_outbox (
  peer_url TEXT NOT NULL,
  event_key TEXT NOT NULL,
  payload TEXT NOT NULL,
  attempts INTEGER NOT NULL DEFAULT 0,
  next_attempt_at TEXT NOT NULL,
  last_error TEXT NOT NULL DEFAULT '',
  delivered_at TEXT,
  created_at TEXT NOT NULL,
  PRIMARY KEY(peer_url, event_key)
);
CREATE INDEX IF NOT EXISTS idx_sync_outbox_pending
  ON sync_outbox(peer_url, delivered_at, next_attempt_at, created_at);

CREATE TABLE IF NOT EXISTS sync_peer_state (
  peer_url TEXT PRIMARY KEY,
  last_attempt TEXT,
  last_success TEXT,
  status TEXT NOT NULL DEFAULT 'pending',
  last_error TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS sync_nodes (
  node_id TEXT PRIMARY KEY,
  last_seen_at TEXT NOT NULL,
  events_received INTEGER NOT NULL DEFAULT 0,
  last_batch_id TEXT,
  last_error TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_sync_nodes_last_seen
  ON sync_nodes(last_seen_at DESC);

CREATE TABLE IF NOT EXISTS sync_batches (
  batch_id TEXT PRIMARY KEY,
  node_id TEXT NOT NULL,
  received_at TEXT NOT NULL,
  event_count INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_sync_batches_received
  ON sync_batches(received_at DESC);
