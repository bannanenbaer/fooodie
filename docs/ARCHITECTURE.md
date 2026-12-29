# Architecture

Fooodie comes in two variants that share one core: a Home Assistant **app** (add-on) – one Docker container with a single
Python process, started and updated by the Home Assistant Supervisor – and a Home Assistant **integration** installed
through HACS, which runs the same core inside the Home Assistant process (see [Integration](#integration-hacs) below).

```
 Home Assistant ──Ingress (sidebar, logged-in user)──▶ server.py ─── db.py ── SQLite in /data
 Dashboard card / voice ──Supervisor API──────────────▶   │  HTTP     ├─ options.py, keys.py (settings, key hashes in /data)
 Optional direct port 8098 (API key required) ────────▶   │           ├─ plan.py, shopping.py, pantry.py, preferences.py …
                                                          │           ├─ ai.py / providers.py ──▶ configured AI services
                                                          │           └─ ha.py ──▶ Home Assistant API (to-do list, notify)
                                                          └─ recipe_import.py ──▶ browser_run.py (as pwuser)
                                                                                  └─ Chromium (Playwright), own AppArmor child profile
```

## Components

The rules of the meal plan, the learning and the barcode scanner are in [how-it-works.md](how-it-works.md).

| Part | Files | Job |
| --- | --- | --- |
| API | [`api.py`](../fooodie/api.py), [`runtime.py`](../fooodie/runtime.py) | The REST API without transport (`Caller` + `handle()`), import queue, job steps; where settings and background work go (app: environment and threads, integration: dict and worker pool). |
| HTTP server (app) | [`server.py`](../fooodie/server.py) | Standard-library HTTP server: Ingress UI, dashboard card, access checks (Ingress header, API keys) around `api.handle()`. |
| Data | [`db.py`](../fooodie/db.py), [`migrate.py`](../fooodie/migrate.py), [`options.py`](../fooodie/options.py), [`keys.py`](../fooodie/keys.py) | SQLite database, one-time migrations, settings file (root only), hashes of API keys (HMAC-SHA256 with a pepper, Argon2id). |
| Planning | [`plan.py`](../fooodie/plan.py), [`learning.py`](../fooodie/learning.py), [`filters.py`](../fooodie/filters.py), [`activities.py`](../fooodie/activities.py), [`sides.py`](../fooodie/sides.py), [`classify.py`](../fooodie/classify.py) | Meal plan, voting, AI plan with variety, learning from changes. |
| Shopping and pantry | [`shopping.py`](../fooodie/shopping.py), [`ingredients*.py`](../fooodie), [`pantry.py`](../fooodie/pantry.py), [`scanner.py`](../fooodie/scanner.py) | Ingredient parsing in six languages, adding up, shop sections, barcode pantry. |
| People | [`preferences.py`](../fooodie/preferences.py), [`ha_users.py`](../fooodie/ha_users.py), [`reminders.py`](../fooodie/reminders.py) | Ratings, allergies (encrypted with AES-256-GCM), who is an HA admin, phone reminders. |
| Recipe import | [`recipe_import.py`](../fooodie/recipe_import.py), [`browser_run.py`](../fooodie/browser_run.py), [`read.py`](../fooodie/read.py), [`net.py`](../fooodie/net.py), [`mealie.py`](../fooodie/mealie.py), [`recipe_search.py`](../fooodie/recipe_search.py) | Load pages with Chromium, read schema.org data, OCR and PDF text, block local-network addresses, Mealie import, web search. |
| AI | [`ai.py`](../fooodie/ai.py), [`providers.py`](../fooodie/providers.py), [`image_ai.py`](../fooodie/image_ai.py), [`ingredients_ai.py`](../fooodie/ingredients_ai.py), [`recipe_translate.py`](../fooodie/recipe_translate.py), [`translation.py`](../fooodie/translation.py) | Optional AI providers (Ollama, Gemini, Claude, OpenAI-compatible) for plans, pictures and translations. |
| Home Assistant | [`ha.py`](../fooodie/ha.py), [`assist.py`](../fooodie/assist.py), [`assist_sentences.py`](../fooodie/assist_sentences.py) | To-do list, notifications, voice assistant automation and answers. |
| Interface | [`panel.html`](../fooodie/panel.html), [`card.js`](../fooodie/card.js), [`i18n.py`](../fooodie/i18n.py), [`de.json`](../fooodie/de.json), [`languages/`](../fooodie/languages) | Sidebar page, dashboard card, built-in languages. |

## Integration (HACS)

```
 Sidebar (iframe panel.html, HA's own hass object) ─┐
 Dashboard card (card.js as extra module) ──────────┼─ hass.callApi ─▶ views.py  /api/fooodie/… (requires_auth)
 Scripts (long-lived access token) ─────────────────┘                    │  Caller = logged-in HA user, admin = HA admin
                                                                         ▼
 Home Assistant event loop ── runner.py ──executor / worker pool (3)──▶ core/ (= fooodie/*.py, bundled) ── SQLite in /config/fooodie
          ▲   timers: imports, reminders, step pictures, AI rounds            │
          └──────────── bridge.py (services, states, config, users) ◀─────────┘ ha.bridge
          └──────────── voice.py (Assist sentence triggers) ──▶ api.assist_answer()
```

| Part | Files | Job |
| --- | --- | --- |
| Setup | [`__init__.py`](../custom_components/fooodie/__init__.py), [`config_flow.py`](../custom_components/fooodie/config_flow.py), [`detect.py`](../custom_components/fooodie/detect.py) | One config entry; registers the view, `/fooodie_static` (panel.html, card.js), the iframe panel and the card; warns (form, repair issue) when the app runs too. |
| Runtime | [`runner.py`](../custom_components/fooodie/runner.py) | Imports the core in the executor with its own settings store, runs API calls in the executor and long work in a bounded pool; timers instead of threads; migrations in the background after setup. |
| API | [`views.py`](../custom_components/fooodie/views.py) | `HomeAssistantView`; bodies read in chunks with limits, large JSON parsed off the loop, pictures streamed with `FileResponse`. |
| Home Assistant | [`bridge.py`](../custom_components/fooodie/bridge.py), [`voice.py`](../custom_components/fooodie/voice.py) | The core's REST paths answered in-process (`run_coroutine_threadsafe`, refuses calls from the loop itself); Assist sentence triggers. |
| Packaging | [`tools/integration_build.py`](../tools/integration_build.py), [`hacs.json`](../hacs.json) | Copies the core with relative imports into `core/` and the web files into `www/` (gitignored), checks version and translations, packs `fooodie.zip` for the release (HACS `zip_release`). |
| Container check | [`tools/container_check.sh`](../tools/container_check.sh) | Runs the built app image with Docker's init under the app's AppArmor profile (CI, `container.yml`): start, browser import, a killed import without zombies left, stop, nothing refused by AppArmor. |

Not in the integration: Chromium (pages are fetched as delivered by `recipe_import.page_load_plain`), Tesseract/poppler
(PDF text and page images with pypdf, photos to the AI), NAS care, device and API keys, the direct port.

## Trust boundaries

1. **Home Assistant → Fooodie**: requests arrive through Ingress (user identified by the Supervisor) or, if enabled, the
   direct port (writing requires an API key). Settings need an HA administrator; admin actions a verified person.
2. **Fooodie → the internet**: recipe pages, AI services and product data. Responses are untrusted input; the import
   browser runs without root, without credentials and cannot reach local-network addresses ([`net.py`](../fooodie/net.py)).
3. **Fooodie → Home Assistant**: through the Supervisor with the app's own token; only the APIs the app declares in
   [`config.yaml`](../fooodie/config.yaml) (`homeassistant_api`, `hassio_api`).
4. **Data at rest**: `/data` inside the container; allergies encrypted, keys only as hashes, settings readable by root only.

Security requirements and the arguments why they hold are in [SECURITY-ASSURANCE.md](SECURITY-ASSURANCE.md).

## Build and delivery

[`fooodie/Dockerfile`](../fooodie/Dockerfile) builds on the Playwright Python image (pinned by digest) and installs Python packages from
[`fooodie/requirements.txt`](../fooodie/requirements.txt) with `--require-hashes`. [`.github/workflows/images.yml`](../.github/workflows/images.yml) builds amd64 and aarch64 images on
every change to `main`, pushes them to `ghcr.io/bannanenbaer/{arch}-fooodie` and signs them with Cosign (keyless).
