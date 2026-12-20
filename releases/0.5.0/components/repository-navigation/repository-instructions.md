# Repository instructions and lifecycle

Identify each actual original checkout and task worktree with Git metadata. Maintain private
repository-specific standards in docs/repository-rules/<original-checkout-relative-path>/AGENTS.md.
For a repository at services/example, the canonical file is
docs/repository-rules/services/example/AGENTS.md. Copy and adapt the repository template only
after reading the repository's existing instructions, representative code and documented
conventions. Existing tracked or local instruction files retain ownership.

For a missing instruction entrypoint, run the helper from the workspace:

```sh
python3 bin/repositories/prepare-instructions.py services/example
python3 bin/repositories/prepare-instructions.py services/example --apply
```

It recognizes independently named linked worktrees through the Git common directory, reports
the canonical original-relative path, preserves existing AGENTS.md and CLAUDE.md, and exposes
missing instructions through relative links on Unix-like systems or managed copies on Windows.
Use --mode copy where symlink permissions are unavailable. Managed copies include a source
fingerprint and refresh only if their content has not been locally edited. The local Git exclude
file protects newly created links. Prepare only the selected checkout. If native instructions
are intentionally different, reconcile the shared obligations with their owners.

For each new or existing repository, record ownership, purpose, actual Git root, base/release
branches, dependencies, build/lint/test commands and publication boundaries in the project
inventory and repository-specific conventions. Path-scoped rules apply to all matching
repository-relative paths before analysis, design, edits, tests and verification. Review
newly introduced paths and consumers when scope changes.

Repository-level instructions should include the applicable links from the actual checkout,
including worktree use. Published code conventions and contracts remain in repository docs.
Private workspace rules and task evidence remain in the workspace.
