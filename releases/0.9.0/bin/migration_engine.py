"""Recoverable local file migrations with fingerprinted before/after images."""

from contextlib import contextmanager
from dataclasses import dataclass
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import uuid
from typing import Optional

if os.name == "nt":
    import msvcrt
else:
    import fcntl

from workspace_files import WorkspaceError, digest, existing_path, file_content

CONTROL = Path("bin/workspace-standard")
ACTIVE = CONTROL / "active.json"
TRANSACTIONS = CONTROL / "transactions"
GIT_CONTROL = Path(".git/workspace-standard-migrations")
UNSPECIFIED = object()


@dataclass
class Change:
    path: Path
    before: Optional[bytes]
    after: Optional[bytes]
    mode: int = 0o644

    def summary(self):
        return {
            "path": self.path.as_posix(),
            "action": "create" if self.before is None else "remove" if self.after is None else "update",
            "before_sha256": fingerprint(self.before),
            "after_sha256": fingerprint(self.after),
        }


def fingerprint(data):
    return digest(data) if data is not None else None


def change(root, relative, after, mode=0o644):
    path = existing_path(root, relative)
    before = file_content(path)
    if before == after:
        return None
    return Change(Path(relative), before, after, stat.S_IMODE(path.stat().st_mode) & 0o777 if before is not None else mode)


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def merge_text(local, base, incoming):
    if local == base:
        return incoming
    if incoming == base or local == incoming:
        return local
    # Windows editors can convert every line to CRLF while editing only one line.
    # Merge consistent line endings, then restore the local file's convention.
    crlf = b"\r\n" in local and b"\n" not in local.replace(b"\r\n", b"")
    if crlf:
        local, base, incoming = (data.replace(b"\r\n", b"\n") for data in (local, base, incoming))
    with tempfile.TemporaryDirectory(prefix="workspace-merge-") as directory:
        paths = [Path(directory) / name for name in ("local", "base", "incoming")]
        for path, data in zip(paths, (local, base, incoming)):
            path.write_bytes(data)
        result = subprocess.run(
            ["git", "merge-file", "--stdout", *map(str, paths)], capture_output=True, check=False
        )
    if result.returncode != 0:
        return None
    return result.stdout.replace(b"\n", b"\r\n") if crlf else result.stdout


def preferred_control(root):
    git_dir = root / ".git"
    return GIT_CONTROL if git_dir.is_dir() and not git_dir.is_symlink() else CONTROL


def active_path(root):
    candidates = [existing_path(root, CONTROL / "active.json")]
    if (root / ".git").is_dir() and not (root / ".git").is_symlink():
        candidates.append(existing_path(root, GIT_CONTROL / "active.json"))
    present = [path for path in candidates if path.exists()]
    if len(present) > 1:
        raise WorkspaceError("Multiple active migration records require reconciliation")
    return present[0] if present else existing_path(root, preferred_control(root) / "active.json")


@contextmanager
def lock(root):
    path = active_path(root).parent / "migration.lock"
    path = existing_path(root, path.relative_to(root))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab") as stream:
        try:
            if os.name == "nt":
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise WorkspaceError("Another migration operation is active for this workspace") from error
        try:
            yield
        finally:
            if os.name == "nt":
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def active_record(root):
    path = active_path(root)
    if not path.exists():
        return None
    value = json.loads(path.read_text())
    valid_id(value["transaction_id"])
    if value.get("direction", "forward") not in ("forward", "rollback"):
        raise WorkspaceError("Invalid migration direction")
    return value


def active_transaction(root):
    record = active_record(root)
    return record["transaction_id"] if record else None


def valid_id(value):
    if not isinstance(value, str) or len(value) != 32 or any(char not in "0123456789abcdef" for char in value):
        raise WorkspaceError("Invalid migration transaction ID")
    return value


def transaction_path(root, identifier):
    identifier = valid_id(identifier)
    candidates = [existing_path(root, TRANSACTIONS / identifier)]
    if (root / ".git").is_dir() and not (root / ".git").is_symlink():
        candidates.append(existing_path(root, GIT_CONTROL / "transactions" / identifier))
    present = [path for path in candidates if path.exists()]
    if len(present) > 1:
        raise WorkspaceError("Duplicate transaction directories require reconciliation")
    return present[0] if present else existing_path(root, preferred_control(root) / "transactions" / identifier)


