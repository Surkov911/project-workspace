#!/usr/bin/env python3
"""Launch a selected Codebase Memory MCP runtime with workspace-scoped cache paths."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

WORKSPACE = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default="codebase-memory-mcp", help="Installed runtime command or absolute executable path.")
    parser.add_argument("--check", action="store_true", help="Report runtime version without starting an MCP server.")
    args = parser.parse_args()
    binary = shutil.which(args.binary)
    if not binary:
        print("Code graph runtime is not installed; see the code navigation runbook.", file=sys.stderr)
        return 2
    try:
        if args.check:
            probe = subprocess.run([binary, "--version"], capture_output=True, text=True, timeout=15)
            if probe.returncode:
                raise ValueError("Runtime version check failed")
            print(json.dumps({"runtime": Path(binary).name, "version": probe.stdout.strip()}))
            return 0
        env = os.environ.copy()
        env["CBM_CACHE_DIR"] = str(WORKSPACE / "bin/code-graph/cache")
        env["CBM_ALLOWED_ROOT"] = str(WORKSPACE)
        if os.name == "nt":
            return subprocess.run([binary], env=env, check=False).returncode
        os.execve(binary, [binary], env)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        print("Code graph launch or version check failed.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
