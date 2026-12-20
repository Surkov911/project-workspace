# Company shared resources

Register a company-owned service wrapper, tool, MCP integration, shared hook or other resource
when projects genuinely need to share it. Record its interface, version, credential reference,
access class and project consumers. Store shared implementations under this company's bin/
with locked packages where appropriate. Projects register only their required resources
through their own native client configuration.

| Resource | Purpose | Relative location or endpoint | Version | Credential reference/access class | Authorized projects | Verification |
|---|---|---|---|---|---|

A project with an adopted company resource records that dependency explicitly in its workspace
inventory and verifies it at startup or on demand. Credentials and access permission do not
follow directory ancestry. Preserve isolated project credentials where required.