def atomic_write(path, data, mode, expected=UNSPECIFIED):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        temporary.chmod(mode)
        if path.is_symlink() or (expected is not UNSPECIFIED and file_content(path) != expected):
            raise WorkspaceError(f"File changed during migration: {path}")
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def create_exclusive(path, data, mode):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        temporary.chmod(mode)
        if os.name == "nt":
            os.rename(temporary, path)
        else:
            os.link(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def prepare(root, changes, identifier, kind):
    """Persist immutable before/after images before any selected file mutation."""
    if active_transaction(root):
        raise WorkspaceError("An interrupted migration must be resumed or rolled back first")
    paths = [entry.path for entry in changes]
    if len(set(paths)) != len(paths):
        raise WorkspaceError("Duplicate migration path")
    for entry in changes:
        if file_content(existing_path(root, entry.path)) != entry.before:
            raise WorkspaceError(f"File changed before migration: {entry.path}")
    directory = transaction_path(root, identifier)
    directory.mkdir(parents=True, mode=0o700)
    records = []
    for index, entry in enumerate(changes):
        record = entry.summary()
        record["mode"] = entry.mode
        for label, data in (("before", entry.before), ("after", entry.after)):
            if data is not None:
                image = f"{index:04d}.{label}"
                create_exclusive(directory / image, data, 0o600)
                record[label] = image
        records.append(record)
    create_exclusive(directory / "plan.json", json_bytes({
        "id": identifier, "kind": kind, "changes": records,
    }), 0o600)
    create_exclusive(active_path(root), json_bytes({"transaction_id": identifier, "direction": "forward"}), 0o600)


def load_transaction(root, identifier):
    directory = transaction_path(root, identifier)
    plan = json.loads(existing_path(directory, "plan.json").read_text())
    if plan["id"] != identifier:
        raise WorkspaceError("Migration journal identity mismatch")
    changes = []
    for index, record in enumerate(plan["changes"]):
        images = []
        for label in ("before", "after"):
            image = record.get(label)
            if image is not None and image != f"{index:04d}.{label}":
                raise WorkspaceError("Invalid migration image path")
            data = file_content(existing_path(directory, image)) if image else None
            if fingerprint(data) != record[f"{label}_sha256"]:
                raise WorkspaceError("Migration image is missing or changed")
            images.append(data)
        relative = Path(record["path"])
        existing_path(root, relative)
        mode = record["mode"]
        if not isinstance(mode, int) or not 0 <= mode <= 0o777:
            raise WorkspaceError("Invalid recorded migration file mode")
        changes.append(Change(relative, *images, mode))
    if len({entry.path for entry in changes}) != len(changes):
        raise WorkspaceError("Duplicate migration journal path")
    return directory, plan, changes


def transaction_status(root, changes):
    results = []
    for entry in changes:
        content = file_content(existing_path(root, entry.path))
        status = "before" if content == entry.before else "after" if content == entry.after else "conflict"
        results.append({"path": entry.path.as_posix(), "status": status})
    return results


def apply_change(root, entry, *, reverse=False):
    source, target = (entry.after, entry.before) if reverse else (entry.before, entry.after)
    path = existing_path(root, entry.path)
    current = file_content(path)
    if current == target:
        return
    if current != source:
        raise WorkspaceError(f"File changed after migration plan: {entry.path}")
    if target is None:
        path.unlink()
    elif current is None:
        create_exclusive(path, target, entry.mode)
    else:
        atomic_write(path, target, entry.mode, expected=source)
    if file_content(path) != target:
        raise WorkspaceError(f"Mutation verification failed: {entry.path}")


def execute(root, identifier, *, reverse=False, apply=False):
    directory, plan, changes = load_transaction(root, identifier)
    statuses = transaction_status(root, changes)
    conflicts = [item for item in statuses if item["status"] == "conflict"]
    result = {
        "transaction_id": identifier, "operation": "rollback" if reverse else "resume",
        "kind": plan["kind"], "paths": statuses, "conflicts": conflicts,
    }
    if conflicts or not apply:
        return result, 1 if conflicts else 0
    active = active_transaction(root)
    if active and active != identifier:
        raise WorkspaceError("A different migration transaction is active")
    pointer = json_bytes({"transaction_id": identifier, "direction": "rollback" if reverse else "forward"})
    if active:
        atomic_write(active_path(root), pointer, 0o600)
    else:
        create_exclusive(active_path(root), pointer, 0o600)
    for entry in reversed(changes) if reverse else changes:
        apply_change(root, entry, reverse=reverse)
    atomic_write(directory / "result.json", json_bytes({
        "status": "rolled_back" if reverse else "applied",
    }), 0o600)
    active = active_transaction(root)
    if active == identifier:
        active_path(root).unlink()
    result["status"] = "rolled_back" if reverse else "applied"
    return result, 0


def new_id():
    return uuid.uuid4().hex
