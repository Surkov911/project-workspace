# Versioning and upgrades

The central initialization kit and the installed AI environment in each project have
independent lifecycles. Projects can adopt releases on their own schedule. Normal work
uses the installed environment, even if the central kit has changed or is unavailable.

## Release contract

Use semantic versions for the workspace standard and its reusable components.

| Release | Meaning | Examples |
|---|---|---|
| Patch (0.1.1) | Compatible correction | Fix a hook parser, a broken link or an incorrect instruction |
| Minor (0.2.0) | Compatible added capability or optional workflow | Add a diagnostic tool or a new skill |
| Major (1.0.0, 2.0.0) | Change to a required contract or compatibility boundary | Move canonical memory, change task state format, replace a workflow or startup mechanism |

During the initial 0.x period, a breaking change may advance the minor version, provided
the release notes explicitly identify the incompatibility and its migration path.

Every release updates VERSION and [CHANGELOG.md](CHANGELOG.md). Preserve immutable released
sources (a local version-control tag or a versioned release snapshot) and document the
supported source versions, affected components, client/runtime prerequisites, new defaults,
local customizations, migration IDs, tests and recovery method. A compatible correction
may use a simple file upgrade. A change to persisted data, ownership, paths or active
consumers requires an explicit migration. Release notes identify which case applies.

A generalizable improvement discovered in a project can be proposed for the central kit.
Extract the project-neutral contract, test it independently, document its effect on both
clients and publish a new local kit version. Existing projects receive it through the
upgrade workflow. Project-specific decisions, credentials and task history remain local.

## Installed version and ownership

Each project stores its installed standard metadata in
`bin/workspace-standard/state.json` using the [state template](templates/standard-state.json).
The workspace inventory links to this record. It is private workspace material and included
in workspace backup.

- Record the last fully adopted version, enabled capabilities, installed component versions,
  verified native client versions and completed migrations. If only one client's migration
  is complete, record that client's state and the in-progress target separately.
- Record managed files with repository-relative or workspace-relative paths, ownership and
  rendered baseline fingerprints. Keep a private baseline for tool-managed files when a
  three-way merge is supported. The baseline represents the exact installed content before
  local modifications. Store no secret values in baselines or manifests.
- Keep project-native files, product repository conventions and user extensions under
  project ownership. Local modifications of managed files are recognized and preserved.
  Managed file ownership is explicit; a directory name alone establishes no ownership.
- A file may belong to the standard, be project-owned, or be generated from a project
  template plus local inputs. Record generated inputs separately from the rendered file.
  Upgrade generation must respect local inputs and reconcile user edits.
- Baseline and migration state are local to the project and must work after relocation.

### Metadata conventions

- Versions use the release number without a prefix. An unregistered installation has a null
  adopted_version. Status is uninitialized, in_progress, failed, or ready. A ready state
  identifies the fully verified adopted version for the enabled capabilities and explicitly
  accepted client scope. The unselected client is deferred and can be accepted later at the
  same version with separate evidence.
- The acceptance_id identifies one initialization or migration, including a same-release
  component change. Acceptance evidence must identify the current target_version and
  acceptance_id before finalization.
- Each managed_files entry identifies a workspace-relative path, ownership (standard or
  generated), component ID, baseline SHA-256 and optional baseline path. Use a logical
  repository mapping for external checkouts when needed.
- The active_migration record contains ID, source, target, checkpoint, status, recovery
  reference and affected paths. A completed_migrations entry contains ID, source, target,
  completed timestamp and evidence references. Record actual per-client and component
  version/status in their respective maps. Keep timestamps and evidence in local metadata.
- Keep a task-local migration report for decisions, conflicts, and verification details.
  The machine-readable state contains its reference and summary; it does not replace the
  task record.

## Upgrade sequence

1. Resolve the selected project, installed version, current target version and enabled
   components. Read the actual state and inspect both clients. For an unregistered project,
   use the initial adoption migration; do not infer an installed version from folder names.
