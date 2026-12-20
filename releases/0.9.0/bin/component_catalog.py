"""Resolve compatible component selections and their managed destination paths."""

import json
from pathlib import Path

from workspace_files import WorkspaceError


def relative_path(value):
    path = Path(value)
    if path.is_absolute() or not path.parts or ".." in path.parts or "\\" in value:
        raise WorkspaceError(f"Invalid portable component path: {value}")
    return path


def catalog_from(read):
    return json.loads(read("components/catalog.json"))


def load_components(read, catalog, identifiers, scope):
    selected = {}
    visiting = set()

    def visit(identifier):
        if identifier in selected:
            return
        if identifier in visiting:
            raise WorkspaceError(f"Component dependency cycle: {identifier}")
        entry = catalog.get(identifier)
        if not entry or scope not in entry["scopes"]:
            raise WorkspaceError(f"Component {identifier} is unavailable for {scope} scope")
        visiting.add(identifier)
        manifest = json.loads(read(relative_path(entry["manifest"]).as_posix()))
        if manifest["id"] != identifier:
            raise WorkspaceError(f"Component identity mismatch: {identifier}")
        for dependency in manifest["dependencies"]:
            visit(dependency)
        visiting.remove(identifier)
        selected[identifier] = manifest

    for identifier in identifiers:
        visit(identifier)
    return list(selected.values())


def bundle(manifests):
    sources, owners, privacy, components = {}, {}, [], {}
    for manifest in manifests:
        identity = manifest["id"]
        components[identity] = {"version": manifest["version"], "status": "installed"}
        for private_path in manifest["private_paths"]:
            relative_path(private_path)
            privacy.append(private_path)
        for source, destinations in manifest["files"].items():
            relative_path(source)
            for destination in destinations:
                path = relative_path(destination)
                if path.parts[0] == ".git" or path.is_relative_to(Path("bin/workspace-standard")):
                    raise WorkspaceError(f"Component destination overlaps workspace metadata: {destination}")
                if path in sources:
                    raise WorkspaceError(f"Components declare the same destination: {path}")
                sources[path] = source
                owners[path] = identity
    return {
        "components": components,
        "sources": sources,
        "owners": owners,
        "private_paths": list(dict.fromkeys(privacy)),
    }


def choose(defaults, installed=(), additions=(), exclusions=()):
    installed = list(installed)
    excluded = set(exclusions)
    forbidden = excluded.intersection({"core", "company-core", *installed, *additions})
    if forbidden:
        raise WorkspaceError("Cannot exclude required, installed or explicitly selected components: " + ", ".join(sorted(forbidden)))
    unknown = excluded - set(defaults)
    if unknown:
        raise WorkspaceError("Cannot exclude components outside the profile defaults: " + ", ".join(sorted(unknown)))
    return list(dict.fromkeys([*installed, *(item for item in defaults if item not in excluded), *additions]))
