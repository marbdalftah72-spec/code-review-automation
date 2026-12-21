import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import unittest, io, json, tempfile, contextlib
from code_review_automation import CodeReviewAPI, make_wsgi_app
from code_review_automation.cli import main

class TestAPI(unittest.TestCase):
    def setUp(self):
        self.api = CodeReviewAPI()
    def test_health(self):
        self.assertEqual(self.api.health()["status"], "ok")
    def test_list_rules(self):
        self.assertTrue(self.api.list_rules(category="security"))
    def test_review_source(self):
        d = self.api.review_source('eval("x")\n', "a.py")
        self.assertLess(d["score"], 100)
        self.assertEqual(len(self.api.history()), 1)
    def test_review_format(self):
        self.assertIn("SEC001", self.api.review_source('eval("x")\n', "a.py", fmt="text"))
    def test_review_project_and_stats(self):
        with tempfile.TemporaryDirectory() as d:
            pathlib.Path(d, "a.py").write_text('"""M."""\n')
            self.api.review_project(d)
            self.assertEqual(self.api.stats()["reports"], 1)
    def test_review_diff(self):
        diff = "--- a/a.py\n+++ b/a.py\n@@ -1 +1 @@\n+eval(y)\n"
        self.assertTrue(self.api.review_diff("eval(y)\n", "a.py", diff)["findings"])
    def test_autofix_api(self):
        self.assertIn("fixes", self.api.autofix("x=1  \n"))
    def test_top_findings(self):
        self.assertEqual(self.api.top_findings('eval("x")\n')[0]["rule_id"], "SEC001")
    def test_wsgi_health_and_review(self):
        app = make_wsgi_app(CodeReviewAPI())
        def call(method, path, body=b""):
            status = {}
            env = {"REQUEST_METHOD": method, "PATH_INFO": path,
                   "CONTENT_LENGTH": str(len(body)), "wsgi.input": io.BytesIO(body)}
            out = b"".join(app(env, lambda s, h: status.update(s=s)))
            return status["s"], json.loads(out)
        self.assertEqual(call("GET", "/health")[1]["status"], "ok")
        s, d = call("POST", "/review",
                    json.dumps({"source": 'eval("x")\n', "filename": "a.py"}).encode())
        self.assertTrue(s.startswith("200"))
        self.assertIn("score", d)
        self.assertTrue(call("GET", "/nope")[0].startswith("404"))

class TestCLI(unittest.TestCase):
    def run_cli(self, argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main(argv)
        return code, buf.getvalue()
    def test_rules_command(self):
        code, out = self.run_cli(["rules", "--category", "security"])
        self.assertEqual(code, 0)
        self.assertIn("SEC001", out)
    def test_init_command(self):
        with tempfile.TemporaryDirectory() as d:
            path = str(pathlib.Path(d) / "c.json")
            code, _ = self.run_cli(["init", "--output", path])
            self.assertEqual(code, 0)
            self.assertTrue(pathlib.Path(path).exists())
    def test_review_good_exit0(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d, "a.py")
            p.write_text('"""M."""\n\ndef f():\n    """F."""\n    return 1\n')
            code, out = self.run_cli(["review", str(p)])
            self.assertEqual(code, 0)
            self.assertIn("score=", out)
    def test_review_bad_exit1_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d, "a.py")
            p.write_text('eval("x")\n')
            code, out = self.run_cli(["review", str(p), "--format", "json"])
            self.assertEqual(code, 1)
            self.assertIn("SEC001", out)
    def test_fix_command(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d, "a.py")
            p.write_text("x = 1   \n")
            code, _ = self.run_cli(["fix", str(p), "--in-place"])
            self.assertEqual(code, 0)
            self.assertEqual(p.read_text(), "x = 1\n")
    def test_history_command(self):
        with tempfile.TemporaryDirectory() as d:
            db = str(pathlib.Path(d) / "r.db")
            p = pathlib.Path(d, "a.py")
            p.write_text('"""M."""\n')
            self.run_cli(["review", str(p), "--db", db])
            code, out = self.run_cli(["history", "--db", db])
            self.assertEqual(code, 0)
            self.assertIn("reports", out)
    def test_no_command(self):
        code, _ = self.run_cli([])
        self.assertEqual(code, 2)

if __name__ == "__main__":
    unittest.main()
