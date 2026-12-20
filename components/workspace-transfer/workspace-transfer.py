#!/usr/bin/env python3
"""Plan, create and restore a private, portable workspace archive."""

import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
import os
import re
from pathlib import Path, PurePosixPath, PureWindowsPath
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile

WORKSPACE = Path(__file__).resolve().parents[2]
SCHEMA = 1
GENERATED = {"node_modules", "vendor", ".venv", "__pycache__", ".pytest_cache", ".cache", ".DS_Store"}
CREDENTIAL_DIRS = {".secrets", ".credentials"}
ENV_EXAMPLES = {".env.example", ".env.sample", ".env.template", ".env.defaults"}
CONFIGS = (".codex/config.toml", ".codex/hooks.json", ".claude/settings.json",
           ".claude/settings.local.json", ".mcp.json")


class TransferError(Exception):
    pass


def relative(value):
    if not isinstance(value, str) or "\\" in value:
        raise TransferError(f"Unsupported portable relative path: {value}")
    path = PurePosixPath(value)
    if path.is_absolute() or not path.parts or ".." in path.parts or PureWindowsPath(value).drive:
        raise TransferError(f"Invalid portable relative path: {value}")
    reserved = re.compile(r"^(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)", re.IGNORECASE)
    for part in path.parts:
        if any(character in part for character in '<>:"|?*') or any(ord(character) < 32 for character in part) or part.endswith((".", " ")) or reserved.match(part):
            raise TransferError(f"Path is incompatible with portable workspace archives: {value}")
    return path


def underneath(path, parent):
    return path == parent or parent in path.parents


def git(path, *args, required=True):
    try:
        environment = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
        result = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True, env=environment)
    except OSError:
        if not required:
            return None
        raise
    if result.returncode and required:
        raise TransferError(f"Unable to verify Git metadata for {path}")
    return result.stdout.strip() if result.returncode == 0 else None


def private_name(name):
    return name in CREDENTIAL_DIRS or (name == ".env" or name.startswith(".env.")) and name not in ENV_EXAMPLES


