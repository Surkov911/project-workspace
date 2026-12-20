# Workspace CLI

Run from any working directory using Python 3.9+ and Git on PATH (macOS, Linux or Windows). On Windows use py -3 or the configured Python executable.
The kit resolves its own location. Commands return JSON and make no external service calls.

```sh
python3 ~/Dev/project-workspace/bin/workspace.py --help
python3 ~/Dev/project-workspace/bin/workspace.py overview ~/Dev --check
python3 ~/Dev/project-workspace/bin/install-bootstrap.py --apply
python3 ~/Dev/project-workspace/bin/workspace.py inspect ~/Dev/new-project
python3 ~/Dev/project-workspace/bin/workspace.py init ~/Dev/new-project
python3 ~/Dev/project-workspace/bin/workspace.py init ~/Dev/new-project --apply
python3 ~/Dev/project-workspace/bin/workspace.py adopt ~/Dev/existing-project
python3 ~/Dev/project-workspace/bin/workspace.py adopt ~/Dev/existing-project --apply
python3 ~/Dev/project-workspace/bin/workspace.py check ~/Dev/existing-project
python3 ~/Dev/project-workspace/bin/workspace.py upgrade ~/Dev/existing-project
python3 ~/Dev/project-workspace/bin/workspace.py upgrade ~/Dev/existing-project --apply
```

Every mutating operation defaults to a read-only plan until --apply is supplied.
Overview lists registered project/company state under a directory, descends only into
registered company scopes, and can include unregistered candidates. --check reports managed
file drift counts without modifying projects.
Inspect identifies the root and immediate child Git checkouts, their branch and commit,
original/worktree classification, environment markers and version state. It does not print
credential values or remote URLs. Deeper layouts require project-specific inventory.
New projects default to a multi-repository workspace container, even if empty or initially
containing just one product repository. Use --profile single-repository only for explicit
legacy compatibility with an existing root product checkout. An existing installed profile
is preserved during upgrades.

Use --name and --purpose to provide a verified one-line project description. Init creates
missing core files and baselines and rejects differing files. Adopt preserves existing
differing files and links as project-owned, records paths requiring review and creates
missing files. Neither operation initializes product Git repositories or creates branches.
For a root Git repository, local Git exclusions protect private workspace paths; tracked
private paths require reconciliation. If Git is initialized later, establish the exclusions
before committing.

## Bootstrap skill installation

Use [install-bootstrap](bootstrap.md) to expose the master skill from any project. Its local
user-scope files reference the actual kit root and may be refreshed after relocation.

## Component selection

Use --with COMPONENT (repeatable) to select compatible optional components, and --without COMPONENT
to omit a not-yet-installed profile default. Existing components cannot be implicitly removed.
The same release can enable additional components through upgrade. The catalog and dependencies
are validated before any file writes. See [component catalog](components/README.md).

## Company scope

```sh
python3 ~/Dev/project-workspace/bin/workspace.py inspect ~/Dev/company --scope company
python3 ~/Dev/project-workspace/bin/workspace.py init ~/Dev/company --profile company
python3 ~/Dev/project-workspace/bin/workspace.py init ~/Dev/company --profile company --apply
python3 ~/Dev/project-workspace/bin/workspace.py init ~/Dev/company/project --apply
```

Company initialization never modifies children. A new project under a registered company
records its relative association and contract fingerprint; an existing project can adopt the
company contract via upgrade --accept-company after reviewing it. No company MCP or service
connection is implicitly enabled. See [company scope](company.md).

## Optional workspace transfer and code graph

Select workspace-transfer for private archives and verified restore, and code-graph for the
optional installed Codebase Memory runtime. Each component installs its own runbook and
command under the project bin directory. Neither starts external services or creates an
archive implicitly.

## Upgrade and recovery

Upgrade uses the target release currently checked out in the kit. Supported prior component
sources are bundled as checksum-verified snapshots; the local source tag is a fallback. The supported automatic paths are listed in
[migrations/registry.json](migrations/registry.json). Supported combined transitions record all applicable ordered migration IDs. Additional component migrations and unsupported source
versions follow their guided procedures.

The upgrade engine first compares the old released template, exact installed rendered baseline
and target template, then merges the resulting baseline with the current local file.
Separate local changes are preserved. Overlapping changes, missing or altered baselines, and
locally deleted managed files produce conflicts without automatic mutation. Existing unfamiliar
paths and retired templates stay project-owned. Project-owned files require explicit
acceptance review; the engine does not rewrite them.

