"""Style checks: naming, whitespace, TODOs, prints."""
from __future__ import annotations
import re
from .models import Finding, Severity, Category
from .lexer import long_lines, trailing_whitespace_lines, tab_lines

SNAKE = re.compile(r"^_?[a-z][a-z0-9_]*$")
PASCAL = re.compile(r"^_?[A-Z][A-Za-z0-9]*$")

def is_snake_case(name):
    return bool(SNAKE.match(name)) or name.startswith("__")

def is_pascal_case(name):
    return bool(PASCAL.match(name))

def scan_style(source, filename, config):
    out = []
    for ln, length, text in long_lines(source, config.max_line_length):
        out.append(Finding("STY001", f"Line too long ({length} > {config.max_line_length})",
                           Severity.LOW, Category.STYLE, file=filename, line=ln,
                           snippet=text.strip()[:120]))
    for ln in trailing_whitespace_lines(source):
        out.append(Finding("STY002", "Trailing whitespace", Severity.INFO,
                           Category.STYLE, file=filename, line=ln))
    for ln in tab_lines(source):
        out.append(Finding("STY003", "Tab character used", Severity.LOW,
                           Category.STYLE, file=filename, line=ln))
    for i, line in enumerate(source.splitlines(), 1):
        s = line.strip()
        if re.search(r"\b(TODO|FIXME|XXX|HACK)\b", line):
            out.append(Finding("STY004", "TODO/FIXME marker left in code", Severity.INFO,
                               Category.STYLE, file=filename, line=i, snippet=s[:120]))
        if re.match(r"print\s*\(", s):
            out.append(Finding("STY005", "print() used; prefer logging", Severity.LOW,
                               Category.STYLE, file=filename, line=i, snippet=s[:120]))
        if re.match(r"from\s+[\w.]+\s+import\s+\*", s):
            out.append(Finding("STY006", "Wildcard import", Severity.MEDIUM,
                               Category.STYLE, file=filename, line=i, snippet=s[:120]))
    return out
