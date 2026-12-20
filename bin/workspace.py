#!/usr/bin/env python3
"""Inspect and initialize an AI project workspace using its versioned core template."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from workspace_files import WorkspaceError, digest, existing_path
import migration_engine as journal
import component_catalog as catalog


KIT = Path(__file__).resolve().parents[1]
STATE = Path("bin/workspace-standard/state.json")
BASELINE = Path("bin/workspace-standard/baseline")
MARKER = "# project-workspace private files"
COMPANY_POLICY = Path("docs/runbooks/company-policy.md")
COMPANY_RESOURCES = Path("docs/reference/company-resources.md")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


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
        "path": path.relative_to(root).as_posix(),
        "kind": "original" if Path(git_dir).resolve() == Path(common_dir).resolve() else "worktree",
        "branch": git(path, "symbolic-ref", "--quiet", "--short", "HEAD"),
        "head": git(path, "rev-parse", "--verify", "HEAD"),
    }


def inventory(root, company_scope=False):
    repositories = []
    if root.exists() and not root.is_dir():
        raise WorkspaceError(f"Project root is not a directory: {root}")
    if root.is_dir():
        candidates = [root] if company_scope else [root] + sorted(
            path for path in root.iterdir()
            if not path.name.startswith(".") and path.is_dir() and not path.is_symlink()
            and (path / ".git").exists()
        )
        for path in candidates:
            item = checkout(path, root)
            if item:
                repositories.append(item)
    originals = [item for item in repositories if item["kind"] == "original"]
    has_nested_repositories = any(item["path"] != "." for item in originals)
    has_root_repository = any(item["path"] == "." for item in originals)
    topology = "single-repository" if has_root_repository and not has_nested_repositories else "multi-repository"
    if company_scope:
        topology = "company"
    markers = (
        "AGENTS.md", "CLAUDE.md", ".agents", ".codex", ".claude", ".mcp.json",
        "docs", "bin", str(STATE),
    )
    result = {
        "root": str(root),
        "exists": root.exists(),
        "profile": topology,
        "repositories": repositories,
        "existing_environment": [
            name for name in markers if (root / name).exists() or (root / name).is_symlink()
        ],
        "discovery_scope": "company root and immediate project directories" if company_scope
        else "workspace root and immediate child Git checkouts",
    }
    if company_scope:
        reserved = {"bin", "docs", "tools", "node_modules", "vendor"}
        projects = []
        if root.is_dir():
            for child in sorted(root.iterdir()):
                if (not child.is_dir() or child.is_symlink() or child.name.startswith(".")
                        or child.name in reserved):
                    continue
                try:
                    state = installed(child) or {}
                    projects.append({
                        "path": child.name,
                        "status": state.get("status", "unregistered"),
                        "profile": state.get("profile"),
                    })
                except (WorkspaceError, OSError, ValueError):
                    projects.append({"path": child.name, "status": "metadata requires reconciliation"})
        result["projects"] = projects
    return result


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


def ancestor_workspace(root):
    for ancestor in root.parents:
        marker = ancestor / STATE
        if marker.is_file():
            return ancestor, installed(ancestor)
    return None, None


def company_contract(root, company_root, company_state):
    return {
        "relative_root": Path(os.path.relpath(company_root, root)).as_posix(),
        "id": company_state.get("company_id"),
        "policy_sha256": digest(existing_path(company_root, COMPANY_POLICY).read_bytes()),
        "resources_sha256": digest(existing_path(company_root, COMPANY_RESOURCES).read_bytes()),
    }


def inspect(root, version, company_scope=False):
    state = installed(root)
    if company_scope and state and state.get("profile") != "company":
        raise WorkspaceError("Selected workspace is an installed project, not a company")
    company_scope = company_scope or bool(state and state.get("profile") == "company")
    info = inventory(root, company_scope)
    if state and state.get("profile"):
        info["detected_profile"] = info["profile"]
        info["profile"] = state["profile"]
    info["scope"] = "company" if company_scope else "project"
    info["available_version"] = version
    info["adopted_version"] = state.get("adopted_version") if state else None
    info["target_version"] = state.get("target_version") if state else None
    info["status"] = state.get("status") if state else "unregistered"
    info["acceptance_id"] = state.get("acceptance_id") if state else None
    info["clients"] = state.get("clients", {}) if state else {}
    info["capabilities"] = state.get("capabilities", []) if state else []
    info["components"] = state.get("components", {}) if state else {}
    info["active_transaction"] = journal.active_transaction(root)
    if not company_scope:
        ancestor, ancestor_state = ancestor_workspace(root)
        if ancestor_state and ancestor_state.get("profile") == "company":
            info["company"] = {"root": str(ancestor), "id": ancestor_state.get("company_id")}
        if state and state.get("company"):
            info["company_dependency"] = state["company"]
    return info

def overview(root, version, include_unregistered=False, verify=False):
    if not root.is_dir():
        raise WorkspaceError("Overview requires an existing directory")
    rows = []
    reserved = {"bin", "docs", "tools", "node_modules", "vendor", "dist", "releases"}

    def visit(path, include_candidate):
        if path.resolve() == KIT or path.is_symlink():
            return
        try:
            state = installed(path)
        except (WorkspaceError, OSError, ValueError, TypeError):
            rows.append({"path": path.relative_to(root).as_posix(), "status": "metadata requires reconciliation"})
            return
        if state:
            row = {"path": path.relative_to(root).as_posix(), "scope": state.get("scope") or ("company" if state.get("profile") == "company" else "project"),
                   "profile": state.get("profile"), "status": state.get("status"),
                   "adopted_version": state.get("adopted_version"), "target_version": state.get("target_version"),
                   "available_version": version, "capabilities": state.get("capabilities", []),
                   "clients": state.get("clients", {}),
                   "active_transaction": journal.active_transaction(path)}
            if verify:
                try:
                    row["drift_count"] = len(check(path, version)["drift"])
                except (WorkspaceError, OSError, ValueError, KeyError, TypeError):
                    row["drift_count"] = None
                    row["check_status"] = "unavailable"
            rows.append(row)
            if row["scope"] != "company":
                return
            for child in sorted(path.iterdir()):
                if child.is_dir() and not child.is_symlink() and not child.name.startswith(".") and child.name not in reserved:
                    visit(child, include_unregistered)
        elif include_candidate:
            rows.append({"path": path.relative_to(root).as_posix(), "status": "unregistered candidate"})

    root_state = installed(root)
    if root_state:
        visit(root, False)
    else:
        for child in sorted(root.iterdir()):
            if child.is_dir() and not child.is_symlink() and not child.name.startswith(".") and child.name not in reserved:
                visit(child, include_unregistered)
    return {"directory": str(root), "available_version": version, "workspaces": rows}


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
                if git(root, "check-ignore", "--", private_path) is None:
                    drift.append({"path": relative, "status": "private path not excluded"})
        expected_company = state.get("company")
        if not expected_company and result.get("company"):
            drift.append({"path": "company", "status": "company association not adopted"})
        if expected_company:
            ancestor, ancestor_state = ancestor_workspace(root)
            if not ancestor_state or ancestor_state.get("profile") != "company":
                drift.append({"path": "company", "status": "company workspace unavailable"})
            else:
                try:
                    actual_company = company_contract(root, ancestor, ancestor_state)
                    if actual_company != expected_company:
                        drift.append({"path": "company", "status": "company contract changed; reconcile"})
                except OSError:
                    drift.append({"path": "company", "status": "company resources unavailable"})
    result["project_owned_files"] = state.get("project_owned_files", []) if state else []
    result["drift"] = drift
    return result


def component_bundle(info, selected, excluded=()):
    read = lambda path: existing_path(KIT, path).read_bytes()
    manifests = catalog.load_components(read, catalog.catalog_from(read), selected, info["scope"])
    result = catalog.bundle(manifests)
    conflict = set(result["components"]).intersection(excluded)
    if conflict:
        raise WorkspaceError("Excluded component is a selected dependency: " + ", ".join(sorted(conflict)))
    return result


def render(info, name, purpose, company, selected=None, excluded=()):
    if selected is None:
        selected = read_json(KIT / "profiles" / (info["profile"] + ".json"))["components"]
    component = component_bundle(info, selected, excluded)
    files = {}
    for destination, source in component["sources"].items():
        content = existing_path(KIT, source).read_text(encoding="utf-8")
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
            if company:
                prefix = company["relative_root"]
                content += (
                    "\n## Company scope\n\n"
                    f"Read the [company policy]({prefix}/{COMPANY_POLICY.as_posix()}) and "
                    f"[shared resources]({prefix}/{COMPANY_RESOURCES.as_posix()}) as applicable. "
                    "Use only resources explicitly assigned to this project. Keep task state and "
                    "project configuration local.\n"
                )
        elif source == "components/company/AGENTS.md":
            content = content.replace("[Company name]", name).replace("[Company purpose.]", purpose)
        elif source == "components/company/projects.md":
            for project in info.get("projects", []):
                content += f"| {project['path']} | To verify | To verify | To verify |\n"
        elif source == "templates/inventory.md":
            content = content.replace("- Project and purpose:", f"- Project and purpose: {name} — {purpose}")
            content = content.replace("- Workspace root and Git topology:", f"- Workspace root and Git topology: . ({info['profile']})")
            rows = [
                f"| {item['path']} | To verify | To verify | {item['branch'] or 'To verify'} | To verify | To verify |"
                for item in info["repositories"] if item["kind"] == "original"
            ]
            if company:
                content += f"\n- Associated company: {company['id']} ({company['relative_root']})\n"
            if rows:
                heading = "|---|---|---|---|---|---|"
                content = content.replace(heading, heading + "\n" + "\n".join(rows), 1)
        files[destination] = content.encode("utf-8")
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
    missing = ["/" + item for item in private_paths if git(root, "check-ignore", "--", item) is None]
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


def scaffold(args, root, version):
    company_scope = args.profile == "company"
    info = inspect(root, version, company_scope)
    ancestor, ancestor_state = ancestor_workspace(root)
    company = None
    if ancestor_state:
        if ancestor_state.get("profile") != "company":
            raise WorkspaceError("Selected root is inside an installed project")
        if company_scope:
            raise WorkspaceError("Nested company scope requires an explicit migration design")
        company = company_contract(root, ancestor, ancestor_state)
    if args.profile == "auto" and info["profile"] == "single-repository":
        info["profile"] = "multi-repository"
    if args.profile != "auto":
        if args.profile == "single-repository" and info["profile"] == "multi-repository":
            raise WorkspaceError("Detected multiple repository checkouts; choose multi-repository")
        if args.profile == "single-repository" and not any(item["path"] == "." for item in info["repositories"]):
            raise WorkspaceError("Single-repository profile is reserved for existing root checkouts")
        info["profile"] = args.profile
    profile = read_json(KIT / "profiles" / (info["profile"] + ".json"))
    name = args.name or root.name
    purpose = args.purpose or ("Company purpose and shared ownership remain to be verified." if company_scope else "Project purpose and technology stack remain to be verified.")
    if "\n" in name or "\r" in name or "\n" in purpose or "\r" in purpose:
        raise WorkspaceError("Name and purpose must each be one line")
    excluded = args.without_components
    selected = catalog.choose(profile["components"], additions=args.with_components, exclusions=excluded)
    files, component = render(info, name, purpose, company, selected, excluded)
    profile["components"] = list(component["components"])
    profile["excluded_components"] = excluded
    info["selected_components"] = profile["components"]
    return info, profile, name, purpose, files, component, company


def initial_state(info, profile, name, purpose, component, company, managed, version):
    state = read_json(KIT / "templates/standard-state.json")
    state.update({
        "target_version": version,
        "status": "in_progress",
        "acceptance_id": journal.new_id(),
        "capabilities": profile["components"],
        "clients": {"codex": {"status": "pending"}, "claude": {"status": "pending"}},
        "components": component["components"],
        "excluded_components": profile["excluded_components"],
        "managed_files": managed,
        "private_paths": component["private_paths"],
        "verification": [{"area": "scaffold and baseline", "status": "passed"}],
        "profile": profile["id"],
        "scope": info["scope"],
        "generation_inputs": {"name": name, "purpose": purpose},
    })
    if info["scope"] == "company":
        state["company_id"] = Path(info["root"]).name
    if company:
        state["company"] = company
    return state


def initialize(args, root, version):
    state = installed(root)
    if journal.active_transaction(root):
        raise WorkspaceError("An interrupted migration must be resumed or rolled back first")
    if state:
        if args.with_components or args.without_components:
            raise WorkspaceError("Use upgrade to change the component selection of an installed workspace")
        if args.profile != "auto" and args.profile != state.get("profile"):
            raise WorkspaceError("An installed workspace must be migrated explicitly before changing its profile")
        result = check(root, version)
        result["action"] = "already initialized; inspect drift and complete pending verification"
        return result, 1 if result["drift"] else 0
    info, profile, name, purpose, files, component, company = scaffold(args, root, version)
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
            "path": relative.as_posix(),
            "ownership": "generated",
            "component": component["owners"][relative],
            "baseline_sha256": digest(data),
            "baseline_path": baseline_relative.as_posix(),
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
            if git(root, "check-ignore", "--", private_path) is None:
                raise WorkspaceError(f"Private path is not excluded: {private_path}")
    state = initial_state(info, profile, name, purpose, component, company, managed, version)
    create_file(existing_path(root, STATE), (json.dumps(state, indent=2) + "\n").encode())
    info["target_version"] = version
    info["status"] = state["status"]
    info["acceptance_id"] = state["acceptance_id"]
    return info, 0


def parser():
    command = argparse.ArgumentParser(description=__doc__)
    command.add_argument("--version", action="version", version=(KIT / "VERSION").read_text().strip())
    subcommands = command.add_subparsers(dest="operation", required=True)
    for operation in ("inspect", "overview", "check", "init", "adopt", "upgrade", "resume", "rollback", "finalize"):
        sub = subcommands.add_parser(operation)
        sub.add_argument("project", type=Path)
        if operation == "overview":
            sub.add_argument("--include-unregistered", action="store_true")
            sub.add_argument("--check", action="store_true", help="Inspect installed managed-file drift.")
        if operation == "inspect":
            sub.add_argument("--scope", choices=("project", "company"), default="project")
        if operation in ("init", "adopt"):
            sub.add_argument("--profile", choices=("auto", "single-repository", "multi-repository", "company"), default="auto")
            sub.add_argument("--name")
            sub.add_argument("--purpose")
        if operation in ("init", "adopt", "upgrade"):
            sub.add_argument("--with", dest="with_components", action="append", default=[], help="Select an optional compatible component.")
            sub.add_argument("--without", dest="without_components", action="append", default=[], help="Omit a not-yet-installed profile default.")
        if operation in ("init", "adopt", "upgrade", "resume", "rollback", "finalize"):
            sub.add_argument("--apply", action="store_true", help="Apply the planned operation; default is read-only.")
        if operation == "upgrade":
            sub.add_argument("--to", help="Target release; defaults to the currently checked-out kit release.")
            sub.add_argument("--accept-company", action="store_true", help="Explicitly reconcile the current company contract.")
        if operation == "rollback":
            sub.add_argument("--transaction", help="Retained transaction ID; defaults to the active transaction.")
        if operation == "finalize":
            sub.add_argument("--evidence", required=True, help="Path relative to project root to the verified acceptance JSON.")
            sub.add_argument("--client", dest="clients", choices=("codex", "claude"), action="append",
                             help="Accept the selected client (repeatable); default requires both clients.")
    return command


def main():
    args = parser().parse_args()
    try:
        root = args.project.expanduser().resolve()
        if args.operation != "overview" and (root == KIT or KIT in root.parents or root in KIT.parents):
            raise WorkspaceError("Select a destination separate from the initialization kit")
        version = (KIT / "VERSION").read_text().strip()
        if args.operation == "init":
            result, status = initialize(args, root, version)
        elif args.operation == "check":
            result = check(root, version)
            status = 1 if result["drift"] else 0
        elif args.operation == "inspect":
            result, status = inspect(root, version, args.scope == "company"), 0
        elif args.operation == "overview":
            result, status = overview(root, version, args.include_unregistered, args.check), 0
        else:
            import workspace_migrations
            result, status = workspace_migrations.run(args, root, version)
        print(json.dumps(result, indent=2))
        return status
    except (WorkspaceError, OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
