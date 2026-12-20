# Migration registry

A migration records a transition of an installed workspace. Use the source version in
the workspace's installed state and select a supported path. A new workspace initializes
directly from the chosen release and records it after acceptance.

| Migration ID | Source | Target | Applies to | Definition |
|---|---|---|---|---|
| adopt-0.1.0 | unregistered | 0.1.0 | Existing workspaces | [Initial adoption](adopt-0.1.0.md) |
| 0.1.0-to-0.2.0 | 0.1.0 | 0.2.0 | Adopting the core scaffold capabilities | [Core scaffold migration](0.1.0-to-0.2.0.md) |
| 0.2.0-to-0.3.0 | 0.2.0 | 0.3.0 | Standalone projects and optional company association | [Company scope migration](0.2.0-to-0.3.0.md) |
| 0.3.0-to-0.4.0 | 0.3.0 | 0.4.0 | Core and company-core workspaces | [Recoverable migration](0.3.0-to-0.4.0.md) |
| adopt-0.4.0 | unregistered | 0.4.0 | Existing selected workspaces | [Recoverable adoption](0.3.0-to-0.4.0.md) |
| 0.4.0-to-0.5.0 | 0.4.0 | 0.5.0 | Portable core, company and optional components | [Component migration](0.4.0-to-0.5.0.md) |
| adopt-0.5.0 | unregistered | 0.5.0 | Existing selected workspaces | [Component adoption](0.4.0-to-0.5.0.md) |
| 0.5.0-to-0.6.0 | 0.5.0 | 0.6.0 | Optional transfer and code graph, retained components | [Portable tools migration](0.5.0-to-0.6.0.md) |
| 0.6.0-to-0.7.0 | 0.6.0 | 0.7.0 | Optional workspace policy | [Policy migration](0.6.0-to-0.7.0.md) |
| 0.7.0-to-0.8.0 | 0.7.0 | 0.8.0 | Native discovery diagnostics and registration fixes | [Pilot refinements](0.7.0-to-0.8.0.md) |
| 0.8.0-to-0.8.1 | 0.8.0 | 0.8.1 | Windows path and line ending portability | [Portability fixes](0.8.0-to-0.8.1.md) |
| 0.8.1-to-0.9.0 | 0.8.1 | 0.9.0 | Acceptance evidence binding | [Acceptance stabilization](0.8.1-to-0.9.0.md) |
| 0.9.0-to-1.0.0 | 0.9.0 | 1.0.0 | Selected-client acceptance and task diagnostics | [Client acceptance](0.9.0-to-1.0.0.md) |
| adopt-0.6.0 | unregistered | 0.6.0 | Existing selected workspaces | [Portable tools migration](0.5.0-to-0.6.0.md) |

For a later release, append a migration definition using the [template](../templates/migration.md) and the contract in
[versioning](../versioning.md). Preserve migration definitions for supported source releases.
Record each applicable migration result in the destination project.

The machine-readable registry lists the supported automated direct and combined paths.
Version 1.0.0 supports transitions from 0.2.0, 0.3.0, 0.4.0, 0.5.0, 0.6.0, 0.7.0, 0.8.0, 0.8.1 and 0.9.0 through the cumulative
core contract, with component-specific file selection. For 0.2.0
installations, the explicitly supported combined transition applies the cumulative core changes
and records the ordered migration IDs after acceptance.
