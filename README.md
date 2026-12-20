# Project Workspace

**A versioned environment kit for AI-assisted software development.**

Set up a consistent workspace for Codex and Claude Code, bring existing projects into a shared
working model, and upgrade their AI environment as the methodology evolves.

**Version 1.0.0 · MIT · Python + Git · macOS, Linux and Windows design target**

## Why Project Workspace?

An AI coding environment accumulates instructions, skills, agents, shared tools, task records
and credentials as a project grows. Project Workspace gives these pieces explicit homes,
reusable components and a recoverable migration lifecycle.

- Shared project knowledge, engineering standards and workflow contracts.
- Native entrypoints and skill formats for Codex and Claude Code.
- Independent project workspaces, with an optional company layer for shared policies and resources.
- Versioned components, drift detection, preservation of local edits and safe upgrades.
- Optional database and credential adapters without project-specific service configuration.

## Quick start

**Requirements:** Python 3.9+ and a modern Git installation. Node.js is required only for the
optional DBHub runtime and its runtime tests. No Python dependencies are required for the core CLI.

Clone the distribution into a directory separate from the projects it manages, or extract a
release snapshot when available.

```sh
git clone https://github.com/Surkov911/project-workspace.git ~/Dev/project-workspace
python3 ~/Dev/project-workspace/bin/workspace.py --help
```

On Windows PowerShell, use your configured Python executable:

```powershell
py -3 "$HOME/Dev/project-workspace/bin/workspace.py" --help
```

### Make project-bootstrap available in any project

Install the small user-scoped entrypoint for both native clients (preview first):

```sh
python3 ~/Dev/project-workspace/bin/install-bootstrap.py
python3 ~/Dev/project-workspace/bin/install-bootstrap.py --apply
```

The installer creates only the selected user skill files and preserves unrelated existing
content. Start a fresh client session and invoke `project-bootstrap` to inspect or set up the
selected workspace. Re-run the installer after moving or upgrading the kit. See
[bootstrap installation](bootstrap.md).

### Create a new project workspace

```sh
python3 ~/Dev/project-workspace/bin/workspace.py init ~/Dev/example --name "Example"
python3 ~/Dev/project-workspace/bin/workspace.py init ~/Dev/example --name "Example" --apply
```

The first command previews the plan. The second creates the selected AI environment.
The default project is a workspace container. Clone its product repositories inside it separately.

### Adopt an existing project

```sh
python3 ~/Dev/project-workspace/bin/workspace.py adopt ~/Dev/existing-project
python3 ~/Dev/project-workspace/bin/workspace.py adopt ~/Dev/existing-project --apply
```

Adoption creates missing managed files and preserves differing existing instructions and local
content. Review the project-owned paths before finalizing. Accept both clients by default or use
`finalize --client codex` or `--client claude` for an explicitly selected-client rollout.

### Enable optional workspace safeguards

Select `--with workspace-policy` during init, adopt or upgrade. Review the installed
[policy runbook](components/workspace-policy/workspace-policy.md) before registering hooks.

### Add a company and its projects

```sh
python3 ~/Dev/project-workspace/bin/workspace.py init ~/Dev/company --profile company --apply
python3 ~/Dev/project-workspace/bin/workspace.py init ~/Dev/company/application --apply
```

Company-level policies, resource references, ideas and project catalog are shared on demand.
Each child project owns its AI environment, memory, tasks and product repositories.

## What a workspace looks like

```text
Dev/
├── project-workspace/          # distribution and upgrade toolkit
├── example/
│   ├── AGENTS.md               # shared project instructions
│   ├── CLAUDE.md               # native companion entrypoint
│   ├── .agents/skills/
│   ├── .codex/
│   ├── .claude/
│   ├── docs/                   # policies, knowledge, task records
│   ├── bin/                    # shared tools, memory, version state
│   ├── api/                    # product Git checkout
│   └── web/                    # product Git checkout
└── company/
    ├── docs/                   # company knowledge and resource catalog
    ├── bin/
    ├── application/            # independent project workspace
    └── platform/               # independent project workspace
```

## Components

