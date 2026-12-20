#!/usr/bin/env python3
"""Launch an explicitly configured, locally pinned DBHub MCP process."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
PACKAGE = ROOT.parent / "mcp-servers/dbhub"
EXPECTED = "2.2.0"


def runtime():
    lock = PACKAGE / "package-lock.json"
    installed = PACKAGE / "node_modules/@bytebase/dbhub/package.json"
    if not lock.is_file() or not installed.is_file():
        raise ValueError("DBHub runtime or lockfile missing; follow the database access runbook")
    locked_version = json.loads(lock.read_text())["packages"]["node_modules/@bytebase/dbhub"]["version"]
    metadata = json.loads(installed.read_text())
    installed_version = metadata["version"]
    if locked_version != EXPECTED or installed_version != EXPECTED:
        raise ValueError("DBHub runtime version differs from the component pin")
    entry = metadata["bin"]
    if isinstance(entry, dict):
        entry = entry["dbhub"]
    package_root = installed.parent.resolve()
    script = (package_root / entry).resolve()
    node = shutil.which("node")
    if not script.is_relative_to(package_root) or not script.is_file() or not node:
        raise ValueError("DBHub entrypoint or Node runtime unavailable")
    return node, script


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("readonly", "writable"), default="readonly")
    parser.add_argument("--dsn-env", default="DBHUB_DSN", help="Name of the environment variable provided by the credential launcher.")
    parser.add_argument("--check", action="store_true", help="Check the local locked runtime without reading a DSN or connecting.")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", args.dsn_env):
        parser.error("Invalid credential environment variable name")
    try:
        node, script = runtime()
        if args.check:
            print(json.dumps({"version": EXPECTED, "status": "runtime present"}))
            return 0
        dsn = os.environ.get(args.dsn_env)
        if not dsn:
            raise ValueError("Configured credential environment variable is unavailable")
        config = ROOT / f"dbhub-{args.mode}.toml"
        env = os.environ.copy()
        env.pop(args.dsn_env, None)
        env.pop("DSN", None)
        env.pop("DBHUB_DSN", None)
        env["DBHUB_DSN"] = dsn
        command = [node, str(script), "--transport", "stdio", "--config", str(config)]
        if os.name == "nt":
            return subprocess.run(command, env=env, check=False).returncode
        os.execve(node, command, env)
    except (OSError, KeyError, ValueError):
        print("DBHub setup or credential configuration error; see the database access runbook.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
