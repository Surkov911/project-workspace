"""Safe relative file operations shared by scaffold and migration commands."""

from pathlib import Path
import hashlib


class WorkspaceError(Exception):
    pass


def digest(data):
    return hashlib.sha256(data).hexdigest()


def existing_path(root, relative):
    relative = Path(relative)
    if relative.is_absolute() or not relative.parts or ".." in relative.parts:
        raise WorkspaceError(f"Invalid workspace-relative path: {relative}")
    current = root
    for index, part in enumerate(relative.parts):
        current = current / part
        if current.is_symlink():
            raise WorkspaceError(f"Symlink requires reconciliation: {current}")
        if index < len(relative.parts) - 1 and current.exists() and not current.is_dir():
            raise WorkspaceError(f"Expected directory: {current}")
    return current


def file_content(path):
    if not path.exists():
        return None
    if not path.is_file():
        raise WorkspaceError(f"Expected regular file: {path}")
    return path.read_bytes()
