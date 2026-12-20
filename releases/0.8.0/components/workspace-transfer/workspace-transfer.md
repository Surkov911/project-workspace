# Private workspace transfer

The optional transfer component creates a private local archive of a selected initialized
project or company workspace. It includes shared documentation, memory, local task records,
native configuration, component state and original Git checkouts with their local Git objects
and refs.

## Plan and create an archive

Close active development operations affecting the selected files. Place the archive outside
the workspace:

```sh
python3 bin/transfer/workspace-transfer.py backup --archive ../private-workspace.tar.gz
python3 bin/transfer/workspace-transfer.py backup --archive ../private-workspace.tar.gz --apply
```

Review the plan, excluded paths, linked worktrees and conflicts. The archive omits linked
worktree directories and corresponding Git registrations, while retaining original repository
Git history. Dirty or detached linked worktrees require an explicit user decision before
omission. Preserve desired changes in local branch history or other approved recovery data;
do not omit them merely to clear a conflict. Use --omit-worktree RELATIVE_PATH only after
that decision. Active Git locks and workspace migration transactions block backup.

Rebuildable directories and caches are omitted unless an actual Git checkout tracks files
inside them. The plan reports retained tracked content. Known credential directories and
environment secret files are excluded from the working-tree archive; use --exclude for other
project-specific sensitive material. Git objects and private workspace documents may themselves
contain private or historical data. Treat the whole archive and checksum as private. The tool
does not export OS keyrings, client login/session history or global personal settings. Use
approved separate credential and personal-profile transfer procedures where applicable.

The manifest records included paths, file identities and SHA-256 checksums. Archive creation
uses a separate temporary file before publishing the local archive and its checksum sidecar.
A concurrent file modification detected during copying blocks completion.

## Restore

Use the same kit or the exported project's transfer command. First preview the operation:

```sh
python3 bin/transfer/workspace-transfer.py restore --archive ../private-workspace.tar.gz --destination ../restored-project
python3 bin/transfer/workspace-transfer.py restore --archive ../private-workspace.tar.gz --destination ../restored-project --apply
```

The restore requires the checksum sidecar, validates the archive's member paths, types and
manifest, verifies copied file checksums, and extracts into a temporary directory before
moving it to a new destination. An existing destination is refused. Relative symlinks within
the workspace are preserved; unsupported symlink creation or incompatible platform paths
fail the restore without replacing an existing directory.

After restore, review the reported Git reconciliation and old-root native configuration/task
paths. Re-establish the selected credential providers, replace obsolete absolute native
references using actual client configuration, reinstall locked runtime packages, and rebuild
optional graph caches. Recreate required linked worktrees from their recorded local branches
and task state. Start both native clients and verify the applicable workspace acceptance
checks. The archive restore establishes transferred file integrity; native and external
service readiness are separate verified steps.
