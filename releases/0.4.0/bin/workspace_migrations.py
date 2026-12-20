"""Plan, apply and verify workspace adoption and version transitions."""

from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess

import migration_engine as journal
import workspace as ws
from workspace_files import WorkspaceError, digest, existing_path, file_content


def add_change(changes, root, relative, after, mode=0o644):
    entry = journal.change(root, relative, after, mode)
    if entry:
        changes.append(entry)


def managed_entry(relative, component, new_baseline):
    return {
        "path": str(relative),
        "ownership": "generated",
        "component": component["id"],
        "baseline_sha256": digest(new_baseline),
        "baseline_path": str(ws.BASELINE / relative),
    }


def add_privacy_change(changes, root, info, private_paths):
    excluded = ws.privacy_plan(root, info, private_paths)
    if excluded:
        path, before, after = excluded
        if (file_content(path) or b"") != before:
            raise WorkspaceError("Git exclusion changed during planning")
        add_change(changes, root, path.relative_to(root), after)


def result_plan(operation, changes, owned, conflicts, state):
    return {
        "operation": operation,
        "target_version": state["target_version"],
        "profile": state["profile"],
        "scope": state["scope"],
        "changes": [entry.summary() for entry in changes],
        "project_owned_files": owned,
        "conflicts": conflicts,
        "pending_verification": ["Codex", "Claude Code", "project scope and local changes"],
    }


def pending_state(state, migration_ids, source, version, identifier):
    previous = state.get("active_migration") or {}
    combined = list(dict.fromkeys(previous.get("migration_ids", []) + migration_ids))
    step_definitions = ws.read_json(ws.KIT / "migrations/registry.json").get("steps", {})
    steps = {item["id"]: item for item in previous.get("steps", [])}
    for migration_id in combined:
        if migration_id not in steps:
            definition = step_definitions.get(migration_id, {"source": source, "target": version})
            steps[migration_id] = {"id": migration_id, **definition}
    state.update({
        "status": "in_progress",
        "target_version": version,
        "active_migration": {
            "migration_ids": combined,
            "steps": list(steps.values()),
            "source": previous.get("source", source),
            "target": version,
            "transaction_id": identifier,
            "status": "verification_pending",
        },
        "last_transaction": identifier,
        "verification": [{"area": "migration file plan", "status": "applied_pending_native_checks"}],
    })
    for client in ("codex", "claude"):
        entry = state.setdefault("clients", {}).setdefault(client, {})
        entry["status"] = "pending"


def finish_plan(args, root, changes, result, state, identifier, expected_state):
    if result["conflicts"]:
        return result, 1
    if file_content(existing_path(root, ws.STATE)) != expected_state:
        raise WorkspaceError("Installed state changed during migration planning")
    add_change(changes, root, ws.STATE, journal.json_bytes(state), 0o600)
    result["changes"] = [entry.summary() for entry in changes]
    if not args.apply:
        return result, 0
    with journal.lock(root):
        journal.prepare(root, changes, identifier, args.operation)
        execution, status = journal.execute(root, identifier, apply=True)
    result["transaction_id"] = identifier
    result["status"] = execution.get("status", "in_progress")
    result["verification_status"] = state["status"]
    return result, status


