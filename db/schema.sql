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
-- NCLEX answer data for item calibration (issue #1607). One row per item answered in a finished practice
-- exam, topic quiz or case study set. attempt_id is a random value made fresh for each finished attempt
-- (not stored on the device, not linked to any other attempt or visitor); the day is the only time kept.
-- No IP address, IP hash, name, email or answer text is stored. Existing databases get this table from
-- db/migrations/2026-12-15-item-responses.sql.
CREATE TABLE IF NOT EXISTS item_responses (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  day TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d','now')),
  attempt_id TEXT NOT NULL,
  exam TEXT NOT NULL,
  mode TEXT NOT NULL,
  item_id TEXT NOT NULL,
  points INTEGER NOT NULL,
  max_points INTEGER NOT NULL,
  UNIQUE (attempt_id, item_id)
);
CREATE INDEX IF NOT EXISTS item_responses_item ON item_responses (item_id);

CREATE TABLE IF NOT EXISTS exam_attempts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  day TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d','now')),
  exam TEXT NOT NULL,
  mode TEXT NOT NULL,
  kind TEXT NOT NULL,
  questions INTEGER NOT NULL,
  answered INTEGER NOT NULL,
  correct INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS exam_attempts_day ON exam_attempts (day, exam);
