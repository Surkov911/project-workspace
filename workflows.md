# Reusable workflow contracts

Project bootstrap establishes the relevant workflow contracts for a destination.
Each selected workflow has a native skill entrypoint in each supported client and
uses shared runbooks and the same evidence and task artifacts. Adapt tracker,
technology, release process, terminology and verification to the actual project.
Small projects may carry these responsibilities within one workflow; split skills
and roles when their complexity or recurring use warrants it.

| Workflow | Contract |
|---|---|
| Task | Identify task and requested outcome, recover state, classify scope/risk, coordinate authorized phases and maintain evidence. |
| Brainstorming | Resolve material requirements and trade-offs using verified facts; record decisions and acceptance criteria. |
| Design | Capture behavior, boundaries, affected consumers, risks and acceptance in a reviewable specification. |
| Writing plans | Convert accepted scope into ordered changes, ownership, dependencies and verification. |
| Debug / systematic debugging | Reproduce or collect reliable evidence, trace the root cause and verify the scoped correction. |
| Investigation | Reconstruct observed behavior and impact from code and permitted data; preserve durable technical findings. |
| Audit | Define coverage and evidence, inspect relevant lifecycle/consumers and report grounded findings. |
| TDD | Apply test-first development when requested or required by repository practice. |
| Verification | Demonstrate acceptance through normal entrypoints and appropriate regression checks; record observed revisions and results. |
| Review | Independently challenge implementation, lifecycle coverage, consumers, risks and acceptance in proportion to scope. |
| Check docs | Keep shared facts, published contracts, instructions and both client counterparts synchronized. |
| Task finish | Execute authorized handover, verify actual remote state and preserve pending conditions for resume. |

The full lifecycle for a development task is intake, analysis, design and planning where
needed, implementation, acceptance verification, risk-appropriate review, documentation,
and authorized handover. An investigation or design-only request follows its applicable
subset. Existing authorization carries forward within scope. Keep unresolved material
decisions and external-write approval conditions in the task record. Review and acceptance
verification remain distinct responsibilities when both are required.
