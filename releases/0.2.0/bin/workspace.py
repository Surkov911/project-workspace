#!/usr/bin/env python3
"""Inspect and initialize an AI project workspace using its versioned core template."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


KIT = Path(__file__).resolve().parents[1]
STATE = Path("bin/workspace-standard/state.json")
BASELINE = Path("bin/workspace-standard/baseline")
MARKER = "# project-workspace private files"


class WorkspaceError(Exception):
    pass


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(root, *args):
    result = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True, check=False
    )
    return result.stdout.strip() if result.returncode == 0 else None


def checkout(path, root):
    top = git(path, "rev-parse", "--show-toplevel")
    if top is None or Path(top).resolve() != path:
        return None
    git_dir = git(path, "rev-parse", "--absolute-git-dir")
    common_dir = git(path, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if git_dir is None or common_dir is None:
        raise WorkspaceError(f"Cannot establish Git metadata for {path}")
    return {
        "path": str(path.relative_to(root)),
        "kind": "original" if Path(git_dir).resolve() == Path(common_dir).resolve() else "worktree",
        "branch": git(path, "symbolic-ref", "--quiet", "--short", "HEAD"),
        "head": git(path, "rev-parse", "--verify", "HEAD"),
    }


def existing_path(root, relative):
    relative = Path(relative)
    if relative.is_absolute() or ".." in relative.parts:
        raise WorkspaceError(f"Invalid workspace-relative path: {relative}")
    current = root
    for index, part in enumerate(relative.parts):
        current = current / part
        if current.is_symlink():
            raise WorkspaceError(f"Symlink requires reconciliation: {current}")
        if index < len(relative.parts) - 1 and current.exists() and not current.is_dir():
            raise WorkspaceError(f"Expected directory: {current}")
    return current


def inventory(root):
    repositories = []
    if root.exists() and not root.is_dir():
        raise WorkspaceError(f"Project root is not a directory: {root}")
    if root.is_dir():
        candidates = [root] + sorted(
            path for path in root.iterdir()
            if not path.name.startswith(".") and path.is_dir() and not path.is_symlink()
            and (path / ".git").exists()
        )
        for path in candidates:
            item = checkout(path, root)
            if item:
                repositories.append(item)
    originals = [item for item in repositories if item["kind"] == "original"]
    topology = "multi-repository" if len(originals) > 1 or any(
        item["path"] != "." for item in originals
    ) else "single-repository"
    markers = (
        "AGENTS.md", "CLAUDE.md", ".agents", ".codex", ".claude", ".mcp.json",
        "docs", "bin", str(STATE),
    )
    return {
        "root": str(root),
        "exists": root.exists(),
        "profile": topology,
        "repositories": repositories,
        "existing_environment": [
            name for name in markers if (root / name).exists() or (root / name).is_symlink()
        ],
        "discovery_scope": "workspace root and immediate child Git checkouts",
    }


def installed(root):
    path = existing_path(root, STATE)
    if not path.exists():
        return None
    state = read_json(path)
    if not isinstance(state, dict) or state.get("schema_version") != 1:
        raise WorkspaceError("Unsupported workspace metadata schema")
    if not isinstance(state.get("managed_files"), list):
        raise WorkspaceError("Invalid managed file metadata")
    return state


def inspect(root, version):
    info = inventory(root)
    state = installed(root)
    info["available_version"] = version
    info["adopted_version"] = state.get("adopted_version") if state else None
    info["target_version"] = state.get("target_version") if state else None
    info["status"] = state.get("status") if state else "unregistered"
    info["clients"] = state.get("clients", {}) if state else {}
    return info


def check(root, version):
    result = inspect(root, version)
    state = installed(root)
    drift = []
    if state:
        for item in state["managed_files"]:
            path = item["path"]
            expected = item["baseline_sha256"]
            current = existing_path(root, path)
            baseline = existing_path(root, item["baseline_path"])
            if not baseline.is_file() or digest(baseline.read_bytes()) != expected:
                drift.append({"path": path, "status": "baseline missing or modified"})
            if not current.is_file():
                drift.append({"path": path, "status": "missing or not a regular file"})
            elif digest(current.read_bytes()) != expected:
                drift.append({"path": path, "status": "locally modified"})
        if any(item["path"] == "." for item in result["repositories"]):
            for private_path in state.get("private_paths", []):
                relative = private_path.rstrip("/")
                if git(root, "check-ignore", "--", relative) is None:
                    drift.append({"path": relative, "status": "private path not excluded"})
    result["drift"] = drift
    return result


def render(info, name, purpose):
    component = read_json(KIT / "components/core/manifest.json")
    files = {}
    for source, destinations in component["files"].items():
        content = (KIT / source).read_text(encoding="utf-8")
        if source == "templates/AGENTS.md":
            content = content.replace("[Project name]", name)
            content = content.replace(
                "[Purpose, stack, workspace topology and product responsibilities.]",
                f"{purpose}\n\nWorkspace profile: {info['profile']}.",
            )
            content = content.replace(
                "- [Add workflow selection and repository-scope triggers applicable to this project.]",
                "- Use the native task skill for task intake, resume and progress.",
            )
        elif source == "templates/inventory.md":
            content = content.replace("- Project and purpose:", f"- Project and purpose: {name} — {purpose}")
            content = content.replace("- Workspace root and Git topology:", f"- Workspace root and Git topology: . ({info['profile']})")
            rows = [
                f"| {item['path']} | To verify | To verify | {item['branch'] or 'To verify'} | To verify | To verify |"
                for item in info["repositories"] if item["kind"] == "original"
            ]
            if rows:
                heading = "|---|---|---|---|---|---|"
                content = content.replace(heading, heading + "\n" + "\n".join(rows), 1)
        for destination in destinations:
            files[Path(destination)] = content.encode("utf-8")
    return files, component


def privacy_plan(root, info, private_paths):
    root_repo = next((item for item in info["repositories"] if item["path"] == "."), None)
    if root_repo is None:
        ancestor = root
        while not ancestor.exists():
            ancestor = ancestor.parent
        parent = git(ancestor, "rev-parse", "--show-toplevel")
        if parent and Path(parent).resolve() != root:
            raise WorkspaceError("Selected project is inside a different Git repository; choose its root")
        return None
    if root_repo["kind"] != "original":
        raise WorkspaceError("Initialize the original checkout, not a linked worktree")
    exclude = git(root, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude")
    if exclude is None:
        raise WorkspaceError("Cannot establish local Git exclusion file")
    path = Path(exclude)
    try:
        relative = path.relative_to(root)
    except ValueError as error:
        raise WorkspaceError("Git exclusion path is outside the selected workspace") from error
    path = existing_path(root, relative)
    original = path.read_bytes() if path.exists() else b""
    if git(root, "ls-files", "--", *[p.rstrip("/") for p in private_paths]):
        raise WorkspaceError("Private initialization paths are already tracked; reconcile them before adoption")
    missing = ["/" + item for item in private_paths if git(root, "check-ignore", "--", item.rstrip("/")) is None]
    if not missing:
        return None
    suffix = ("\n" + MARKER + "\n" + "\n".join(missing) + "\n").encode()
    return path, original, original + suffix


def create_file(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data)


def replace_file(path, expected, data):
    if (path.read_bytes() if path.exists() else b"") != expected:
        raise WorkspaceError(f"File changed during apply: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(data)
    try:
        if path.exists():
            temporary.chmod(path.stat().st_mode & 0o777)
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def initialize(args, root, version):
    info = inspect(root, version)
    if installed(root):
        result = check(root, version)
        result["action"] = "already initialized; inspect drift and complete pending verification"
        return result, 1 if result["drift"] else 0
    if args.profile != "auto":
        if args.profile == "single-repository" and info["profile"] == "multi-repository":
            raise WorkspaceError("Detected multiple repository checkouts; choose multi-repository")
        info["profile"] = args.profile
    profile = read_json(KIT / "profiles" / (info["profile"] + ".json"))
    name = args.name or root.name
    purpose = args.purpose or "Project purpose and technology stack remain to be verified."
    if "\n" in name or "\r" in name or "\n" in purpose or "\r" in purpose:
        raise WorkspaceError("Name and purpose must each be one line")
    files, component = render(info, name, purpose)
    if profile["components"] != [component["id"]]:
        raise WorkspaceError("Unsupported component selection")
    existing = {}
    conflicts = []
    managed = []
    for relative, data in files.items():
        baseline_relative = BASELINE / relative
        for target in (relative, baseline_relative):
            path = existing_path(root, target)
            if path.exists() and (not path.is_file() or path.read_bytes() != data):
                conflicts.append(str(target))
            existing[target] = path.exists()
        managed.append({
            "path": str(relative),
            "ownership": "generated",
            "component": component["id"],
            "baseline_sha256": digest(data),
            "baseline_path": str(baseline_relative),
        })
    excluded = privacy_plan(root, info, component["private_paths"])
    info.update({
        "action": "apply initialization" if args.apply else "plan initialization",
        "create": [str(path) for path, present in existing.items() if not present] + [str(STATE)],
        "unchanged": [str(path) for path, present in existing.items() if present],
        "conflicts": conflicts,
        "local_git_exclusions": str(excluded[0]) if excluded else None,
        "verification_pending": ["fresh Codex startup", "fresh Claude Code startup", "project-specific facts and checks"],
    })
    if conflicts or not args.apply:
        return info, 1 if conflicts else 0

    if excluded:
        replace_file(*excluded)
    for relative, data in files.items():
        for target in (relative, BASELINE / relative):
            path = existing_path(root, target)
            if not path.exists():
                create_file(path, data)
            elif not path.is_file() or path.read_bytes() != data:
                raise WorkspaceError(f"File changed during apply: {target}")
    for relative, data in files.items():
        for target in (relative, BASELINE / relative):
            if existing_path(root, target).read_bytes() != data:
                raise WorkspaceError(f"Scaffold verification failed: {target}")
    if any(item["path"] == "." for item in info["repositories"]):
        for private_path in component["private_paths"]:
            if git(root, "check-ignore", "--", private_path.rstrip("/")) is None:
                raise WorkspaceError(f"Private path is not excluded: {private_path}")
    state = read_json(KIT / "templates/standard-state.json")
    state.update({
        "target_version": version,
        "status": "in_progress",
        "capabilities": profile["components"],
        "clients": {"codex": {"status": "pending"}, "claude": {"status": "pending"}},
        "components": {component["id"]: {"version": component["version"], "status": "installed"}},
        "managed_files": managed,
        "private_paths": component["private_paths"],
        "verification": [{"area": "scaffold and baseline", "status": "passed"}],
    })
    state["profile"] = profile["id"]
    create_file(existing_path(root, STATE), (json.dumps(state, indent=2) + "\n").encode())
    info["target_version"] = version
    info["status"] = state["status"]
    return info, 0


def parser():
    command = argparse.ArgumentParser(description=__doc__)
    command.add_argument("--version", action="version", version=(KIT / "VERSION").read_text().strip())
    subcommands = command.add_subparsers(dest="operation", required=True)
    for operation in ("inspect", "check", "init"):
        sub = subcommands.add_parser(operation)
        sub.add_argument("project", type=Path)
        if operation == "init":
            sub.add_argument("--profile", choices=("auto", "single-repository", "multi-repository"), default="auto")
            sub.add_argument("--name")
            sub.add_argument("--purpose")
            sub.add_argument("--apply", action="store_true", help="Write the planned scaffold; without this flag only inspect.")
    return command


def main():
    args = parser().parse_args()
    try:
        root = args.project.expanduser().resolve()
        if root == KIT or KIT in root.parents or root in KIT.parents:
            raise WorkspaceError("Select a destination separate from the initialization kit")
        version = (KIT / "VERSION").read_text().strip()
        if args.operation == "init":
            result, status = initialize(args, root, version)
        elif args.operation == "check":
            result = check(root, version)
            status = 1 if result["drift"] else 0
        else:
            result, status = inspect(root, version), 0
        print(json.dumps(result, indent=2))
        return status
    except (WorkspaceError, OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
