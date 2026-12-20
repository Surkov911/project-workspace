#!/usr/bin/env python3
"""Inspect local policy registration and effective native Codex hook discovery."""
import argparse
import json
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import threading
import time

from configure import ROOT, MARKER, entry, settings_path
from policy import validate_policy


def local_status(client):
    try:
        path = settings_path(client)
        if not path.is_file():
            return "missing"
        settings = json.loads(path.read_text(encoding="utf-8"))
        groups = settings.get("hooks", {}).get("PreToolUse", [])
        matches = [group for group in groups if any(hook.get("statusMessage") == MARKER for hook in group["hooks"])]
        if not matches:
            return "missing"
        return "registered" if matches == [entry(client)] else "review_required"
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return "invalid"


def summarize_native(config, listing):
    """Report only discovery metadata, never effective settings or hook commands."""
    disabled = [layer for layer in config.get("layers") or [] if layer.get("name", {}).get("type") == "project" and layer.get("disabledReason")]
    records = [hook for row in listing.get("data", []) for hook in row.get("hooks", []) if hook.get("statusMessage") == MARKER]
    errors = sum(len(row.get("errors", [])) for row in listing.get("data", []))
    hooks = [{key: record.get(key) for key in ("sourcePath", "eventName", "trustStatus", "enabled")} for record in records]
    if disabled:
        status = "project_config_disabled"
    elif errors:
        status = "native_config_error"
    elif not hooks:
        status = "not_discovered"
    elif any(not hook["enabled"] or hook["trustStatus"] not in ("trusted", "managed") for hook in hooks):
        status = "review_required"
    else:
        status = "discovered"
    return {"status": status, "disabled_project_layers": len(disabled), "native_errors": errors, "hooks": hooks}


def native_codex(cwd, timeout):
    executable = shutil.which("codex")
    if not executable:
        return {"status": "client_missing"}
    process = subprocess.Popen([executable, "app-server"], cwd=cwd, stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
    received = queue.Queue()

    def read():
        for line in process.stdout:
            received.put(line)
        received.put(None)

    threading.Thread(target=read, daemon=True).start()

    def send(method, params=None, identifier=None):
        message = {"jsonrpc": "2.0", "method": method}
        if identifier is not None:
            message.update(id=identifier, params=params)
        process.stdin.write(json.dumps(message) + "\n")
        process.stdin.flush()
        if identifier is None:
            return None
        deadline = time.monotonic() + timeout
        while True:
            line = received.get(timeout=max(0, deadline - time.monotonic()))
            if line is None:
                raise RuntimeError("Native app-server closed")
            response = json.loads(line)
            if response.get("id") == identifier:
                if "result" not in response:
                    raise RuntimeError("Native request unavailable")
                return response["result"]

    try:
        send("initialize", {"clientInfo": {"name": "workspace-policy-diagnostics", "version": "0.8.0"}, "capabilities": {"experimentalApi": True}}, 1)
        send("initialized")
        config = send("config/read", {"cwd": str(cwd), "includeLayers": True}, 2)
        listing = send("hooks/list", {"cwds": [str(cwd)]}, 3)
        return summarize_native(config, listing)
    except (OSError, RuntimeError, ValueError, queue.Empty):
        return {"status": "native_check_unavailable"}
    finally:
        if process.poll() is None:
            process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cwd", type=Path, default=ROOT, help="Actual client working directory inside this workspace")
    parser.add_argument("--native-codex", action="store_true", help="Query local Codex app-server without a model turn")
    parser.add_argument("--timeout", type=int, default=15)
    args = parser.parse_args()
    cwd = args.cwd.resolve()
    if not cwd.is_dir() or not cwd.is_relative_to(ROOT) or args.timeout < 1:
        parser.error("Select an existing working directory within the workspace and a positive timeout")
    try:
        validate_policy(json.loads((ROOT / "bin/hooks/policy.local.json").read_text(encoding="utf-8")))
        policy = "valid"
    except (OSError, ValueError, TypeError):
        policy = "missing_or_invalid"
    report = {"policy": policy, "registration": {client: local_status(client) for client in ("codex", "claude")}}
    if args.native_codex:
        try:
            report["native_codex"] = native_codex(cwd, args.timeout)
        except OSError:
            report["native_codex"] = {"status": "native_check_unavailable"}
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
