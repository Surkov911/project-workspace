# Workspace policy

The optional component provides a shared PreToolUse evaluator for both clients. Start
from `bin/hooks/policy.example.json`, copy it to `bin/hooks/policy.local.json` and review
its Git operation and structured edit restrictions. Keep the local configuration private.

From the workspace root:

```sh
python3 bin/hooks/configure.py
python3 bin/hooks/configure.py --apply
```

Use `--client codex` or `--client claude` for one client. Restart the clients, review
native hook trust and verify delivery in an isolated repository. Use `--disable --apply`
to remove the managed registration. Re-run after moving the workspace or changing Python.
The helper preserves unrelated native settings and hooks. Review changes before activation.

The Git check recognizes common direct Git commands and shell command separators. Structured
edit tools check resolved paths, including symlink destinations. Arbitrary scripts, aliases,
complex shell syntax and native tools outside these matchers can bypass these checks.
Use native sandbox and permission controls, Git server protections, and read-only credentials
for enforceable boundaries. The hook never grants permissions and never logs tool arguments.

Native settings references:

- [Codex hooks](https://learn.chatgpt.com/docs/hooks)
- [Claude Code hooks](https://code.claude.com/docs/en/hooks)
