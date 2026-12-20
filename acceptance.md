# Acceptance and maintenance

## Acceptance evidence

Record PASS, FAIL, PENDING or N/A with evidence and reason for each applicable item. Run real
native checks where possible; synthetic fixtures establish implementation behavior only.

| Area | Expected evidence |
|---|---|
| Company scope (if selected) | Company and project identities explicit; company initialization preserves children; project contracts and resource dependencies correctly scoped and checked |
| Workspace identity | Actual roots, Git topology, remotes and base/release branches established |
| Native startup | Fresh Codex and Claude Code sessions independently discover their intended project, instructions, skills and tools |
| Instruction scope | Both clients resolve actual repository/worktree standards and matching path rules; relative links work |
| Context budget | Compact eager instructions, indexed detail, measured startup where supported |
| Shared knowledge | Docs index and memory links valid; one authoritative home per rule; both clients read and update common memory |
| Task isolation | Two independent tasks can coexist; explicit selection and separate worktrees where needed; state records identify correct revisions and next action |
| Client switching | A task can resume from its recorded state in either client; checks, approvals and local commits remain visible |
| Repository safety | Verify actual Git root, source, target and diff before mutation/publication; preserve tracked files and unrelated local changes |
| Native roles and skills | Equivalent functional responsibilities and artifact contracts; selected-client model/tool capabilities checked |
| Hooks and permissions | Shared fixture tests pass; fresh-session native event delivery, arguments, trust and blocking decisions verified |
| Credentials and access | Secret-free config and output; authenticated reads and proper access classes verified; write paths respect user authorization |
| MCP runtime | Needed registrations, allowed tools and pinned runtime dependencies verified in each client |
| Documentation | Shared instructions, runbooks, repository standards, published contracts and indices agree |
| Transfer (if selected) | Archive plan, checksums, synthetic restore and separate real restore evidence; relocatable native paths and recoverable worktrees |
| Versioned upgrades | Installed version and component ownership recorded; migration path, local edit preservation, repeatability, recovery and client checks verified where applicable |
| Legacy migration | Actual callers switched; counterpart gap list resolved or explicitly pending; original data recoverable |

An explicitly selected-client acceptance records readiness for the verified client and
preserves the other client as deferred. Dual-client readiness requires both sets of checks.
Record partial results in project-local evidence and bind final acceptance to the current
`target_version` and `acceptance_id` reported by the CLI. Keep pending real environment checks
visible. Avoid testing live destructive or production-write
operations to establish policy behavior.

## Transfer boundaries

Separate original Git checkouts/local branch history, project configuration/docs/memory,
encrypted credential backup, selected personal preferences and client history. Exclude reproducible
dependencies, graph caches and linked task worktree directories when the archive can recover them
from recorded state and branch history. Inspect uncommitted or detached worktrees before omission.
Respect tracked dependency files. Restore into a new path, validate archive integrity, repair
native paths and links, install locked dependencies and recover the needed task worktrees.
Keep authentication and personal settings private. Test partial failures and resumable restore.

## Maintenance

When updating a project rule, shared tool, workflow or role, identify and update its consumers
in both clients in the same task. For a staged migration, record the remaining counterpart
adaptation and verify it before declaring parity. Where the change is reusable, propose updating
this central versioned standard and the corresponding template; retain project-specific details
inside the project. Record evidence and update notes so other projects can evaluate upgrades.

For a new release, follow the [versioning and upgrade contract](versioning.md).
The installed workspace remains self-contained.