def adopt(args, root, version):
    if not root.is_dir():
        raise WorkspaceError("Adopt requires an existing workspace; use init for a new one")
    if ws.installed(root):
        raise WorkspaceError("Workspace is already registered; use upgrade or check")
    info, profile, name, purpose, files, component, company = ws.scaffold(args, root, version)
    changes, managed, owned, conflicts = [], [], [], []
    add_privacy_change(changes, root, info, component["private_paths"])
    for relative, content in files.items():
        parent = ws.existing_path(root, relative.parent) if relative.parent.parts else root
        current = parent / relative.name
        if current.is_symlink() or (current.exists() and not current.is_file()):
            owned.append({"path": str(relative), "reason": "existing project-owned path; review manually"})
            continue
        existing = file_content(current)
        if existing is not None and existing != content:
            owned.append({"path": str(relative), "reason": "preserved existing project content"})
            continue
        baseline = ws.BASELINE / relative
        old_baseline = file_content(existing_path(root, baseline))
        if old_baseline is not None and old_baseline != content:
            conflicts.append({"path": str(baseline), "reason": "unregistered baseline differs"})
            continue
        add_change(changes, root, relative, content)
        add_change(changes, root, baseline, content, 0o600)
        managed.append(managed_entry(relative, component, content))
    state = ws.initial_state(info, profile, name, purpose, component, company, managed, version)
    state["project_owned_files"] = owned
    identifier = journal.new_id()
    pending_state(state, [f"adopt-{version}"], "unregistered", version, identifier)
    result = result_plan("adopt", changes, owned, conflicts, state)
    return finish_plan(args, root, changes, result, state, identifier, None)


def release_file(version, relative, current_version):
    if version == current_version:
        return (ws.KIT / relative).read_bytes()
    result = subprocess.run(
        ["git", "-C", str(ws.KIT), "show", f"v{version}:{relative}"],
        capture_output=True, check=False,
    )
    if result.returncode:
        raise WorkspaceError(f"Release v{version} source unavailable: {relative}")
    return result.stdout


def transition(source, target):
    if source == target:
        return []
    registry = ws.read_json(ws.KIT / "migrations/registry.json")
    for item in registry["automated_paths"]:
        if item["source"] == source and item["target"] == target:
            return item["migration_ids"]
    raise WorkspaceError(f"No automated migration path from {source} to {target}; use the guided migration registry")


def source_paths(component):
    return {Path(path): source for source, paths in component["files"].items() for path in paths}


def update_company(args, root, state):
    previous = state.get("company")
    if not args.accept_company:
        return previous
    parent, company_state = ws.ancestor_workspace(root)
    if state["profile"] == "company" or not company_state or company_state.get("profile") != "company":
        raise WorkspaceError("No associated company ancestor to accept")
    return ws.company_contract(root, parent, company_state)


def company_block(company):
    prefix = company["relative_root"]
    return (
        "\n## Company scope\n\n"
        f"Read the [company policy]({prefix}/{ws.COMPANY_POLICY}) and "
        f"[shared resources]({prefix}/{ws.COMPANY_RESOURCES}) as applicable. "
        "Use only resources explicitly assigned to this project. Keep task state and project configuration local.\n"
    ).encode()


def company_template(relative, base, previous, company):
    if previous == company or not company:
        return base
    prefix = company["relative_root"]
    if relative == Path("AGENTS.md"):
        if previous:
            old = previous["relative_root"]
            return base.replace(f"{old}/{ws.COMPANY_POLICY}".encode(), f"{prefix}/{ws.COMPANY_POLICY}".encode()).replace(
                f"{old}/{ws.COMPANY_RESOURCES}".encode(), f"{prefix}/{ws.COMPANY_RESOURCES}".encode()
            )
        return base + company_block(company)
    if relative == Path("docs/reference/workspace.md"):
        if previous:
            old = f"Associated company: {previous['id']} ({previous['relative_root']})".encode()
            new = f"Associated company: {company['id']} ({prefix})".encode()
            return base.replace(old, new)
        return base + f"\n- Associated company: {company['id']} ({prefix})\n".encode()
    return base


def upgraded_baseline(relative, old_baseline, old_sources, new_sources, source, version, previous, company):
    old_source = old_sources.get(relative)
    new_source = new_sources[relative]
    if old_source is None:
        return None
    old_content = release_file(source, old_source, version)
    new_content = release_file(version, new_source, version)
    if relative == Path("AGENTS.md") and previous:
        suffix = company_block(previous)
        if old_baseline.endswith(suffix):
            rendered_root = old_baseline[:-len(suffix)]
            baseline = journal.merge_text(rendered_root, old_content, new_content)
            return baseline + company_block(company or previous) if baseline is not None else None
    baseline = journal.merge_text(old_baseline, old_content, new_content)
    if baseline is None:
        return None
    return company_template(relative, baseline, previous, company)


