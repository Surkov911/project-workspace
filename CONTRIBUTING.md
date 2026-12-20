# Contributing

Suggestions, bug reports and pull requests are welcome.

1. Explain the problem, expected behavior and affected platform or component in an issue or PR.
2. For code changes, work in a separate branch or fork. Follow the shared engineering standards
   and preserve project-specific inputs, existing file ownership, secrets and compatibility.
3. Add or update focused tests for the actual behavior. Run the same checks maintainers run:

   ```sh
   python3 bin/test.py
   ```

   On Windows, use `py -3 bin/test.py` or the configured Python executable.

4. For a new component, include its manifest, scope, component dependencies, installed paths,
   portable implementation or native adapters, documentation, and tests. Keep deployment
   targets, credentials and private project facts outside reusable component sources.
5. If a change affects an installed contract, describe the transition from supported previous
   releases. Add migration and conflict/recovery fixtures when appropriate. Keep immutable
   prior release snapshots intact.
6. Describe the actual checks performed and any unverified platform or native client behavior.

The official repository is maintainer-managed. Contributors propose changes; maintainers
review scope, evidence, compatibility and test results before merging. The repository is
licensed under MIT. Submit only material you have the right to contribute under that license.
Use synthetic fixtures for external integrations and avoid posting credentials or private data.
