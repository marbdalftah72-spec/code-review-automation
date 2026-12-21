"""Unified diff parsing and finding filtering."""
from __future__ import annotations
import re

def parse_unified_diff(diff_text):
    """Return {filename: set(changed new-file line numbers)}."""
    changed, current, new_line = {}, None, None
    for line in diff_text.splitlines():
        if line.startswith("+++ "):
            path = line[4:].strip().split("\t")[0]
            if path.startswith("b/"):
                path = path[2:]
            current = None if path == "/dev/null" else path
            if current:
                changed.setdefault(current, set())
        elif line.startswith("@@"):
            m = re.search(r"\+(\d+)(?:,(\d+))?", line)
            new_line = int(m.group(1)) if m else None
        elif current is not None and new_line is not None:
            if line.startswith("+") and not line.startswith("+++"):
                changed[current].add(new_line)
                new_line += 1
            elif line.startswith("-") or line.startswith("\\"):
                pass
            else:
                new_line += 1
    return changed

def filter_findings_to_diff(findings, changed):
    out = []
    for f in findings:
        lines = changed.get(f.file)
        if lines is None:
            for path, ls in changed.items():
                if f.file.endswith(path) or path.endswith(f.file):
                    lines = ls
                    break
        if lines and f.line in lines:
            out.append(f)
    return out
