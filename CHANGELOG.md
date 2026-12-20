# Release history

## 1.0.0 — 2026-12-21

- Support explicit single-client acceptance while retaining the dual-client default.
- Record deferred client status, accepted client scope and evidence; allow counterpart acceptance later at the same installed version.
- Show individual client status in fleet overview and recognize legacy localized task status headings.
- Clarify the native Codex project-policy entrypoint for nested Git repositories.
- [0.9.0 to 1.0.0 migration](migrations/0.9.0-to-1.0.0.md).

## 0.9.0 — 2026-12-20

- Bind acceptance evidence to the current release and unique initialization or migration ID.
- Reject stale or copied acceptance documents, including after same-release component upgrades.
- Recheck the evidence file before finalization and validate its JSON structure.
- Document actual native discovery and cross-platform CI evidence and preserve pending client checks.
- [0.8.1 to 0.9.0 migration](migrations/0.8.1-to-0.9.0.md).

## 0.8.1 — 2026-12-20

- Use portable Markdown paths for company links and user-scoped bootstrap instructions.
- Preserve consistent CRLF line endings during migration and detect locally edited managed copies.
- Restore relative symlinks using native path syntax on Windows.
- Run Python 3.9 checks on Ubuntu 24.04 and publish the official installation URL.
- [0.8.0 to 0.8.1 migration](migrations/0.8.0-to-0.8.1.md).

## 0.8.0 — 2026-12-20

- Diagnose native Codex project config and individual hook trust, without a model turn.
- Validate local policy before registration, preserve unchanged settings, and replace changed settings atomically.
- Cover multiline commands, quoted shell punctuation and PowerShell Git executable paths.
- Preserve optional components, local policies and unfinished acceptance state during upgrades.

## 0.7.0 — 2026-12-19

- Optional shared workspace policy and native hook registration for Codex and Claude Code.
- Versioned migration from 0.6.0 and cumulative supported sources.

## 0.6.0 — 2026-12-19

Bootstrap discovery, optional workspace transfer and code graph.

- User-scope project-bootstrap installer with ownership fingerprints, read-only plans and safe refresh for Codex and Claude Code.
- Overview command for registered project/company versions and optional drift checks across a development directory.
- Optional workspace-transfer component with private archive planning, Git history preservation, explicit linked-worktree omissions, checksums, safe restore and relocation reporting.
- Optional Codebase Memory MCP launcher with workspace-specific cache and allowed-root settings.
- Added portable company/project archive, bootstrap, graph-launch and 0.5.0 upgrade fixtures; all 40 local regression tests passed. The installed Codebase Memory runtime version check passed without starting the server. Actual DBHub dependency retrieval continues to be blocked by DNS; live external/client checks remain separately pending.
- [0.5.0 to 0.6.0 migration](migrations/0.5.0-to-0.6.0.md).

## 0.5.0 — 2026-12-19

Portable components and public distribution preparation.

- Added optional company/project component composition with explicit selection and preservation of existing installed components.
- Added portable engineering workflow skills, shared code standards, repository instruction templates and Git-worktree preparation, optional native agent roles, and local task/instruction diagnostics.
- Added optional environment/keyring/command credential provider and DBHub 2.2.0 adapter with explicit access modes. Public npm DNS blocked lockfile creation and real DBHub startup remains pending.
- Windows-compatible migration locking, portable recorded paths, managed repository instruction copies and native Node entrypoint selection. Linux/Windows CI is prepared but not yet executed.
- Included checksum-verified prior release source snapshots, collective test/validation entrypoint, public README, examples, MIT license, contributor guidance and cross-platform CI workflow.
- All 29 local regression tests and component checks passed. Codex discovered all 12 generated project skills and the root instructions; native Claude strict validation accepted all generated skills and seven roles. Authenticated Claude startup remains pending.
- [0.4.0 to 0.5.0 migration](migrations/0.4.0-to-0.5.0.md).

## 0.4.0 — 2026-12-19

Recoverable adoption and upgrade engine.

- New default project topology is a workspace container for zero, one or several product repositories. A root product-repository profile is retained only for explicit legacy compatibility.
- Adopt preserves existing differing files and links under project ownership and creates missing core files without overwriting them.
- Upgrade compares the released source template, rendered baseline and local changes; the supported combined 0.2.0 to 0.4.0 and direct 0.3.0 to 0.4.0 paths retain project modifications.
- Local transaction journals support pre-mutation snapshots, interrupted forward and reverse resume, and rollback with drift checks. Finalization requires explicit acceptance evidence.
- Company association and contract reconciliation are supported with explicit --accept-company on upgrade.
- All 19 CLI and migration tests passed, including private Git-root rollback. An existing local multi-repository workspace was inspected in read-only adoption mode. Native v0.4.0 Codex instruction and skill discovery passed; Claude verification remains pending.
- [0.3.0 to 0.4.0 migration](migrations/0.3.0-to-0.4.0.md).

## 0.3.0 — 2026-12-19

Optional company scope and hierarchical project initialization.

- Added company profile, project catalog, shared policies, resource contracts, ideas and company-level state without requiring a company Git repository.
- Company inspection treats child directories as project candidates rather than product repositories.
- New projects under an initialized company record its relative association and explicit policy/resource links. Existing environments require reconciliation before association.
- Check detects company contract drift and lost associations. Company and project state remain separate.
- Two company hierarchy fixtures added; all eight CLI tests pass. Native Claude verification and full company resource registration remain pending.
- Guided [0.2.0 to 0.3.0 migration](migrations/0.2.0-to-0.3.0.md).

## 0.2.0 — 2026-12-19

Core scaffold and read-only inspection.

- Implemented inspect, init (plan/apply), and check commands with JSON output.
- Added profile metadata, a core component manifest, common task skill, installed baselines and private Git exclusions.
- Existing differing files and symlink paths block initialization before mutation. Identical partial initialization can resume.
- Added guided [0.1.0 to 0.2.0 migration](migrations/0.1.0-to-0.2.0.md).
- Synthetic single- and multi-repository checks passed. Native Codex root instruction and task-skill discovery passed; isolated Claude startup remains pending because authentication failed.

## 0.1.0 — 2026-12-19

Initial project-neutral initialization kit derived from validated multi-repository workspace practices.

- Shared workspace ownership, native Codex and Claude Code integration, project profiles,
  task isolation and memory.
- New-project and existing-project deployment procedures, native project-bootstrap skill,
  starter templates and acceptance checks.
- Explicit release and upgrade contract, installed-version metadata and migration registry.
- [Initial adoption migration](migrations/adopt-0.1.0.md) for unregistered workspaces.
- Real dual-client rollout, immutable release packaging and automated migration execution
  remain to be validated or implemented.
