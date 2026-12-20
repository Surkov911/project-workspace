#!/usr/bin/env python3
"""Install or refresh a small user-scoped bootstrap skill for either native client."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

KIT = Path(__file__).resolve().parents[1]
MARKER = re.compile(rb"^<!-- workspace-kit managed: ([0-9a-f]{64}) -->\n", re.MULTILINE)


def render(kit):
    version = (kit / "VERSION").read_text().strip()
    location = json.dumps(kit.as_posix(), ensure_ascii=False)
    frontmatter = (
        "---\nname: project-bootstrap\n"
        "description: Initialize, inspect, adopt or upgrade a project or company AI workspace using Project Workspace.\n"
        "---\n"
    )
    body = (
        f"\n# Project bootstrap\n\n"
        f"The installed Project Workspace kit is at {location} (release {version}).\n"
        "When the user requests workspace setup, inspection or migration, resolve the explicit target "
        "workspace and read that kit's README.md and .agents/skills/project-bootstrap/SKILL.md. "
        "Follow its current documented CLI and selection workflow. Confirm actual target scope, "
        "preserve project-owned files and verify both requested native clients. "
        "For a moved kit, reinstall this user-scoped entrypoint from its new root.\n"
    )
    raw = (frontmatter + body).encode("utf-8")
    marker = f"<!-- workspace-kit managed: {hashlib.sha256(raw).hexdigest()} -->\n"
    return (frontmatter + marker + body).encode("utf-8")


def managed(data):
    matches = list(MARKER.finditer(data))
    if len(matches) != 1:
        return False
    match = matches[0]
    raw = data[:match.start()] + data[match.end():]
    return hashlib.sha256(raw).hexdigest().encode() == match.group(1)


def plan(targets, content):
    actions = []
    for client, root in targets:
        path = root.expanduser().resolve() / "project-bootstrap/SKILL.md"
        if path.parent.is_symlink() or path.is_symlink() or (path.exists() and not path.is_file()):
            actions.append((client, path, "conflict", None))
            continue
        before = path.read_bytes() if path.is_file() else None
        if before is None:
            action = "conflict" if path.parent.exists() and any(path.parent.iterdir()) else "create"
        elif before == content:
            action = "unchanged"
        elif managed(before):
            action = "update"
        else:
            action = "conflict"
        actions.append((client, path, action, before))
    return actions


def apply_actions(actions, content):
    for _, path, action, before in actions:
        if path.parent.is_symlink() or path.is_symlink():
            raise ValueError("Skill path changed during installation")
        if action == "unchanged":
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        if action == "create":
            with path.open("xb") as stream:
                stream.write(content)
        elif action == "update":
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(content)
            try:
                if path.is_symlink() or path.read_bytes() != before:
                    raise ValueError("Existing skill changed during installation")
                temporary.chmod(path.stat().st_mode & 0o777)
                os.replace(temporary, path)
            finally:
                if temporary.exists():
                    temporary.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client", choices=("codex", "claude", "both"), default="both")
    parser.add_argument("--codex-skills", type=Path, default=Path.home() / ".agents/skills")
    parser.add_argument("--claude-skills", type=Path, default=Path.home() / ".claude/skills")
    parser.add_argument("--apply", action="store_true", help="Apply the planned changes.")
    args = parser.parse_args()
    candidates = [("codex", args.codex_skills), ("claude", args.claude_skills)]
    selected = [item for item in candidates if args.client in ("both", item[0])]
    try:
        content = render(KIT)
        actions = plan(selected, content)
        if len({path for _, path, _, _ in actions}) != len(actions):
            raise ValueError("Native skill roots must be distinct")
        conflicts = any(action == "conflict" for _, _, action, _ in actions)
        if args.apply and not conflicts:
            apply_actions(actions, content)
        print(json.dumps({"actions": [{"client": client, "path": str(path), "action": action}
                                       for client, path, action, _ in actions],
                          "applied": args.apply and not conflicts}, indent=2))
        return int(conflicts)
    except (OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
