# Local workspace diagnostics

From the selected project or company root:

```sh
python3 bin/tasks/tasks-status.py
python3 bin/tasks/tasks-status.py --all
python3 bin/diagnostics/instruction-budget.py
```

The task overview reads each task-local state and reports its identity and phase. It recognizes
Phase, Status and existing Russian status headings. Missing states remain unknown. It never contacts a tracker. A project can add a tracker adapter
when it has a concrete tracker contract.

The instruction report measures root native instructions, shared memory index and canonical
repository instructions. It reports suggested file-line budgets which can be adjusted by
arguments. Use --strict only when the project has deliberately adopted those budgets.
File line counts are not a measurement of a client's complete startup context; use actual
native session diagnostics for that purpose. Keep detailed docs and skill bodies on demand.
