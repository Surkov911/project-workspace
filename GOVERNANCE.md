# Project governance

Vitaly Surkov is the project founder and initial maintainer. The official repository is managed
by its owner and authorized maintainers. Community members may suggest improvements, open
issues, fork the code and propose pull requests. Maintainers own decisions about scope,
component inclusion, release versions, migration contracts and official merges.

The MIT license permits reuse and modification subject to its terms. It does not confer
write access to the official repository or assign contributors' copyright to the maintainer.

When hosting the public repository on GitHub, configure the main branch to require pull
requests, maintainer review and successful CI checks; restrict direct writes and force pushes,
and keep automatic merging disabled unless the owner deliberately changes that policy.
The repository uses squash merges and deletes merged topic branches. The sole owner retains
the administrator exemption for owner-maintained changes; contributors require review.
Protect released version tags against updates and deletions. Publish release assets through
immutable releases after verifying their checksums. Hosting permissions establish the actual merge boundary. See
[protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches).
