"""Founder-controlled product pilots, feedback and release approvals.

This module deliberately records approvals; it never sends messages, deploys code,
merges pull requests, or spends money.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json
import sqlite3
import uuid


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ProductOps:
    def __init__(self, data_dir="runs"):
        self.db_path = Path(data_dir) / "runtime.sqlite3"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS products (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, summary TEXT NOT NULL DEFAULT '',
                repository_url TEXT NOT NULL DEFAULT '', demo_url TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'idea', created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS pilot_invites (
                id TEXT PRIMARY KEY, product_id TEXT NOT NULL, organisation TEXT NOT NULL,
                website TEXT NOT NULL DEFAULT '', rationale TEXT NOT NULL DEFAULT '',
                message_draft TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL, reviewed_at TEXT, reviewer_note TEXT NOT NULL DEFAULT '',
                FOREIGN KEY(product_id) REFERENCES products(id)
            );
            CREATE TABLE IF NOT EXISTS product_feedback (
                id TEXT PRIMARY KEY, product_id TEXT NOT NULL, reviewer TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT 'founder-entered', rating INTEGER,
                feedback TEXT NOT NULL, created_at TEXT NOT NULL,
                FOREIGN KEY(product_id) REFERENCES products(id)
            );
            CREATE TABLE IF NOT EXISTS product_backlog (
                id TEXT PRIMARY KEY, product_id TEXT NOT NULL, feedback_id TEXT,
                title TEXT NOT NULL, priority TEXT NOT NULL DEFAULT 'medium',
                status TEXT NOT NULL DEFAULT 'proposed', created_at TEXT NOT NULL,
                FOREIGN KEY(product_id) REFERENCES products(id)
            );
            CREATE TABLE IF NOT EXISTS release_requests (
                id TEXT PRIMARY KEY, product_id TEXT NOT NULL, commit_url TEXT NOT NULL DEFAULT '',
                preview_url TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL,
                reviewed_at TEXT, reviewer_note TEXT NOT NULL DEFAULT '',
                FOREIGN KEY(product_id) REFERENCES products(id)
            );
            CREATE INDEX IF NOT EXISTS idx_feedback_product ON product_feedback(product_id, created_at);
            CREATE INDEX IF NOT EXISTS idx_backlog_product ON product_backlog(product_id, created_at);
            """)

    def connect(self):
        db = sqlite3.connect(self.db_path, timeout=30)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=30000")
        return db

    @staticmethod
    def _rows(db, query, args=()):
        return [dict(row) for row in db.execute(query, args).fetchall()]

    def create_product(self, name, summary="", repository_url="", demo_url=""):
        if not name.strip():
            raise ValueError("Product name is required")
        pid = str(uuid.uuid4())
        with self.connect() as db:
            db.execute("INSERT INTO products VALUES(?,?,?,?,?,?,?)",
                       (pid, name.strip(), summary.strip(), repository_url.strip(),
                        demo_url.strip(), "idea", _now()))
        return pid

    def products(self):
        with self.connect() as db:
            return self._rows(db, "SELECT * FROM products ORDER BY created_at DESC")

    def add_invitation(self, product_id, organisation, website="", rationale="", message_draft=""):
        if not organisation.strip():
            raise ValueError("Organisation is required")
        iid = str(uuid.uuid4())
        with self.connect() as db:
            if not db.execute("SELECT 1 FROM products WHERE id=?", (product_id,)).fetchone():
                raise ValueError("Unknown product")
            db.execute("""INSERT INTO pilot_invites
                (id,product_id,organisation,website,rationale,message_draft,status,created_at)
                VALUES(?,?,?,?,?,?,?,?)""",
                (iid, product_id, organisation.strip(), website.strip(), rationale.strip(),
                 message_draft.strip(), "pending", _now()))
        return iid

    def invitations(self):
        with self.connect() as db:
            return self._rows(db, """SELECT i.*,p.name AS product_name FROM pilot_invites i
                JOIN products p ON p.id=i.product_id ORDER BY i.created_at DESC""")

    def review_invitation(self, invitation_id, decision, note=""):
        if decision not in {"approved_for_manual_send", "rejected"}:
            raise ValueError("Invalid invitation decision")
        with self.connect() as db:
            cur = db.execute("""UPDATE pilot_invites SET status=?,reviewed_at=?,reviewer_note=?
                WHERE id=? AND status='pending'""", (decision, _now(), note, invitation_id))
            if cur.rowcount != 1:
                raise ValueError("Invitation is missing or no longer pending")
        return decision

    def add_feedback(self, product_id, feedback, reviewer="", source="founder-entered", rating=None):
        if not feedback.strip():
            raise ValueError("Feedback is required")
        if rating is not None and not 1 <= int(rating) <= 5:
            raise ValueError("Rating must be between 1 and 5")
        fid = str(uuid.uuid4())
        with self.connect() as db:
            if not db.execute("SELECT 1 FROM products WHERE id=?", (product_id,)).fetchone():
                raise ValueError("Unknown product")
            db.execute("""INSERT INTO product_feedback
                (id,product_id,reviewer,source,rating,feedback,created_at)
                VALUES(?,?,?,?,?,?,?)""",
                (fid, product_id, reviewer.strip(), source.strip(), rating,
                 feedback.strip(), _now()))
        return fid

    def feedback(self, product_id=None):
        with self.connect() as db:
            if product_id:
                return self._rows(db, """SELECT f.*,p.name AS product_name FROM product_feedback f
                    JOIN products p ON p.id=f.product_id WHERE f.product_id=?
                    ORDER BY f.created_at DESC""", (product_id,))
            return self._rows(db, """SELECT f.*,p.name AS product_name FROM product_feedback f
                JOIN products p ON p.id=f.product_id ORDER BY f.created_at DESC""")

    def add_backlog_item(self, product_id, title, priority="medium", feedback_id=None):
        if priority not in {"low", "medium", "high", "critical"}:
            raise ValueError("Unsupported priority")
        if not title.strip():
            raise ValueError("Backlog title is required")
        bid = str(uuid.uuid4())
        with self.connect() as db:
            if not db.execute("SELECT 1 FROM products WHERE id=?", (product_id,)).fetchone():
                raise ValueError("Unknown product")
            if feedback_id and not db.execute(
                "SELECT 1 FROM product_feedback WHERE id=? AND product_id=?", (feedback_id, product_id)
            ).fetchone():
                raise ValueError("Feedback does not belong to this product")
            db.execute("""INSERT INTO product_backlog
                (id,product_id,feedback_id,title,priority,status,created_at)
                VALUES(?,?,?,?,?,'proposed',?)""",
                (bid, product_id, feedback_id, title.strip(), priority, _now()))
        return bid

    def backlog(self, product_id=None):
        with self.connect() as db:
            if product_id:
                return self._rows(db, """SELECT b.*,p.name AS product_name FROM product_backlog b
                    JOIN products p ON p.id=b.product_id WHERE b.product_id=?
                    ORDER BY CASE b.priority WHEN 'critical' THEN 0 WHEN 'high' THEN 1
                    WHEN 'medium' THEN 2 ELSE 3 END,b.created_at DESC""", (product_id,))
            return self._rows(db, """SELECT b.*,p.name AS product_name FROM product_backlog b
                JOIN products p ON p.id=b.product_id ORDER BY b.created_at DESC""")

    def request_release(self, product_id, commit_url="", preview_url="", notes=""):
        rid = str(uuid.uuid4())
        with self.connect() as db:
            if not db.execute("SELECT 1 FROM products WHERE id=?", (product_id,)).fetchone():
                raise ValueError("Unknown product")
            db.execute("""INSERT INTO release_requests
                (id,product_id,commit_url,preview_url,notes,status,created_at)
                VALUES(?,?,?,?,?,'pending',?)""",
                (rid, product_id, commit_url.strip(), preview_url.strip(), notes.strip(), _now()))
        return rid

    def releases(self):
        with self.connect() as db:
            return self._rows(db, """SELECT r.*,p.name AS product_name FROM release_requests r
                JOIN products p ON p.id=r.product_id ORDER BY r.created_at DESC""")

    def review_release(self, release_id, decision, note=""):
        if decision not in {"approved_for_manual_deploy", "rejected"}:
            raise ValueError("Invalid release decision")
        with self.connect() as db:
            cur = db.execute("""UPDATE release_requests SET status=?,reviewed_at=?,reviewer_note=?
                WHERE id=? AND status='pending'""", (decision, _now(), note, release_id))
            if cur.rowcount != 1:
                raise ValueError("Release is missing or no longer pending")
        return decision
