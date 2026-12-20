# Target architecture and delivery roadmap

**Status:** Proposed evolution of the 0.1.0 initialization kit. The 1.0.0 kit implements the documented methodology, bootstrap skills, starter templates,
migration contract, company hierarchy, CLI for inspect, init, check, adopt, upgrade, resume, rollback and finalize, and a reusable component catalog. Subsequent automation and
remaining validation follow the roadmap below. See the [CLI guide](cli.md).

## Product model

Build a small versioned workspace distribution with an AI-assisted bootstrap interface and
deterministic installation, inspection and migration tools. Each project receives a local
copy of its selected components so Codex and Claude Code start independently from that
project. The kit evolves centrally, projects adopt explicit versions, and improvements
proven in a project can be generalized into a later kit release.

```text
~/Dev/
  project-workspace/       # versioned distribution and authoring workspace
  example/                 # installed project-specific environment
  example-app/
  example-platform/
  example-tool/
  example-company/                  # optional company workspace and shared resources
    application/                # independent project
    platform/
    directory/
  ...
```

## Target distribution layout

```text
project-workspace/
  README.md
  VERSION
  CHANGELOG.md
  architecture.md
  deployment.md
  acceptance.md
  versioning.md
  roadmap.md
  workflows.md
  reference.md
  profiles/               # default selections for single-/multi-repo, optional capabilities
  components/             # portable skills, procedures, executable policies, tools and manifests
    core/
    task-workflow/
    repository-navigation/
    credentials/
    database/
    tracker/
    code-graph/
    transfer/
  adapters/               # native Codex and Claude materialization and validation
    codex/
    claude/
  templates/              # project-owned starting documents and input/metadata templates
  migrations/             # ordered transitions across immutable releases
  bin/                    # common ergonomic CLI; deterministic file and state operations
  tests/                  # fixtures for new/existing/upgrade/restore and real-client smoke checks
  .agents/skills/project-bootstrap/
  .claude/skills/project-bootstrap/
```

Use this as the target structure. Add a directory only when that component exists. The
component catalog is an initial grouping to validate against the pilots. A component
manifest declares its files, dependencies, supported capabilities and clients, required
inputs, verification, and applicable migrations. Compose project-specific profiles from
the same tested components. Avoid a separate source tree for every project.

Store release source in a dedicated local Git repository and create immutable version
tags when the actual release process is introduced. Keep the entire released artifact
recoverable, including templates, scripts, native adapters and migration definitions.
A distribution may later be shared privately via Git; the current product does not
require remote hosting.

## Installed project structure

A new project is a workspace container, even if it will initially contain only one product
repository. It gets root instructions, documentation index, shared memory, task-state template
and applicable native skills. Larger projects add service ownership, repository/path-scoped
rules, worktree preparation, shared tools and integration profiles. Keep explicit legacy support
for an existing product checkout that was used as the workspace root. Both retain the same file ownership model and
version state from the architecture and upgrade contracts.

Prefer one canonical concise root instruction body for a new project. Current Claude Code
supports AGENTS.md directly in supported sessions; if a CLAUDE.md is required for native
discovery or client-specific guidance, use an explicit import of the adjacent AGENTS.md
and add only the client-specific additions. Verify actual client versions and discovery,
including nested repositories. Existing projects with intentionally divergent native
entrypoints have their own reconciliation path. Detailed shared docs continue to load on
demand. Root instruction adaptation must preserve established project rules.

Author shared skill bodies using the Agent Skills format. Materialize the appropriate
native skill directories in the destination using one canonical source and only necessary
native frontmatter or invocation adaptations. Keep native configuration, hook event adapters,
model profiles and permission settings in the respective client-specific locations. Shared
policy code and fixtures are installed once.

The user-scope bootstrap skill is a possible discovery entrypoint for any project. Its
only responsibility is to find the selected kit and launch its workflow. The actual
operating environment remains local to each project. A parent-folder pointer is useful
when the client discovers it; it is not a reliable discovery mechanism for every Git root.
Avoid a parent CLAUDE.md that suppresses direct AGENTS.md discovery in child projects.

## Command contract (future implementation)

The inspect, init, check, adopt, upgrade, resume, rollback and finalize subcommands are
implemented in bin/workspace.py for the supported core migration paths. See the CLI guide.

