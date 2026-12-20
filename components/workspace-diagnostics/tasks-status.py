#!/usr/bin/env python3
"""List task-local phases without querying any external tracker."""

import argparse
import json
from pathlib import Path
import re

WORKSPACE = Path(__file__).resolve().parents[2]
PHASE = re.compile(
    r"^(?:[-*] )?\s*(?:\*\*)?(?:Phase(?: and risk)?|Status|Статус|Текущий этап(?: и статус)?)"
    r"(?:\*\*)?\s*(?::|[—–-])\s*(.*)$", re.IGNORECASE
)


def rows(root, include_done):
    for path in sorted((root / "docs/tasks").glob("*/*/state.md")):
        if (not re.fullmatch(r"\d{4}-(?:0[1-9]|1[0-2])", path.parent.parent.name)
                or not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root)):
            continue
        phase, error = "", None
        try:
            for line in path.read_text(encoding="utf-8").splitlines():
                match = PHASE.match(line)
                if match:
                    phase = match.group(1).strip()
                    break
        except (OSError, UnicodeError):
            error = "unreadable state"
        if not include_done and re.match(r"^(done|completed|closed)\b", phase, re.IGNORECASE):
            continue
        item = {"id": path.parent.name, "month": path.parent.parent.name,
                "phase": phase or "unknown", "state": str(path.relative_to(root))}
        if error:
            item["error"] = error
        yield item


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=WORKSPACE)
    parser.add_argument("--all", action="store_true", help="Include completed task records.")
    args = parser.parse_args()
    print(json.dumps(list(rows(args.workspace.resolve(), args.all)), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
