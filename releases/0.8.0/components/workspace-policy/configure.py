#!/usr/bin/env python3
"""Preview or register the workspace policy in native project hook settings."""
import argparse
import json
import os
from pathlib import Path
import shlex
import sys
import tempfile

from policy import validate_policy

ROOT = Path(__file__).resolve().parents[2]
MARKER = "Project Workspace policy"


def powershell_quote(value):
    return "'" + value.replace("'", "''") + "'"


def entry(client):
    python, script = sys.executable, str(ROOT / "bin/hooks/policy.py")
    hook = {"type": "command", "statusMessage": MARKER, "timeout": 15}
    if client == "codex":
        hook.update(command=shlex.join([python, script]), commandWindows="& " + " ".join(map(powershell_quote, [python, script])))
        matcher = "Bash|apply_patch"
    else:
        hook.update(command=python, args=[script], onFailure="block")
        matcher = "Bash|PowerShell|Edit|Write|MultiEdit|NotebookEdit"
    return {"matcher": matcher, "hooks": [hook]}


def settings_path(client):
    relative = ".codex/hooks.json" if client == "codex" else ".claude/settings.json"
    path = ROOT / relative
    if path.is_symlink() or path.parent.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError("Refusing to update a linked or non-file native settings path")
    return path


def plan(client, disable=False):
    path = settings_path(client)
    before = path.read_bytes() if path.exists() else None
    settings = json.loads(before) if before is not None else {}
    groups = settings.get("hooks", {}).get("PreToolUse", [])
    managed = [group for group in groups if any(hook.get("statusMessage") == MARKER for hook in group["hooks"])]
    if len(managed) > 1 or any(len(group["hooks"]) != 1 for group in managed):
        raise ValueError("Ambiguous managed hook; reconcile manually")
    if (disable and not managed) or (not disable and managed == [entry(client)]):
        return path, before, before, "unchanged"
    if managed:
        groups.remove(managed[0])
    if not disable:
        settings.setdefault("hooks", {}).setdefault("PreToolUse", []).append(entry(client))
    after = (json.dumps(settings, indent=2) + "\n").encode("utf-8")
    return path, before, after, "create" if before is None else "update"


def apply(change):
    path, before, after, action = change
    if action == "unchanged":
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Native settings path changed during configuration")
    if before is None:
        with path.open("xb") as stream:
            stream.write(after)
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(after)
    try:
        if path.is_symlink() or path.read_bytes() != before:
            raise ValueError("Native settings changed during configuration")
        temporary.chmod(path.stat().st_mode & 0o777)
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client", choices=["codex", "claude", "both"], default="both")
    parser.add_argument("--disable", action="store_true")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    clients = ["codex", "claude"] if args.client == "both" else [args.client]
    try:
        changes = [plan(client, args.disable) for client in clients]
        if args.apply:
            if not args.disable:
                local = ROOT / "bin/hooks/policy.local.json"
                validate_policy(json.loads(local.read_text(encoding="utf-8")))
            for change in changes:
                apply(change)
        print(json.dumps({"applied": args.apply, "disabled": args.disable,
                          "changes": [{"path": str(path.relative_to(ROOT)), "action": action} for path, _, _, action in changes]}))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        parser.exit(1, f"Configuration failed: {type(error).__name__}. Review native settings and local policy.\n")


if __name__ == "__main__":
    main()
