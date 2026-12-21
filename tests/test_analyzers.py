import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import unittest, ast
from code_review_automation.config import ReviewConfig
from code_review_automation.lexer import detect_language, classify_lines, long_lines
from code_review_automation.security import scan_security
from code_review_automation.style import scan_style, is_snake_case, is_pascal_case
from code_review_automation.complexity import cyclomatic, nesting_depth, complexity_grade
from code_review_automation.ast_analyzer import analyze_ast
from code_review_automation.rules import list_rules, get_rule, categories

class TestAnalyzers(unittest.TestCase):
    def test_detect_language(self):
        self.assertEqual(detect_language("a.py"), "python")
        self.assertEqual(detect_language("a.js"), "javascript")
        self.assertEqual(detect_language("a.zzz"), "text")
    def test_classify(self):
        c = classify_lines("# hi\n\nx=1\n", "python")
        self.assertEqual((c["comment"], c["blank"], c["code"]), (1, 1, 1))
    def test_long_lines(self):
        self.assertEqual(len(long_lines("x" * 50, 10)), 1)
    def test_security_eval(self):
        self.assertIn("SEC001", [f.rule_id for f in scan_security("eval(x)\n", "a.py")])
    def test_security_secret(self):
        self.assertIn("SEC004", [f.rule_id for f in scan_security('password = "abc123"\n', "a.py")])
    def test_security_env_not_flagged(self):
        ids = [f.rule_id for f in scan_security('password = os.environ["PW"]\n', "a.py")]
        self.assertNotIn("SEC004", ids)
    def test_security_shell(self):
        self.assertIn("SEC003", [f.rule_id for f in scan_security(
            "subprocess.run(c, shell=True)\n", "a.py")])
    def test_security_comment_ignored(self):
        self.assertEqual(scan_security("# eval(x)\n", "a.py"), [])
    def test_style_checks(self):
        src = "x = 1   \n# TODO fix\nprint(x)\nfrom os import *\n"
        ids = [f.rule_id for f in scan_style(src, "a.py", ReviewConfig())]
        for rid in ("STY002", "STY004", "STY005", "STY006"):
            self.assertIn(rid, ids)
    def test_naming(self):
        self.assertTrue(is_snake_case("my_func"))
        self.assertFalse(is_snake_case("MyFunc"))
        self.assertTrue(is_pascal_case("MyClass"))
        self.assertFalse(is_pascal_case("my_class"))
    def test_complexity(self):
        tree = ast.parse("def f(x):\n    if x and x > 1:\n        return 1\n    return 0\n")
        self.assertGreaterEqual(cyclomatic(tree.body[0]), 3)
        self.assertEqual(complexity_grade(3), "simple")
        self.assertEqual(complexity_grade(30), "very-complex")
    def test_nesting(self):
        tree = ast.parse("def f():\n    if a:\n        for i in b:\n            pass\n")
        self.assertGreaterEqual(nesting_depth(tree.body[0]), 2)
    def test_ast_findings(self):
        src = "import os\ndef Bad(x=[]):\n    try:\n        pass\n    except:\n        pass\n"
        findings, info = analyze_ast(src, "a.py", ReviewConfig())
        ids = [f.rule_id for f in findings]
        for rid in ("DOC001", "STY007", "COR002", "COR001", "COR004"):
            self.assertIn(rid, ids)
        self.assertEqual(info["functions"], 1)
    def test_rules_registry(self):
        self.assertGreaterEqual(len(list_rules()), 30)
        self.assertIn("security", categories())
        self.assertEqual(get_rule("SEC001").category, "security")
        self.assertTrue(all(r.category == "security"
                            for r in list_rules(category="security")))

if __name__ == "__main__":
    unittest.main()
