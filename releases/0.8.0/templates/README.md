# Starter templates

Copy the two native entrypoint files to the new workspace root and replace the placeholders
using verified project facts. AGENTS.md is the canonical root body; CLAUDE.md imports it through the native import mechanism and adds client-specific instructions. Add native-specific
settings, skills, tools and triggers according to the actual architecture and client capabilities.
Copy the inventory to docs/reference/workspace.md and task state to docs/tasks/_template/state.md.
Copy the installed standard state to bin/workspace-standard/state.json.
Copy the documentation index and memory index to their indicated locations and create only the
needed topic folders. Keep unresolved placeholders visible until resolved. Configure Git privacy
for the actual repository topology before committing. See the deployment guide.

| Template | Destination |
|---|---|
| AGENTS.md | AGENTS.md |
| CLAUDE.md | CLAUDE.md |
| inventory.md | docs/reference/workspace.md |
| state.md | docs/tasks/_template/state.md |
| docs-index.md | docs/README.md |
| standard-state.json | bin/workspace-standard/state.json |
| memory-index.md | bin/memory/MEMORY.md |

Use [migration.md](migration.md) when defining a new central migration.

## Examples

The examples use fictional project and repository names. Adapt them to actual ownership and
repository conventions before adoption.

- [Root AGENTS.md](examples/root-AGENTS.md) and [root CLAUDE.md](examples/root-CLAUDE.md).
- [Repository AGENTS.md](examples/repository-AGENTS.md) and [repository CLAUDE.md](examples/repository-CLAUDE.md).
- [Shared engineering standards](../components/core/engineering-standards.md).
- [Repository lifecycle and instruction preparation](../components/repository-navigation/repository-instructions.md).