def upgrade(args, root, version):
    expected_state = file_content(existing_path(root, ws.STATE))
    state = ws.installed(root)
    if not state:
        raise WorkspaceError("Workspace is unregistered; use adopt")
    target = args.to or version
    if target != version:
        raise WorkspaceError("Run upgrade from the checkout of the requested target release")
    source = state.get("target_version") or state.get("adopted_version")
    if not source:
        raise WorkspaceError("Installed release is unknown; reconcile metadata before upgrade")
    migration_ids = transition(source, version)
    previous_company = state.get("company")
    company = update_company(args, root, state)
    if source == version and company == previous_company:
        result = ws.check(root, version)
        result["operation"] = "already at requested release"
        return result, 1 if result["drift"] else 0
    if source == version:
        migration_ids = ["reconcile-company-contract"]
    info = ws.inspect(root, version)
    info["profile"] = state["profile"]
    component_dir = "company" if state["profile"] == "company" else "core"
    manifest_path = f"components/{component_dir}/manifest.json"
    old_component = json.loads(release_file(source, manifest_path, version))
    inputs = state.get("generation_inputs", {})
    files, component = ws.render(info, inputs.get("name", root.name), inputs.get("purpose", "Project purpose remains to be verified."), company)
    if set(state.get("capabilities", [])) != {old_component["id"]}:
        raise WorkspaceError("Additional installed capabilities require their own migration contracts")
    old_sources, new_sources = source_paths(old_component), source_paths(component)
    changes, conflicts, managed = [], [], []
    owned = {Path(item["path"]): item for item in state.get("project_owned_files", [])}
    prior_managed = {Path(entry["path"]): entry for entry in state["managed_files"]}
    add_privacy_change(changes, root, info, component["private_paths"])
    for relative, proposed in files.items():
        prior = prior_managed.get(relative)
        if relative in owned:
            continue
        if not prior:
            path = existing_path(root, relative.parent) / relative.name if relative.parent.parts else root / relative
            if path.is_symlink() or (path.exists() and not path.is_file()):
                owned[relative] = {"path": str(relative), "reason": "preserved preexisting path"}
                continue
            local = file_content(path)
            if local is not None and local != proposed:
                owned[relative] = {"path": str(relative), "reason": "preserved preexisting content"}
                continue
            baseline = ws.BASELINE / relative
            old_baseline = file_content(existing_path(root, baseline))
            if old_baseline is not None and old_baseline != proposed:
                conflicts.append({"path": str(baseline), "reason": "unregistered baseline differs"})
                continue
            new_baseline, merged = proposed, proposed
        else:
            baseline = Path(prior["baseline_path"])
            old_baseline = file_content(existing_path(root, baseline))
            local = file_content(existing_path(root, relative))
            if old_baseline is None or digest(old_baseline) != prior["baseline_sha256"]:
                conflicts.append({"path": str(relative), "reason": "installed baseline missing or changed"})
                continue
            if local is None:
                conflicts.append({"path": str(relative), "reason": "managed file locally removed"})
                continue
            if baseline != ws.BASELINE / relative:
                conflicts.append({"path": str(relative), "reason": "unsupported installed baseline location"})
                continue
            new_baseline = upgraded_baseline(relative, old_baseline, old_sources, new_sources,
                                             source, version, previous_company, company)
            if new_baseline is None:
                conflicts.append({"path": str(relative), "reason": "template change overlaps generation inputs; reconcile"})
                continue
            merged = journal.merge_text(local, old_baseline, new_baseline)
            if merged is None:
                conflicts.append({"path": str(relative), "reason": "local and release changes overlap"})
                continue
        add_change(changes, root, relative, merged)
        add_change(changes, root, baseline, new_baseline, 0o600)
        managed.append(managed_entry(relative, component, new_baseline))
    for relative in prior_managed.keys() - files.keys():
        owned[relative] = {"path": str(relative), "reason": "retired template or unrecognized managed path; preserved"}
    owned_list = list(owned.values())
    identifier = journal.new_id()
    state.update({
        "managed_files": managed,
        "project_owned_files": owned_list,
        "private_paths": list(dict.fromkeys(state.get("private_paths", []) + component["private_paths"])),
        "components": {component["id"]: {"version": component["version"], "status": "installed"}},
        "company": company,
        "scope": info["scope"],
    })
    pending_state(state, migration_ids, source, version, identifier)
    result = result_plan("upgrade", changes, owned_list, conflicts, state)
    result["source_version"] = source
    result["migration_ids"] = migration_ids
    return finish_plan(args, root, changes, result, state, identifier, expected_state)


