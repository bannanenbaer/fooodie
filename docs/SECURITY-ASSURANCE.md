# Security assurance case

Why Fooodie meets its security requirements. The components and trust boundaries are described in
[ARCHITECTURE.md](ARCHITECTURE.md); how to report a vulnerability is in [SECURITY.md](../SECURITY.md).

## What users can expect (security requirements)

1. Only people Home Assistant knows can use Fooodie; only Home Assistant administrators can change its settings.
2. Allergies, preferences, API keys and device keys cannot be read from the database or a NAS backup in plain text.
   A Home Assistant backup also holds the key of the allergies: it is protected by HA's backup encryption – keep it
   turned on, or keep unencrypted copies as safe as the Home Assistant system itself.
3. Content from the internet (recipe pages, AI answers, product data) cannot take over the app, reach other devices in
   the home network or read the app's data.
4. A defect in one part (for example the browser) does not give access to Home Assistant or to other apps.
5. Installed images are built from this public repository and can be verified.

Out of scope: an attacker who already controls Home Assistant, the host or the AI service a user configures.

## Threat model

| Threat | Where | Countermeasure |
| --- | --- | --- |
| Unauthenticated use of the API | direct port 8098 | Port disabled by default; writing requires an API key; keys are 256-bit random values, stored as an HMAC-SHA256 with an app-wide pepper (checks requests) and as Argon2id hashes (64 MiB, 3 passes, random salt per key, the pepper as secret), PBKDF2-SHA256 with 600 000 iterations where Argon2id is missing; PBKDF2 hashes of older versions (200 000 iterations) until a use upgrades them. |
| A family member changes settings | Ingress | Settings only for HA administrators, checked with Home Assistant for the logged-in user. |
| Forged voice requests | Assist | Fooodie looks the run of its own automation up in Home Assistant and answers only real runs; satellites never vote. |
| Malicious recipe page (exploit, huge data) | import browser | Chromium runs as `pwuser` without root, under its own AppArmor child profile without access to `/data` or `/share`; page size and picture size are limited (decompression bomb limit); structured data that cannot be read is skipped (fuzz-tested). |
| Server-side request forgery to the home network | import, pictures, AI | [`net.py`](../fooodie/net.py) refuses local-network addresses (HA, Supervisor, other apps, private ranges) for every fetch made for content. |
| Stored cross-site scripting | sidebar, card | Text is HTML-escaped before display; HTML from imported pages is stripped (`_text`). |
| Theft of a backup | `/data`, NAS backup | The NAS backup contains only the database: allergies there are encrypted with AES-256-GCM-SIV, or AES-256-GCM where OpenSSL has no GCM-SIV (person and kind as associated data), and their key is not in it. A Home Assistant backup contains the key next to the database (`/data`, in the integration the `fooodie` folder of the HA configuration directory), so for it the protection is HA's backup encryption. API and device keys only as hashes; settings file readable by root only. |
| Compromised dependency or build | supply chain | Actions pinned to commit hashes, base image to its digest, Python packages with `--require-hashes`; Dependabot, Scorecard and CodeQL watch them; images signed with Cosign. |
| Leaked secrets in the repository | GitHub | Secret scanning with push protection; workflows use read-only tokens unless they need more. |

## Secure design principles applied

- **Least privilege**: AppArmor profile for the app and a stricter child profile for Chromium; the browser runs without
  root; workflow tokens are read-only by default; the app declares only the Home Assistant APIs it uses.
- **Fail-safe defaults**: direct port off; no AI service until one is configured; unreadable input is skipped.
- **Complete mediation**: every API request is checked for the person or key behind it, admin actions for a verified person.
- **Economy of mechanism**: one process, standard-library HTTP server, SQLite, few dependencies.
- **Input validation**: lengths and sizes are limited (ingredient lines, pictures, pages); only known fields of recipe
  data are used; local-network addresses are refused.

## Common weaknesses and how they are countered

| Weakness (CWE) | Countermeasure | Checked by |
| --- | --- | --- |
| SQL injection (CWE-89) | Values are always query parameters; only fixed table and column names from the code are joined into SQL | CodeQL |
| Cross-site scripting (CWE-79) | HTML escaping in the interface, HTML stripped from imported content | CodeQL, tests |
| Server-side request forgery (CWE-918) | [`net.py`](../fooodie/net.py) address guard | tests ([`test_security*.py`](../fooodie/tests)) |
| Path traversal (CWE-22) | Files only under fixed folders, names built by the app | CodeQL, tests |
| Uncontrolled resource consumption (CWE-400) | Size limits, decompression bomb limit, regex input limits | fuzz tests |
| Improper input handling (CWE-20) | Odd recipe data is skipped | fuzz tests ([`fuzz/`](../fuzz)) |
| Weak credential storage (CWE-916) | keys are 256-bit random values (no guessable passwords); stored as HMAC-SHA256 with a pepper and as Argon2id (RFC 9106: 64 MiB, 3 passes, 4 lanes), PBKDF2-HMAC-SHA256 with 600 000 iterations where Argon2id is missing | tests ([`test_keys.py`](../fooodie/tests/test_keys.py)) |

## Hardening

- AppArmor profile ([`fooodie/apparmor.txt`](../fooodie/apparmor.txt)), Home Assistant security rating 8.
- Import browser as an unprivileged user in its own AppArmor child profile.
- Helper programs (text recognition, PDF tools) run with memory and file-size limits (`prlimit`).
- Images built only by GitHub Actions from pinned inputs and signed keyless with Cosign.

## Verification

Every pull request runs: unit tests, ruff, CodeQL, fuzz tests, app lint, image build for amd64 and aarch64, and a
CodeRabbit review. OpenSSF Scorecard rates the repository weekly. A review of this assurance case is part of each
minor release.
