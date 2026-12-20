# Initial adoption of workspace standard 0.1.0

- ID: adopt-0.1.0
- Source: unregistered workspace (any existing arrangement)
- Target: 0.1.0
- Status: available as a guided manual migration
- Applicability: existing development workspaces selected for adoption
- Prerequisites: project ownership, inventory of actual files, active tasks, supported clients,
  repository topology, existing policies, memory and credential references

## Actions

1. Follow the existing-project sequence in [deployment](../deployment.md).
2. Record the selected capabilities and explicit ownership of changed files. Preserve original
   contents, task records and credentials according to the project's recovery procedure.
3. Establish the installed state from the [template](../templates/standard-state.json).
   Keep the target and adoption migration in progress until verification completes.
   Capture baseline fingerprints for the standard-managed files that were actually adopted.
4. Verify applicable shared and native [acceptance checks](../acceptance.md). Record evidence
   and any staged client migration. Mark 0.1.0 adopted and this migration complete only after
   all required checks for the selected client scope pass.

## Retry and recovery

Resume from the recorded project migration checkpoint. Recheck files and actual consumers
before performing an incomplete step. Restore affected configuration from the private
pre-migration snapshot when safe, or reconcile subsequent changes before restoring. Preserve
new task state, existing project knowledge and original repository history throughout.
