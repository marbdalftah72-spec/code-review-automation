"""Security pattern scanning."""
from __future__ import annotations
import re
from .models import Finding, Severity, Category

PATTERNS = [
    ("SEC001", r"\beval\s*\(", "critical", "eval() executes arbitrary code"),
    ("SEC002", r"\bexec\s*\(", "critical", "exec() executes arbitrary code"),
    ("SEC003", r"shell\s*=\s*True", "high", "subprocess called with shell=True"),
    ("SEC004", r"(?i)\b(password|passwd|secret|api_key|apikey|token)\s*=\s*[\"'][^\"']{3,}[\"']",
     "critical", "Hardcoded secret in source"),
    ("SEC005", r"\bpickle\.(load|loads)\s*\(", "high",
     "pickle deserialization is unsafe for untrusted data"),
    ("SEC006", r"\bhashlib\.(md5|sha1)\s*\(", "medium", "Weak hash algorithm"),
    ("SEC007", r"(?i)(execute|executemany)\s*\(\s*[\"'].*(%s|\{).*?[\"']\s*(%|\.format)",
     "high", "SQL built by string formatting"),
    ("SEC008", r"\bos\.system\s*\(", "high", "os.system runs a shell command"),
    ("SEC009", r"\brandom\.(random|randint|choice)\s*\(", "medium",
     "random module is not suitable for security values"),
    ("SEC010", r"(?i)\bDEBUG\s*=\s*True", "medium", "Debug mode enabled"),
]
_COMPILED = [(rid, re.compile(p), sev, msg) for rid, p, sev, msg in PATTERNS]

def scan_security(source, filename="<source>"):
    findings = []
    for i, line in enumerate(source.splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        for rid, rx, sev, msg in _COMPILED:
            if rx.search(line):
                if rid == "SEC004" and ("environ" in line or "getenv" in line):
                    continue
                findings.append(Finding(rid, msg, Severity(sev), Category.SECURITY,
                                        file=filename, line=i, snippet=stripped[:120]))
    return findings
