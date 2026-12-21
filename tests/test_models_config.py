import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import unittest, tempfile
from code_review_automation.models import (Finding, Severity, Category,
                                           FileReport, ProjectReport, FileMetrics)
from code_review_automation.config import ReviewConfig, preset
from code_review_automation.validation import (validate_source, validate_format,
                                               ValidationError, sanitize_html)

class TestModels(unittest.TestCase):
    def test_severity_weight_order(self):
        self.assertLess(Severity.LOW.weight, Severity.CRITICAL.weight)
    def test_severity_from_str(self):
        self.assertEqual(Severity.from_str("HIGH"), Severity.HIGH)
    def test_severity_bad(self):
        with self.assertRaises(ValueError):
            Severity.from_str("nope")
    def test_finding_coerces(self):
        f = Finding("STY001", "m", "low", "style", line=0)
        self.assertEqual(f.line, 1)
        self.assertEqual(f.severity, Severity.LOW)
    def test_finding_roundtrip(self):
        f = Finding("SEC001", "m", Severity.CRITICAL, Category.SECURITY, file="a.py", line=3)
        self.assertEqual(Finding.from_dict(f.to_dict()).rule_id, "SEC001")
    def test_file_score_and_grade(self):
        fr = FileReport("a.py")
        self.assertEqual(fr.score, 100)
        self.assertEqual(fr.grade, "A")
        fr.findings.append(Finding("SEC001", "m", Severity.CRITICAL, Category.SECURITY))
        self.assertEqual(fr.score, 75)
    def test_project_aggregates(self):
        fr = FileReport("a.py", metrics=FileMetrics(total_lines=10),
                        findings=[Finding("STY001", "m", Severity.LOW, Category.STYLE)])
        p = ProjectReport("x", [fr])
        self.assertEqual(p.total_lines, 10)
        self.assertEqual(p.by_severity()["low"], 1)
    def test_project_roundtrip(self):
        p = ProjectReport("x", [FileReport("a.py", findings=[
            Finding("STY001", "m", Severity.LOW, Category.STYLE)])])
        self.assertEqual(ProjectReport.from_dict(p.to_dict()).total_findings, 1)
    def test_config_defaults_valid(self):
        self.assertTrue(ReviewConfig().validate())
    def test_config_invalid(self):
        with self.assertRaises(ValueError):
            ReviewConfig(max_line_length=5).validate()
    def test_presets(self):
        self.assertLess(preset("strict").max_line_length, preset("lenient").max_line_length)
        self.assertEqual(preset("security").enabled_categories, ["security", "correctness"])
    def test_preset_bad(self):
        with self.assertRaises(ValueError):
            preset("wild")
    def test_config_roundtrip_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = str(pathlib.Path(d) / "c.json")
            ReviewConfig(max_line_length=90).save(path)
            self.assertEqual(ReviewConfig.load(path).max_line_length, 90)
    def test_rule_enabled_filter(self):
        c = ReviewConfig(disabled_rules=["STY001"], min_severity="medium")
        self.assertFalse(c.is_rule_enabled("STY001", "style", Severity.HIGH))
        self.assertFalse(c.is_rule_enabled("STY002", "style", Severity.LOW))
        self.assertTrue(c.is_rule_enabled("SEC001", "security", Severity.CRITICAL))
    def test_validation(self):
        with self.assertRaises(ValidationError):
            validate_source(123)
        with self.assertRaises(ValidationError):
            validate_format("xml")
        self.assertEqual(validate_format("md"), "markdown")
        self.assertEqual(sanitize_html("<b>"), "&lt;b&gt;")

if __name__ == "__main__":
    unittest.main()
