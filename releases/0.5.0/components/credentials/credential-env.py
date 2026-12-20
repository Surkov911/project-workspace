#!/usr/bin/env python3
"""Resolve configured credential references and inject values into a child process."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys


def resolve(binding):
    provider = binding["provider"]
    if provider == "environment":
        return os.environ.get(binding["name"])
    if provider == "keyring":
        import keyring
        return keyring.get_password(binding["service"], binding["account"])
    if provider == "command":
        argv = binding["argv"]
        if not isinstance(argv, list) or not argv or any(not isinstance(arg, str) or not arg for arg in argv):
            raise ValueError("Invalid provider command")
        result = subprocess.run(argv, capture_output=True, check=False, timeout=60)
        if result.returncode:
            raise ValueError("Credential provider failed")
        return result.stdout.decode("utf-8").removesuffix("\n").removesuffix("\r")
    raise ValueError("Unknown credential provider")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True, help="Secret-free credential binding configuration.")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="Consumer command after --.")
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("A consumer command is required")
    try:
        bindings = json.loads(args.config.read_text(encoding="utf-8"))["bindings"]
        if not isinstance(bindings, dict) or not bindings:
            raise ValueError("No credential bindings")
        env = os.environ.copy()
        values = {}
        for name, binding in bindings.items():
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
                raise ValueError("Invalid environment variable")
            value = resolve(binding)
            if not isinstance(value, str) or not value or "\x00" in value:
                raise ValueError("Credential unavailable")
            values[name] = value
            if binding["provider"] == "environment" and binding["name"] != name:
                env.pop(binding["name"], None)
        env.update(values)
        if os.name == "nt":
            return subprocess.run(command, env=env, check=False).returncode
        os.execvpe(command[0], command, env)
    except Exception:
        # Provider implementations may put secret material in exception text; do not print it.
        print("Credential provider or consumer launch failed; verify configured references and backend.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
