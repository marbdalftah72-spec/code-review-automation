"""Line-level lexical analysis and language detection."""
from __future__ import annotations
import pathlib, re

LANGUAGES = {".py": "python", ".js": "javascript", ".ts": "typescript",
             ".java": "java", ".c": "c", ".cpp": "cpp", ".h": "c", ".go": "go",
             ".rb": "ruby", ".php": "php", ".rs": "rust", ".sh": "shell"}
COMMENT_PREFIX = {"python": "#", "ruby": "#", "shell": "#", "javascript": "//",
                  "typescript": "//", "java": "//", "c": "//", "cpp": "//",
                  "go": "//", "php": "//", "rust": "//"}

def detect_language(filename):
    return LANGUAGES.get(pathlib.Path(str(filename)).suffix.lower(), "text")

def split_lines(source):
    return source.splitlines()

def classify_lines(source, language="python"):
    prefix = COMMENT_PREFIX.get(language, "#")
    code = comment = blank = 0
    in_block = False
    triple_dq = chr(34) * 3
    triple_sq = chr(39) * 3
    for raw in split_lines(source):
        s = raw.strip()
        if not s:
            blank += 1; continue
        if in_block:
            comment += 1
            if "*/" in s or triple_dq in s or triple_sq in s:
                in_block = False
            continue
        if s.startswith("/*") or s.startswith(triple_dq) or s.startswith(triple_sq):
            comment += 1
            if s.count(triple_dq) < 2 and s.count(triple_sq) < 2 and "*/" not in s[2:]:
                # single-line docstring: opener also closes on same line
                if not (len(s) > 6 and (s.endswith(triple_dq) or s.endswith(triple_sq))):
                    in_block = True
            continue
        if s.startswith(prefix):
            comment += 1
        else:
            code += 1
    return {"total": code + comment + blank, "code": code,
            "comment": comment, "blank": blank}

def long_lines(source, limit):
    return [(i + 1, len(l), l) for i, l in enumerate(split_lines(source)) if len(l) > limit]

def trailing_whitespace_lines(source):
    return [i + 1 for i, l in enumerate(split_lines(source)) if l != l.rstrip() and l.strip()]

def tab_lines(source):
    return [i + 1 for i, l in enumerate(split_lines(source)) if "\t" in l]

def normalize_line(line):
    return re.sub(r"\s+", " ", line.strip().lower())
