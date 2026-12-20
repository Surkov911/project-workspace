#!/usr/bin/env python3
"""Expose local, shared repository instructions in a selected Git checkout."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

WORKSPACE = Path(__file__).resolve().parents[2]


def git(path, *args):
    result = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True)
    if result.returncode:
        raise ValueError("Unable to establish Git identity or metadata")
    return result.stdout.strip()


def ignored(path, name):
    return subprocess.run(["git", "-C", str(path), "check-ignore", "-q", "--", name],
                          capture_output=True).returncode == 0


def present(path):
    return path.exists() or path.is_symlink()


def copy_payload(content):
    checksum = hashlib.sha256(content).hexdigest()
    return f"<!-- workspace-standard managed copy: {checksum} -->\n".encode() + content


def copy_status(path):
    if not path.is_file() or path.is_symlink():
        return None
    data = path.read_bytes()
    first, separator, body = data.partition(b"\n")
    first = first.removesuffix(b"\r")
    prefix = b"<!-- workspace-standard managed copy: "
    if not separator or not first.startswith(prefix) or not first.endswith(b" -->"):
        return None
    checksum = first[len(prefix):-4].decode("ascii", errors="replace")
    return data, hashlib.sha256(body).hexdigest() == checksum


def refresh(path, before, content):
    if path.is_symlink() or path.read_bytes() != before:
        raise ValueError("Managed copy changed before refresh")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(content)
    try:
        if path.is_symlink() or path.read_bytes() != before:
            raise ValueError("Managed copy changed before refresh")
        temporary.chmod(path.stat().st_mode & 0o777)
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def prepare(workspace, selected, apply, mode):
    root = workspace.resolve()
    checkout = (root / selected).resolve()
    if checkout == root or not checkout.is_relative_to(root):
        raise ValueError("Select the exact product checkout inside the workspace")
    if Path(git(checkout, "rev-parse", "--show-toplevel")).resolve() != checkout:
        raise ValueError("Select the exact Git worktree root")
    common = Path(git(checkout, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()
    original = common.parent
    if common.name != ".git" or not original.is_relative_to(root) or original == root:
        raise ValueError("Unsupported Git common directory; reconcile repository layout")
    if Path(git(original, "rev-parse", "--show-toplevel")).resolve() != original:
        raise ValueError("Cannot identify original checkout")
    canonical = root / "docs/repository-rules" / original.relative_to(root) / "AGENTS.md"
    tracked = set(git(checkout, "ls-files", "--", "AGENTS.md", "CLAUDE.md").splitlines())
    mode = ("copy" if os.name == "nt" else "link") if mode == "auto" else mode
    plans, conflicts, writes = [], [], {}
    canonical_content = None
    if canonical.is_file() and not canonical.is_symlink() and canonical.resolve().is_relative_to(root):
        canonical_content = canonical.read_bytes()

    for name, content, link in (
        ("AGENTS.md", canonical_content, os.path.relpath(canonical, checkout)),
        ("CLAUDE.md", b"@AGENTS.md\n", "AGENTS.md"),
    ):
        target = checkout / name
        if name in tracked:
            if not target.is_file() or not target.resolve().is_relative_to(root):
                conflicts.append(f"Tracked {name} is unavailable or resolves outside the workspace")
            plans.append({"path": name, "action": "preserve tracked"})
            continue
        if present(target):
            if not target.is_file() or not target.resolve().is_relative_to(root):
                conflicts.append(f"Existing {name} is unavailable or resolves outside the workspace")
                continue
            copy = copy_status(target)
            if copy:
                previous, valid = copy
                if not valid or content is None:
                    conflicts.append(f"Managed copy {name} was locally edited or its source is unavailable")
                    continue
                desired = copy_payload(content)
                action = "keep copy" if previous == desired else "refresh copy"
                plans.append({"path": name, "action": action})
                if previous != desired:
                    writes[name] = (previous, desired)
                continue
            managed_link = target.is_symlink() and (
                (name == "AGENTS.md" and canonical_content is not None and target.resolve() == canonical.resolve())
                or (name == "CLAUDE.md" and Path(os.readlink(target)) == Path("AGENTS.md"))
            )
            plans.append({"path": name, "action": "keep link" if managed_link else "preserve existing"})
            continue
        if content is None:
            conflicts.append("No AGENTS.md or canonical repository instructions; record actual repository standards first")
            continue
        if mode == "link":
            plans.append({"path": name, "action": "link", "target": link})
        else:
            plans.append({"path": name, "action": "copy"})
            writes[name] = (None, copy_payload(content))

    private = [item for item in plans if item["action"] in ("link", "keep link", "copy", "keep copy", "refresh copy")]
    missing_exclusions = [item["path"] for item in private if not ignored(checkout, item["path"])]
    exclude = Path(git(checkout, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude"))
    if exclude.resolve() != common / "info/exclude" or exclude.is_symlink():
        raise ValueError("Unexpected Git local exclusion path")
    report = {"checkout": checkout.relative_to(root).as_posix(), "original": original.relative_to(root).as_posix(),
              "canonical": canonical.relative_to(root).as_posix(), "materialization": mode,
              "actions": plans, "local_exclusions": missing_exclusions, "conflicts": conflicts}
    if conflicts or not apply:
        return report, int(bool(conflicts))
    if missing_exclusions:
        exclude.parent.mkdir(parents=True, exist_ok=True)
        previous = exclude.read_bytes() if exclude.exists() else None
        prefix = previous or b""
        additions = ("\n" + "\n".join("/" + name for name in missing_exclusions) + "\n").encode()
        with exclude.open("ab") as stream:
            stream.write(additions)
        if any(not ignored(checkout, name) for name in missing_exclusions):
            if exclude.read_bytes() == prefix + additions:
                if previous is None:
                    exclude.unlink()
                else:
                    exclude.write_bytes(previous)
            raise ValueError("Git exclusions did not protect the planned instructions")
    for item in plans:
        target = checkout / item["path"]
        if item["action"] == "link":
            target.symlink_to(item["target"])
        elif item["path"] in writes:
            before, after = writes[item["path"]]
            if before is None:
                with target.open("xb") as stream:
                    stream.write(after)
            else:
                refresh(target, before, after)
    report["status"] = "applied"
    return report, 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("--workspace", type=Path, default=WORKSPACE)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--mode", choices=("auto", "link", "copy"), default="auto")
    args = parser.parse_args()
    try:
        result, status = prepare(args.workspace, args.checkout, args.apply, args.mode)
        print(json.dumps(result, indent=2))
        return status
    except (OSError, ValueError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
