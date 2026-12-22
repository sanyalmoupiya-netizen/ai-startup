"""Durable SQLite task queue, CRM, approval inbox and append-only activity log."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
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
              task_id TEXT, agent TEXT NOT NULL, event TEXT NOT NULL, detail TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS approvals (
              id TEXT PRIMARY KEY, category TEXT NOT NULL, title TEXT NOT NULL,
              payload TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL, reviewer_note TEXT DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS prospects (
              id TEXT PRIMARY KEY, company TEXT NOT NULL, website TEXT NOT NULL UNIQUE,
              source TEXT, pain_hypothesis TEXT, contact_status TEXT DEFAULT 'uncontacted',
              created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS metrics (
              id INTEGER PRIMARY KEY AUTOINCREMENT, metric TEXT NOT NULL,
              value REAL NOT NULL, unit TEXT DEFAULT '', recorded_at TEXT NOT NULL, note TEXT DEFAULT ''
            );
            CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status, created_at);
            CREATE INDEX IF NOT EXISTS idx_events_created ON events(id DESC);
            CREATE INDEX IF NOT EXISTS idx_approvals_status ON approvals(status, created_at);
            """)
            # Lightweight forward-compatible migration for databases created by older releases.
            cols={x["name"] for x in db.execute("PRAGMA table_info(tasks)")}
            if "result_path" not in cols: db.execute("ALTER TABLE tasks ADD COLUMN result_path TEXT")
            if "error" not in cols: db.execute("ALTER TABLE tasks ADD COLUMN error TEXT")

    def event(self, agent, event, detail="", task_id=None):
        with self.connect() as db:
            db.execute("INSERT INTO events(created_at,task_id,agent,event,detail) VALUES(?,?,?,?,?)",
                       (utcnow(), task_id, agent, event, str(detail)[:12000]))

    def enqueue(self, kind="board_meeting", payload=None):
        allowed={"board_meeting","build_spec","prospect_research","draft_outreach","publish_code"}
        if kind not in allowed:
            raise ValueError(f"Unsupported task kind: {kind}")
        task_id, now = str(uuid.uuid4()), utcnow()
        with self.connect() as db:
            db.execute("INSERT INTO tasks(id,kind,payload,status,created_at,updated_at) VALUES(?,?,?,?,?,?)",
                       (task_id, kind, json.dumps(payload or {}), "queued", now, now))
        self.event("Founder", "task_queued", f"Queued {kind}", task_id)
        return task_id

    def requeue_stale(self, stale_minutes=180):
        cutoff=(datetime.now(timezone.utc)-timedelta(minutes=stale_minutes)).isoformat()
        with self.connect() as db:
            rows=db.execute("SELECT id FROM tasks WHERE status='running' AND updated_at < ?",(cutoff,)).fetchall()
            for row in rows:
                db.execute("UPDATE tasks SET status='queued',updated_at=?,started_at=NULL WHERE id=?",(utcnow(),row["id"]))
        for row in rows: self.event("Worker","stale_task_requeued",f"Recovered after {stale_minutes} minutes",row["id"])
        return len(rows)

    def claim(self):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT * FROM tasks WHERE status='queued' ORDER BY created_at LIMIT 1").fetchone()
            if row is None: db.commit(); return None
            now=utcnow()
            db.execute("UPDATE tasks SET status='running',started_at=?,updated_at=? WHERE id=?",(now,now,row["id"]))
            db.commit()
            return dict(row)

    def finish(self, task_id, result_path):
        with self.connect() as db:
            db.execute("UPDATE tasks SET status='completed',result_path=?,updated_at=?,finished_at=? WHERE id=?",
                       (result_path,utcnow(),utcnow(),task_id))
        self.event("Worker","task_completed",result_path,task_id)

    def fail(self, task_id, error):
        with self.connect() as db:
            db.execute("UPDATE tasks SET status='failed',error=?,updated_at=?,finished_at=? WHERE id=?",
                       (str(error)[:12000],utcnow(),utcnow(),task_id))
        self.event("Worker","task_failed",str(error),task_id)

    def tasks(self, limit=100):
        with self.connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?",(limit,))]
    def events(self, limit=200):
        with self.connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?",(limit,))]

    def add_approval(self, category, title, payload):
        aid,now=str(uuid.uuid4()),utcnow()
        with self.connect() as db:
            db.execute("INSERT INTO approvals(id,category,title,payload,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                       (aid,category,title,json.dumps(payload), "pending",now,now))
        self.event("Approval","approval_requested",title)
        return aid
    def approvals(self, status=None):
        with self.connect() as db:
            if status: rows=db.execute("SELECT * FROM approvals WHERE status=? ORDER BY created_at DESC",(status,))
            else: rows=db.execute("SELECT * FROM approvals ORDER BY created_at DESC")
            out=[]
            for r in rows:
                x=dict(r); x["payload"]=json.loads(x["payload"]); out.append(x)
            return out
    def review_approval(self, approval_id, decision, note=""):
        if decision not in {"approved","rejected"}: raise ValueError("Invalid approval decision")
        with self.connect() as db:
            db.execute("UPDATE approvals SET status=?,updated_at=?,reviewer_note=? WHERE id=? AND status='pending'",
                       (decision,utcnow(),note,approval_id))
        self.event("Founder","approval_"+decision,approval_id+" "+note)

    def add_prospect(self, company, website, source="", pain_hypothesis=""):
        with self.connect() as db:
            db.execute("INSERT OR IGNORE INTO prospects(id,company,website,source,pain_hypothesis,created_at) VALUES(?,?,?,?,?,?)",
                       (str(uuid.uuid4()),company,website,source,pain_hypothesis,utcnow()))
        self.event("Sales","prospect_saved",f"{company} | {website}")
    def update_prospect_status(self, prospect_id, status):
        allowed={"uncontacted","researching","draft_ready","contacted","replied","qualified","disqualified"}
        if status not in allowed: raise ValueError("Unsupported prospect status")
        with self.connect() as db:
            db.execute("UPDATE prospects SET contact_status=? WHERE id=?",(status,prospect_id))
        self.event("Sales","prospect_status_updated",f"{prospect_id}: {status}")

    def prospects(self, limit=300):
        with self.connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM prospects ORDER BY created_at DESC LIMIT ?",(limit,))]
    def add_metric(self, metric, value, unit="", note=""):
        with self.connect() as db:
            db.execute("INSERT INTO metrics(metric,value,unit,recorded_at,note) VALUES(?,?,?,?,?)",
                       (metric,float(value),unit,utcnow(),note))
        self.event("Finance","metric_recorded",f"{metric}={value} {unit} {note}")
    def metrics(self, limit=200):
        with self.connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM metrics ORDER BY recorded_at DESC LIMIT ?",(limit,))]
