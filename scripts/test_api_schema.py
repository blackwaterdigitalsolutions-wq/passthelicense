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
print("Fresh D1 schema and subscriber migration passed.")
