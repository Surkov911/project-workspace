# Example API repository

Fictional service: exposes the product API. Domain behavior belongs in the domain module;
transport handlers validate inputs and call the application service. Use the actual
repository's module conventions and reference feature when creating a new module.

Read the workspace's root instructions and docs/runbooks/engineering-standards.md.
Apply shared repository path scopes that match the affected source. Trace changes to
API contracts through all configured consumers.

## Verification

Use the repository's documented build and test commands, including the contract tests
when API behavior changes. Record the checked branch and commit. Update the product API
documentation when contracts change.
