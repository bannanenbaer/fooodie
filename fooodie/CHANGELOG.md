# Changelog

**English** · [Deutsch](https://github.com/bannanenbaer/fooodie/blob/main/fooodie/changelog/de.md) · [Español](https://github.com/bannanenbaer/fooodie/blob/main/fooodie/changelog/es.md) · [Français](https://github.com/bannanenbaer/fooodie/blob/main/fooodie/changelog/fr.md) · [Italiano](https://github.com/bannanenbaer/fooodie/blob/main/fooodie/changelog/it.md) · [Nederlands](https://github.com/bannanenbaer/fooodie/blob/main/fooodie/changelog/nl.md)

## Unreleased

### Before you update
- **Is nobody entered in Fooodie although it already holds recipes or other data? Then it stays closed after the update** – for everyone, also on dashboard cards and for the voice assistant – until a Home Assistant administrator has entered the people: open “Fooodie” in the sidebar and press “Enter the people”. **Nothing is lost:** recipes, plan and allergies are still there.
- **Tick everyone who plans and votes.** “Only the people listed” is switched on with it, unless you have set it yourself before: everyone else then sees “No access”. If you do not want that, switch it off in the same step. People who may only view are entered under Settings → People.
- If people are entered already, or Fooodie is newly installed, nothing changes for you.

### Settings
- **A damaged settings file is no longer replaced by an empty one.** Fooodie goes on with the last good state, and an administrator can bring it back in the settings. If there is no copy either, Fooodie stays closed until an administrator sets up the settings anew.

### Home Assistant integration
- **While Fooodie is starting or stopping, or if it could not start, it says so in your language** instead of in English.

### Meal plan
- **Starters, sides and desserts belong to their day.** They can be removed on every day, also with leftovers or eating out, and go along when a day is moved or swapped – with everything noted for shopping.
- **“Remove from plan” really removes everything of a day** and names it in the question first.
- **The voting window no longer opens by itself.** A small “Vote (3)” at the top right shows how many dishes wait for your vote; a tap opens them, and so does the notification. Rejected dishes no longer count. Once you are in favour of a dish for a day, that day only asks you again about dishes suggested later. The window also says when a dish is not suitable for everyone because of an allergy, when allergies cannot be checked right now, or when its ingredients were not read completely.
- **A vote only ever counts for the dish you see.** If the newest suggestion was withdrawn and another one made, a page still open could vote for the new dish instead. The same goes for allergies and dislikes, packages in the pantry, notes on recipes, filters, activities and access keys: a page still open can no longer delete or change a newer entry by mistake. For this, the first start after the update builds the lists concerned in the database again; a copy made before is kept for 30 days as `fooodie.db.before-rebuild` next to the database.

### Shopping
- **Frozen corn has its own entry on the shopping list** instead of becoming cans of corn. If you have some in the pantry, take it off the corn there and enter it anew: until now it was kept as corn.
- **Frozen products say so on the shopping list:** “Frozen spinach” no longer becomes “Spinach”, and it stands with the frozen products. The search at a retailer now looks for the frozen product, too.
- **More lines with a choice keep their name:** “300 g fresh or frozen raspberries” or “ground, peeled almonds” no longer stand on the shopping list as an amount without a name.
- **Green beans stand on the shopping list under their own name** and no longer become cans of beans. In German recipes the same goes for the single kinds of berries. What the pantry, the minimum stock or “always at home” keep as beans or berries no longer counts for them: enter it anew there.
- **More ingredient lines are read as they are meant:** “1 large can of beans” is a can, “olives in oil” are olives, “salt + pepper” are two entries, a can of tomatoes stands with the cans, and “peas (frozen)” stand with the frozen products.
- **Frozen products and canned fruit and vegetables count as at home for 60 days after shopping**, like other things that keep, also when the fresh ones only count until Sunday.
- **The pantry now lists frozen products in the frozen section**, such as “Frozen spinach”. If there is fresh and frozen spinach, both stay with the vegetables. Asked by voice for an ingredient, Fooodie now answers about exactly that one if it is there, not about another product with the same word in its name.

## 0.9.3.7 – recipe source addresses are now checked

- **A recipe's source becomes a link only when it is a web address** (http:// or https://). Anything else is kept and shown as plain text.

## 0.9.3.6 – cooking mode stays open when the Wi-Fi drops

### Cooking mode
- **Fixed: cooking mode closed itself when the connection was lost for a moment.** Recipe and step now stay on the screen, you can go on paging, and running timers count on.
- **After the page is reloaded** it goes on with the same recipe, step and timers – in the same browser, for up to 90 minutes after the last touch. Only a note not saved yet is lost.
- **A running timer ends only with a second tap.** One tap is enough while it rings; a repeating timer keeps its next times then.
- **Notes you have typed but not saved** stay when you page on.
- **For wall tablets:** the browser event `fooodie-cooking` tells a script when cooking mode opens and closes (see the documentation).

### Allergies
- **More dishes and foods are recognised,** and the plan shows “not suitable for everyone” at the top of the day, also for starters, sides and desserts.
- **⚠ Fooodie can still miss an allergen: always read the packaging yourself. We accept no responsibility.**

### Shopping
- **Sorting the list never changes an amount any more.** Singular and plural are added up, and an entry in two units keeps both.

### Recipes, pictures and plan
- **Step pictures follow their step** when you add, remove or move steps. If the network share cannot be reached, Fooodie says so and changes nothing.
- **Clearer messages** when a recipe page lacks ingredients or steps, or a picture cannot be stored.
- **What the last visit left on the screen** is compared with the fresh plan before anything is changed.
- **TV view** also loads without a planning round, and the calendar shows seven days evenly.

## 0.9.3.5 – the app starts again after the update

- **Fixed: after the update to 0.9.3.4 the app did not start** with more than a few dozen recipes and restarted again and again. The app's protection (AppArmor) refused the database a temporary file it needs for rebuilding the recipes.
- **No data was lost.** The failed rebuild was undone completely each time. If you are affected, simply update to 0.9.3.5: recipes, pictures, plan, votes and stars are still there. If the app does not start by itself after the update, press “Start”. Please do not uninstall the app.
- **Checked from now on before every release:** the update with a filled database and the real protection.
- Everything new since 0.9.3.3 is listed under 0.9.3.4.

## 0.9.3.4 – a shopping list that respects your changes, more allergy warnings, tidier settings

### Before you update
- **⚠ Make a backup of the app first.** The update rebuilds the database, and only with this backup can you go back to 0.9.3.3.
- **⚠ AppArmor 3.0 or newer is required.** Home Assistant OS brings it along; on a Linux of your own, Debian 12 and Ubuntu 22.04 or newer have it, and on older systems the app may not start.

### The most important changes
- **The shopping list treats your changes with more care:** what you tick off or rename is as a rule kept, even while the list is being written.
- **Many more allergy warnings.** Fooodie can still miss something: always read the packaging yourself.
- **Votes no longer get lost unnoticed.**
- **The settings are tidied up.**
- **AI images show what is really in the dish.**

### Shopping
- **Ticked off means at home:** Fooodie remembers lasting things for 60 days and fresh ones until Sunday, and leaves them off the next list until a meal has used them up. A tap on the shopping reminder opens “Still to buy” with “I still have it” for each ingredient.
- **Your changes stay:** what you tick off or rename while the list is being written is as a rule not on it a second time, and words of your own on Fooodie's entries, such as “Ginger (organic)”, stay. If writing fails, there is never less on the list than before.
- **“Run out”:** what you tap below the preview now really goes onto the list.
- **New, off by default – “Fresh things shortly before”:** meat, fish, bread, salad and the like go onto the list only 1–4 days (your choice) before cooking or preparing.
- **New, off by default – “Whole day at home”:** one button says that everything for a day is there.
- **More precise:** each dish and each course is chosen on its own, and things you make yourself, such as “400 ml marinade”, stay off the list when the recipe has a part of its own for them (“For the marinade”). “2 bread” becomes “2 loaves”.

### Allergies
- **More is recognised, in all six languages:** kinds of fish, pasta and cheese, dishes, ready-made products and seasonings (such as sausage and curry powder for celery and mustard), and ingredients named only in a step. In doubt Fooodie warns, and if your allergies cannot be read, the AI plans nothing.
- **⚠ Fooodie can still miss an allergen: always read the packaging yourself. We accept no responsibility.**

### Recipes and pictures
- **Stars in the recipe:** you can rate right in the opened recipe and see the average of all ratings.
- **AI images:** the picture AI is told the main ingredients and the kind of dish. Under “🖼 Change picture” there are “✨ New AI image”, also with a wish, and “🗑 Delete picture”.
- **Pasting text:** a text with a name and clear headings is read without any AI. If one AI fails, the next one you have set up is asked.
- **After the update Fooodie fetches recipe pages once more (app only):** for imported recipes without subheadings (“For the sauce”) it slowly adds them in the background; amounts, steps and pictures are left alone. “↩ Ingredients as before” in the recipe editor takes it back.
- **⚠ Deleted subheadings can come back once in the process** if you removed them by hand in an older version.
- **⚠ Recipe pages that can be reached over IPv6 only** can no longer be imported.
- **Recipes page and search:** recipes without a source or with an import error are listed again. Simple wishes such as “without mushrooms” work in German and English.

### Planning and cooking
- **Votes:** if a vote cannot be stored while swiping, the dish stays and you see the reason instead of “Done – thanks!”.
- **Preparing in time:** in German and English recipes Fooodie recognises steps that start the day before or earlier, such as marinating. With “Thaw and prepare-ahead reminder” switched on, it tells you in the evening.
- **Timers:** the ⏱ button is now in cooking mode. Speakers that cannot be reached are left out and named.
- **Pantry:** “Cooked” deducts a dish only once, and missing packages are rounded up.

### Using it
- **Settings:** six areas, one line per setting, rare ones behind “More settings”.
- **Faster:** the last plan appears at once, the new one right after. On a phone the page no longer jumps to the top when you open a day.
- **Accessibility:** dialogs work with keyboard and screen reader.

### Technology and security
- **Security:** the findings of two security scans in December 2026 are fixed. A stored AI key never goes along to another provider or server.
- **Printing:** if the printer's answer breaks off, the page is not sent twice. Without a printer set, only an administrator can have one looked for.
- **Stopping:** the app ends by itself when Home Assistant stops it, and finishes a change under way if it can.
- **Integration (HACS):** a failed start is reported at once and tried again. PDFs are read with pypdf 7.4.2, which closes a security gap.

## 0.9.3.3 – kitchen timers that keep running and announce themselves, new features off by default
- **Own timers:** the ⏱ button in the bar sets timers of your own – once, “every 30 minutes, 4 times” or “daily at 18:00, 3 days” – and who gets a push when it rings (only people who may plan; a kiosk tablet never). Step timers now also understand minutes and hours in English, French, Spanish, Italian and Dutch, and “1 hour 30 minutes”.
- **Kitchen timers:** a step timer now rings like an egg timer, the screen edge pulses red and the phone vibrates until you tap the timer. For a time range (“10–12 minutes”) the lower value is used.
- **Timers keep running:** they are kept by Fooodie itself – closing cooking mode, another device, a restart or a crash no longer stops them, and each rings exactly once. Outside cooking mode a bar on the card shows running timers; when one is due it turns red and rings until tapped – on a Fooodie page that is open. A timer stopped on one device is gone on the others. One that nobody answers goes quiet after 12 hours.
- **Announcement (off by default):** Settings → Reminders can announce a ringing timer on speakers – each at its own volume, set back afterwards – by a script of your own, or as a critical push that sounds even in silent mode.
- **New features start switched off on a new install:** web recipe search, reminders and AI images. An install from before keeps what it had. Without any AI set up the AI buttons are hidden.
- **Steps:** a step that only points to the recipe page (“watch the video above”) is shown below the steps, not as a step to cook.
- **No brand names:** “Backin” becomes baking powder, “REWE Beste Wahl Butter” butter – in the recipe, its steps and the shopping list.
- **Cooking mode:** a “Tip:” step becomes an ⓘ to open at the step before it; greetings at the end move below the steps.
- **Reminders:** leftovers, eating out and your own activities no longer cause “not on the shopping list yet”.
- **Import of several links:** each recipe is now reviewed like a single link – “Recipe 1 of 3” with Accept or Discard, the next one only after your decision. A link still open for review goes first; closed meanwhile, the rest wait under “Review”. The Home Assistant script “Import recipes” still takes recipes over directly.
- Accept and Discard at the same moment (two taps or two devices) can no longer delete a recipe that was just accepted.
- Messages: without any AI set up, Fooodie says where to choose one (instead of an empty “AI not reachable –”); a photo or PDF with only Home Assistant's AI says that pictures need an AI of your own. An empty step note in cooking mode says so; a successful “Add” of an allergy removes the earlier error.
- Dashboard card: toolbar buttons (AI plan, Send for vote, End TV, Scan package) show the spinner while they work, also after the card redraws.

## 0.9.3.1 – fixes after testing 0.9.3
- Shopping at retailers: a number of pieces (“2 bananas”) is no longer sent as 2 packs – it goes as one item marked “check the amount”; pack words such as “2 bottles” or “1 tray” are understood in all six languages. Settings → Shopping: the script field links to creating a script in Home Assistant, the own shopping list is no longer offered as a to-do destination, and retailers that are only not set up yet no longer look switched off.
- Dashboard card: you now see at once that a button was pressed – a small spinner while it works; a setting changed with a tap is confirmed briefly (typing only updates the line below the fields); “Printing …” stays until the printer answers; nothing new for the cart is a short message instead of an empty window; an import with no link, text or photo says what is missing, and a pasted recipe text that is too short says that it needs at least 150 characters; days the AI is still finding a recipe for are looked at again every 15 seconds.
- For developers: two tests that failed now and then are now reliable.

## 0.9.3 – shopping at retailers, cooking mode with components
- **Shopping at retailers (Germany):** the “Shopping list” window can put the open lines of the Home Assistant shopping list into the cart at Picnic (official integration), give them to a to-do list such as Bring!, or to a script an admin chose. Only the cart – Fooodie never orders or pays. Per line it shows found / not found / unclear, marks weights and volumes with “check the amount” and does not send a line twice (a script that fails partway may leave lines that go again – see the README). Only people who may plan can send; set up under ⚙ Settings → Shopping. Knuspr, REWE and Flink are shown greyed out until an integration with a cart action exists. See the README for the Picnic guide, an example script and the notes on third-party integrations and privacy.
- **Cooking mode:** a step that uses something made earlier (marinade, sauce, dough …) shows “Marinade · from step 2”; a tap jumps to that step. Amounts in the step texts now follow the servings (“200 g Mehl” becomes “400 g” for twice the servings) – only where a listed ingredient follows the amount.
- Dashboard card: the toolbar fits a narrow dashboard column (compact by the card's own width); “view only” is translated.
- Integration (HACS): the settings dialog shows the card of the installed release, not an old cached one; the notice is clearer and long choices are no longer cut off. The integration's own code is tested to 100 %.

## 0.9.2.11 – small card fixes
- Dashboard card: if Home Assistant's Ingress briefly cannot reach the app (502/503/504, e.g. while it restarts), the card waits 2 s and asks a read once more instead of showing an error; writes are never repeated.
- API keys: the help text names the internal address `http://<hostname>:8098/api/…` for calls from Home Assistant, since the direct port is off by default; “last used” shows a translated “never”.

## 0.9.2.10 – review findings fixed, stronger encryption
- **Dashboard card with the app alone:** the new `fooodie-loader.js`, saved once in `/config/www/` and added as a dashboard resource, loads the card from the installed app through Ingress – no integration, no direct port, no key, and it always matches the app's version (see the README).
- **Dashboard card without device keys:** the card now talks to Fooodie through Home Assistant's Ingress of the app, as the logged-in Home Assistant user – like the sidebar. No device confirmation, no new device keys, pictures load directly. Where Ingress is not available (card option `ingress: false`), the card falls back to its REST commands as before.
- **Device keys retired:** dashboard cards no longer confirm their device. The app issues no device keys any more and removes all existing ones when it starts; the card deletes the key it stored. Cards that cannot use Ingress (card option `ingress: false`, or a loaded card that cannot renew its Ingress session) need an API key in their `rest_command`, e.g. a “Read only” key in `fooodie_get` (see the README); the `X-Fooodie-Key` lines can be removed. Security: Home Assistant Core's address alone proves nothing any more – other apps in the host network share it. Without an API key a request from there reads only what the home network reads (page, pictures, texts), and the status for callers without a key leaves out the family's names.
- Network guard: 6to4 addresses (2002::/16) are refused outright – where such a packet ends up is up to a relay; an empty query (“…/r?”) is sent as it is; the machine's own addresses are found from its interfaces first, so a hanging DNS answer for its name no longer keeps them from being refreshed. Import: step pictures are read only from the recipe page itself, not from a page it went on to while scrolling.
- Recipes: if the notes could not be read right after saving an edit, the card no longer keeps that view – the recipe is read again, with its notes, when opened next.
- Security, network guard: IPv6 addresses that tunnel to an IPv4 address (NAT64, 6to4, IPv4-compatible) are judged by the address inside, site-local fec0::/10 is refused, and the machine's own addresses (IPv4 and every IPv6 address of its interfaces, looked up again every 5 minutes) count as internal – while none is known, every address does. The free picture service goes through the same check, and the import browser has no SharedWorker.
- Security, access: people who may only view no longer fill the shopping list or scan packages out of the pantry (automations keep their API keys); the 200 MB upload limit applies only to people who may plan; filling the shopping list waits at most 5 s for a fill already running; one deadline for a request's first line and headers, at most 200 open connections; an unknown key is only slowed down while keys from before 0.9.2 still exist, otherwise the card is told to confirm again.
- Security, AI: the text of an imported recipe can no longer steer the AI's answers for other recipes. Recipe sorting and the AI filters send recipes as data with a clear notice and leave out titles or ingredients that address the AI; only recipes of the same web site share one request. Ingredient lines for the shopping list are rewritten one recipe at a time and remembered for that recipe only; a rewrite that changes the amount (a count, or a quantity after converting the unit) is not kept.
- Settings: a name in both “May plan and vote” and “May only view” is now refused when saved (it silently kept the right to vote) and named in the log at start – such a save worked before. While Home Assistant's user list cannot be read, only the app's admins may change settings. Security: with the voice assistant off, its requests are answered at once, without asking Home Assistant anything; with the pantry off, its routes – barcode scanning included – do not exist (only the overview the card asks for at start stays); the import list is for admins, a single import for them and the person who started it; the server header names only the app; only a known person's change, or one made by voice, reloads the TV planning view.
- **Integration (HACS):** the integration now has its own repository, [bannanenbaer/fooodie-integration](https://github.com/bannanenbaer/fooodie-integration) – the Home Assistant marketplace takes no repository that also contains an app. It is published there automatically with every release, with the same version and the signed `fooodie.zip`. Installed through HACS from `bannanenbaer/fooodie` before? In HACS remove that custom repository (your data in `/config/fooodie` stays), add `bannanenbaer/fooodie-integration` and download Fooodie again. The app does not change.
- Allergies: the common allergies now follow the 14 allergens of the EU food information regulation (plus the US and Canadian lists) and recognise their typical ingredients in all six languages – “shellfish” also finds shrimp and mussels, “milk” also butter and cheese, “gluten” also spelt and couscous, compound words like “Haselnusskrokant” included. When in doubt Fooodie warns. New chips: lupin and sulphites. A note says clearly that Fooodie can miss allergens and takes no responsibility; a weekly check reports when the official lists change.
- Shopping list (Einkaufsliste integration): renaming an entry adds the new name first – if that fails, the old entry stays instead of disappearing. Entries with a hyphen such as “Coca-Cola” are ticked off again.
- Printer: the chosen printer is kept after a restart of the app. An address with `ipps://` is now refused with a clear message instead of being printed to unencrypted – use `ipp://` or just the address.
- Import: questions-and-answers sections are also left out in French, Spanish, Italian and Dutch recipes, and with headings like “FAQ about the recipe”.
- Dashboard card: the welcome that asks for allergies also appears if you only entered things you don't like, and never covers the swipe vote, cooking mode or another open window. If a `rest_command` lost the key header (e.g. after going back to an older YAML), the card tries again with the key as before instead of showing an error.
- Cooking mode on iPhone: the title, the close button and the buttons at the bottom no longer lie under the status bar or the home bar in the Home Assistant app.
- Security, import: redirects of a recipe page are now followed by Fooodie itself, each step checked – before, the browser followed every step after the first on its own, so a page could redirect the import into the home network. Short links still work; scripts or data of a page that redirect are not loaded.
- Security: a device key unused for 90 days is refused on every way it can be sent, not only by the card. A device that confirms again keeps its old key until the new one is stored.
- Home Assistant integration: one large upload per person at a time, until it is fully processed.
- For developers: release assets are attached before the image SBOMs, the image check fails on registry errors instead of guessing, a manual signing run has to start from the release tag; CONTRIBUTING and SECURITY clarified.
- Allergies and preferences are now encrypted with AES-256-GCM, readable on every system, and bound to the person they belong to. Existing entries are converted once when they are first used; the old key is kept as `preferences.key.old`. Entries from test versions of 0.9.2.9 (AES-256-GCM-SIV) are converted where the system can read them; on a system without GCM-SIV they cannot be read and are left out of plans (the log says so) – please enter those allergies and preferences again.
- API and device keys are now stored as Argon2id hashes (64 MiB, random salt per key; PBKDF2 with 600 000 iterations where the system has no Argon2id) instead of PBKDF2 with 200 000. Existing keys keep working and are converted as soon as a use can upgrade them. One exception: keys must be created again if the key pepper file was damaged so that it is shorter than 32 bytes (it is replaced and kept as `key_pepper.short`). If the app cannot replace the damaged pepper file, it says so in the log: then fix that storage (`/data` in the app, in the integration the `fooodie` folder of the Home Assistant configuration directory, usually `/config/fooodie`) and restart before creating keys again.

## 0.9.2.8 – Home Assistant theme in the sidebar
- The Fooodie page in the sidebar now takes over your Home Assistant theme: colours, accent colour, font, card corners and shadows. Switching the theme or light/dark mode in Home Assistant applies at once, without reloading.
- New setting under ❓ Help → Design: “Use the Home Assistant theme” (default) or “Fooodie's own”. It is remembered per person, like the language. Fooodie's own look follows light/dark mode of the device.

## 0.9.2.7 – tidier code
- For developers: the long explanations of the meal plan, the learning and the barcode scanner moved from the code to docs/how-it-works.md; comments that only repeated the code are gone. Nothing changes in use.

## 0.9.2.6 – small fixes found by the tests
- Pantry: “goes on the list” stays marked after reloading the page.
- 🖨 Print / 📄 PDF: a recipe picture that no longer fits on the first page is now printed on the next one instead of being left out.
- An ingredient with an absurdly long number no longer breaks scaling the servings; the line stays as it is.
- A line with only “#” in an imported ingredient list no longer becomes an empty heading.
- Every line of the app is now covered by tests.

## 0.9.2.5 – type checks
- For developers: the code is now checked with mypy in CI and before every commit (prek); a few inconsistencies it found are fixed. Nothing changes in use.

## 0.9.2.4 – clearer error handling
- Background work (imports, pictures, plans, reminders, voice assistant) now writes every unexpected error with its details to the log instead of dropping it silently, and keeps running.
- Error messages keep their reason (e.g. “Mealie could not be read: 401 Unauthorized”, “TV could not be started: …”).
- In the Home Assistant integration, errors of Home Assistant services are recognised as such: the AI fallback, the settings choices and the Mealie check carry on as in the app.

## 0.9.2.3 – no FAQ in the steps
- Imported recipes no longer take a page's questions and answers as steps (“Why is it called …?”, “How long does it keep?” – Dr. Oetker puts its FAQ into the recipe data). Recipes saved before keep their steps; remove such steps with ✏️ Edit.

## 0.9.2.2 – printing from iPhone and iPad
- **🖨 Print in a recipe works in the Home Assistant app on iPhone and iPad:** Fooodie prints the sheet itself on the network printer – picture, ingredients in the chosen servings, steps with their pictures. Long steps are split as in the cooking mode, and above each step stands what it needs. In colour and on both sides when the printer can.
- **Printer choice:** with no printer set, Fooodie searches the home network – one found is used and kept, several: you pick one (kept too), none: a hint with the way to the settings. You always see “✓ Printed” or a clear reason (printer off, format not supported …). Printers that take no PDF get AirPrint/IPP Everywhere pictures.
- **📄 Save as PDF** in a recipe: the same sheet as a file (share or download).
- The shopping list uses the same printer choice and never prints an empty sheet. Port 9100 is only used when the address names it (“192.168.1.20:9100”).

## 0.9.2.1 – cleaner uploads
- **Uploaded and imported recipes:** an ingredient that the page or the scan breaks over two lines (“3 EL rote” + “vegane Thai-Curry -Paste”) becomes one line again, and advertising after a dash leaves the title (“… – dein neues Lieblingsrezept”). Recipes saved before stay as they are.
- **Long steps** that hold half the recipe are shown as several shorter steps (recipe, cooking mode, voice); the stored recipe stays unchanged.
- The week view no longer shows “✨ AI plan” twice next to a meal.

## 0.9.2 – security and polish
- **Important for your own automations:** filling the shopping list and scanning barcodes now need an API key (header `X-Api-Key`) – the Home Assistant address alone is no proof any more. Create a key with the new right **“Shopping only”** under ⚙ Settings → API keys and see the README (“Your own automations”). Dashboard cards and the sidebar work as before.
- **Device keys:** every browser or app gets exactly one key, named after the device (“Device: iPad (App)”); a valid key stays, a key deleted in Fooodie is replaced by the next confirmation. If the browser's storage is cleared, the device gets a new key; the old one expires after 90 days unused (or delete it under API keys).
- **Cooking mode** keeps the screen on when Home Assistant rearranges the dashboard (the screen of iPads used to go dark).
- Cards no longer get errors that make Home Assistant write device keys into its log; keys can travel in a header (README).
- Many fixes from a complete test and a security review: safer uploads, pictures, printer, searches and limits; step ingredients ignore notes and finished mixtures; clearer week hints, settings in four groups, equal recipe tiles.

## 0.9.1 – print the shopping list yourself
- **Network printer:** Fooodie prints the shopping list itself – no Home Assistant script needed. In the setup (🛒 Shopping list) “🔎 Find printer” searches the home network, or you type the printer's IP address; “Print a test page” checks it. Works with AirPrint/IPP printers (PDF) and printers on port 9100 (PostScript).
- The 🖨 Print button uses the printer when one is set, otherwise the print script as before.

## 0.9.0.3 – bug fixes
- Scanning a product no longer ticks off unrelated short entries (“Ei” no longer matches “Weizenmehl”).
- Renaming a scanned item on the Einkaufsliste (HACS) replaces the old entry instead of keeping both.
- **What's new** shows the newest version again (four-part versions like 0.9.0.2 were skipped).
- The settings still list your to-do lists if Home Assistant does not answer the services query.
- Missing translations added.

## 0.9.0.2 – voice controlled cooking mode
- “Next step”, “step back”, “repeat the step” and “stop cooking” now also control the recipe's open cooking page, in the app and HACS integration.

## 0.9.0.1 — Release build correction
- Technical correction to the release build; no visible app changes.

## 0.9.0 – also as a Home Assistant integration (HACS), new settings, allergy welcome
- **Also available as an integration through HACS** – for Home Assistant Container and Core, where apps are not
  available. Same panel, card and features; the person is taken from the Home Assistant login. A few things only the app
  can do (import browser, text recognition without AI, network storage, direct port); the settings say so. Use either
  the app or the integration, not both (the integration warns if the app runs on the same Home Assistant).
- **Allergy welcome:** the first time a person opens Fooodie, it asks once for allergies and intolerances (common ones as
  one-tap buttons). Remembered per person, so it does not come back on another device; people who already entered
  allergies are not asked.
- **Settings look the same everywhere:** a fixed-size dialog, label on the left and control on the right, drop-down lists
  in Fooodie's style with keyboard and screen reader support, −/＋ buttons for numbers and times. TV, “switch the TV on
  with” and the print script are picked by their name in Home Assistant. On wide screens all categories are visible at once.
- **What's new:** after an update, admins see once what is new – in their language. It can be opened again under
  ⚙ Settings → Tools → 📰 What's new. The README and this changelog are available in all six built-in languages.
- Recipe import and the shopping preview show their progress in your language again.
- Opened drop-down lists (e.g. the recipe classification) use the colours of your Home Assistant theme.
- Internal: the API moved into `api.py`, shared by app and integration; the online demo can open the settings; Pillow 13
  in the integration tests too. No change in behaviour.

## 0.8.2 – dashboard cards confirm their device without a login token
- The dashboard card no longer sends the Home Assistant login token of the browser. It sends a one-time random value
  (192 bit, valid for one minute, used once) with its `rest_command.fooodie_post` call; Home Assistant records which
  logged-in person made that service call, and Fooodie reads it from the `call_service` event over its own Supervisor
  connection. Only direct calls of a person count (no automations or scripts, no parent context). Without the event the
  card is not confirmed – there is no fallback. Fooodie no longer connects to `homeassistant:8123` at all, so there is no
  connection with an unverified certificate anymore.
- Tests: about 190 new tests for the HTTP endpoints (who may do what: confirmed device, API key, sidebar, Home
  Assistant itself), the background jobs, the import browser, the AI providers, PDF/photo reading, the voice assistant,
  translations, planning, pantry, filters, ingredients, data migration, Mealie, reminders and the Home Assistant WebSocket
  client. Test coverage 97.7 % of the lines and 93.5 % of the branches; CI fails below 95 % / 85 %.
- Stricter linter: ruff now also checks pycodestyle warnings, bugbear, builtins, comprehensions and bandit (security)
  rules; all findings fixed (exceptions are chained with `raise … from`, no shadowed builtins, shorter lines). The few
  deliberate exceptions are explained in `ruff.toml`. No change in behaviour.
- Reproducible image build: Ubuntu packages from a fixed archive snapshot (amd64), timestamps from `SOURCE_DATE_EPOCH`,
  no build traces in the image. A new workflow builds the image twice and checks that the digests are equal
  (docs/reproducible-build.md, including the limits on aarch64). The app itself does not change.

## 0.8.1 – security updates
- Pillow 13.0.0 (fixes all known Pillow vulnerabilities; 12.x stays affected). Pillow 13 needs Python 3.11 or newer, so the
  app now builds on the Playwright image for Ubuntu 24.04 (Python 3.12) instead of 22.04 (Python 3.10). Playwright stays 1.65.3.

## 0.8.0 – everything in English
- **Breaking: API keys must be created again.** API keys and device keys are now stored as PBKDF2 hashes (200 000
  iterations, app-wide random pepper in `/data/key_pepper`) instead of SHA-256. Old hashes cannot be converted: existing API
  keys are marked “invalid since 0.8.0, please create again” (an admin creates new ones under ⚙ Settings → Tools → API
  keys and deletes the old entries); dashboard cards get a new device key through the Home Assistant login automatically.
- Code, comments, file names, database tables and columns, setting names, API paths and JSON fields are English now
  (e.g. `essen.py` -> `server.py`, `karte.js` -> `card.js`, `rezepte` -> `recipes`, `waehler` -> `voters`,
  `/api/rezept/<id>` -> `/api/recipe/<id>`).
- Existing data is moved over on the first start: the database (a copy stays as `/data/fooodie.db.before-0.8.0`; nothing is
  deleted), the settings (also old names from the Supervisor options), pictures, translations, the encryption key, voice
  assistant sentences and the backups on the network storage. Dashboard cards keep their configuration (`groesse`, `tage` …)
  and devices stay confirmed.
- `rest_command`: the variables are now called `path` and `data` (README). The old names `pfad` and `daten` keep working –
  the card and the voice assistant send both.
- The voice assistant automation is written again on every start while the voice assistant is on.
- Scripts and automations using the old API paths for barcodes, the shopping list and batch import keep working.
- Weekdays are stored as Mon … Sun.

## 0.7.0 – AI providers, own image server, settings only in the app, security
- Voice assistant (Settings → Language → Voice assistant): Fooodie creates the automation “Fooodie – voice assistant” in Home
  Assistant itself and answers in the language you speak – English, German, Spanish, French, Dutch and Italian built in; for
  AI-translated languages the AI writes the sentences and day words (checked before use). “What's for dinner today/on Friday?”,
  “Read me the meal plan”, “What do I need for lasagne?”, cooking by voice (“start the cooking mode”, “next step”, “step back”,
  “repeat the step”), “Add the ingredients for tomorrow to the shopping list”, “Do we still have rice?”, “Plan lasagne for
  Saturday”, “I want something else on Friday”, “I vote for/against …”. A speaker counts as the household (may suggest, swap and
  fill the shopping list, never votes); voting only when Home Assistant knows the person. Fooodie reads the person from the
  automation's own run and only answers requests that come from a real run.
- Dashboard cards confirm the device themselves with the Home Assistant login (Home Assistant tells Fooodie whose login it is;
  it is not stored, failed attempts are slowed down) – nobody has to open the sidebar first.
- 🌐 Translate a recipe into your language (recipe editor; imported or shown recipes in another language offer it). The AI fills
  in title, ingredients and steps; nothing is saved until you press Save. Quantities and line counts must stay the same.
- The language button shows the current language and opens a list of all languages.
- Settings live only in Fooodie (⚙), no longer twice in Home Assistant (Apps → Fooodie → Configuration). On the first start
  all earlier values (including keys) are taken over.
- AI providers as a list: Ollama, Google Gemini, Anthropic Claude, OpenAI and any OpenAI-compatible service (OpenRouter,
  LM Studio, LocalAI …), each with address/model/key; the order is the order they are asked. Keys are never shown again.
  The AI already set up in Home Assistant is listed with a hint which ones were found.
- AI pictures: image AI in Home Assistant, an AI provider (OpenAI, Gemini), your own image server (Automatic1111/Forge,
  Fooocus-API or OpenAI-compatible) or the free Pollinations service.
- Voting, rating and suggesting from a dashboard card only as a confirmed person (opening Fooodie in the sidebar once confirms
  the device). Fixed days can only be moved by admins. The import browser runs without root rights in its own process.
  CORS only for the own Home Assistant, size limits before reading, uploads removed after import, recipe titles from the web
  without links in notifications, barcode library with integrity check.
- Changes only as a confirmed person (sidebar, API key or confirmed device) – a name sent along no longer counts anywhere.
  Without a person, Home Assistant may only fill/sort the shopping list and book barcodes (automations). With “registered
  only”, dashboard cards on unconfirmed devices show just the plan and voting. The sidebar is now open to all users (settings
  stay with Home Assistant administrators), so everyone can confirm their device. API keys act only as the person who makes them.
- Import and pictures: every redirect is checked and only the checked address is connected (nothing in the home network,
  not even via a re-pointed name), no WebSockets in the import browser, pictures decoded at reduced size, PDFs limited and all
  temporary files removed. On the direct port only own server names and JSON from the own page.
- Limits against overload: quantities, dates, list lengths, concurrent large uploads, waiting uploads; Mealie only on its own server.
- Translation runs in smaller batches and uses the AI in Home Assistant first.
- Spanish, French, Dutch and Italian are built in (sprachen/*.json, work without any AI; they win over an AI run, corrections
  in the translation editor go on top). The language setting offers them directly.
- Every translation is checked (placeholders and emoji kept, nothing left in English, right script, informal address, line
  breaks, length): an AI run only takes texts that pass and asks once more for the rest; the translation editor shows the hints
  with a filter and “✨ Retranslate flagged texts”. Tool for the built-in languages: `werkzeuge/sprachen.py` (check, fill gaps
  with an AI or by hand), also run on GitHub for every push.
- Shopping list in Spanish, French, Dutch and Italian: ingredients, units (“2 cucharadas”, “3 gousses”, “1 blik”, “2 spicchi”) and
  plurals are understood and added up; units, packs and shop sections are written in that language (before they came out in
  English). Lines in another language are rewritten by the AI into the language of the list.
- Reminder text fixed: “1 dish” / “3 dishes” (it said “dishen”).
- Left-over German fixed: weekday names and “zweimal Fleisch” in plan hints, “zuletzt” on recipe cards; the filter chips
  switch language right away.
- Translations: spaces and line breaks at the edges are kept (no more glued words), the AI always uses the informal form and
  the same core terms (translated once and given to every batch); “🔄 Translate everything again” keeps hand-edited texts.
- AI in Home Assistant: a short overload or per-minute limit pauses it for one minute (not an hour); urgent jobs wait for it
  instead of falling back to a slow local model.
- Pages that block with HTTP 402 (e.g. Allrecipes) now say so instead of “page not found”.

## 0.6.0 – Setup, languages, international shopping list
- First start: a guided setup for Home Assistant administrators – people (from Home Assistant), AI (with a test), shopping list
  (any to-do list), recipes (Mealie, bookmarklet), network storage, language. Can be run again under Settings → Tools.
- Settings in categories (People, Planning, Voting, Reminders, Shopping, AI, Import, Language, Storage & security, Tools),
  saved immediately. Only Home Assistant administrators can open them (checked with Home Assistant).
- Any language: the connected AI translates Fooodie into the Home Assistant language; a built-in editor corrects single texts
  (kept when translating again). The EN/DE button also cycles through translated languages.
- Shopping list understands English: units (lb, oz, tbsp, tsp, cup, clove, can, tin, bunch …), plurals, synonyms (cilantro =
  coriander, beef mince = ground beef …), English names and sections, “1 can chopped tomatoes (400 g each)”. Lines in other
  languages are rewritten once by the AI and then added up.
- The bookmarklet moved from the import window to Settings → Import and the setup.
- Empty recipe list shows a welcome instead of “Nothing found”; web search offers English recipe sites instead of German shops.

## 0.5.0 – Activities, AI images, new logo
- Activities: days without cooking such as “🍲 Leftovers” and “🍽️ Eating out” are built in. Change and extend them in the settings
  (name, icon), with how often the AI may plan them (never, about once a month, every 2 weeks, 1–3 times a week) and allowed
  weekdays. The AI plan spreads them out, never two in a row; when suggesting, they are one tap away. Existing recipes called
  “Leftovers”/“Reste” are taken over. Activities never land on the shopping list.
- ✨ One-click AI image for recipes without a photo: via an image-capable AI in Home Assistant or the free service Pollinations
  (receives only the dish name and main ingredients). Settings → Features → AI images.
- New logo and app icon.
- Design: status chips on the photo easier to read, import link field without clipped hint, labelled arrows, bigger touch targets on phones.

## 0.4.0 – Easier settings
- Phones for reminders: the phones with the Home Assistant app are listed; just pick a person for each.
- “Offload storage” (was NAS): choose a network storage set up in Home Assistant from a list.
- AI section: Ollama address and model (picked from a list once Ollama answers), Gemini and Claude keys (never shown again),
  and “AI from Home Assistant”: pick an AI set up in HA (Google, OpenAI, Claude, Ollama …) – Fooodie uses it via HA and never sees the keys.
- Writing a recipe: one field per ingredient (Enter adds the next, ✕ removes, pasting several lines splits them); hints for steps.
- Import from pages without recipe data: ads, FAQ, shop notes, links to other recipes and stories are no longer taken as steps.

## 0.3.1
- “Today” in the large card and the day panel showed vertically as “T o” – fixed, wide and on the phone.

## 0.3.0 – Switch from Mealie
- Settings → “Switch from Mealie”: copies all recipes (ingredients, steps, servings, time, picture, source) in one go.
  With the Mealie integration in Home Assistant nothing needs to be entered; otherwise the Mealie address and an API token
  (used for this run only, never stored). Running it again skips recipes already copied; Mealie stays unchanged.

## 0.2.0 – Fooodie
- The app is now called **Fooodie** (slug `fooodie`, card `custom:fooodie-card`).
- EN/DE button in the toolbar: switches the language at once, without saving or reloading; remembered per person.
  The language option in the settings also applies immediately.

## 0.1.2 – Menus
- Plan a whole menu per day: “＋ Starter”, “＋ Side”, “＋ Dessert” below the dish – a recipe (matching ones first) or free text
  (“rice”). One starter and one dessert per day, any number of sides; shown small in the week list.
- The shopping list includes the ingredients of the courses; courses added later still get onto the list next time.
- Admin buttons only appear in the sidebar (admin actions need a verified person).

## 0.1.1 – Security fixes
- Admin actions only with a verified person (sidebar via Ingress, or an API key); a name sent by the dashboard card is not enough.
- Import browser: current Chromium (Playwright 1.65.2), no access to local-network addresses, no credentials in its environment.
  Images only from public http(s) addresses, at most 15 MB / 40 megapixels.
- Limits against denial of service: at most 31 days per plan/AI plan/vote/shopping run, recipe size limits, faster step matching,
  request size limit, at most 3 shopping previews at once; crashed imports are not retried after a restart.
- Type checks when saving recipes, PDF temp images removed, internal file marker in recipe text rejected.

## 0.1.0
- First public version: English by default, German selectable (follows the Home Assistant user language).
- Meal plan with voting, AI plan with variety rules, recipe import (link, text, photo/PDF, bookmarklet), cooking mode,
  shopping list, optional pantry with barcode scanning, ratings, encrypted allergies/preferences, reminders.
