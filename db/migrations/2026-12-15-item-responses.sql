-- Issue #1607: NCLEX answer data for item calibration. Apply once to the production D1 before turning on
-- RESPONSES_ENABLED (functions/api/responses.js answers 503 db_not_ready until this table exists).
-- Safe to run again: both statements use IF NOT EXISTS.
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