2. Select a supported ordered migration path from the [migration index](migrations/README.md).
   Apply required intermediate migrations in order unless an explicitly supported combined
   migration exists. Omit optional component migrations only when their capability is absent.
3. Produce a read-only report of changed paths, old and new contracts, applicable migration
   steps, pending runtime prerequisites, affected clients and active sessions, local conflicts,
   data transformations, required checks and recovery strategy. A check at an already installed
   version reports drift and pending migrations separately from version availability.
4. Compute a three-way comparison where a baseline exists: installed baseline, current local
   content, proposed rendered content. Apply compatible changes to unchanged managed files;
   preserve local-only changes; merge nonconflicting shared changes; surface overlapping
   changes for reconciliation. A locally deleted or renamed managed file requires examination
   of its consumers. Existing project-owned files and unknown files are preserved.
5. Preserve a recoverable pre-migration snapshot of affected files, metadata, state and
   any transformed data. Verify actual Git and active worktree ownership where relevant.
   Coordinate only sessions affected by the changed mechanisms; native clients may require
   restart. Record the migration attempt and resume checkpoint before mutation.
6. Run each migration's preconditions, transformations and postconditions. Store migration
   images outside the tracked product tree, using local Git metadata for a Git-root workspace. Keep existing
   consumers operational during staged adoption. Retire an obsolete path after all its
   applicable consumers have switched. Update the baseline only for changes actually applied.
7. Run shared checks and each affected native client's checks. Verify local customizations,
   task recovery, access boundaries and the relevant acceptance matrix. A failed or interrupted
   step remains in-progress or failed; retry from the recorded checkpoint after inspecting
   actual state. Do not mark the target installed while required steps are pending.
8. Once complete, record the target version, completed migration IDs, component/client
   verification and final evidence. Refresh local baselines and the workspace documentation.

An explicit upgrade request authorizes applicable local migration work within its scope.
Material conflicts, irreversible actions and external operations follow the project's existing
authorization rules. A fleet overview or check is read-only; each project's upgrade has its
own scope and state.

## Migration contract

Each migration has a stable ID, supported source versions, target version, applicability,
preconditions, ordered actions, verification, failure/resume handling and recovery instructions.
Describe moved/renamed paths, consumers, compatibility and data format transformations
where applicable. Manual and automated migrations follow the same contract.

Migration steps must be retryable. Verify actual source/destination state before repeating a
step or skipping a recorded completion. Record completion only after its postconditions pass.
Provide fixtures for interrupted and repeated application when implementing automated migrations.
An incompatible intermediate state must have a recovery path and a visible status.

Rollback restores the affected configuration and consistent migration metadata from the verified
snapshot when safe. Inspect subsequent local edits and preserve any new project/task state.
A migration that changes data in a way that cannot be reversed must state its forward recovery
procedure and the required preserved source data. Restoring an earlier kit version alone does
not reverse installed migrations.

## Company contract evolution

Company policy and resource contracts have their own owner and may affect several projects.
The project state records the associated company identity and accepted contract fingerprints.
A company change is visible as drift until the project owner reconciles the dependent contracts,
native registrations, access and verification. The central kit version and company contract
acceptance are separate. See [company scope](company.md).

## Cross-project rollout

A central release may be available while projects stay on different adopted versions.
Inspect each project's own record to report current version, available target, pending migrations,
supported clients and outstanding gaps. Validate a candidate release against representative
workspaces before broad adoption. Retain supported prior releases and migration definitions
for projects that have yet to upgrade.

The current kit implements version metadata, scaffold initialization, existing-project adoption,
three-way merge planning, fingerprinted transactions, rollback/resume and explicit acceptance
finalization. The automated migration paths are declared in migrations/registry.json; unsupported
component or release combinations require their documented guided procedure. See [CLI](cli.md).

Supported prior manifests and template baselines are included in releases/ with checksums
so a clean distribution can plan upgrades without private Git history. Preserve these immutable
files when adding a new release. Components have independent ownership and recorded installed
versions; upgrade preserves installed selections and adds only applicable profile defaults or
explicitly requested compatible components.
