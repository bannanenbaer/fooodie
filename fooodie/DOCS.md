# Fooodie

Plan the family's meals together inside Home Assistant.

## First steps
1. Open **Fooodie** in the sidebar. As a Home Assistant administrator you get a short setup: people, AI, shopping list,
   recipes (Mealie, bookmarklet), network storage and language. It can be run again under ⚙ Settings → Tools.
2. Import a few recipes with **＋ Recipe** (link, text, photo/PDF) or write them yourself.
3. Tap a day to suggest a dish, or use **AI plan** to fill the week. **Send for vote** notifies everyone (setting `notify`).
4. **Shopping** adds up the ingredients and fills the to-do list from the setting `shopping_list`.

## AI plan rules
Main dishes only; Monday–Friday at most medium effort and cost; no meat or the same side twice in a row; the same kind of
dish (burger, soup, curry …) at most every 7 days; the same recipe at most every 28 days. Allergies are never planned.
If nothing fits a day, the app searches the web (Google via Gemini if a key is set, otherwise DuckDuckGo), reads the star
ratings of the recipe pages and imports the best-rated matching recipe. Chefkoch, REWE and EDEKA are skipped.

## Allergies
Everyone enters their own allergies (welcome dialog, menu “🥜 My allergies & preferences”); they are stored encrypted and
never go to an AI. The common allergens – the 14 EU allergens (Regulation (EU) No 1169/2011, Annex II) plus the US and
Canadian lists – also match their typical ingredients in all six languages, e.g. “shellfish” → shrimp, Garnelen, moules.
The automatic (AI) plan never picks a dish with an allergy. Anyone can still suggest such a dish by hand – it then shows
an allergy warning in the plan. The recipe, cooking mode and the TV view mark the ingredients – recipe and cooking mode the steps, too – that anyone
in the family must not eat: “⚠ allergy” without a name, on every device; your own as “⚠ your allergy” in your sidebar. So others can see what is
avoided, but not by whom; nobody sees another person's list.
A printed recipe and the PDF have the same marks and the date they were made – allergies entered later are not on the
paper. The voice assistant names the ingredients when cooking starts and again at their step; a voice service in the cloud
gets these sentences like everything else it reads out. If the allergies cannot be checked, views, paper and voice say so. If stored allergies cannot be read
(e.g. the key was lost with a restore), the AI plans nothing and the plan shows a hint – put the key file (`preferences.key2`) back,
or remove the entries shown as “not readable” under “🥜 My allergies & preferences” and enter them again.
Fooodie knows people by their Home Assistant display name: give every user a name of their own. Two users with the same name share one
list of allergies, and a new user given the name of a removed one sees that person's list – have the old entries removed first.
A recipe whose steps are longer than 200,000 characters (about 100 pages) is not checked; it counts as unsuitable for everyone with an allergy.

> **Note:** Fooodie only recognises allergens by the words in the ingredient list and the steps. It can miss some – e.g. in ready-made
> products, under unusual names, with typos, or as traces. Always check the ingredients and packaging yourself. We accept
> no responsibility.

## Switching from Mealie
Settings → Import → “Switch from Mealie”: copies all recipes in one go (via the Mealie integration in HA, or Mealie address + API token).

## Language
`language: auto` follows the Home Assistant user's language. English, German, Spanish, French, Dutch and Italian are built in; for other languages open
Settings → Language → “✨ Translate Fooodie into …” – the connected AI translates all texts, and “✏️ Edit translation” lets you
correct any of them (your corrections survive a new AI run).

