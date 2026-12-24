-- Issue #1836: one row per finished practice test on every exam except NCLEX (NCLEX attempts are counted from
-- item_responses). Apply once to the production D1 before the build's ATTEMPTS_SINCE date is set
-- (functions/api/responses.js answers 503 db_not_ready until this table exists). Safe to run again.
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
