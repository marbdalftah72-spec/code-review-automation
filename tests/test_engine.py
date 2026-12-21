import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import unittest, tempfile
from code_review_automation import ReviewEngine, ReviewConfig, preset

GOOD = '"""Module."""\n\n\ndef add(a, b):\n    """Add."""\n    return a + b\n'
BAD = 'import os\npassword = "secret123"\ndef Bad(x=[]):\n    print(eval("1"))\n'

class TestEngine(unittest.TestCase):
    def setUp(self):
        self.engine = ReviewEngine()
    def test_good_scores_high(self):
        fr = self.engine.review_source(GOOD, "good.py")
        self.assertGreaterEqual(fr.score, 90)
        self.assertIsNone(fr.parse_error)
    def test_bad_findings(self):
        fr = self.engine.review_source(BAD, "bad.py")
        ids = [f.rule_id for f in fr.findings]
        for rid in ("SEC001", "SEC004", "COR002"):
            self.assertIn(rid, ids)
        self.assertLess(fr.score, 80)
    def test_syntax_error(self):
        fr = self.engine.review_source("def broken(:\n", "x.py")
        self.assertIsNotNone(fr.parse_error)
        self.assertIn("COR003", [f.rule_id for f in fr.findings])
    def test_disabled_rule(self):
        e = ReviewEngine(ReviewConfig(disabled_rules=["SEC001"]))
        self.assertNotIn("SEC001", [f.rule_id for f in e.review_source(BAD, "b.py").findings])
    def test_min_severity(self):
        e = ReviewEngine(ReviewConfig(min_severity="critical"))
        self.assertTrue(all(f.severity.value == "critical"
                            for f in e.review_source(BAD, "b.py").findings))
    def test_suggestions_enriched(self):
        fr = self.engine.review_source(BAD, "b.py")
        self.assertTrue(all(f.suggestion for f in fr.findings))
    def test_metrics(self):
        fr = self.engine.review_source(GOOD, "g.py")
        self.assertEqual(fr.metrics.functions, 1)
        self.assertGreater(fr.metrics.total_lines, 3)
    def test_non_python(self):
        fr = self.engine.review_source("eval(x);\n", "a.js")
        self.assertEqual(fr.language, "javascript")
    def test_review_project(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d)
            (p / "a.py").write_text(GOOD)
            (p / "b.py").write_text(BAD)
            (p / "skip.txt").write_text("eval(x)")
            report = self.engine.review_project(d)
            self.assertEqual(len(report.files), 2)
            self.assertGreater(report.total_findings, 0)
    def test_project_duplication(self):
        block = "\n".join(f"value_{i} = compute_{i}(data)" for i in range(8)) + "\n"
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d)
            (p / "a.py").write_text('"""A."""\n' + block)
            (p / "b.py").write_text('"""B."""\n' + block)
            report = self.engine.review_project(d)
            self.assertIn("DUP001", [f.rule_id for f in report.findings])
    def test_should_fail(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d)
            (p / "b.py").write_text(BAD)
            self.assertTrue(self.engine.should_fail(self.engine.review_project(d)))
            (p / "b.py").write_text(GOOD)
            self.assertFalse(self.engine.should_fail(self.engine.review_project(d)))
    def test_strict_more_findings(self):
        src = '"""M."""\ndef f(a, b, c, d, e):\n    """F."""\n    return a\n'
        strict = ReviewEngine(preset("strict")).review_source(src, "a.py")
        lenient = ReviewEngine(preset("lenient")).review_source(src, "a.py")
        self.assertGreater(len(strict.findings), len(lenient.findings))

if __name__ == "__main__":
    unittest.main()
