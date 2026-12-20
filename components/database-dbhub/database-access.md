# Database access — optional DBHub adapter

DBHub is a maintained multi-database MCP server. The adapter pins the selected public npm
release to 2.2.0 and uses a local stdio runtime, with explicit read-only and writable tool
configurations. See [upstream docs](https://github.com/bytebase/dbhub) and [npm versions](https://www.npmjs.com/package/@bytebase/dbhub?activeTab=versions).

## Install and verify

Node.js 22.5+ is required. From the project or company workspace:

```sh
npm --prefix bin/mcp-servers/dbhub install --package-lock-only --ignore-scripts
npm --prefix bin/mcp-servers/dbhub ci --omit=dev
python3 bin/database/dbhub.py --check
```

The first command creates an installation lockfile for the exact declared dependency. Keep
the verified lockfile with the workspace, review dependency changes, and use npm ci for
subsequent restores. The initial distribution could not generate that lock because public npm DNS was
unavailable. Runtime startup is pending actual installation and native connection verification.
The launcher refuses an absent lock or mismatched installed version.

## Connection and native registration

Classify every connection by environment, engine, credential provider, least-privilege database
role, permitted tools and authorization for writes. Use a separately provisioned read-only account
or replica for read-only work. DBHub read-only is an additional tool/engine guard; database
permissions and actual service authorization remain the boundary. Prior releases had documented
read-only bypasses. Review current advisories and verify the actual engine configuration before
enabling an access profile:
[read-only advisory](https://github.com/bytebase/dbhub/security/advisories/GHSA-mwwr-p57h-56pf),
[SQL Server issue](https://github.com/bytebase/dbhub/issues/349),
[SQLite issue](https://github.com/bytebase/dbhub/issues/562).

The launcher reads the DSN from a named environment variable injected by the project's approved
credential provider. Store the credential reference and connection class in project documentation;
do not put the connection string in MCP JSON/TOML, arguments, logs or the central kit.

Example native Codex registration (replace the path and credential launcher with real references):

```toml
[mcp_servers.database-read]
command = "/absolute/path/to/approved-credential-launcher"
args = ["python3", "/absolute/workspace/bin/database/dbhub.py", "--mode", "readonly", "--dsn-env", "PROJECT_DB_READ_DSN"]
```

Example Claude Code project registration with equivalent arguments:

```json
{
  "mcpServers": {
    "database-read": {
      "command": "/absolute/path/to/approved-credential-launcher",
      "args": ["python3", "/absolute/workspace/bin/database/dbhub.py", "--mode", "readonly", "--dsn-env", "PROJECT_DB_READ_DSN"]
    }
  }
}
```

The approved launcher must inject the named environment variable in the consuming process.
The optional credentials component provides portable environment, system keyring and external-command providers.
No service-specific credential item or connection is assumed or registered by the kit. The example read-only connection defaults to one explicit execute_sql tool configuration.
A write-capable connection requires an intentionally selected --mode writable and a matching
role, environment and authorization. Verify the actual exposed tool list and database role.

Use bounded queries, relevant filters and existing project rules. Validate read-only enforcement
using a permitted safe fixture and actual role metadata. Avoid write probes against production.
