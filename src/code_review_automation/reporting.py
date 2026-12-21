"""Report renderers: text, JSON, Markdown, HTML."""
from __future__ import annotations
import json
from .validation import sanitize_html, validate_format
from .metrics import project_summary

def to_json(report, indent=2):
    return json.dumps(report.to_dict(), indent=indent, ensure_ascii=False)

def to_text(report):
    s = project_summary(report)
    lines = [f"Code Review: {report.name}  score={s['score']} grade={s['grade']}",
             f"Files: {s['files']}  Lines: {s['lines']}  Findings: {s['findings']}  "
             f"Density/KLOC: {s['density_per_kloc']}",
             f"By severity: {s['by_severity']}",
             f"By category: {s['by_category']}"]
    for fr in report.files:
        lines.append(f"\n{fr.file} [{fr.language}] score={fr.score} "
                     f"grade={fr.grade} findings={len(fr.findings)}")
        if fr.parse_error:
            lines.append(f"  PARSE ERROR: {fr.parse_error}")
        for f in sorted(fr.findings, key=lambda x: (x.line, x.rule_id)):
            lines.append(f"  {f.line}:{f.column} [{f.severity.value}] {f.rule_id} {f.message}")
            if f.suggestion:
                lines.append(f"      -> {f.suggestion}")
    return "\n".join(lines) + "\n"

def to_markdown(report):
    s = project_summary(report)
    out = [f"# Code Review: {report.name}", "",
           f"**Score:** {s['score']} ({s['grade']}) | **Files:** {s['files']} | "
           f"**Lines:** {s['lines']} | **Findings:** {s['findings']}", "",
           "| Severity | Count |", "|---|---|"]
    for k, v in s["by_severity"].items():
        out.append(f"| {k} | {v} |")
    out += ["", "| File | Score | Grade | Findings |", "|---|---|---|---|"]
    for fr in report.files:
        out.append(f"| {fr.file} | {fr.score} | {fr.grade} | {len(fr.findings)} |")
    out += ["", "## Findings", ""]
    for fr in report.files:
        for f in sorted(fr.findings, key=lambda x: x.line):
            out.append(f"- `{fr.file}:{f.line}` **{f.rule_id}** ({f.severity.value}) {f.message}")
    return "\n".join(out) + "\n"

def to_html(report):
    s = project_summary(report)
    rows = ""
    for fr in report.files:
        for f in sorted(fr.findings, key=lambda x: x.line):
            rows += (f"<tr><td>{sanitize_html(fr.file)}:{f.line}</td><td>{f.rule_id}</td>"
                     f"<td>{f.severity.value}</td><td>{sanitize_html(f.message)}</td>"
                     f"<td>{sanitize_html(f.suggestion)}</td></tr>")
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'>"
            f"<title>Code Review: {sanitize_html(report.name)}</title>"
            "<style>body{font-family:sans-serif}table{border-collapse:collapse}"
            "td,th{border:1px solid #ccc;padding:6px}</style></head><body>"
            f"<h1>Code Review: {sanitize_html(report.name)}</h1>"
            f"<p>Score {s['score']} ({s['grade']}) &middot; Files {s['files']} "
            f"&middot; Lines {s['lines']} &middot; Findings {s['findings']}</p>"
            "<table><tr><th>Location</th><th>Rule</th><th>Severity</th>"
            f"<th>Message</th><th>Suggestion</th></tr>{rows}</table></body></html>\n")

def render(report, fmt="text"):
    fmt = validate_format(fmt)
    return {"text": to_text, "json": to_json,
            "markdown": to_markdown, "html": to_html}[fmt](report)
