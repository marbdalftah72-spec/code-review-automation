"""Fix suggestions and safe auto-fixes."""
from __future__ import annotations
import re
from .rules import RULES

def suggestion_for(rule_id):
    r = RULES.get(rule_id)
    return r.suggestion if r else "Review this finding"

def enrich(findings):
    for f in findings:
        if not f.suggestion:
            f.suggestion = suggestion_for(f.rule_id)
    return findings

def apply_safe_fixes(source):
    """Whitespace-only fixes. Returns (new_source, sorted fix names)."""
    fixes, out = [], []
    for line in source.splitlines():
        new = line.rstrip()
        if new != line:
            fixes.append("trailing-whitespace")
        if "\t" in new:
            new = new.expandtabs(4)
            fixes.append("tabs-to-spaces")
        out.append(new)
    result = "\n".join(out)
    if source.endswith("\n"):
        result += "\n"
    collapsed = re.sub(r"\n{4,}", "\n\n\n", result)
    if collapsed != result:
        fixes.append("blank-lines")
        result = collapsed
    return result, sorted(set(fixes))

def priority(findings):
    return sorted(findings, key=lambda f: (-f.severity.weight, f.file, f.line))
