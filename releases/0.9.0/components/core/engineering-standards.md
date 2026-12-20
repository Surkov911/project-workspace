# Shared engineering standards

Apply these general engineering practices to the actual problem, language, framework and
repository conventions. The project and repository define concrete module boundaries,
technology choices, mandatory checks and exceptions.

## Design and structure

- Establish current behavior and the underlying invariant before choosing a solution. Use
  SOLID, DRY, KISS and YAGNI where they help resolve design trade-offs.
- Verify real code, contracts, callers and downstream consumers before changing a flow.
  Design for supported inputs and configurations, including older data, retries, concurrency
  and partial failures when those conditions apply.
- Put behavior in its correct owning module. Maintain established architecture and reference
  implementations. Preserve valid existing behavior while correcting the required structure.
- Reuse existing domain representations, services, types and interfaces when they satisfy
  the invariant. Introduce abstractions when they simplify real responsibilities or
  repeated behavior. Keep changes scoped to the agreed outcome.

## Implementation

- Write human-readable code with meaningful names and straightforward control flow.
  Avoid duplication, needless indirection and dead code. Follow the language's idioms,
  module conventions, typing and error contracts.
- Keep boundary validation and authorization at the responsible owner. Propagate known
  errors through the applicable interface contract. Make external dependencies, partial
  operations and state transitions explicit when they affect correctness.
- Preserve API/data compatibility and migration behavior according to the accepted scope.
  Do not leak credentials or private task context into code, product documentation or logs.
- Keep related code, tests and published documentation consistent.

## Verification and review

Use the repository's actual normal build, lint, test and typecheck commands. Establish the
original behavior or failure with evidence, add regression coverage when existing coverage
would miss the changed contract, and record actual checks and remaining gaps. Review
affected entrypoints, ownership, consumers and failure cases. Keep risk-dependent independent
verification or review consistent with the project's accepted process.

## Repository-specific standards

Read the actual repository standards before analysis or design, including path scopes and
relevant reference modules. Record concrete framework/module conventions, formatting,
naming, type and test practices in repository documentation and its applicable AI rules.
Adapt these common principles to project architecture and team decisions; do not impose
a framework, branch strategy, tracker or infrastructure from another project.
