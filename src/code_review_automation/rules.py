"""Rule registry: every check the platform can emit."""
from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class Rule:
    id: str; name: str; category: str; severity: str
    description: str; suggestion: str = ""
    def to_dict(self):
        return {"id": self.id, "name": self.name, "category": self.category,
                "severity": self.severity, "description": self.description,
                "suggestion": self.suggestion}

_RULES = [
    ("STY001", "line-too-long", "style", "low", "Line exceeds configured length", "Wrap the line"),
    ("STY002", "trailing-whitespace", "style", "info", "Trailing whitespace", "Remove trailing whitespace"),
    ("STY003", "tab-indentation", "style", "low", "Tab character used", "Use spaces for indentation"),
    ("STY004", "todo-comment", "style", "info", "TODO/FIXME left in code", "Resolve or track the TODO"),
    ("STY005", "print-statement", "style", "low", "print() used instead of logging", "Use the logging module"),
    ("STY006", "wildcard-import", "style", "medium", "Wildcard import", "Import names explicitly"),
    ("STY007", "bad-function-name", "style", "low", "Function name is not snake_case", "Rename to snake_case"),
    ("STY008", "bad-class-name", "style", "low", "Class name is not PascalCase", "Rename to PascalCase"),
    ("STY009", "bad-variable-name", "style", "info", "Variable name unclear", "Use a descriptive name"),
    ("SEC001", "eval-usage", "security", "critical", "eval() executes arbitrary code", "Avoid eval; parse data safely"),
    ("SEC002", "exec-usage", "security", "critical", "exec() executes arbitrary code", "Avoid exec"),
    ("SEC003", "shell-true", "security", "high", "subprocess with shell=True", "Pass an argument list, shell=False"),
    ("SEC004", "hardcoded-secret", "security", "critical", "Hardcoded password/secret/token", "Load secrets from environment"),
    ("SEC005", "pickle-load", "security", "high", "pickle deserialization", "Use json or a safe format"),
    ("SEC006", "weak-hash", "security", "medium", "Weak hash (md5/sha1)", "Use sha256 or stronger"),
    ("SEC007", "sql-string-format", "security", "high", "SQL built by string formatting", "Use parameterized queries"),
    ("SEC008", "os-system", "security", "high", "os.system shell command", "Use subprocess with argument list"),
    ("SEC009", "insecure-random", "security", "medium", "random module for security values", "Use secrets module"),
    ("SEC010", "debug-true", "security", "medium", "Debug mode enabled", "Disable debug in production"),
    ("CMP001", "high-complexity", "complexity", "medium", "Cyclomatic complexity too high", "Extract helper functions"),
    ("CMP002", "deep-nesting", "complexity", "medium", "Nesting too deep", "Use guard clauses / extract functions"),
    ("CMP003", "long-function", "complexity", "medium", "Function too long", "Split the function"),
    ("CMP004", "too-many-arguments", "complexity", "low", "Too many arguments", "Group arguments into an object"),
    ("CMP005", "too-many-returns", "complexity", "low", "Too many return statements", "Simplify control flow"),
    ("COR001", "bare-except", "correctness", "medium", "Bare except clause", "Catch specific exceptions"),
    ("COR002", "mutable-default", "correctness", "high", "Mutable default argument", "Use None as default"),
    ("COR003", "syntax-error", "correctness", "critical", "Source does not parse", "Fix the syntax error"),
    ("COR004", "unused-import", "correctness", "low", "Imported name never used", "Remove the import"),
    ("COR005", "broad-except", "correctness", "low", "Catching Exception broadly", "Catch specific exceptions"),
    ("COR006", "assert-statement", "correctness", "low", "assert used for validation", "Raise a real exception"),
    ("COR007", "global-statement", "correctness", "low", "global statement used", "Pass state explicitly"),
    ("DOC001", "missing-module-docstring", "documentation", "low", "Module has no docstring", "Add a module docstring"),
    ("DOC002", "missing-function-docstring", "documentation", "low", "Function has no docstring", "Add a docstring"),
    ("DOC003", "missing-class-docstring", "documentation", "low", "Class has no docstring", "Add a class docstring"),
    ("DUP001", "duplicate-block", "duplication", "medium", "Duplicated code block", "Extract shared code"),
    ("MNT001", "low-comment-ratio", "maintainability", "info", "Very few comments", "Document non-obvious logic"),
    ("PER001", "string-concat-loop", "performance", "low", "String concatenation in a loop", "Collect parts and join"),
]
RULES = {r[0]: Rule(*r) for r in _RULES}

def get_rule(rule_id):
    if rule_id not in RULES:
        raise KeyError(f"unknown rule: {rule_id}")
    return RULES[rule_id]

def list_rules(category=None, severity=None):
    out = list(RULES.values())
    if category:
        out = [r for r in out if r.category == category]
    if severity:
        out = [r for r in out if r.severity == severity]
    return sorted(out, key=lambda r: r.id)

def categories():
    return sorted({r.category for r in RULES.values()})
