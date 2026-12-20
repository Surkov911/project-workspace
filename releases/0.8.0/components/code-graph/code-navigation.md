# Code navigation

The optional Codebase Memory MCP integration supplies indexed symbol, relationship and
source exploration. It is a local tool, with project/worktree identities and a rebuildable
workspace cache. Install a verified runtime for the actual operating system and choose the
supported version using the upstream release documentation. The kit does not install or
start a graph server automatically.

```sh
python3 bin/code-graph/launch.py --check
```

Register the launcher natively in Codex and Claude Code with the actual absolute Python
and workspace paths:

```toml
[mcp_servers.code-graph]
command = "python3"
args = ["/absolute/workspace/bin/code-graph/launch.py"]
```

```json
{
  "mcpServers": {
    "code-graph": {
      "command": "python3",
      "args": ["/absolute/workspace/bin/code-graph/launch.py"]
    }
  }
}
```

Use the configured Python executable on Windows. The launcher sets CBM_CACHE_DIR and
CBM_ALLOWED_ROOT to the selected workspace. Verify the actual runtime honors both values.
Some runtime versions use a shared background daemon; do not assume changing the environment
of a new client changes the active daemon's cache or access scope. Check its actual identity
and coordinate a verified cutover before registering different workspaces.

Index the actual repository/worktree revision used for the task. Verify identity, freshness
and coverage before relying on graph results. Use symbol queries and call paths when available,
then targeted source reads, text searches and actual project contracts for uncovered behavior,
dynamic consumers and indirect dependencies. A missing graph edge is not conclusive evidence
that a consumer does not exist. Keep graph cache data private and rebuild after transfer.

The native runtime and tools are documented by
[Codebase Memory MCP](https://github.com/octacity-org/codebase-memory-mcp/blob/main/docs/CONFIGURATION.md).
