-- D1 database: passthelicense-site (binding name DB). Issue #91.
-- Apply this file once to the production D1 (issue #287). The functions no longer create tables per request;
-- if a table is missing they answer 503 {"error":"db_not_ready"} until this is applied.
CREATE TABLE IF NOT EXISTS subscribers (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  email TEXT NOT NULL UNIQUE COLLATE NOCASE,
  source_page TEXT,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  status TEXT NOT NULL DEFAULT 'active',
  -- Newsletter provider (Buttondown) enrollment, issue #352: pending, synced or failed.
  -- Existing databases get these columns from db/migrations/2026-10-22-subscriber-sync.sql.
  sync_status TEXT NOT NULL DEFAULT 'pending',
  sync_error TEXT,
  sync_attempts INTEGER NOT NULL DEFAULT 0,
  synced_at TEXT
);
CREATE TABLE IF NOT EXISTS feedback (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
  page TEXT,
  rating TEXT NOT NULL,
  score INTEGER,
  note TEXT
);
-- Spam limiter. Stores a one-way hash of the visitor IP (salted with the date), never the IP itself.
-- Rows older than a day are deleted on every request.
CREATE TABLE IF NOT EXISTS hits (
  ip_hash TEXT NOT NULL,
  kind TEXT NOT NULL,
  at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS hits_lookup ON hits (ip_hash, kind, at);
