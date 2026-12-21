"""Duplicate code block detection via normalized line hashing."""
from __future__ import annotations
import hashlib
from .lexer import normalize_line
from .models import Finding, Severity, Category

def _blocks(source, block_size):
    lines = [normalize_line(l) for l in source.splitlines()]
    out = {}
    for i in range(len(lines) - block_size + 1):
        chunk = lines[i:i + block_size]
        if sum(1 for c in chunk if c) < block_size - 1:
            continue
        if all(len(c) < 4 for c in chunk):
            continue
        h = hashlib.sha1("\n".join(chunk).encode()).hexdigest()
        out.setdefault(h, []).append(i + 1)
    return out

def find_duplicates(sources, block_size=6):
    """sources: dict filename -> source. Findings for 2nd+ occurrences."""
    seen, findings = {}, []
    for fname, source in sources.items():
        for h, starts in _blocks(source, block_size).items():
            for start in starts:
                if h in seen and seen[h] != (fname, start):
                    of, ol = seen[h]
                    if of == fname and abs(ol - start) < block_size:
                        continue
                    findings.append(Finding(
                        "DUP001",
                        f"Duplicated {block_size}-line block (also at {of}:{ol})",
                        Severity.MEDIUM, Category.DUPLICATION, file=fname, line=start))
                else:
                    seen.setdefault(h, (fname, start))
    uniq = {}
    for f in findings:
        uniq[f.key] = f
    return list(uniq.values())

def duplication_ratio(sources, block_size=6):
    total = sum(len(s.splitlines()) for s in sources.values())
    if not total:
        return 0.0
    return round(min(1.0, len(find_duplicates(sources, block_size)) * block_size / total), 4)
