# User-scoped bootstrap installation

The optional user-scoped entrypoint makes the project-bootstrap workflow available even when
the selected project is outside the distribution's native instruction discovery scope.

From the distribution directory, preview then apply:

```sh
python3 bin/install-bootstrap.py
python3 bin/install-bootstrap.py --apply
```

By default the installer targets the native user skill directories for Codex
(`~/.agents/skills`) and Claude Code (`~/.claude/skills`). Use --client codex, --client claude,
or --client both, and --codex-skills / --claude-skills for alternate user skill roots.
Use the configured Python executable on Windows.

Each resulting project-bootstrap/SKILL.md is a small pointer to the selected local kit.
The installer changes no other native settings. It preserves existing differing files,
and refreshes only its own fingerprinted, unedited skill when the kit moves or changes.
Preview an update before applying it.

Start a fresh native session in the intended project. Ask to initialize, inspect, adopt
or upgrade the project using project-bootstrap. Resolve the actual destination root,
review the CLI plan and follow the current component and acceptance contracts.

A kit-local skill of the same name also exists for sessions started from the distribution.
Native discovery and trust differ by client version; confirm user-scope discovery in
the installed client. See [Codex skills](https://learn.chatgpt.com/docs/build-skills)
and [Claude Code skills](https://code.claude.com/docs/en/skills).
