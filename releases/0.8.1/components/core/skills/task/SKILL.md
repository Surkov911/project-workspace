---
name: task
description: Start, resume or inspect a project task using explicit task identity and durable task-local state.
---

# Task workflow

Read the workspace instructions, inventory, relevant product documentation and repository rules.
Resolve the requested task ID or assign a local identity where no tracker is configured.
Find its task state under docs/tasks/YYYY-MM/KEY/state.md; reuse the original month and
record the actual requested deliverable, scope, acceptance criteria and repository revisions.

For new independent tasks, follow the project's branching and worktree conventions.
Read actual Git identity and inspect existing changes before editing. Different concurrent
tasks use separate worktrees when they affect the same original repository.

Use the task template for durable state. Record decisions, approval boundaries, relevant files,
running work, actual verification results and the next action. Plan complex changes before
implementation, verify acceptance using normal project checks, and maintain shared and published
documentation when behavior or contracts change. Use the project's authorization to govern
external publication and handover.

On resume, reconcile the recorded state with actual files, Git, running jobs and approved
scope. Continue the first incomplete authorized action. Recover explicit task identity after
compaction, restart or switching between Codex and Claude Code.
