#!/usr/bin/env python3
"""Measure instruction file sizes and optional project-selected line budgets."""

import argparse
import json
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=WORKSPACE)
    parser.add_argument("--root-lines", type=int, default=150)
    parser.add_argument("--repository-lines", type=int, default=140)
    parser.add_argument("--memory-lines", type=int, default=80)
    parser.add_argument("--strict", action="store_true", help="Fail when measured files exceed selected line budgets.")
    args = parser.parse_args()
    if min(args.root_lines, args.repository_lines, args.memory_lines) <= 0:
        parser.error("Line budgets must be positive")
    root = args.workspace.resolve()
    paths = [(root / name, args.root_lines) for name in ("AGENTS.md", "CLAUDE.md")]
    paths.append((root / "bin/memory/MEMORY.md", args.memory_lines))
    rules = root / "docs/repository-rules"
    for name in ("AGENTS.md", "CLAUDE.md"):
        paths.extend((path, args.repository_lines) for path in sorted(rules.rglob(name))
                     if "_template" not in path.relative_to(rules).parts)
    results, failed = [], False
    for path, budget in paths:
        row = {"path": str(path.relative_to(root)), "budget": budget}
        if not path.is_file() or not path.resolve().is_relative_to(root):
            row["status"] = "missing or outside workspace"
        else:
            try:
                row["lines"] = len(path.read_text(encoding="utf-8").splitlines())
                row["status"] = "over" if row["lines"] > budget else "ok"
            except (OSError, UnicodeError):
                row["status"] = "unreadable"
        failed |= row["status"] != "ok"
        results.append(row)
    print(json.dumps({"measurement": "file line counts; not total native startup context", "files": results}, indent=2))
    return int(args.strict and failed)


if __name__ == "__main__":
    raise SystemExit(main())
