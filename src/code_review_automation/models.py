"""Core data models for findings and reports."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import List, Optional
import time, uuid

class Severity(str, Enum):
    INFO = "info"; LOW = "low"; MEDIUM = "medium"; HIGH = "high"; CRITICAL = "critical"
    @property
    def weight(self):
        return {"info": 1, "low": 2, "medium": 5, "high": 10, "critical": 25}[self.value]
    @classmethod
    def from_str(cls, v):
        try:
            return cls(str(v).lower())
        except ValueError:
            raise ValueError(f"unknown severity: {v!r}")

class Category(str, Enum):
    STYLE = "style"; SECURITY = "security"; COMPLEXITY = "complexity"
    CORRECTNESS = "correctness"; DOCUMENTATION = "documentation"
    DUPLICATION = "duplication"; PERFORMANCE = "performance"
    MAINTAINABILITY = "maintainability"

@dataclass
class Finding:
    rule_id: str; message: str; severity: Severity; category: Category
    file: str = "<source>"; line: int = 1; column: int = 0
    suggestion: str = ""; snippet: str = ""
    def __post_init__(self):
        if not isinstance(self.severity, Severity):
            self.severity = Severity.from_str(self.severity)
        if not isinstance(self.category, Category):
            self.category = Category(self.category)
        if self.line < 1:
            self.line = 1
        if self.column < 0:
            self.column = 0
    def to_dict(self):
        d = asdict(self)
        d["severity"] = self.severity.value
        d["category"] = self.category.value
        return d
    @classmethod
    def from_dict(cls, d):
        return cls(**{k: d[k] for k in cls.__dataclass_fields__ if k in d})
    @property
    def key(self):
        return (self.file, self.line, self.rule_id, self.message)

@dataclass
class FileMetrics:
    total_lines: int = 0; code_lines: int = 0; comment_lines: int = 0
    blank_lines: int = 0; functions: int = 0; classes: int = 0; imports: int = 0
    max_complexity: int = 0; avg_complexity: float = 0.0; max_nesting: int = 0
    comment_ratio: float = 0.0; maintainability: float = 100.0
    def to_dict(self):
        return asdict(self)

def _grade(score):
    return "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 70 else "D" if score >= 60 else "F"

@dataclass
class FileReport:
    file: str; language: str = "python"
    metrics: FileMetrics = field(default_factory=FileMetrics)
    findings: List[Finding] = field(default_factory=list)
    parse_error: Optional[str] = None
    @property
    def score(self):
        return max(0.0, round(100.0 - sum(f.severity.weight for f in self.findings), 2))
    @property
    def grade(self):
        return _grade(self.score)
    def by_severity(self):
        out = {s.value: 0 for s in Severity}
        for f in self.findings:
            out[f.severity.value] += 1
        return out
    def by_category(self):
        out = {}
        for f in self.findings:
            out[f.category.value] = out.get(f.category.value, 0) + 1
        return out
    def to_dict(self):
        return {"file": self.file, "language": self.language,
                "metrics": self.metrics.to_dict(),
                "findings": [f.to_dict() for f in self.findings],
                "parse_error": self.parse_error, "score": self.score,
                "grade": self.grade, "by_severity": self.by_severity(),
                "by_category": self.by_category()}

@dataclass
class ProjectReport:
    name: str = "project"
    files: List[FileReport] = field(default_factory=list)
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    created_at: float = field(default_factory=time.time)
    @property
    def findings(self):
        return [f for fr in self.files for f in fr.findings]
    @property
    def total_findings(self):
        return len(self.findings)
    @property
    def total_lines(self):
        return sum(fr.metrics.total_lines for fr in self.files)
    @property
    def score(self):
        if not self.files:
            return 100.0
        return round(sum(fr.score for fr in self.files) / len(self.files), 2)
    @property
    def grade(self):
        return _grade(self.score)
    def by_severity(self):
        out = {s.value: 0 for s in Severity}
        for f in self.findings:
            out[f.severity.value] += 1
        return out
    def by_category(self):
        out = {}
        for f in self.findings:
            out[f.category.value] = out.get(f.category.value, 0) + 1
        return out
    def worst_files(self, n=5):
        return sorted(self.files, key=lambda fr: fr.score)[:n]
    def to_dict(self):
        return {"id": self.id, "name": self.name, "created_at": self.created_at,
                "score": self.score, "grade": self.grade,
                "total_files": len(self.files), "total_lines": self.total_lines,
                "total_findings": self.total_findings,
                "by_severity": self.by_severity(), "by_category": self.by_category(),
                "files": [fr.to_dict() for fr in self.files]}
    @classmethod
    def from_dict(cls, d):
        files = []
        for fd in d.get("files", []):
            files.append(FileReport(
                file=fd["file"], language=fd.get("language", "python"),
                metrics=FileMetrics(**fd.get("metrics", {})),
                parse_error=fd.get("parse_error"),
                findings=[Finding.from_dict(x) for x in fd.get("findings", [])]))
        return cls(name=d.get("name", "project"), files=files,
                   id=d.get("id", uuid.uuid4().hex[:16]),
                   created_at=d.get("created_at", time.time()))
