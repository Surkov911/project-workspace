#!/usr/bin/env python3
"""Check component catalogs, native metadata and immutable release snapshots."""

import argparse
import json
from pathlib import Path
import re
import sys

import component_catalog as catalog
from workspace_files import digest, existing_path

ROOT = Path(__file__).resolve().parents[1]


def read(relative):
    return existing_path(ROOT, relative).read_bytes()


def validate():
    entries = catalog.catalog_from(read)
    for scope, base in (("project", "core"), ("company", "company-core")):
        compatible = [identifier for identifier, item in entries.items() if scope in item["scopes"]]
        bundle = catalog.bundle(catalog.load_components(read, entries, [base, *compatible], scope))
        for destination, source in bundle["sources"].items():
            content = read(source).decode("utf-8")
            if destination.name == "SKILL.md":
                assert content.startswith("---\n"), f"Missing skill frontmatter: {source}"
                assert re.search(rf"^name: {re.escape(destination.parent.name)}$", content, re.MULTILINE), source
                assert re.search(r"^description: \S", content, re.MULTILINE), source
            elif destination.parent.name == "agents":
                if destination.suffix == ".toml":
                    assert re.search(rf'^name = "{re.escape(destination.stem)}"$', content, re.MULTILINE), source
                    assert 'description = "' in content and 'developer_instructions = """' in content, source
                    if sys.version_info >= (3, 11):
                        import tomllib
                        tomllib.loads(content)
                elif destination.suffix == ".md":
                    assert content.startswith("---\n") and f"name: {destination.stem}\n" in content, source
        print(f"{scope}: {len(bundle['components'])} compatible components, {len(bundle['sources'])} destinations")
    for profile in sorted((ROOT / "profiles").glob("*.json")):
        data = json.loads(profile.read_text())
        scope = "company" if data["id"] == "company" else "project"
        catalog.bundle(catalog.load_components(read, entries, data["components"], scope))
    for version, records in json.loads(read("releases/index.json")).items():
        for relative, checksum in records.items():
            assert digest(read(f"releases/{version}/{relative}")) == checksum, f"Snapshot changed: {version}/{relative}"
    assert read(".agents/skills/project-bootstrap/SKILL.md") == read(".claude/skills/project-bootstrap/SKILL.md")
    print("Component contracts, native metadata and immutable release snapshots verified.")


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    validate()
    return 0


if __name__ == "__main__":
    sys.exit(main())
