"""Command line interface."""
from __future__ import annotations
import argparse, pathlib, sys
from .config import ReviewConfig, preset, PRESETS
from .reviewer import ReviewEngine
from .reporting import render
from .rules import list_rules
from .persistence import ReportStore
from .suggestions import apply_safe_fixes
from .diff import parse_unified_diff, filter_findings_to_diff

def build_parser():
    p = argparse.ArgumentParser(prog="code-review",
                                description="Automated code review platform")
    sub = p.add_subparsers(dest="command")
    r = sub.add_parser("review", help="Review a file or directory")
    r.add_argument("path")
    r.add_argument("--format", default="text",
                   choices=["text", "json", "markdown", "html"])
    r.add_argument("--preset", default="default", choices=list(PRESETS))
    r.add_argument("--config")
    r.add_argument("--output")
    r.add_argument("--db")
    r.add_argument("--diff", help="Unified diff file; only report changed lines")
    ru = sub.add_parser("rules", help="List rules")
    ru.add_argument("--category"); ru.add_argument("--severity")
    i = sub.add_parser("init", help="Write a default config file")
    i.add_argument("--output", default="code-review.json")
    i.add_argument("--preset", default="default", choices=list(PRESETS))
    h = sub.add_parser("history", help="Show stored report history")
    h.add_argument("--db", required=True)
    h.add_argument("--limit", type=int, default=20)
    f = sub.add_parser("fix", help="Apply safe whitespace fixes")
    f.add_argument("path"); f.add_argument("--in-place", action="store_true")
    return p

def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 2
    if args.command == "rules":
        for rule in list_rules(args.category, args.severity):
            print(f"{rule.id} [{rule.severity}] {rule.category} {rule.name}: {rule.description}")
        return 0
    if args.command == "init":
        preset(args.preset).save(args.output)
        print(f"Wrote {args.output}")
        return 0
    if args.command == "history":
        with ReportStore(args.db) as store:
            for row in store.list(args.limit):
                print(row)
            print(store.stats())
        return 0
    if args.command == "fix":
        p = pathlib.Path(args.path)
        fixed, fixes = apply_safe_fixes(p.read_text(encoding="utf-8"))
        if args.in_place:
            p.write_text(fixed, encoding="utf-8")
        else:
            sys.stdout.write(fixed)
        print(f"fixes: {fixes}", file=sys.stderr)
        return 0
    if args.command == "review":
        config = ReviewConfig.load(args.config) if args.config else preset(args.preset)
        engine = ReviewEngine(config)
        report = engine.review_project(pathlib.Path(args.path))
        if args.diff:
            changed = parse_unified_diff(
                pathlib.Path(args.diff).read_text(encoding="utf-8"))
            for fr in report.files:
                fr.findings = filter_findings_to_diff(fr.findings, changed)
        output = render(report, args.format)
        if args.output:
            pathlib.Path(args.output).write_text(output, encoding="utf-8")
            print(f"Wrote {args.output}")
        else:
            print(output)
        if args.db:
            with ReportStore(args.db) as store:
                print(f"stored report {store.save(report)}", file=sys.stderr)
        return 1 if engine.should_fail(report) else 0
    return 2

if __name__ == "__main__":
    raise SystemExit(main())
