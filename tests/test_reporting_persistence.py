import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import unittest, json, tempfile
from code_review_automation import ReviewEngine
from code_review_automation.models import ProjectReport, FileMetrics
from code_review_automation.reporting import render, to_text, to_markdown, to_html, to_json
from code_review_automation.persistence import ReportStore, JsonStore
from code_review_automation.duplication import find_duplicates, duplication_ratio
from code_review_automation.diff import parse_unified_diff, filter_findings_to_diff
from code_review_automation.suggestions import apply_safe_fixes, priority, suggestion_for
from code_review_automation.metrics import project_summary, maintainability_index

class TestReporting(unittest.TestCase):
    def setUp(self):
        fr = ReviewEngine().review_source('eval("x")  \n', "a.py")
        self.report = ProjectReport("demo", [fr])
    def test_text(self):
        self.assertIn("SEC001", to_text(self.report))
    def test_json(self):
        d = json.loads(to_json(self.report))
        self.assertEqual(d["name"], "demo")
        self.assertIn("score", d)
    def test_markdown(self):
        self.assertIn("# Code Review", to_markdown(self.report))
    def test_html_escapes(self):
        fr = ReviewEngine().review_source('x = "<script>"\n', "a.py")
        html = to_html(ProjectReport("<b>", [fr]))
        self.assertIn("<table>", html)
        self.assertNotIn("<h1>Code Review: <b>", html)
    def test_render_dispatch(self):
        for fmt in ("text", "json", "markdown", "html", "md"):
            self.assertTrue(render(self.report, fmt))
    def test_summary(self):
        s = project_summary(self.report)
        self.assertEqual(s["files"], 1)
        self.assertGreater(s["findings"], 0)
    def test_maintainability(self):
        self.assertEqual(maintainability_index(FileMetrics(code_lines=0)), 100.0)
        self.assertLess(maintainability_index(
            FileMetrics(code_lines=5000, max_complexity=30)), 60)
    def test_store_roundtrip(self):
        with ReportStore() as store:
            rid = store.save(self.report)
            self.assertEqual(store.count(), 1)
            self.assertEqual(store.get(rid).name, "demo")
            self.assertEqual(len(store.list()), 1)
            self.assertEqual(store.stats()["reports"], 1)
            self.assertTrue(store.delete(rid))
            self.assertIsNone(store.get(rid))
    def test_json_store(self):
        with tempfile.TemporaryDirectory() as d:
            path = str(pathlib.Path(d) / "r.json")
            JsonStore(path).save(self.report)
            self.assertEqual(JsonStore(path).load().name, "demo")
    def test_duplication(self):
        block = "\n".join(f"result_{i} = transform_{i}(value)" for i in range(8))
        self.assertTrue(find_duplicates({"a.py": block, "b.py": block}, 6))
        self.assertGreater(duplication_ratio({"a.py": block, "b.py": block}, 6), 0)
    def test_diff_parse_and_filter(self):
        diff = "--- a/a.py\n+++ b/a.py\n@@ -1,2 +1,3 @@\n x=1\n+eval(y)\n z=2\n"
        changed = parse_unified_diff(diff)
        self.assertEqual(changed["a.py"], {2})
        fr = ReviewEngine().review_source("x=1\neval(y)\nz=2\n", "a.py")
        kept = filter_findings_to_diff(fr.findings, changed)
        self.assertTrue(kept)
        self.assertTrue(all(f.line == 2 for f in kept))
    def test_autofix(self):
        fixed, fixes = apply_safe_fixes("x = 1   \n\ty = 2\n")
        self.assertIn("trailing-whitespace", fixes)
        self.assertNotIn("\t", fixed)
    def test_priority_and_suggestion(self):
        fr = ReviewEngine().review_source('eval("x")\nprint(1)\n', "a.py")
        self.assertEqual(priority(fr.findings)[0].rule_id, "SEC001")
        self.assertTrue(suggestion_for("SEC001"))

if __name__ == "__main__":
    unittest.main()
