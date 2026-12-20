#!/usr/bin/env python3
"""Evaluate shared advisory guardrails for native PreToolUse hooks."""
import fnmatch
import json
from pathlib import Path
import re
import shlex
import sys

ROOT = Path(__file__).resolve().parents[2]
RULES = {"force_push", "hard_reset", "force_clean", "branch_delete"}


def git_reason(command, rules):
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|()")
    lexer.whitespace_split = True
    lexer.commenters = ""
    tokens = list(lexer)
    segments = [[]]
    for token in tokens:
        if token and all(char in ";&|()" for char in token):
            segments.append([])
        else:
            segments[-1].append(token)
    for words in segments:
        if not words:
            continue
        while words and (re.fullmatch(r"[A-Za-z_]\w*=.*", words[0]) or words[0] in {"env", "command", "sudo"}):
            words = words[1:]
        if not words or words[0].replace("\\", "/").split("/")[-1].lower() not in {"git", "git.exe"}:
            continue
        args = words[1:]
        while args and args[0].startswith("-"):
            option = args.pop(0)
            if option in {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"} and args:
                args.pop(0)
        if not args:
            continue
        operation, *options = args
        short = "".join(item[1:] for item in options if item.startswith("-") and not item.startswith("--"))
        if operation == "push":
            if "force_push" in rules and ("f" in short or any(item == "--force" or item.startswith("--force-with-lease") or item.startswith("+") for item in options)):
                return "Force push is protected by workspace policy."
            if "branch_delete" in rules and ("d" in short or "--delete" in options or any(item.startswith(":") for item in options)):
                return "Remote ref deletion is protected by workspace policy."
        if operation == "reset" and "hard_reset" in rules and "--hard" in options:
            return "Hard reset is protected by workspace policy."
        if operation == "clean" and "force_clean" in rules and ("f" in short or "--force" in options) and "n" not in short and "--dry-run" not in options:
            return "Forced clean is protected by workspace policy."
        if operation == "branch" and "branch_delete" in rules and ("d" in short or "D" in short or "--delete" in options):
            return "Branch deletion is protected by workspace policy."
    return None


def evaluate(event, policy, root):
    if not isinstance(policy, dict) or set(policy) != {"block_git", "protected_paths", "restrict_edits_to_workspace"}:
        raise ValueError("Invalid policy fields")
    rules = policy["block_git"]
    patterns = policy["protected_paths"]
    if not isinstance(rules, list) or any(not isinstance(rule, str) or rule not in RULES for rule in rules):
        raise ValueError("Invalid Git rules")
    if not isinstance(patterns, list) or any(not isinstance(pattern, str) for pattern in patterns) or type(policy["restrict_edits_to_workspace"]) is not bool:
        raise ValueError("Invalid path rules")
    tool = event["tool_name"].casefold()
    inputs = event["tool_input"]
    if tool in {"bash", "powershell", "exec_command"}:
        command = inputs["command"]
        return git_reason(command, rules)
    paths = []
    if tool in {"apply_patch"}:
        paths = re.findall(r"^\*\*\* (?:Update File|Add File|Delete File|Move to): (.+)$", inputs["command"], re.MULTILINE)
        if not paths:
            raise ValueError("Missing patch paths")
    elif tool in {"edit", "write", "multiedit", "notebookedit"}:
        paths = [inputs.get("file_path") or inputs["notebook_path"]]
    cwd = Path(inputs.get("workdir") or event.get("cwd") or root)
    for value in paths:
        path = (cwd / value).resolve()
        try:
            relative = path.relative_to(root).as_posix()
        except ValueError:
            if policy["restrict_edits_to_workspace"]:
                return "Edit outside the workspace is protected by workspace policy."
            continue
        if any(fnmatch.fnmatch(relative, pattern) or (pattern.startswith("**/") and fnmatch.fnmatch(relative, pattern[3:])) for pattern in patterns):
            return "Edit to a protected path is blocked by workspace policy."
    return None


def main():
    try:
        event = json.load(sys.stdin)
        policy = json.loads((ROOT / "bin/hooks/policy.local.json").read_text(encoding="utf-8"))
        reason = evaluate(event, policy, ROOT)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        reason = "Workspace policy could not evaluate the hook input. Review the local policy configuration."
    if reason:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}))


if __name__ == "__main__":
    main()