def finalize(args, root, version):
    expected_state = file_content(existing_path(root, ws.STATE))
    state = ws.installed(root)
    if not state or state.get("target_version") != version or state.get("status") != "in_progress":
        raise WorkspaceError("No pending installed target for this release")
    evidence_path = existing_path(root, args.evidence)
    evidence_data = file_content(evidence_path)
    if evidence_data is None:
        raise WorkspaceError("Acceptance evidence is missing")
    evidence = json.loads(evidence_data)
    for area in ("codex", "claude", "project"):
        item = evidence.get(area, {})
        if item.get("status") != "passed" or not isinstance(item.get("evidence"), str) or not item["evidence"].strip():
            raise WorkspaceError(f"Missing passing acceptance evidence: {area}")
    report = ws.check(root, version)
    blockers = [item for item in report["drift"] if item["status"] != "locally modified"]
    reviewed = set(evidence.get("reviewed_paths", []))
    required = {item["path"] for item in state.get("project_owned_files", [])}
    required.update(item["path"] for item in report["drift"] if item["status"] == "locally modified")
    if required - reviewed:
        blockers.append({"status": "local/project-owned paths require review", "paths": sorted(required - reviewed)})
    result = {"operation": "finalize", "target_version": version, "blockers": blockers}
    if blockers or not args.apply:
        return result, 1 if blockers else 0
    active = state.get("active_migration") or {}
    timestamp = datetime.now(timezone.utc).isoformat()
    for step in active.get("steps", []):
        state.setdefault("completed_migrations", []).append({
            **step, "applied_via_target": version, "completed_at": timestamp,
            "evidence_path": args.evidence,
        })
    state.update({
        "adopted_version": version, "status": "ready", "active_migration": None,
        "verification": [{"area": "acceptance", "status": "passed", "path": args.evidence,
                          "sha256": digest(evidence_data)}],
    })
    for client in ("codex", "claude"):
        state["clients"][client]["status"] = "passed"
    with journal.lock(root):
        if journal.active_transaction(root):
            raise WorkspaceError("An interrupted migration is still active")
        if file_content(existing_path(root, ws.STATE)) != expected_state:
            raise WorkspaceError("Installed state changed during verification")
        entry = journal.change(root, ws.STATE, journal.json_bytes(state), 0o600)
        if entry:
            journal.apply_change(root, entry)
    result["status"] = "ready"
    return result, 0


def run(args, root, version):
    active = journal.active_transaction(root)
    if args.operation in ("resume", "rollback"):
        identifier = getattr(args, "transaction", None) or active
        if not identifier:
            raise WorkspaceError("No selected or active migration transaction")
        if active and active != identifier:
            raise WorkspaceError("A different migration transaction is active")
        record = journal.active_record(root)
        reverse = args.operation == "rollback" or bool(record and record.get("direction") == "rollback")
        if not args.apply:
            return journal.execute(root, identifier, reverse=reverse)
        with journal.lock(root):
            current = journal.active_record(root)
            if current != record:
                raise WorkspaceError("Migration transaction changed before apply")
            return journal.execute(root, identifier, reverse=reverse, apply=True)
    if active:
        raise WorkspaceError("An interrupted migration must be resumed or rolled back first")
    return {"adopt": adopt, "upgrade": upgrade, "finalize": finalize}[args.operation](args, root, version)
