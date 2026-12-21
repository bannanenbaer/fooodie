<!--
SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>

SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Fooodie – instructions for Copilot

Fooodie is a meal planner for families: a Home Assistant app (container) and integration (custom component) sharing a
Python core (`fooodie/`), one Lovelace card (`fooodie/card.js`) and its loader (`fooodie/fooodie-loader.js`).

## Reviewing pull requests

- Look for real bugs, not style. Report a finding only with a concrete failure scenario (input or state → wrong result)
  and only at medium or high severity. Write comments in English.
- **Partial failures:** a failed step is never recorded as done; a retry after a half-done external write (Home
  Assistant, printer, network) must neither lose nor repeat anything; no SQLite transaction stays open across a network
  call.
- **Concurrency:** check-then-write sequences belong in one transaction or under one lock; two writers of the same data
  share a lock and read again inside it; a late async answer must not override a newer state.
- **Fail safe:** allergies and other safety checks fail closed – if they cannot be evaluated, do nothing rather than
  something unsafe.
- **Identity:** SQLite reuses deleted ids – an id alone does not identify "the same thing"; every table that refers to a
  recipe, course or plan must follow when it is moved, merged or deleted.
- **Files on a shared NAS folder:** never follow links; open the folder once and work relative to it (`dir_fd`).
- **Ingredient text rules:** whole words with plural/inflection endings, not substrings; notes in brackets, compounds,
  alternatives ("oder", "statt") and ranges ("1–2", "1 bis 2").
- **Languages:** never compare against translated text; status values and field names are English and match between
  card and server; every new user-visible string exists in all language files.
- **UI (`card.js`):** a callback must not reopen a view the user has left; after a change every view showing that state
  reloads; focus and scrolling are kept.

## Project rules

- New optional features are off by default; existing installations keep their state through a tested migration. A
  switched-off feature leaves no UI and no active API route.
- 100 % line and branch coverage; every fix comes with a test that fails without it.
- No `# noqa`; exceptions go into `ruff.toml` with a reason. Every new file carries the SPDX header (AGPL-3.0-or-later).
- Home Assistant app security: no host network, no `full_access`/`docker_api`, no admin/manager role, own AppArmor
  profile, persistent data in `/data` (only the optional NAS picture folder lives under `/share`).
- Conventional Commits (`feat:`, `fix:`, `test:`, `docs:`, `ci:`); one topic per pull request; secrets never in code,
  logs or commits.
