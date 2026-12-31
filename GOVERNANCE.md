# Governance

## Decision-making

Fooodie is led by its maintainer, [@bannanenbaer](https://github.com/bannanenbaer), who makes the final decision on
features, releases and merges. Proposals and discussions happen in public in
[GitHub Issues](https://github.com/bannanenbaer/fooodie/issues) and pull requests. A change is merged when all
automatic checks pass and the maintainer agrees with it after the review described below.

## Roles

| Role | Who | Duties |
| --- | --- | --- |
| Maintainer | @bannanenbaer | Decides on changes and releases, reviews pull requests, answers issues and vulnerability reports (see [SECURITY.md](SECURITY.md)), manages repository settings and access. |
| Contributor | anyone | Reports bugs, proposes features, sends pull requests following [CONTRIBUTING.md](CONTRIBUTING.md). |
| Automated reviewers | CodeQL, ruff, fuzz tests, app lint, CodeRabbit, Dependabot, OpenSSF Scorecard | Check every pull request and the repository; their findings must be resolved or explained before a merge. |

### Access to sensitive resources

| Resource | Who has access |
| --- | --- |
| Repository administration, merging to `main`, releases | @bannanenbaer (owner, the only member with write access) |
| Package registry `ghcr.io/bannanenbaer/*-fooodie` | @bannanenbaer; images are pushed only by GitHub Actions with the automatic `GITHUB_TOKEN` |
| Secret `INTEGRATION_REPO_TOKEN` (environment `release`, only for version tags): writes to `bannanenbaer/fooodie-integration`, nothing else | @bannanenbaer; used only by the workflow that publishes a release there |
| Secret `CODECOV_TOKEN`: uploads the test coverage | @bannanenbaer; used only by the check workflow |
| Private vulnerability reports | @bannanenbaer |
| GitHub Apps on the repository | Dependabot (opens update pull requests), CodeRabbit (reads code, comments on pull requests), Claude (AI assistant used by the maintainer; pushes branches, changes reach `main` only through pull requests the maintainer merges) |

This list is updated whenever access changes.

Fooodie is looking for a second maintainer. Anyone who has contributed regularly can ask in an issue.

**Granting more access:** before someone gets write access, maintainer rights or access to vulnerability reports, the
maintainer reviews their contributions (at least several merged pull requests over some months), checks that their
GitHub account uses two-factor authentication, and grants the lowest role that fits. The table above is updated in the
same pull request. Access is removed when it is no longer used.

## Code review

Every change to `main` goes through a pull request. A repository ruleset protects `main`: required status checks,
CodeQL must report no high findings, no force pushes, no deletion.

Before a pull request is merged:

1. **All checks pass**: tests, ruff, language files, app lint, CodeQL, fuzz tests, image build for amd64 and aarch64.
2. **The review covers**:
   - Does the change do what the description says, and nothing else?
   - Are there tests for new behaviour and for fixed bugs?
   - Security: untrusted input (web pages, pasted text, API requests, voice requests) is validated; no new network
     access to the local network; no secrets in code or logs; permissions stay minimal (AppArmor, workflow tokens).
   - Dependencies are pinned with hashes; new ones are necessary and maintained.
   - Documentation and [`fooodie/CHANGELOG.md`](fooodie/CHANGELOG.md) are updated.
3. **CodeRabbit's findings** are fixed or answered in the pull request.

A reviewer approves when all points are met. Changes that weaken a security measure need a written reason in the
pull request.

## Continuity

If the maintainer is unavailable, the project can continue without secrets that only one person holds:

- All code, history, issues and documentation are public on GitHub.
- Images are built and signed by GitHub Actions from the public repository. The workflows use only the automatic
  `GITHUB_TOKEN` for this and keyless signing (Cosign with GitHub's OIDC token): there are no private signing keys or
  passwords to hand over. The two secrets named above can be created anew by whoever continues; without them only the
  coverage report and the copy of a release in the integration's repository are missing.
- The license (AGPL-3.0-or-later) allows anyone to fork the repository and continue publishing it.
