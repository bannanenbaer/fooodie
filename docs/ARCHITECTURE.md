# Architecture

Fooodie is a Home Assistant app (add-on): one Docker container with a single Python process, started and updated by the
Home Assistant Supervisor.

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

| Part | Files | Job |
| --- | --- | --- |
| HTTP server | [`server.py`](../fooodie/server.py) | Standard-library HTTP server: Ingress UI, dashboard card, REST API, access checks. |
| Data | [`db.py`](../fooodie/db.py), [`migrate.py`](../fooodie/migrate.py), [`options.py`](../fooodie/options.py), [`keys.py`](../fooodie/keys.py) | SQLite database, one-time migrations, settings file (root only), PBKDF2 hashes of API and device keys. |
| Planning | [`plan.py`](../fooodie/plan.py), [`learning.py`](../fooodie/learning.py), [`filters.py`](../fooodie/filters.py), [`activities.py`](../fooodie/activities.py), [`classify.py`](../fooodie/classify.py) | Meal plan, voting, AI plan with variety, learning from changes. |
| Shopping and pantry | [`shopping.py`](../fooodie/shopping.py), [`ingredients*.py`](../fooodie), [`pantry.py`](../fooodie/pantry.py), [`scanner.py`](../fooodie/scanner.py) | Ingredient parsing in six languages, adding up, shop sections, barcode pantry. |
| People | [`preferences.py`](../fooodie/preferences.py), [`ha_users.py`](../fooodie/ha_users.py), [`reminders.py`](../fooodie/reminders.py) | Ratings, allergies (encrypted with Fernet), who is an HA admin, phone reminders. |
| Recipe import | [`recipe_import.py`](../fooodie/recipe_import.py), [`browser_run.py`](../fooodie/browser_run.py), [`read.py`](../fooodie/read.py), [`net.py`](../fooodie/net.py), [`mealie.py`](../fooodie/mealie.py), [`recipe_search.py`](../fooodie/recipe_search.py) | Load pages with Chromium, read schema.org data, OCR and PDF text, block local-network addresses, Mealie import, web search. |
| AI | [`ai.py`](../fooodie/ai.py), [`providers.py`](../fooodie/providers.py), [`image_ai.py`](../fooodie/image_ai.py), [`ingredients_ai.py`](../fooodie/ingredients_ai.py), [`recipe_translate.py`](../fooodie/recipe_translate.py), [`translation.py`](../fooodie/translation.py) | Optional AI providers (Ollama, Gemini, Claude, OpenAI-compatible) for plans, pictures and translations. |
| Home Assistant | [`ha.py`](../fooodie/ha.py), [`assist.py`](../fooodie/assist.py), [`assist_sentences.py`](../fooodie/assist_sentences.py) | To-do list, notifications, voice assistant automation and answers. |
| Interface | [`panel.html`](../fooodie/panel.html), [`card.js`](../fooodie/card.js), [`i18n.py`](../fooodie/i18n.py), [`de.json`](../fooodie/de.json), [`languages/`](../fooodie/languages) | Sidebar page, dashboard card, built-in languages. |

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
