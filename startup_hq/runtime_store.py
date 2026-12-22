"""Durable SQLite task queue and append-only activity log."""
from pathlib import Path
from datetime import datetime, timezone
import json, os, sqlite3, uuid

def utcnow():
    return datetime.now(timezone.utc).isoformat()

class RuntimeStore:
    def __init__(self, root=None):
        self.root = Path(root or os.getenv("STARTUP_HQ_DATA_DIR", "runs"))
        self.root.mkdir(parents=True, exist_ok=True)
        self.db_path = self.root / "runtime.sqlite3"
        self._init()

    def connect(self):
        db = sqlite3.connect(self.db_path, timeout=30)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA busy_timeout=30000")
        return db

    def _init(self):
        with self.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS tasks (
              id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL,
              status TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
              started_at TEXT, finished_at TEXT, result_path TEXT, error TEXT
            );
            CREATE TABLE IF NOT EXISTS events (
              id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
              task_id TEXT, agent TEXT NOT NULL, event TEXT NOT NULL,
              detail TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status, created_at);
            CREATE INDEX IF NOT EXISTS idx_events_created ON events(id DESC);
            """)

    def event(self, agent, event, detail="", task_id=None):
        with self.connect() as db:
            db.execute("INSERT INTO events(created_at,task_id,agent,event,detail) VALUES(?,?,?,?,?)",
                       (utcnow(), task_id, agent, event, str(detail)[:12000]))

    def enqueue(self, kind="board_meeting", payload=None):
        if kind != "board_meeting":
            raise ValueError("Only board_meeting tasks are currently supported.")
        payload = payload or {}
        task_id, now = str(uuid.uuid4()), utcnow()
        with self.connect() as db:
            db.execute("INSERT INTO tasks(id,kind,payload,status,created_at,updated_at) VALUES(?,?,?,?,?,?)",
                       (task_id, kind, json.dumps(payload), "queued", now, now))
        self.event("Founder", "task_queued", f"Queued {kind}", task_id)
        return task_id

    def requeue_stale(self, stale_minutes=180):
        """Recover jobs left running after a Colab/runtime crash."""
        from datetime import timedelta
        cutoff = (datetime.now(timezone.utc) - timedelta(minutes=stale_minutes)).isoformat()
        with self.connect() as db:
            rows = db.execute("SELECT id FROM tasks WHERE status='running' AND updated_at < ?", (cutoff,)).fetchall()
            for row in rows:
                db.execute("UPDATE tasks SET status='queued',updated_at=?,started_at=NULL WHERE id=?",
                           (utcnow(), row["id"]))
        for row in rows:
            self.event("Worker", "stale_task_requeued", f"Recovered after {stale_minutes} minutes without update", row["id"])
        return len(rows)

    def claim(self):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM tasks WHERE status='queued' ORDER BY created_at LIMIT 1").fetchone()
            if row is None:
                db.commit()
                return None
            now = utcnow()
            db.execute("UPDATE tasks SET status='running',started_at=?,updated_at=? WHERE id=?",
                       (now, now, row["id"]))
            db.commit()
            return dict(row)

    def finish(self, task_id, result_path):
        with self.connect() as db:
            db.execute("UPDATE tasks SET status='completed',result_path=?,updated_at=?,finished_at=? WHERE id=?",
                       (result_path, utcnow(), utcnow(), task_id))
        self.event("Worker", "task_completed", result_path, task_id)

    def fail(self, task_id, error):
        with self.connect() as db:
            db.execute("UPDATE tasks SET status='failed',error=?,updated_at=?,finished_at=? WHERE id=?",
                       (str(error)[:12000], utcnow(), utcnow(), task_id))
        self.event("Worker", "task_failed", str(error), task_id)

    def tasks(self, limit=100):
        with self.connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?", (limit,))]
    def events(self, limit=200):
        with self.connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,))]
