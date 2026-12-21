"""AST-based correctness / documentation / complexity checks for Python."""
from __future__ import annotations
import ast
from .models import Finding, Severity, Category
from .complexity import function_complexities
from .style import is_snake_case, is_pascal_case

def parse(source):
    return ast.parse(source)

def analyze_ast(source, filename, config):
    """Return (findings, info dict). SyntaxError propagates to the caller."""
    tree = parse(source)
    findings = []
    info = {"functions": 0, "classes": 0, "imports": 0}

    def add(rid, msg, sev, cat, line):
        findings.append(Finding(rid, msg, sev, cat, file=filename, line=line))

    if config.require_docstrings and not ast.get_docstring(tree):
        add("DOC001", "Module has no docstring", Severity.LOW, Category.DOCUMENTATION, 1)

    imported, used = {}, set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            used.add(n.id)
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
            used.add(n.value.id)

    for n in ast.walk(tree):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            info["imports"] += 1
            for a in n.names:
                if a.name != "*":
                    imported[a.asname or a.name.split(".")[0]] = n.lineno
        elif isinstance(n, ast.ClassDef):
            info["classes"] += 1
            if not is_pascal_case(n.name):
                add("STY008", f"Class '{n.name}' is not PascalCase",
                    Severity.LOW, Category.STYLE, n.lineno)
            if config.require_docstrings and not ast.get_docstring(n):
                add("DOC003", f"Class '{n.name}' has no docstring",
                    Severity.LOW, Category.DOCUMENTATION, n.lineno)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            info["functions"] += 1
            if not is_snake_case(n.name):
                add("STY007", f"Function '{n.name}' is not snake_case",
                    Severity.LOW, Category.STYLE, n.lineno)
            if (config.require_docstrings and not ast.get_docstring(n)
                    and not n.name.startswith("_")):
                add("DOC002", f"Function '{n.name}' has no docstring",
                    Severity.LOW, Category.DOCUMENTATION, n.lineno)
            defaults = list(n.args.defaults) + [x for x in n.args.kw_defaults if x is not None]
            for d in defaults:
                if isinstance(d, (ast.List, ast.Dict, ast.Set)):
                    add("COR002", f"Mutable default argument in '{n.name}'",
                        Severity.HIGH, Category.CORRECTNESS, n.lineno)
        elif isinstance(n, ast.ExceptHandler):
            if n.type is None:
                add("COR001", "Bare except clause", Severity.MEDIUM,
                    Category.CORRECTNESS, n.lineno)
            elif isinstance(n.type, ast.Name) and n.type.id in ("Exception", "BaseException"):
                add("COR005", "Catching broad Exception", Severity.LOW,
                    Category.CORRECTNESS, n.lineno)
        elif isinstance(n, ast.Assert):
            add("COR006", "assert used; may be stripped with -O", Severity.LOW,
                Category.CORRECTNESS, n.lineno)
        elif isinstance(n, ast.Global):
            add("COR007", "global statement used", Severity.LOW,
                Category.CORRECTNESS, n.lineno)

    for name, line in imported.items():
        if name not in used and name != "annotations":
            add("COR004", f"Imported name '{name}' is never used",
                Severity.LOW, Category.CORRECTNESS, line)

    for n in ast.walk(tree):
        if isinstance(n, (ast.For, ast.While)):
            for x in ast.walk(n):
                if isinstance(x, ast.AugAssign) and isinstance(x.op, ast.Add):
                    add("PER001", "Possible string concatenation in a loop",
                        Severity.LOW, Category.PERFORMANCE, x.lineno)
                    break

    fns = function_complexities(tree)
    info["function_details"] = fns
    info["max_complexity"] = max([f["complexity"] for f in fns], default=0)
    info["avg_complexity"] = round(sum(f["complexity"] for f in fns) / len(fns), 2) if fns else 0.0
    info["max_nesting"] = max([f["nesting"] for f in fns], default=0)
    for f in fns:
        if f["complexity"] > config.max_complexity:
            add("CMP001", f"Function '{f['name']}' complexity {f['complexity']} > {config.max_complexity}",
                Severity.MEDIUM, Category.COMPLEXITY, f["line"])
        if f["nesting"] > config.max_nesting:
            add("CMP002", f"Function '{f['name']}' nesting {f['nesting']} > {config.max_nesting}",
                Severity.MEDIUM, Category.COMPLEXITY, f["line"])
        if f["length"] > config.max_function_lines:
            add("CMP003", f"Function '{f['name']}' is {f['length']} lines > {config.max_function_lines}",
                Severity.MEDIUM, Category.COMPLEXITY, f["line"])
        if f["args"] > config.max_arguments:
            add("CMP004", f"Function '{f['name']}' has {f['args']} arguments > {config.max_arguments}",
                Severity.LOW, Category.COMPLEXITY, f["line"])
        if f["returns"] > config.max_returns:
            add("CMP005", f"Function '{f['name']}' has {f['returns']} returns > {config.max_returns}",
                Severity.LOW, Category.COMPLEXITY, f["line"])
    return findings, info
