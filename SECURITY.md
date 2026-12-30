# Security policy

## Supported versions

Only the latest release of Fooodie receives security fixes and other updates. A release stops receiving security
updates as soon as the next release is published; Home Assistant offers the update in the app store. Please update
before reporting.

## Reporting a vulnerability

Please do **not** open a public issue for security problems.

Report them privately through GitHub instead: https://github.com/bannanenbaer/fooodie/security/advisories/new
(or open the **Security** tab of this repository and click **Report a vulnerability**). Describe what is affected, how to reproduce it and what an attacker could do with it.

You will get an answer within 14 days. Please give us up to 90 days to release a fix before you disclose the
vulnerability publicly. Once a fix is released, the report is published as a security advisory, with credit to you if
you want it.

## Vulnerable or problematic dependencies

Dependabot, the dependency graph and OpenSSF Scorecard report known vulnerabilities and licenses of all dependencies
(software composition analysis). Findings are handled like this:

| Finding | Deadline |
| --- | --- |
| Critical or high vulnerability in a dependency that ships in the app image | fixed within 14 days, always before the next release |
| Medium vulnerability in a shipped dependency | fixed within 60 days |
| Low vulnerability, or any vulnerability only in test or CI tools | fixed with the next regular update |
| License not compatible with AGPL-3.0-or-later | the dependency is removed or replaced before the next release |

A release is not published while a critical or high finding that affects the app is open. Compatible licenses are, for
example, MIT, BSD, ISC, Apache-2.0, PSF, MPL-2.0, LGPL and GPL-3.0.

A reported vulnerability that does not affect Fooodie (for example because the vulnerable function is never used) is
recorded with its reason in the VEX document `vex/fooodie.openvex.json` (OpenVEX format) and the Dependabot alert is
dismissed with the same reason. The document is created with the first such finding: an OpenVEX document needs at least
one statement, so there is none while no finding has been recorded.

## Secrets and credentials

- Workflows use the automatic, short-lived `GITHUB_TOKEN` (read-only unless a job needs more) and GitHub's OIDC token
  for keyless signing. Beyond that there are two secrets, listed in [GOVERNANCE.md](GOVERNANCE.md): `CODECOV_TOKEN`
  (uploads the test coverage) and `INTEGRATION_REPO_TOKEN` (publishes a release to the integration's repository).
- A secret is stored only as a GitHub Actions secret with the smallest possible scope, never written to logs or the
  repository, and rotated at least once a year and immediately when a leak is suspected.
- Secret scanning with push protection blocks credentials of the token types GitHub recognises from being committed.
  It does not detect every kind of credential (for example unsupported token types or generic passwords), so it is a
  safety net, not a guarantee: never put credentials into the repository.
- Credentials of users (API keys, device keys) are 256-bit random values, stored by the app only as hashes: an HMAC-SHA256
  with an app-wide pepper (used to check requests) and an Argon2id hash (PBKDF2-SHA256 with 600 000 iterations where
  Argon2id is missing; PBKDF2 hashes of older versions until a use upgrades them). The pepper is stored next to the
  database, so against a stolen backup the protection rests on the 256 bits of the keys; AI service keys stay in the
  app's settings under `/data`, readable by root only.

## Verifying images

The images on ghcr.io are built by GitHub Actions from this repository and signed with Cosign (keyless). To check one:

```
cosign verify ghcr.io/bannanenbaer/amd64-fooodie:<version> \
  --certificate-identity-regexp '^https://github.com/bannanenbaer/fooodie/\.github/workflows/images\.yml@' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

Use `aarch64-fooodie` for ARM devices. How Fooodie is protected is described in
[docs/SECURITY-ASSURANCE.md](docs/SECURITY-ASSURANCE.md).
