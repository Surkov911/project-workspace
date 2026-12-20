# Deployment and migration

## 1. Inventory and select the project profile

Use the [inventory template](templates/inventory.md). Identify the workspace root and whether
it contains one repository or several, tracked and private files, product technologies, existing
conventions, CI and release branches, tracker, environments, access classes, native client versions,
skills, hooks, agents, MCP connections, memory, task state, transfer tools and current active work.
Collect configuration structure and credential item names only. Never print or copy secret values.
Verify actual code and configuration before adopting rules.

## 2. New project

If the destination belongs to a company, establish its scope using the [company guide](company.md)
before initializing the project. A registered ancestor company supplies its shared contract links.

1. Establish an independent project workspace root and the intended product repositories inside it. Decide which parts are private workspace
   material and which belong in the product repository or team-facing documentation.
2. Instantiate the [starter templates](templates/README.md) from the inventory. Write concise root
   AGENTS.md and CLAUDE.md and the shared docs index, repository map, memory index and state template.
   Choose native language-specific build, lint and test conventions from the actual technology.
3. Define the task lifecycle and authorization points. Use a local task ID if there is no tracker.
   Define branches, verification commands, PR/MR target and release route using actual project needs.
4. Add native skills and roles for selected workflows. Define shared procedures once in runbooks.
   Keep both native entrypoints equivalent in behavior. Add repository and path-scoped instructions
   when product conventions require them.
5. Install selected tooling from verified implementations. Parameterize workspace-specific values,
   access names and targets; keep project-local configuration and locked dependencies.
   Use PROJECT_DIR and native startup. Add client-specific adapters around shared implementations.
6. Configure credential references and actual read/write boundaries. Verify access through configured
   connections; use synthetic data for policy tests. Establish native permissions and necessary
   server-side protections. Validate the actual MCP startup for both clients.
7. Establish private backup and restore boundaries proportional to the workspace. Verify relocation,
   links and native startup in a separate test location if transfer is a supported capability.
8. Complete [acceptance](acceptance.md). Initialize the installed standard state from the
   [template](templates/standard-state.json), record the adopted version, managed files and
   verification, and link it in the project inventory.

## 3. Existing project

Apply the [initial adoption migration](migrations/adopt-0.1.0.md) for an unregistered workspace.

1. Produce a read-only inventory and a gap table against the architecture and acceptance checks.
   Mark each item keep, adapt, consolidate, introduce, retire or not applicable. Record evidence,
   dependent tasks and clients, risks, proposed destination and verification method.
2. Preserve existing user decisions, tracked instructions, repository history, uncommitted work,
   task records and access restrictions. Identify active sessions and owners of current worktrees.
   Establish a recovery copy of configuration and data affected by a migration; handle credential
   backups separately through authorized encrypted transfer.
3. Reconcile authoritative facts and choose a single home for each. Move durable project knowledge
   into shared docs, collapse duplicate procedures, and reconcile memory before changing either
   client's memory discovery. Preserve original materials until the migrated consumers work.
4. Prepare native project instructions, repository scopes and task isolation. Recover existing task
   states using evidence. Derive worktree identities from Git. Replace shared active-task pointers
   with explicit task selection. Preserve valid task decisions and approvals.
5. Consolidate portable tools and dependency packages under bin/. Classify shared policy and
   native event adapters separately. Add synthetic regression fixtures for changed policies,
   wrappers, and restoration paths. Resolve absolute machine paths from the actual workspace root.
6. Migrate one client per bounded step where necessary, retaining the operational other client.
   Verify native startup and all affected workflows. Maintain a counterpart handover with precise
   remaining paths, contracts and checks. A migration of one client is a valid intermediate state.
7. Migrate the second client against the common contracts, verify independent operation, then
   audit all references and retire superseded mechanisms only when their consumers have switched.
   Reconcile live graph daemons/caches and duplicated packages before removing obsolete data.
8. Run the acceptance checks and record evidence. Check active tasks can resume without losing
   state. Verify private files remain excluded from product diffs and that publication approvals
   continue to apply. Record remaining gaps with responsible owner and next action.

Each phase is resumable from its migration record. Avoid copying project-specific scripts wholesale:
extract and parameterize a verified component, then validate it against the destination.
Only modify the selected workspace. Cross-project rollout and external publication retain their
own authorization boundaries.

## 4. Repeatable rollout mechanism

The current reusable mechanism provides the guide, templates and [CLI](cli.md).
The project-neutral scaffold and migration assistant supports these operations:

- Inventory / check — discover real layout and report evidence, missing and conflicting components.
- Initialize — create an explicitly selected new workspace with the chosen profile and native adapters.
- Adopt — preserve existing project-owned content, introduce missing components and record review requirements.
- Upgrade — compute a per-file change plan using the installed baseline, preserve local changes,
  and apply compatible updates with a recoverable backup and verification report.
- Resume / rollback — recover interrupted migration transactions and preserve subsequent user edits.
- Finalize — record adoption after verified native and project acceptance.

Follow the [versioning and upgrade contract](versioning.md), including release metadata,
ordered migrations, managed-file baselines and the installed-version record. The implementation should keep
project-specific configuration in the destination, resolve roots dynamically, be retryable, and
support a read-only mode. Re-running it must preserve user edits and active tasks. A conflict
requires reconciliation rather than silently replacing existing content. Validate additional components on small project containers with one product repository and larger
containers with several. Retain project-specific sections as explicit inputs.
