"""Review engine orchestrating all subsystems."""
from __future__ import annotations
import pathlib
from .config import ReviewConfig
from .models import FileReport, ProjectReport, Finding, Severity, Category
from .lexer import detect_language
from .style import scan_style
from .security import scan_security
from .ast_analyzer import analyze_ast
from .metrics import compute_metrics
from .duplication import find_duplicates
from .suggestions import enrich
from .validation import validate_source, validate_filename, validate_path

class ReviewEngine:
    def __init__(self, config=None):
        self.config = config or ReviewConfig()
        self.config.validate()

    def _filter(self, findings):
        return [f for f in findings
                if self.config.is_rule_enabled(f.rule_id, f.category.value, f.severity)]

    def review_source(self, source, filename="example.py"):
        validate_source(source)
        validate_filename(filename)
        lang = detect_language(filename)
        findings, info, parse_error = [], {}, None
        if self.config.check_style:
            findings += scan_style(source, filename, self.config)
        if self.config.check_security:
            findings += scan_security(source, filename)
        if lang == "python":
            try:
                ast_findings, info = analyze_ast(source, filename, self.config)
                findings += ast_findings
            except SyntaxError as e:
                parse_error = f"{e.msg} (line {e.lineno})"
                findings.append(Finding("COR003", f"Syntax error: {e.msg}",
                                        Severity.CRITICAL, Category.CORRECTNESS,
                                        file=filename, line=e.lineno or 1))
        metrics = compute_metrics(source, lang, info)
        if (self.config.min_comment_ratio and metrics.total_lines >= 20
                and metrics.comment_ratio < self.config.min_comment_ratio):
            findings.append(Finding(
                "MNT001",
                f"Comment ratio {metrics.comment_ratio:.2f} below {self.config.min_comment_ratio}",
                Severity.INFO, Category.MAINTAINABILITY, file=filename, line=1))
        findings = enrich(self._filter(findings))
        uniq = {}
        for f in findings:
            uniq[f.key] = f
        findings = sorted(uniq.values(), key=lambda f: (f.line, f.rule_id))
        return FileReport(file=filename, language=lang, metrics=metrics,
                          findings=findings, parse_error=parse_error)

    def review_file(self, path):
        p = validate_path(path)
        return self.review_source(p.read_text(encoding="utf-8", errors="replace"), str(p))

    def iter_project_files(self, root):
        for p in sorted(pathlib.Path(root).rglob("*")):
            if p.is_dir():
                continue
            if any(part in self.config.ignore_dirs for part in p.parts):
                continue
            if p.suffix.lower() in self.config.extensions:
                yield p

    def review_project(self, root, name=None):
        rootp = validate_path(root)
        if rootp.is_file():
            return ProjectReport(name=name or rootp.name, files=[self.review_file(rootp)])
        files, sources = [], {}
        for p in self.iter_project_files(rootp):
            rel = str(p.relative_to(rootp))
            source = p.read_text(encoding="utf-8", errors="replace")
            sources[rel] = source
            files.append(self.review_source(source, rel))
        if self.config.check_duplication and len(sources) > 1:
            dups = enrich(self._filter(
                find_duplicates(sources, self.config.duplication_block_size)))
            by_file = {fr.file: fr for fr in files}
            for d in dups:
                if d.file in by_file:
                    by_file[d.file].findings.append(d)
            for fr in files:
                fr.findings.sort(key=lambda f: (f.line, f.rule_id))
        return ProjectReport(name=name or rootp.name, files=files)

    def should_fail(self, report):
        threshold = Severity.from_str(self.config.fail_on).weight
        return any(f.severity.weight >= threshold for f in report.findings)
