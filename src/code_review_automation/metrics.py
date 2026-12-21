"""Aggregate metrics and maintainability scoring."""
from __future__ import annotations
import math
from .lexer import classify_lines
from .models import FileMetrics

def compute_metrics(source, language, info=None):
    c = classify_lines(source, language)
    info = info or {}
    total = c["total"]
    m = FileMetrics(
        total_lines=total, code_lines=c["code"], comment_lines=c["comment"],
        blank_lines=c["blank"], functions=info.get("functions", 0),
        classes=info.get("classes", 0), imports=info.get("imports", 0),
        max_complexity=info.get("max_complexity", 0),
        avg_complexity=info.get("avg_complexity", 0.0),
        max_nesting=info.get("max_nesting", 0),
        comment_ratio=round(c["comment"] / total, 4) if total else 0.0)
    m.maintainability = maintainability_index(m)
    return m

def maintainability_index(m):
    if m.code_lines == 0:
        return 100.0
    score = 100.0
    score -= min(30, math.log10(m.code_lines + 1) * 10)
    score -= min(30, m.max_complexity * 1.5)
    score -= min(15, m.max_nesting * 3)
    score += min(10, m.comment_ratio * 50)
    return round(max(0.0, min(100.0, score)), 2)

def project_summary(report):
    return {"score": report.score, "grade": report.grade,
            "files": len(report.files), "lines": report.total_lines,
            "findings": report.total_findings,
            "by_severity": report.by_severity(),
            "by_category": report.by_category(),
            "density_per_kloc": round(report.total_findings * 1000 / report.total_lines, 2)
            if report.total_lines else 0.0}
