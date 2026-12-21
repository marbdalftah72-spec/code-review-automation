"""Review configuration, presets and validation."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
import json, pathlib
from .models import Severity

@dataclass
class ReviewConfig:
    max_line_length: int = 100
    max_function_lines: int = 50
    max_arguments: int = 6
    max_complexity: int = 10
    max_nesting: int = 4
    max_returns: int = 5
    min_comment_ratio: float = 0.0
    require_docstrings: bool = True
    check_security: bool = True
    check_style: bool = True
    check_duplication: bool = True
    duplication_block_size: int = 6
    disabled_rules: list = field(default_factory=list)
    enabled_categories: list = field(default_factory=list)
    min_severity: str = "info"
    ignore_dirs: list = field(default_factory=lambda: [".git", "__pycache__", "node_modules", ".venv", "venv", "dist", "build"])
    extensions: list = field(default_factory=lambda: [".py", ".js", ".ts", ".java", ".c", ".cpp", ".go", ".rb", ".php"])
    fail_on: str = "high"

    def validate(self):
        errs = []
        if self.max_line_length < 20:
            errs.append("max_line_length must be >= 20")
        if self.max_function_lines < 5:
            errs.append("max_function_lines must be >= 5")
        if self.max_arguments < 1:
            errs.append("max_arguments must be >= 1")
        if self.max_complexity < 1:
            errs.append("max_complexity must be >= 1")
        if not 0 <= self.min_comment_ratio <= 1:
            errs.append("min_comment_ratio must be in [0,1]")
        if self.duplication_block_size < 3:
            errs.append("duplication_block_size must be >= 3")
        for v in (self.min_severity, self.fail_on):
            try:
                Severity.from_str(v)
            except ValueError as e:
                errs.append(str(e))
        if errs:
            raise ValueError("; ".join(errs))
        return True

    def is_rule_enabled(self, rule_id, category=None, severity=None):
        if rule_id in self.disabled_rules:
            return False
        if self.enabled_categories and category and str(category) not in self.enabled_categories:
            return False
        if severity is not None:
            sev = severity if isinstance(severity, Severity) else Severity.from_str(severity)
            if sev.weight < Severity.from_str(self.min_severity).weight:
                return False
        return True

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        known = {k: v for k, v in (d or {}).items() if k in cls.__dataclass_fields__}
        c = cls(**known); c.validate(); return c

    @classmethod
    def load(cls, path):
        return cls.from_dict(json.loads(pathlib.Path(path).read_text(encoding="utf-8")))

    def save(self, path):
        pathlib.Path(path).write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
        return str(path)

def preset(name):
    name = str(name).lower()
    if name == "default":
        return ReviewConfig()
    if name == "strict":
        return ReviewConfig(max_line_length=88, max_function_lines=30, max_arguments=4,
                            max_complexity=7, max_nesting=3, min_comment_ratio=0.05,
                            fail_on="medium")
    if name == "lenient":
        return ReviewConfig(max_line_length=140, max_function_lines=100, max_arguments=10,
                            max_complexity=20, max_nesting=6, require_docstrings=False,
                            fail_on="critical")
    if name == "security":
        return ReviewConfig(enabled_categories=["security", "correctness"], fail_on="low")
    raise ValueError(f"unknown preset: {name!r} (default|strict|lenient|security)")

PRESETS = ("default", "strict", "lenient", "security")
