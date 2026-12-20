# Portable credential providers

Use the provider interface to inject explicitly selected credentials into the consuming process.
The configuration contains only references and provider commands, not secret values.

| Provider | Platform and use |
|---|---|
| environment | All supported platforms; a credential supplied by the existing runtime or manager |
| keyring | Optional Python keyring package using a configured macOS Keychain, Windows Credential Locker, Linux Secret Service or KWallet backend |
| command | Any platform with a configured secret manager CLI or wrapper, including headless Linux and CI |

For the keyring provider, install and configure the optional Python keyring package using the
project's dependency policy. The [official keyring documentation](https://keyring.readthedocs.io/en/stable/)
describes supported OS backends. Linux desktops need an available compatible keyring service;
headless Debian, Ubuntu, AlmaLinux/RHEL and other distributions may use an approved external
manager or injected environment credentials. Do not silently fall back to an unverified
backend or plaintext storage.

Copy bin/credentials/credentials.example.json to a project-local configuration and replace
references according to actual ownership. Alternative binding shapes are:

```json
{
  "bindings": {
    "APP_TOKEN": {"provider": "environment", "name": "INJECTED_APP_TOKEN"},
    "DB_TOKEN": {"provider": "keyring", "service": "example/database", "account": "example"},
    "SERVICE_TOKEN": {"provider": "command", "argv": ["approved-secret-tool", "read", "example/service"]}
  }
}
```

Launch an already authorized process using:

```sh
python3 bin/credentials/credential-env.py --config bin/credentials/credentials.local.json -- python3 bin/database/dbhub.py --mode readonly --dsn-env APP_TOKEN
```

Use python on Windows where that is the configured Python executable. The command provider
uses argument arrays rather than shell evaluation. The launcher does not print credentials
or provider error output. Configure the actual tool's access, environment and credential
scope before enabling it. Native MCP registrations can use the same wrapper on both clients;
keep absolute native launcher paths in actual project configuration and relocate them when
moving the workspace.
