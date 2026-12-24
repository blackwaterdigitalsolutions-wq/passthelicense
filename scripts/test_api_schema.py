"""Exercise both fresh and migration D1 schema paths with SQLite."""
from pathlib import Path
import sqlite3

root = Path(__file__).resolve().parent.parent
schema = (root / "db/schema.sql").read_text()
migration = (root / "db/migrations/2026-10-22-subscriber-sync.sql").read_text()

with sqlite3.connect(":memory:") as db:
    db.executescript(schema)
    db.execute("INSERT INTO subscribers (email) VALUES (?)", ("new@example.com",))
    row = db.execute("SELECT sync_status, sync_attempts FROM subscribers").fetchone()
    assert row == ("pending", 0), row
    db.execute("INSERT INTO hits (ip_hash, kind, at) VALUES (?, ?, ?)", ("hash", "feedback", 1))
    db.execute("INSERT INTO feedback (page, rating, score, note) VALUES (?, ?, ?, ?)",
               ("/", "question report", None, "Question ID: L-001\\nCheck"))
with sqlite3.connect(":memory:") as db:
    db.execute("CREATE TABLE subscribers (id INTEGER PRIMARY KEY, email TEXT)")
    db.execute("INSERT INTO subscribers (email) VALUES (?)", ("old@example.com",))
    db.executescript(migration)
    row = db.execute("SELECT sync_status, sync_attempts, sync_error, synced_at FROM subscribers").fetchone()
    assert row == ("pending", 0, None, None), row
# Issue #1607: NCLEX answer data. Fresh schema and the migration both give the table; a repeat is ignored.
responses = (root / "db/migrations/2026-12-15-item-responses.sql").read_text()
for script in (schema, "CREATE TABLE hits (ip_hash TEXT, kind TEXT, at INTEGER);\n" + responses):
    with sqlite3.connect(":memory:") as db:
        db.executescript(script)
        db.executescript(responses)  # safe to apply twice
        ins = "INSERT OR IGNORE INTO item_responses (attempt_id, exam, mode, item_id, points, max_points) VALUES (?, ?, ?, ?, ?, ?)"
        db.execute(ins, ("a" * 32, "RN", "quiz", "RN-0201", 1, 1))
        db.execute(ins, ("a" * 32, "RN", "quiz", "RN-0201", 0, 1))
        rows = db.execute("SELECT attempt_id, exam, mode, item_id, points, max_points, length(day) FROM item_responses").fetchall()
        assert rows == [("a" * 32, "RN", "quiz", "RN-0201", 1, 1, 10)], rows
        cols = [r[1] for r in db.execute("PRAGMA table_info(item_responses)")]
        assert cols == ["id", "day", "attempt_id", "exam", "mode", "item_id", "points", "max_points"], cols
# Issue #1836: practice test counts. Same table from the fresh schema and the migration, which can run twice.
attempts = (root / "db/migrations/2026-12-24-exam-attempts.sql").read_text()
for script in (schema, attempts):
    with sqlite3.connect(":memory:") as db:
        db.executescript(script)
        db.executescript(attempts)
        db.execute("INSERT INTO exam_attempts (exam, mode, kind, questions, answered, correct) VALUES (?, ?, ?, ?, ?, ?)", ("sie", "exam", "test", 75, 70, 50))
        cols = [r[1] for r in db.execute("PRAGMA table_info(exam_attempts)")]
        assert cols == ["id", "day", "exam", "mode", "kind", "questions", "answered", "correct"], cols
print("Fresh D1 schema, subscriber migration and item_responses migration passed.")
