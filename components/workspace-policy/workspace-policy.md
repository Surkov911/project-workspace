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

## Diagnose native activation

Run from the initialized workspace directory, using the configured Python executable:

```sh
python3 bin/hooks/diagnose.py
python3 bin/hooks/diagnose.py --native-codex
python3 bin/hooks/diagnose.py --native-codex --cwd ./api
```

The last form is useful for a nested product checkout that actually exists. Codex may stop
loading ancestor project configuration at a nested product Git root. Start Codex at the
workspace root for the workspace policy and use explicit repository working directories or
`git -C` for product operations. If a separate native session starts in a checkout, review and
verify the applicable native hook discovery for that checkout before relying on the policy.
The diagnostic
validates the local policy and checks that the generated registration still matches the
installed interpreter and script paths. The optional local Codex app-server check reads only
configuration-layer and hook-discovery status, without a model request or settings mutation.
It does not print effective configuration values or hook commands.

- `project_config_disabled`: review the intended workspace in Codex's project trust settings.
  For a non-Git container, verify the actual working directory and project root. Codex only
  loads hooks from trusted project layers. Trust the specific workspace after reviewing its
  local configuration. Temporary CLI overrides may not establish project trust.
- `review_required`: use Codex's `/hooks` or desktop hook review surface to review the actual
  hook definition and enable it if appropriate. New definitions can require review again.
- `not_discovered`: verify the actual project root and nested checkout discovery, project
  configuration layers, client version, hook settings and any managed policy.
- `discovered`: Codex reports the hook enabled and trusted. Verify actual event delivery
  separately with a harmless policy probe in an isolated workspace.
- `native_config_error`: the client reported hook configuration errors. Review its native diagnostics.
- `client_missing`: install Codex or expose the configured local CLI on PATH.
- `native_check_unavailable`: the installed app-server API may differ or local process
  startup may be restricted. Inspect the client through its supported native interface.

In Claude Code, review project trust and `/hooks`, then test a fresh session through the
user's configured authentication method. A valid settings file alone establishes registration.
The diagnostic never changes global client settings or makes authentication decisions.