def find_git(root, explicit):
    original, linked, conflicts = [], [], []
    for current, dirs, files in os.walk(root, followlinks=False):
        directory = Path(current)
        rel = PurePosixPath(directory.relative_to(root).as_posix())
        has_git = ".git" in dirs or ".git" in files
        dirs[:] = [name for name in dirs if name != ".git" and not (directory / name).is_symlink()
                   and name not in GENERATED and not private_name(name)
                   and not any(underneath(rel / name, value) for value in explicit)]
        if not has_git:
            continue
        try:
            top = git(directory, "rev-parse", "--show-toplevel")
            gitdir = Path(git(directory, "rev-parse", "--absolute-git-dir")).resolve()
            common = Path(git(directory, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()
            if Path(top).resolve() != directory.resolve() or not common.is_relative_to(root):
                raise TransferError("External or unsupported Git metadata")
            branch = git(directory, "symbolic-ref", "--quiet", "--short", "HEAD", required=False)
            head = git(directory, "rev-parse", "--verify", "HEAD", required=False)
            entry = {"path": rel.as_posix(), "branch": branch, "head": head,
                     "common": common.relative_to(root).as_posix()}
            if gitdir == common:
                alternates = common / "objects/info/alternates"
                if alternates.is_file() and alternates.stat().st_size:
                    conflicts.append({"path": rel.as_posix(), "reason": "Git object alternates require a self-contained checkout"})
                original.append(entry)
            else:
                entry["dirty"] = bool(git(directory, "status", "--porcelain", "--untracked-files=normal"))
                entry["detached"] = branch is None
                linked.append(entry)
                dirs[:] = []
        except (OSError, TransferError) as error:
            conflicts.append({"path": rel.as_posix(), "reason": str(error)})
    return original, linked, conflicts


def tracked(root, original, path):
    for repo in sorted(original, key=lambda item: len(PurePosixPath(item["path"]).parts), reverse=True):
        base = root / repo["path"]
        try:
            child = path.relative_to(base)
        except ValueError:
            continue
        if child.parts and child.parts[0] != ".git":
            return bool(git(base, "ls-files", "--", child.as_posix()))
    return False


def link_info(root, path):
    raw = os.readlink(path)
    target = Path(raw).as_posix()
    if Path(raw).is_absolute() or PureWindowsPath(raw).drive:
        raise TransferError("Absolute symlink requires explicit exclusion or reconciliation")
    try:
        if not path.resolve().is_relative_to(root):
            raise TransferError("Symlink resolves outside workspace")
    except RuntimeError as error:
        raise TransferError("Symlink loop") from error
    validate_link(PurePosixPath(path.relative_to(root).as_posix()), target)
    return target


def survey(root, exclusions, omissions):
    if not root.is_dir() or not (root / "bin/workspace-standard/state.json").is_file():
        raise TransferError("Select an initialized project or company workspace root")
    explicit = [relative(value) for value in exclusions]
    original, linked, conflicts = find_git(root, explicit)
    known_linked = {item["path"] for item in linked}
    if set(omissions) - known_linked:
        raise TransferError("An explicit worktree omission does not match a discovered linked worktree")
    for item in linked:
        if (item["dirty"] or item["detached"]) and item["path"] not in omissions:
            conflicts.append({"path": item["path"], "reason": "dirty or detached linked worktree requires explicit omission"})
    linked_paths = [PurePosixPath(item["path"]) for item in linked]
    registrations = [PurePosixPath(item["common"]) / "worktrees" for item in original]
    entries, excluded, retained = [], [], []

    def visit(directory):
        for path in sorted(directory.iterdir()):
            rel = PurePosixPath(path.relative_to(root).as_posix())
            try:
                relative(rel.as_posix())
                if any(underneath(rel, value) for value in explicit):
                    excluded.append({"path": rel.as_posix(), "reason": "explicit exclusion"})
                    continue
                if rel in linked_paths or rel in registrations:
                    excluded.append({"path": rel.as_posix(), "reason": "linked worktree or registration"})
                    continue
                if private_name(path.name):
                    excluded.append({"path": rel.as_posix(), "reason": "credential material"})
                    continue
                if path.name in GENERATED or rel.parts[-3:] == ("bin", "code-graph", "cache"):
                    if not tracked(root, original, path):
                        excluded.append({"path": rel.as_posix(), "reason": "rebuildable data"})
                        continue
                    retained.append(rel.as_posix())
                if rel.parts[-3:] == ("bin", "workspace-standard", "active.json") or rel.parts[-2:] == ("workspace-standard-migrations", "active.json"):
                    conflicts.append({"path": rel.as_posix(), "reason": "active workspace migration"})
                    continue
                if ".git" in rel.parts and path.name.endswith(".lock"):
                    conflicts.append({"path": rel.as_posix(), "reason": "active Git lock"})
                    continue
                info = path.lstat()
                entry = {"path": rel.as_posix(), "mode": stat.S_IMODE(info.st_mode) & 0o777,
                         "mtime": info.st_mtime_ns}
                if stat.S_ISLNK(info.st_mode):
                    entry.update({"type": "link", "target": link_info(root, path)})
                elif stat.S_ISDIR(info.st_mode):
                    entry["type"] = "directory"
                elif stat.S_ISREG(info.st_mode):
                    entry.update({"type": "file", "size": info.st_size})
                else:
                    conflicts.append({"path": rel.as_posix(), "reason": "unsupported special file"})
                    continue
                entries.append(entry)
                if entry["type"] == "directory":
                    visit(path)
            except (OSError, TransferError) as error:
                conflicts.append({"path": rel.as_posix(), "reason": str(error)})

    visit(root)
    entry_paths = {entry["path"]: entry for entry in entries}
    for repo in original:
        common = entry_paths.get(repo["common"])
        if not common or common["type"] != "directory":
            conflicts.append({"path": repo["path"], "reason": "Original Git metadata was excluded"})
    return {"original_repositories": original, "omitted_worktrees": linked,
            "excluded": excluded, "retained_tracked_generated": retained,
            "conflicts": conflicts, "entries": entries}


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class HashReader:
    def __init__(self, stream):
        self.stream = stream
        self.digest = hashlib.sha256()

    def read(self, size):
        data = self.stream.read(size)
        self.digest.update(data)
        return data


def unchanged(path, entry):
    info = path.lstat()
    return (stat.S_ISREG(info.st_mode) and info.st_size == entry["size"]
            and info.st_mtime_ns == entry["mtime"])


def safe_source(root, entry):
    path = root
    for part in PurePosixPath(entry["path"]).parts[:-1]:
        path = path / part
        if path.is_symlink() or not path.is_dir():
            raise TransferError(f"Source ancestor changed during backup: {entry['path']}")
    return root / entry["path"]


def archive_entries(root, destination, report):
    manifest = {"schema_version": SCHEMA, "source_root": str(root), "created_at": datetime.now(timezone.utc).isoformat(),
                "original_repositories": report["original_repositories"], "omitted_worktrees": report["omitted_worktrees"],
                "excluded": report["excluded"], "entries": []}
    with tarfile.open(destination, "w:gz", format=tarfile.PAX_FORMAT) as archive:
        for entry in report["entries"]:
            path = safe_source(root, entry)
            item = tarfile.TarInfo("workspace/" + entry["path"])
            item.mode = entry["mode"]
            item.mtime = entry["mtime"] // 1_000_000_000
            record = dict(entry)
            if entry["type"] == "directory":
                if not path.is_dir() or path.is_symlink():
                    raise TransferError(f"Directory changed during backup: {entry['path']}")
                item.type = tarfile.DIRTYPE
                archive.addfile(item)
            elif entry["type"] == "link":
                if not path.is_symlink() or link_info(root, path) != entry["target"]:
                    raise TransferError(f"Symlink changed during backup: {entry['path']}")
                item.type, item.linkname = tarfile.SYMTYPE, entry["target"]
                archive.addfile(item)
            else:
                if not unchanged(path, entry):
                    raise TransferError(f"File changed during backup: {entry['path']}")
                item.size = entry["size"]
                with path.open("rb") as stream:
                    reader = HashReader(stream)
                    archive.addfile(item, reader)
                if not unchanged(path, entry):
                    raise TransferError(f"File changed during backup: {entry['path']}")
                record["sha256"] = reader.digest.hexdigest()
            manifest["entries"].append(record)
        data = (json.dumps(manifest, indent=2) + "\n").encode()
        item = tarfile.TarInfo("manifest.json")
        item.size, item.mode = len(data), 0o600
        archive.addfile(item, io.BytesIO(data))


def backup(args, root):
    if args.archive.expanduser().is_symlink():
        raise TransferError("Archive destination is a symlink")
    archive = args.archive.expanduser().resolve()
    checksum = archive.with_name(archive.name + ".sha256")
    if archive.is_relative_to(root) or checksum.is_relative_to(root):
        raise TransferError("Place the private archive outside the selected workspace")
    if archive.exists() or checksum.exists() or checksum.is_symlink():
        raise TransferError("Archive or checksum already exists")
    report = survey(root, args.exclude, args.omit_worktree)
    result = {key: value for key, value in report.items() if key != "entries"}
    result.update({"operation": "backup", "archive": str(archive),
                   "file_count": sum(entry["type"] == "file" for entry in report["entries"]),
                   "bytes": sum(entry.get("size", 0) for entry in report["entries"])})
    if report["conflicts"] or not args.apply:
        return result, int(bool(report["conflicts"]))
    archive.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=archive.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        archive_entries(root, temporary, report)
        verified = survey(root, args.exclude, args.omit_worktree)
        if verified["conflicts"] or verified["entries"] != report["entries"] or verified["original_repositories"] != report["original_repositories"]:
            raise TransferError("Workspace changed during backup; rerun after active work stops")
        digest = sha256_file(temporary)
        if archive.exists() or checksum.exists():
            raise TransferError("Archive destination changed during backup")
        if os.name == "nt":
            os.rename(temporary, archive)
        else:
            os.link(temporary, archive)
        try:
            with checksum.open("x", encoding="utf-8") as stream:
                stream.write(f"{digest}  {archive.name}\n")
        except OSError:
            if archive.is_file() and not archive.is_symlink() and sha256_file(archive) == digest:
                archive.unlink()
            raise
    finally:
        if temporary.exists():
            temporary.unlink()
    result["status"] = "created"
    result["sha256"] = digest
    return result, 0


def validate_link(path, target):
    if not isinstance(target, str) or "\\" in target or PurePosixPath(target).is_absolute() or PureWindowsPath(target).drive:
        raise TransferError("Unsupported archive symlink target")
    parts = list(path.parent.parts)
    for part in PurePosixPath(target).parts:
        if part == "..":
            if not parts:
                raise TransferError("Archive symlink escapes workspace")
            parts.pop()
        else:
            relative(part)
            parts.append(part)


def read_manifest(archive):
    members = archive.getmembers()
    by_name = {member.name: member for member in members}
    if len(by_name) != len(members) or "manifest.json" not in by_name or not by_name["manifest.json"].isfile():
        raise TransferError("Archive manifest or member identity invalid")
    with archive.extractfile(by_name["manifest.json"]) as stream:
        manifest = json.load(stream)
    if manifest.get("schema_version") != SCHEMA:
        raise TransferError("Unsupported archive schema")
    if not isinstance(manifest.get("source_root"), str) or not manifest["source_root"]:
        raise TransferError("Invalid source workspace metadata")
    entries = {}
    for entry in manifest["entries"]:
        path = relative(entry["path"])
        if path.as_posix() != entry["path"] or path in entries:
            raise TransferError("Duplicate or noncanonical archive path")
        member = by_name.get("workspace/" + entry["path"])
        if not member or entry["type"] not in ("file", "directory", "link"):
            raise TransferError("Archive entry missing or unsupported")
        if not isinstance(entry["mode"], int) or not 0 <= entry["mode"] <= 0o777:
            raise TransferError("Invalid archive file permissions")
        if entry["type"] == "file" and (not isinstance(entry.get("size"), int) or entry["size"] < 0
                or not re.fullmatch(r"[0-9a-f]{64}", entry.get("sha256", ""))):
            raise TransferError("Invalid archive file identity")
        if entry["type"] == "file" and (not member.isfile() or member.size != entry["size"]):
            raise TransferError("Archive file type or size mismatch")
        if entry["type"] == "directory" and not member.isdir():
            raise TransferError("Archive directory type mismatch")
        if entry["type"] == "link":
            if not member.issym() or member.linkname != entry["target"]:
                raise TransferError("Archive symlink mismatch")
            validate_link(path, entry["target"])
        entries[path] = entry
    if set(by_name) != {"manifest.json", *("workspace/" + path.as_posix() for path in entries)}:
        raise TransferError("Unexpected archive member")
    for path in entries:
        for parent in path.parents:
            if parent.parts and (parent not in entries or entries[parent]["type"] != "directory"):
                raise TransferError("Archive path lacks a real directory ancestor")
    for repo in manifest["original_repositories"]:
        if repo["path"] != ".":
            root_path = relative(repo["path"])
            if root_path not in entries or entries[root_path]["type"] != "directory":
                raise TransferError("Invalid original repository identity in manifest")
        common_path = relative(repo["common"])
        if common_path not in entries or entries[common_path]["type"] != "directory":
            raise TransferError("Invalid original Git metadata in manifest")
    return manifest, entries, by_name


def extract(archive, entries, members, root):
    for path, entry in entries.items():
        if entry["type"] == "directory":
            (root / path.as_posix()).mkdir(parents=True, exist_ok=True)
    for path, entry in entries.items():
        if entry["type"] != "file":
            continue
        target = root / path.as_posix()
        digest = hashlib.sha256()
        with archive.extractfile(members["workspace/" + path.as_posix()]) as source, target.open("xb") as stream:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
                stream.write(chunk)
        if digest.hexdigest() != entry["sha256"]:
            raise TransferError(f"Restored file checksum mismatch: {entry['path']}")
        if os.name != "nt":
            target.chmod(entry["mode"])
    for path, entry in entries.items():
        if entry["type"] == "link":
            target = root / path.as_posix()
            resolved = (target.parent / entry["target"]).resolve()
            if not resolved.is_relative_to(root):
                raise TransferError("Archive symlink chain escapes workspace")
            target.symlink_to(Path(entry["target"]), target_is_directory=resolved.is_dir())
    for path, entry in entries.items():
        if entry["type"] == "link" and not (root / path.as_posix()).resolve().is_relative_to(root):
            raise TransferError("Restored symlink chain escapes workspace")
    if os.name != "nt":
        for path, entry in reversed(list(entries.items())):
            if entry["type"] == "directory":
                (root / path.as_posix()).chmod(entry["mode"])


def relocation_report(root, source, entries):
    variants = {source, source.replace("\\", "/"), json.dumps(source)[1:-1]}
    markers = {value.encode() for value in variants}
    affected = []
    workspace_roots = {root}
    for path in entries:
        if path.parts[-3:] == ("bin", "workspace-standard", "state.json"):
            workspace_roots.add((root / path.as_posix()).parents[2])
    candidates = []
    for base in workspace_roots:
        candidates.extend(base / path for path in CONFIGS)
        candidates.extend((base / "docs/tasks").glob("*/*/state.md"))
    for path in sorted(set(candidates)):
        if path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root):
            if any(marker in path.read_bytes() for marker in markers):
                affected.append(path.relative_to(root).as_posix())
    return affected

def restore(args):
    archive_path = args.archive.expanduser().resolve()
    checksum = archive_path.with_name(archive_path.name + ".sha256")
    destination = args.destination.expanduser().resolve()
    if destination.exists() or args.destination.expanduser().is_symlink():
        raise TransferError("Restore destination already exists")
    if not archive_path.is_file() or not checksum.is_file():
        raise TransferError("Archive and its SHA-256 sidecar are required")
    expected = checksum.read_text().split()[0]
    if sha256_file(archive_path) != expected:
        raise TransferError("Archive SHA-256 verification failed")
    with tarfile.open(archive_path, "r:gz") as archive:
        manifest, entries, members = read_manifest(archive)
        result = {"operation": "restore", "destination": str(destination), "archive_sha256": expected,
                  "file_count": sum(entry["type"] == "file" for entry in entries.values()),
                  "original_repositories": manifest["original_repositories"],
                  "omitted_worktrees": manifest["omitted_worktrees"]}
        if not args.apply:
            return result, 0
        destination.parent.mkdir(parents=True, exist_ok=True)
        staging = Path(tempfile.mkdtemp(prefix=".workspace-restore-", dir=destination.parent))
        try:
            extract(archive, entries, members, staging)
            if destination.exists() or destination.is_symlink():
                raise TransferError("Restore destination appeared during extraction")
            os.rename(staging, destination)
        finally:
            if staging.exists():
                shutil.rmtree(staging)
    pending = []
    for repo in manifest["original_repositories"]:
        repo_path = destination / repo["path"]
        marker = repo_path / ".git"
        if marker.is_file() and not marker.is_symlink():
            pointer = marker.read_text(encoding="utf-8", errors="replace").strip()
            if not pointer.startswith("gitdir: ") or not (repo_path / pointer[8:]).resolve().is_relative_to(destination):
                pending.append(repo["path"])
                continue
        top = git(repo_path, "rev-parse", "--show-toplevel", required=False)
        head = git(repo_path, "rev-parse", "--verify", "HEAD", required=False)
        common = git(repo_path, "rev-parse", "--path-format=absolute", "--git-common-dir", required=False)
        gitdir = git(repo_path, "rev-parse", "--absolute-git-dir", required=False)
        expected_common = (destination / repo["common"]).resolve()
        if not top or Path(top).resolve() != repo_path.resolve() or head != repo["head"] or not common or not gitdir or Path(common).resolve() != expected_common or Path(gitdir).resolve() != expected_common:
            pending.append(repo["path"])
    try:
        relocation = relocation_report(destination, manifest["source_root"], entries)
        relocation_status = "review listed native configuration and task paths"
    except OSError:
        relocation = []
        relocation_status = "relocation inspection unavailable; review native configuration and task paths"
    result.update({"status": "restored", "git_reconciliation": pending,
                   "relocation_review": relocation, "relocation_status": relocation_status,
                   "native_verification": "pending", "credential_restore": "separate provider procedure"})
    return result, 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    create = commands.add_parser("backup")
    create.add_argument("--workspace", type=Path, default=WORKSPACE)
    create.add_argument("--archive", type=Path, required=True)
    create.add_argument("--exclude", action="append", default=[], help="Explicit workspace-relative exclusion.")
    create.add_argument("--omit-worktree", action="append", default=[], help="Explicitly acknowledge omission of a dirty/detached linked worktree.")
    recover = commands.add_parser("restore")
    recover.add_argument("--archive", type=Path, required=True)
    recover.add_argument("--destination", type=Path, required=True)
    for command in (create, recover):
        command.add_argument("--apply", action="store_true", help="Apply; default is read-only.")
    args = parser.parse_args()
    try:
        result, status = backup(args, args.workspace.expanduser().resolve()) if args.operation == "backup" else restore(args)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return status
    except (OSError, ValueError, KeyError, TypeError, IndexError, RuntimeError, tarfile.TarError, TransferError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