| Component | Purpose | Selection |
|---|---|---|
| Core / company core | Native instructions, project or company scope, task state and memory | Required |
| Engineering workflows | Design, planning, debug, audit, verification, review, handover and documentation | Project default |
| Repository navigation | Shared repository rules and worktree instruction preparation | Project container default |
| Workspace diagnostics | Local task overview and instruction budgets | Default |
| Agent roles | Shared responsibilities with native role descriptors | Optional |
| Credentials | Environment, system keyring or external provider command | Optional |
| Database DBHub | Explicit read/write modes and pinned local MCP runtime | Optional |
| Code graph | Workspace-scoped Codebase Memory MCP launcher and cache | Optional |
| Workspace transfer | Private archive and verified restore with local Git history | Optional |

For example, opt into database, credential and agent components:

```sh
python3 ~/Dev/project-workspace/bin/workspace.py init ~/Dev/example --with credentials --with database-dbhub --with agent-roles --apply
```

For an installed project, select additional components through upgrade. Default optional
components can be omitted before installation using --without. The kit never provisions database
credentials or external service connections without the destination's own configuration.

## Manage your workspace

| Command | What it does |
|---|---|
| inspect | Read-only inventory of scope, repository layout and version state |
| overview | Registered workspace versions and optional drift checks across a development directory |
| init | Create a scaffold for a new workspace |
| adopt | Preserve existing project-owned content and install missing components |
| check | Report drift, component selection, dependencies and pending verification |
| upgrade | Plan and apply compatible version/component changes |
| resume | Continue an interrupted transaction |
| rollback | Restore affected files when their recorded versions still match |
| finalize | Record the adopted version after verified native and project acceptance |

Run mutation commands without --apply first. Use overview to see registered project/company versions across a development directory.

```sh
python3 ~/Dev/project-workspace/bin/workspace.py overview ~/Dev --check
python3 ~/Dev/project-workspace/bin/workspace.py check ~/Dev/example
python3 ~/Dev/project-workspace/bin/workspace.py upgrade ~/Dev/example
python3 ~/Dev/project-workspace/bin/workspace.py upgrade ~/Dev/example --apply
```

Start Codex or Claude Code natively from the selected initialized project root. The master
project-bootstrap skill in the kit can guide the setup, project-specific decisions and
verification. Normal project work uses the project's installed environment.

## Documentation

| Guide | Topics |
|---|---|
| [CLI guide](cli.md) | Exact commands, options, transactions, evidence and platform notes |
| [Bootstrap installation](bootstrap.md) | Native user-scoped activation and updates |
| [Architecture](architecture.md) | Where instructions, memory, tools and knowledge live |
| [Company scope](company.md) | Shared organizational resource contracts |
| [Deployment](deployment.md) | New, existing and upgraded project environments |
| [Components](components/README.md) | Scope, selection and portable component design |
| [Templates and examples](templates/README.md) | Starting instructions and sample layouts |
| [Versioning](versioning.md) | Release contracts and recoverable migrations |
| [Migration registry](migrations/README.md) | Supported transitions |
| [Acceptance](acceptance.md) | Verification criteria across clients |
| [Roadmap](roadmap.md) | Implemented and planned capabilities |

## Development and community

```sh
python3 bin/test.py
```

The test entrypoint checks component contracts, native metadata and release snapshots, then
runs synthetic workspace, component, migration and transfer regression tests. It does not need credentials
or live services. The GitHub workflow provides macOS, Linux and Windows jobs for pull requests.

See [Contributing](CONTRIBUTING.md), [Governance](GOVERNANCE.md) and [release distribution](public-distribution.md).
Maintainers approve merges and releases. Suggestions and contributions are welcome.

**Current status.** The 0.9.0 release passed the six-job CI matrix on macOS, Linux and Windows
with Python 3.9 and 3.13. Native Codex instruction and task discovery and actual policy
blocking and allowed operations have been observed. Claude Code local startup, instruction
imports, skill and hook discovery have been observed, and isolated model-driven policy probes
passed. The 1.0 acceptance workflow supports readiness for one selected client; full cross-client
task resumption and project-specific runtime checks remain pending.
The DBHub runtime requires a pinned dependency installation and actual connection checks.
Transfer verification includes synthetic Git-history fixtures and real private workspace
archives restored into isolated destinations. Restored native connections and optional code
graph indexing require destination verification.

## License

[MIT](LICENSE) © Vitaly Surkov.