## Voice assistant
Settings → Language → Voice assistant: **On**. Fooodie then creates the automation “Fooodie – voice assistant” in Home
Assistant with sentences in all its languages (built in: English, German, Spanish, French, Dutch, Italian; AI-translated languages
get AI-written sentences). Ask for example “What's for dinner today?”, “What do I need for lasagne?”, “Start the cooking mode” /
“next step”, “Add the ingredients for tomorrow to the shopping list”, “Plan lasagne for Saturday”, “I vote for lasagne”.
When a recipe's cooking mode is open, “next step”, “step back”, “repeat the step” and “stop cooking” also update that visible page.
Nobody has to be a Home Assistant administrator for it.
It needs `rest_command.fooodie_post` (see “Dashboard card” below). Voice satellites count as the household: they may suggest,
swap and fill the shopping list but never vote; voting works where Home Assistant knows the person (Assist in the app).
This also holds with “Only listed users” on: that setting is about people, a satellite keeps the household's rights.

## Kitchen timers
Cooking mode shows a timer at every step with a time in minutes or hours, in all six languages (for “10–12 minutes” the
lower value); for any other time use “⏱ Timer” at the top of cooking mode. It sets your
own timers: once, “every 30 minutes, 4 times” or “daily at 18:00, 3 days” – and who gets a push when it rings (only people who may
plan; a kiosk tablet never) – as a critical push that sounds even in silent mode, also when the announcement below is off. Timers run in Fooodie itself: closing cooking mode, another device or a restart does not stop them.
A running timer ends only with a second tap (“Stop?”) within 5 seconds, so that a slip of the finger does not end it; one that
repeats ends as a whole then. When it rings, one tap ends just this ringing, and its next times stay.
A due timer rings on every open Fooodie page (red bar) until someone taps it; one nobody answers goes quiet after 12 hours.
Browsers play sound only after a tap: tap the page once (any button) on each device that should ring.
Settings → Reminders → “Announce kitchen timers through Home Assistant” (off by default) also announces them on speakers (each at
its own volume, set back afterwards) and as a critical push (for a timer set by someone
who may only view, such as a kitchen tablet, it names the dish of the recipe step or just “Kitchen timer”). On iPhone/iPad allow critical alerts once for the Home Assistant app.
A daily timer repeats every 24 hours: across a change to or from summer time it rings one hour early or late.

## Recipes in another language
In the recipe editor, “🌐 Translate into my language” lets the AI translate title, ingredients and steps. You see the result in the
editor first – nothing is saved until you press Save.

## Settings
Only Home Assistant administrators see ⚙. The settings are grouped: People, Planning (incl. activities and side dishes),
Voting, Reminders, Shopping, AI, Import (bookmarklet, Mealie), Language, Storage & security, Tools. Changes are saved
immediately; the side dishes with their own Save button.

The ready side dishes under Planning are offered as buttons when a side is added to a day. With an amount per person the
shopping list multiplies it by the servings of the day's main dish – without one, by the number of people in Fooodie. A dish
chosen after the side is on the list already does not change that amount.

## Network
Fooodie fetches recipe pages, pictures and the free picture service itself, directly from the address it has checked
(public addresses only, never the home network or the machine itself). An HTTP proxy in the app's environment
(`HTTPS_PROXY`) is not used for these requests – the check needs the real destination.

Fooodie cannot know the public address of your home: an imported page that names it is treated like any other page on the
internet. Keep the administration page of your router (and other devices) from answering on the public address, or
protect it with a password – as is advisable anyway.

### Direct port 8098 (off by default)
Everything works through Home Assistant: the sidebar and the dashboard card use Ingress (you are logged in to Home
Assistant), and `rest_command`s reach the app at its internal address `http://<hostname>:8098` – copy the full hostname
from the app's Info page (for example `a1b2c3d4-fooodie`). None of them needs the port in your home network.

Enable it only for programs without Home Assistant access that send an API key in the `X-Api-Key` header (for example
scripts on another computer): app page → **Configuration** → **Network** → enter a host port for `8098/tcp` → save and
restart the app. To close it again, clear the field, save and restart the app. Without an API key the port only serves
the page, pictures and texts; family data and the family's names need an API key (⚙ Settings → Tools → API keys).
The port speaks plain HTTP: the key crosses the home network unencrypted. Use it only in a network you trust, give
the program the smallest right it needs (“Read only” where it only reads) and delete the key when it is no longer used.

