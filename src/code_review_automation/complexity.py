"""Cyclomatic complexity and nesting analysis (AST based)."""
from __future__ import annotations
import ast

_BRANCH = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler,
           ast.With, ast.AsyncWith, ast.IfExp, ast.comprehension)

def cyclomatic(node):
    score = 1
    for n in ast.walk(node):
        if isinstance(n, _BRANCH):
            score += 1
        elif isinstance(n, ast.BoolOp):
            score += len(n.values) - 1
        elif type(n).__name__ == "Match":
            score += len(getattr(n, "cases", []) or [1])
    return score

def nesting_depth(node, depth=0):
    best = depth
    for child in ast.iter_child_nodes(node):
        d = depth + 1 if isinstance(child, (ast.If, ast.For, ast.AsyncFor,
                                            ast.While, ast.With, ast.Try)) else depth
        best = max(best, nesting_depth(child, d))
    return best

def function_complexities(tree):
    out = []
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.append({
                "name": n.name, "line": n.lineno,
                "complexity": cyclomatic(n), "nesting": nesting_depth(n),
                "length": getattr(n, "end_lineno", n.lineno) - n.lineno + 1,
                "args": len(n.args.args) + len(n.args.kwonlyargs),
                "returns": sum(1 for x in ast.walk(n) if isinstance(x, ast.Return)),
            })
    return out

def complexity_grade(score):
    return ("simple" if score <= 5 else "moderate" if score <= 10
            else "complex" if score <= 20 else "very-complex")
