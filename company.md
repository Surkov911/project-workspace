# Company and project hierarchy

There are two supported project layouts. The company scope is optional.

```text
~/Dev/
  project-workspace/            # central reusable kit
  example/                      # standalone project workspace
    backend/                    # product repository
    frontend/
  example-company/                        # company workspace
    AGENTS.md
    CLAUDE.md
    .agents/skills/
    .claude/skills/
    docs/
      runbooks/company-policy.md
      reference/projects.md
      reference/company-resources.md
      ideas/
      tasks/                    # company work only
    bin/
      memory/
      workspace-standard/       # company's own installed state
      ...                       # optional shared tools, credential wrappers, MCP runtimes
    application/                     # independent project workspace
      AGENTS.md
      CLAUDE.md
      bin/
      docs/
      backend/                  # its own repositories
    platform/                   # independent project workspace
    directory/                      # independent project workspace
```

Company directories contain projects, organizational documentation, ideas, memory,
shared working agreements and optional common tools. A company root needs no Git repository.
A direct child directory is a project candidate when inspecting company scope, regardless of whether
it contains any product Git repositories yet. The default project is a container with nested Git
checkouts; it is never necessary to initialize Git at the project workspace root.

## Ownership

| Level | Owns |
|---|---|
| Central kit | Reusable components, native adapters, templates, migrations and releases |
| Company | Shared policies, project catalog, company-level tasks, ideas, credentials/resource ownership and approved shared tools |
| Project | Native client configuration, installed-version state, project memory, task workflow, repository map, contracts, selected company resource registrations |
| Repository | Product code, tracked instructions, technology-specific standards, tests and published docs |

A company-level session may coordinate multiple projects. Explicitly choose affected projects
and preserve their own task records and Git roots. Keep company memory distinct from project
memory. A company work item may reference project tasks; project records remain authoritative
for the changes they own.

## Initialization

```sh
python3 ~/Dev/project-workspace/bin/workspace.py inspect ~/Dev/example-company --scope company
python3 ~/Dev/project-workspace/bin/workspace.py init ~/Dev/example-company --profile company
python3 ~/Dev/project-workspace/bin/workspace.py init ~/Dev/example-company --profile company --apply
python3 ~/Dev/project-workspace/bin/workspace.py init ~/Dev/example-company/application
python3 ~/Dev/project-workspace/bin/workspace.py init ~/Dev/example-company/application --apply
```

These are example commands; use actual project paths and reconcile existing conflicting files.
Company initialization creates only company scope. It never initializes or changes child
projects. For a new project, the nearest registered ancestor company is recognized through its
installed metadata. The project receives explicit relative links to the company policies and
resource catalog, even when a nested Git root means native ancestor instructions are not loaded.
The project records the company identity and contract fingerprints in its private state.
A project that existed before the company was initialized remains independently configured;
check reports the unadopted association for explicit reconciliation. Use the upgrade plan with
--accept-company after reviewing the current company contract.

The company profile does not initialize a Git repository or automatically register services.
It can host its own administrative Git repository if explicitly chosen later, while retaining
separate product Git repositories in projects.

## Shared tools and MCP

Register a company-owned tool or MCP integration once in the company resource catalog, with
its stable interface, version, credential provider/item, access class, permitted project
consumers and verification. Keep the implementation and its dependencies under the company's
bin/ as appropriate. A project opts in to the needed resource through its native configuration;
the registration may call a company launcher via a verified absolute path materialized from
the company root. The project stores the dependency and rebuild/relocation procedure in its
inventory. An independently portable project may instead install a selected version locally
when the resource contract allows it.

Directory membership grants no new service permissions. Credential and environment boundaries
are derived from the actual company and project policy. Company configuration and project
configuration remain separate; the shared resource catalog is accessible on demand.

Company contract changes are detected by project check and require reconciliation of affected
native configuration, project acceptance and resource dependencies. The central kit version
and the company contract fingerprint evolve independently. Moving the company with its projects
preserves relative associations. Moving an associated project elsewhere requires re-establishing
its company reference or explicitly detaching it.

Current implementation scaffolds the company and project metadata, policy/resource documents,
native entrypoints and company drift checks, and supports adoption and explicit company contract
reconciliation. Automated registration of individual company MCPs and shared tools belongs
to later component-specific migration work.
