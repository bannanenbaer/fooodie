# Security policy

## Supported versions

Only the latest release of Fooodie receives security fixes. Please update before reporting.

## Reporting a vulnerability

Please do **not** open a public issue for security problems.

Report them privately through GitHub instead: https://github.com/bannanenbaer/fooodie/security/advisories/new
(or open the **Security** tab of this repository and click **Report a vulnerability**). Describe what is affected, how to reproduce it and what an attacker could do with it.

You will get an answer within 14 days. Please give us up to 90 days to release a fix before you disclose the
vulnerability publicly. Once a fix is released, the report is published as a security advisory, with credit to you if
you want it.

## Verifying images

The images on ghcr.io are built by GitHub Actions from this repository and signed with Cosign (keyless). To check one:

```
cosign verify ghcr.io/bannanenbaer/amd64-fooodie:<version> \
  --certificate-identity-regexp '^https://github.com/bannanenbaer/fooodie/\.github/workflows/images\.yml@' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

Use `aarch64-fooodie` for ARM devices. How Fooodie is protected is described in
[docs/SECURITY-ASSURANCE.md](docs/SECURITY-ASSURANCE.md).
