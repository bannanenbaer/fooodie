<p align="center"><img src="images/logo.png" alt="Fooodie" width="420"></p>

<h1 align="center">Fooodie for Home Assistant</h1>

<p align="center">
  Plan the family's meals together – import recipes, plan the week, let everyone vote,<br>
  cook step by step and fill the shopping list, all inside Home Assistant.
</p>

<p align="center">
  <a href="https://www.bestpractices.dev/projects/17396"><img src="https://www.bestpractices.dev/projects/17396/badge" alt="OpenSSF Best Practices"></a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/bannanenbaer/fooodie"><img src="https://api.scorecard.dev/projects/github.com/bannanenbaer/fooodie/badge" alt="OpenSSF Scorecard"></a>
  <a href="https://api.reuse.software/info/github.com/bannanenbaer/fooodie"><img src="https://api.reuse.software/badge/github.com/bannanenbaer/fooodie" alt="REUSE status"></a>
  <a href="https://codecov.io/gh/bannanenbaer/fooodie"><img src="https://codecov.io/gh/bannanenbaer/fooodie/graph/badge.svg" alt="Codecov"></a>
</p>

<p align="center">

**English** · [Deutsch](README.de.md) · [Español](README.es.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Nederlands](README.nl.md)

**[▶ Try the live demo](https://bannanenbaer.github.io/fooodie/)** – runs in your browser with a made-up family, nothing is saved.

AI features are optional – also fully local with Ollama (AI pictures then with your own image server, or switched off; [AI](#ai-optional)).

</p>

<table align="center">
  <tr><th>Home Assistant OS / Supervised</th><th>Home Assistant Container / Core</th></tr>
  <tr><td align="center"><b>App</b> (recommended)</td><td align="center"><b>Integration</b> via HACS</td></tr>
  <tr>
    <td align="center"><a href="https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fbannanenbaer%2Ffooodie"><img src="https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg" alt="Add the Fooodie app repository to Home Assistant"></a></td>
    <td align="center"><a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=bannanenbaer&amp;repository=fooodie-integration&amp;category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open Fooodie in HACS"></a></td>
  </tr>
</table>

<p align="center">Not sure which one? See <a href="#app-or-integration">App or integration?</a></p>

**Languages:** English, German, Spanish, French, Dutch and Italian are built in. For any other language, the AI you
connect translates the whole app into the language set in Home Assistant (Settings → Language) – every text can be
corrected afterwards in a built-in editor.

**Contents:** [Features](#features) · [App or integration?](#app-or-integration) · [Installation as an app](#installation-as-an-app) ·
[Installation via HACS](#installation-via-hacs-integration) · [Switching from Mealie](#switching-from-mealie) ·
[Options](#options-selection) · [Security notes](#security-notes) · [Development](#development) · [License](#license)

## Features
<p align="center"><img src="images/screenshots/demo.gif" alt="Fooodie demo: the week plan, voting by swiping, then the cooking mode" width="800"></p>

| Week plan | Voting | Cooking mode | Shopping list |
|---|---|---|---|
| [<img src="images/screenshots/plan-phone.png" alt="Week plan on a phone" width="190">](images/screenshots/plan-desktop.png) | [<img src="images/screenshots/vote-phone.png" alt="Voting by swiping on a phone" width="190">](images/screenshots/vote-desktop.png) | [<img src="images/screenshots/cooking-phone.png" alt="Cooking mode on a phone" width="190">](images/screenshots/cooking-desktop.png) | [<img src="images/screenshots/shopping-phone.png" alt="Shopping list on a phone" width="190">](images/screenshots/shopping-desktop.png) |

<sub>Phone pictures – tap one for the desktop view. Made with [`tools/screenshots.py`](tools/screenshots.py) from the [online demo](https://bannanenbaer.github.io/fooodie/) (made-up family and recipes, drawn pictures).</sub>

- **Recipes** – import from a link (schema.org recipe data, also step pictures), from pasted text, from photos or PDFs
  (text recognition plus optional AI), via a bookmarklet for sites that block downloads, or write them yourself.
- **Meal plan with voting** – suggest dishes per day, everyone votes (👍 / 👎 / ⭐), majority decides; admins can fix a day.
  Swipe voting from a phone notification.
- **AI plan** – fills free days with variety rules: main dishes only, simple and cheap on weekdays, no meat or the same side
  twice in a row, the same kind of dish (burger, soup, curry …) at most once a week, the same recipe at most every 4 weeks.
  Allergies are never planned, disliked dishes less often. If nothing fits, it can search the web for the best-rated recipe and
  import it.
- **Menus** – starter, sides and dessert for each day's dish (recipe or free text), included in the shopping list.
- **Cooking mode** – step by step with the ingredients of each step, timers, servings scaling, landscape mode. A web page cannot
  ring on a locked phone: for that, have timers announced on a speaker or sent to
  your phone as a push (settings, “Reminders & timers”).
- **Shopping list** – adds up the ingredients of the chosen dishes and fills a Home Assistant to-do list (built-in shopping
  list, Bring!, Todoist …), sorted by supermarket section. Understands units and names in English, German, Spanish, French,
  Dutch and Italian (“2 onions” + “1 onion”, “1 lb ground beef” + “500 g beef mince”, “2 cucharadas”, “3 gousses d'ail”);
  lines in another language than the list are rewritten once by the AI and then added up as well.
- **Shopping at retailers** (Germany) – puts the shopping list into the cart at Picnic, a to-do list or your own script – only the cart, never an order; see [below](#shopping-at-retailers-germany).
- **Activities** – days without cooking (leftovers, eating out …) with their own frequency and weekdays.
- **AI pictures** – one click paints a photo for recipes without one (image AI in Home Assistant, an AI provider such as
  OpenAI or Gemini, your own image server – Automatic1111/Forge, Fooocus or OpenAI-compatible – or a free service).
  Not happy with a picture? Ask for a new one with a wish (“with more noodles”); the old one stays until you take the new one.
  If a text AI is set up, it gets the title, ingredients and steps of the recipe and your wish, and describes the dish.
  The image service you chose gets this description, or without one the title, main ingredients and your wish. Phone numbers
  and mail addresses are left out as far as Fooodie recognises them.
- **Pantry** (optional) – scan barcodes (Open Food Facts), expiry dates, minimum stock.
- **Ratings, allergies & preferences** – preferences are stored encrypted and only shown to their owner. Recipes, cooking mode, the TV and printed recipes mark what somebody in the family must not eat, without names; the voice assistant says it, too. Common allergens (the 14 EU allergens, in all six languages) also match their typical ingredients, e.g. “shellfish” → shrimp, mussels.
  > **Note:** Fooodie only recognises allergens by the words in the ingredient list and the steps. It can miss some – e.g. in ready-made products, under unusual names, with typos, or as traces. Always check the ingredients and packaging yourself. We accept no responsibility.
- **Reminders** via the Home Assistant companion app (vote, thaw, missing groceries).
- **Voice assistant** – “What's for dinner today?”, cooking step by step by voice, shopping list, planning and voting through
  Home Assistant Assist, in every language Fooodie speaks.
- **Languages** – English, German, Spanish, French, Dutch and Italian built in, any other language translated by the AI;
  recipes can be translated on request.

## App or integration?
| | App (add-on) | Integration (HACS) |
| --- | --- | --- |
| Home Assistant OS / Supervised | ✅ | ✅ |
| Home Assistant Container / Core | – (no apps) | ✅ |
| Meal plan, voting, AI plan, cooking mode, shopping list, pantry, reminders, voice assistant, translations | ✅ | ✅ |
| Sidebar panel and dashboard card | ✅ (dashboard card through Home Assistant's Ingress; `rest_command` as fallback) | ✅ (built in, nothing to configure) |
| Who is who | the Home Assistant login through Ingress (sidebar and dashboard cards); an API key in the `rest_command` on the fallback | the Home Assistant login of every request |
| Import from web pages | Import browser (Chromium) – also pages that build their recipe with JavaScript | Page as delivered (schema.org recipe data); otherwise the bookmarklet or “Paste text” |
| Photos and PDFs | Text recognition (Tesseract, poppler) plus AI | AI only (PDF text is read without AI) |
| Pictures on a network storage (NAS), database backup to the NAS | ✅ | – (pictures in `/config/fooodie`, part of the HA backup) |
| Direct port with API keys | ✅ (optional) | – (long-lived access token on `/api/fooodie/…`) |
| Runs | in its own container | inside the Home Assistant process |

**Which one?** Home Assistant OS or Supervised: the **app** – it can do everything and is kept apart from Home Assistant.
Home Assistant Container or Core: the **integration**. Use **only one of the two** on the same Home Assistant – each keeps
its own database, so plans, reminders and the shopping list would be handled twice. The integration warns when it finds
the app running (when adding it and as a repair under Settings → System → Repairs). To switch, there is no automatic
data transfer yet: recipes come along via their links (batch import) or Mealie.

## Installation as an app
[![Add the Fooodie repository to your Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fbannanenbaer%2Ffooodie)

1. Click the button above, or in Home Assistant: **Settings → Apps → App store → ⋮ → Repositories**, add
   `https://github.com/bannanenbaer/fooodie`.
2. Install and start **Fooodie**, then open it in the sidebar.
3. A Home Assistant administrator gets a short **setup**: who plans and votes (people from Home Assistant), which AI to use,
   which to-do list is the shopping list, recipes from Mealie and the bookmarklet, network storage for pictures, and the
   language. Everything can be changed later under ⚙ Settings, and the setup can be run again from Settings → Tools.

### AI (optional)
Pick one in the setup or under Settings → AI:
- **An AI already set up in Home Assistant** (Google, OpenAI, Anthropic, Ollama … integrations) – easiest; Fooodie never sees
  the key.
- **AI providers** as a list, asked in the order you set: **Ollama** (local: address, e.g. `http://ollama.local:11434`, and
  model), **Google Gemini**, **Anthropic Claude**, **OpenAI** and any **OpenAI-compatible** service (OpenRouter, LM Studio,
  LocalAI …). Keys are stored in the app and never shown again.

Without AI everything works except reading recipes from text/photos, the AI plan suggestion, AI pictures, translating the
app or a recipe, voice sentences for AI-translated languages and understanding shopping-list lines in other languages.

### Dashboard card and voice assistant
**Loading the card (app only, once):** the integration brings the card itself; with the app, save
[`fooodie-loader.js`](https://raw.githubusercontent.com/bannanenbaer/fooodie/main/fooodie/fooodie-loader.js) as `/config/www/fooodie-loader.js` (if `/config/www` does not exist yet, create it and restart Home Assistant once) and add `/local/fooodie-loader.js` under **Settings →
Dashboards → ⋮ → Resources** as a *JavaScript module*. The loader opens an Ingress session for the logged-in user and
loads the card from the installed app – it always matches the app's version and never needs an update. It needs the Fooodie sidebar entry visible to the user (not “Administrators only”).

The dashboard card (`type: custom:fooodie-card`) talks to Fooodie through Home Assistant's Ingress of the app, as the
logged-in Home Assistant user – no device key, nothing else to set up (the card finds the Fooodie app panel itself; it must not
be hidden by an “Administrators only” setting for users who are no admins). The voice assistant, and cards where Ingress is
not available, use two REST commands. Add them to
`configuration.yaml` (or a package) and restart Home Assistant once. The host name is shown under **Settings → Apps → Fooodie**
(“Hostname”, e.g. `a1b2c3d4-fooodie`):

```yaml
rest_command:
  fooodie_get:
    url: "http://a1b2c3d4-fooodie:8098/api/{{ path }}"
    method: get
    #headers:                                 # only for cards without Ingress – see below
    #  X-Api-Key: !secret fooodie_read_key
    timeout: 20
  fooodie_post:
    url: "http://a1b2c3d4-fooodie:8098/api/{{ path }}"
    method: post
    content_type: "application/json; charset=utf-8"
    payload: "{{ (data | default({})) | to_json }}"
    timeout: 60
```

The commented-out `headers` lines (remove the `#`) are only needed for cards that cannot use Ingress (card option `ingress: false`, or a loaded card that cannot renew its Ingress session): create a key with the right **“Read only”** under ⚙ Settings → API keys and put it into `secrets.yaml`
as `fooodie_read_key`, then reload the REST commands (Developer tools → YAML → REST commands) or restart Home Assistant. Such cards then show the plan and the recipes; voting and planning go through the sidebar or a card
that uses Ingress. A card with the option `direct` talks to the app's direct port itself and gets only what the home network
gets there. It shows no plan any more: remove `direct` (or the older `direkt`) – the card then uses Ingress, or with `ingress: false` the REST commands with the key above. The `X-Fooodie-Key` lines of older configurations carried device keys and can be removed.

Up to version 0.7.0 these variables were called `pfad` and `daten`. The card and the voice assistant send both names, so an
older configuration keeps working – but please switch to `path` and `data` when you touch it.

Then switch on **Settings → Language → Voice assistant**. Fooodie creates the automation “Fooodie – voice assistant” itself
(sentences in all its languages); switching it off removes it again.

**Your own automations** (fill the shopping list, scan a barcode) need an API key since 0.9.2 – the HA address alone is
no proof, other apps in the host network share it. Create a key with the right **“Shopping only”** under ⚙ Settings →
API keys (it can fill the shopping list and scan barcodes, but change nothing else), put it into `secrets.yaml` as
`fooodie_api_key` and give your automations a REST command of their own (not `fooodie_post`, which the cards and the
voice assistant use without a key):

```yaml
rest_command:
  fooodie_automation:
    url: "http://a1b2c3d4-fooodie:8098/api/{{ path }}"
    method: post
    headers:
      X-Api-Key: !secret fooodie_api_key
    content_type: "application/json; charset=utf-8"
    payload: "{{ (data | default({})) | to_json }}"
    timeout: 60
```

The key belongs only in the `X-Api-Key` header – never in the address (`?key=…`) or in `data`.

> **Who can use such a key:** every user of Home Assistant can call a `rest_command` with any path and data, also people
> who may only view in Fooodie or are not listed there. A key in it gives all of them its rights. So never put a
> **“Full”** key into a `rest_command`. With a **“Shopping only”** key they can fill the list and scan barcodes, and the
> answers show them the planned dishes with their days, which of their ingredients are at home, and the names of the
> people in Fooodie. To allow less, write the address out (`…/api/shopping/fill`) instead of `{{ path }}`: they then no
> longer see the names, but still the dishes and those ingredients. Scanning barcodes then needs a REST command of its
> own with `…/api/shopping/barcode`. A **“Read only”** key in `fooodie_get` shows them the family's plan, recipes and
> pantry, even with “Only the people listed” switched on: leave it out if you use that setting.

### Device keys (retired)
Up to 0.9.2.8 dashboard cards confirmed their device and got a device key (“Device: iPad (App)” under ⚙ Settings →
API keys). Since 0.9.2.10 the cards talk to Fooodie through Ingress, as the logged-in Home Assistant user, so device keys are
no longer needed: no new ones are issued, the app removes all existing ones when it starts, and the card deletes its stored
key from the browser. Cards that cannot use Ingress need an API key in the `rest_command` instead (see above). Delete keys
of the type “Shopping only”, “Full” or “Read only” only if you know no automation or card uses them any more.

## Installation via HACS (integration)
For **Home Assistant Container or Core** (no apps there) – or if you prefer an integration – Fooodie is also available as
a custom integration through [HACS](https://hacs.xyz). Read [App or integration?](#app-or-integration) first.

[![Open the Fooodie repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=bannanenbaer&repository=fooodie-integration&category=integration)

1. Install HACS if you have not yet ([instructions](https://hacs.xyz/docs/use/)).
2. Click the button above (it opens Fooodie directly in the HACS of your Home Assistant and adds it as a custom
   repository) – or in HACS: **⋮ → Custom repositories**, add `https://github.com/bannanenbaer/fooodie-integration` with the type
   **Integration**. HACS installs the `fooodie.zip` of the latest release of its own repository
   [`fooodie-integration`](https://github.com/bannanenbaer/fooodie-integration) – it is published there automatically with
   every Fooodie release.
3. Download **Fooodie** in HACS and **restart Home Assistant**.
4. **Settings → Devices & services → Add integration → Fooodie** and confirm.
   [![Add the Fooodie integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=fooodie)
5. Open **Fooodie** in the sidebar. A Home Assistant administrator gets the same guided setup as in the app.
6. The dashboard card is there right away: add a card of type **Fooodie** (`type: custom:fooodie-card`) – no resource and
   no `rest_command` needed.

**Installed from `bannanenbaer/fooodie` before?** In HACS remove that custom repository (your data in `/config/fooodie`
stays), add `https://github.com/bannanenbaer/fooodie-integration` and download Fooodie again. The integration has its own
repository because the Home Assistant marketplace takes no repository that also contains an app.

Data lives in `/config/fooodie` (database, pictures, settings, languages) and is part of every Home Assistant backup.
Scripts and automations reach the API at `/api/fooodie/…` with a [long-lived access
token](https://www.home-assistant.io/docs/authentication/#your-account-profile) of the person they act for (the same paths as
the app's `/api/…`).

**Performance:** the integration runs *inside* the Home Assistant process. It never blocks Home Assistant's event loop –
every database, picture, PDF and network job runs in the executor or in a small worker pool of its own (3 threads),
background jobs run on timers, large uploads are limited (64 MB) and pictures are streamed from disk. The start stays short:
the database migrations run in the background after setup. Measured with the tests (see the pull request that added the
integration): setup ≈ 0.2 s, typical API answers 5–15 ms. Still, AI requests, imports and translations use CPU and memory of
the machine Home Assistant runs on – if Home Assistant feels slow, or you see “Detected blocking call” or other errors
from `custom_components.fooodie` in the log, please [open an issue](https://github.com/bannanenbaer/fooodie/issues) with
the log lines (Settings → System → Logs) and your Home Assistant version.

## Shopping at retailers (Germany)
In Germany, Fooodie can put the lines of your shopping list into an online retailer's **cart**. Once a retailer is switched
on and ready, the **“Shopping list”** window shows a button **“🛒 Into the cart at: Picnic”** at the top (step 1). It sends
the open lines that are on the Home Assistant shopping list right now. Afterwards Fooodie shows per line: ✓ in the cart
(for a to-do list or a script: handed over), ✗ the retailer found nothing, ? no answer in time – maybe in the cart, please
check, … not sent this time (the press ran out of its 2 minutes). More than 100 lines: the rest is counted below the result. For both, press “Send the rest”. Lines marked ✗ are tried again first. If a whole batch was not found, close the result, change those lines on the Home Assistant shopping list – correct the wording, or tick them off for now and add them back once the rest is sent (a ticked line is no longer open) – and open “Shopping list” again. Lines with a weight, a volume or several pieces (“3 Eier”) go into the cart once and get **“check the amount”** (not on a to-do list): the retailer picks the product and the pack size. Only packs (“2 Dosen Tomaten”, “Toastbrot 3x”) are counted. **Always check the cart in
the retailer's app before you order.**

Fooodie remembers what it sent and does not send it twice: the button shows how many lines were already sent, lines not
found are tried again at the next press, “?” lines count as sent. “Send all again” asks first and then starts over (more than 100 lines: then “Send the rest” as usual). Lines are recognised by their text: a line ticked off and added again before the next press counts as already sent – use “Send all again” for it.

- **Cart only.** Fooodie never orders, pays or books a delivery slot. It calls nothing but Home Assistant actions: the
  retailer integration's cart action, `todo.add_item` on a list you chose, or a script an admin chose.
- **Who may send:** people who may plan. Not automations' API keys, read-only people, the voice assistant or anonymous calls.
- **Set up** (admins): ⚙ Settings → Shopping → “Put the shopping list into the cart at”. Several retailers can be switched
  on; each gets its own button. For a to-do list or your own script, also choose it below (a list other than the shopping list itself): “To-do list for “Shopping at
  retailers” (e.g. Bring!)” or “Own script for “Shopping at retailers” (gets the item list)”. Only offered when Home
  Assistant's country is Germany.

| Retailer | How | State |
|---|---|---|
| Picnic | official Home Assistant integration [Picnic](https://www.home-assistant.io/integrations/picnic/) | available – while it is not installed, the settings show the link “Picnic – install ↗” to Home Assistant's own setup |
| Knuspr, REWE, Flink | – | greyed out: no official integration with a cart action yet; offered by itself once an integration with that name and a cart action is installed |
| A to-do list (e.g. Bring!) | `todo.add_item` | available – the lines go to the list as they are |
| Own connection | a Home Assistant script | available – see below |

**Picnic in three steps:** 1. In the settings tap “Picnic – install ↗” (or Home Assistant → Settings → Devices & services →
Add integration → Picnic) and sign in **in Home Assistant** – Fooodie never sees your Picnic login. 2. In Fooodie switch on
Picnic under ⚙ Settings → Shopping. 3. Once the shopping list is filled, open “Shopping list” again: the button at the top
puts the lines that are on it now into the Picnic cart. Check the cart in the Picnic app and order there.

**Own connection (script):** an admin chooses the script; Fooodie calls exactly that stored script – never one named by the
browser – and passes the lines as `items`, each with `text` (the line), `what` (what to search for), `amount` (how many) and
`check` (amount to check). The script decides what to call and should finish within about 30 seconds; if it fails, all its
lines show ✗ and go again at the next press – what the script had already added may then be in the cart twice. An example with a placeholder action:

```yaml
# Fooodie calls this script with the variable `items` (see above),
# one entry per line of the shopping list: {text, what, amount, check}
alias: Fooodie – into my shop's cart
fields:
  items:
    description: Lines of the shopping list from Fooodie
mode: single
sequence:
  - repeat:
      for_each: "{{ items }}"
      sequence:
        - action: example_shop.add_to_cart      # the cart action of your shop's integration
          data:
            product: "{{ repeat.item.what }}"
            quantity: "{{ repeat.item.amount }}"
```

Fooodie stores no retailer API keys or retailer logins. A retailer with an **official** customer API key could be added
later – only an official key, with cart rights only, entered by an admin, stored like Fooodie's other secrets and never sent
to the browser. As long as no retailer offers that, there is no such field.

> **Please note:** the retailer integrations are made by third parties; Fooodie gives no guarantee that they work or keep
> working. Unofficial integrations (e.g. custom integrations from HACS) use interfaces the retailer did not publish and may
> break its terms of use – using them is at your own risk. **Privacy:** the lines of your shopping list go through the
> integration to the retailer – or, with a to-do list such as Bring!, to that service. Picnic, Knuspr, REWE, Flink and Bring!
> are trademarks of their owners; Fooodie is not affiliated with or endorsed by them.

## Switching from Mealie
Settings (⚙ in the sidebar) → **Import** → **Switch from Mealie** (also offered in the setup) → “Copy recipes from Mealie”. If the Mealie integration is set up in
Home Assistant, that is all. Otherwise enter the Mealie address and an API token (Mealie → profile → API tokens); the token is
used once and not stored. Recipes come over with ingredients, steps, servings, time, picture and source link; running it again
skips what is already there. Mealie itself is not changed.

## Options (selection)
| Option | Meaning |
|---|---|
| `language` | `auto` (HA user language, otherwise English), `en`, `de`, `es`, `fr`, `nl`, `it` – or any AI-translated language |
| `voters`, `admins`, `read_only` | who may plan/vote, who is admin, who may only view (HA display names) |
| `shopping_list` | to-do entity the app fills (default `todo.shopping_list`, empty = off) |
| `print_script` | optional script that prints the shopping list |
| `notify` | phones for reminders: `Name=mobile_app_xyz`, one per line |
| `home_network_write` | changes from the home network without HA only with an API key (default) |
| `voice_assistant` | `on` creates the Home Assistant automation for Assist, `off` removes it |
| `ai_providers` | AI providers in the order they are asked (set up under ⚙ Settings → AI) |

The settings are changed in the app (⚙ Settings); the names above are the keys in its settings file and the API.
Settings, database and files of version 0.7.0 (which used German names) are moved over automatically on the first start
of 0.8.0; a copy of the old database is kept as `/data/fooodie.db.before-0.8.0`.

## Security notes
- Only **Home Assistant administrators** can open and change Fooodie's settings (checked with Home Assistant for the
  logged-in user). If Home Assistant cannot tell, the app's own `admins` list applies.
- Admin actions (fix a day, clear a day, approve for everyone, delete) need a verified person: the sidebar (Ingress) or an API key.
- Dashboard cards send no login and no key of their own: through Ingress the Supervisor tells Fooodie which Home Assistant
  user is logged in, as in the sidebar. Without Ingress they read with the API key of their `rest_command`.
- The voice assistant only answers requests from a real run of its own automation (Fooodie looks the run up in Home
  Assistant) and uses the rights of the person who spoke; voice satellites count as the household and never vote.
- Home Assistant records service calls (`call_service`) in its database. Login tokens and keys never appear there (cards
  send none; the API key of a `rest_command` stays in `secrets.yaml`), but the data of the calls does. To keep it out of the
  database and backups, use this Recorder exclusion:

  ```yaml
  recorder:
    exclude:
      event_types:
        - call_service
  ```
- The recipe import browser cannot reach local-network addresses and gets no credentials.
- The sidebar uses Home Assistant Ingress; the logged-in HA user is taken from the Supervisor.
- The direct port is disabled by default. If you enable it, writing requires an API key (created in the app settings), and
  reading family data requires an API key.
- Filling the shopping list and scanning barcodes need an API key or a known person (sidebar, card through Ingress), also
  from Home Assistant itself.
- Too many unknown keys from one address are answered with 429 for ten minutes. Device keys of earlier versions are
  removed when the app starts.
- API keys are stored only as hashes with an app-wide pepper (`key_pepper` in `/data`; in the integration in
  the `fooodie` folder of the Home Assistant configuration directory, usually `/config/fooodie`). A request is checked
  with an HMAC-SHA256 of the key and the pepper; in addition each key has an Argon2id hash (64 MiB, random salt per key),
  or PBKDF2-SHA256 with 600 000 iterations where the system has no Argon2id. PBKDF2 hashes of older versions (200 000
  iterations) stay valid and are replaced as soon as a use can upgrade them. Exception: a damaged pepper file (shorter
  than 32 bytes) is replaced and kept as `key_pepper.short`; keys made with it have to be created again. If the app
  reports that the pepper could not be stored, first fix that storage and restart, then create the keys again. Since
  0.8.0 API keys created with 0.7.0 are invalid and have to be created again.
- Allergies and preferences are encrypted with AES-256-GCM, which every system can read, bound to the person; the key
  stays in the app's `/data` (in the integration in the `fooodie` folder of the Home Assistant configuration directory).
  Test versions of 0.9.2.9 stored them with AES-256-GCM-SIV; such entries are converted the first time preferences are
  read on a system with GCM-SIV (OpenSSL 3.2 or later) – a system without it cannot read them:
  plans do not consider them (the log says so), and they have to be entered again.
  If the key's storage is not ready yet, the conversion waits and is tried again (the log says so); before moving such
  data to a system without GCM-SIV, restart the app (the integration: Home Assistant) after the data was last restored and open the allergies once: the
  log must then say “GCM-SIV preferences entries converted to AES-256-GCM: N, not readable: 0” (any N, also 0) and no “wait” line.
  If the database is put back without its key (`preferences.key2`), nothing new is saved until the matching key is
  put back or those entries are removed in the sidebar, where they show as “not readable” (the log says so) – a new key would make one of the two sets unreadable.
- The app runs under its own AppArmor profile ([`fooodie/apparmor.txt`](fooodie/apparmor.txt)), which only allows what it needs; Home Assistant
  therefore rates it 8 instead of 7.

## Development
Actively maintained – bugs get fixed, new features follow feedback. Ideas are welcome in the [Discussions](https://github.com/bannanenbaer/fooodie/discussions/categories/ideas).

Python standard library HTTP server ([`server.py`](fooodie/server.py)), SQLite ([`db.py`](fooodie/db.py)), a single web component ([`card.js`](fooodie/card.js)) for sidebar and
dashboard.
```bash
cd fooodie
python -m unittest discover -s tests -t .
```
The tests run in German mode (`FOOODIE_LANGUAGE=de`) and check the German texts.

### Integration
The Home Assistant integration ([`custom_components/fooodie`](custom_components/fooodie)) is a thin adapter around the same
core: [`api.py`](fooodie/api.py) answers the API for both, [`runtime.py`](fooodie/runtime.py) decides where settings and
background work go. [`tools/integration_build.py`](tools/integration_build.py) bundles the core into the integration
(generated, not in git) and packs the HACS release asset; its tests use pytest-homeassistant (Python 3.14):
```bash
pip install --require-hashes --no-deps -r tools/requirements-integration.txt
python tools/integration_build.py
python -m pytest --cov --cov-config=tests/coverage.ini
```
App and integration always have the same version (`config.yaml` and `manifest.json`, checked by `integration_build.py --check`).

The Home Assistant marketplace takes no repository that also contains an app, so the integration is published to its own
repository [`bannanenbaer/fooodie-integration`](https://github.com/bannanenbaer/fooodie-integration). It is generated, never
edited there: after every signed release [`integration-publish.yml`](.github/workflows/integration-publish.yml) puts the
output of `python tools/integration_build.py --repo DIR` (the built integration, [`integration-repo/`](integration-repo) with
its README, `hacs.json` and checks, the license) into that repository, tags the same version and attaches the signed
`fooodie.zip`. Changes to the integration therefore always go into this repository.

### Translations
The code contains English texts; German lives in [`de.json`](fooodie/de.json) (server) and `FOOODIE_DE` (card). Code, comments and data names are English; German remains
only where it is data – the German recipe vocabulary (ingredient catalogue, classification patterns, voice sentences).
[`migrate.py`](fooodie/migrate.py) moves data written by 0.7.0 (German table, column, setting and file names) to the current names.

Built-in languages live in `fooodie/languages/<code>.json`. When you add or change an English text, keep them complete:
```bash
python tools/languages.py check                  # missing, extra and suspicious texts (exit code 1 on errors)
python tools/languages.py backfill --ai claude   # translate missing texts with an AI (key from ANTHROPIC_API_KEY;
                                                 # also openai, gemini, ollama), check and add them
python tools/languages.py pending                # or: export missing texts to tools/pending/ to translate by hand,
python tools/languages.py apply                  #     then check and add them
python tools/languages.py new pt --ai claude     # add a new built-in language
```
Every translation is checked: placeholders and emoji kept, nothing left in English, the right script, informal address,
line breaks, length. The same check runs inside the app after an AI translation (Settings → Language → Edit translation)
and on GitHub for every push ([`.github/workflows/check.yml`](.github/workflows/check.yml)).

This README and the changelog are available in every built-in language: `README.<code>.md` and
`fooodie/changelog/<code>.md` (English: `README.md` and `fooodie/CHANGELOG.md`, which Home Assistant shows). A test checks
that every language has the same versions in its changelog.

### Shopping list languages
The shopping list understands ingredients, units and plurals in German, English, Spanish, French, Dutch and Italian
([`ingredients.py`](fooodie/ingredients.py), [`ingredients_en.py`](fooodie/ingredients_en.py), [`ingredients_world.py`](fooodie/ingredients_world.py)) and writes units, packs and shop sections in that language. Lines in other
languages are rewritten once by the AI into the language of the list. Adding up works best with metric units.

### Online demo
[`.github/workflows/pages.yml`](.github/workflows/pages.yml) publishes a demo on GitHub Pages on every push to `main`. It runs the unchanged
[`panel.html`](fooodie/panel.html) and [`card.js`](fooodie/card.js) with a mock layer ([`demo/mock.js`](demo/mock.js)) that answers the API in the browser – no Home Assistant,
no network, nothing is stored. The made-up family and recipes are in [`demo/recipes.json`](demo/recipes.json); the pictures are drawn
by [`tools/demo.py`](tools/demo.py), which also runs the real app once on a temporary database to compute recipe details, filters,
pantry and shopping list. Build and look at it locally:
```bash
python tools/demo.py build _site
python -m http.server -d _site 8000     # then open http://localhost:8000 (?lang=de for German)
```

### Ready-built images
[`.github/workflows/images.yml`](.github/workflows/images.yml) builds the image for amd64 and aarch64 on every push to `main` that touches `fooodie/` and
publishes it as `ghcr.io/bannanenbaer/{arch}-fooodie:<version>` (pull requests only build). [`config.yaml`](fooodie/config.yaml) points Home
Assistant to it (`image:`), so installing and updating is a download instead of a build on the device. A published
version is never overwritten: bump `version` in [`config.yaml`](fooodie/config.yaml) for a new image, and merge the bump only when the code is
final. Right after such a merge the update can fail for the few minutes the build takes. To test a local copy under
`/addons`, remove the `image:` line there, then Home Assistant builds from the Dockerfile.
The images are signed with Cosign (keyless, GitHub OIDC). Home Assistant's security rating does not count that today.

## License
Copyright (c) 2026 bannanenbaer (https://github.com/bannanenbaer/fooodie)

From the next release after 0.8.0 on, Fooodie is free software under the
[GNU Affero General Public License v3.0 or later](LICENSE) (AGPL-3.0-or-later). Anyone who distributes Fooodie, or a
changed version of it, or offers a changed version as a service over a network, must make the complete source code
available under the same license.

Versions up to and including 0.8.0 (and their published images) remain under the PolyForm Noncommercial License 1.0.0.
