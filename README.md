# Code Review Automation

A dependency-free (Python standard library only) automated code review
platform. Point it at a file or a whole project and it runs multiple analysis
subsystems, scores the code, and produces text / JSON / Markdown / HTML
reports with a persistent review history.

## Subsystems

| Subsystem | Module | What it does |
|---|---|---|
| Models | `models.py` | Findings, file/project reports, severity, scoring, grades |
| Config | `config.py` | Thresholds, presets (`default`/`strict`/`lenient`/`security`), JSON config |
| Validation | `validation.py` | Input validation, HTML sanitising |
| Lexer | `lexer.py` | Language detection, line classification, whitespace scans |
| Rules | `rules.py` | Registry of 35+ rules across 8 categories |
| AST analysis | `ast_analyzer.py` | Docstrings, naming, mutable defaults, bare excepts, unused imports |
| Complexity | `complexity.py` | Cyclomatic complexity, nesting, function size/args/returns |
| Security | `security.py` | eval/exec, shell=True, hardcoded secrets, pickle, weak hashes, SQL formatting |
| Style | `style.py` | Line length, tabs, trailing whitespace, TODOs, prints, wildcard imports |
| Duplication | `duplication.py` | Cross-file duplicated block detection |
| Metrics | `metrics.py` | Comment ratio, maintainability index, finding density |
| Suggestions | `suggestions.py` | Fix hints, safe auto-fixes, prioritisation |
| Diff | `diff.py` | Unified-diff parsing; report only changed lines |
| Reporting | `reporting.py` | Text, JSON, Markdown, HTML renderers |
| Persistence | `persistence.py` | SQLite report history, trends, stats; JSON store |
| Engine | `reviewer.py` | Orchestrates everything for source/file/project reviews |
| API | `api.py` | In-process `CodeReviewAPI` plus a WSGI application |
| CLI | `cli.py` | `review`, `rules`, `init`, `history`, `fix` commands |

## Quick start

```bash
PYTHONPATH=src python3 -m code_review_automation review path/to/project
PYTHONPATH=src python3 -m code_review_automation review app.py --format markdown --preset strict
PYTHONPATH=src python3 -m code_review_automation rules --category security
PYTHONPATH=src python3 -m code_review_automation init --output code-review.json
PYTHONPATH=src python3 -m code_review_automation review . --db reviews.db
PYTHONPATH=src python3 -m code_review_automation history --db reviews.db
PYTHONPATH=src python3 -m code_review_automation fix app.py --in-place
```

Exit code is `1` when a finding at or above the configured `fail_on`
severity exists — ready for CI gates.

## Python API

```python
from code_review_automation import CodeReviewAPI
api = CodeReviewAPI()
report = api.review_source("eval(user_input)\n", "app.py")
print(report["score"], report["by_severity"])
print(api.list_rules(category="security"))
```

A WSGI app is available as `code_review_automation.api.application`
(`GET /health`, `GET /rules`, `GET /history`, `POST /review`).

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## License

MIT — see `LICENSE`.

## Author

Ammar, AI Engineer.

---

## 🖼️ Project Snapshot

![Code Review Automation cover](https://capsule-render.vercel.app/api?type=waving&color=0:0f2027,50:203a43,100:2c5364&height=160&section=header&text=Code%20Review&fontSize=38&fontColor=ffffff&animation=fadeIn)

![Code Review Automation repository card](https://github-readme-stats.vercel.app/api/pin/?username=marbdalftah72-spec&repo=code-review-automation&theme=tokyonight&hide_border=true)

[🌐 Portfolio](https://marbdalftah72-spec.github.io/portfolio/) · [💼 LinkedIn](https://www.linkedin.com/in/ammar-abdelfttah-4279b0325/) · [🐙 GitHub Profile](https://github.com/marbdalftah72-spec)
