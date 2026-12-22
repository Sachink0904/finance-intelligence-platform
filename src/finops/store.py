import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

def connect():
    path = os.getenv("FINOPS_DB_PATH", "./finops-reviews.db")
    if path != ":memory:":
        Path(path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT, finding_id TEXT NOT NULL,
        decision TEXT NOT NULL CHECK(decision IN ('approved','rejected')),
        reviewer TEXT NOT NULL, note TEXT NOT NULL, created_at TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS audit_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT, event_type TEXT NOT NULL,
        actor TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL)""")
    return db

def record_review(finding_id: str, decision: str, reviewer: str, note: str):
    now = datetime.now(timezone.utc).isoformat()
    with connect() as db:
        cur = db.execute("INSERT INTO reviews(finding_id,decision,reviewer,note,created_at) VALUES(?,?,?,?,?)",
                         (finding_id, decision, reviewer, note, now))
        payload = {"review_id": cur.lastrowid, "finding_id": finding_id, "decision": decision}
        db.execute("INSERT INTO audit_events(event_type,actor,payload,created_at) VALUES(?,?,?,?)",
                   ("review.recorded", reviewer, json.dumps(payload, sort_keys=True), now))
        return dict(db.execute("SELECT * FROM reviews WHERE id=?", (cur.lastrowid,)).fetchone())

def list_reviews():
    with connect() as db:
        return [dict(x) for x in db.execute("SELECT * FROM reviews ORDER BY id DESC")]

def list_audit():
    with connect() as db:
        return [dict(x) for x in db.execute("SELECT * FROM audit_events ORDER BY id DESC")]
