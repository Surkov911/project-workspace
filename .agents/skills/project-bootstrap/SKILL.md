---
name: project-bootstrap
description: Initialize or align a development project's AI environment for Codex and Claude Code against the shared project workspace standard.
---

# Project bootstrap

Use the project-neutral [workspace standard](../../../README.md), located in
the standard package under the development directory. Resolve that package
before applying the skill to a selected project elsewhere.

1. Resolve the explicit scope (company or project), root and requested mode (new, existing,
   check, or upgrade). For company or company-owned projects, read company.md and establish
   the company association before project initialization.
2. Read architecture.md, deployment.md, acceptance.md, versioning.md, the component catalog and the starter template index.
3. Inventory the real project against the applicable capability profiles. Resolve the
   installed standard version and target for existing projects, including unregistered
   workspaces. In check mode, return evidence, gaps, version availability and migration
   applicability without changing project files. Select compatible shared components using
   project needs; isolate project-specific integrations and credentials. Use the documented bin/workspace.py
   inspect and check commands when applicable.
4. For a new or unregistered project, follow the corresponding deployment sequence. Use
   project-specific evidence to fill templates, preserve existing user decisions, and
   record progress and outstanding work in the destination's own migration record.
   For a new project (a container of product repositories), run the CLI init plan before applying
   the scaffold. For an unregistered existing workspace, run adopt without --apply, reconcile
   preserved project-owned paths, and apply the selected migration.
5. For an upgrade of an installed project, follow the versioning contract and ordered
   migration registry. Preserve local customizations and record the migration state.
6. Implement common procedures and native client entrypoints according to the actual
   requested scope. Verify the two clients independently, or report the selected-client
   status and precise counterpart handover if a staged rollout is requested.
7. Run the applicable acceptance checks and report observed evidence, adopted version
   and remaining gaps. Use finalize only with recorded passing acceptance evidence.
   Keep the resulting project self-contained except for declared company resource dependencies.

Use this skill's native entrypoint when available. If starting from the destination
workspace where it is not installed, explicitly read this file and the shared guide.
