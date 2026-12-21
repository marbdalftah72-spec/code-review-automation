# API

`CodeReviewAPI` methods: health, list_rules, review_source, review_file,
review_project, review_diff, autofix, top_findings, history, stats,
get_report. WSGI: GET /health, /rules, /history; POST /review with
JSON {"source": ..., "filename": ...}. Reports are plain dicts ready
for JSON serialisation.
