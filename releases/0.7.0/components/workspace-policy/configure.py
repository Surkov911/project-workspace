#!/usr/bin/env python3
"""Preview or register the workspace policy in native project hook settings."""
import argparse
import json
from pathlib import Path
import shlex
import sys

ROOT = Path(__file__).resolve().parents[2]
MARKER = "Project Workspace policy"


def powershell_quote(value):
    return "'" + value.replace("'", "''") + "'"


def entry(client):
    python, script = sys.executable, str(ROOT / "bin/hooks/policy.py")
    hook = {"type": "command", "statusMessage": MARKER}
    if client == "codex":
        hook.update(command=shlex.join([python, script]), commandWindows="& " + " ".join(map(powershell_quote, [python, script])))
        matcher = "Bash|apply_patch"
    else:
        hook.update(command=python, args=[script], onFailure="block")
        matcher = "Bash|PowerShell|Edit|Write|MultiEdit|NotebookEdit"
    return {"matcher": matcher, "hooks": [hook]}


def plan(client, disable=False):
    relative = ".codex/hooks.json" if client == "codex" else ".claude/settings.json"
    path = ROOT / relative
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Refusing to update a linked native settings path")
    settings = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    groups = settings.setdefault("hooks", {}).setdefault("PreToolUse", [])
    for group in list(groups):
        hooks = group["hooks"]
        managed = [hook for hook in hooks if hook.get("statusMessage") == MARKER]
        if managed:
            if len(hooks) != 1 or len(managed) != 1:
                raise ValueError("Managed hook shares a group with other hooks; reconcile manually")
            groups.remove(group)
    if not disable:
        groups.append(entry(client))
    return path, settings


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
            local = ROOT / "bin/hooks/policy.local.json"
            if not args.disable and not local.is_file():
                raise ValueError("Review policy.example.json and create policy.local.json first")
            for path, settings in changes:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"applied": args.apply, "disabled": args.disable, "paths": [str(path.relative_to(ROOT)) for path, _ in changes]}))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        parser.exit(1, f"Configuration failed: {type(error).__name__}. Review native settings and local policy.\n")


if __name__ == "__main__":
    main()