```text
workspace inspect <project>            # read-only inventory and gap report
workspace init <project> --profile ... # create a selected new workspace
workspace adopt <project>              # plan/apply initial migration of existing workspace
workspace check <project>              # installed version, drift, native readiness
workspace upgrade <project> --to ...   # upgrade plan and applicable migration path
workspace resume <project>             # continue interrupted migration from local state
workspace rollback <project>           # restore selected affected files if unchanged
workspace finalize <project>           # record verified adoption
```

Use read-only planning for check and upgrade assessment, explicit apply mode for mutation,
human-readable output and structured JSON for agents or a future project overview. A master
skill provides the judgment-intensive workflow: identify project requirements, analyze current
conventions, choose components, reconcile conflicts and verify actual outcomes. A CLI performs
repeatable operations: file discovery, manifests, generation, checksums, three-way comparisons,
migration state, backup and verification commands. The CLI requires no AI client to perform
these file operations.

For template-only projects, evaluate Copier as a possible implementation component. Its update
contract already models stored answers, versioned template tags and merge conflicts. Its
recommended path assumes a clean Git-versioned destination, so a product-tree-independent
state and migration layer is required for large non-Git workspace roots and private local
configuration. Prototype the needed cases before selecting a dependency.

## Delivery stages

| Stage | Deliverable | Completion evidence |
|---|---|---|
| 0.1 | Documented architecture, workflow contracts, initial templates and migration model | Links and starter copy verification; adopted states and unresolved runtime gaps explicit |
| 0.2 | Local repository/releases, portable core component catalog, deterministic inspection and initialization | Clean small workspace initialized twice without unexpected changes; existing tracked files preserved; both native clients discover the intended instructions |
| 0.3 | Optional company scope and independent project association | Company inventory, child project isolation and company contract drift checks |
| 0.4 | Existing-project adoption tool and versioned upgrade engine | Baseline vs. local vs. release comparison; preserved customizations, ordered migrations, interruption/resume and recovery fixtures |
| 0.5 | Portable workflow, repository, role, credential, database and diagnostic components; community distribution | Component and migration checks, source snapshots, native discovery evidence, cross-platform CI prepared |
| 0.6 | User-scope activation, workspace overview, optional transfer and code graph | Real Git fixture archives and restore, bootstrap discovery and version migration checks |
| 0.7 | Additional native policy adapters and selected real project pilots | Native hook, data access and effective permission verification in actual selected projects |
| 0.8 | Pilot refinements and platform validation | Linux and Windows runtime evidence and fixes |
| 0.9 | Release candidate and migration stabilization | Repeatable upgrades, contribution checks and public snapshot review |
| 1.0 | Validated reusable release with selected-client acceptance | Codex task resumption, real project adoption and upgrade, repository and worktree verification, portability evidence for selected transfer capability; Claude model-mediated cross-client acceptance remains a separate follow-up |

These are roadmap milestones rather than a promise that each capability must be released
under those exact numbers. Apply the semantic version rules to actual compatibility changes.
Test candidates first against isolated small project containers and fixtures containing several repositories, then selected
real projects. Use observed project experience as evidence; changes to the central distribution do not modify participating projects.

## External practices consulted

- [Agent Skills specification](https://agentskills.io/specification) and [creator practices](https://agentskills.io/skill-creation/best-practices)
  support shared portable skill sources, on-demand context and extraction from real execution.
- [Codex skill discovery](https://learn.chatgpt.com/docs/build-skills) and [instruction discovery](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
  require verification against actual repository scope and support the native discovery model.
- [Claude Code memory and instructions](https://code.claude.com/docs/en/memory) explains
  native AGENTS.md support, the default preference for CLAUDE.md in ancestor directories and
  import compatibility for common instructions.
- [Claude Code best practices](https://code.claude.com/docs/en/best-practices) and
  [OpenAI skill evaluations](https://developers.openai.com/blog/eval-skills) support concise
  contextual guidance and verification through real representative tasks.
- [Copier update lifecycle](https://copier.readthedocs.io/en/stable/updating/) provides
  versioned template evolution and conflict handling as a reference for the upgrade engine.
- [Semantic Versioning](https://semver.org/) provides the release numbering convention
  once the kit's supported contracts are defined.
