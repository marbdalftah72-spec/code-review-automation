"""Input validation helpers."""
from __future__ import annotations
import pathlib, re

class ValidationError(ValueError):
    pass

def validate_source(source, max_bytes=2_000_000):
    if not isinstance(source, str):
        raise ValidationError("source must be a string")
    if len(source.encode("utf-8", errors="ignore")) > max_bytes:
        raise ValidationError("source too large")
    if "\x00" in source:
        raise ValidationError("source contains NUL bytes")
    return source

def validate_filename(name):
    if not name or not isinstance(name, str):
        raise ValidationError("filename required")
    if "\x00" in name:
        raise ValidationError("invalid filename")
    return name.strip()

def validate_path(path, must_exist=True):
    p = pathlib.Path(path)
    if must_exist and not p.exists():
        raise ValidationError(f"path does not exist: {path}")
    return p

def validate_format(fmt):
    fmt = str(fmt).lower()
    if fmt not in ("text", "json", "markdown", "md", "html"):
        raise ValidationError(f"unsupported format: {fmt}")
    return "markdown" if fmt == "md" else fmt

def validate_rule_id(rule_id):
    if not re.fullmatch(r"[A-Z]{2,4}\d{3}", str(rule_id)):
        raise ValidationError(f"invalid rule id: {rule_id}")
    return rule_id

def clamp_score(v):
    return max(0.0, min(100.0, float(v)))

def sanitize_html(text):
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#x27;"))
