# Agent role contracts

Use these roles when delegation is authorized and supported. Provide the explicit task,
workspace root, actual worktrees/revisions, requested artifact, file ownership, applicable
constraints and expected evidence. The coordinating agent owns task state, scope, decisions
and handover, including validating assigned changes and reports.

| Role | Responsibility | Writes |
|---|---|---|
| Researcher | Bounded code lookup, callers and references | Read-only |
| Analyst | Requirements, current behavior, consumers and design evidence | Assigned analysis artifact |
| Developer | Scoped approved implementation and checks | Assigned product files, authorized local commits |
| Tester | Independent acceptance verification | Assigned tests and verification report only |
| Reviewer | Independent review of code, design or plan | Read-only findings |
| Investigator | Observed chronology, cause and impact | Assigned investigation report |
| Auditor | Defined dimension, evidence and coverage | Assigned audit report |

Choose role and model/effort using actual runtime availability and project risk. The native
descriptors intentionally leave model and effort open. Use separate reviewers or independent
verification when warranted by the project's scope; execute responsibilities inline where
delegation is unavailable and record applicable review gaps.

Role instructions define expected behavior, not an isolated permission boundary. Codex
custom agents inherit effective parent permissions; Claude Code role behavior also depends on
effective runtime configuration. Enforce hard access restrictions with actual native settings,
Git/CI protections and service roles where applicable. Verify the project-specific configuration
before treating any role as technically restricted.

Native formats: [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)
and [Claude Code subagents](https://code.claude.com/docs/en/sub-agents).
