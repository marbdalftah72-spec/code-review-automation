"""SQLite and JSON persistence for review history."""
from __future__ import annotations
import json, pathlib, sqlite3
from .models import ProjectReport

class ReportStore:
    def __init__(self, db_path=":memory:"):
        self.db_path = str(db_path)
        if self.db_path != ":memory:":
            pathlib.Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("""CREATE TABLE IF NOT EXISTS reports(
            id TEXT PRIMARY KEY, name TEXT, created_at REAL, score REAL,
            grade TEXT, total_files INT, total_findings INT, payload TEXT)""")
        self.conn.commit()

    def save(self, report):
        self.conn.execute(
            "INSERT OR REPLACE INTO reports VALUES (?,?,?,?,?,?,?,?)",
            (report.id, report.name, report.created_at, report.score, report.grade,
             len(report.files), report.total_findings, json.dumps(report.to_dict())))
        self.conn.commit()
        return report.id

    def get(self, report_id):
        row = self.conn.execute("SELECT payload FROM reports WHERE id=?",
                                (report_id,)).fetchone()
        return ProjectReport.from_dict(json.loads(row["payload"])) if row else None

    def list(self, limit=20):
        rows = self.conn.execute(
            "SELECT id,name,created_at,score,grade,total_files,total_findings "
            "FROM reports ORDER BY created_at DESC LIMIT ?", (int(limit),)).fetchall()
        return [dict(r) for r in rows]

    def delete(self, report_id):
        cur = self.conn.execute("DELETE FROM reports WHERE id=?", (report_id,))
        self.conn.commit()
        return cur.rowcount > 0

    def count(self):
        return self.conn.execute("SELECT COUNT(*) c FROM reports").fetchone()["c"]

    def stats(self):
        rows = self.list(limit=10000)
        if not rows:
            return {"reports": 0, "avg_score": 0.0, "total_findings": 0}
        return {"reports": len(rows),
                "avg_score": round(sum(r["score"] for r in rows) / len(rows), 2),
                "total_findings": sum(r["total_findings"] for r in rows),
                "best_score": max(r["score"] for r in rows),
                "worst_score": min(r["score"] for r in rows)}

    def trend(self):
        rows = self.conn.execute(
            "SELECT created_at,score FROM reports ORDER BY created_at").fetchall()
        return [(r["created_at"], r["score"]) for r in rows]

    def close(self):
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()

class JsonStore:
    def __init__(self, path):
        self.path = pathlib.Path(path)

    def save(self, report):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
        return str(self.path)

    def load(self):
        return ProjectReport.from_dict(json.loads(self.path.read_text(encoding="utf-8")))
