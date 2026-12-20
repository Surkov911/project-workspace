# Component catalog

Components are reusable, versioned units. Their manifests declare file destinations,
dependencies and private paths. The catalog declares supported workspace scopes. The
installer composes the selected profile's default components and explicit options. Existing
project-owned files and local customizations are preserved through adoption or migration.

| Component | Availability | Project-specific inputs |
|---|---|---|
| core | Project | Name, purpose, repository map and task conventions |
| company-core | Company | Shared policies, resource catalog and project ownership |
| engineering-workflows | Both | Actual project workflow, verification and approval rules |
| repository-navigation | Project | Actual repository instructions and paths |
| workspace-diagnostics | Both | Applicable instruction budgets |
| agent-roles | Both, optional | Runtime model choices, delegation and permissions |
| credentials | Both, optional | Credential provider configuration and item references |
| database-dbhub | Both, optional | Database role, environment, driver, runtime lock and MCP registrations |
| code-graph | Both, optional | Verified installed runtime, native registration, cache and index ownership |
| workspace-transfer | Both, optional | Archive destination, explicit exclusions, linked worktree decisions and restore checks |
| workspace-policy | Both, optional | Local Git and edit rules, native hook trust |

Universal components must work without another project's source tree. Avoid importing
specific tracker IDs, service addresses, branches, models, domain flows or service credentials.
Use explicit destination inputs and documented extensions. Native format adaptations belong
in their client-specific entrypoints.

DBHub 2.2.0 is pinned but the public npm registry could not be resolved from the development
environment. Its runtime lockfile and connection verification must be completed when installing
the optional component. Existing project-specific runtime packages remain independent.
