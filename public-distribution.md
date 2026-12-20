# Public distribution

Release snapshots deliberately contain generic source, templates, component manifests,
tests and supported historical release baselines. They omit private project materials and
the development repository's Git history.

Create a local archive from a reviewed release tag:

```sh
python3 bin/export-release.py v1.0.0 --output dist
```

The command exports the tagged files and writes a SHA-256 checksum. It cannot publish to
a remote. Verify the source snapshot and unpack/run the test suite before distribution.
The included previous-release snapshots support upgrade planning without access to a
private historical Git repository.

If setting up a public repository for the first time, initialize a clean independent Git
history from the reviewed snapshot. Do not make a private working repository or its full
history public. Keep private research, personal settings, access references and product
code outside the distribution. Preserve the MIT license and founder copyright notice.

After the actual public repository is created, set its URL in the installation examples,
configure maintainer access and branch protections according to [governance](GOVERNANCE.md),
then run the [contributor checks](CONTRIBUTING.md). With immutable releases enabled, create a
draft, attach the reviewed archive and checksum, verify both and publish the draft. The first
public publication and hosting
settings require the owner's explicit authorization.
