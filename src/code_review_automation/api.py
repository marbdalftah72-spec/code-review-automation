"""API-like interface: in-process API class plus a WSGI application."""
from __future__ import annotations
import json
from .config import preset
from .models import ProjectReport
from .reviewer import ReviewEngine
from .reporting import render
from .rules import list_rules, categories
from .persistence import ReportStore
from .diff import parse_unified_diff, filter_findings_to_diff
from .suggestions import apply_safe_fixes, priority

class CodeReviewAPI:
    def __init__(self, config=None, db_path=":memory:"):
        self.engine = ReviewEngine(config)
        self.store = ReportStore(db_path)

    def health(self):
        return {"status": "ok", "rules": len(list_rules()), "categories": categories()}

    def list_rules(self, category=None, severity=None):
        return [r.to_dict() for r in list_rules(category, severity)]

    def _finish(self, report, fmt):
        self.store.save(report)
        return render(report, fmt) if fmt else report.to_dict()

    def review_source(self, source, filename="example.py", fmt=None):
        report = ProjectReport(name=filename,
                               files=[self.engine.review_source(source, filename)])
        return self._finish(report, fmt)

    def review_file(self, path, fmt=None):
        report = ProjectReport(name=str(path), files=[self.engine.review_file(path)])
        return self._finish(report, fmt)

    def review_project(self, root, fmt=None, preset_name=None):
        engine = ReviewEngine(preset(preset_name)) if preset_name else self.engine
        return self._finish(engine.review_project(root), fmt)

    def review_diff(self, source, filename, diff_text):
        fr = self.engine.review_source(source, filename)
        changed = parse_unified_diff(diff_text)
        kept = filter_findings_to_diff(fr.findings, changed)
        return {"file": filename,
                "changed_lines": sorted(changed.get(filename, [])),
                "findings": [f.to_dict() for f in kept]}

    def autofix(self, source):
        fixed, fixes = apply_safe_fixes(source)
        return {"source": fixed, "fixes": fixes}

    def top_findings(self, source, filename="example.py", n=10):
        fr = self.engine.review_source(source, filename)
        return [f.to_dict() for f in priority(fr.findings)[:n]]

    def history(self, limit=20):
        return self.store.list(limit)

    def stats(self):
        return self.store.stats()

    def get_report(self, report_id):
        r = self.store.get(report_id)
        return r.to_dict() if r else None

def make_wsgi_app(api=None):
    api = api or CodeReviewAPI()

    def app(environ, start_response):
        method = environ.get("REQUEST_METHOD", "GET")
        path = environ.get("PATH_INFO", "/")

        def send(obj, status="200 OK"):
            body = json.dumps(obj).encode()
            start_response(status, [("Content-Type", "application/json"),
                                    ("Content-Length", str(len(body)))])
            return [body]

        try:
            if path == "/health":
                return send(api.health())
            if path == "/rules":
                return send({"rules": api.list_rules()})
            if path == "/history":
                return send({"history": api.history()})
            if path == "/review" and method == "POST":
                length = int(environ.get("CONTENT_LENGTH") or 0)
                payload = json.loads(environ["wsgi.input"].read(length) or b"{}")
                return send(api.review_source(payload.get("source", ""),
                                              payload.get("filename", "example.py")))
            return send({"error": "not found"}, "404 Not Found")
        except Exception as e:
            return send({"error": str(e)}, "400 Bad Request")

    return app

application = make_wsgi_app()
