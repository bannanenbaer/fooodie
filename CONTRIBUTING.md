# Contributing to Fooodie

Thanks for helping. Fooodie is a Home Assistant app for planning family meals; see the [README](README.md) for what it
does and how to install it.

## Bugs, questions and ideas

- Use [GitHub Issues](https://github.com/bannanenbaer/fooodie/issues) for bug reports, questions and feature requests.
  Search first; maybe it is already there.
- For a bug, give the Fooodie version, what you did, what you expected and what happened, and the app log if possible
  (Settings → Apps → Fooodie → Log). Remove personal data from logs.
- Security problems: please **do not** open an issue, follow [SECURITY.md](SECURITY.md) instead.
- Write in English or German.

## Changing code

1. Fork the repository and create a branch.
2. Make your change. Code, comments and names are in English (see [README → Development](README.md#development)).
3. **Add tests** for new functionality and for fixed bugs in [`fooodie/tests/`](fooodie/tests). Pull requests that add a feature without
   tests are not merged.
4. Run the checks locally:
   ```
   pip install --require-hashes -r tools/requirements-ci.txt
   ruff check --ignore-noqa fooodie tools fuzz custom_components tests
   mypy
   cd fooodie && FOOODIE_LANGUAGE=de python -m coverage run --branch --source=. --omit='tests/*' -m unittest discover -s tests -t .
   python -m coverage report --sort=miss && python -m coverage json -q -o coverage.json
   cd .. && python tools/coverage_check.py fooodie/coverage.json --lines 100 --branches 100
   python tools/languages.py check
   ```
   Every line and every branch of the app is covered by a test (**100 %**) – CI fails below that. `pragma: no cover`
   is only for code that cannot run in a test, with the reason on the same line.
   On the pull request, the check **Coverage 100 % (whole app)** reports the total coverage, and the check
   **Patch coverage 100 %** checks that every changed line, and every branch on it, is covered by a test
   (`tools/patch_coverage.py`). Codecov's statuses (`codecov/patch`, `codecov/project`) are for information only.
   The check **Style of new code** looks only at what a pull request adds: lines of at most 120 characters, functions of
   at most 80 lines, type annotations on Python functions (`python tools/style_check.py --base origin/main`; for
   JavaScript it needs Node.js and once `npm ci --ignore-scripts --prefix tools/eslint`).
   Home Assistant, the AI services and the network are always mocked in tests; nothing leaves the machine.
   Inline `# noqa` comments are not honoured (CI runs ruff with `--ignore-noqa`): fix the finding, and put a deliberate
   exception into `ruff.toml` with its reason. Catch the exceptions a block can really raise; for work that must go on
   after any error (background loops, optional extras) use `runtime.keep_going()`, which logs the traceback.
   `mypy` checks the types (settings in `mypy.ini`); the integration is checked in CI against Home Assistant's own types.
   A `# type: ignore` needs its error code and a reason on the same line, e.g. `# type: ignore[attr-defined]  # set at start-up`.
   With [prek](https://prek.j178.dev) (`prek install`) ruff and mypy run before every commit.
5. New files need a copyright and license header like the existing ones (`reuse annotate --copyright "…" --license AGPL-3.0-or-later <file>`);
   `reuse lint` checks it.
6. Open a pull request against `main` and describe what changes and why. Note it in [`fooodie/CHANGELOG.md`](fooodie/CHANGELOG.md).

Every pull request is checked automatically: tests and their coverage, linter (ruff), language files, app lint, CodeQL, fuzz tests, an
image build for amd64 and aarch64, and a review by CodeRabbit. A pull request is merged when all checks pass and the
maintainer agrees with the change.

## Dependencies

- **Selection:** a new dependency must be necessary, actively maintained, widely used and under a license compatible with the
  AGPL. Prefer the Python standard library.
- **Obtaining:** Python packages come from PyPI and are pinned with hashes in [`fooodie/requirements.txt`](fooodie/requirements.txt) (app),
  [`tools/requirements-ci.txt`](tools/requirements-ci.txt) (checks), [`fuzz/requirements.txt`](fuzz/requirements.txt) and
  [`tools/requirements-integration.txt`](tools/requirements-integration.txt) (integration tests). Regenerate them with
  [uv](https://docs.astral.sh/uv/) after changing a version:
  ```
  uv pip compile --universal --python-version 3.12 --generate-hashes tools/requirements-ci.in -o tools/requirements-ci.txt
  uv pip compile --python-version 3.14.2 --python-platform x86_64-manylinux_2_28 --generate-hashes \
    --override tools/requirements-integration-overrides.txt tools/requirements-integration.in -o tools/requirements-integration.txt
  printf 'cryptography==51.0.1\npillow==13.0.0\nplaywright==1.66.1\n' | uv pip compile --universal --python-version 3.12 \
    --generate-hashes --no-header --no-annotate - -o fooodie/requirements.txt
  printf 'atheris==3.1.0\ncryptography==51.0.1\npillow==13.0.0\n' | uv pip compile --universal --python-version 3.12 \
    --generate-hashes --no-header --no-annotate - -o fuzz/requirements.txt
  ```
  The two app and fuzz commands list their direct dependencies inline; use the versions you want. Playwright must match
  the base image. The base image is pinned by digest in [`fooodie/Dockerfile`](fooodie/Dockerfile), GitHub Actions by
  commit hash.
- **Tracking:** Dependabot proposes updates weekly (Python packages, the base image and GitHub Actions) and reports known
  vulnerabilities of the Python packages; OpenSSF Scorecard checks the pinning and known vulnerabilities.
  Dependabot does **not** raise security alerts for actions pinned by commit hash: check the
  [GitHub Advisory Database](https://github.com/advisories?query=ecosystem%3Aactions) for the actions in
  `.github/workflows/` and merge the weekly Dependabot update for actions promptly.
  GitHub's dependency graph covers only the Python packages and the GitHub Actions. It does not list the base image
  (`mcr.microsoft.com/playwright/python`, by digest in `fooodie/Dockerfile`) or the Ubuntu packages installed there
  (`tesseract-ocr`, `tesseract-ocr-eng`, `tesseract-ocr-deu`, `poppler-utils` and their libraries); track these through
  the base image updates and the `UBUNTU_SNAPSHOT` date ([docs/reproducible-build.md](docs/reproducible-build.md)).

## License

Fooodie is licensed under the [GNU Affero General Public License v3.0 or later](LICENSE). By submitting a pull request
you agree that your contribution is licensed under the same terms.
