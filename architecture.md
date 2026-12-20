# Architecture and ownership

## Principles

- A project workspace is the unit of project context, access, backup and task coordination.
  An optional company workspace owns shared organization-level resources and independently
  initialized projects. See [company and project hierarchy](company.md).
- Both clients use native startup, configuration, instructions, skills, agents and event registrations.
  Common procedures, executable policies, documents and project state have a single authoritative home.
- Project configuration is self-contained and relocatable, with explicit declared company
  dependencies when applicable. Use the absolute workspace root
  as PROJECT_DIR at runtime, resolved or supplied by native configuration.
- Keep automatic context concise. Load detailed procedures and repository scopes on demand.
- Install capabilities in proportion to the project. Every registered service, hook, skill and role
  must have a real consumer, an owner and a way to verify it.
- Project-specific security and deployment rules are derived from actual targets and permissions.
  Preserve the constraints already in force and make the intended authorization boundaries explicit.

## Target layout

```text
project/
  AGENTS.md                 # Codex native project entrypoint
  CLAUDE.md                 # Claude Code native project entrypoint
  .agents/skills/           # Codex native skills
  .codex/
    config.toml
    agents/
    hooks.json
    hooks/
    rules/
    tools/
    repository-instructions/  # local repository AGENTS.md sources, if needed
  .claude/
    settings.json
    skills/
    agents/
    hooks/
    rules/
    tools/
  .mcp.json                 # Claude native project MCP registration, when used
  bin/
    README.md
    workspace-standard/     # private installed version, migration state and managed baselines
    memory/MEMORY.md
    hooks/                  # shared policies and fixtures
    credentials/            # credential provider and startup wrappers
    services/               # tracker, hosting, environment tools
    database/               # classified database access, if applicable
    mcp-servers/            # locally installed locked MCP runtimes, if needed
    code-graph/             # shared graph launcher and rebuildable cache, if used
    tasks/                  # task inventory helpers, if needed
    transfer/               # shared backup and restore, if needed
  docs/
    README.md
    runbooks/
    mechanics/
    reference/
    repository-rules/
    adr/
    tasks/
      _template/state.md
      YYYY-MM/KEY/state.md
  <product source or repository checkouts>
```

The baseline is the two native entrypoints, a documentation map, project inventory,
a compact memory index and an explicit task-state convention. New projects are workspace
containers with independent product Git repositories inside them, even when there is only
one repository or none yet. The workspace root may have its own private configuration Git
repository. A product repository that is itself an existing workspace root uses the legacy
single-repository compatibility profile only when explicitly selected. Native settings and skills
are installed for the clients actually used. Create additional directories and tools
when their capability is required. The default project container may have its own private configuration repository or no
root Git repository. Published product documentation remains inside the product repositories.

## Ownership matrix

| Subject | Authoritative home | Native integration |
|---|---|---|
| Common workflow | docs/runbooks/ | AGENTS.md, CLAUDE.md and matching skills direct the workflow |
| Domain behavior | docs/mechanics/ | On-demand triggers |
| Stable mappings, environments and ownership | docs/reference/ | On-demand triggers |
| Repository standards | Repository instructions, actual code and docs; shared path scopes in docs/repository-rules/ | Native repository files or verified local links |
| Technical decisions | docs/adr/ or product ADRs | Linked from relevant procedure |
| Product contracts and usage | Product repository docs | Read by all consumers |
| Installed standard version and migrations | bin/workspace-standard/state.json and managed baselines | Shared upgrade workflow |
| Task progress | docs/tasks/YYYY-MM/KEY/state.md | Explicit task identity in each session |
| Durable preferences and pointers | bin/memory/MEMORY.md and topic files | Both clients access the same editable directory |
| Workflow skills | Each client's native skills directory | Equivalent role and phase outcomes; common facts live in shared runbooks |
| Agent role contracts | Shared documented methodology | Native Markdown/TOML definitions, client-appropriate model and effort |
| Hooks | bin/hooks/ for portable policy implementation and fixtures | Client-native registration and payload adapters |
| Command restrictions | Actual client permission mechanisms, Git/CI/service protections | Native settings and rules per client |
| MCP connection | Shared launcher, secret item name, locked version and documented access class | Native registration, tool permissions and lifecycle |
| Credentials | OS credential store or approved provider | Shared wrappers inject values inside the consumer process |
| Transfer | bin/transfer/ shared orchestration | Native adapters for profiles, histories, relocation and discovery |
| Personal preferences and login | Client user profile and OS credentials | Portable preferences transferred selectively; authentication restored through normal login |

## Repository and task isolation

Discover actual Git roots, remotes, branches, worktree registrations and published instructions.
Use explicit working directories for commands and verify targets/diffs before commits and publication.
Independent concurrent changes in a repository use separate branches and worktrees. A task can own
worktrees across several repositories. Record each path, branch, base, SHA, approvals, checks,
running job ownership and next action in the task's state.md. Sessions recover the selected task
directly, including after compaction, client switching or restart.

Existing tracked repository instructions are authoritative. In a multi-repository workspace,
private repository instruction files may be maintained outside product checkouts and exposed via
relative links, with local Git exclusions and a preparation helper. Resolve actual Git common
directory metadata to identify the original checkout. Preserve conflicting files and reconcile
them explicitly. Apply relevant path-scoped rules before changes, including newly affected paths.

## Context and memory

Root instructions are short gates and triggers, with detailed facts in the shared documents.
Memory is a compact topic index of durable preferences and pointers. Task status is kept in its
task record. Credentials and client transcripts have separate private storage.
For large multi-repository workspaces the reference line ceilings are 150 per workspace entrypoint, 140 per
repository instructions file and 80 for the memory index. Start with these as practical targets,
adjust from real scope and measured context, and measure eager startup separately from file size.
Keep skills and agent descriptions concise; register only useful MCPs.

## Optional capability profiles

| Capability | Enable when |
|---|---|
| Tracker integration | A real Jira, Linear, GitHub Issues or other tracker governs the task lifecycle |
| Agent specialization | Independent research, implementation, verification or review justifies delegation |
| Database tools | Project has data access requirements; classify environment, roles and write permissions |
| Code graph | Cross-module or multi-repository exploration benefits from indexed navigation |
| Deployment tooling | Real environments, CI and hosting APIs require operational procedures |
| Transfer tooling | Workspace contains local history, settings, credentials or non-reproducible workspace state |
| Local repository instruction links | Private multi-repo standards require checkout/worktree-independent storage |

Select the smallest applicable set. Preserve normal native tooling for each product language.
For larger projects, keep shared roles distinct (researcher, analyst, developer, tester, reviewer,
investigator and auditor) and scale review to actual risk. Small projects can execute these
responsibilities inline when independent delegation is unnecessary or unavailable.
