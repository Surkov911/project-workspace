# AI environment maintenance

This workspace uses the versioned AI environment initialization kit. The installed state
is stored in bin/workspace-standard/state.json. Keep project-specific instructions and
knowledge in the workspace and apply shared updates through the kit's migration workflow.

Before updating, inspect the installed version and pending acceptance checks. Use the
kit's read-only upgrade plan, reconcile conflicts, preserve local customizations and run
the applicable native client and project verification. Record the migration outcome only
after evidence is established. For an interruption, inspect the local transaction and
resume or roll it back through the documented kit commands.