Apply records a private immutable plan and before/after images in
bin/workspace-standard/transactions/<id>/ before changing affected regular files. For a
workspace with its own local .git directory, the journal is kept under
.git/workspace-standard-migrations/transactions/<id>/ so rollback of local Git exclusions
never exposes retained snapshots.
The active transaction pointer supports interrupted migration recovery. A subsequent edit
that matches neither saved image blocks automatic recovery. Use the transaction ID from
the applied result or active status:

```sh
python3 ~/Dev/project-workspace/bin/workspace.py resume ~/Dev/existing-project
python3 ~/Dev/project-workspace/bin/workspace.py resume ~/Dev/existing-project --apply
python3 ~/Dev/project-workspace/bin/workspace.py rollback ~/Dev/existing-project --transaction <id>
python3 ~/Dev/project-workspace/bin/workspace.py rollback ~/Dev/existing-project --transaction <id> --apply
```

Rollback checks all affected paths before restoring. It does not overwrite subsequent user
edits, including a finalized state record. Interrupted rollback resumes in the reverse
direction. Transaction snapshots remain available for diagnosis. An operator can reconcile
a blocked change manually; no automatic overwrite of a conflict is supported.

## Acceptance and finalization

Init, adopt and upgrade record an in-progress target version. Complete actual project facts,
native discovery and project acceptance before finalizing. Keep evidence private, for example
in bin/workspace-standard/verification.json, with this structure (replace the sample
descriptions with actual check results and evidence references). Copy `target_version` and
`acceptance_id` from `workspace check` after applying the latest initialization or migration.
The ID changes when a new migration is applied, including same-release component changes.
Keep client results in this document until the selected areas pass:

```json
{
  "target_version": "1.0.0",
  "acceptance_id": "<actual ID from workspace check>",
  "codex": {"status": "passed", "evidence": "Actual native discovery and task check"},
  "claude": {"status": "passed", "evidence": "Actual native discovery and task check"},
  "project": {"status": "passed", "evidence": "Actual scope, repository and privacy checks"},
  "reviewed_paths": ["AGENTS.md"]
}
```

Include every preserved project-owned file and modified managed path that was reviewed.
Finalize validates the target version, current acceptance ID, passing evidence, required
reviewed paths and blocking drift, then
records the adopted version and completed migration IDs without changing product files.
The tool cannot independently establish the truth of manually supplied evidence; only record
observed passing checks.

```sh
python3 ~/Dev/project-workspace/bin/workspace.py finalize ~/Dev/existing-project --evidence bin/workspace-standard/verification.json
python3 ~/Dev/project-workspace/bin/workspace.py finalize ~/Dev/existing-project --evidence bin/workspace-standard/verification.json --apply
```

For a staged rollout, explicitly select the verified client. The default continues to require
passing Codex, Claude Code and project evidence. The following command verifies Codex and
project evidence, records the other client as deferred, and marks the target ready for the
accepted scope:

```sh
python3 ~/Dev/project-workspace/bin/workspace.py finalize ~/Dev/existing-project --client codex --evidence bin/workspace-standard/codex-verification.json --apply
```

When the counterpart is verified later, use a separate evidence file with the same current
target version and acceptance ID and specify `--client claude`. The previous acceptance and
its evidence reference remain recorded. Inspect, check and overview expose individual client
statuses; a ready workspace may still have a deferred client. A new upgrade begins a fresh
acceptance cycle for the new target.

Check reports per-file drift and baseline integrity, private path exclusions, company
dependencies, installed/target versions, native client status and active transactions. Exit 0
means the command succeeded; an in-progress adoption remains visible. Exit 1 indicates
drift or conflicts. Exit 2 indicates an invalid request or operational error.

## Verification

```sh
python3 ~/Dev/project-workspace/bin/test.py
```

Fixtures cover the default container, legacy root compatibility, company isolation and
relocation, idempotent initialization, private paths, symlink handling, preservation of existing
project files, real prior release upgrade paths, three-way local edits and conflicts, corrupted
baseline, forward and reverse recovery, safe rollback, explicit company contract updates and
evidence-gated finalization. A legacy Git-root fixture confirms that rollback restores the
original local exclusion and leaves the saved journal outside the tracked tree.

Native Codex instruction and task discovery and actual policy delivery passed in selected
workspaces. Claude Code local startup and policy discovery passed, and isolated model-driven
policy probes returned both expected decisions. Actual cross-client task resumption and
project-specific capability checks remain pending. The public 0.8.1 release passed the six-job
CI matrix on macOS, Linux and Windows. Synthetic fixtures establish implementation behavior;
record actual native results for each destination.

The portable test entrypoint validates component contracts, native metadata and release
snapshots. See [Contributing](CONTRIBUTING.md) for cross-platform CI and contribution checks.