## API keys
Since 0.8.0 keys are stored with a stronger hash. API keys created with 0.7.0 stop working and are marked “invalid since
0.8.0, please create again”: create new ones under ⚙ Settings → Tools → API keys and delete the old entries.

**A key in a `rest_command` is shared with everyone:** every user of Home Assistant can call a `rest_command` with any path
and data, also people who may only view in Fooodie or are not listed there, and then has the rights of the key. Never put a
“Full” key there. A “Read only” key in `fooodie_get` shows the family's plan, recipes and pantry to all of them, even with
“Only the people listed” switched on; “Shopping only” lets them fill the list and scan barcodes; the answers
also show them the planned dishes with their days, which of their ingredients are at home, and the names of the people
in Fooodie.

## Dashboard card
The same component works as a dashboard card (`type: custom:fooodie-card`). It talks to the app through Home Assistant's
Ingress, as the logged-in user – no device key. To make the card available with the app (the integration brings it itself), save
[`fooodie-loader.js`](https://raw.githubusercontent.com/bannanenbaer/fooodie/main/fooodie/fooodie-loader.js) as `/config/www/fooodie-loader.js` (create `/config/www` first if it is missing, then restart Home Assistant once) once and add `/local/fooodie-loader.js` as a
dashboard resource (Settings → Dashboards → ⋮ → Resources, *JavaScript module*): it loads the card from the app through
Ingress and never needs an update. The Fooodie sidebar entry must be visible to the user (not “Administrators only”). Where Ingress is not available (card option `ingress: false`, or a loaded card that cannot renew its Ingress session) it uses two REST commands in Home Assistant that forward to the app
(`rest_command.fooodie_get` / `fooodie_post`, see the [README on GitHub](https://github.com/bannanenbaer/fooodie#dashboard-card-and-voice-assistant)):
such a card needs an API key in `fooodie_get` (e.g. a “Read only” key) and then shows the plan; voting and planning go
through the sidebar. The voice assistant always needs `fooodie_post`.

**Display in cooking mode:** it stays on as long as cooking mode is open. Over https the browser does that itself,
except in the Home Assistant app on an iPhone or iPad. There, and on these devices without https (iOS 16.4 or later),
a silent video plays beside the music of other apps; a player in the Home Assistant page itself pauses. Firefox works
without https as well. Other devices need https, otherwise a message says so once; then set a longer display time on
the device. In the Home Assistant app for iOS you can also switch on Settings → Companion app → Kiosk mode → “Keep
screen on”, which then holds all the time.

**Cooking mode as an event:** when cooking mode opens and closes, the card sends the browser event `fooodie-cooking` on
the page (`window`), with `detail.active` (`true`/`false`) and `detail.recipe_id` – for a script on a wall tablet that hides
its bars or keeps its screen on meanwhile. Opened from the sidebar, Fooodie runs in a frame: there the event is sent on the
surrounding Home Assistant page (`window.parent`), too, so a script on that page hears it – as long as both have the same
address (origin), as with Ingress. Opening another page of Home Assistant closes it as well. A lost connection does not:
cooking mode stays on the screen, you can go on paging and running timers count on, and after a reload of the page it goes on
with the same recipe, step and timers (in the same browser, unless the screen was not touched for 90 minutes; a note not saved
yet is lost). The event therefore also comes without a change: once when a page with a Fooodie card has loaded (is cooking mode
going on there or not? If not, `recipe_id` is `null`; a TV view alone sends nothing) and after every reconnect to Home
Assistant – so a script that passes the state on catches up on what got lost meanwhile. The closing event cannot be guaranteed: nothing is sent when the tab is closed, Home Assistant is left for
another address, or the browser is killed, crashes or discards the tab in the background. A script that changes something
outside the page (a kiosk app's bars, the tablet's screen setting) should therefore, if possible, set a generous time limit on
the device itself.

Device keys are retired: dashboard cards no longer confirm their device, the app removes all device keys of earlier
versions when it starts, and the card deletes its stored key from the browser.
