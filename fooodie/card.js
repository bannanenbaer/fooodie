// SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
//
// SPDX-License-Identifier: AGPL-3.0-or-later

// fooodie-card (Fooodie): meal plan with voting, plan approval, AI plan, recipe import, shopping list.
// On a dashboard it talks to the Fooodie app through Home Assistant (rest_command); in the sidebar (Ingress) it talks to the app directly.
// Language: English by default, German when the Home Assistant user language is German (or the app option "language" is set).

// ---------- i18n: T("English") / T`English ${x}` -> German if the language is German
const FOOODIE_DE = {
"Fooodie added subheadings from the recipe page to the ingredients.": "Fooodie hat die Zutaten um Zwischenüberschriften von der Rezeptseite ergänzt.", "↩ Ingredients as before": "↩ Zutaten wie vorher", "Ingredients as before": "Zutaten wie vorher",
"Still to buy": "Noch einzukaufen", "What the reminder names. “I still have it” leaves it out from now on – spices and tins for two months, fresh things until Sunday.": "Was die Erinnerung nennt. „Habe ich noch“ lässt es ab jetzt weg – Gewürze und Konserven zwei Monate, Frisches bis Sonntag.", "Nothing missing for the next days.": "Für die nächsten Tage fehlt nichts.", "I still have it": "Habe ich noch", "To the shopping list": "Zur Einkaufsliste", 
"Marinate": "Marinieren", "Soak": "Einweichen", "Prepare": "Vorbereiten", "the day before": "am Vortag", "{0} days ahead": "{0} Tage vorher", "{0}–{1} days ahead": "{0}–{1} Tage vorher", "for {0}: {1}": "für {0}: {1}", "for {0}: from {1}, at the latest {2}": "für {0}: ab {1}, spätestens {2}", 
"No printer set": "Kein Drucker eingestellt", 
" (change)": " (Änderung)",
" (plan)": " (Plan)",
" ({0} servings)": " ({0} Portionen)",
" is in favour": " ist dafür",
" servings": " Portionen",
" · for step {0}": " · zu Schritt {0}",
" · in favour: {0}": " · dafür: {0}",
" · run out?": " · ist alle?",
" · sent by {0}": " · von {0} geschickt",
" · waiting for {0}": " · wartet auf {0}",
" · you don't like this": " · magst du nicht",
" – below minimum stock, now on the shopping list": " – unter Mindestbestand, steht jetzt auf der Einkaufsliste",
" – goes on the list": " – kommt drauf",
" – note: ": " – Hinweis: ",
" – ticked off the shopping list (“{0}”)": " – auf der Einkaufsliste abgehakt („{0}“)",
"(recipe gives no number – 4 assumed)": "(Rezept ohne Angabe – 4 angenommen)",
"+1 week": "+1 Woche",
"+2 weeks": "+2 Wochen",
"+3 days": "+3 Tage",
"+{0} other suggestions": "+{0} andere Vorschläge",
", currently active": ", gerade aktiv",
", on the NAS {0} MB": ", auf dem NAS {0} MB",
"0 of {0} done": "0 von {0} fertig",
"1 day left": "noch 1 Tag",
"500 g potatoes\n1 onion\n2 tbsp oil\nsalt, pepper\n## For the sauce   ← subheading (or “For the sauce:”)\n200 g cream": "500 g Kartoffeln\n1 Zwiebel\n2 EL Öl\nSalz, Pfeffer\n## Für die Soße   ← Zwischenüberschrift (oder „Für die Soße:“)\n200 g Sahne",
"goes on the shelf, gets ticked off the list": "kommt ins Regal, wird auf der Liste abgehakt",
"AI hasn't assigned yet": "KI hat noch nicht zugeordnet",
"AI is still classifying “{0}”": "KI ordnet „{0}“ noch zu",
"AI plan": "KI-Plan",
"AI plan: {0} days filled": "KI-Plan: {0} Tage gefüllt",
"API keys": "API-Schlüssel",
"Accept": "Übernehmen",
"Add": "Hinzufügen",
"Add without barcode": "Ohne Strichcode einbuchen",
"Admin": "Admin",
"After shopping, use “Scan groceries in” – that also ticks the items off the shopping list.": "Nach dem Einkauf „Einkauf einscannen“ – das hakt die Sachen auch gleich auf der Einkaufsliste ab.",
"All": "Alle",
"All ingredients": "Alle Zutaten",
"All reviewed.": "Alles durchgesehen.",
"All suggestions rejected": "Alle Vorschläge abgelehnt",
"Already put on the list once": "Schon einmal auf die Liste gesetzt",
"Plan changed?": "Plan geändert?",
"The amounts of these dishes are replaced, not added – also one you typed yourself for the same ingredient.": "Die Mengen dieser Gerichte werden ersetzt, nicht dazugezählt – auch eine, die du für dieselbe Zutat selbst eingetragen hast.",
"Everything else stays, also the ingredients of a side or day you removed from the plan.": "Alles andere bleibt, auch die Zutaten einer Beilage oder eines Tages, die du aus dem Plan genommen hast.",
"Nothing to buy. Only the old amounts are taken off the list.": "Nichts zu kaufen. Es werden nur die alten Mengen von der Liste genommen.",
"🔄 Work the list out again": "🔄 Liste neu berechnen",
"Step 2 of 2: Ingredients – worked out again, in place of the old amounts. Untick = not this time.": "Schritt 2 von 2: Zutaten – neu berechnet, statt der alten Mengen. Häkchen weg = diesmal nicht.",
"Already switched on when adding dishes": "Beim Hinzufügen von Gerichten schon eingeschaltet",
"Already there: “{0}”": "Schon vorhanden: „{0}“",
"Always at home – tap “run out”": "Immer im Haus – „ist alle“ antippen",
"Already at home, not on the list: ": "Schon im Haus, nicht auf der Liste: ",
"Fresh – comes onto the list {0} days before cooking or preparing": "Frisch – kommt {0} Tage vor dem Kochen oder Vorbereiten auf die Liste",
"🏠 All at home": "🏠 Alles zuhause",
"↺ Not all at home": "↺ Doch nicht alles zuhause",
"Everything at home": "Alles zuhause",
"🏠 All at home ✓ – tap to take back": "🏠 Alles zuhause ✓ – Tippen nimmt es zurück",
"Back on the shopping list": "Wieder für die Einkaufsliste",
"Day done for the shopping list": "Tag für die Einkaufsliste erledigt",
"An admin can add you in the app settings (voters or read_only).": "Ein Admin kann dich in den Einstellungen der App eintragen (voters oder read_only).",
"App address for images (http)": "App-Adresse für Bilder (http)",
"App not responding ({0})": "App antwortet nicht ({0})",
"Applied (not saved permanently)": "Übernommen (nicht dauerhaft gespeichert)",
"Back to the built-in rule (instead of AI)": "Zurück zur eingebauten Regel (statt KI)",
"Barcode reader could not be loaded": "Strichcode-Leser ließ sich nicht laden",
"Barcode {0} is unknown – please enter it once, then the app knows it.": "Strichcode {0} ist unbekannt – bitte einmal eintragen, danach kennt die App ihn.",
"Below minimum – now on the shopping list": "Liegt darunter – steht jetzt auf der Einkaufsliste",
"Bookmark any page (☆ or Share → Bookmark) and name it “To Fooodie”.": "Irgendeine Seite als Lesezeichen speichern (☆ bzw. Teilen → Lesezeichen) und den Namen „Zu Fooodie“ geben.",
"Bookmarklet “To Fooodie”": "Lesezeichen „Zu Fooodie“",
"Breakfast": "Frühstück",
"Cake/dessert": "Kuchen/Dessert",
"Calendar – just the week at a glance (use the sidebar to operate)": "Kalender – nur die Woche im Überblick (Bedienen in der Seitenleiste)",
"Cancel": "Abbrechen",
"Cheap": "Günstig",
"Choose a dish first": "Erst ein Gericht wählen",
"Close": "Schließen",
"Compact – today and tomorrow": "Kompakt – heute und morgen",
"Cooking": "Kochen",
"Copy it now – the key is shown only this once.": "Jetzt kopieren – der Schlüssel wird nur dieses eine Mal angezeigt.",
"Could not read the file: ": "Datei ließ sich nicht lesen: ",
"Could not read the picture: ": "Bild ließ sich nicht lesen: ",
"Create key": "Schlüssel erzeugen",
"Days": "Tage",
"Days swapped": "Tage getauscht",
"Delete": "Löschen",
"Delete key “{0}”? Whatever uses it will lose access.": "Schlüssel „{0}“ löschen? Was ihn benutzt, hat danach keinen Zugriff mehr.",
"Details from Open Food Facts – please check briefly, the app remembers them.": "Angaben von Open Food Facts – bitte kurz prüfen, die App merkt sie sich.",
"Didn't work – tap": "Hat nicht geklappt – antippen",
"Didn't work: ": "Hat nicht geklappt: ",
"Different dish": "Anderes Gericht",
"Discard": "Verwerfen",
"Dish": "Gericht",
"Dishes": "Gerichte",
"Don't tap here – drag it into the bookmarks or copy the code (see below).": "Nicht hier antippen – ins Lesezeichen ziehen bzw. den Code kopieren (siehe unten).",
"Done – tap to view": "Fertig – antippen zum Ansehen",
"Done – thanks!": "Fertig – danke!",
"Done ✓": "Fertig ✓",
"Drag into the bookmarks bar": "In die Lesezeichenleiste ziehen",
"Drag the blue “🔖 To Fooodie” button into the bar with the mouse.": "Den blauen Knopf „🔖 Zu Fooodie“ mit der Maus in die Leiste ziehen.",
"Duplicate recipes": "Doppelte Rezepte",
"Edit filter": "Filter ändern",
"Edit recipe": "Rezept bearbeiten",
"Edit the bookmark and paste the copied code as its address (delete the old address first).": "Das Lesezeichen bearbeiten und als Adresse den kopierten Code einfügen (die alte Adresse vorher löschen).",
"End": "Beenden",
"End TV": "Fernseher beenden",
"Error": "Fehler",
"Error: ": "Fehler: ",
"Expand for several links": "Aufklappen für mehrere Links",
"Fooodie not reachable: ": "Fooodie nicht erreichbar: ",
"Fooodie: meal plan with voting, recipes, shopping list": "Fooodie: Mittagsplan mit Abstimmung, Rezepte, Einkaufsliste",
"Filled via “Shopping” (you choose what goes on it). Items you add yourself are sorted into sections after a minute.": "Gefüllt wird über „Einkauf“ (du wählst aus, was drauf soll), gedruckt mit dem Skript „Einkaufsliste drucken“. Selbst Eingetragenes wird nach einer Minute einsortiert.",
"Filter created – the AI is now assigning the recipes": "Filter angelegt – die KI ordnet die Rezepte jetzt zu",
"Filters appear when adding dishes and on the recipes page. Describe your own filters in ": "Die Filter erscheinen beim Hinzufügen von Gerichten und auf der Rezepte-Seite. Eigene Filter beschreibst du in ",
"For shortcuts, scripts or other programs. Send the key in the header: “X-Api-Key: …” ": "Für Kurzbefehle, Skripte oder andere Programme. Schlüssel im Kopf mitschicken: „X-Api-Key: …“ ",
"For the AI plan – once set by hand, the AI won't change it": "Für den KI-Plan – von Hand gesetzt ändert die KI es nicht mehr",
"For this step": "Für diesen Schritt",
"Free on the VM: {0} GB · database {1} MB · images on the VM {2} MB": "Frei auf der VM: {0} GB · Datenbank {1} MB · Bilder auf der VM {2} MB",
"Freshly imported (preview), without source, or re-import failed. Tap to view.": "Frisch importiert (Vorschau), aus Mealie ohne Quelle oder Neuimport fehlgeschlagen. Antippen zum Ansehen.",
"Group (optional) – only one filter of a group is on at a time": "Gruppe (optional) – aus einer Gruppe ist immer nur ein Filter an",
"Group “{0}”": "Gruppe „{0}“",
"Help": "Hilfe",
"Hold the package in front of the camera …": "Packung vor die Kamera halten …",
"I don't like": "Mag ich nicht",
"If the day is already taken, the two days are swapped. Suggestions, votes and courses move along.": "Ist der Tag schon belegt, werden die beiden Tage getauscht. Vorschläge, Stimmen, Vorspeise, Beilagen und Nachtisch ziehen mit.",
"If the stock falls below this, it goes on the shopping list automatically. 0 = no minimum.": "Fällt der Vorrat darunter, kommt es automatisch auf die Einkaufsliste. 0 = kein Mindestbestand.",
"Import could not be started – please tap “Import” again": "Import ließ sich nicht starten – bitte nochmal „Importieren“ tippen",
"Import recipe": "Rezept importieren",
"Import recipes": "Rezepte importieren",
"In a recipe, “👩‍🍳 Cooking mode”: step by step with the ingredients of each step; adjust servings with − / +. Notes stay with the recipe, ✏️ Edit corrects it.": "Im Rezept „👩‍🍳 Kochmodus“: Schritt für Schritt mit den Zutaten des Schritts; Portionen mit − / + anpassen. Notizen bleiben am Rezept, ✏️ Bearbeiten korrigiert es.",
"Ingredients": "Zutaten",
"Ingredients for this step": "Zutaten für den Schritt",
"Ingredients – one per line": "Zutaten – eine pro Zeile",
"Keep “{0}” and merge “{1}” into it? Plan, notes and stars move along.": "„{0}“ behalten und „{1}“ hineinführen? Plan, Notizen und Sterne ziehen mit.",
"Key copied": "Schlüssel kopiert",
"Known product": "Bekanntes Produkt",
"Large – week with pictures, two wide columns": "Groß – Woche mit Bildern, breit zweispaltig",
"Later": "Später",
"Let the AI decide instead of the built-in rule (based on the description)": "Statt der eingebauten Regel die KI entscheiden lassen (nach der Beschreibung)",
"Link to the recipe – several separated by spaces or one per line": "Link zum Rezept – mehrere mit Leerzeichen oder untereinander",
"List cleared or something missing? Tick it – then the dish goes on again.": "Liste geleert oder etwas fehlt? Haken setzen – dann kommt das Gericht noch einmal drauf.",
"Loading dishes …": "Lade Gerichte …",
"Try again": "Nochmal versuchen",
"Loading meal plan …": "Lade Essensplan …",
"Loading picture …": "Lade Bild …",
"Loading recipes …": "Lade Rezepte …",
"Looking up product …": "Suche Produkt …",
"Main dish": "Mittagsgericht",
"Make the plan yourself": "Plan selbst machen",
"Meal plan": "Mittagessen",
"Merged": "Zusammengeführt",
"Method": "Zubereitung",
"Method – one step per line": "Zubereitung – ein Schritt pro Zeile",
"Minimum stock": "Mindestbestand",
"Minimum stock: {0}": "Mindestbestand: {0}",
"Minutes": "Minuten",
"Move {0} to …": "{0} verschieben auf …",
"Moved": "Verschoben",
"My allergies & preferences": "Meine Allergien & Vorlieben",
"NAS: not set up (setting nas_folder)": "NAS: nicht eingerichtet (Einstellung nas_folder)",
"Name with emoji, e.g. “🎂 Kids' party”": "Name mit Emoji, z. B. „🎂 Kindergeburtstag“",
"New": "Neu",
"New filter": "Neuer Filter",
"New key": "Neuer Schlüssel",
"New product": "Neues Produkt",
"New recipe": "Neues Rezept",
"Next": "Weiter",
"Next time the app knows the code; the shopping list entry is renamed right away.": "Beim nächsten Scan kennt die App den Code; auf der Einkaufsliste wird der Eintrag gleich umbenannt.",
"Next ›": "Weiter ›",
"Next →": "Weiter →",
"Next → (pantry/minimum stock only)": "Weiter → (nur Vorrat/Mindestbestand)",
"Next → ({0} {1})": "Weiter → ({0} {1})",
"No access to Fooodie": "Kein Zugriff auf Fooodie",
"No barcode detected – get closer, hold it straight, or type the number.": "Kein Strichcode erkannt – näher ran, gerade halten, oder Nummer eintippen.",
"No dish chosen yet.": "Noch kein Gericht gewählt.",
"No dishes in this period.": "Keine Gerichte im Zeitraum.",
"No duplicate recipes found. 👍": "Keine doppelten Rezepte gefunden. 👍", "The search took too long and was stopped – there may be more duplicates.": "Die Suche dauerte zu lange und wurde beendet – es kann weitere Dubletten geben.",
"No filters yet.": "Noch keine Filter.",
"No ingredients stored.": "Keine Zutaten hinterlegt.",
"No keys yet.": "Noch keine Schlüssel.",
"No link, no photo? Family recipe or from memory:": "Kein Link, kein Foto? Familienrezept oder aus dem Kopf:",
"No matching recipe found": "Kein passendes Rezept gefunden",
"No new dishes.": "Keine neuen Gerichte.",
"No notes yet.": "Noch keine Notizen.",
"No recipe of your own with it.": "Kein eigenes Rezept damit.",
"None": "Keiner",
"None of it was in the pantry": "Nichts davon war im Vorrat",
"Not a valid barcode.": "Kein gültiger Strichcode.",
"Not cooked for a while": "Lange nicht gekocht",
"Not started yet – tap": "Noch nicht gestartet – antippen",
"Note on the recipe": "Notiz zum Rezept",
"Note on the recipe – e.g. “less salt next time”": "Notiz zum Rezept – z. B. „nächstes Mal weniger Salz“",
"Note on this step …": "Notiz zu diesem Schritt …",
"Note saved": "Notiz gespeichert",
"Note – no recipe": "Notiz – kein Rezept",
"Notes & comments": "Notizen & Kommentare",
"Nothing expires soon. 👍": "Nichts läuft bald ab. 👍",
"Nothing found for “{0}”": "Nichts gefunden für „{0}“",
"Nothing is running low. 👍": "Nichts ist knapp. 👍",
"Nothing marked as “always at home” yet.": "Noch nichts als „immer im Haus“ markiert.",
"Nothing new for the shopping list.": "Nichts Neues für die Einkaufsliste.",
"Nothing planned yet": "Noch nichts geplant",
"Nothing planned yet.": "Noch nichts geplant.",
"On a recipe page, click the bookmark – done, the recipe is copied.": "Auf einer Rezeptseite das Lesezeichen anklicken – fertig, Rezept ist kopiert.",
"On the phone (Chrome on Android, Safari on iPhone)": "Am Handy (Chrome auf Android, Safari auf dem iPhone)",
"On the recipe page, type “To Fooodie” into the address bar and tap the suggestion with the 🔖 star (Android). On iPhone: open bookmarks and tap it.": "Auf der Rezeptseite in die Adresszeile „Zu Fooodie“ tippen und den Vorschlag mit dem 🔖-Stern antippen (Android). Auf dem iPhone: Lesezeichen öffnen und antippen.",
"Only with API key": "Nur mit API-Schlüssel",
"Only you see this list. It is stored encrypted. The AI plan never picks anything with your ": "Nur du siehst diese Liste. Gespeichert wird sie verschlüsselt. Der KI-Plan nimmt nie etwas mit deinen ",
"Open original page ↗": "Original-Seite öffnen ↗",
"Open ›": "Öffnen ›",
"Pantry": "Vorrat",
"Pantry not reachable.": "Vorrat nicht erreichbar.",
"Peel and dice the potatoes.\nSauté the onion in oil …": "Kartoffeln schälen und würfeln.\nZwiebel in Öl andünsten …",
"Photograph the barcode (close and sharp). Then pick the expiry date – the item goes on the shelf and is ticked off the shopping list.": "Strichcode fotografieren (nah und scharf). Danach Ablaufdatum wählen – die Sache kommt ins Regal und wird auf der Einkaufsliste abgehakt.",
"Photograph the barcode – the oldest package is taken out.": "Strichcode fotografieren – die älteste Packung wird ausgetragen.",
"Photos/PDFs take 1–3 minutes – with “–” at the top you can minimise the window meanwhile.": "Fotos/PDF dauern 1–3 Minuten – mit „–“ oben kannst du das Fenster solange klein machen.",
"Picture saved": "Bild gespeichert",
"Plan": "Plan",
"Plan by {0} is waiting for approval – in favour: {1} ({2}/{3})": "Plan von {0} wartet auf Freigabe – dafür: {1} ({2}/{3})",
"Plan is up for approval": "Plan steht zur Freigabe",
"Planning on the TV – tap days and recipes, the TV shows along.": "Planung läuft am Fernseher – tippe Tage und Rezepte an, der Fernseher zeigt mit.",
"Preparing …": "Bereite vor …", "At most 8 photos/PDFs at once.": "Höchstens 8 Fotos/PDFs auf einmal.",
"Printing failed: ": "Drucken ging nicht: ",
"Printing …": "Wird gedruckt …",
"Product": "Produkt",
"Your rating": "Deine Bewertung",
"Your vote was not saved.": "Deine Stimme wurde nicht gespeichert.",
"No answer – maybe your vote did not arrive. Please vote again, that does no harm.": "Keine Antwort – vielleicht kam deine Stimme nicht an. Bitte stimm noch einmal ab, das schadet nicht.",
"{0} of 5 stars": "{0} von 5 Sternen",
"Average: {0} ★ ({1})": "Durchschnitt: {0} ★ ({1})",
"Propose plan": "Plan vorschlagen",
"Propose plan ({0} {1})": "Plan vorschlagen ({0} {1})",
"Put up for a vote (no phones set up)": "Zur Abstimmung gestellt (keine Handys eingerichtet)",
"Rating removed": "Bewertung zurückgenommen",
"Read only": "Nur lesen",
"Reading barcode …": "Lese Strichcode …",
"Really delete?": "Wirklich löschen?",
"Recipe": "Rezept",
"Recipe created – add a picture?": "Rezept angelegt – jetzt noch ein Bild?",
"Recipe read – tap bottom right to view": "Rezept gelesen – unten rechts antippen zum Ansehen",
"Recipe saved": "Rezept gespeichert",
"Recipes": "Rezepte",
"Recipes with {0}": "Rezepte mit {0}",
"Refresh failed: ": "Aktualisieren fehlgeschlagen: ",
"Reset filters": "Filter zurücksetzen",
"Review {0}": "{0} durchsehen",
"Save": "Speichern",
"Save note": "Notiz speichern",
"Saved – applies immediately": "Gespeichert – gilt sofort",
"Scan groceries in": "Einkauf einscannen",
"Scan used-up items": "Verbraucht scannen",
"Scanner won't start: ": "Scanner startet nicht: ",
"Search recipes …": "Rezept suchen …",
"Search the web (opens in your own browser) and then import with “＋ Recipe”. For sites that block imports, copy and paste the recipe text.": "Im Internet suchen (öffnet im eigenen Browser) und dann mit „＋ Rezept“ importieren. Bei REWE und EDEKA den Rezepttext kopieren und einfügen.",
"Search {0} ↗": "Bei {0} suchen ↗",
"Searching …": "Suche …",
"Select all": "Alle wählen",
"Send for vote": "Zur Abstimmung",
"Vote ({0})": "Abstimmen ({0})",
"You have voted on everything.": "Du hast über alles abgestimmt.",
"Send the plan {0} to {1} out for a vote? Everyone else gets a notification on their phone.": "Plan {0} bis {1} zur Abstimmung schicken? Alle anderen bekommen eine Nachricht aufs Handy.",
"Servings": "Portionen",
"Settings": "Einstellungen",
"Shopping": "Einkauf",
"Shopping list": "Einkaufsliste",
"Shopping list: {0} items": "Einkaufsliste: {0} Einträge",
"Tap the screen once so that the display stays on.": "Tippe einmal auf den Bildschirm, damit das Display anbleibt.",
"Fooodie cannot keep the display on here. Set a longer time in the settings of your device.":
  "Fooodie kann das Display hier nicht anlassen. Stell in den Einstellungen deines Geräts eine längere Zeit ein.",
"Show cooking mode in landscape even if screen rotation is locked": "Kochmodus quer anzeigen, auch wenn die Bildschirmdrehung gesperrt ist",
"Show or hide recipe and step pictures": "Rezept- und Schrittbilder ein- oder ausblenden",
"Side/bread/dip": "Beilage/Brot/Dip",
"Size": "Größe",
"Some sites block automatic downloads: open the recipe in your own browser, copy it with the bookmarklet and paste it below.": "REWE, EDEKA & Co. sperren automatische Abrufe: Rezept im eigenen Browser öffnen, mit dem Lesezeichen kopieren und unten einfügen.",
"Starting …": "Startet …",
"Stays as planned: {0}": "Bleibt wie geplant: {0}",
"Step 1 of 2: Which dishes should go on the shopping list? Deselected ones come back next time.": "Schritt 1 von 2: Welche Gerichte sollen auf die Einkaufsliste? Abgewählte kommen beim nächsten Mal wieder.",
"Step 2 of 2: Ingredients – added up and sorted by supermarket section. Untick = not this time. What's already on the list stays.": "Schritt 2 von 2: Zutaten – zusammengerechnet und nach Supermarkt sortiert. Häkchen weg = diesmal nicht. Was schon auf der Liste steht, bleibt.",
"Step {0} of {1}": "Schritt {0} von {1}",
"Storage status not available.": "Speicherstand nicht abrufbar.",
"Suggest for the plan": "Für den Plan vorschlagen",
"Suggest “{0}” for …": "„{0}“ vorschlagen für …",
"Suggested for {0}": "Für {0} vorgeschlagen",
"Suggestion": "Vorschlag",
"Suggestions and votes": "Vorschläge und Stimmen",
"TV – planning round (for the “Meals TV” dashboard)": "Fernseher – Planungsrunde (für das Dashboard „Essen TV“)",
"Taken out: {0}{1}": "Ausgetragen: {0}{1}",
"Tap a day and choose a dish. The others approve the plan or suggest something else for single days.": "Tag antippen und Gericht wählen. Die anderen genehmigen den Plan oder schlagen für einzelne Tage etwas anderes vor.",
"Tap to see matching recipes – the AI plan uses these items first.": "Antippen zeigt passende Rezepte – der KI-Plan nimmt diese Sachen von selbst zuerst.",
"Tap to suggest something": "Antippen, um etwas vorzuschlagen",
"Tap “Copy code”.": "„Code kopieren“ tippen.",
"The bookmarklet only reads what the page already shows in your browser and sends nothing anywhere – it just puts the data on the clipboard.": "Das Lesezeichen liest nur, was die Seite in deinem Browser ohnehin anzeigt, und schickt nichts weg – es legt die Daten nur in die Zwischenablage.",
"The shelf is still empty": "Das Regal ist noch leer",
"This recipe has no steps.": "Dieses Rezept hat keine Schritte.",
"Tip: enter general terms and specifics, e.g. “nuts” and “almonds”, or “milk”, “cream”, “cheese” for lactose.": "Tipp: Oberbegriffe und Einzelnes eintragen, z. B. „Nüsse“ und „Mandeln“, „Milch“, „Sahne“, „Käse“ bei Laktose.",
"To review": "Zum Durchsehen",
"To the plan": "Zum Plan",
"Today": "Heute",
"Tomorrow": "Morgen",
"Uploading …": "Wird hochgeladen …",
"Use it to get recipes from sites that block automatic downloads: open the recipe in your browser as usual, tap the bookmark – it copies the recipe data (with picture and source) – and paste it here under “＋ Recipe → Paste recipe text”. Works on any recipe page.": "Damit holst du Rezepte von Seiten, die automatische Abrufe sperren (REWE, EDEKA …): Du öffnest das Rezept ganz normal in deinem Browser, tippst aufs Lesezeichen – es kopiert die Rezeptdaten (mit Bild und Quelle) – und fügst sie hier unter „＋ Rezept → Rezepttext einfügen“ ein. Klappt auf jeder Rezeptseite.",
"Use up soon": "Bald aufbrauchen",
"Via “Recipe” (＋): link (expand ▾ for several, one per line), recipe text/bookmarklet, photo/PDF – or “✍️ Write it yourself”. ": "Über „Rezept“ (＋): Link (mehrere mit ▾ aufklappen, einer pro Zeile), Rezepttext/Lesezeichen, Foto/PDF – oder „✍️ Selbst schreiben“. ",
"View full recipe": "Ganzes Rezept ansehen",
"View recipe": "Rezept ansehen",
"View reminders": "Erinnerungen ansehen",
"Vote": "Abstimmen",
"Vote on the meal plan": "Essensplan abstimmen",
"Vote open: {0} · Thaw tomorrow: {1} · Shopping (checked: {2}): {3}": "Abstimmung offen: {0} · Auftauen morgen: {1} · Einkauf (geprüft: {2}): {3}",
"Waiting …": "Wartet …",
"Week": "Woche",
"What for? e.g. “iPhone shortcut Alex”": "Wofür? z. B. „iPhone-Kurzbefehl Alex“",
"What is {0}? (e.g. dishwasher tabs)": "Was ist {0}? (z. B. Spülmaschinentabs)",
"Which recipes match? e.g. “Dishes kids like: mild, not spicy, no mushrooms”": "Welche Rezepte passen? z. B. „Gerichte, die Kinder mögen: mild, nicht scharf, ohne Pilze“",
"Who may vote (voters), who may only view (read_only; with “only_listed_users” everyone else sees nothing), admins, planning period, AI and TV are set in HA under Settings → Apps → Fooodie → Configuration.": "Wer abstimmen darf (voters), wer nur ansehen darf (read_only, mit „only_listed_users“ sehen alle anderen nichts), Admins, Planungszeitraum, KI und Fernseher stellst du in HA unter Einstellungen → Apps → Fooodie → Konfiguration ein.",
"Whole week ›": "Ganze Woche ›",
"With AI it can take 1–2 minutes – with “–” at the top you can minimise the window meanwhile.": "Mit KI kann es 1–2 Minuten dauern – mit „–“ oben kannst du das Fenster solange klein machen.",
"With “–” at the top of the window the import keeps running in the background. “🔖 Set up the bookmarklet” gives you the bookmarklet for sites that block imports.": "Mit „–“ oben im Fenster läuft der Import im Hintergrund weiter. Unter „🔖 Lesezeichen einrichten“ gibt es das Lesezeichen für REWE, EDEKA & Co.",
"Write a recipe yourself": "Rezept selbst schreiben",
"You don't like this": "Magst du nicht",
"Your allergy/intolerance": "Deine Allergie/Unverträglichkeit",
"allergies and less often what you don't like.": "Allergien und seltener, was du nicht magst.",
"In recipes your allergies are marked for everyone who cooks, on every device and in print: as “⚠ allergy” at the ingredient or step, without names. The voice assistant says them, too.": "In Rezepten werden deine Allergien für alle markiert, die kochen, auf jedem Gerät und auf Papier: als „⚠ Allergie“ an der Zutat oder am Schritt, ohne Namen. Auch der Sprachassistent sagt sie.",
" ⚠ allergy": " ⚠ Allergie",
"Allergy or intolerance in the family": "Allergie oder Unverträglichkeit in der Familie",
"⚠ Allergies cannot be fully checked right now – please check the ingredients yourself.": "⚠ Allergien können gerade nicht vollständig geprüft werden – bitte prüf die Zutaten selbst.",
"already suggested – tapping votes for it": "schon vorgeschlagen – Antippen stimmt dafür",
"also matches in ingredients": "auch Treffer in den Zutaten",
"always at home": "immer im Haus",
"are running low": "sind knapp",
"assigned by the AI – tap to correct": "von der KI zugeordnet – antippen zum Korrigieren",
"by {0}": "von {0}",
"by {0}{1}": "von {0}{1}",
"cheap": "günstig",
"corrected by hand in the recipe view.": "Rezeptansicht von Hand korrigieren.",
"day": "Tag",
"days": "Tage",
"delete": "löschen",
"dinner": "Mittagessen",
"dish": "Gericht",
"dishes": "Gerichte",
"e.g. Grandma's cookbook or https://… (optional)": "z. B. Omas Kochbuch oder https://… (optional)",
"e.g. UHT milk 3.5 %": "z. B. H-Milch 3,5 %",
"e.g. milk (for recipes/shopping)": "z. B. milch (für Rezepte/Einkauf)",
"e.g. nuts, celery, coriander": "z. B. Nüsse, Sellerie, Koriander",
"expires today": "läuft heute ab",
"expiring soon": "laufen bald ab",
"for ": "für ",
"https://www.google.com/search?q={0}+recipe": "https://www.chefkoch.de/rs/s0/{0}/Rezepte.html",
"https://… (optional)": "https://… (optional)",
"is running low": "ist knapp",
"item at home": "Sache im Haus",
"items at home": "Sachen im Haus",
"Recipe copied ✓\nIn Fooodie: ＋ Recipe → paste into “Paste recipe text” (Ctrl+V or long-press).": "Rezept kopiert ✓\nIn Fooodie: ＋ Rezept → im Feld „Rezepttext einfügen“ einfügen (Strg+V bzw. lange drücken).",
"No recipe data found – page text copied.\nPaste it in Fooodie under “Paste recipe text”.": "Keine Rezeptdaten gefunden – Seitentext kopiert.\nIn Fooodie unter „Rezepttext einfügen“ einfügen.",
"never cooked": "noch nie gekocht",
"never use": "nie benutzen",
"new dish": "neues Gericht",
"newly chosen": "neu gewählt",
"no expiry date": "ohne Ablaufdatum",
"no longer “always at home”": "nicht mehr „immer im Haus“",
"no response": "keine Antwort",
"not on the list": "nicht auf der Liste",
"one line per entry": "eine Zeile pro Eintrag",
"one sentence – the AI then reads every recipe and assigns it (takes a few minutes depending on the AI). Single recipes can be ": "einem Satz – die KI liest dann jedes Rezept und ordnet es zu (dauert je nach KI ein paar Minuten). Einzelne Rezepte lassen sich in der ",
"open – ": "offen – ",
"or tap a day and suggest something else": "oder einen Tag antippen und etwas anderes vorschlagen",
"pcs": "Stück",
"preselected": "vorausgewählt",
"read only": "nur lesen",
"never": "nie",
"tap to stop": "antippen zum Beenden",
"tap twice to stop": "zweimal antippen zum Beenden",
"It is running. To stop it, tap twice on the small timer at the bottom.": "Er läuft. Zum Beenden unten zweimal auf den kleinen Timer tippen.",
"Timers": "Timer",
"⏱ Timers": "⏱ Timer",
"⏱ Timer": "⏱ Timer",
"What for? e.g. Turn the roast": "Wofür? z. B. Braten umdrehen",
"What for?": "Wofür?",
"Hours": "Stunden",
"Seconds": "Sekunden",
"h": "Std.",
"min": "Min.",
"s": "Sek.",
"How often": "Wie oft",
"Once": "Einmal",
"Repeat every …": "Wiederholen alle …",
"Daily at …": "Täglich um …",
"times": "mal",
"Timer": "Timer",
"A timer needs at least 1 second.": "Ein Timer braucht mindestens 1 Sekunde.",
"A repeating timer needs at least 1 minute.": "Ein wiederholender Timer braucht mindestens 1 Minute.",
"⏱ {0} started": "⏱ {0} gestartet",
"How long": "Wie lange",
"Remind by push (on their phones)": "Per Push erinnern (auf ihren Handys)",
"Start timer": "Timer starten",
"{0} more": "noch {0}",
"Stop": "Beenden",
"Stop?": "Beenden?",
"Running timers": "Laufende Timer",
"No speakers found in Home Assistant.": "Keine Lautsprecher in Home Assistant gefunden.",
"Nobody may plan yet.": "Noch darf niemand planen.",
"Volume for {0}": "Lautstärke für {0}",
"🔊 Try the timer announcement": "🔊 Timer-Ansage ausprobieren",
"Announced on: {0}": "Angesagt auf: {0}",
"Reminders & timers": "Erinnerungen & Timer", "did not get through: {0}": "nicht angekommen: {0}", "The last change is not saved yet – not tried.": "Die letzte Änderung ist noch nicht gespeichert – nicht ausprobiert.", "More settings ({0})": "Weitere Einstellungen ({0})", "Fewer settings": "Weniger Einstellungen", "‹ All settings": "‹ Alle Einstellungen", "Greyed out: no phone chosen for them under “Phones for reminders” yet.": "Ausgegraut: unter „Handys für Erinnerungen“ ist noch kein Handy zugeordnet.", "Home Assistant language: {0}. Six languages are built in – the AI can translate Fooodie into any other.": "Sprache von Home Assistant: {0}. Sechs Sprachen sind eingebaut – die KI kann Fooodie in jede andere übersetzen.", "Planning": "Planen", "AI": "KI", "not reachable now: {0}": "gerade nicht erreichbar: {0}",
"(not reachable in Home Assistant right now)": "(in Home Assistant gerade nicht erreichbar)",
"iPhone/iPad: allow critical alerts once – Settings → Notifications → Home Assistant → Critical Alerts.": "iPhone/iPad: kritische Mitteilungen einmal erlauben – Einstellungen → Mitteilungen → Home Assistant → Kritische Hinweise.",
"Step {0}": "Schritt {0}",
"Time's up! – tap to stop": "Zeit ist um! – antippen zum Beenden",
"ⓘ Tip": "ⓘ Tipp",
"Recipe {0} of {1}": "Rezept {0} von {1}",
"All recipes reviewed.": "Alle Rezepte durchgesehen.",
"Write the note in the field first.": "Schreib die Notiz zuerst ins Feld.",
"This recipe is open below – accept or discard it first.": "Dieses Rezept ist unten offen – erst übernehmen oder verwerfen.",
"Paste a recipe link or a recipe text first – or choose a photo.": "Erst einen Rezept-Link oder Rezepttext einfügen – oder ein Foto wählen.",
"AI plan: 1 day filled": "KI-Plan: 1 Tag gefüllt",
"Create a script in Home Assistant ↗": "Skript in Home Assistant anlegen ↗",
"The retailer integrations are made by third parties, without any guarantee; unofficial ones may break the retailer's terms of use – at your own risk. The lines of your list go to the chosen destination: through the integration to the retailer, to the service of the to-do list (e.g. Bring!) or to the admin's script. Brand names belong to their owners.": "Die Händler-Integrationen stammen von Drittanbietern, ohne Gewähr; inoffizielle können gegen die Nutzungsbedingungen des Händlers verstoßen – Nutzung auf eigenes Risiko. Die Zeilen deiner Liste gehen an das gewählte Ziel: über die Integration an den Händler, an den Dienst der To-do-Liste (z. B. Bring!) oder an das Skript des Admins. Markennamen gehören ihren Inhabern.",
"“🛒 Into the cart at …” in the shopping list sends its lines through Home Assistant to the chosen destination: a retailer's cart, a to-do list or an admin's script. Fooodie never orders or pays. A retailer picks the products itself, so check its cart in its app before you order. Set up under ⚙ Settings → Shopping (admins).": "„🛒 In den Warenkorb bei …“ in der Einkaufsliste sendet ihre Zeilen über Home Assistant an das gewählte Ziel: den Warenkorb eines Händlers, eine To-do-Liste oder ein Skript des Admins. Fooodie bestellt und bezahlt nie. Ein Händler wählt die Produkte selbst, also prüfe seinen Warenkorb in seiner App, bevor du bestellst. Einrichten unter ⚙ Einstellungen → Einkauf (Admins).",
"Shopping at retailers": "Einkaufen bei Händlern",
"Sent to {0}": "An {0} gesendet",
"Send the whole list to {0} once more? Every line goes on it again – also what was just added.": "Die ganze Liste noch einmal an {0} senden? Jede Zeile kommt erneut darauf – auch das gerade Hinzugefügte.",
"{0} items sent to {1} – please check before ordering.": "{0} Artikel an {1} gesendet – bitte vor dem Bestellen prüfen.",
"handed over": "übergeben",
"{0} already sent to {1} before – not sent again.": "{0} schon früher an {1} gesendet – nicht noch einmal gesendet.",
"{0} of the list already sent to {1}": "{0} von der Liste schon an {1} gesendet",
"{0} unclear – please check.": "{0} unklar – bitte prüfen.",
"Send the whole list to {0} once more? Everything goes into the cart again – also what was just added.": "Die ganze Liste noch einmal an {0} senden? Alles kommt erneut in den Warenkorb – auch das gerade Hinzugefügte.",
"Send the rest": "Rest senden",
"🛒 Into the cart at: {0}": "🛒 In den Warenkorb bei: {0}",
"In the cart at {0}": "Im Warenkorb bei {0}",
"The retailer picks the products itself – please check the cart in its app before you order. Fooodie only fills the cart, it never orders or pays.": "Der Händler wählt die Produkte selbst aus – bitte prüfe den Warenkorb in seiner App, bevor du bestellst. Fooodie füllt nur den Warenkorb, es bestellt und bezahlt nie.",
"put into the cart": "in den Warenkorb gelegt",
"not found": "nicht gefunden",
"unclear – please check": "unklar – bitte prüfen",
"✗: nothing found, or an error from Home Assistant. These lines go again at the next press, after the others.": "✗: Es wurde nichts gefunden, oder Home Assistant hat einen Fehler gemeldet. Diese Zeilen gehen beim nächsten Drücken nach den anderen noch einmal.",
"?: no answer in time – the line may have arrived all the same. It counts as sent.": "?: Keine Antwort rechtzeitig – die Zeile kann trotzdem angekommen sein. Sie zählt als gesendet.",
"not sent this time": "diesmal nicht gesendet",
"check the amount": "Menge prüfen",
"Nothing new on the shopping list for this cart.": "Nichts Neues auf der Einkaufsliste für diesen Warenkorb.",
"{0} more items – press again to send them.": "Noch {0} weitere Artikel – zum Senden noch einmal drücken.",
"Send all again": "Alle noch einmal senden",
"not running right now – Home Assistant tries again": "läuft gerade nicht – Home Assistant versucht es erneut",
"switched off in Home Assistant": "in Home Assistant ausgeschaltet",
"integration not installed": "Integration nicht installiert",
"installed, but not signed in": "installiert, aber nicht angemeldet",
"choose the list or script below": "Liste oder Skript unten auswählen",
"Fooodie gave no answer.": "Fooodie hat nicht geantwortet.",
"Home Assistant not reachable": "Home Assistant nicht erreichbar",
"install ↗": "installieren ↗",
"Fooodie only puts things into the cart – ordering and paying stay with you, in the retailer's app.": "Fooodie legt nur in den Warenkorb – bestellen und bezahlen bleibt bei dir, in der App des Händlers.",
"from step {0}": "aus Schritt {0}",
"view only": "nur ansehen",
"set by hand": "von Hand gesetzt",
"so far: {0}": "bisher: {0}",
"stays as planned": "bleibt wie geplant",
"still free": "noch frei",
"swap with: {0}": "tauschen mit: {0}",
"to http://<hostname>:8098/api/… from Home Assistant (e.g. a rest_command; the hostname, like a1b2c3d4-fooodie, is on the app's Info page). Other computers need the direct port switched on (see the documentation). “full” acts as the chosen person (plan, vote), “read only” may only query.": "an http://<hostname>:8098/api/… aus Home Assistant (z. B. ein rest_command; den Hostnamen, etwa a1b2c3d4-fooodie, zeigt die Info-Seite der App). Andere Computer brauchen den eingeschalteten direkten Port (siehe Dokumentation). „voll“ handelt als die gewählte Person (planen, abstimmen), „nur lesen“ darf nur abfragen.",
"today": "heute",
"tomorrow": "morgen",
"waiting for ": "wartet auf ",
"when less than {0} MB is free": "wenn weniger als {0} MB frei sind",
"withdraw": "zurückziehen",
"{0} days": "{0} Tage",
"{0} days left": "noch {0} Tage",
"1 dish rated 👍.": "1 Gericht bewertet 👍.",
"1 dish rated.": "1 Gericht bewertet.",
"{0} dishes rated, {1} of them 👍.": "{0} Gerichte bewertet, {1} davon 👍.",
"{0} for {1}": "{0} für {1}",
"{0} is free again": "{0} ist wieder frei",
"{0} of {1}": "{0} von {1}",
"{0} of {1} done": "{0} von {1} fertig",
"{0} of {1} imported – tap": "{0} von {1} importiert – antippen",
"{0} of {1} recipes imported": "{0} von {1} Rezepten importiert",
"{0} pcs": "{0} Stück",
"{0} servings": "{0} Portionen",
"{0} suggestions": "{0} Vorschläge",
"{0} {1} selected – tap “Import”": "{0} {1} gewählt – „Importieren“ tippen",
"{0} · created {1} · last used {2}": "{0} · angelegt {1} · zuletzt benutzt {2}",
"– nothing entered –": "– nichts eingetragen –",
"not readable – please remove and enter again": "nicht lesbar – bitte entfernen und neu eintragen",
"– with “AI: suggest a dish” the AI looks for something for exactly that day. With “Send for vote” everyone gets a phone notification and votes by swiping (right 👍, left 👎, up ⭐). On a PC you move a dish by dragging it to another day, otherwise use “📅 Move to another day” inside the day.": "– mit „KI: Gericht vorschlagen“ sucht die KI etwas für genau diesen Tag. Mit „Zur Abstimmung“ bekommen alle eine Nachricht aufs Handy und stimmen per Wischen ab (rechts 👍, links 👎, hoch ⭐). Ein Gericht verschiebst du am PC durch Ziehen auf einen anderen Tag, sonst im Tag über „📅 Auf anderen Tag verschieben“.",
"“AI plan” fills free days (no meat or the same side dish twice in a row). Tap a day to suggest something yourself ": "„KI-Plan“ füllt freie Tage (kein Fleisch oder dieselbe Beilage zweimal hintereinander). Einen Tag antippen, um selbst etwas vorzuschlagen ",
"“{0}” deleted": "„{0}“ gelöscht",
"… and {0} more": "… und {0} weitere",
"… or paste an image link (right-click the image → copy image address)": "… oder Bild-Link einfügen (Rechtsklick aufs Bild → Bildadresse kopieren)",
"… or paste recipe text": "… oder Rezepttext einfügen",
"… or type the barcode number": "… oder Strichcode-Nummer eintippen",
"‹ Back": "‹ Zurück",
"← Dishes": "← Gerichte",
"⏰ Time's up!": "⏰ Zeit ist um!",
"Timer for step {0}": "Timer für Schritt {0}",
"⏳ reading": "⏳ wird gelesen",
"⏳ still open – missing {0}": "⏳ noch offen – es fehlen {0}",
"⏳ waiting": "⏳ wartet",
"⏳ waiting …": "⏳ wartet …",
"⚠ Allergies & intolerances": "⚠ Allergien & Unverträglichkeiten",
"⚠ not suitable for everyone (allergy)": "⚠ passt nicht für alle (Allergie)",
"⚠ The ingredients were not read completely – please compare them with the original.": "⚠ Die Zutaten wurden nicht vollständig gelesen – bitte mit dem Original vergleichen.",
"The AI only read a part of the long text.": "Die KI hat nur einen Teil des langen Textes gelesen.",
"Not all pages of the PDF could be read.": "Nicht alle Seiten des PDFs konnten gelesen werden.",
"Not all pictures could be read.": "Nicht alle Bilder ließen sich lesen.",
"The recipe is longer than Fooodie can keep.": "Das Rezept ist länger, als Fooodie speichern kann.",
"Compared with the original, the ingredients are complete": "Mit dem Original verglichen, Zutaten sind vollständig",
"This is how the ingredients are stored now. Your own ones are still in the fields above.": "So sind die Zutaten jetzt gespeichert. Deine eigenen stehen noch oben in den Feldern.",
"Use the stored ingredients": "Gespeicherte Zutaten übernehmen",
"Keep my ingredients": "Meine Zutaten behalten",
"Really complete? Tap again to confirm": "Wirklich vollständig? Zum Bestätigen noch einmal tippen",
"Compared with the original by {0} on {1}": "Mit dem Original verglichen von {0} am {1}",
"✅ Approve for everyone": "✅ Für alle genehmigen",
"✍️ Without barcode": "✍️ Ohne Strichcode",
"✍️ Write it yourself": "✍️ Selbst schreiben",
"✏️ Edit": "✏️ Bearbeiten",
"✓ Accept": "✓ Übernehmen",
"✓ Cooked – deduct ingredients from the pantry": "✓ Gekocht – Zutaten vom Vorrat abziehen",
"✓ Done – deduct ingredients from the pantry": "✓ Fertig – Zutaten vom Vorrat abziehen",
"✓ Marked as cooked – ingredients deducted from the pantry": "✓ Als gekocht eingetragen – Zutaten sind vom Vorrat abgezogen",
"✓ most votes": "✓ meiste Stimmen",
"✗ all suggestions rejected": "✗ alle Vorschläge abgelehnt",
"✨ AI plan": "✨ KI-Plan",
"➖ Used up": "➖ Verbraucht",
"⟲ Portrait": "⟲ Hochkant",
"＋ Import recipe": "＋ Rezept importieren",
"🎲 drawn by lot (no majority)": "🎲 ausgelost (keine Mehrheit)",
"👍 Approve the whole plan": "👍 Ganzen Plan genehmigen",
"👎 I don't like": "👎 Mag ich nicht",
"👩‍🍳 Cooking mode – step by step": "👩‍🍳 Kochmodus – Schritt für Schritt",
"📅 Move to another day": "📅 Auf anderen Tag verschieben",
"📌 Fix": "📌 Festlegen",
"📌 Fix right away (admin – no vote)": "📌 Gleich festlegen (Admin – ohne Abstimmung)",
"📌 fixed": "📌 festgelegt",
"📌 fixed – release": "📌 festgelegt – lösen",
"📌 set by {0}": "📌 festgelegt von {0}",
"📷 Photo / PDF – in the sidebar": "📷 Foto / PDF – in der Seitenleiste",
"📷 Photograph barcode": "📷 Strichcode fotografieren",
"📺 Planning on the TV – whatever you tap, everyone sees.": "📺 Planung läuft am Fernseher – was du antippst, sehen alle mit.",
"📺 Planning with {0}": "📺 Planung mit {0}",
"🔁 Find duplicate recipes": "🔁 Doppelte Rezepte suchen",
"🔍  Search the pantry …": "🔍  Im Vorrat suchen …",
"🔎 Searching for a recipe …": "🔎 Rezept wird gesucht …",
"🔎 The AI is searching the web for a well-rated recipe for this day – it will appear in a few minutes.": "🔎 Die KI sucht im Netz ein gut bewertetes Rezept für diesen Tag – es erscheint in ein paar Minuten.",
"🔎 The AI is searching the web for a well-rated recipe …": "🔎 Die KI sucht im Netz ein gut bewertetes Rezept …",
"🔎 searching": "🔎 wird gesucht",
"🔑 API keys": "🔑 API-Schlüssel",
"🔑 Manage API keys": "🔑 API-Schlüssel verwalten",
"🔖 Set up the bookmarklet": "🔖 Lesezeichen einrichten",
"🖨 Print": "🖨 Drucken",
"🖼 Add picture": "🖼 Bild hinzufügen",
"🖼 Change picture": "🖼 Bild ändern",
"🖼 Pictures off": "🖼 Bilder aus",
"🖼 Pictures on": "🖼 Bilder an",
"🗑 Delete": "🗑 Löschen",
"🗑 Remove from plan": "🗑 Aus dem Plan nehmen",
"🛒 Put ticked items on the shopping list": "🛒 Angehakte auf die Einkaufsliste",
"🤖 AI is assigning … {0} of {1}": "🤖 KI ordnet zu … {0} von {1}",
"🤖 AI · {0} of {1} recipes match": "🤖 KI · {0} von {1} Rezepten passen",
"🤖 AI: suggest a dish": "🤖 KI: Gericht vorschlagen",
"🤖 Suggestion for {0}: {1}": "🤖 Vorschlag für {0}: {1}",
"🥜 My allergies & preferences": "🥜 Meine Allergien & Vorlieben",
  "⚠ The settings file cannot be read. Fooodie uses the last good state, changed settings are not saved.":
    "⚠ Die Einstellungsdatei lässt sich nicht lesen. Fooodie läuft mit dem letzten guten Stand weiter, "
    + "geänderte Einstellungen werden nicht gespeichert.",
  "Bring back the last good state": "Letzten guten Stand wiederherstellen",
  "The damaged file is kept beside it, unchanged, with any keys in it.": "Die beschädigte Datei bleibt unverändert daneben liegen, auch mit Schlüsseln darin.",
  "The settings are back.": "Die Einstellungen sind wieder da.",
  "Set up the settings anew": "Einstellungen neu einrichten",
  "Set up the settings anew?": "Einstellungen neu einrichten?",
  "Yes, set up anew": "Ja, neu einrichten",
  "Enter the people": "Personen eintragen",
  "If you have a backup of Home Assistant, restore that instead: all settings are in it.":
    "Gibt es ein Backup von Home Assistant, spiel lieber das ein: Darin sind alle Einstellungen.",
  "All settings start empty: people and rights, AI keys, shopping list, reminders. Recipes, plan and allergies stay. Fooodie opens again as soon as people are entered.":
    "Alle Einstellungen fangen leer an: Personen und Rechte, KI-Schlüssel, Einkaufsliste, Erinnerungen. "
    + "Rezepte, Plan und Allergien bleiben. Fooodie öffnet wieder, sobald Personen eingetragen sind.",
  "⚠ Allergies are stored for names that are not entered here: {0}. They still count. Whoever has a new name has to enter their allergies again under it.":
    "⚠ Es gibt gespeicherte Allergien zu Namen, die hier nicht eingetragen sind: {0}. Sie zählen weiter. "
    + "Wer jetzt anders heißt, muss seine Allergien unter dem neuen Namen noch einmal eintragen."
};
Object.assign(FOOODIE_DE, {"Every user of Home Assistant can call a rest_command with any path and data, also people who may only view: a key in it gives all of them its rights. So never put a “full” key there; a “read only” key also shows the family data to people who are not listed in Fooodie.": "Jeder Benutzer von Home Assistant kann einen rest_command mit beliebigem Pfad und beliebigen Daten aufrufen, auch wer nur ansehen darf: Ein Schlüssel darin gibt allen seine Rechte. Deshalb dort nie einen Schlüssel „voll“ verwenden; ein Schlüssel „nur lesen“ zeigt die Familiendaten auch Leuten, die in Fooodie nicht eingetragen sind.", "“Shopping only” may just fill the shopping list and scan barcodes – the right one for automations. Never put a key into an address or the data.": "„Nur Einkauf“ darf nur die Einkaufsliste füllen und Strichcodes scannen – der richtige für Automationen. Einen Schlüssel nie in eine Adresse oder in die Daten schreiben.", "full, as {0}": "voll, als {0}", "shopping only, as {0}": "nur Einkauf, als {0}", "device of {0}": "Gerät von {0}", "Shopping only": "Nur Einkauf"});
Object.assign(FOOODIE_DE, {" (new: {0})": " (neu: {0})", " min": " Min.", " · no source": " · ohne Quelle", " · {0} packages": " · {0} Packungen", " ⚠ your allergy": " ⚠ deine Allergie", " ⭐ must-have": " ⭐ unbedingt", "+1 month": "+1 Monat", "+1 year": "+1 Jahr", "+3 months": "+3 Monate", "Add to stock": "Einbuchen", "Allergy": "Allergie", "Always": "Immer", "Any": "Egal", "Best before": "Haltbar bis", "Code copied": "Code kopiert", "Collapse": "Zuklappen", "Cooked often": "Oft gekocht", "Copy": "Kopieren", "Copy code": "Code kopieren", "Cost: ": "Kosten: ", "Deducted: ": "Abgezogen: ", "Done!": "Geschafft!", "Easy": "Einfach", "Effort: ": "Aufwand: ", "Enjoy your meal! 🍽": "Guten Appetit! 🍽", "Full": "Voll", "Google": "Chefkoch", "How was it?": "Wie war's?", "Import": "Importieren", "Import again anyway": "Trotzdem neu importieren", "Ingredient": "Ist", "Keep": "Behalten", "Leave free": "Frei lassen", "Majority": "Mehrheit", "Manage filters": "Filter verwalten", "Meal plan": "Essensplan", "Medium": "Mittel", "Never": "Nie", "None": "Keine", "Nothing found": "Nichts gefunden", "On a PC (Chrome, Edge, Firefox)": "Am PC (Chrome, Edge, Firefox)", "Other": "Sonstiges", "Preview": "Vorschau", "Quantity": "Menge", "Really remove everything from {0}? {1}": "{0} wirklich komplett leeren? {1}", "Remove": "Entfernen", "Saved": "Gespeichert", "Scan package": "Packung scannen", "Servings & time": "Menge & Zeit", "Show the bookmarks bar (Ctrl+Shift+B).": "Lesezeichenleiste einblenden (Strg+Umschalt+B).", "Source": "Quelle", "Source: ": "Quelle: ", "Storage": "Speicher", "Sure?": "Sicher?", "Swipe: right 👍 · left 👎 · up ⭐ must-have": "Wischen: rechts 👍 · links 👎 · hoch ⭐ unbedingt", "Title": "Titel", "Tools": "Werkzeuge", "Understood: ": "Verstanden: ", "Unknown barcodes from the scanner": "Unbekannte Strichcodes vom Scanner", "View": "Ansehen", "When full": "Wenn voll", "Why? (optional)": "Warum? (optional)", "easy": "einfach", "elaborate": "aufwendig", "expensive": "teuer", "expired!": "abgelaufen!", "file": "Datei", "files": "Dateien", "from Mealie": "aus Mealie", "medium": "mittel", "min": "Min.", "no source": "ohne Quelle", "serving": "Portion", "without meat": "ohne Fleisch", "{0} links": "{0} Links", "{0} min": "{0} Min.", "{0} ★ saved": "{0} ★ gespeichert", "⏱ Timer {0} min": "⏱ Timer {0} Min.", "⏳ open": "⏳ offen", "⚙︎ Rule": "⚙︎ Regel", "✓ decided": "✓ steht", "✓ majority": "✓ Mehrheit", "✗ rejected": "✗ abgelehnt", "⟳ Landscape": "⟳ Quer", "＋ Create filter": "＋ Filter anlegen", "＋ Suggest something else": "＋ Etwas anderes vorschlagen", "🎲 drawn": "🎲 ausgelost", "🏷 AI filters:": "🏷 KI-Filter:", "🏷 Manage filters": "🏷 Filter verwalten", "👩‍🍳 Cooking mode": "👩‍🍳 Kochmodus", "📌 fixed": "📌 steht", "📷 Photo / PDF": "📷 Foto / PDF", "📷 Photo / file": "📷 Foto / Datei", "🔖 To Fooodie": "🔖 Zu Fooodie", "🤖 AI: suggest something else": "🤖 KI: etwas anderes vorschlagen"});
Object.assign(FOOODIE_DE, {"Menu": "Menü", "Starter": "Vorspeise", "Side": "Beilage", "Dessert": "Nachtisch", "{0} for {1}": "{0} für {1}", "Search recipes or just type, e.g. rice": "Rezept suchen oder einfach eintragen, z. B. Reis", "✓ Add as text": "✓ Als Text eintragen", "today": "heute"});
Object.assign(FOOODIE_DE, {"Side dishes": "Beilagen", "Offered as buttons for a side. The shopping list multiplies the amount per person by the day's servings.": "Erscheinen als Knöpfe, wenn du eine Beilage hinzufügst. Mit einer Menge pro Person rechnet die Einkaufsliste sie mal die Portionen des Gerichts an dem Tag.", "Could not load the side dishes.": "Beilagen konnten nicht geladen werden.", "Move up": "Nach oben", "Move down": "Nach unten", "e.g. rice": "z. B. Reis", "Amount per person": "Menge pro Person", "e.g. 75 g": "z. B. 75 g"});
Object.assign(FOOODIE_DE, {"Auto (HA language)": "Automatisch (Sprache in HA)"});
Object.assign(FOOODIE_DE, {"lupin": "Lupinen", "sulphites": "Sulfite", "Fooodie only recognises allergens by the words in the ingredient list and the steps. It can miss some – e.g. in ready-made products, under unusual names, with typos, or as traces. Always check the ingredients and packaging yourself. We accept no responsibility.": "Fooodie erkennt Allergene nur an den Wörtern der Zutatenliste und der Schritte und kann welche übersehen – z. B. in Fertigprodukten, unter ungewöhnlichen Namen, bei Tippfehlern oder als Spuren. Prüfe Zutaten und Verpackung immer selbst. Wir übernehmen keine Verantwortung."});
Object.assign(FOOODIE_DE, {"Integration: links are read as the site delivers them (recipe data), without the import browser of the app. If a site only shows its recipe with JavaScript, use the bookmarklet or paste the text. Photos and PDFs are read by the AI.": "Integration: Links werden so gelesen, wie die Seite sie ausliefert (Rezeptdaten) – ohne den Import-Browser der App. Zeigt eine Seite ihr Rezept nur per JavaScript, nimm das Lesezeichen oder füge den Text ein. Fotos und PDFs liest die KI.", "Fooodie runs as a Home Assistant integration – what only the app has": "Fooodie läuft als Home-Assistant-Integration – was nur die App hat", "A few things only the Fooodie app can do: open recipe sites that build their recipe only in the browser (use the bookmarklet or paste the text instead), recognise the text in photos itself (here the AI has to read the photo), and keep pictures on a network drive.": "Ein paar Dinge kann nur die Fooodie-App: Rezeptseiten öffnen, die ihr Rezept erst im Browser aufbauen (nimm stattdessen das Lesezeichen oder füge den Text ein), den Text in Fotos selbst erkennen (hier muss die KI das Foto lesen) und Bilder auf einem Netzwerkspeicher ablegen."});
Object.assign(FOOODIE_DE, {"Switch from Mealie": "Umstieg von Mealie", "Copies all recipes from Mealie (ingredients, steps, servings, picture, source). Running it again skips what is already here; Mealie itself stays unchanged.": "Übernimmt alle Rezepte aus Mealie (Zutaten, Schritte, Portionen, Bild, Quelle). Nochmal ausführen überspringt, was schon da ist; Mealie selbst bleibt unverändert.", "Mealie address, e.g. http://mealie.local:9000": "Mealie-Adresse, z. B. http://mealie.local:9000", "API token from Mealie (profile → API tokens)": "API-Schlüssel aus Mealie (Profil → API-Tokens)", "Copy recipes from Mealie": "Rezepte aus Mealie übernehmen", "{0} ({1} of {2})": "{0} ({1} von {2})", " · {0} errors": " · {0} Fehler", "Mealie address for pictures (optional) – the Mealie integration in HA is used": "Mealie-Adresse für die Bilder (optional) – die Mealie-Integration in HA wird benutzt"});
Object.assign(FOOODIE_DE, {"•••••• stored – type to replace": "•••••• hinterlegt – zum Ersetzen neu eintippen", "•••••• typed, not saved yet": "•••••• eingetippt, noch nicht gespeichert", "•••••• typed, not saved yet – fill in the rest": "•••••• eingetippt, noch nicht gespeichert – bitte den Rest ausfüllen", "not set": "nicht gesetzt", "– not used –": "– nicht benutzen –", "– no AI set up in Home Assistant –": "– keine KI in Home Assistant eingerichtet –", "– keep everything here –": "– alles hier behalten –", "– no network storage in Home Assistant yet –": "– noch kein Netzwerkspeicher in Home Assistant –", "– choose –": "– auswählen –", "e.g. gemma3:4b (list appears once Ollama is reachable)": "z. B. gemma3:4b (Liste erscheint, sobald Ollama erreichbar ist)", "No phones found – install the Home Assistant companion app on the phones.": "Keine Handys gefunden – auf den Handys die Home-Assistant-App installieren.", "– nobody –": "– niemand –"});
Object.assign(FOOODIE_DE, {"The plan is still loading – please try again in a moment.": "Der Plan lädt noch – bitte versuch es gleich noch einmal.", "The plan has just been updated – please check it and tap again.": "Der Plan wurde gerade aktualisiert – bitte schau kurz nach und tippe noch einmal."});
Object.assign(FOOODIE_DE, {"Offload storage: {0} – set, but not reachable right now": "Speicher auslagern: {0} – eingestellt, aber gerade nicht erreichbar", "Remembered: {0}": "Gemerkt: {0}", "Added to stock: {0}": "Eingebucht: {0}", "Several dishes for one day: only your last 👍 of that day counts.": "Mehrere Gerichte für einen Tag: Nur dein letztes 👍 für diesen Tag zählt."});
Object.assign(FOOODIE_DE, {"Offload storage: not set up": "Speicher auslagern: nicht eingerichtet", ", offloaded {0} MB": ", ausgelagert {0} MB", "Offload storage: {0}": "Speicher ausgelagert: {0}"});
Object.assign(FOOODIE_DE, {"Ingredients": "Zutaten", "One ingredient per field, e.g. “500 g potatoes”. Enter adds the next ingredient. Subheading: “## For the sauce”. Pasting several lines works too – they are split into fields.": "Eine Zutat pro Feld, z. B. „500 g Kartoffeln“. Enter fügt die nächste Zutat hinzu. Zwischenüberschrift: „## Für die Soße“. Mehrere Zeilen einfügen geht auch – sie werden auf Felder verteilt.", "e.g. 500 g potatoes": "z. B. 500 g Kartoffeln", "Remove ingredient": "Zutat entfernen", "＋ Ingredient": "＋ Zutat", "Method": "Zubereitung", "Each step on its own line – press Enter for the next step.": "Jeder Schritt in eine eigene Zeile – mit Enter kommt der nächste Schritt."});
Object.assign(FOOODIE_DE, {"Earlier period": "Früherer Zeitraum", "Earlier": "Früher", "Later period": "Späterer Zeitraum", "Later": "Später", "Paste a recipe link": "Link zum Rezept einfügen", "Separate several links with spaces, or use ▾ for one per line": "Mehrere Links mit Leerzeichen trennen oder mit ▾ untereinander"});
Object.assign(FOOODIE_DE, {"No cooking on this day – nothing to buy.": "Heute wird nicht gekocht – nichts einzukaufen.", "No cooking on this day": "Kein Kochen an diesem Tag", "Activities": "Aktivitäten", "Days without cooking, e.g. leftovers or eating out. The AI plans them as often as set here – only on the chosen days and never two in a row. You can always add one yourself via “Suggest something else”.": "Tage ohne Kochen, z. B. Reste oder Essen gehen. Die KI plant sie so oft ein wie hier eingestellt – nur an den gewählten Tagen und nie zwei direkt hintereinander. Selbst eintragen geht immer über „Etwas anderes vorschlagen“.", "Could not load activities.": "Aktivitäten nicht abrufbar.", "Save activities": "Aktivitäten speichern", "Activities saved": "Aktivitäten gespeichert", "Changed by someone else meanwhile – shown again.": "Inzwischen von jemand anderem geändert – neu angezeigt.", "Icon": "Symbol", "e.g. Order pizza": "z. B. Pizza bestellen", "Name": "Name", "Remove?": "Entfernen?", "Remove activity – days already planned stay": "Aktivität entfernen – schon geplante Tage bleiben", "How often the AI suggests it": "Wie oft die KI sie vorschlägt", "AI plans:": "KI plant:", "on": "an", "No activities – the AI plans dishes only.": "Keine Aktivitäten – die KI plant nur Gerichte.", "＋ Activity": "＋ Aktivität", "Mon": "Mo", "Tue": "Di", "Wed": "Mi", "Thu": "Do", "Fri": "Fr", "Sat": "Sa", "Sun": "So"});
Object.assign(FOOODIE_DE, {"✨ AI image": "✨ KI-Bild", "✨ New AI image": "✨ Neues KI-Bild", "Wish for the new picture (optional), e.g. “with more noodles”": "Wunsch für das neue Bild (freiwillig), z. B. „mit mehr Nudeln“", "New picture": "Neues Bild", "Use this picture": "Dieses Bild nehmen", "Keep the old one": "Altes behalten", "The new picture is ready – use it or keep the old one": "Das neue Bild ist fertig – nimm es oder behalte das alte", "🗑 Delete picture": "🗑 Bild löschen", "Picture deleted": "Bild gelöscht", "✨ Painting image …": "✨ Bild wird gemalt …", "AI image saved": "KI-Bild gespeichert", "AI image saved (free service Pollinations)": "KI-Bild gespeichert (kostenloser Dienst Pollinations)", "The AI paints a matching photo of the dish (takes 10 seconds to 2 minutes)": "Die KI malt ein passendes Foto zum Gericht (dauert 10 Sekunden bis 2 Minuten)"});
Object.assign(FOOODIE_DE, {"Automatic": "Automatisch", "Free (Pollinations)": "Kostenlos (Pollinations)", "Off": "Aus"});
Object.assign(FOOODIE_DE, {"– no shopping list –": "– keine Einkaufsliste –", "– no to-do list in Home Assistant yet –": "– noch keine To-do-Liste in Home Assistant –", "Saving …": "Speichere …", "✓ Saved – applies immediately": "✓ Gespeichert – gilt sofort", "✓ Applied (not saved permanently)": "✓ Übernommen (nicht dauerhaft gespeichert)", "Names as shown in Home Assistant. Only Home Assistant administrators can open these settings.": "Namen wie in Home Assistant. Diese Einstellungen können nur Administratoren von Home Assistant öffnen.", "nobody": "niemand", "everything there": "alles da", "nothing": "nichts", " · last backup: {0}": " · letzte Sicherung: {0}", "🧭 Run the setup again": "🧭 Einrichtung nochmal starten", "Bookmarklet “To Fooodie”": "Lesezeichen „Zu Fooodie“", "How do I set it up?": "Wie richte ich es ein?", "Translation": "Übersetzung", "{0}: {1} of {2} texts translated": "{0}: {1} von {2} Texten übersetzt", "{0} of {1} texts translated": "{0} von {1} Texten übersetzt", "✨ Translate missing texts": "✨ Fehlende Texte übersetzen", "✨ Translate Fooodie into {0}": "✨ Fooodie auf {0} übersetzen", "✏️ Edit translation": "✏️ Übersetzung bearbeiten", "Language code, e.g. fr": "Sprachcode, z. B. fr", "✨ Translate": "✨ Übersetzen", "Please enter a two-letter language code, e.g. fr, es, it, nl.": "Bitte einen zweibuchstabigen Sprachcode eingeben, z. B. fr, es, it, nl.", "Another language:": "Weitere Sprache:", "Edit translation": "Übersetzung bearbeiten", "change any text and save. Your changes stay even when the AI translates again. Keep placeholders in curly braces or with % unchanged.": "Texte ändern und speichern. Deine Änderungen bleiben, auch wenn die KI neu übersetzt. Platzhalter in geschweiften Klammern oder mit % unverändert lassen.", "Search …": "Suchen …", "Only untranslated": "Nur Unübersetztes", "Translation saved": "Übersetzung gespeichert", "… {0} more – narrow it down with the search.": "… {0} weitere – mit der Suche eingrenzen.", "Welcome to Fooodie": "Willkommen bei Fooodie", "👥 People": "👥 Personen", "Fooodie plans meals together: everyone votes, the AI suggests, the shopping list fills itself. A few questions and you're ready – everything can be changed later in ⚙ Settings.": "Fooodie plant das Essen gemeinsam: alle stimmen ab, die KI macht Vorschläge, die Einkaufsliste füllt sich von selbst. Ein paar Fragen, dann geht's los – alles lässt sich später unter ⚙ Einstellungen ändern.", "Who plans and votes?": "Wer plant und stimmt ab?", "May fix dishes without a vote and clear days": "Darf Gerichte ohne Abstimmung festlegen und Tage leeren", "📌 decides": "📌 entscheidet", "No people found in Home Assistant.": "Keine Personen in Home Assistant gefunden.", "“📌 decides” may fix dishes without a vote and clear days. Settings stay with the Home Assistant administrators.": "„📌 entscheidet“ darf Gerichte ohne Abstimmung festlegen und Tage leeren. Die Einstellungen bleiben bei den Administratoren von Home Assistant.", "✨ AI": "✨ KI", "The AI reads recipes from text and photos, plans varied weeks, sorts the shopping list and can translate Fooodie. Pick one – an AI already set up in Home Assistant is easiest (Fooodie never sees its key).": "Die KI liest Rezepte aus Text und Fotos, plant abwechslungsreiche Wochen, sortiert die Einkaufsliste und kann Fooodie übersetzen. Wähle eine – am einfachsten eine, die schon in Home Assistant eingerichtet ist (Fooodie sieht ihren Schlüssel nie).", "Test the AI": "KI testen", "Asking the AI …": "Frage die KI …", "✓ The AI answers ({0}).": "✓ Die KI antwortet ({0}).", "✗ No answer: {0}": "✗ Keine Antwort: {0}", "no AI set up": "keine KI eingerichtet", "Without AI Fooodie still works – recipes from sites with recipe data, written by hand, planning and voting.": "Ohne KI geht Fooodie trotzdem – Rezepte von Seiten mit Rezeptdaten, selbst geschrieben, planen und abstimmen.", "🛒 Shopping list": "🛒 Einkaufsliste", "Fooodie puts the ingredients of the planned dishes on a to-do list in Home Assistant – the built-in shopping list, Bring!, Todoist … Ingredients are added up and sorted by shop section.": "Fooodie setzt die Zutaten der geplanten Gerichte auf eine To-do-Liste in Home Assistant – die eingebaute Einkaufsliste, Bring!, Todoist … Gleiche Zutaten werden zusammengerechnet und nach Abteilungen sortiert.", "📥 Recipes": "📥 Rezepte", "Bring your recipes along: from Mealie in one go, or later with ＋ Recipe (link, text, photo, PDF or written yourself).": "Bring deine Rezepte mit: aus Mealie in einem Rutsch oder später mit ＋ Rezept (Link, Text, Foto, PDF oder selbst geschrieben).", "💾 Storage": "💾 Speicher", "Recipe pictures need space. If Home Assistant runs on a small disk, Fooodie can move them to a network storage (NAS). Add one in Home Assistant under Settings → System → Storage → “Add network storage” (usage “Share”), then pick it here.": "Rezeptbilder brauchen Platz. Läuft Home Assistant auf einer kleinen Platte, kann Fooodie sie auf einen Netzwerkspeicher (NAS) auslagern. Den legst du in Home Assistant unter Einstellungen → System → Speicher → „Netzwerkspeicher hinzufügen“ an (Verwendung „Share“) und wählst ihn hier aus.", "🌍 Language": "🌍 Sprache", "✅ Done": "✅ Fertig", "Fooodie is ready. Next: add a few recipes with ＋ Recipe, then let the ✨ AI plan the week or suggest dishes yourself. Everything set here can be changed in ⚙ Settings.": "Fooodie ist bereit. Als Nächstes ein paar Rezepte mit ＋ Rezept hinzufügen, dann die ✨ KI die Woche planen lassen oder selbst Gerichte vorschlagen. Alles hier Eingestellte lässt sich unter ⚙ Einstellungen ändern.", "← Back": "← Zurück", "Skip": "Überspringen", "Next →": "Weiter →", "Start with Fooodie": "Mit Fooodie loslegen", "Fooodie is set up – have fun!": "Fooodie ist eingerichtet – viel Spaß!", "Some sites block automatic downloads: open the recipe in your own browser, copy it with the bookmarklet (⚙ Settings → Planning) and paste it below.": "Manche Seiten sperren automatische Abrufe: Rezept im eigenen Browser öffnen, mit dem Lesezeichen kopieren (⚙ Einstellungen → Planen) und unten einfügen.", "With “–” at the top of the window the import keeps running in the background. For sites that block imports there is a bookmarklet under ⚙ Settings → Planning.": "Mit „–“ oben im Fenster läuft der Import im Hintergrund weiter. Für Seiten, die Importe sperren, gibt es unter ⚙ Einstellungen → Planen ein Lesezeichen.", "recipe": "Rezept", "No recipes yet": "Noch keine Rezepte", "Add your first recipes: paste a link, a recipe text or a photo – or write one yourself.": "Füge die ersten Rezepte hinzu: Link, Rezepttext oder Foto einfügen – oder selbst schreiben.", "Google": "Google"});
Object.assign(FOOODIE_DE, {"Found in Home Assistant: {0} – pick one to use it.": "In Home Assistant gefunden: {0} – zum Benutzen eine auswählen.", "AI provider": "KI-Anbieter", "Own server": "Eigener Server", "OpenAI-compatible": "OpenAI-kompatibel", "Ask earlier": "Früher fragen", "Ask later": "Später fragen", "Remove provider": "Anbieter entfernen", "Address, e.g. ": "Adresse, z. B. ", "Model, e.g. ": "Modell, z. B. ", "Model name": "Modellname", "API key": "API-Schlüssel", "API key (if needed)": "API-Schlüssel (falls nötig)", "No own providers – Fooodie uses the AI from Home Assistant above.": "Keine eigenen Anbieter – Fooodie nutzt die KI aus Home Assistant oben.", "＋ Add provider": "＋ Anbieter hinzufügen", "Ollama": "Ollama", "Google Gemini": "Google Gemini", "Anthropic Claude": "Anthropic Claude", "OpenAI": "OpenAI", "OpenAI-compatible (OpenRouter, LM Studio, LocalAI …)": "OpenAI-kompatibel (OpenRouter, LM Studio, LocalAI …)"});
Object.assign(FOOODIE_DE, {"Close": "Schließen", "Minimize": "Minimieren", "Help": "Hilfe", "{0} plans and votes": "{0} plant und stimmt ab"});
Object.assign(FOOODIE_DE, {"Less": "Weniger", "More": "Mehr", "Earlier": "Früher", "– none –": "– keine –", "Other entity (type in) …": "Andere Entität (eintippen) …", "Loading …": "Wird geladen …"});
Object.assign(FOOODIE_DE, {"New in Fooodie {0}": "Neu in Fooodie {0}", "📰 What's new": "📰 Was ist neu", "Nothing to show.": "Nichts anzuzeigen.", "Got it": "Alles klar"});
Object.assign(FOOODIE_DE, {"Welcome to Fooodie": "Willkommen bei Fooodie", "Do you have food allergies or intolerances? Fooodie then never plans dishes with them and highlights them for you in recipes. Only you see this list; it is stored encrypted.": "Hast du Lebensmittel-Allergien oder Unverträglichkeiten? Dann plant Fooodie nie Gerichte damit und markiert sie dir in Rezepten. Nur du siehst diese Liste, sie wird verschlüsselt gespeichert.", "Common allergies – tap to add:": "Häufige Allergien – antippen zum Hinzufügen:", "Other allergy, e.g. kiwi": "Andere Allergie, z. B. Kiwi", "Your allergies:": "Deine Allergien:", "You can change this any time in the menu under “🥜 My allergies & preferences” – also what you don't like.": "Du kannst das jederzeit im Menü unter „🥜 Meine Allergien & Vorlieben“ ändern – auch, was du nicht magst.", "✓ Done": "✓ Fertig", "I have no allergies": "Ich habe keine Allergien", "nuts": "Nüsse", "peanuts": "Erdnüsse", "gluten": "Gluten", "milk": "Milch", "eggs": "Eier", "fish": "Fisch", "shellfish": "Schalentiere", "soy": "Soja", "celery": "Sellerie", "mustard": "Senf", "sesame": "Sesam"});
Object.assign(FOOODIE_DE, {"🔄 Translate everything again": "🔄 Alles neu übersetzen", "Translate all texts again with the AI? Texts you changed by hand stay as they are.": "Alle Texte mit der KI neu übersetzen? Von Hand geänderte Texte bleiben, wie sie sind."});
Object.assign(FOOODIE_DE, {"last cooked {0}": "zuletzt {0}"});
Object.assign(FOOODIE_DE, {"Design": "Design", "Use the Home Assistant theme": "HA-Theme übernehmen", "Fooodie's own": "Fooodie-eigenes"});
Object.assign(FOOODIE_DE, {"Fooodie is not in the sidebar.": "Fooodie ist nicht in der Seitenleiste.", "No access to Fooodie – please ask an admin.": "Kein Zugriff auf Fooodie – bitte einen Admin fragen.", "without {0}": "ohne {0}"});
Object.assign(FOOODIE_DE, {"Feedback": "Rückmeldung", "🐞 Report a bug": "🐞 Fehler melden", "💡 Suggest an idea": "💡 Idee vorschlagen", "Please add logs yourself and remove personal data first.": "Logs bitte selbst einfügen und persönliche Daten vorher entfernen.", "Opens a form on GitHub in a new tab. Only the Fooodie and Home Assistant version, the language and the browser are filled in.": "Öffnet ein Formular auf GitHub in einem neuen Tab. Vorausgefüllt werden nur die Version von Fooodie und Home Assistant, die Sprache und der Browser."});
Object.assign(FOOODIE_DE, {"Language": "Sprache", "On": "An", "✓ Built in, nothing to do:": "✓ Eingebaut, nichts zu tun:", "Advanced: correct a built-in language": "Für Fortgeschrittene: eingebaute Sprache korrigieren"});
Object.assign(FOOODIE_DE, {"🌐 Translate into my language": "🌐 In meine Sprache übersetzen", "The AI translates title, ingredients and steps into {0}. Check it, then save.": "Die KI übersetzt Titel, Zutaten und Schritte (Sprache: {0}). Prüfe es, dann speichern.", "Translating … (takes about 10–60 seconds)": "Übersetze … (dauert etwa 10–60 Sekunden)", "Translated – please check, then save.": "Übersetzt – bitte prüfen, dann speichern.", "This recipe looks like it is in {0}.": "Das Rezept ist anscheinend auf {0}."});
Object.assign(FOOODIE_DE, {"Check: everything fits": "Prüfung: alles passt", "Check: {0} hints": "Prüfung: {0} Hinweise", "Only with hints": "Nur mit Hinweis", "✨ Retranslate flagged texts ({0})": "✨ Texte mit Hinweis neu übersetzen ({0})", "Texts you changed by hand or that come with Fooodie are not translated again – correct them here.": "Von Hand geänderte und mitgelieferte Texte werden nicht neu übersetzt – korrigiere sie hier.", "empty": "leer", "placeholders differ": "Platzhalter fehlen oder sind anders", "HTML differs": "HTML anders als im Original", "wrong script": "falsche Schrift", "not translated": "nicht übersetzt", "formal address": "förmliche Anrede", "emoji missing": "Emoji fehlt", "line breaks differ": "Zeilenumbrüche anders", "much longer than the original": "viel länger als das Original"});
Object.assign(FOOODIE_DE, {"Open Einkaufsliste in HACS ↗": "Einkaufsliste in HACS öffnen ↗"});
Object.assign(FOOODIE_DE, {"🖨 Printer": "🖨 Drucker", "Fooodie prints recipes and the shopping list itself on a network printer (AirPrint/IPP, in colour and on both sides if it can). Search the home network or type the printer's IP address.": "Fooodie druckt Rezepte und die Einkaufsliste selbst auf einem Netzwerkdrucker (AirPrint/IPP, in Farbe und beidseitig, wenn er es kann). Lass das Heimnetz durchsuchen oder gib die IP-Adresse des Druckers ein.", "IP address, e.g. 192.168.1.20": "IP-Adresse, z. B. 192.168.1.20", "🔎 Find printer": "🔎 Drucker suchen", "Searching the home network …": "Suche im Heimnetz …", "Tap your printer:": "Tippe auf deinen Drucker:", "No printer found – type its IP address.": "Kein Drucker gefunden – gib seine IP-Adresse ein.", "Printer": "Drucker", "✓ {0} chosen.": "✓ {0} gewählt.", "Print a test page": "Testseite drucken", "✓ Sent – is the page coming out?": "✓ Gesendet – kommt die Seite heraus?"});
Object.assign(FOOODIE_DE, {"Making the PDF …": "PDF wird erstellt …", "✓ PDF saved": "✓ PDF gespeichert", "✓ Printed on {0}": "✓ Gedruckt auf {0}", "✓ Printed": "✓ Gedruckt", "Printing failed": "Drucken fehlgeschlagen", "Which printer?": "Welcher Drucker?", "Fooodie found several printers in the home network. The one you pick is kept for next time.": "Fooodie hat mehrere Drucker im Heimnetz gefunden. Der gewählte wird fürs nächste Mal gemerkt.", "No printer found": "Kein Drucker gefunden", "Fooodie found no printer in the home network. Is it switched on and in the same network? You can also type its IP address in the settings.": "Fooodie hat keinen Drucker im Heimnetz gefunden. Ist er eingeschaltet und im selben Netz? Du kannst seine IP-Adresse auch in den Einstellungen eintragen.", "🖨 Printer settings": "🖨 Druckereinstellungen", "A Home Assistant administrator can set the printer in ⚙ Settings → Shopping → More settings.": "Ein Home-Assistant-Administrator kann den Drucker unter ⚙ Einstellungen → Einkauf → Weitere Einstellungen eintragen.", "📄 Save as PDF": "📄 Als PDF speichern"});
Object.assign(FOOODIE_DE, {"low": "knapp", "min. {0}": "mind. {0}", "One package used up": "Eine Packung verbraucht"});
Object.assign(FOOODIE_DE, {"Alphabetical": "Alphabetisch", "Rarely": "Selten", "Often": "Oft", "Newest first": "Neueste zuerst", "Suggest “{0}” for the plan": "„{0}“ für den Plan vorschlagen", "⚠︎ 1 hint": "⚠︎ 1 Hinweis", "⚠︎ {0} hints": "⚠︎ {0} Hinweise", "Family": "Familie", "System": "System"});
let FOOODIE_LANGUAGE = "en";
function fooodieLanguage(h, has) {
  // 1. what this person picked with the EN/DE button (remembered per person), 2. app option, 3. HA user language
  // has(code): is that translation there – by default loaded; _trLoad asks with "can be loaded" to fetch only that one
  has = has || ((c) => !!(window.__fooodieTr || {})[c]);
  let own = window.__fooodieRemembered && window.__fooodieRemembered.language;
  if (!own) { try { own = JSON.parse(localStorage.getItem("fooodie_language") || "null"); } catch (e) { /* none */ } }
  if (own === "de" || own === "en" || (own && has(own))) return own;
  const fixed = window.FOOODIE_LANGUAGE;
  if (fixed === "de" || fixed === "en" || (fixed && has(fixed))) return fixed;
  const l = fooodieHaLanguage(h);
  if (l === "de") return "de";
  return has(l) ? l : "en";
}
function fooodieHaLanguage(h) {
  let l = (h && ((h.locale && h.locale.language) || h.language)) || "";
  if (!l) { try { l = window.parent.document.documentElement.lang || ""; } catch (e) { /* other origin */ } }
  if (!l) l = navigator.language || "en";
  return String(l).toLowerCase().slice(0, 2);
}
// step 2 of the shopping list: something to confirm – things for the list now, or fresh things held back for later
// (“fresh shortly before”: a far meal may hold only those – they are saved when the list is confirmed)
function fooodieToConfirm(v) { return !!((v.items || []).length || (v.held || []).length); }
function fooodieLocale() { return FOOODIE_LANGUAGE === "de" ? "de-DE" : FOOODIE_LANGUAGE === "en" ? "en-GB" : FOOODIE_LANGUAGE; }
// “Report a bug” / “Suggest an idea”: the GitHub issue form, pre-filled with exactly four values (Fooodie version,
// HA version, UI language, browser/OS) – never names, recipes, host names, addresses, tokens or logs
const FOOODIE_ISSUES = "https://github.com/bannanenbaer/fooodie/issues/new";
function fooodieIssueUrl(kind, info) {
  const clean = (v, n) => String(v || "").replace(/[^0-9A-Za-z .+-]/g, "").trim().slice(0, n);
  const p = new URLSearchParams({ template: kind === "idea" ? "feature_request.yml" : "bug_report.yml",
    version: clean(info.version, 24), ha_version: clean(info.ha_version, 24), language: clean(info.language, 8), browser: clean(info.browser, 40) });
  return FOOODIE_ISSUES + "?" + p.toString();
}
// browser and system in two words from a fixed list (“Firefox on Windows”) – the user agent itself never leaves the app
function fooodieBrowser(ua) {
  ua = String(ua || "");
  const app = /Home ?Assistant\//.test(ua) ? "HA app" : /Edg\//.test(ua) ? "Edge" : /OPR\//.test(ua) ? "Opera" : /Firefox\/|FxiOS/.test(ua) ? "Firefox"
    : /Chrome\/|CriOS/.test(ua) ? "Chrome" : /Safari\//.test(ua) ? "Safari" : "Other browser";
  const os = /Android/.test(ua) ? "Android" : /iPad/.test(ua) ? "iPadOS" : /iPhone|iPod/.test(ua) ? "iOS" : /Windows/.test(ua) ? "Windows"
    : /Mac OS X|Macintosh/.test(ua) ? "macOS" : /CrOS/.test(ua) ? "ChromeOS" : /Linux/.test(ua) ? "Linux" : "";
  return os ? app + " on " + os : app;
}
function fooodieLanguageName(c) { try { return new Intl.DisplayNames([fooodieLocale()], { type: "language" }).of(c) || c; } catch (e) { return c; } }
// Roughly detect the language a recipe is written in (counting common words) – only for the translation hint
const FOOODIE_LANGUAGE_WORDS = {
  en: "the and with until into add stir minutes then heat over cook",
  de: "und die der das mit bis dann minuten zugeben etwas den im",
  es: "y el los las con hasta añadir minutos del una al se",
  fr: "et le les avec jusqu dans ajouter des une du au puis",
  nl: "en het met tot een toevoegen van op ze dan voeg minuten",
  it: "e il con fino aggiungere minuti gli della nel una poi le",
};
function fooodieRecipeLanguage(r) {
  const words = [r.title, ...(r.ingredients || []), ...(r.steps || [])].join(" ").toLowerCase().match(/[\p{L}]+/gu) || [];
  const points = Object.entries(FOOODIE_LANGUAGE_WORDS).map(([c, w]) => { const s = new Set(w.split(" ")); return [c, words.filter((x) => s.has(x)).length]; })
    .sort((a, b) => b[1] - a[1]);
  return points[0][1] >= 5 && points[0][1] >= 2 * points[1][1] ? points[0][0] : "";
}
// the sidebar address of Fooodie: the integration's panel, else the app's (its own address since Home Assistant 2026.2:
// panel “app” with config.addon, before “custom” with config.ingress); null when neither is there
function fooodiePanelPath(panels, integration = false) {
  const slugOf = (x) => String((x && x.config && (x.config.addon || x.config.ingress)) || "");
  const hit = Object.entries(panels).find(([, x]) => x && ["app", "custom"].includes(x.component_name) && /(?:^|_)(?:fooodie|familie_essen)$/.test(slugOf(x)));
  const app = hit ? "/" + (hit[1].url_path || hit[0]) : null;
  // a card talks to the integration or to the app: its own panel first (both installed while moving over)
  return integration ? (panels.fooodie ? "/fooodie" : app) : (app || (panels.fooodie ? "/fooodie" : null));
}
function T(s, ...values) {
  let key = s;
  if (Array.isArray(s)) key = s.reduce((a, x, i) => a + (i ? "{" + (i - 1) + "}" : "") + x, "");
  let text = key;
  if (FOOODIE_LANGUAGE === "de") { if (Object.prototype.hasOwnProperty.call(FOOODIE_DE, key)) text = FOOODIE_DE[key]; }
  else if (FOOODIE_LANGUAGE !== "en") { const u = (window.__fooodieTr || {})[FOOODIE_LANGUAGE]; if (u && u[key]) text = u[key]; }
  return values.length ? text.replace(/\{(\d+)\}/g, (m, i) => (values[+i] !== undefined ? values[+i] : m)) : text;
}

// translated when it is used, not when the script loads (the language is known only later – Gemini 4.3)
// The code itself is never translated: only the two messages, as strings of their own. The browser decodes %xx in a
// javascript: address before it runs it, so a percent sign in a message is written as %25.
const fooodieBookmark = () => {
  const say = (text) => JSON.stringify(text).replace(/%/g, "%25");
  return 'javascript:(()=>{const f=o=>{if(!o||typeof o!==\'object\')return null;if(Array.isArray(o)){for(const x of o){const r=f(x);if(r)return r}return null}const t=o[\'@type\'];if(t===\'Recipe\'||(Array.isArray(t)&&t.includes(\'Recipe\')))return o;return f(o[\'@graph\'])||f(o.mainEntity)};let r=null;for(const s of document.querySelectorAll(\'script[type="application/ld+json"]\')){try{r=f(JSON.parse(s.textContent));if(r)break}catch(e){}}const txt=r?JSON.stringify(Object.assign({},r,{url:location.href,image:(x=>typeof x===\'string\'?x:Array.isArray(x)?(typeof x[0]===\'string\'?x[0]:x[0]&&(x[0].url||x[0].contentUrl)):x&&(x.url||x.contentUrl))(r.image)||(document.querySelector(\'meta[property="og:image"]\')||{}).content})):location.href+\'\\n\\n\'+document.body.innerText.slice(0,20000);const ok=()=>alert(r?' + say(T("Recipe copied ✓\nIn Fooodie: ＋ Recipe → paste into “Paste recipe text” (Ctrl+V or long-press)."))
    + ':' + say(T("No recipe data found – page text copied.\nPaste it in Fooodie under “Paste recipe text”."))
    + ');const alt=()=>{const a=document.createElement(\'textarea\');a.value=txt;document.body.appendChild(a);a.select();document.execCommand(\'copy\');a.remove();ok()};navigator.clipboard?navigator.clipboard.writeText(txt).then(ok,alt):alt()})()';
};
// 30 s of a black picture (16×16) and a silent sound track, see _awakeOn
// ffmpeg -f lavfi -i color=black:s=16x16:r=1:d=30 -f lavfi -i anullsrc=r=8000:cl=mono -t 30 -c:v libx264
//   -profile:v baseline -pix_fmt yuv420p -g 30 -c:a aac -b:a 8k -map_metadata -1 -movflags +faststart
const AWAKE_VIDEO = "data:video/mp4;base64," + [
  "AAAAIGZ0eXBpc29tAAACAGlzb21pc28yYXZjMW1wNDEAAAZXbW9vdgAAAGxtdmhkAAAAAAAAAAAAAAAAAAAfQAADqYAAAQAAAQAAAAAAAAAAAAAA",
  "AAEAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAwAAAvl0cmFrAAAAXHRraGQAAAAD",
  "AAAAAAAAAAAAAAABAAAAAAADqYAAAAAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAABAAAAAABAAAAAQAAAAAAAk",
  "ZWR0cwAAABxlbHN0AAAAAAAAAAEAA6mAAAAAAAABAAAAAAJxbWRpYQAAACBtZGhkAAAAAAAAAAAAAAAAAABAAAAHgABVxAAAAAAALWhkbHIAAAAA",
  "AAAAAHZpZGUAAAAAAAAAAAAAAABWaWRlb0hhbmRsZXIAAAACHG1pbmYAAAAUdm1oZAAAAAEAAAAAAAAAAAAAACRkaW5mAAAAHGRyZWYAAAAAAAAA",
  "AQAAAAx1cmwgAAAAAQAAAdxzdGJsAAAAuHN0c2QAAAAAAAAAAQAAAKhhdmMxAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAAABAAEABIAAAASAAAAAAA",
  "AAABDExhdmMgbGlieDI2NAAAAAAAAAAAAAAAAAAAAAAAAAAAGP//AAAALmF2Y0MBQsAK/+EAFmdCwArZHsBEAAADAAQAAAMACDxImSABAAVoy4PL",
  "IAAAABBwYXNwAAAAAQAAAAEAAAAUYnRydAAAAAAAAADyAAAAAAAAABhzdHRzAAAAAAAAAAEAAAAeAABAAAAAABRzdHNzAAAAAAAAAAEAAAABAAAA",
  "KHN0c2MAAAAAAAAAAgAAAAEAAAAUAAAAAQAAAAIAAAABAAAAAQAAAIxzdHN6AAAAAAAAAAAAAAAeAAAChQAAAAoAAAAKAAAACQAAAAkAAAAJAAAA",
  "CQAAAAkAAAAJAAAACQAAAAkAAAAJAAAACQAAAAkAAAAJAAAACQAAAAkAAAAJAAAACQAAAAkAAAAJAAAACQAAAAkAAAAJAAAACQAAAAkAAAAJAAAA",
  "CQAAAAkAAAAJAAAAPHN0Y28AAAAAAAAACwAACPsAAAwxAAAMWgAADH8AAAyoAAAM0QAADPoAAA0jAAANSAAADXEAAA2aAAACrXRyYWsAAABcdGto",
  "ZAAAAAMAAAAAAAAAAAAAAAIAAAAAAAOpgAAAAAAAAAAAAAAAAQEAAAAAAQAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAA",
  "AAAAACRlZHRzAAAAHGVsc3QAAAAAAAAAAQADqYAAAAQAAAEAAAAAAiVtZGlhAAAAIG1kaGQAAAAAAAAAAAAAAAAAAB9AAAOtgFXEAAAAAAAtaGRs",
  "cgAAAAAAAAAAc291bgAAAAAAAAAAAAAAAFNvdW5kSGFuZGxlcgAAAAHQbWluZgAAABBzbWhkAAAAAAAAAAAAAAAkZGluZgAAABxkcmVmAAAAAAAA",
  "AAEAAAAMdXJsIAAAAAEAAAGUc3RibAAAAH5zdHNkAAAAAAAAAAEAAABubXA0YQAAAAAAAAABAAAAAAAAAAAAAQAQAAAAAB9AAAAAAAA2ZXNkcwAA",
  "AAADgICAJQACAASAgIAXQBUAAAAAAB9AAAAA+gWAgIAFFYhW5QAGgICAAQIAAAAUYnRydAAAAAAAAB9AAAAA+gAAACBzdHRzAAAAAAAAAAIAAADr",
  "AAAEAAAAAAEAAAGAAAAAZHN0c2MAAAAAAAAABwAAAAEAAACdAAAAAQAAAAIAAAABAAAAAQAAAAMAAAAIAAAAAQAAAAQAAAAHAAAAAQAAAAUAAAAI",
  "AAAAAQAAAAkAAAAHAAAAAQAAAAoAAAAIAAAAAQAAABRzdHN6AAAAAAAAAAQAAADsAAAAQHN0Y28AAAAAAAAADAAABocAAAwtAAAMOgAADGMAAAyI",
  "AAAMsQAADNoAAA0DAAANLAAADVEAAA16AAANowAAABpzZ3BkAQAAAHJvbGwAAAACAAAAAf//AAAAHHNiZ3AAAAAAcm9sbAAAAAEAAADsAAAAAQAA",
  "AD11ZHRhAAAANW1ldGEAAAAAAAAAIWhkbHIAAAAAAAAAAG1kaXJhcHBsAAAAAAAAAAAAAAAACGlsc3QAAAAIZnJlZQAAB0RtZGF0ARggBwEYIAcB",
  "GCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcB",
  "GCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcB",
  "GCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcB",
  "GCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcB",
  "GCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcB",
  "GCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcB",
  "GCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcB",
  "GCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwAAAm8GBf//a9xF6b3m2Ui3lizYINkj7u94MjY0IC0gY29yZSAxNjUgcjMyMjMgMDQ4MGNi",
  "MCAtIEguMjY0L01QRUctNCBBVkMgY29kZWMgLSBDb3B5bGVmdCAyMDAzLTIwMjUgLSBodHRwOi8vd3d3LnZpZGVvbGFuLm9yZy94MjY0Lmh0bWwg",
  "LSBvcHRpb25zOiBjYWJhYz0wIHJlZj0zIGRlYmxvY2s9MTowOjAgYW5hbHlzZT0weDE6MHgxMTEgbWU9aGV4IHN1Ym1lPTcgcHN5PTEgcHN5X3Jk",
  "PTEuMDA6MC4wMCBtaXhlZF9yZWY9MSBtZV9yYW5nZT0xNiBjaHJvbWFfbWU9MSB0cmVsbGlzPTEgOHg4ZGN0PTAgY3FtPTAgZGVhZHpvbmU9MjEs",
  "MTEgZmFzdF9wc2tpcD0xIGNocm9tYV9xcF9vZmZzZXQ9LTIgdGhyZWFkcz0xIGxvb2thaGVhZF90aHJlYWRzPTEgc2xpY2VkX3RocmVhZHM9MCBu",
  "cj0wIGRlY2ltYXRlPTEgaW50ZXJsYWNlZD0wIGJsdXJheV9jb21wYXQ9MCBjb25zdHJhaW5lZF9pbnRyYT0wIGJmcmFtZXM9MCB3ZWlnaHRwPTAg",
  "a2V5aW50PTMwIGtleWludF9taW49MSBzY2VuZWN1dD00MCBpbnRyYV9yZWZyZXNoPTAgcmNfbG9va2FoZWFkPTMwIHJjPWNyZiBtYnRyZWU9MSBj",
  "cmY9MjMuMCBxY29tcD0wLjYwIHFwbWluPTAgcXBtYXg9NjkgcXBzdGVwPTQgaXBfcmF0aW89MS40MCBhcT0xOjEuMDAAgAAAAA5liIQF////D0UA",
  "AVefgAAAAAZBmjgL+oAAAAAGQZpUAv6gAAAABUGaYBf1AAAABUGagBf1AAAABUGaoBf1AAAABUGawBf1AAAABUGa4Bf1AAAABUGbABf1AAAABUGb",
  "IBf1AAAABUGbQBf1AAAABUGbYBf1AAAABUGbgBf1AAAABUGboBf1AAAABUGbwBf1AAAABUGb4Bf1AAAABUGaABf1AAAABUGaIBf1AAAABUGaQBf1",
  "AAAABUGaYBf1ARggBwAAAAVBmoAX9QEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHAAAABUGaoBf1ARggBwEYIAcBGCAHARggBwEYIAcB",
  "GCAHARggBwAAAAVBmsAX9QEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHAAAABUGa4Bf1ARggBwEYIAcBGCAHARggBwEYIAcBGCAHARgg",
  "BwEYIAcAAAAFQZsAF/UBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwAAAAVBmyAX9QEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcB",
  "GCAHAAAABUGbQBf1ARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwAAAAVBm2AX9QEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHAAAA",
  "BUGbgBb1ARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcAAAAFQZugFfUBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBw==",
].join("");

// Card configuration and device settings written by Fooodie 0.7.0 used German names – take them over.
const LEGACY_CONFIG = { groesse: "size", tage: "days", basis: "base", direkt: "direct" };
const LEGACY_SIZES = { kalender: "calendar", kompakt: "compact", woche: "week", gross: "large" };
function legacyCardConfig(c) {
  const res = {};
  for (const [k, v] of Object.entries(c || {})) res[LEGACY_CONFIG[k] || k] = v;
  if (LEGACY_SIZES[res.size]) res.size = LEGACY_SIZES[res.size];
  return res;
}
// the view remembered on the server or in this browser: older cards stored German names, anything unknown is the week
const VIEWS = { week: "week", recipes: "recipes", pantry: "pantry", woche: "week", rezepte: "recipes", vorrat: "pantry" };
const viewName = (v) => (Object.prototype.hasOwnProperty.call(VIEWS, v) ? VIEWS[v] : "week");
(function legacyStorage() {
  const names = { sprache: "language", tage: "days", ansicht: "view", sortierung: "sorting", kochbilder: "cook_images",
    kochquer: "cook_landscape", portionen: "servings", filter_rezepte: "filter_recipes" };
  const values = { view: { woche: "week", rezepte: "recipes", vorrat: "pantry" }, sorting: { lange: "long", oft: "often", neu: "new" } };
  try {
    for (const [old, name] of Object.entries(names)) {
      const v = localStorage.getItem("essen_" + old);
      if (v === null || localStorage.getItem("fooodie_" + name) !== null) continue;
      let x = v;
      try { const j = JSON.parse(v); if (values[name] && values[name][j]) x = JSON.stringify(values[name][j]); } catch (e) { /* plain text */ }
      localStorage.setItem("fooodie_" + name, x);
    }
  } catch (e) { /* no storage (private mode) */ }
})();

// the Ingress session of this page, shared by every Fooodie card on it (see _ingressBase)
// a websocket call that Home Assistant leaves unanswered must not hold the card for ever: rejected after ms
function _withDeadline(promise, ms = 15000) {
  let timer;
  const over = new Promise((_, no) => { timer = setTimeout(() => no(new Error(T("no response"))), ms); });
  return Promise.race([promise, over]).finally(() => clearTimeout(timer));
}
function _ingressState() {
  return window.__fooodieIngress = window.__fooodieIngress || { base: null, session: null, checked: 0, failed: 0, pending: null };
}

// when a source refused this person (401/403): kept in localStorage for other tabs, and on the page as well, so that
// a load begun before the refusal is still discarded where localStorage is refused (private window, full, blocked).
// Each stamp on its own: one after now (the device clock was set back since) would refuse every load from now on –
// it no longer counts, the other one still does.
function fooodieRefusedAt(source) {
  const fair = (at) => (at > Date.now() + 60e3 ? 0 : at);
  let stored = 0;
  try { stored = Number(localStorage.getItem("fooodie_refused:" + source)) || 0; } catch (x) { /* none */ }
  return Math.max(fair(stored), fair(((window.__fooodieRefused || {})[source]) || 0));
}
// refusals on this page, counted: a load that began before one is discarded whatever the clock did meanwhile
// this page and, in the sidebar (there Fooodie is a frame), the one of Home Assistant around it
function fooodiePages() {
  try { if (window.parent !== window && window.parent.location.href) return [window, window.parent]; }
  catch (e) { /* another site around it */ }
  return [window];
}
// “?fooodie=missing” or “=vote” in the address (a notification was tapped): the page that has it
function fooodieParamPage(value) {
  return fooodiePages().find((page) => {
    try { return new URL(page.location.href).searchParams.get("fooodie") === value; } catch (e) { return false; }
  });
}
// true once, and the parameter is taken out of the address; false when the browser refuses that (Safari and Firefox
// allow only so many changes in a row): the next look tries again
function fooodieTakeParam(value) {
  const page = fooodieParamPage(value);
  if (!page) return false;
  const u = new URL(page.location.href);
  u.searchParams.delete("fooodie");
  try { page.history.replaceState(page.history.state, "", u.pathname + u.search + u.hash); } catch (e) { return false; }
  return true;
}
// Fooodie itself said no for good – not: no session, too slow, too many at once, or Home Assistant without its Fooodie
function fooodieSaidNo(error) {
  const status = Number(error && error.status) || 0;
  return status >= 400 && status < 500 && ![401, 408, 429].includes(status) && error.own !== false;
}
// changes this page made to votes or the plan, on whichever card: an answer asked for before does not know them
let fooodiePlanChanges = 0;
// locked (nobody's rights are known) counts like a refusal for the plan on screen and the saved ones, under a name of
// its own: how far somebody cooked asks only for refusals and outlives a lock
function fooodieShutAt(source) { return Math.max(fooodieRefusedAt(source), fooodieRefusedAt("locked:" + source)); }
function fooodieShuts(source) { return fooodieRefusals(source) + fooodieRefusals("locked:" + source); }
function fooodieRefusals(source) { return ((window.__fooodieRefusals || {})[source]) || 0; }
function fooodieRefusedNow(source) {
  const at = Date.now();
  (window.__fooodieRefused = window.__fooodieRefused || {})[source] = at;
  (window.__fooodieRefusals = window.__fooodieRefusals || {})[source] = fooodieRefusals(source) + 1;
  try { localStorage.setItem("fooodie_refused:" + source, String(at)); } catch (x) { /* kept on the page only */ }
}

// ---------- cooking mode outlives a lost connection: Home Assistant builds its page anew after one, and a wall tablet
// loads it again. One state for the page: card (the one cooking), starts (their number), last (the
// number of the last one that came to cooking), loading (cards that load a recipe for it), said (what “fooodie-cooking”
// said last), sent (what each Fooodie is told, see _cookSent).
function fooodieCook() { return window.__fooodieCook = window.__fooodieCook || { card: null, starts: 0, last: 0, loading: new Set(), said: null, conn: null, sent: {} }; }
const COOK_REST = 90 * 60e3;       // not touched for so long: a page loaded anew no longer goes on with it
// where cooking mode was opened: the page's path (Fooodie in Home Assistant's frame: the path around it)
function fooodieCookPlace() {
  try {
    if (window.parent && window.parent !== window) return `frame ${window.parent.location.pathname}`;
  } catch (e) { /* other origin: its own */ }
  try { return window.location.pathname; } catch (e) { return ""; }
}
// this tab, also after a reload (another tab does not open what is cooked in this one)
function fooodieTab() {
  const page = fooodieCook();
  if (page.tab) return page.tab;
  try { page.tab = sessionStorage.getItem("fooodie_tab"); } catch (e) { /* no storage */ }
  if (!page.tab) {
    page.tab = `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 10)}`;
    try { sessionStorage.setItem("fooodie_tab", page.tab); } catch (e) { /* this page only */ }
  }
  return page.tab;
}

// the timer of a cooking step: minutes or hours in the six languages (“10–15 Minuten”: the lower value, “bake 20 minutes”,
// “1 heure”, “2 uur”, “1 hour and 30 minutes”, “1 h 30 min”) -> minutes, or 0 when the step has no clear time.
// A whole number only (“1,5 Stunden”, “1/2 hora”: no timer rather than a wrong one), the unit as a whole word (“2 oranges”)
function fooodieStepMinutes(text) {
  const m = String(text || "").match(/(?:^|[^\d.,/⁄∕])(\d{1,4})(?:\s*(?:-|–|bis|to|à|a|tot)\s*(\d{1,4}))?\s*(Minuten|minutes?|minutos?|minuti|minuto|minuut|mins?|Min\.?|Stunden?|Std\.?|hours?|hrs?|h|heures?|horas?|ore|ora|uur|uren)(?![a-zà-ÿ])/i);
  // a fraction (“1 / 2 hour”, also with the fraction slash “1⁄2”) or the end of a range whose start was no whole number (“1.5–2 hours”): no timer
  const before = String(text).slice(0, m ? m.index + m[0].indexOf(m[1]) : 0);
  if (!m || /[/⁄∕]\s*$/.test(before) || /[\d½¼¾⅓⅔⅛]\s*(?:-|–|bis|to|à|a|tot)\s*$/i.test(before)) return 0;
  const hours = /^(?:st|h|ore|ora|uur|uren)/i.test(m[3]);
  // the minutes after the hours count too; a full stop only after an abbreviation (“1 hr. 30 min.”) – “1 hour. 10 minutes
  // before the end …” is a new sentence
  const dot = /^(?:hrs?|h)$/i.test(m[3]) ? "\\.?" : "";
  const plus = hours ? String(text).slice(m.index + m[0].length).match(new RegExp("^" + dot + /\s*(?:,|and|und|et|y|e|en)?\s*(\d{1,3})(?:\s*(?:-|–|bis|to|à|a|tot)\s*\d{1,3})?\s*(?:Minuten|minutes?|minutos?|minuti|minuto|minuut|mins?|Min\.?)(?![a-zà-ÿ])/.source, "i")) : null;
  return Number(m[1]) * (hours ? 60 : 1) + (plus ? Number(plus[1]) : 0);
}

// The login ended while the page is open (the session revoked on another device, the user removed): Home Assistant then
// loads its login page, but empties localStorage only on “Log out” – the plans saved here for a fast start go with the
// login. 2 = ERR_INVALID_AUTH; every other error is a lost connection, for which the saved plan is there.
const fooodieLogins = new WeakSet();
function fooodieLoginWatch(connection) {
  if (!connection || !connection.addEventListener || fooodieLogins.has(connection)) return;
  fooodieLogins.add(connection);
  const ended = (_connection, error) => {
    if (error !== 2) return;
    window.__fooodieLoginOver = true;            // nothing is saved again until the page is loaded anew (cooking mode goes on)
    // the ends of cooking Fooodie has not heard of stay with this page: they can still be told (see _cookEnds)
    for (const [source, sent] of Object.entries(fooodieCook().sent)) {
      try {
        if (!sent.here) sent.ends = JSON.parse(localStorage.getItem(`${source}cookend`) || "null")?.all || sent.ends;
      } catch (e) { /* damaged, or no storage */ }
      sent.here = true;
    }
    try {
      for (let i = localStorage.length - 1; i >= 0; i--) { const k = localStorage.key(i); if (k && k.startsWith("fooodie_snapshot:")) localStorage.removeItem(k); }
    } catch (e) { /* no storage */ }
  };
  connection.addEventListener("reconnect-error", ended);
  // the connection belongs to the page around the frame of the sidebar entry: it must not keep a frame taken away
  window.addEventListener("pagehide", (e) => { if (!e.persisted) { connection.removeEventListener("reconnect-error", ended); fooodieLogins.delete(connection); } });
}

class AppleFooodieCard extends HTMLElement {
  // the servings remembered for the person: ONE map for every card on the page (also before any was remembered) –
  // each card changing a map of its own would save over the others' (review on #210)
  _servingsMap() {
    const g = window.__fooodieRemembered;
    let map = (g && g.servings) || window.__fooodieServings || this._remembered("servings", {});
    if (g) g.servings = map;
    window.__fooodieServings = map;              // also while the server has not answered, or could not
    return (this._servings = map);
  }
  // the recipes whose servings are shown on this page right now (control -> id): closed ones no longer count
  static servingsOpen() {
    const all = window.__fooodieServingsOpen || new Map();
    for (const z of [...all.keys()]) if (!z.isConnected) all.delete(z);
    return new Set(all.values());
  }
  _servingsChange(r, d) {
    const base = r.servings || 4, map = this._servingsMap();
    const n = Math.max(1, Math.min(40, (map[r.id] || base) + d));
    AppleFooodieCard.servingsInto(map, AppleFooodieCard.servingsKept(map, r.id, n, base, AppleFooodieCard.servingsOpen()));
    // before the server's answer: put into its map then (_rememberLoad) – this one may lack what other devices saved
    if (!window.__fooodieRemembered) {
      const early = window.__fooodieServingsEarly = window.__fooodieServingsEarly || new Map();
      early.delete(String(r.id));                          // the last changed one at the end
      early.set(String(r.id), n === base ? null : n);
    }
    this._mem("servings", map);
    AppleFooodieCard.servingsShow(r.id);
  }
  // number and amounts anew wherever this recipe (none given: any) is shown on the page: every card prints by the same
  // map, so none may go on showing the old ones (Copilot)
  static servingsShow(id) {
    AppleFooodieCard.servingsOpen();
    for (const [z, of] of [...(window.__fooodieServingsOpen || [])]) if (id === undefined || of === String(id)) z._refresh();
  }
  // changed on this page before the server's map arrived: put into it. What was set back goes first, it makes room; the
  // changed ones stay, too – the latest, as many as fit beside those open now (the server refuses more; Copilot)
  static servingsMerge(map, early) {
    for (const [id, n] of early) if (n === null) delete map[id]; else map[id] = n;
    const keep = AppleFooodieCard.servingsOpen();
    const room = Math.max(0, 150 - Object.keys(map).filter((id) => keep.has(id)).length);
    for (const [id] of [...early].filter(([id, n]) => n !== null && !keep.has(id)).reverse().slice(0, room)) keep.add(id);
    return AppleFooodieCard.servingsInto(map, AppleFooodieCard.servingsKept(map, null, 0, 0, keep));
  }
  // the same map changed in place: other cards on the page hold it too – a copy would save a stale one (Copilot)
  static servingsInto(map, kept) {
    for (const k of Object.keys(map)) if (!(k in kept)) delete map[k];
    return Object.assign(map, kept);
  }
  // the servings chosen per recipe as remembered for the person: only those that differ from the recipe, at most 150
  // (the oldest recipes – lowest ids – go first; the server stores a setting whole or not at all – Codex 16)
  static servingsKept(all, id, n, base, open = new Set()) {
    const res = Object.fromEntries(Object.entries(all || {}).filter(([k]) => String(k) !== String(id)));
    // the one just changed always stays, and so do recipes shown on this page now (another card has one open: its
    // amounts, print and PDF go by it – Copilot)
    const others = Object.keys(res).filter((k) => !open.has(String(k)));
    const room = Math.max(0, 150 - (id != null && n !== base ? 1 : 0) - (Object.keys(res).length - others.length));
    for (const k of others.slice(0, Math.max(0, others.length - room))) delete res[k];
    if (id != null && n !== base) res[id] = n;
    return res;
  }
  // the plan's hints: [shown open always (allergies that cannot be checked), the rest (folded, not in the small card)]
  static splitHints(hints) { return [(hints || []).filter((x) => x.kind === "allergy"), (hints || []).filter((x) => x.kind !== "allergy")]; }
  static getConfigForm() {
    return { schema: [
      { name: "size", selector: { select: { mode: "dropdown", options: [
        { value: "calendar", label: T("Calendar – just the week at a glance (use the sidebar to operate)") },
        { value: "compact", label: T("Compact – today and tomorrow") },
        { value: "tv", label: T("TV – planning round (for the “Meals TV” dashboard)") },
        { value: "week", label: T("Week") },
        { value: "large", label: T("Large – week with pictures, two wide columns") }] } } },
      { name: "days", selector: { number: { min: 1, max: 14, mode: "box" } } },
      { name: "base", selector: { text: {} } },
    ], computeLabel: (s) => ({ size: T("Size"), days: T("Days"), base: T("App address for images (http)") }[s.name]) };
  }
  static getStubConfig() { return { size: "week", days: 7 }; }
  setConfig(c) {
    this._c = { days: 7, size: "week", ...legacyCardConfig(c) };
    // old Mealie card configuration (base on port 9000, config_entry_id, group) is taken over: pictures now come from the app
    if (this._c.base && /:9000/.test(this._c.base)) this._c.base = "";   // old setting
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" }).innerHTML = `<style>${AppleFooodieCard.css}</style><div class="card"></div><div class="level"></div><div class="back"></div>`;
      this._ro = new ResizeObserver(() => this._measure());
      if (this.isConnected) this._ro.observe(this);
      // a browser plays sound only after a tap: every tap while timers run (or in cooking mode) unlocks the ring of the
      // bar outside cooking mode – the tap that starts a timer and the one that closes cooking mode included
      this.shadowRoot.addEventListener("pointerdown", () => {
        this._timerSound().unlock();                       // any tap: a timer started later on another device rings too
        this._cookTouched = Date.now();
      }, { capture: true });
      // where cooking mode is scrolled to: taken out of the page and put back, its parts would start at the top
      this.shadowRoot.addEventListener("scroll", (e) => {
        if (this._cookCleanup && e.target.closest && e.target.closest(".cook")) (this._cookTops = this._cookTops || new Map()).set(e.target, e.target.scrollTop);
      }, { capture: true, passive: true });
    }
    // remember pictures (https: as data: URL via HA) for all Fooodie cards on the device together – do not fetch again when switching pages
    this._images = window.__fooodieImages = window.__fooodieImages || {};
    this._rcache = this._rcache || {};
    this._pending = this._pending || null;
    if (this._view === undefined && ["week", "large"].includes(this._c.size)) this._view = viewName(this._remembered("view", "week"));
    if (this._rsort === undefined) this._rsort = this._remembered("sorting", "az");
    this._render();
  }
  get hass() { return this._h; }      // panel.html reads k.hass.connection – without a getter that was undefined (Ingress console error)
  set hass(h) {
    if (!h) return;
    const first = !this._h; this._h = h;
    FOOODIE_LANGUAGE = fooodieLanguage(h);
    fooodieLoginWatch(h.connection);
    if (this._c && this._c.size === "tv") {
      // the TV view follows the planning round (sensor.fooodie_round) – immediately, without asking
      const st = h.states && h.states["sensor.fooodie_round"];
      const a = (st && st.attributes) || {};
      // the first load never waits for the sensor: it may be missing (no planning round yet, sensors switched off)
      if (!this._tvLoaded || a.state !== this._tvState) {
        this._tvLoaded = true;
        const newLoad = a.start !== this._start || a.days !== this._tvDays || this._tvState === undefined || (a.state || 0) > (this._tvState || 0);
        this._tvState = a.state; this._round = a; this._start = a.start || null; this._tvDays = a.days || null;
        if (newLoad) { this._ts = 0; this._load(); } else this._render();
      }
      return;
    }
    // cooking mode kept alive outside the dashboard gets no news from Home Assistant: from the card that took its place
    const cook = fooodieCook().card;
    if (cook && cook !== this && cook._cookSpot !== undefined) cook._h = h;
    this._cookListen();
    if (first) { this._cookResume(); this._rememberLoad(); }
    if (first || Date.now() - (this._ts || 0) > 2 * 60e3) this._load();
  }
  getCardSize() { return { calendar: 4, compact: 4, week: 9, large: 12 }[this._c && this._c.size] || 9; }
  getGridOptions() { return { columns: 12, rows: this.getCardSize(), min_rows: 3 }; }
  connectedCallback() {
    if (this._cookSpot !== undefined && this.parentNode !== document.body) this._cookBack();   // Home Assistant itself put it back
    for (const [part, top] of this._cookTops || []) part.scrollTop = top;
    if (this._awake) this._awakeFetch();         // the video that keeps the screen on stopped while the card was out
    this._cookResume();
    this._clock = setInterval(() => { if (!document.hidden) this._load(); }, 2 * 60e3);
    this._tlook = setInterval(() => this._timersLook(), 20e3);   // a timer started on another device: seen within ~20 s
    this._timerPage().cards.add(this);
    if (this._memMissed) this._rememberAgain();
    // a recipe left open while the card was off the page (another view): the servings may have changed meanwhile
    if (this.shadowRoot) for (const z of this.shadowRoot.querySelectorAll(".servings")) if (z._refresh) z._refresh();
    this._searchSoon();                          // put back after a rearrangement while the AI was searching
    if (this._twWanted) this._timersWatch();     // kitchen timers were shown before the rearrangement
    if (this._ro) this._ro.observe(this);
    this._tapWatch(true);
    // a refusal in another card (this tab: an event; another tab: its stamp in localStorage) takes this card's saved plan
    // of the same person and source off the screen too
    this._onRefused = this._onRefused || ((e) => {
      const key = e.type === "storage" ? e.key || "" : "fooodie_refused:" + e.detail;
      const [refused, locked] = ["", "locked:"].map((kind) => key === "fooodie_refused:" + kind + this._snapSource());
      if (refused || locked) this._snapForget();
      if (locked && !this._locked) this._lockHeard();
    });
    window.addEventListener("fooodie-refused", this._onRefused); window.addEventListener("storage", this._onRefused);
    window.addEventListener("scroll", this._fitLater(), { passive: true }); window.addEventListener("resize", this._fitLater(true));
    // a refusal while this card was away (Home Assistant rearranging the view): the saved plan on screen goes too
    // (counted on this page as well: a clock set back since would hide the stamp)
    const src = this._snapSource();
    if (this._fromSnap && (fooodieShutAt(src) >= this._fromSnap || fooodieShuts(src) !== this._snapRefusals)) {
      this._snapForget();
    }
    const from = this._loadedFrom, lock = "locked:" + src;       // the same for a loaded plan and a lock
    if (from && (fooodieRefusals(lock) !== from.locks || fooodieRefusedAt(lock) >= from.at)) this._lockHeard();
    // back after a while away (another dashboard view): pictures let go meanwhile are waited for again
    const w = window.__fooodieSeen;
    if (w && this.shadowRoot) this.shadowRoot.querySelectorAll("img").forEach((x) => { if (x.__fooodieSeen && !w.watched.has(x)) this._whenSeen(x, x.__fooodieSeen); });
  }
  _searchSoon() {
    clearTimeout(this._searchClock);
    if (!this.isConnected || !((this._plan && this._plan.days) || []).some((t) => t.searches)) return;
    this._searchClock = setTimeout(() => {
      if (!this.isConnected) return;
      if (document.hidden) this._searchSoon();   // in the background: ask again once it is shown, not only in 2 minutes
      else this._load();
    }, 15e3);
  }
  // the cards of this page that talk to the same Fooodie (app or integration, same addresses): they share one timer
  // watcher. Cards of another Fooodie keep their own – their timer ids mean other timers.
  _timerPage() {
    const c = this._c || {};
    const src = [this._int ? "integration" : "app", c.ingress === false ? "no-ingress" : "", c.direct, c.get, c.post, c.base].map((x) => x || "").join("|");
    const pages = window.__fooodieTimerPages = window.__fooodieTimerPages || {};
    // answered: timers answered on this page (an older list does not bring them back); stopping: stops on their way –
    // kept for the page, so the card that watches (or takes over) knows what another card answered or is stopping;
    // sent: the last start sent for each recipe step; quiet: timers that rang and were answered, only the stop did not
    // get through – shown, but not rung again; cooking: hands a timer to the cooking mode that is open;
    // rated: the newest rating saved per person, recipe and day (number, rating, stars), and the line of requests its
    // next one waits for (here, because the cards share it); name, ratings: what they are numbered by, so Fooodie
    // knows which one is newer
    return pages[src] = pages[src] || { owner: null, cards: new Set(), look: 0, answered: new Map(),
                                        stopping: new Map(), sent: new Map(), quiet: new Set(), cooking: null,
                                        rated: new Map(), ratings: 0,
                                        name: `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 10)}` };
  }
  // ---------- kitchen timers outside cooking mode: a small bar at the bottom while any runs; when one rings it turns red
  // and rings here too, until it is tapped (answered on every device). Asked every 5 s only while timers run.
  _timersWatch() {
    if (this._tw) { this._timersSeed(this._tw); return; }   // already shown: add what cooking mode handed over
    if (!this.isConnected) return;
    this._twWanted = true;                              // taken out for a moment (rearranged dashboard): back on reconnect
    // one watcher per page: two cards on one dashboard would show two bars, ask twice and ring twice. Another card
    // that watches already gets what this one knows (and this one takes over if that card goes away – see _timersLook)
    const page = this._timerPage(); page.cards.add(this);
    const owner = page.owner;
    if (owner && owner !== this && owner.isConnected && owner._tw) {
      if (this._twSeed) { owner._twSeed = [...(owner._twSeed || []), ...this._twSeed]; this._twSeed = null; owner._timersSeed(owner._tw); }
      return;
    }
    page.owner = this;
    const w = this._tw = { list: [], at: Date.now(), lastRing: 0, emptySince: null, failed: 0 };
    this._timersSeed(w);
    const bar = w.bar = this._el("button", "timer-pill");
    const paint = () => {
      // cooking mode (in any card of this page) shows and rings its own timers
      const cooking = [this, ...page.cards].some((c) => c.isConnected && c.shadowRoot && c.shadowRoot.querySelector(".cook"));
      if (!w.list.length || cooking || !this.isConnected) bar.remove();
      else if (!bar.isConnected) this.shadowRoot.append(bar);
      const ringing = w.list.some((t) => this._timerRest(t, w) <= 0);
      bar.classList.toggle("alarm", ringing);
      bar.textContent = w.list.map((t) => {
        const r = this._timerRest(t, w);
        return `${r <= 0 ? "⏰" : "⏱"} ${t.label} · ${this._timerClock(r)}`;
      }).join("   ");
      bar.title = ringing ? T("Time's up! – tap to stop") : "";
      const loud = w.list.some((t) => this._timerRest(t, w) <= 0 && !page.quiet.has(t.id));
      if (loud && !cooking && Date.now() - w.lastRing > 4000) { w.lastRing = Date.now(); this._timerSound().ring(); }
    };
    bar.addEventListener("click", () => {
      const ringing = w.list.filter((t) => this._timerRest(t, w) <= 0);
      for (const t of ringing) this._timerStop(t.id, this._timerKey(t));
      w.list = w.list.filter((t) => !ringing.includes(t));
      this._timerSound().silence(); paint();
    });
    const ask = () => {
      if (w.asking) return;                             // the last answer is not back yet (slow network): no second one
      w.asking = true;
      const asked = Date.now(); return this._timerList().then((x) => {
      if (this._tw !== w || asked < w.at) return;       // stopped/replaced meanwhile, or older than the list shown
      w.list = this._timersFresh(x.timers, asked);
      w.at = page.listAt = asked;  // counted from the question: never later than the server (page: kept on handover)
      w.seeds = (w.seeds || []).filter((t) => t.at > asked);   // handed over after this list was asked for: kept
      for (const t of this._timersFresh(w.seeds)) {
        if (!w.list.some((o) => o.id === t.id)) w.list.push({ id: t.id, key: t.key, label: t.label, rest: Math.max(0, Math.ceil((t.end - asked) / 1000)) });
      }
      w.emptySince = w.list.length ? null : (w.emptySince || Date.now());   // since when none runs (not reset by each answer)
      paint();
      w.failed = 0;
    }).catch(() => {                                    // offline a moment – or not allowed: then stop asking
      // known timers: asked again (the countdown runs here meanwhile); none known (not allowed?): stop asking
      if (this._tw === w && !w.list.length && ++w.failed >= 3) { this._twWanted = false; this._timersUnwatch(); }
    }).finally(() => { w.asking = false; });
    };
    ask();
    w.ask = setInterval(ask, 5000);
    w.tick = setInterval(() => {
      paint();
      if (w.emptySince && Date.now() - w.emptySince > 6000) { this._twWanted = false; this._timersUnwatch(); }   // none left
    }, 1000);
  }
  // timers known before (cooking mode, or this card before it was taken out): counted from their end
  _timersSeed(w) {
    const gone = this._timerPage().answered;
    for (const t of this._twSeed || []) {
      if (gone.has(t.id)) continue;                     // answered here meanwhile (another cooking mode)
      w.seeds = [...(w.seeds || []), { ...t, at: Date.now() }];   // a list asked before this does not know it
      if (w.list.some((o) => o.id === t.id)) continue;
      w.list.push({ id: t.id, key: t.key, label: t.label, rest: Math.max(0, Math.ceil((t.end - w.at) / 1000)) });
      w.emptySince = null;                              // timers again: not stopped as “none left”
    }
    this._twSeed = null;
  }
  _timersUnwatch() {
    if (!this._tw) return;
    const w = this._tw;                                 // shown again on reconnect: with what is known (also offline)
    if (this._twWanted) this._twSeed = w.list.map((t) => ({ id: t.id, key: this._timerKey(t), label: t.label, end: w.at + t.rest * 1000 }));
    clearInterval(this._tw.ask); clearInterval(this._tw.tick); this._tw.bar.remove(); this._timerSound().silence();
    this._tw = null;
    const page = this._timerPage();
    if (page.owner !== this) return;
    page.owner = null;
    // taken out while timers run (also offline): another card of this page goes on with what is known
    const next = [...page.cards].find((c) => c !== this && c.isConnected);
    if (next && this._twWanted && this._twSeed && this._twSeed.length) {
      next._twSeed = [...(next._twSeed || []), ...this._twSeed]; this._twSeed = null;
      next._timersWatch();
    }
  }
  // every 20 s while shown and no card on this page watches: one card asks whether a timer runs (started on another
  // device, by voice, by an automation) – the status read every 2 minutes would see it only then
  _timersLook() {
    if (document.hidden || this._tw || !this._h || !this._status || this.shadowRoot.querySelector(".cook")) return;
    const page = this._timerPage(); page.cards.add(this);
    const owner = page.owner;
    if (owner && owner.isConnected && owner._tw) return;      // another card watches already
    const now = Date.now();
    if (now - page.look < 15e3) return;                       // another card of this page asked just now
    page.look = now;
    // what was found is handed to the watcher: shown at once, and kept if its next question does not get through
    this._timerList().then((x) => {
      if (now < (page.lookSeen || 0)) return;                 // a newer look answered first: this older list is out of date
      if (now < (page.listAt || 0)) return;                   // a bar's list of this page is newer (and says what still runs)
      page.lookSeen = now;
      const found = this._timersFresh(x.timers, now);
      if (!found.length || !this.isConnected) return;
      this._twSeed = [...(this._twSeed || []), ...found.map((t) => ({ id: t.id, key: this._timerKey(t), label: t.label, end: now + t.rest * 1000 }))];
      this._timersWatch();
    }).catch(() => { /* next round */ });
  }
  // answered here: an older list or a slow start still on its way does not bring it back (kept longer than a request
  // may take – three minutes, see _fetchApi –, then the server knows)
  _timerAnswered(id) {
    this._timerPage().answered.set(id, Date.now());
    if (this._tw) this._tw.list = this._tw.list.filter((t) => t.id !== id);   // the bar outside rings it no more
    if (this._twSeed) this._twSeed = this._twSeed.filter((t) => t.id !== id);
    const owner = this._timerPage().owner;              // answered in this card's cooking mode: the page's bar (another card) knows too
    if (owner && owner !== this) owner._timerAnswered(id);
  }
  // stop on the server; tried again (every 5 s, a few times) when the network was away – kept hidden here meanwhile.
  // A new start waits for stops still on their way: the server would otherwise hand back the timer being stopped.
  _timerKey(t) { return t.key || `${t.recipe_id}|${t.step}`; }   // recipe|step: from the server, or handed over
  // series: a repeating timer ends as a whole (one that rings: only this ringing, its next time stays)
  // unseen: what to show if it never gets through, of a timer that no bar knows
  // -> the ids it ended (nothing: it never got through)
  _timerStop(id, key, series = false, unseen = null) {
    const page = this._timerPage(), pending = page.stopping.get(id);
    if (pending) return pending.p;                      // already on its way (another card): that stop and what it keeps
    // as the page's bar knows it, before it is hidden: shown again at once if the stop never gets through
    const w = page.owner && page.owner._tw, known = w && w.list.find((t) => t.id === id);
    const back = known ? { id, key: this._timerKey(known), label: known.label, end: w.at + known.rest * 1000 } : unseen;
    const rang = !!back && back.end <= Date.now();
    this._timerAnswered(id);
    const ask = async () => {                           // an answer without the ids is none (see _timerList)
      const r = await this._api(`timers/${id}/stop`, series ? { series } : {});
      if (!r || !Array.isArray(r.stopped)) throw new Error(T("Fooodie gave no answer."));
      return r.stopped;
    };
    const go = (tries) => ask().then((ended) => {
      for (const x of ended) this._timerAnswered(x);    // a series: an earlier time of it that still rings, too
      return ended;
    }, () => {
      if (tries <= 1) return null;                     // never got through: shown again with the next list
      return new Promise((ok) => setTimeout(ok, 5000)).then(() => { this._timerAnswered(id); return go(tries - 1); });
    });
    const stopping = page.stopping;                     // the page's: the watching card knows it too
    const p = go(5).then((done) => {
      if (stopping.get(id)?.p !== p) return done;
      stopping.delete(id);
      if (done) { this._timerAnswered(id); return done; }   // stopped: hidden the usual time
      if (rang) page.quiet.add(id);
      page.answered.delete(id);                         // never got through: still running there – shown and asked again
      // to the card that watches; none (this card taken out meanwhile): another card of the page that is still shown
      const owner = page.owner && page.owner._tw ? page.owner : null;
      const to = owner || this._timerCard();
      if (back) to._twSeed = [...(to._twSeed || []), back];
      if (page.owner && page.owner !== this) page.owner._timersWatch();
      if (to !== this && to !== page.owner) to._timersWatch();
      this._twWanted = true;
      if (this.isConnected && !this.shadowRoot.querySelector(".cook")) this._timersWatch();
      return done;
    });
    stopping.set(id, { p, key });                       // key: recipe|step – only a start of that step waits for it
    return p;
  }
  // this card, or another one of the page that is still shown (this one taken out meanwhile)
  _timerCard() {
    return this.isConnected ? this : [...this._timerPage().cards].find((c) => c.isConnected) || this;
  }
  // stops a timer called off before its number was known, so shown nowhere; if that never gets through, it is shown:
  // in cooking mode, or in the bar outside
  _timerStopUnseen(t) {
    const page = this._timerPage();
    return this._timerStop(t.id, t.key, false, t).then((ended) => {
      if (!ended && page.cooking) page.cooking(t);
      return ended;
    });
  }
  // the timers of the server; an answer without a list (a proxy's page) is none, like a request that failed
  async _timerList() {
    const x = await this._api("timers");
    if (!x || !Array.isArray(x.timers)) throw new Error(T("Fooodie gave no answer."));
    return x;
  }
  // a start (t: key, asked) stopped before its answer came, and that answer was lost: the server may run it all the
  // same. The list says so, and _timersFresh stops it; a new start of that step waits for this as for any other stop
  _timerStopLost(t) {
    const stopping = this._timerPage().stopping, mark = Symbol(t.key);
    const look = (tries, asked = Date.now()) => this._timerList().then((x) => {
      this._timersFresh(x.timers, asked);
      return t.id ? stopping.get(t.id)?.p : null;
    }, () => (tries > 1 ? new Promise((ok) => setTimeout(ok, 5000)).then(() => look(tries - 1)) : null));
    const p = look(5).finally(() => { stopping.delete(mark); });
    stopping.set(mark, { p, key: t.key });
    return p;
  }
  // the timer of a start that was stopped here before its number was known: the last start sent for this step, known by
  // the marks it and the ones before it were sent with – another timer of the step, also of the same person, is none
  // of it
  _timerCalledOff(t) {
    const start = this._timerPage().sent.get(this._timerKey(t));
    if (!start || !start.stopped || t.id === start.id) return null;
    // it was given the timer of a start before it, and began one of its own all the same
    return start.id ? (t.start === start.mark ? start : null) : (start.marks.includes(t.start) ? start : null);
  }
  // the timers of a list that are still to be shown; one that was called off is stopped as soon as a list names it
  // (asked: when the list was asked for)
  _timersFresh(list, asked = Date.now()) {
    const page = this._timerPage(), now = Date.now(), gone = page.answered;
    const stopping = page.stopping;                    // a stop still on its way: hidden however long it takes
    for (const [id, at] of gone) if (now - at > 240e3 && !stopping.has(id)) gone.delete(id);
    for (const t of list || []) {
      // it still runs (a clock was ahead): it rings at its end. Counted from the question: a list may come late
      if (asked + t.rest * 1000 > now + 2000) page.quiet.delete(t.id);
      const start = this._timerCalledOff(t);
      if (start) {
        start.id = t.id;
        this._timerStopUnseen({ ...start, end: asked + t.rest * 1000, alarm: false });
      }
    }
    return (list || []).filter((t) => !gone.has(t.id));
  }
  // a running timer ends only with a second tap within 5 s: one slip of the finger must not cost it (one that rings is
  // answered with one tap). A second tap at once is the same slip (a double tap) and counts as none; a key held down
  // presses once (its first repeat may come later than that, see held).
  _twoTaps(repaint) {
    let open = null, last = 0, until = 0, back = null;     // until: the browser may call back late
    const close = () => { clearTimeout(back); open = null; };
    return {
      held: (button) => { button.addEventListener("keydown", (e) => { if (e.repeat && e.key === "Enter") e.preventDefault(); }); return button; },
      asks: (id) => open !== null && open === id && Date.now() < until,
      tap: (id) => {
        const now = Date.now(), quick = now - last < 400; last = now;
        if (open === id && now < until) { if (quick) return false; close(); return true; }
        close(); open = id; until = now + 5000; back = setTimeout(() => { close(); repaint(); }, 5000);
        repaint(); return false;
      },
    };
  }
  // the button of a timer in the bar of cooking mode
  _timerChip(t, sure, stop, left) {
    if (!t.chip) t.chip = sure.held(this._button("", () => { if (t.alarm || sure.tap(t)) stop(t); }, "button c-chip"));
    const asks = !t.alarm && sure.asks(t);
    t.chip.title = `${t.step != null ? T`Timer for step ${t.step + 1}` : t.label} – ${T(t.alarm ? "tap to stop" : "tap twice to stop")}`;
    t.chip.textContent = `${t.alarm ? "⏰" : "⏱"} ${t.step != null ? t.step + 1 : t.label} · ${asks ? T("Stop?") : left}`;
    t.chip.classList.toggle("red", asks); t.chip.classList.toggle("alarm", !!t.alarm);
  }
  _timerClock(r) {                                       // 9:05, or 1:02:05 from an hour on (a daily timer: 23:40:00)
    const two = (n) => String(n).padStart(2, "0");
    return r >= 3600 ? `${Math.floor(r / 3600)}:${two(Math.floor(r / 60) % 60)}:${two(r % 60)}` : `${Math.floor(r / 60)}:${two(r % 60)}`;
  }
  _timerRest(t, w) { return Math.max(0, Math.ceil(t.rest - (Date.now() - w.at) / 1000)); }
  // the egg-timer ring outside cooking mode (cooking mode has its own, allowed by the tap that set the timer)
  _timerSound() {
    if (this._timerSnd) return this._timerSnd;
    let audio = null, burst = [];
    const silence = () => {
      for (const o of burst) { try { o.stop(); } catch (x) { /* over */ } }
      burst = [];
      try { if (navigator.vibrate) navigator.vibrate(0); } catch (x) { /* no vibration */ }
    };
    const ring = () => {
      silence();
      try { if (navigator.vibrate) navigator.vibrate([400, 150, 400, 150, 400]); } catch (x) { /* no vibration */ }
      try {
        audio = audio || new AudioContext();
        if (audio.state !== "running") audio.resume().catch(() => { /* no tap yet: the red bar remains */ });
        for (let n = 0; n < 22; n++) {
          const at = audio.currentTime + n * 0.082;
          for (const [f, v] of [[2093, 0.22], [3136, 0.12], [4699, 0.06]]) {
            const o = audio.createOscillator(), g = audio.createGain();
            o.type = "sine"; o.frequency.value = f + (n % 2) * 9;
            g.gain.setValueAtTime(v, at); g.gain.exponentialRampToValueAtTime(0.0008, at + 0.075);
            o.connect(g); g.connect(audio.destination); o.start(at); o.stop(at + 0.08);
            burst.push(o);
          }
        }
      } catch (x) { /* without sound */ }
    };
    const close = () => { silence(); if (audio) audio.close().catch(() => { /* already closed */ }); audio = null; };
    const unlock = () => {
      try { audio = audio || new AudioContext(); if (audio.state !== "running") audio.resume().catch(() => { /* later */ }); } catch (x) { /* without sound */ }
    };
    return (this._timerSnd = { ring, silence, close, unlock });
  }
  // a reminder tapped while Fooodie is open changes only the address (the page around a frame outlives it: no listener
  // stays there)
  _tapWatch(on) {
    this._onTap = this._onTap || ((e) => {
      if (e.type === "pagehide") this._tapListen(false);
      else if (e.type === "pageshow") this._tapListen(true);
      // (on its way to another view, it is for the card there: this one goes with its page)
      else if (this._tapPath === this._pagePath() && ["missing", "vote"].some(fooodieParamPage)) this._tapCheck();
    });
    for (const event of ["pagehide", "pageshow"]) {
      window[on ? "addEventListener" : "removeEventListener"](event, this._onTap);
    }
    this._tapListen(on);
  }
  _pagePath() { return fooodiePages().pop().location?.pathname; }
  _tapListen(on) {
    if (on) this._tapPath = this._pagePath();
    for (const page of on ? fooodiePages() : this._tapPages || []) {
      page[on ? "addEventListener" : "removeEventListener"]("location-changed", this._onTap);
    }
    this._tapPages = on ? fooodiePages() : null;
  }
  disconnectedCallback() {
    this._tapWatch(false);
    clearInterval(this._clock); clearTimeout(this._searchClock); if (this._ro) this._ro.disconnect();
    window.removeEventListener("fooodie-refused", this._onRefused); window.removeEventListener("storage", this._onRefused);
    window.removeEventListener("scroll", this._fitLater()); window.removeEventListener("resize", this._fitLater(true));
    if (this._fitFrame) { cancelAnimationFrame(this._fitFrame); this._fitFrame = 0; }
    clearInterval(this._tlook);
    this._timersUnwatch();
    this._timerPage().cards.delete(this);
    // Home Assistant takes cards out and puts them right back when it rearranges the view (rotating, column change,
    // sidebar): cooking mode must survive that – otherwise the screen goes dark on an iPad. Only a card that is really gone ends it.
    // Taken away with the page itself still there (Home Assistant builds the dashboard anew after a lost connection, or
    // shows an error instead): cooking mode goes on, see _cookHold. Another page was opened: then it ends.
    if (this._cookCleanup) setTimeout(() => this._cookHold(), 0);
    clearTimeout(this._goneTimer);
    this._goneTimer = setTimeout(() => {
      if (this.isConnected) return;
      this._cookOut = true;                                  // called off by this timer, not by someone (_cookCalledOff)
      try {
        this._cookEnd(); this._awakeOff(); clearInterval(this._timerDialogTick);   // gone for good: the timer window too
        if (this._timerDialog && this.shadowRoot.contains(this._timerDialog)) this._to();
      } finally { this._cookOut = false; }
      if (this._timerSnd) { this._timerSnd.close(); this._timerSnd = null; }   // iPhone/iPad allow only a few sound contexts
    }, 3000);
  }
  _measure() {
    const wide = this._c.size === "large" && this.clientWidth >= 820;
    if (wide !== this._wide) { this._wide = wide; this._render(); return; }
    // the same layout, another height (window, iPad turned): the right column fits the new visible area
    const k = this.shadowRoot && this.shadowRoot.querySelector(".card"), right = k && k.querySelector(".column.right");
    if (right) this._fitRight(k, right, true);
  }

  // The right column sticks to the top and scrolls on its own. When the card scrolls itself (the panel, a sections view)
  // it is never taller than the room below its top edge in the card's visible area – so its end never hangs out of the
  // picture, also with the toolbar above it and in short windows. When the page scrolls around the card, the page brings
  // the end into view: then the window's height counts, wherever the card sits.
  // decide: whether the card scrolls itself is looked at anew (a new render, another window size) – with the column
  // unlimited for that moment; a scroll keeps the decision, so the column does not jump between the two heights
  _fitRight(k, right, decide = false) {
    // unlimited for a moment the column cannot scroll: where it was scrolled to is put back below
    const where = right.scrollTop;
    if (decide || k._fitScrolls === undefined) {
      right.style.maxHeight = "";
      k._fitScrolls = k.scrollHeight > k.clientHeight + 1;
    }
    let h;
    if (k._fitScrolls) {
      const bottom = Math.min(k.getBoundingClientRect().bottom, window.innerHeight);
      h = Math.max(240, Math.floor(bottom - Math.max(right.getBoundingClientRect().top, 0) - 16));
    } else {
      // the HA header and the card's padding
      h = Math.max(320, window.innerHeight - 102);
    }
    if (right.style.maxHeight !== h + "px") right.style.maxHeight = h + "px";
    if (right.scrollTop !== where) right.scrollTop = where;
    // scrolled back up, the column moves down again: measured anew when the card scrolls (the card element stays for the
    // card's life; window scroll and resize are watched while the card is connected – connectedCallback)
    if (!k._fitWatched) { k._fitWatched = true; k.addEventListener("scroll", this._fitLater(), { passive: true }); }
  }
  // at most once per frame: reading the column's place forces a layout, a scroll fires many events. decide: for a resize
  // (see _fitRight) – one cached function each, so the window listeners can be removed again
  _fitLater(decide = false) {
    const key = decide ? "_fitOnResize" : "_fitOnScroll";
    if (!this[key]) {
      this[key] = () => {
        this._fitDecide = this._fitDecide || decide;
        if (this._fitFrame) return;
        this._fitFrame = requestAnimationFrame(() => {
          this._fitFrame = 0;
          const again = this._fitDecide;
          this._fitDecide = false;
          const card = this.shadowRoot && this.shadowRoot.querySelector(".card"), col = card && card.querySelector(".column.right");
          if (col) this._fitRight(card, col, again);
        });
      };
    }
    return this[key];
  }

  // Remember: sorting, last view, servings per recipe, cooking mode pictures/landscape – per person on the server (applies on all
  // devices, also when the HA app switches between home and Nabu Casa address), plus locally as a quick interim state.
  _remembered(name, dflt) {
    const s = window.__fooodieRemembered;
    if (s && name in s) return s[name];
    try { const v = localStorage.getItem("fooodie_" + name); return v === null ? dflt : JSON.parse(v); } catch (e) { return dflt; }
  }
  _mem(name, value) {
    try { localStorage.setItem("fooodie_" + name, JSON.stringify(value)); } catch (e) { /* never mind */ }
    if (window.__fooodieRemembered) window.__fooodieRemembered[name] = value;
    else if (name !== "servings") (window.__fooodieMemEarly = window.__fooodieMemEarly || {})[name] = value;   // wins over the answer
    if (!this._who || (name === "servings" && !window.__fooodieRemembered)) return;
    this._memSave(name, value);
  }
  // one save of a setting at a time, the latest value last: a slow earlier one never arrives after it. Not reached (a
  // network error, the app restarting): again every 30 s, for five minutes. No deadline of its own: a request given up on
  // here could still arrive after the next one (Copilot)
  _memSave(name, value, wait = 600, tries = 10) {
    // one queue per Fooodie and setting: two cards may show two of them
    const c = this._c || {}, from = [this._int ? "integration" : c.direct || c.post || "ingress", name].join("|");
    const all = (window.__fooodieMemSaves = window.__fooodieMemSaves || { page: `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 10)}`, no: 0 });
    const z = (all[from] = all[from] || {});
    z.next = { value, tries };
    if (z.busy) return;
    clearTimeout(z.timer);
    z.timer = setTimeout(async () => {
      const now = z.next;
      let pause = 600;
      z.next = null; z.busy = true;
      try { await this._api("remember", { name, value: now.value, page: all.page, no: ++all.no }); } catch (e) {
        const status = Number(e && e.status) || 0;
        if (status === 400) this._message(e.message, true);        // refused: gone after a reload, so say it
        else if (!z.next && now.tries > 1 && (!status || status >= 500)) { z.next = { value: now.value, tries: now.tries - 1 }; pause = 30000; }
      }
      z.busy = false;
      if (z.next) this._memSave(name, z.next.value, pause, z.next.tries);
    }, wait);
  }
  async _rememberLoad() {
    if (!this._who || window.__fooodieRemembered) return;
    if (!window.__fooodieMemLoad) window.__fooodieMemLoad = this._api(`remember?who=${encodeURIComponent(this._who)}`).catch(() => null);
    const s = await window.__fooodieMemLoad;
    if (!s) {                            // the app starts just now: asked again a little later
      window.__fooodieMemLoad = null;
      clearTimeout(this._memAgain);
      this._memAgain = setTimeout(() => this._rememberAgain(), 30000);
      return;
    }
    if (window.__fooodieRemembered) { this._rememberApply(); return; }
    // First time: take over what was only remembered locally to the server
    for (const n of ["sorting", "view", "cook_images", "cook_landscape", "servings"]) {
      if (!(n in s)) {
        try {
          const v = localStorage.getItem("fooodie_" + n);
          if (v !== null) {
            s[n] = JSON.parse(v);
            if (n === "view") s[n] = viewName(s[n]);
            if (n === "servings") s[n] = AppleFooodieCard.servingsKept(s[n], null, 0, 0, AppleFooodieCard.servingsOpen());    // a big old map: small enough to keep
            this._memSave(n, s[n], 0);
          }
        } catch (e) { /* never mind */ }
      }
    }
    window.__fooodieRemembered = s;
    const chosen = window.__fooodieMemEarly || {};         // chosen on this page before the answer: stays, and is saved
    window.__fooodieMemEarly = null;
    for (const n of Object.keys(chosen)) this._mem(n, chosen[n]);
    const early = window.__fooodieServingsEarly;           // changed on this page before the answer
    if (early) {
      window.__fooodieServingsEarly = null;
      this._mem("servings", AppleFooodieCard.servingsMerge(s.servings || (s.servings = {}), early));
    }
    this._rememberApply();
    AppleFooodieCard.servingsShow();           // a recipe open already follows them (print and PDF go by them)
  }
  // after a failed read (again when the card is put back); another card may have read them meanwhile
  _rememberAgain() {
    clearTimeout(this._memAgain);
    this._memAgain = 0;
    if (!this.isConnected) { this._memMissed = true; return; }
    this._memMissed = false;
    if (window.__fooodieRemembered) this._rememberApply(); else this._rememberLoad();
  }
  _rememberApply() {
    const s = window.__fooodieRemembered || {};
    let fresh = false;
    const sp = fooodieLanguage(this._h);           // the language of this person (chosen on another device) only arrived now
    if (sp !== FOOODIE_LANGUAGE) { FOOODIE_LANGUAGE = sp; this._rz = null; this._rcache = {}; this._fl = null; this._ts = 0; this._load(); fresh = true; }
    else if (s.language && s.language !== "en" && s.language !== "de" && !(window.__fooodieTr || {})[s.language]) {
      this._trLoad();                  // its texts are not loaded yet (only the shown language is): fetch them, then switch
    }
    const sorted = !!s.sorting && s.sorting !== this._rsort;
    if (sorted) { this._rsort = s.sorting; fresh = true; }
    const view = s.view && viewName(s.view);
    if (view && this._view !== undefined && view !== this._view && !this._levelOpen()) { this._view = view; fresh = true; }
    if (s.servings) this._servings = s.servings;
    // the design of THIS person (also chosen on another device); none yet: the default – never the value another person
    // left in this browser
    if (typeof window.fooodieDesign === "function") window.fooodieDesign(s.design || "ha");
    if (fresh && !this._levelOpen()) this._render();
    else if (sorted) this.shadowRoot.querySelectorAll(".sort-seg").forEach((bar) => bar.follow());
  }
  // a window is open – or the cooking mode is still loading its recipe and will open one (welcome/news must wait)
  // _busy: the same for a window nobody asked for: none under the cooking mode of another card (it covers the page)
  _busy() { return this._levelOpen() || this._viewsLoading > 0 || this._cookElsewhere(); }
  _cookElsewhere() {
    const page = fooodieCook(), c = page.card;
    return !!(c && c !== this && c._cookCleanup) || [...page.loading].some((s) => s !== this && s.isConnected);
  }
  _levelOpen() { const e = this.shadowRoot && this.shadowRoot.querySelector(".level"); return !!(e && e.children.length) || !!this._cookStarting || this._cookLoading > 0; }

  _days() {
    if (this._c.size === "compact") return 2;
    if (this._c.size === "calendar") return this._c.days;
    if (this._c.size === "tv") return this._tvDays || this._c.days;
    if (!this._daysChoice) { try { this._daysChoice = Number(localStorage.getItem("fooodie_days")) || 0; } catch (e) { this._daysChoice = 0; } }
    return this._daysChoice || this._c.days;
  }
  _period(delta, days) {
    if (days) { this._daysChoice = days; try { localStorage.setItem("fooodie_days", String(days)); } catch (e) { /* never mind */ } }
    if (delta === 0) this._start = null;
    else if (delta) {
      const base = new Date((this._start || this._iso(new Date())) + "T12:00");
      base.setDate(base.getDate() + delta * this._days());
      this._start = this._iso(base) === this._iso(new Date()) ? null : this._iso(base);
    }
    this._pending = null; this._ts = 0; this._load();
    this._focus({ start: this._start, days: this._days(), date: null });
  }
  get _who() { return (this._h && this._h.user && this._h.user.name) || ""; }
  // Home Assistant integration (HACS): the API is /api/fooodie/… of Home Assistant itself, every request carries the HA login
  get _int() {
    if (!this._c) return false;
    if (this._c.integration) return true;
    const comps = (this._h && this._h.config && this._h.config.components) || [];
    return !this._c.direct && !this._c.get && !this._c.post && comps.includes("fooodie") && !!(this._h && this._h.callApi);
  }
  get _may() { return !!(this._plan && this._plan.voters.includes(this._who)); }
  // admin buttons only in the sidebar: there the HA user is verified (the app rejects admin actions from the dashboard)
  get _admin() { return !!(this._c && this._c.direct && this._plan && (this._plan.admins || []).includes(this._who)); }
  _before(n) { return n.split(" ")[0]; }

  // what the last visit left on screen is not acted on: a date or a number may belong to another dish by now. The fresh
  // plan first – and if it looks different, the person looks again before anything is changed
  // (reads: only asks, changes nothing – it just goes on with the fresh plan)
  async _freshFirst(reads) {
    const now = () => JSON.stringify([this._plan && this._plan.days, this._pantry && this._pantry.pantry]), shown = now(), end = Date.now() + 20000;
    while (this._fromSnap && this._h && Date.now() < end) {
      if (this._loading) { await new Promise((ok) => setTimeout(ok, 100)); continue; }
      await this._load();
      if (this._error) break;
    }
    const why = this._fromSnap || !this._plan ? T("The plan is still loading – please try again in a moment.")
      : now() !== shown && !reads ? T("The plan has just been updated – please check it and tap again.") : "";
    if (why) throw Object.assign(new Error(why), { status: 409 });
  }
  // “locked” is heard here, whichever request it answers: the saved plans go, and every card that does not know yet
  // loads again (_onRefused)
  async _api(path, data) {
    const source = this._snapSource();
    try { return await this._apiAsk(path, data); }
    catch (e) { if (e && e.code === "locked") this._snapLocked(source); throw e; }
  }
  async _apiAsk(path, data, again = false) {
    const post = data !== undefined;
    if (post && this._fromSnap && /^(?:cooked|course|day|plan|stock|suggestion|vote|shopping)(?:\/|$)/.test(path)) await this._freshFirst(!!data.only_days || path === "shopping/preview");
    if (this._int) {
      const url = "fooodie/" + path + (path.includes("?") ? "&" : "?") + "lang=" + FOOODIE_LANGUAGE;
      try {
        return await this._h.callApi(post ? "POST" : "GET", url, post ? { who: this._who, ...data } : undefined, { "X-Language": FOOODIE_LANGUAGE });
      } catch (e) {
        const b = e && e.body;
        throw Object.assign(new Error((b && b.error) || (e && e.error) || T`App not responding (${(e && e.status_code) || T("no response")})`),
          { status: e && e.status_code, code: b && b.code, own: !!(b && b.error) });      // own: Fooodie answered, not Home Assistant
      }
    }
    if (this._c.direct) return this._fetchApi(`${this._c.direct}/`, path, data);
    // Dashboard card of the app: through Home Assistant's Ingress of the Fooodie app – HA knows who is logged in and the
    // Supervisor passes that on to Fooodie, so no device key is needed. Without it (no panel, older HA): the old way.
    const ingress = await this._ingressBase();
    if (ingress) {
      try {
        return await this._fetchApi(ingress, path, data);
      } catch (e) {
        // 502/503/504: the proxy did not reach the app (it restarts, or the route is stale) – a read is asked once more
        // after a short pause, on a checked route; a write is never repeated, its outcome is unknown
        const gateway = !post && [502, 503, 504].includes(e.status) && e.code !== "locked";
        if ((e.status !== 401 && !gateway) || again) throw e;
        if (gateway) await new Promise((ok) => setTimeout(ok, 2000));
        _ingressState().session = null;              // the session lapsed (the Supervisor drops unused ones): a new one –
        await this._ingressBase(true);               // or, if that fails, the REST command once
        return this._apiAsk(path, data, "ingress");     // "ingress": no second Ingress try, REST may still repair
      }
    }
    // A device key of an earlier version (removed by _deviceConfirm before the first request) went as the rest_command
    // variable “key” into the header X-Fooodie-Key (README YAML of 0.9.2 to 0.9.2.8). Once Fooodie
    // reports that it arrives there (key_header), it no longer goes into the address or the payload – per rest_command:
    // GET may already use the new YAML while POST still has the old one.
    const restAgain = again === "ingress" ? false : again;     // the Ingress try does not count as a REST repeat
    const service = post ? (this._c.post || "fooodie_post") : (this._c.get || "fooodie_get");
    const inHeader = this._keyHeader(service);
    const url = post || inHeader ? path + (path.includes("?") ? "&" : "?") + "lang=" + FOOODIE_LANGUAGE : this._withKey(path + (path.includes("?") ? "&" : "?") + "lang=" + FOOODIE_LANGUAGE);
    const body = inHeader ? { who: this._who, ...data } : { who: this._who, key: this._personKey(), ...data };
    const key = this._personKey() || "";
    // path/data are the variables of the rest_command YAML; pfad/daten are the names used up to 0.7.0 (old YAML keeps working)
    const sd = post ? { path: url, data: body, pfad: url, daten: body, key } : { path: url, pfad: url, key };
    const r = await this._h.callWS({ type: "call_service", domain: "rest_command", service, service_data: sd, return_response: true });
    const a = (r && r.response) || {};
    let content = a.content;
    if (typeof content === "string") { try { content = JSON.parse(content); } catch (e) { /* stays text */ } }
    // Refused and Fooodie says the key did not arrive in the header: this rest_command has its old YAML again (rollback,
    // partial update). Forget the remembered header capability and try once with the key in the address/payload – the
    // next status or device answer turns it back on when the header does arrive. A refusal of a key that did arrive
    // (no access) keeps the key in the header.
    const failed = content && typeof content === "object" ? content.failed : undefined;
    if (inHeader && !restAgain && [a.status, failed].some((c) => c === 401 || c === 403) && content && content.key_header === false
        && !content.key_gone) {
      this._keyHeader(service, false);
      return this._apiAsk(path, data, "header");      // "header": no second fallback, key_gone may confirm once
    }
    if (a.status !== 200) throw Object.assign(new Error((content && content.error) || T`App not responding (${a.status || T("no response")})`), { status: a.status, code: content && content.code, own: !!(content && content.error) });
    // the device key expired or was deleted: forget it without a message, then this request once more (without it)
    if (content && typeof content === "object" && content.key_gone && restAgain !== true && !/^device(?:[?/]|$)/.test(path)) {
      if (key && this._personKey() === key && !this._reconfirm) {
        try { localStorage.removeItem("fooodie_person:" + this._who); } catch (e) { /* no storage */ }
        this._reconfirm = this._deviceConfirm().finally(() => { this._reconfirm = null; });
      }
      if (this._reconfirm) await this._reconfirm;
      if (content.failed) return this._apiAsk(path, data, true);
    }
    // Fooodie answers cards with 200 and “failed” – otherwise Home Assistant would write the whole payload into its log
    if (content && typeof content === "object" && content.failed) {
      throw Object.assign(new Error(content.error || T`App not responding (${content.failed})`), { status: content.failed, code: content.code, own: true });
    }
    if (content && typeof content === "object" && "key_header" in content) this._keyHeader(service, !!content.key_header);
    return content;
  }
  async _fetchApi(base, path, data) {
    const post = data !== undefined;
    // a deadline for the whole request, body included: neither the browser nor the Ingress proxy ends one that stalls,
    // and a load that never returns would stop every later refresh (writes and uploads get longer, never a second try)
    const stop = new AbortController();
    const timer = setTimeout(() => stop.abort(), post ? 180000 : 60000);
    try {
      const r = await fetch(`${base}api/${path}`, post ? { method: "POST", headers: { "Content-Type": "application/json", "X-Language": FOOODIE_LANGUAGE },
        body: JSON.stringify({ who: this._who, ...data }), signal: stop.signal } : { cache: "no-store", headers: { "X-Language": FOOODIE_LANGUAGE }, signal: stop.signal });
      let content = null;
      try { content = await r.json(); } catch (e) { if (e && e.name === "AbortError") throw e; }    // an empty or non-JSON body: null
      if (!r.ok) throw Object.assign(new Error((content && content.error) || T`App not responding (${r.status})`),
        { status: r.status, code: content && content.code, own: !!(content && content.error) });         // own: as in _api
      return content;
    } catch (e) {
      if (e && e.name === "AbortError") throw new Error(T`App not responding (${T("no response")})`);
      throw e;
    } finally {
      clearTimeout(timer);
    }
  }
  // The Ingress address of the Fooodie app with a session of the logged-in HA user (cookie ingress_session, as Home
  // Assistant's own app panel sets it), checked every 4 minutes. null when it cannot be had (then the card uses its
  // rest_command, as before) – tried again after a minute. One state for all cards of the page.
  async _ingressBase(renew = false) {
    if (this._int || this._c.direct || this._c.ingress === false || !this._h || !this._h.callWS) return null;
    const st = _ingressState();
    if (!renew && st.base && st.session && Date.now() - st.checked < 240000) return st.base;
    if (!renew && !st.base && Date.now() - st.failed < 60000) return null;
    if (!st.pending) {
      const run = (async () => {
        try {
          // the app's panel: "app" with config.addon since Home Assistant 2026.2, before that "custom" with config.ingress
          const slugOf = (x) => String((x && x.config && (x.config.addon || x.config.ingress)) || "");
          const panel = Object.values(this._h.panels || {}).find((x) => x && ["app", "custom"].includes(x.component_name)
            && /(?:^|_)(?:fooodie|familie_essen)$/.test(slugOf(x)));
          if (!panel) throw new Error("no Fooodie app panel");
          const slug = slugOf(panel);
          if (!st.base) st.base = (await this._supervisor({ type: "supervisor/ingress/info", slug },
            { type: "supervisor/api", endpoint: `/addons/${slug}/info`, method: "get" })).ingress_url;
          if (st.session) {
            try {
              await this._supervisor({ type: "supervisor/ingress/validate_session", session: st.session },
                { type: "supervisor/api", endpoint: "/ingress/validate_session", method: "post", data: { session: st.session } });
            }
            catch (e) { st.session = null; }
          }
          if (!st.session) {
            st.session = (await this._supervisor({ type: "supervisor/ingress/session", slug },
              { type: "supervisor/api", endpoint: "/ingress/session", method: "post" })).session;
            document.cookie = `ingress_session=${st.session};path=/api/hassio_ingress/;SameSite=Strict${location.protocol === "https:" ? ";Secure" : ""}`;
          }
          if (!/^\/api\/hassio_ingress\/[^/]+\/$/.test(String(st.base || ""))) throw new Error("no Ingress address");
          st.checked = Date.now();
        } catch (e) {
          st.base = null; st.session = null; st.failed = Date.now();
        }
      })();
      st.pending = run;                             // cleared only after it is stored: a quick failure must not stay pending
      run.finally(() => { if (st.pending === run) st.pending = null; });
    }
    await st.pending;
    return st.base || null;
  }
  // supervisor/ingress/* came with Home Assistant 2026.11; before that supervisor/api did the same (for every user)
  async _supervisor(current, older) {
    try {
      return await _withDeadline(this._h.callWS(current));
    } catch (e) {
      return _withDeadline(this._h.callWS(older));
    }
  }
  _keyHeader(service, v) {  // does this rest_command's YAML put the key into the header? (remembered per browser)
    const name = "fooodie_key_header:" + service;
    try {
      if (v === undefined) return localStorage.getItem(name) === "1";
      if (v) localStorage.setItem(name, "1"); else localStorage.removeItem(name);
    } catch (e) { /* no storage */ }
    return !!v;
  }
  _withKey(path) {          // reading via rest_command (GET): an older device key, if one is still stored
    const k = this._personKey();
    return k ? `${path}${path.includes("?") ? "&" : "?"}key=${encodeURIComponent(k)}` : path;
  }
  _personKey() { try { return localStorage.getItem("fooodie_person:" + this._who) || undefined; } catch (e) { return undefined; } }
  // F32: keep only the key of the HA user logged in now – another user of the same browser must not find it
  _forgetOtherKeys() {
    try {
      const mine = "fooodie_person:" + this._who;
      for (let i = localStorage.length - 1; i >= 0; i--) {
        const k = localStorage.key(i);
        if (k && k.startsWith("fooodie_person:") && (k !== mine || this._int)) localStorage.removeItem(k);
      }
    } catch (e) { /* no storage */ }
  }
  // Device keys are retired: cards reach Fooodie through Ingress (the Supervisor says who is logged in), without Ingress
  // through a rest_command with an API key. Keys of earlier versions are removed from this browser, so none is sent.
  async _deviceConfirm() {
    if (!this._who || this._keysCleaned) return;
    this._keysCleaned = true;
    this._forgetOtherKeys();
    try {
      localStorage.removeItem("fooodie_person:" + this._who);
      localStorage.removeItem("fooodie_device");
    } catch (e) { /* no storage */ }
  }
  // where a recipe comes from: a link only when the server returned a web address (source); anything else
  // (“Grandma's cookbook”) is the plain text (sourceText). The card never turns text into a link on its own.
  _sourceShown(source, sourceText) {
    let url = null;
    if (source) { try { url = new URL(source); } catch (e) { /* server value unusable */ } }
    if (!url || !["http:", "https:"].includes(url.protocol)) return this._el("div", "small", `${T("Source")}: ${sourceText || source}`);
    const a = this._el("a", "link", T("Open original page ↗"));
    a.href = url.href; a.target = "_blank"; a.rel = "noopener";
    return a;
  }
  // the last plan on this device (per person, days and start): shown at once on the next start. Kept a week; a full
  // storage just keeps nothing. snapshot() -> the stored state or null; snapshot(state) stores it.
  // per person, data source, period and – for the default period – today's date (yesterday's plan is no “today”)
  _snapSource() {                                  // this person on this API (app or integration, its addresses)
    const c = this._c || {};
    return `fooodie_snapshot:${this._who || ""}:${[this._int ? "integration" : "app", c.ingress === false ? "no-ingress" : "", c.direct, c.get, c.post, c.base].map((x) => x || "").join("|")}:`;
  }
  // the day it is where Fooodie runs, as far as this browser knows from the last plan: the plan begins there
  _todayThere() {
    let offset = null;
    try { offset = JSON.parse(localStorage.getItem("fooodie_utc_offset")); } catch (e) { /* no storage */ }
    if (typeof offset !== "number" || Math.abs(offset) > 840) return this._iso(new Date());
    return new Date(Date.now() + offset * 60e3).toISOString().slice(0, 10);
  }
  _snapKey() {
    const start = this._start || this._todayThere();
    return `${this._snapSource()}${this._days()}:${start}:${FOOODIE_LANGUAGE}`;   // texts in that language
  }
  _snapshot(key, state, began = Date.now()) {
    try {
      if (state === null) {                               // key: one period, or a source prefix (all its periods)
        for (let i = localStorage.length - 1; i >= 0; i--) { const k = localStorage.key(i); if (k && k.startsWith(key)) localStorage.removeItem(k); }
        return null;
      }
      // only this person's plans stay on this device (a shared browser: another person's is removed at once,
      // also when this person's own load then fails)
      // and none older than a week (the default period's key changes daily: old days do not pile up)
      const mine = `fooodie_snapshot:${this._who || ""}:`;
      for (let i = localStorage.length - 1; i >= 0; i--) {
        const k = localStorage.key(i);
        if (!k || !k.startsWith("fooodie_snapshot:")) continue;
        let old = true;
        try { old = !(Date.now() - JSON.parse(localStorage.getItem(k)).at < 7 * 864e5); } catch (e) { /* unreadable: goes */ }
        if (!k.startsWith(mine) || old) localStorage.removeItem(k);
      }
      if (state !== undefined) {
        if (window.__fooodieLoginOver) return null;
        // a load that began before the one already saved (another card or tab finished later) keeps the newer plan
        let saved = null;
        try { saved = JSON.parse(localStorage.getItem(key) || "null"); } catch (e) { /* unreadable: replaced */ }
        if (saved && Number(saved.began) > began) return null;
        localStorage.setItem(key, JSON.stringify({ at: Date.now(), began, state }));
        return null;
      }
      const x = JSON.parse(localStorage.getItem(key) || "null");
      if (!x || Date.now() - x.at >= 7 * 864e5) return null;
      // a plan whose load began before a refusal of its source (written back by another tab meanwhile) is never shown
      if (!(Number(x.began) > fooodieShutAt(this._snapSource()))) return null;
      const v = JSON.parse(x.state);                    // only a complete plan is shown – anything else is left out
      return Array.isArray(v) && v.length === 3 && v[0] && Array.isArray(v[0].days) ? x.state : null;
    } catch (e) { return null; }                  // no storage (private window), full or broken: as before
  }
  // the saved plan on screen: away at once (also when the load was over before)
  _snapForget() {
    if (!this._fromSnap) return;
    this._plan = null; this._status = null; this._pantry = null; this._fromSnap = false; this._dataState = null; this._render();
  }
  // hides the controls for AI pictures (they are always built), also in a recipe that is open already
  _aiImagesMark() {
    const off = !!this._status && this._status.ai_images === false;
    const ai = ".ai-image, .ai-wish, .ai-proposal", at = off && this.shadowRoot && this.shadowRoot.activeElement;
    this.classList.toggle("no-ai-images", off);
    // what had the focus is hidden now: on to the next button for the picture that is shown
    const field = at && at.closest(ai) && at.closest(".image-field");
    const next = field && [...field.querySelectorAll("button")].find((b) => !b.closest(`[hidden], ${ai}`));
    if (next) next.focus({ preventScroll: true });
  }
  async _load() {
    if (!this._h) return;
    if (this._loading) { this._loadAgain = true; return; }    // asked while loading: once more afterwards (it may have changed meanwhile)
    this._loading = true; this._ts = Date.now();
    // the first look: the plan as this device saw it last time, at once – the fresh one follows a moment later
    const snapKey = this._snapKey(), snapSource = this._snapSource(), loadStart = Date.now();
    const run = this._loadRun = (this._loadRun || 0) + 1;
    let over = false, shut = null;       // over: this load has failed, a slower request of it may still say “locked”
    const refusals = fooodieShuts(snapSource);     // refusals on this page so far (does not depend on the clock)
    const days = this._days(), start = this._start, who = this._who;   // asked for exactly this period below
    const today = this._todayThere();
    // the pantry could not be read: this load is not saved as the last one
    let stockFailed = false, stockRefused = false, stockBusy = false;
    // a refusal is no missing pantry: no access (any more) – handled below like a refused plan
    // no access (any more): every saved period of this source goes – at once for each request (a refusal is never
    // hidden behind another request failing first)
    const refusal = (e) => {
      if (![401, 403].includes(Number(e && e.status))) return false;
      this._snapshot(snapSource, null);
      fooodieRefusedNow(snapSource);
      this._snapForget();
      window.dispatchEvent(new CustomEvent("fooodie-refused", { detail: snapSource }));   // other cards of this tab
      return true;
    };
    // locked (_api has taken the saved plans away): said on screen, also after another request had failed
    const locked = (e) => {
      if (!e || e.code !== "locked") return false;
      shut = e;
      if (over && run === this._loadRun) this._loadFailed(e);
      return true;
    };
    const ask = (path) => this._api(path).catch((e) => { refusal(e); locked(e); throw e; });
    // the pantry refused (401/403) while the plan is allowed: a device not confirmed yet may read the plan but not
    // the pantry (“listed users only”) – no pantry for it, not a refusal of the plan. A plan whose access ended is
    // refused itself (handled in ask). Any other failure: the pantry is away a moment – this load is not saved.
    // A pantry on screen goes at once, and so do the saved copies of every period of this source (they may hold the
    // pantry from an earlier load) – also when the plan fails this time; a complete load saves it again without the pantry
    const stockMissing = (e) => {
      stockBusy = Number(e && e.status) === 429;
      if (locked(e) || ![401, 403].includes(Number(e && e.status))) { stockFailed = true; return null; }
      stockRefused = true;
      this._snapshot(snapSource, null);
      if (this._pantry) { this._pantry = null; this._render(); }
      return null;
    };
    if (!this._plan && !this._snapTried) {
      this._snapTried = true;
      const snap = this._snapshot(snapKey);
      if (snap) {
        try {
          // when it is put on screen, and after how many refusals on this page
          [this._plan, this._status, this._pantry] = JSON.parse(snap); this._dataState = snap;
          this._fromSnap = Date.now(); this._snapRefusals = fooodieShuts(snapSource);
          this._aiImagesMark();
          this._render();
        }
        catch (e) {                                       // a saved plan this version cannot show: forgotten, loaded fresh
          this._plan = this._status = this._pantry = null; this._dataState = null; this._fromSnap = false; this._snapshot(snapKey, null);
        }
      }
    }
    try {
      await this._deviceConfirm();               // device keys of earlier versions are removed before the first request
      let [p, s, v] = await Promise.all([ask(`plan?days=${days}${start ? "&start=" + start : ""}${who ? "&who=" + encodeURIComponent(who) : ""}`), ask("status"),
        this._status && this._status.pantry === false ? null : this._api("stock").catch(stockMissing)]);   // pantry off: not asked
      if (s && s.pantry === false) { v = null; stockFailed = false; }   // no pantry at all: nothing is missing      // pantry switched off in the app settings
      else if (v === null && this._status && this._status.pantry === false) v = await this._api("stock").catch(stockMissing);   // switched on meanwhile
      if (!(s && s.pantry === false) && (!v || typeof v !== "object")) {       // an empty answer: no pantry read
        v = null;
        stockFailed = stockFailed || !stockRefused;
      }
      // a refusal of this source that came later than this load began (another card's answer): this answer may be from
      // before access ended – neither shown nor saved; the next load asks again
      if (fooodieShuts(snapSource) !== refusals || fooodieShutAt(snapSource) >= loadStart) {
        this._loading = false; this._render(); this._loadAgain = true; this._loadSoon(); return;
      }
      const state = JSON.stringify([p, s, v]);
      const same = state === this._dataState && !this._error;      // not this._state – that is the import progress display
      this._plan = p; this._status = s; this._pantry = v; this._error = null; this._refused = false;
      if (stockFailed && stockBusy) this._loadLater(); else this._busyTries = 0;
      this._locked = this._noAccess = false; this._next = null; this._dataState = state;
      this._fromSnap = false;                    // fresh on screen now: a later refusal elsewhere no longer takes it away
      this._loadedFrom = { at: loadStart, locks: fooodieRefusals("locked:" + snapSource) };        // (a lock does)
      // only for the source, period and language it was asked of (one changed meanwhile: not saved – its texts may differ)
      // an incomplete load keeps the saved copy, and a plan that begins on another day is not saved under this one
      const first = !start && p && p.days && p.days[0] ? p.days[0].date : today;
      if (!stockFailed && first === today && snapSource === this._snapSource() && snapKey === this._snapKey()) {
        this._snapshot(snapKey, state, loadStart);
      }
      if (p) {                                   // (an older Fooodie does not say it: this browser's own day again)
        const offset = JSON.stringify(p.utc_offset ?? null);
        try { localStorage.setItem("fooodie_utc_offset", offset); } catch (e) { /* no storage */ }
      }
      this._aiImagesMark();
      this.classList.toggle("no-ai", !!s && s.ai === false);   // no AI set up: its buttons (suggest, translate) are hidden
      this._loading = false;
      if (!same) this._render();
      for (const look of this._marksOpen || []) look();
      this._searchSoon();                        // a day the AI searches a recipe for: look again soon, not in 2 minutes
      if (s && s.timers) this._timersWatch();     // kitchen timers running (also set on another device): show them here
      await this._trLoad();
      if (s && s.setup && this._c.direct && !this._setupShown && !this._busy()) {
        this._setupShown = true;             // first start: guided setup (HA administrators only)
        this._show("setup");
        this._loadSoon();
        return;
      }
      this._welcomeCheck().then(() => this._newsCheck());
      this._tapCheck();
      this._votesCheck();
      this._loadSoon();                          // a refresh asked for meanwhile: now that this one is through
      return;
    } catch (e) {
      over = true;
      refusal(e);                                // also when it came from elsewhere (the device check)
      await this._loadFailed(shut || e);
      if (Number(e && e.status) === 429) this._loadLater();
    }
    this._loading = false; this._loadSoon();
    this._searchSoon();                          // a failed look while the AI searches: try again soon all the same
    // first visit: the page says so in the language of this person
    if (this._locked || this._noAccess) await this._trLoad();
  }
  // locked: no saved plan of this source stays. A saved period's key goes on with its number of days; how far somebody
  // cooked (“cooking:”, “cookend”) is kept
  _snapLocked(source) {
    for (let digit = 1; digit < 10; digit++) this._snapshot(source + digit, null);
    fooodieRefusedNow("locked:" + source);         // a load that began before this neither shows nor saves its plan
    window.dispatchEvent(new CustomEvent("fooodie-refused", { detail: "locked:" + source }));
  }
  // locked, says the answer to another request, card or tab: the plan goes at once, and the card asks again (unless it
  // is just doing so). Also a plan from a newer load: a late answer does not tell when the lock began, and in doubt
  // nothing is shown until Fooodie says that it is open
  _lockHeard() {
    this._plan = this._pantry = this._dataState = this._loadedFrom = null; this._fromSnap = false; this._render();
    if (!this._loading) this._load();
  }
  // what the card shows after a load that failed
  async _loadFailed(e) {
    this._error = String(e.message || e); this._dataState = null;
    this._refused = Number(e && e.status) === 403;
    this._noAccess = !!e && e.code === "no_access";
    this._locked = !!e && e.code === "locked";
    if (this._locked) this._plan = null;           // nobody's rights are known: no plan on screen
    if (!this._locked && !this._noAccess) this._next = null;
    else if (this._c.direct) { this._render(); this._next = await this._wayOut(); }
    this._render();
  }
  // too many requests at once (opened with cooking mode going on, or twice in a row): again in a moment, not only in
  // 2 minutes – three times, then as usual
  _loadLater() {
    this._busyTries = (this._busyTries || 0) + 1;
    if (this._busyTries > 3) return;
    clearTimeout(this._busyClock);
    this._busyClock = setTimeout(() => { if (this.isConnected && !document.hidden) this._load(); }, 3e3);
  }
  _loadSoon() { if (this._loadAgain) { this._loadAgain = false; this._ts = 0; setTimeout(() => this._load(), 0); } }
  // ---------- swipe vote: cards you have not said anything about yet
  // translation into the Home Assistant language (made by the AI, see Settings → Language)
  async _trLoad(fresh) {
    const there = (this._status && this._status.languages) || [];
    // shipped languages are always available; English and German are built in – no texts to fetch
    const all = window.__fooodieLanguages = [...new Set(["en", "de", "es", "fr", "it", "nl", ...there])];
    const tr = window.__fooodieTr = window.__fooodieTr || {};
    const want = fooodieLanguage(this._h, (c) => all.includes(c));   // only the one this person sees (about 100 KB each)
    let loaded = false;
    if (want !== "en" && want !== "de" && (!tr[want] || fresh)) {
      try { tr[want] = (await this._api(`language/${want}`)).texts || {}; loaded = true; } catch (e) { /* later */ }
    }
    this._trMissing = want !== "en" && want !== "de" && !tr[want];     // what opens by itself once waits for its language
    if (!loaded) return;
    const old = FOOODIE_LANGUAGE; FOOODIE_LANGUAGE = fooodieLanguage(this._h);
    if (old !== FOOODIE_LANGUAGE || fresh) { this._rz = null; this._rcache = {}; this._fl = null; this._ts = 0; this._render(); this._load(); }
    else this._render();
  }
  // may this card open something for the person, and ask them for votes?
  get _asks() { return this._may && !["tv", "calendar", "compact"].includes(this._c.size); }
  // what a tapped notification asked for; a dialog or the cooking mode is left alone: once it is closed, it comes (_to)
  _tapCheck() {
    if (!this._asks) return;
    if (this.shadowRoot.querySelector(".level .swipe")) fooodieTakeParam("vote");       // it is open already
    this._tapWaits = this._busy();
    if (this._tapWaits) return;
    if (fooodieTakeParam("missing")) {               // to mark “I still have it”
      this._show("missing");
      this._tapWaits = !!this._voteTapped;           // a vote tapped as well comes after it
      return;
    }
    if (!fooodieTakeParam("vote") && !this._voteTapped) return;
    this._voteTapped = false;
    this._votesShow(true);
  }
  // the dishes this person has not voted on yet; the number stays when a newer look came meanwhile
  async _votesLoad() {
    const look = this._votesLook = (this._votesLook || 0) + 1;
    let open, before;
    do {                                 // an answer from before a vote would bring that dish back: ask again
      before = fooodiePlanChanges;
      open = await _withDeadline(this._api(`poll?who=${encodeURIComponent(this._who)}`), 60e3);
      if (!Array.isArray((open || {}).cards)) throw new Error(T("no response"));      // (an empty page of a proxy)
    } while (before !== fooodiePlanChanges);
    if (look === this._votesLook) this._votesNow(open.cards);
    return open;
  }
  _votesNow(cards) {
    this._votes = cards;
    const hint = this.shadowRoot.querySelector(".votes-hint");
    if (!hint) return;
    const held = hint === this.shadowRoot.activeElement;
    this._votesFill(hint);
    if (held && hint.hidden) this.shadowRoot.querySelector(".toggle .on")?.focus({ preventScroll: true });
  }
  _votesFill(hint) {
    const open = (this._votes || []).length;
    hint.hidden = !open; hint.textContent = T`Vote (${open})`;
  }
  // one check at a time: the one under way asks again by itself after a change
  async _votesCheck() {
    if (!this._asks || this._kiosk() || this._votesChecks) return;
    this._votesChecks = true;
    for (let before; before !== fooodiePlanChanges;) {              // failed, and a change came meanwhile: once more
      before = fooodiePlanChanges;
      try { await this._votesLoad(); break; } catch (e) { /* the number stays until the next look */ }
    }
    this._votesChecks = false;
  }
  // the voting window: only when its hint or a notification (tapped) was tapped
  async _votesShow(tapped = false) {
    const from = tapped ? undefined : this._asking();
    if (!tapped) this._viewAsked();
    const same = this._sameView(), page = fooodieCook(), starts = page.starts;
    const open = await this._run(() => this._votesLoad(), false);
    // the person went on to something else meanwhile, or tapped a cooking mode that still loads its recipe
    if (!open || (!tapped && (!same() || starts !== page.starts))) return;
    if (tapped ? this._busy() : this._cookElsewhere()) {             // the notification waits until that is closed
      if (tapped && !this.shadowRoot.querySelector(".level .swipe")) this._voteTapped = this._tapWaits = true;
      return;
    }
    if (open.cards.length) await this._show("swipe", open, from);
    else this._message(T("You have voted on everything."));
  }
  // the voting window was closed
  async _votesDone() {
    if (!this._voted) return;
    this._voted = false; this._ts = 0;
    await this._load(); this._votesEverywhere();
  }
  // a vote of the voting window (it may settle its day: another dish of that day no longer waits, either)
  _votesChanged(closed) {
    fooodiePlanChanges++; this._voted = true;
    if (closed) this._votesDone(); else this._votesEverywhere();
  }
  // which dishes still wait for a vote: this card and every other one on the page ask anew
  _votesEverywhere() { for (const c of new Set([this, ...this._timerPage().cards])) c._votesCheck(); }
  async _pollSend() {
    const [a] = this._dayName(this._plan.days[0].date), [b] = this._dayName(this._plan.days[this._plan.days.length - 1].date);
    if (!confirm(T`Send the plan ${a} to ${b} out for a vote? Everyone else gets a notification on their phone.`)) return;
    const r = await this._run(() => this._api("poll", { start: this._plan.days[0].date, days: this._days() }));
    if (r) this._message(r.notified && r.notified.length
      ? T`Sent to ${r.notified.map((n) => this._before(n)).join(", ")}` : T("Put up for a vote (no phones set up)"));
  }

  // afterwards: fn changes the plan (a vote, a dish …), which is loaded anew then
  async _run(fn, afterwards = true) {
    try {
      let r;
      // also without an answer, or when only its first step went through: something may be stored all the same
      try { r = await fn(); } finally { if (afterwards) fooodiePlanChanges++; }
      if (afterwards) { this._ts = 0; await this._load(); }
      return r;
    }
    catch (e) { this._message(String(e.message || e), true); return null; }
    finally { if (afterwards) this._votesEverywhere(); }      // after the plan: not all requests at once
  }
  _message(text, error, ms) {
    this.shadowRoot.querySelectorAll(".toast").forEach((x) => x.remove());      // one message at a time, never a stack
    const m = this._el("div", "toast" + (error ? " red" : ""), text);
    m.setAttribute("role", error ? "alert" : "status");
    // long messages stay longer (about 60 ms a character, up to 12 s); ms Infinity: a “… running” message that stays
    // until its caller removes it or the next message replaces it
    this.shadowRoot.append(m);
    if (ms !== Infinity) setTimeout(() => m.remove(), ms || Math.min(12000, Math.max(error ? 6000 : 3500, String(text).length * 60)));
    return m;
  }

  // ---------- pictures: sidebar and http dashboard directly from the app, otherwise (https) via HA as data: URL
  _image(id, el, large, v = 1) {
    const file = `${id}${large ? "" : "_small"}.jpg?v=${v}`;     // v = picture version: new picture -> new address
    if (this._c.direct && !this._int) { el.src = `${this._c.direct}/image/${file}`; return; }
    const ingress = !this._int && this._c.ingress !== false && _ingressState().base;   // through Ingress: the session cookie goes along
    if (ingress) {
      const gaveUp = el.onerror;                 // the session cookie lapsed before the picture loaded: once through the
      el.onerror = () => {                       // API, which renews the session; only then the caller's own error handling
        el.onerror = gaveUp;
        this._api(`image64/${id}`).then((r) => { if (r && r.image) el.src = r.image; else if (gaveUp) gaveUp(); })
          .catch(() => { if (gaveUp) gaveUp(); });
      };
      el.src = `${ingress}image/${file}`;
      return;
    }
    if (location.protocol === "http:" && this._c.base) { el.src = `${this._c.base}/image/${file}`; return; }
    const key = `${id}:${v}`;
    if (this._images[key]) { el.src = this._images[key]; return; }
    this._whenSeen(el, () => {                     // fetched only when it comes near the screen: a long list asks for a few
      if (this._images[key]) { el.src = this._images[key]; return; }
      const running = window.__fooodieImagesLoad = window.__fooodieImagesLoad || {};    // fetch the same picture only once at a time
      if (!running[key]) running[key] = this._api(`image64/${id}`).then((r) => { if (r && r.image) this._images[key] = r.image; return r && r.image; })
        .finally(() => { delete running[key]; });
      running[key].then((b) => { if (b) el.src = b; else el.remove(); }).catch(() => el.remove());
    });
  }
  // runs fn once el is within 400px of the screen; without IntersectionObserver at once. A picture in a box that
  // scrolls of its own (a dialog's list, a column) counts as near once it is within 400px of that box AND the box is
  // within 400px of the screen: one observer per such box, one for the page that watches the boxes and the pictures
  // outside any. A picture whose list is not on the page yet waits with the page's observer and gets its box once the
  // list is attached (checked for up to 30 frames). Every 30 s a sweep lets go of pictures that were off the page at
  // two sweeps in a row (their view was drawn again) and gives the others the box they scroll in now; a list still
  // being built is never swept, as sweeps run only after it.
  _whenSeen(el, fn) {
    const IO = window.IntersectionObserver;
    if (typeof IO !== "function") return fn();
    const w = window.__fooodieSeen = window.__fooodieSeen
      || { watched: new Set(), timer: null, page: null, boxes: new Map(), waiting: new Set(), frame: 0, tries: 0 };
    const drop = (x) => {                          // x no longer watched by any observer
      const box = x.__fooodieBox;
      if (box === null) w.page.unobserve(x);
      else if (box) {
        const b = w.boxes.get(box);
        b.io.unobserve(x); b.pictures.delete(x);
        if (!b.pictures.size) { b.io.disconnect(); w.page.unobserve(box); w.boxes.delete(box); delete box.__fooodieNear; }
      }
      delete x.__fooodieBox; delete x.__fooodieIn;
    };
    const fire = (x) => {
      drop(x); w.watched.delete(x); w.waiting.delete(x);
      const f = x.__fooodieSeen; delete x.__fooodieSeen; f();
    };
    w.page = w.page || new IO((entries) => {
      for (const e of entries) {
        const t = e.target, b = w.boxes.get(t);
        if (b) { t.__fooodieNear = e.isIntersecting; if (e.isIntersecting) [...b.pictures].filter((x) => x.__fooodieIn).forEach(fire); }
        else if (e.isIntersecting && w.watched.has(t) && t.__fooodieBox === null) fire(t);
      }
    }, { rootMargin: "400px" });
    const scroller = (x) => {    // nearest ancestor that really scrolls (the card grown to its content does not), across shadow roots
      for (let p = x.parentElement || (x.parentNode && x.parentNode.host); p; p = p.parentElement || (p.parentNode && p.parentNode.host)) {
        const st = getComputedStyle(p);
        if ((/(auto|scroll)/.test(st.overflowY) && p.scrollHeight > p.clientHeight + 1)
          || (/(auto|scroll)/.test(st.overflowX) && p.scrollWidth > p.clientWidth + 1)) return p;
        if (st.position === "fixed") return null;  // a fixed overlay sits in the screen, not in the boxes around it
      }
      return null;
    };
    const watch = (x, box) => {
      if (x.__fooodieBox === box) return;
      drop(x); x.__fooodieBox = box;
      if (!box) return w.page.observe(x);
      if (!w.boxes.has(box)) {
        w.boxes.set(box, { pictures: new Set(), io: new IO((entries) => {
          for (const e of entries) {
            const y = e.target;
            if (!w.watched.has(y) || y.__fooodieBox !== box) continue;   // a report from before it moved to another box
            y.__fooodieIn = e.isIntersecting;
            if (e.isIntersecting && box.__fooodieNear) fire(y);
          }
        }, { root: box, rootMargin: "400px" }) });
        w.page.observe(box);
      }
      const b = w.boxes.get(box); b.pictures.add(x); b.io.observe(x);
    };
    const frame = () => {
      w.frame = 0; w.tries += 1;
      for (const x of w.waiting) {
        if (!w.watched.has(x)) w.waiting.delete(x);
        else if (x.isConnected) { w.waiting.delete(x); watch(x, scroller(x)); }
      }
      if (w.waiting.size && w.tries < 30) w.frame = requestAnimationFrame(frame);
      else { w.waiting.clear(); w.tries = 0; }
    };
    const sweep = () => {
      for (const x of w.watched) {
        if (x.isConnected) { x.__fooodieGone = false; watch(x, scroller(x)); }   // moved to another scrolling box: its box now
        else if (x.__fooodieGone) { drop(x); w.watched.delete(x); w.waiting.delete(x); }   // keeps fn: its card may come back
        else x.__fooodieGone = true;
      }
      w.timer = w.watched.size ? setTimeout(sweep, 30000) : null;
    };
    if (!w.timer) w.timer = setTimeout(sweep, 30000);
    el.__fooodieSeen = fn; w.watched.add(el);
    if (el.isConnected) return watch(el, scroller(el));
    watch(el, null);
    if (typeof requestAnimationFrame !== "function") return;
    w.waiting.add(el); w.tries = 0;
    if (!w.frame) w.frame = requestAnimationFrame(frame);
  }
  // steps as shown: Fooodie sends long stored steps split into parts (view_steps); origin = index of the stored step,
  // its picture and notes belong to it. Older Fooodie versions send no view – then the stored steps as they are.
  _recipeSteps(r) {
    const vs = r.view_steps;
    if (Array.isArray(vs) && vs.length && Array.isArray(r.view_origin) && r.view_origin.length === vs.length) {
      return { steps: vs, origin: r.view_origin, mapping: r.view_ingredients || vs.map(() => []),
        components: Array.isArray(r.view_components) && r.view_components.length === vs.length ? r.view_components : vs.map(() => []),
        tips: Array.isArray(r.view_tips) && r.view_tips.length === vs.length ? r.view_tips : vs.map(() => []) };
    }
    const steps = r.steps || [];
    return { steps, origin: steps.map((_, i) => i), mapping: r.step_ingredients || steps.map(() => []), components: steps.map(() => []),
      tips: steps.map(() => []) };
  }
  // the tips of a step (“TIPP: nicht zu oft wenden” of the recipe page): closed, to open with a tap – no step of their own
  _stepTips(tips) {
    const out = [];
    for (const x of tips || []) {
      const d = this._el("details", "step-tip");
      d.append(this._el("summary", null, T("ⓘ Tip")), this._el("div", null, x));
      d.addEventListener("click", (e) => e.stopPropagation());   // opening it does not tap the step
      out.push(d);
    }
    return out;
  }
  _stepImage(r, i, fallback) {
    const v = (r.step_images || [])[i];
    if (v) { const b = this._el("div", "s-image"); const img = this._el("img"); img.alt = ""; img.loading = "lazy"; img.onerror = () => b.remove(); this._image(`${r.id}_s${i}`, img, true, v); b.append(img); return b; }
    if (fallback && r.image) { const b = this._el("div", "s-image recipe-photo"); const img = this._el("img"); img.alt = ""; img.loading = "lazy"; img.onerror = () => b.remove(); this._image(r.id, img, true, r.image); b.append(img); return b; }
    return null;
  }
  // ⭐ 1–5: your own rating for a dish on a day (the same star again = withdraw)
  _stars(recipeId, date, my, afterwards) {
    const w = this._el("div", "stars"), all = [];
    w.setAttribute("role", "group"); w.setAttribute("aria-label", T("Your rating"));
    let mine = my || 0, busy = false, wanted = null, sent = 0;
    const paint = () => all.forEach((b, i) => {
      b.textContent = i < mine ? "★" : "☆"; b.className = "star" + (i < mine ? " on" : "");
      b.setAttribute("aria-pressed", String(i + 1 === mine));
    });
    // every view of this person on the page shows what is saved now
    const tell = (page, source, saved, loud) => {
      const rating = saved.rating;
      mine = saved.stars; paint();                            // (another card may have saved one meanwhile)
      if (loud) this._message(mine ? T`${mine} ★ saved` : T("Rating removed"));
      if (afterwards) afterwards(rating);
      this._rated(recipeId, rating, { stars: mine, date });
      for (const c of page.cards) {
        if (c === this || !c.isConnected || !c._h || c._snapSource() !== source) continue;
        c._rated(recipeId, rating, { stars: mine, date });
      }
    };
    // one request after the other; of taps made meanwhile the last one counts
    const send = async (n) => {
      const page = this._timerPage(), source = this._snapSource(), key = [source, recipeId, date].join("|");
      const tap = { star: n, number: ++page.ratings };
      if (busy) { wanted = n === sent ? null : tap; return; }    // tapped twice: the star being saved is not taken back
      busy = true; wanted = tap;
      const saved = page.rated.get(key) || { number: 0, line: Promise.resolve() };
      page.rated.set(key, saved);
      const before = saved.number, late = () => { if (!busy) tell(page, source, saved, true); };
      let last;
      while (wanted) {
        const { star, number } = wanted, stars = star === mine ? 0 : star;
        sent = star; wanted = null;
        const order = { page: page.name, number };
        last = await this._rateInTurn(saved, { recipe_id: recipeId, date, stars, order }, late);
        if (last) { mine = saved.stars; paint(); } else if (last === null) wanted = null;
      }
      busy = false;
      if (last === undefined) this._message(T("Fooodie gave no answer."), true);
      if (saved.number !== before) tell(page, source, saved, last === saved.rating);       // (else an error is shown)
    };
    w.fooodieRated = (id, now) => { if (id === recipeId && now.date === date && !busy) { mine = now.stars; paint(); } };
    for (let n = 1; n <= 5; n++) {
      const b = this._button("☆", () => { send(n); }, "star");
      b.title = T("{0} of 5 stars", n); b.setAttribute("aria-label", b.title);
      this._kept(`stars:${recipeId}:${date}:${n}`, b);
      all.push(b); w.append(b);
    }
    paint();
    return w;
  }
  // Send a rating when those before it (saved.line, of all cards of the page) are answered, and keep it in saved
  // unless a newer one is there. -> the recipe's rating; null: refused (the error is shown); undefined: no answer for
  // 20 seconds – the next one goes then, and Fooodie knows by the number which is newer. late(): answered after all
  _rateInTurn(saved, data, late) {
    return saved.line = saved.line.then(async () => {
      let waiting = true;
      // refused after “no answer” was said: not reported a second time, over what was saved since
      const ask = () => this._api("rating", data).catch((e) => { if (waiting) throw e; return null; });
      const answer = this._run(ask, false).then((x) => {
        if (!x || data.order.number < saved.number) return x;
        Object.assign(saved, { number: data.order.number, rating: x, stars: x.stars ?? data.stars });
        if (!waiting) late();
        return x;
      });
      const x = await _withDeadline(answer, 20000).catch(() => undefined);
      waiting = false;
      return x;
    });
  }
  // a rating was saved, here or in another card of the page: every view that shows it. rating: the recipe's as Fooodie
  // answered it, mine: the stars just given and their day
  _rated(recipeId, rating, mine) {
    if (this._cookRecipe && this._cookRecipe.id === recipeId) this._cookRecipe.rating = rating;
    // the row in a recipe open here or below this view: on the same day, also when it was just taken back
    this.shadowRoot.querySelectorAll(".rate").forEach((row) => row.fooodieRated?.(recipeId, { ...rating, mine }));
    this.shadowRoot.querySelectorAll(".stars").forEach((w) => w.fooodieRated?.(recipeId, mine));
    this._rz = null; this._dataState = null;             // the average on the tile, too
    this._recipeChanged(recipeId);
    this._ts = 0; this._load();
  }
  // the stars at the end of the cooking mode: for the day it is cooked for, otherwise today; r keeps them when the page is drawn again
  _doneStars(r, date) {
    const day = date || this._iso(new Date()), given = (r.rating || {}).mine;
    const mine = given && given.date === day ? given.stars
      : date && this._plan ? ((this._plan.days.find((x) => x.date === date) || {}).my_stars || {})[r.id] : null;
    return this._stars(r.id, day, mine, (x) => { r.rating = x; });
  }
  // the rating in the opened recipe: your last one (tapped here it is changed, without one it counts for today), and the average of all
  _rating(r) {
    const v = r.rating;
    if (!r.id || !v || r.status === "preview" || !this._may && !v.count) return null;
    const row = this._el("div", "row rate"), mine = v.mine || { stars: 0, date: this._iso(new Date()) };
    if (this._may) row.append(this._el("span", "small", T("Your rating")), this._stars(r.id, mine.date, mine.stars));
    // alone it would only repeat your own stars
    if (v.count > (this._may && mine.stars ? 1 : 0)) {
      row.append(this._el("span", "small", T("Average: {0} ★ ({1})", Number(v.average).toLocaleString(fooodieLocale()), v.count)));
    }
    row.fooodieRated = (id, rating) => {
      if (id !== r.id) return;
      r.rating = rating;
      const focused = [...row.querySelectorAll(".star")].indexOf(this.shadowRoot.activeElement);
      const fresh = this._rating(r);
      if (!fresh) { row.remove(); return; }               // no longer allowed to plan, and nobody has rated it
      row.replaceWith(fresh);
      const star = fresh.querySelectorAll(".star")[focused];
      if (star) star.focus({ preventScroll: true });
    };
    return row;
  }
  _imageBox(r, cls = "image", large = false) {
    const b = this._el("div", cls);
    b.append(this._el("span", "placeholder", (r && r.emoji) || "🍽"));
    if (r && r.image) { const img = this._el("img"); img.alt = ""; img.loading = "lazy"; img.onerror = () => img.remove(); this._image(r.recipe_id || r.id, img, large, r.image); b.append(img); }
    return b;
  }

  // segment buttons in glass style instead of <select>: returns an element with .value, calls onChange(value)
  // Glass drop-down list instead of a native <select>: looks like the other fields, opens a glass list, keyboard (arrows,
  // Home/End, Enter/Space, Esc, typing jumps) and screen readers (listbox/option). For the code it behaves like a <select>:
  // .value, .options, .selectedIndex, append(<option>), a "change" event. An option's data-label is shown on the button.
  _gselect(cls) {
    const w = this._el("div", "gsel " + (cls || ""));
    const model = document.createElement("select");                 // only the data, never shown
    const btn = this._el("button", "gsel-btn"); btn.type = "button";
    btn.setAttribute("aria-haspopup", "listbox"); btn.setAttribute("aria-expanded", "false");
    const label = this._el("span", "gsel-label"); const chev = this._el("span", "gsel-chev"); chev.setAttribute("aria-hidden", "true");
    btn.append(label, chev);
    const list = this._el("div", "gsel-list"); list.setAttribute("role", "listbox"); list.tabIndex = -1;
    const id = "gsel" + Math.random().toString(36).slice(2, 9);
    let active = -1, typed = "", typedTs = 0, closer = null;
    const text = (o) => (o ? o.dataset.label || o.textContent : "");
    const sync = () => {
      label.textContent = text(model.options[model.selectedIndex]);
      const name = w.getAttribute("aria-label") || w.title || "";
      btn.setAttribute("aria-label", name ? `${name}: ${label.textContent}` : label.textContent);
    };
    const mark = () => list.querySelectorAll("[role=option]").forEach((e, i) => {
      e.classList.toggle("active", i === active);
      if (i === active) { list.setAttribute("aria-activedescendant", e.id); e.scrollIntoView({ block: "nearest" }); }
    });
    const close = (focus) => {
      if (!list.isConnected) { if (closer) { closer(); closer = null; } return; }   // gone with its window: listeners too
      list.remove(); btn.setAttribute("aria-expanded", "false"); w.classList.remove("open");
      if (closer) { closer(); closer = null; }
      if (focus) btn.focus();
    };
    const pick = (i) => {
      if (i >= 0 && i !== model.selectedIndex) { model.selectedIndex = i; sync(); w.dispatchEvent(new Event("change")); }
      close(true);
    };
    const jump = (key) => {                      // typing jumps to the next entry starting with these letters
      const now = Date.now(); typed = (now - typedTs < 700 ? typed : "") + key.toLowerCase(); typedTs = now;
      const opts = [...model.options];
      const from = list.isConnected ? active : model.selectedIndex;
      const order = opts.map((_o, i) => (from + 1 + i) % opts.length).concat(from >= 0 ? [from] : []);
      const hit = order.find((i) => text(opts[i]).toLowerCase().startsWith(typed)) ?? order.find((i) => text(opts[i]).toLowerCase().includes(typed));
      return hit === undefined ? -1 : hit;
    };
    const open = () => {
      if (list.isConnected || model.disabled) return;
      list.replaceChildren();
      [...model.options].forEach((o, i) => {
        const e = this._el("div", "gsel-option", o.textContent);
        e.id = `${id}-${i}`; e.setAttribute("role", "option"); e.setAttribute("aria-selected", String(i === model.selectedIndex));
        if (i === model.selectedIndex) e.classList.add("on");
        e.addEventListener("pointerdown", (x) => x.preventDefault());           // keep the focus in the list
        e.addEventListener("click", () => pick(i));
        list.append(e);
      });
      // in a window or the timer sheet: goes with it when that closes (also by voice or a late answer)
      (w.closest(".hg, .cook-sheet") || this.shadowRoot).append(list);
      // cooking mode turned to landscape: the list lives in its turned frame – measured there, not on the screen
      const frame = w.closest(".cook.rotated");
      let r = btn.getBoundingClientRect(), vw = window.innerWidth, vh = window.innerHeight;
      if (frame) {
        let x = 0, y = 0;
        for (let e = btn; e && e !== frame; e = e.offsetParent) { x += e.offsetLeft; y += e.offsetTop; }
        for (let e = btn.parentElement; e && e !== frame; e = e.parentElement) { x -= e.scrollLeft; y -= e.scrollTop; }
        r = { left: x, top: y, width: btn.offsetWidth, bottom: y + btn.offsetHeight }; vw = frame.clientWidth; vh = frame.clientHeight;
      }
      const below = vh - r.bottom - 12, above = r.top - 12;
      const up = below < 180 && above > below;
      const width = Math.min(Math.max(r.width, 260), vw - 16);
      const left = Math.max(8, Math.min(r.left, vw - width - 8));
      Object.assign(list.style, { left: `${left}px`, width: `${width}px`, minWidth: "0", maxWidth: `${vw - 16}px`,
        top: up ? "" : `${Math.max(8, r.bottom + 6)}px`, bottom: up ? `${Math.max(8, vh - r.top + 6)}px` : "", maxHeight: `${Math.max(96, Math.min(320, up ? above : below))}px` });
      btn.setAttribute("aria-expanded", "true"); w.classList.add("open");
      active = Math.max(0, model.selectedIndex); mark(); list.focus({ preventScroll: true });
      const outside = (x) => { if (!x.composedPath().includes(list) && !x.composedPath().includes(btn)) close(false); };
      const away = () => close(false);
      const scroller = w.closest(".f-content");
      setTimeout(() => { this.shadowRoot.addEventListener("pointerdown", outside); document.addEventListener("pointerdown", outside); }, 0);
      window.addEventListener("resize", away); if (scroller) scroller.addEventListener("scroll", away, { passive: true });
      closer = () => { this.shadowRoot.removeEventListener("pointerdown", outside); document.removeEventListener("pointerdown", outside);
        window.removeEventListener("resize", away); if (scroller) scroller.removeEventListener("scroll", away); };
    };
    btn.addEventListener("click", () => (list.isConnected ? close(true) : open()));
    btn.addEventListener("keydown", (x) => {
      if (["ArrowDown", "ArrowUp", "Enter", " "].includes(x.key)) { x.preventDefault(); open(); }
      else if (x.key.length === 1 && /\S/.test(x.key)) { const i = jump(x.key); if (i >= 0) { model.selectedIndex = i; sync(); w.dispatchEvent(new Event("change")); } }
    });
    list.addEventListener("keydown", (x) => {
      const n = model.options.length;
      if (x.key === "ArrowDown") active = Math.min(n - 1, active + 1);
      else if (x.key === "ArrowUp") active = Math.max(0, active - 1);
      else if (x.key === "Home") active = 0;
      else if (x.key === "End") active = n - 1;
      else if (x.key === "Enter" || x.key === " ") { x.preventDefault(); pick(active); return; }
      else if (x.key === "Escape") { x.preventDefault(); x.stopPropagation(); close(true); return; }
      else if (x.key === "Tab") { x.preventDefault(); close(true); return; }   // back on its button (also inside a sheet)
      else if (x.key.length === 1 && /\S/.test(x.key)) { const i = jump(x.key); if (i >= 0) active = i; }
      else return;
      x.preventDefault(); mark();
    });
    w.append(btn);
    const add = w.append.bind(w);
    w.append = (...nodes) => { for (const o of nodes) { if (o && o.tagName === "OPTION") model.append(o); else add(o); } sync(); };
    Object.defineProperty(w, "value", { get: () => model.value, set: (v) => { model.value = v; sync(); } });
    Object.defineProperty(w, "selectedIndex", { get: () => model.selectedIndex, set: (i) => { model.selectedIndex = i; sync(); } });
    Object.defineProperty(w, "options", { get: () => model.options });
    Object.defineProperty(w, "disabled", { get: () => model.disabled, set: (v) => { model.disabled = !!v; btn.disabled = !!v; } });
    w.focus = () => btn.focus();
    w._options = (options, chosen) => {             // other choices: an open list shows the old ones, so it closes
      close(true); model.replaceChildren(...options); w.value = chosen;
    };
    return w;
  }
  // −/＋ instead of the browser's arrows; typing stays possible. onChange(number) while typing and on every tap.
  _stepper(value, min, max, onChange, label) {
    const w = this._el("div", "stepper");
    const inp = this._el("input", "input step-value"); inp.type = "text"; inp.inputMode = "numeric"; inp.value = value ?? "";
    if (label) inp.setAttribute("aria-label", label);
    const lo = min ?? -Infinity, hi = max ?? Infinity;
    const clamp = (n) => Math.min(hi, Math.max(lo, n));
    const now = () => { const n = parseInt(inp.value, 10); return Number.isNaN(n) ? (lo > -Infinity ? lo : 0) : n; };
    const minus = this._button("−", () => go(-1), "step-btn"), plus = this._button("＋", () => go(1), "step-btn");
    minus.type = plus.type = "button"; minus.setAttribute("aria-label", T("Less")); plus.setAttribute("aria-label", T("More"));
    const limits = () => { minus.disabled = now() <= lo; plus.disabled = now() >= hi; };
    const go = (d) => { const n = clamp(now() + d); inp.value = String(n); limits(); onChange(n); };
    inp.addEventListener("input", () => { inp.value = inp.value.replace(/[^0-9-]/g, ""); const n = parseInt(inp.value, 10); if (!Number.isNaN(n) && n >= lo && n <= hi) onChange(n); limits(); });
    inp.addEventListener("blur", () => { if (inp.value !== "") { const n = clamp(now()); if (String(n) !== inp.value) { inp.value = String(n); onChange(n); } } limits(); });
    inp.addEventListener("keydown", (x) => { if (x.key === "ArrowUp" || x.key === "ArrowDown") { x.preventDefault(); go(x.key === "ArrowUp" ? 1 : -1); } });
    w.append(minus, inp, plus); limits();
    return w;
  }
  // time of day hh:mm in the same style: −/＋ move by 15 minutes, typing stays possible
  _clockField(value, onChange, label) {
    const w = this._el("div", "stepper clock");
    const inp = this._el("input", "input step-value"); inp.type = "text"; inp.inputMode = "numeric"; inp.value = value || ""; inp.placeholder = "hh:mm";
    if (label) inp.setAttribute("aria-label", label);
    const parse = (t) => { const m = /^(\d{1,2}):?(\d{2})$/.exec(String(t).trim()); return m && +m[1] < 24 && +m[2] < 60 ? +m[1] * 60 + +m[2] : null; };
    const fmt = (n) => `${String(Math.floor(n / 60)).padStart(2, "0")}:${String(n % 60).padStart(2, "0")}`;
    const go = (d) => { const n = parse(inp.value) ?? 18 * 60; const x = (((Math.round(n / 15) * 15 + d) % 1440) + 1440) % 1440; inp.value = fmt(x); onChange(inp.value); };
    const minus = this._button("−", () => go(-15), "step-btn"), plus = this._button("＋", () => go(15), "step-btn");
    minus.type = plus.type = "button"; minus.setAttribute("aria-label", T("Earlier")); plus.setAttribute("aria-label", T("Later"));
    inp.addEventListener("change", () => { const n = parse(inp.value); if (n !== null) { inp.value = fmt(n); onChange(inp.value); } else inp.value = value || ""; });
    inp.addEventListener("keydown", (x) => { if (x.key === "ArrowUp" || x.key === "ArrowDown") { x.preventDefault(); go(x.key === "ArrowUp" ? 15 : -15); } });
    w.append(minus, inp, plus);
    return w;
  }
  _segment(options, value, atChange) {
    const at = this._el("div", "toggle");
    at.value = value;
    at.choose = (w) => {
      at.value = w;
      buttons.forEach((k) => k.classList.toggle("on", k.dataset.w === w));
    };
    const buttons = options.map(([w, text, long]) => {
      const b = this._button(text, () => { at.choose(w); if (atChange) atChange(w); },
        "seg" + (w === value ? " on" : ""));
      b.dataset.w = w;
      if (long) { b.title = long; b.setAttribute("aria-label", long); }      // short label on the button, full text for tooltip and screen reader
      return b;
    });
    at.append(...buttons);
    return at;
  }
  _el(t, c, x) { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; }
  _buttonBusy(button, on) {
    if (on) { button.dataset.busy = "1"; button.setAttribute("aria-busy", "true"); }
    else { delete button.dataset.busy; button.removeAttribute("aria-busy"); }
  }
  _button(text, fn, cls = "button") {
    const b = this._el("button", cls, text);
    b.addEventListener("click", (e) => {
      e.stopPropagation();
      if (b.dataset.busy) return;               // impatient taps: one request at a time per button
      const r = fn();
      if (r && typeof r.then === "function") {
        this._buttonBusy(b, true);
        const done = () => this._buttonBusy(b, false);
        r.then(done, done);
      }
    });
    if (text === "✕" || text === "–") b.setAttribute("aria-label", text === "✕" ? T("Close") : T("Minimize"));   // symbol without a name for screen readers
    return b;
  }
  _iso(d) { return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; }
  _dayName(iso) {
    const h = this._iso(new Date()), m = this._iso(new Date(Date.now() + 864e5));
    const d = new Date(iso + "T12:00");
    return [iso === h ? T("Today") : iso === m ? T("Tomorrow") : d.toLocaleDateString(fooodieLocale(), { weekday: "long" }), d.toLocaleDateString(fooodieLocale(), { day: "numeric", month: "long" })];
  }
  _sidebar() {
    const to = fooodiePanelPath((this._h && this._h.panels) || {}, this._int);   // Gemini 1.5: no fixed old address
    if (!to) { this._message(T("Fooodie is not in the sidebar."), true); return; }
    history.pushState(null, "", to);
    window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
  }

  // ---------- main view
  _render() {
    if (this._view === "pantry" && !this._pantryOn()) this._view = "week";
    if (!this.shadowRoot) return;
    const k = this.shadowRoot.querySelector(".card"), at = this.shadowRoot.activeElement;
    const held = at && k.contains(at) ? [at.dataset?.keep, `day:${at.closest("[data-date]")?.dataset.date}`] : [];
    this._draw(k);
    this._keepFocus(k, held);
  }
  // the keyboard goes on at the first of these marks (_kept) that is still there: the very same control, else its day.
  // Never at one that only looks alike or took its place – Enter, pressed again, would meet another dish
  _keepFocus(k, marks) {
    if (!marks.length) return;
    if (marks[0] === "votes") marks.push(`view:${this._view || "week"}`);        // the hint goes with the last vote
    const now = [...k.querySelectorAll("[data-keep]")].filter((x) => !x.hidden);
    marks.map((mark) => now.find((x) => x.dataset.keep === mark)).find(Boolean)?.focus({ preventScroll: true });
  }
  // a control the keyboard finds again when the plan is drawn anew by itself: marked by what it does, and to what
  _kept(mark, control) { control.dataset.keep = mark; return control; }
  _draw(k) {
    const oldRight = k.querySelector(".column.right"), memTop = k.scrollTop;
    const memRight = oldRight && oldRight.dataset.date === String(this._pending) ? oldRight.scrollTop : 0;
    // while it is drawn anew the card keeps its height: an empty card for a moment let the page jump to the top
    if (!this._wide && k.offsetHeight) {
      k.style.minHeight = k.offsetHeight + "px";
      requestAnimationFrame(() => { k.style.minHeight = ""; });
    }
    k.replaceChildren();
    k.className = `card g-${this._c.size}${this._wide ? " wide" : ""}`;
    if (this._error && !this._plan && this._refused) {          // the server's 403, in any language (Gemini 4.1)
      const b = this._el("div", "empty closed"); b.append(this._el("div", "i-symbol", "🔒"), this._el("h3", null, T("No access to Fooodie")),
        this._el("div", "small", T("An admin can add you in the app settings (voters or read_only).")),
        ...(this._next === "people" ? [this._button(T("Enter the people"), () => this._show("setup"), "button")] : []),
        ...(this._noAccess || this._error === T("No access to Fooodie – please ask an admin.") ? [] : [this._el("div", "small", this._error)]));   // the server's own reason (a device not confirmed, an unknown name …)
      k.append(b); return;
    }
    if (this._error && !this._plan && this._locked) {
      const b = this._el("div", "empty closed");
      b.append(this._el("div", "i-symbol", "🔒"), this._el("div", null, this._error));
      const next = { anew: [T("Set up the settings anew"), "anew"],
        people: [T("Enter the people"), "setup"] }[this._next];
      if (next) b.append(this._button(next[0], () => this._show(next[1]), "button"));
      k.append(b); return;
    }
    if (this._error && !this._plan) { k.append(this._el("div", "empty", T("Fooodie not reachable: ") + this._error)); return; }
    if (!this._plan) { k.append(this._el("div", "empty", T("Loading meal plan …"))); return; }
    // allergies that cannot be checked (Codex 1): always open, in every size (calendar and TV too – Copilot), not folded
    for (const h of AppleFooodieCard.splitHints(this._plan.hints)[0]) k.append(this._el("div", "hints", "⚠︎ " + h.text));
    if (this._c.size === "calendar") { this._calendar(k); return; }
    if (this._c.size === "tv") { this._tvView(k); return; }
    const compact = this._c.size === "compact";
    k.append(this._header(compact));
    if (!compact && this._view === "recipes") { k.append(this._recipesView()); return; }
    if (!compact && this._view === "pantry" && this._pantryOn()) { k.append(this._pantryView()); return; }
    if (!compact && this._roundActive) {
      const b = this._el("div", "banner tvbanner");
      const z = this._el("div", "row");
      z.append(this._el("span", null, T("📺 Planning on the TV – whatever you tap, everyone sees.")), this._button(T("End"), () => this._roundEnd(), "button"));
      b.append(z); k.append(b);
    }
    if (this._status && this._status.settings_damaged) {
      const b = this._el("div", "banner soon");
      b.append(this._el("div", null, T(FOOODIE_DAMAGED)), this._button(T("Settings"), () => this._show("settings")));
      k.append(b);
    }
    if (!compact) k.append(this._tsBar());
    for (const p of this._plan.plans) {
      if (p.kind !== "manual" || p.approved) continue;
      const b = this._el("div", "banner");
      b.append(this._el("div", null, T`Plan by ${this._before(p.author)} is waiting for approval – in favour: ${p.approvals.map((x) => this._before(x)).join(", ")} (${p.approvals.length}/${this._plan.voters.length})`));
      const z = this._el("div", "row");
      if (this._may && !p.approvals.includes(this._who)) {
        z.append(this._button(T("👍 Approve the whole plan"), () => this._run(() => this._api("plan/approve", { plan_id: p.id }))));
        if (!compact) z.append(this._el("span", "small", T("or tap a day and suggest something else")));
      }
      if (this._admin) z.append(this._button(T("✅ Approve for everyone"), () => this._run(() => this._api("plan/for_all", { plan_id: p.id })), "button blue"));
      if (z.children.length) b.append(z);
      k.append(b);
    }
    // hints (meat twice …): one collapsed line instead of a stack of boxes above “Today”; the days carry a ⚠︎ (0.9.2)
    const [, hints] = AppleFooodieCard.splitHints(this._plan.hints);
    if (!compact && hints.length) {
      const box = this._el("details", "hints");
      box.append(this._el("summary", null, hints.length === 1 ? T("⚠︎ 1 hint") : T`⚠︎ ${hints.length} hints`));
      const ul = this._el("ul");
      for (const h of hints) ul.append(this._el("li", null, h.text));
      box.append(ul);
      k.append(box);
    }

    const days = compact ? this._plan.days.slice(0, 2) : this._plan.days;
    if (this._wide) {
      const choice = days.find((t) => t.date === this._pending) || days[0];
      const grid = this._el("div", "grid"), left = this._el("div", "column"), right = this._el("div", "column right");
      days.forEach((t, i) => left.append(i === 0 ? this._hero(t, t === choice) : this._day(t, t === choice)));
      right.append(this._detailColumn(choice));
      grid.append(left, right);
      k.append(grid);
      right.dataset.date = String(this._pending);
      k.scrollTop = memTop;
      this._fitRight(k, right, true);
      right.scrollTop = memRight;
    } else {
      days.forEach((t, i) => k.append(i === 0 ? this._hero(t) : this._day(t)));
    }
    if (this._error) k.append(this._el("div", "small", T("Refresh failed: ") + this._error));
  }

  // ---------- TV view of the planning round: the week large as a calendar, chosen day highlighted, chosen recipe large
  _tvView(k) {
    const a = this._round || {};
    const days = this._plan.days;
    const fmt = (iso) => new Date(iso + "T12:00").toLocaleDateString(fooodieLocale(), { day: "numeric", month: "long" });
    const header = this._el("div", "tv-head");
    header.append(this._el("div", "tvtitel", T("Meal plan")), this._el("div", "tv-time", days.length ? `${fmt(days[0].date)} – ${fmt(days[days.length - 1].date)}` : ""));
    if (a.who) header.append(this._el("div", "tv-who", T`📺 Planning with ${this._before(a.who)}`));
    k.append(header);
    const rowEl = this._el("div", "calendar tv-calendar");
    const today = this._iso(new Date());
    for (const t of days) {
      const d = new Date(t.date + "T12:00");
      const g = t.suggestions.find((v) => v.id === t.winner);
      const z = this._el("div", "c-day" + (t.date === today ? " today" : "") + (t.date === a.date ? " focus" : "") + (g ? "" : " free"));
      const abbr = this._el("div", "c-day-head");
      abbr.append(this._el("b", null, t.date === today ? T("Today") : d.toLocaleDateString(fooodieLocale(), { weekday: "long" })), this._el("span", null, d.toLocaleDateString(fooodieLocale(), { day: "numeric", month: "numeric" })));
      z.append(abbr, g ? this._imageBox(g, "c-image", true) : this._el("div", "c-image empty-image", "–"));
      z.append(this._el("div", "kname", g ? g.title : t.searches ? T("🔎 searching") : T("still free")), ...this._dayWarning(t, g));
      const n = t.suggestions.length;
      const st = { fixed: T("📌 fixed"), majority: T("✓ decided"), most: T("✓ decided"), drawn: T("🎲 drawn"), pending: T("⏳ open") }[t.status] || (n > 1 ? T`${n} suggestions` : "");
      if (st) z.append(this._el("div", "tvstatus", st));
      rowEl.append(z);
    }
    k.append(rowEl);
    if (a.recipe_id) {
      const ov = this._el("div", "tv-recipe"); ov.hidden = true;       // until there is something to show
      k.append(ov);
      const id = Number(a.recipe_id);
      const reveal = (r) => {
        if ((this._round || {}).recipe_id != id) return;       // the round went on to another recipe meanwhile
        ov.hidden = false;
        ov.replaceChildren();
        ov.append(this._imageBox(r, "tv-image", true));
        const tx = this._el("div", "tvtext");
        tx.append(this._el("div", "tv-rtitle", r.title));
        const meta = [r.servings && T`${r.servings} servings`, r.minutes && T`${r.minutes} min`].filter(Boolean).join(" · ");
        if (meta) tx.append(this._el("div", "tvmeta", meta));
        // the TV shows no steps and 16 ingredients: what is found elsewhere is said for the whole dish
        const further = ((r.allergy || {}).ingredients || []).some((j) => j >= 16);
        tx.append(...this._allergyNotice(r, further || this._allergyInSteps(r)));
        if (r.ingredients.length) {
          const ul = this._el("ul"); tx.append(ul);
          this._withMine(() => ul.replaceChildren(...r.ingredients.slice(0, 16).map((_z, j) => this._zShown(r, j, 1))));
        }
        ov.append(tx);
      };
      this._showFollowed(id, ov, reveal);
    }
  }

  // ---------- controlling the planning round (sidebar)
  get _roundActive() { return !!(this._status && this._status.round && this._status.round.active); }
  _focus(d) {
    if (!this._roundActive || this._c.size === "tv") return;
    Object.assign(this._status.round, d);
    this._api("round", d).catch(() => {});
  }
  async _roundStart() {
    const r = await this._run(() => this._api("round", { action: "start", start: this._start || undefined, days: this._days() }), false);
    if (r) { this._status.round = r; this._message(T("Planning on the TV – tap days and recipes, the TV shows along.")); this._render(); }
  }
  async _roundEnd() {
    const r = await this._run(() => this._api("round", { action: "end" }), false);
    if (r) { this._status.round = r; this._render(); }
  }

  // calendar: just the week at a glance (for the dashboard). Tapping opens the “Fooodie” sidebar.
  _calendar(k) {
    const header = this._el("div", "head");
    header.append(this._el("div", "title", T("Meal plan")));
    const scan = this._scanButton();             // only on the wall tablet
    if (scan) header.append(scan);
    if (!this._c.direct) header.append(this._button(T("Open ›"), () => this._sidebar(), "button"));
    k.append(header);
    const rowEl = this._el("div", "calendar" + (this._plan.days.length === 7 ? " seven" : ""));
    rowEl.lang = FOOODIE_LANGUAGE;            // the browser hyphenates long names by the rules of this language
    const today = this._iso(new Date());
    for (const t of this._plan.days) {
      const d = new Date(t.date + "T12:00");
      const g = t.suggestions.find((v) => v.id === t.winner);
      const z = this._el("button", "c-day" + (t.date === today ? " today" : "") + (g ? "" : " free"));
      const head_line = this._el("div", "c-day-head");
      head_line.append(this._el("b", null, t.date === today ? T("Today") : d.toLocaleDateString(fooodieLocale(), { weekday: "short" })),
        this._el("span", null, d.toLocaleDateString(fooodieLocale(), { day: "numeric", month: "numeric" })));
      z.append(head_line);
      z.append(g ? this._imageBox(g, "c-image") : this._el("div", "c-image empty-image", "–"));
      const chars = { fixed: "📌", majority: "✓", most: "✓", drawn: "🎲", pending: "⏳", listed: "" }[t.status] || "";
      z.append(this._el("div", "kname", g ? g.title : T("still free")), ...this._dayWarning(t, g, true));
      if (chars) z.append(this._el("div", "c-status", chars));
      z.addEventListener("click", () => {
        if (g && g.recipe_id) return this._show("recipe", { id: g.recipe_id });
        if (!this._c.direct) this._sidebar();
      });
      rowEl.append(z);
    }
    k.append(rowEl);
    if (this._error) k.append(this._el("div", "small", T("Refresh failed: ") + this._error));
  }

  _header(compact) {
    const header = this._el("div", "head");
    const left = this._el("div", "head-left");
    left.append(this._el("div", "title", compact ? T("Meal plan") : ({ recipes: T("Recipes"), pantry: T("Pantry") })[this._view] || T("Meal plan")));
    if (!compact) {
      const at = this._el("div", "toggle");
      for (const [value, text] of [["week", T("Week")], ["recipes", T("Recipes")], ["pantry", T("Pantry")]].filter(([w]) => w !== "pantry" || this._pantryOn())) {
        at.append(this._kept(`view:${value}`, this._button(text, () => {
          this._view = value; this._mem("view", value); this._render();
        }, "seg" + ((this._view || "week") === value ? " on" : ""))));
      }
      left.append(at);
    }
    header.append(left);
    const strip = this._el("div", "bar");
    if (compact) {
      if (!this._c.direct) strip.append(this._button(T("Whole week ›"), () => this._sidebar(), "button"));
    } else if (this._may) {
      // One glass bar for everything: plan | tools | help – main action tinted in colour instead of a button of its own
      const s = this._status || {};
      const bar = this._el("div", "tool");
      const group_name = () => { const g = this._el("div", "wk-group"); bar.append(g); return g; };
      const g1 = group_name();
      if (this._roundActive) g1.append(this._wk("tv", T("End TV"), () => this._roundEnd(), "red"));   // “plan on the TV” removed
      if ((this._view || "week") === "week" && this._plan.days.some((t) => t.suggestions.length))
        g1.append(this._wk("send", T("Send for vote"), () => this._pollSend()));
      if (!g1.children.length) g1.remove();
      const tools = group_name();
      if (s.ai !== false) tools.append(this._wk("spark", T("AI plan"), () => this._aiPlan(), "purple"));   // no AI set up: no AI button
      tools.append(this._wk("plus", T("Recipe"), () => { this._show("import"); }), this._wk("basket", T("Shopping"), () => { this._show("shopping"); }, "green"));
      if (s.without_source || s.preview) group_name().append(this._wk("items", T`Review ${s.without_source + s.preview}`, () => { this._show("review"); }, "orange"));
      // the language is chosen in Settings → System (no “EN/DE” chip in the bar any more – it pushed the gear out on phones)
      const g3 = group_name();
      g3.append(this._wk("help", "", () => { this._show("admin"); }, null, T("Help")));
      if (this._status && this._status.configure && this._c.direct) g3.append(this._wk("gear", "", () => { this._show("settings"); }, null, T("Settings")));
      strip.append(bar);
    } else strip.append(this._el("span", "read-only", T("view only")));
    // wall tablet (Kiosk Satellite): scan an empty package -> shopping list (also for the kiosk user, who otherwise only views)
    const scan = this._scanButton();
    if (scan) strip.prepend(scan);
    if (this._asks && !this._kiosk()) {
      const hint = this._kept("votes", this._button("", () => this._votesShow(), "votes-hint"));
      this._votesFill(hint);
      header.append(hint);
    }
    header.append(strip);
    return header;
  }
  // button of the glass bar: line icon (like SF Symbols) + text, optionally tinted
  // EN/DE: switches at once – no saving, no page reload; remembered per person
  _languageButton() {
    // cycles through English, German and the languages the AI translated
    const all = [...new Set(["en", "de", "es", "fr", "it", "nl", ...(window.__fooodieLanguages || []), ...Object.keys(window.__fooodieTr || {})])];
    // shows the CURRENT language; tapping opens the list (each language in its own name)
    const s = this._gselect("input select-field lang-choice");
    s.title = T("Language");
    s.setAttribute("aria-label", T("Language"));
    const ownName = (c) => { try { const n = new Intl.DisplayNames([c], { type: "language" }).of(c); return n[0].toUpperCase() + n.slice(1); } catch (e) { return c; } };
    for (const c of all) { const o = this._el("option", null, `${c.toUpperCase()} · ${ownName(c)}`); o.value = c; o.dataset.label = c.toUpperCase(); s.append(o); }
    s.value = all.includes(FOOODIE_LANGUAGE) ? FOOODIE_LANGUAGE : "en";
    // every pick counts, also going back to the shown language: it cancels a switch still fetching its texts.
    // Help is drawn again after the last pick only, while this picker is on screen and Help is in another language.
    const drawn = FOOODIE_LANGUAGE;
    s.addEventListener("change", () => this._languageSwitch(s.value).then((last) => {
      if (last && s.isConnected && FOOODIE_LANGUAGE !== drawn) this._show("admin");
    }));
    return s;
  }
  // Design of the sidebar page: the Home Assistant theme (default) or Fooodie's own look – per person, like the language
  _designButton() {
    const s = this._gselect("input select-field lang-choice design-choice");
    s.title = T("Design");
    s.setAttribute("aria-label", T("Design"));
    for (const [v, t] of [["ha", T("Use the Home Assistant theme")], ["own", T("Fooodie's own")]]) { const o = this._el("option", null, t); o.value = v; s.append(o); }
    s.value = window.fooodieDesign();
    s.addEventListener("change", () => { this._mem("design", s.value); window.fooodieDesign(s.value); });
    return s;
  }
  // true: this is still the latest pick and the card shows s; false: a later pick came meanwhile
  async _languageSwitch(s) {
    this._mem("language", s);
    // one counter for the page, like the language itself: a pick on another card also wins over this one
    const ticket = window.__fooodieLangTicket = (window.__fooodieLangTicket || 0) + 1;
    if (s === FOOODIE_LANGUAGE) return true;         // shown already – the new ticket drops a switch still loading
    const tr = window.__fooodieTr = window.__fooodieTr || {};
    if (s !== "en" && s !== "de" && !tr[s]) {        // only the shown language is loaded at startup: fetch it first
      try { tr[s] = (await this._api(`language/${s}`)).texts || {}; } catch (e) { /* the next load tries again */ }
      if (ticket !== window.__fooodieLangTicket) return false; // another language was picked meanwhile: that one wins
    }
    FOOODIE_LANGUAGE = s;
    this._rz = null; this._rcache = {};          // server texts (filters, messages) come in the new language
    this._ts = 0;
    this._render();
    try { await this._load(); } catch (e) { /* stays as it is */ }
    this._render();
    return ticket === window.__fooodieLangTicket;
  }
  // name: for icon-only buttons (screen reader, tooltip); on touch screens a long press shows it as a short message
  // a toolbar button: an action that returns its promise (AI plan, send, scan) shows the spinner until it is done;
  // one that opens a window returns nothing – the window shows its own loading, and closing it frees the button at once
  _wk(icon, text, fn, color, name) {
    let held = null, shown = false;
    // the running action is kept on the card, not only on the button: the toolbar is drawn again while it runs (a poll,
    // another day picked), and the new button must neither take a second AI plan or vote nor lose its spinner
    const running = (this._wkRunning = this._wkRunning || {});
    const b = this._button("", () => {
      if (shown) { shown = false; return null; }
      if (running[icon]) return null;                            // still running from an earlier drawing of the toolbar
      const r = fn();
      if (r && typeof r.then === "function") {
        running[icon] = r;
        const free = () => { if (running[icon] === r) delete running[icon]; };
        r.then(free, free);
      }
      return r;
    }, "wk" + (text ? "" : " round") + (color ? " " + color : ""));
    if (running[icon]) {                                         // drawn again while its action runs: busy until it is done
      this._buttonBusy(b, true);
      const done = () => this._buttonBusy(b, false);
      running[icon].then(done, done);
    }
    this._kept(`tool:${icon}`, b).append(this._icon(icon)); if (text) b.append(this._el("span", null, text));
    const label = name || text;
    if (label) {
      b.title = label; b.setAttribute("aria-label", label);
      b.addEventListener("touchstart", () => { shown = false; clearTimeout(held); held = setTimeout(() => { shown = true; this._message(label); }, 550); }, { passive: true });
      for (const ev of ["touchend", "touchmove", "touchcancel"]) b.addEventListener(ev, () => clearTimeout(held), { passive: true });
      b.addEventListener("contextmenu", (e) => { if (shown) e.preventDefault(); });
    }
    return b;
  }
  _icon(n) {
    const P = {
      tv: '<rect x="3" y="5" width="18" height="12" rx="2.5"/><path d="M8 21h8M12 17v4"/>',
      send: '<path d="M21 3 10 14"/><path d="M21 3l-7 18-4-7-7-4z"/>',
      spark: '<path d="M12 3l1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/>',
      pen: '<path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16z"/><path d="M13.5 6.5l4 4"/>',
      plus: '<path d="M12 5v14M5 12h14"/>',
      basket: '<path d="M3 4h2l2.4 11.2a2 2 0 0 0 2 1.6h7.7a2 2 0 0 0 2-1.5L21 8H6.2"/><circle cx="10" cy="20.5" r="1"/><circle cx="17" cy="20.5" r="1"/>',
      items: '<path d="M9 6h11M9 12h11M9 18h11"/><path d="M4 6h.01M4 12h.01M4 18h.01"/>',
      timer: '<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 2.5M9.5 2h5"/>',
      help: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6v.6"/><path d="M12 17h.01"/>',
      gear: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
      camera: '<path d="M4 8h3l2-3h6l2 3h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z"/><circle cx="12" cy="13" r="3.5"/>',
    };
    const i = this._el("span", "ik");
    i.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">${P[n] || ""}</svg>`;
    return i;
  }
  _scanButton() {
    const scan = this._scanKey();
    if (!scan) return null;
    const bar = this._el("div", "tool");
    bar.append(this._wk("camera", T("Scan package"), async () => {
      try { await this._h.callService("button", "press", { entity_id: scan }); this._message(T("Hold the package in front of the camera …")); }
      catch (e) { this._message(T("Scanner won't start: ") + (e.message || e)); }
    }, "blue"));
    return bar;
  }
  _kiosk() {
    try { return !!(window.kioskSatellite || (window.parent && window.parent.kioskSatellite)); }
    catch (e) { return false; }                      // other origin
  }
  // scan button of the “Barcode Scanner” plugin – only on the wall tablet (Kiosk Satellite) and only if HA knows it
  _scanKey() {
    if (!this._kiosk() || !this._h || !this._h.states || !this._h.callService) return null;
    return Object.keys(this._h.states).find((id) => /^button\..*barcode_scanner_scan_barcode$/.test(id)) || null;
  }

  _statusText(t, g) {
    const missing = t.missing.map((x) => this._before(x));
    const for_it = g ? g.for_it.map((x) => this._before(x)) : [];
    const unb = g ? g.must.map((x) => this._before(x)) : [];
    const who = for_it.length ? T` · in favour: ${for_it.map((n) => unb.includes(n) ? n + " ⭐" : n).join(", ")}` : "";
    switch (t.status) {
      case "fixed": return T`📌 set by ${this._before(t.fixed_by || T("Admin"))}`;
      case "majority": return T("✓ majority") + who;
      case "drawn": return T("🎲 drawn by lot (no majority)") + who;
      case "most": return T("✓ most votes") + who;
      case "listed": return (g.source === "ai" ? T("✨ AI plan") : g.source === "mealie" ? T("from Mealie") : T("Suggestion")) + who + (missing.length && g.source !== "ai" ? T` · waiting for ${missing.join(", ")}` : "");
      case "pending": return T`⏳ still open – missing ${missing.join(", ")}` + who;
      case "rejected": return T("✗ all suggestions rejected");
      default: return "";
    }
  }

  _click(t) {
    this._focus({ date: t.date, recipe_id: null });
    // nothing planned: suggest something – a day of courses only opens like any other (its menu, “all at home”)
    if (!this._planned(t) && this._may) return this._show("choose", { date: t.date });
    if (this._wide) this._pending = t.date;
    else this._pending = this._pending === t.date ? null : t.date;
    // on a phone the whole list is drawn anew: the tapped day stays where it was on the screen (iOS jumped to the top)
    const box = !this._wide && this._dayBox(t.date), before = box ? box.getBoundingClientRect().top : null;
    this._render();
    const now = before !== null && this._dayBox(t.date);
    if (now) this._scrollBy(now.getBoundingClientRect().top - before);
  }
  _dayBox(date) {
    return this.shadowRoot ? this.shadowRoot.querySelector(`.day[data-date="${date}"]`) : null;
  }
  // scroll whatever scrolls the card: the card itself, a scrolling element of the dashboard around it, or the page
  _scrollBy(dy) {
    let el = this.shadowRoot && this.shadowRoot.querySelector(".card");
    while (el && dy) {
      if (el.nodeType === 1) {
        const s = getComputedStyle(el);
        if (/(auto|scroll)/.test(s.overflowY) && el.scrollHeight > el.clientHeight) {
          const was = el.scrollTop;
          el.scrollTop = was + dy;
          // the browser keeps it between top and bottom: what this one could not take goes on outward
          dy -= el.scrollTop - was;
        }
      }
      el = el.parentNode || el.host;
    }
    if (dy) window.scrollBy(0, dy);
  }

  // large picture for the first day (mostly today)
  _hero(t, active) {
    const [name, date] = this._dayName(t.date);
    const box = this._el("div", "day");
    box.dataset.date = t.date;
    const g = t.suggestions.find((v) => v.id === t.winner);
    const h = this._kept(`day:${t.date}`, this._el("button", "hero" + (active ? " active" : "") + (g ? "" : " free")));
    if (g) h.append(this._imageBox(g, "hero-image", true));
    const about = this._el("div", "about");
    const line = this._el("div", "hero-day"); line.append(this._el("b", null, name), this._el("span", null, date));
    const hm = this._hintMark(t.date); if (hm) line.append(hm);
    if (t.suggestions.length > 1) line.append(this._el("span", "number", T`${t.suggestions.length} suggestions`));
    about.append(line);
    if (g) {
      about.append(this._el("div", "hero-name", g.title));
      about.append(...this._dayWarning(t, g));
      const bottom = this._el("div", "bottom");
      const chip = this._statusChip(t, g); if (chip) bottom.append(chip);
      bottom.append(this._avatars(g));
      about.append(bottom);
    } else if ((t.courses || []).length && !t.suggestions.length) {
      about.append(this._el("div", "hero-name", this._courseLine(t)), ...this._dayWarning(t, g));     // courses only: shown, a tap opens the day
    } else {
      about.append(this._el("div", "hero-name", t.searches ? T("🔎 Searching for a recipe …") : t.status === "rejected" ? T("All suggestions rejected") : T("Nothing planned yet")));
      if (this._may) about.append(this._el("div", "hero-meta", T("Tap to suggest something")));
      about.append(...this._dayWarning(t, g));            // every suggestion rejected: its starter or dessert is still there
    }
    h.append(about);
    h.addEventListener("click", () => this._click(t));
    this._draggable(h, t);
    box.append(h);
    if (!this._wide && this._pending === t.date) box.append(this._details(t));
    return box;
  }

  // is anything planned on a day: a dish or only courses
  _planned(t) { return t.suggestions.length + (t.courses || []).length > 0; }
  // the courses of a day in one line: “🥗 Salat · 🍰 Pudding”
  _courseLine(t) {
    return (t.courses || []).map((x) => (x.emoji || "🍽️") + " " + x.title).join(" · ");
  }
  _day(t, active) {
    const box = this._el("div", "day");
    box.dataset.date = t.date;
    const g = t.suggestions.find((v) => v.id === t.winner);
    const pending = !this._wide && this._pending === t.date;
    const z = this._el("button", "entry new" + (g ? "" : " free") + (active ? " active" : ""));
    this._kept(`day:${t.date}`, z);
    z.append(this._badge(t.date));
    if (g) {
      z.append(this._imageBox(g));
      const tx = this._el("div", "text");
      tx.append(this._el("div", "name", g.title));
      tx.append(...this._dayWarning(t, g));
      if ((t.courses || []).length) tx.append(this._el("div", "menu-row", this._courseLine(t)));
      const bottom = this._el("div", "bottom");
      const chip = this._statusChip(t, g); if (chip) bottom.append(chip);
      bottom.append(this._avatars(g));
      if (t.suggestions.length > 1) bottom.append(this._el("span", "number-chip", T`${t.suggestions.length} suggestions`));
      if ((t.missing || []).length && ["pending", "listed"].includes(t.status) && g.source !== "ai") bottom.append(this._el("span", "meta", T("waiting for ") + t.missing.map((x) => this._before(x)).join(", ")));
      tx.append(bottom);
      z.append(tx, this._el("div", "arrow", this._wide ? "›" : pending ? "⌃" : "⌄"));
    } else if ((t.courses || []).length && !t.suggestions.length) {
      // courses only (a starter, sides, a dessert): shown, and a tap opens the day
      const tx = this._el("div", "text");
      tx.append(this._el("div", "menu-row", this._courseLine(t)), ...this._dayWarning(t, g));
      z.append(tx, this._el("div", "arrow", this._wide ? "›" : pending ? "⌃" : "⌄"));
    } else {
      const tx = this._el("div", "text");
      tx.append(this._el("div", "none-yet", t.searches ? T("🔎 The AI is searching the web for a well-rated recipe …") : t.status === "rejected" ? T("All suggestions rejected") : T("Nothing planned yet")));
      if (this._may && !t.searches) tx.append(this._el("div", "meta", T("Tap to suggest something")));
      tx.append(...this._dayWarning(t, g));
      z.append(tx, this._el("div", "arrow plus", this._may ? "＋" : ""));
    }
    z.addEventListener("click", () => this._click(t));
    this._draggable(z, t);
    box.append(z);
    if (pending) box.append(this._details(t));
    return box;
  }

  // date badge like in the calendar: weekday small, day large
  _badge(iso) {
    const d = new Date(iso + "T12:00"), h = this._iso(new Date());
    const p = this._el("div", "badge" + (iso === h ? " today" : ""));
    p.append(this._el("span", null, iso === h ? T("Today") : d.toLocaleDateString(fooodieLocale(), { weekday: "short" }).replace(".", "")), this._el("b", null, String(d.getDate())));
    const mark = this._hintMark(iso); if (mark) p.append(mark);
    return p;
  }
  // ⚠︎ on a day that a hint is about; the text as tooltip and for screen readers
  _hintMark(iso) {
    const texts = ((this._plan && this._plan.hints) || []).filter((x) => (x.days || []).includes(iso)).map((x) => x.text);
    if (!texts.length) return null;
    const m = this._el("span", "day-hint", "⚠︎");
    m.title = texts.join("\n"); m.setAttribute("role", "img"); m.setAttribute("aria-label", texts.join(". "));
    return m;
  }
  // who is in favour – coloured circles with initials (⭐ = must)
  _avatars(g) {
    const w = this._el("span", "avatars");
    const colors = ["#0A84FF", "#FF375F", "#30D158", "#FF9F0A", "#BF5AF2", "#64D2FF", "#FFD60A"];
    const all = this._plan.voters || [];
    for (const n of g.for_it || []) {
      const a = this._el("i", (g.must || []).includes(n) ? "star" : null, this._before(n).slice(0, 1).toUpperCase());
      a.style.background = colors[Math.max(0, all.indexOf(n)) % colors.length];
      const photo = this._photos()[n];
      if (photo) { a.textContent = ""; a.classList.add("photo"); a.style.backgroundImage = `url("${photo}")`; }
      a.title = this._before(n) + ((g.must || []).includes(n) ? T(" ⭐ must-have") : T(" is in favour"));
      w.append(a);
    }
    return w;
  }
  // profile pictures from HA (people): name of the person = name in “voters” (or the same first name). Without a picture the coloured circle stays.
  _photos() {
    if (this._photoCache && Date.now() - this._photoTs < 60000) return this._photoCache;
    let st = this._h && this._h.states;
    if (!st) { try { const ha = window.parent && window.parent !== window && window.parent.document.querySelector("home-assistant"); st = ha && ha.hass && ha.hass.states; } catch (e) { /* other origin */ } }
    const m = {};
    if (st) {
      const people = Object.values(st).filter((x) => x.entity_id.startsWith("person.") && x.attributes.entity_picture);
      for (const n of (this._plan && this._plan.voters) || []) {
        const p = people.find((x) => x.attributes.friendly_name === n) || people.find((x) => this._before(x.attributes.friendly_name || "") === this._before(n));
        if (p) m[n] = p.attributes.entity_picture;
      }
    }
    this._photoCache = m; this._photoTs = Date.now();
    return m;
  }
  _statusChip(t, g) {
    const kind = { fixed: [T("📌 fixed"), "blue"], majority: [T("✓ majority"), "green"], most: [T("✓ most votes"), "green"], drawn: [T("🎲 drawn"), "purple"],
      pending: [T("⏳ open"), "orange"], rejected: [T("✗ rejected"), "red"] }[t.status];
    if (kind) return this._el("span", "status-chip " + kind[1], kind[0]);      // the class the styles know (Gemini 4.2)
    if (t.status === "listed") return this._el("span", "status-chip grey", g.source === "ai" ? T("✨ AI plan") : T("Suggestion"));
    return null;
  }

  // right column (wide): dish of the chosen day with ingredients and vote
  _detailColumn(t) {
    const d = this._el("div", "detail");
    d.dataset.date = t.date;
    const [name, date] = this._dayName(t.date);
    const header = this._el("div", "date large"); header.append(this._el("b", null, name), this._el("span", null, date));
    d.append(header);
    const g = t.suggestions.find((v) => v.id === t.winner);
    if (g) {
      d.append(this._imageBox(g, "detail-image", true));
      d.append(this._el("div", "detail-name", g.title));
      d.append(...this._dayWarning(t, g));
      const bottom = this._el("div", "bottom");
      const chip = this._statusChip(t, g); if (chip) bottom.append(chip);
      bottom.append(this._avatars(g));
      // the text after the chip: only what the chip already says is left out (“✨ AI plan”, “📌 fixed” + “by Alice”)
      const st = this._statusText(t, g), rest = st && chip && st.startsWith(chip.textContent) ? st.slice(chip.textContent.length).replace(/^\s*·?\s*/, "") : st;
      if (rest) bottom.append(this._el("span", "meta", rest));
      d.append(bottom);
      const ingr = this._el("div", "ingredients"); d.append(ingr);
      if (!g.activity) d.append(this._cookedButton(t));
      const render_view = (r) => {
        // no steps here. The day itself says that a dish does not suit everyone, but only if all allergies can be read
        const notice = this._allergyNotice(r, !!(r.allergy || {}).unknown && this._allergyInSteps(r), g.read_partly);
        if (!r.ingredients.length) {
          const none = r.status === "note" ? T("Note – no recipe") : T("No ingredients stored.");
          ingr.replaceChildren(this._el("div", "none-yet", none), ...notice); return;
        }
        ingr.replaceChildren(this._el("h4", null, T("Ingredients") + (r.servings ? T` (${r.servings} servings)` : "")));
        ingr.append(...notice);
        const ul = this._el("ul"); ingr.append(ul);
        this._withMine(() => ul.replaceChildren(...r.ingredients.slice(0, 14).map((_z, j) => this._zShown(r, j, 1))));
        if (r.ingredients.length > 14) {
          const more = this._el("div", "small"); ingr.append(more);
          this._withMine(() => {
            const rest = r.ingredients.map((z, j) => [z, j]).slice(14);
            const mine = rest.some(([z]) => !this._about(z) && this._myHits(z) === "allergy");
            more.replaceChildren(this._el("span", null, T`… and ${r.ingredients.length - 14} more`));
            const family = rest.some(([, j]) => this._allergyAt(r, "ingredients", j));
            if (mine || family) more.append(this._allergyMark(mine));
          });
        }
        const abbr = this._el("div", "row");
        abbr.append(this._button(T("View full recipe"), () => this._show("recipe", { id: g.recipe_id }), "button"));
        if ((r.steps || []).length) abbr.append(this._button(T("👩‍🍳 Cooking mode"), () => this._cooking_mode(r, t.date), "button blue"));
        ingr.append(abbr);
      };
      if (g.activity) ingr.replaceChildren(this._el("div", "none-yet", (t.courses || []).length
        ? T("No cooking on this day") : T("No cooking on this day – nothing to buy.")));
      else this._showFollowed(g.recipe_id, ingr, render_view);
    } else if ((t.courses || []).length && !t.suggestions.length) d.append(this._el("div", "detail-name", this._courseLine(t)), ...this._dayWarning(t, g));
    else d.append(this._el("div", "none-yet", t.searches ? T("🔎 The AI is searching the web for a well-rated recipe for this day – it will appear in a few minutes.") : T("Nothing planned yet.")), ...this._dayWarning(t, g));
    // nothing to vote on: no heading for it (the menu and the buttons follow)
    if (t.suggestions.length) d.append(this._el("h4", null, t.suggestions.length > 1 ? T("Suggestions and votes") : T("Vote")));
    d.append(this._details(t, true));
    return d;
  }

  // the warnings at the top of a day about its dish and its courses; short: only one sign, for a narrow column
  _dayWarning(t, g, short) {
    const dishes = [g, ...(t.courses || [])].filter(Boolean);
    const some = (what) => dishes.some((x) => x[what]);
    const warnings = this._dishWarnings({ fits_not: some("fits_not"), read_partly: some("read_partly") });
    if (!short || !warnings.length) return warnings;
    const w = warnings[0], all = warnings.map((x) => x.textContent).join(" ");
    w.title = all; w.setAttribute("role", "img"); w.setAttribute("aria-label", all); w.textContent = "⚠";
    return [w];
  }
  // what the plan says about a dish: it is not for everyone, its ingredients may be incomplete
  _dishWarnings(x) {
    return [...(x.fits_not ? [this._fitsNot()] : []), ...(x.read_partly ? [this._readPartly()] : [])];
  }
  _readPartly() { return this._el("div", "warning", T(FOOODIE_READ_PARTLY)); }
  _fitsNot() { return this._el("div", "warning", T("⚠ not suitable for everyone (allergy)")); }

  _details(t, embedded) {
    const d = this._el("div", "details" + (embedded ? " embedded" : ""));
    for (const v of t.suggestions) {
      const r = this._el("div", "suggestion" + (v.id === t.winner ? " winner" : ""));
      const header = this._kept(`dish:${v.id}`, this._el("button", "v-head"));
      header.append(this._imageBox(v, "mini"));
      const tx = this._el("div", "text");
      tx.append(this._el("div", "v-name", v.title));
      const author = v.source === "ai" ? T("AI plan") : v.source === "mealie" ? T("from Mealie") : T`by ${this._before(v.author)}${v.source === "change" ? T(" (change)") : v.source === "plan" ? T(" (plan)") : ""}`;
      tx.append(this._el("div", "meta", [author, v.stars ? `★ ${String(v.stars).replace(".", ",")}` : "", v.note].filter(Boolean).join(" · ")));
      tx.append(...this._dishWarnings(v));
      header.append(tx);
      if (!v.activity) header.addEventListener("click", () => this._show("recipe", { id: v.recipe_id }));
      r.append(header);
      const st = this._el("div", "votes");
      const my = (v.votes.find((s) => s.who === this._who) || {}).value;
      for (const [value, sym, items] of [["yes", "👍", v.for_it.filter((n) => !v.must.includes(n))], ["must", "⭐", v.must], ["no", "👎", v.against]]) {
        const b = this._el("button", "vote" + (my === value ? " on" : ""), `${sym} ${items.length || ""}`);
        this._kept(`vote:${v.id}:${value}`, b);
        b.title = items.map((n) => this._before(n)).join(", ") || (value === "must" ? "must" : value);
        const vote = { suggestion_id: v.id, value: my === value ? null : value };
        if (this._may) b.addEventListener("click", () => this._run(() => this._api("vote", vote)));
        else b.disabled = true;
        st.append(b);
      }
      const names = v.votes.map((s) => `${this._before(s.who)} ${({ yes: "👍", no: "👎", must: "⭐" })[s.value]}`).join("  ");
      if (names) st.append(this._el("span", "small", names));
      if (this._may && !this._admin && v.author === this._who && !v.votes.some((s) => s.who !== this._who && s.value !== "no"))
        st.append(this._button(T("withdraw"), () => this._run(() => this._api("suggestion/away", { id: v.id })), "link"));
      if (this._admin) st.append(v.fixed
        ? this._button(T("📌 fixed – release"), () => this._run(() => this._api("suggestion/fixed", { id: v.id, fixed: false })), "button small fixed on")
        : this._button(T("📌 Fix"), () => this._run(() => this._api("suggestion/fixed", { id: v.id })), "button small fixed"));
      if (this._admin) {
        // delete a single suggestion – tap twice instead of a browser dialog (kiosk apps suppress dialogs)
        let sharp = null;
        const away = this._button(T("🗑 Delete"), async () => {
          if (!sharp) {
            away.textContent = T("Really delete?"); away.classList.add("red");
            sharp = setTimeout(() => { sharp = null; away.textContent = T("🗑 Delete"); away.classList.remove("red"); }, 5000);
            return;
          }
          clearTimeout(sharp); sharp = null;
          if (await this._run(() => this._api("suggestion/delete", { id: v.id }))) this._message(T`“${v.title}” deleted`);
        }, "button small fixed");
        st.append(away);
      }
      r.append(st);
      d.append(r);
    }
    const act = (t.suggestions.find((v) => v.id === t.winner) || {}).activity;
    d.append(...this._menu(t, !act));
    // phone (expanded): cooking mode directly – like in the right column on the tablet
    const winner = t.suggestions.find((v) => v.id === t.winner);
    if (winner && !act && !embedded) d.append(this._button(T("👩‍🍳 Cooking mode"), () => this._cookFromPlan(winner.recipe_id, t.date),
      "button wide blue"));
    if (this._may) d.append(this._button(T("＋ Suggest something else"), () => this._show("choose", { date: t.date, change: t.suggestions.length > 0 }), "button wide"));
    if (this._may && this._planned(t)) {
      d.append(this._button(T("📅 Move to another day"), () => this._show("move", { date: t.date }), "button wide"));
    }
    // “whole day at home” (off by default): done for the shopping list – tapping again takes it back
    // not for a past day: a mark there counts for nothing (the server refuses it)
    if (this._may && !act && this._planned(t) && this._status && this._status.home_days
        && t.date >= this._iso(new Date())) {
      d.append(this._button(t.at_home ? T("🏠 All at home ✓ – tap to take back") : T("🏠 All at home"), async () => {
        if (await this._run(() => this._api("shopping/home", { date: t.date, home: !t.at_home }))) {
          this._message(t.at_home ? T("Back on the shopping list") : T("Day done for the shopping list"));
        }
      }, "button wide"));
    }
    if (this._admin && this._planned(t)) {
      // tap twice instead of a browser dialog (some kiosk apps suppress it – then the button never worked)
      let sharp = null;
      const empty = this._button(T("🗑 Remove from plan"), async () => {
        const [name] = this._dayName(t.date);
        if (!sharp) {
          const all = [...t.suggestions, ...(t.courses || [])].map((x) => x.title).join(", ");
          empty.textContent = T`Really remove everything from ${name}? ${all}`;
          // (longer than elsewhere: the list wants to be read)
          sharp = setTimeout(() => { sharp = null; empty.textContent = T("🗑 Remove from plan"); }, 10000);
          return;
        }
        clearTimeout(sharp); sharp = null;
        if (await this._run(() => this._api("day/empty", { date: t.date }))) this._message(T`${name} is free again`);
      }, "button wide red");
      d.append(empty);
    }
    if (this._may && t.winner && !act && t.date <= this._iso(new Date())) {
      const g = t.suggestions.find((v) => v.id === t.winner);
      const z = this._el("div", "row rate");
      z.append(this._el("span", "small", T("How was it?")), this._stars(g.recipe_id, t.date, (t.my_stars || {})[g.recipe_id]));
      d.append(z);
    }
    if (!embedded && !act) d.append(this._cookedButton(t));
    return d;
  }

  // “Cooked”: subtracts the ingredients of the dish from the pantry (only today or past days, only if a pantry is kept)
  // Menu: starter, sides, dessert for the day's dish – a recipe or free text ("rice")
  // more: another course can be added – not on a day of leftovers or eating out, what is there can still be removed
  _menu(t, more) {
    const gg = t.courses || [], add = this._may && more;
    if (!gg.length && !(add && t.suggestions.length)) return [];
    const NAME = { starter: T("Starter"), side: T("Side"), dessert: T("Dessert") };
    const SIGN = { starter: "🥗", side: "🍽️", dessert: "🍰" };
    const m = this._el("div", "menu");
    m.append(this._el("h4", null, T("Menu")));
    for (const g of gg) {
      const z = this._el("div", "course");
      const n = this._el(g.recipe_id ? "button" : "span", "g-name", `${NAME[g.kind] || g.kind}: ${g.title}`);
      if (g.recipe_id) n.addEventListener("click", () => this._show("recipe", { id: g.recipe_id }));
      z.append(this._imageBox(g, "mini"), n);
      if (this._may) { const x = this._button("✕", () => this._run(() => this._api("course/away", { id: g.id }))); x.className = "g-away"; x.title = T("Remove"); z.append(x); }
      n.append(...this._dishWarnings(g));
      m.append(z);
    }
    if (add) {
      const k = this._el("div", "row course-buttons");
      for (const kind of ["starter", "side", "dessert"]) {
        if (kind !== "side" && gg.some((g) => g.kind === kind)) continue;
        k.append(this._button(`＋ ${SIGN[kind]} ${NAME[kind]}`, () => this._courseChoose(t, kind), "button small"));
      }
      m.append(k);
    }
    return [m];
  }
  async _courseChoose(t, kind) {
    this._viewAsked();
    const title = { starter: T("Starter"), side: T("Side"), dessert: T("Dessert") }[kind];
    const f = this._window(T`${title} for ${this._courseDay(t.date)}`);
    const search = Object.assign(this._el("input", "input"), { placeholder: kind === "side" ? T("Search recipes or just type, e.g. rice") : T("Search recipes …") });
    let adding = false;
    const add = async (what) => {
      if (adding) return;                                  // a second tap, also on another dish
      adding = true;
      const done = await this._run(() => this._api("course", { date: t.date, kind, ...what }));
      adding = false;
      if (done && this.shadowRoot.querySelector(".level").contains(f)) this._to();      // not a window opened meanwhile
    };
    const free = this._button(T("✓ Add as text"), () => {
      const v = search.value.trim(); return v && add({ text: v });
    }, "button blue");
    const hint = this._el("div", "small filter-hint"), items = this._el("div", "course-list");
    f.append(search);
    if (kind === "side") f.append(this._readySides(search, (name) => add({ text: name })));
    f.append(free, hint, items);
    const all = await this._recipes();
    // matching kind first: dessert -> cake/dessert, side -> sides, starter -> soups/salads/snacks
    const fits = (r) => kind === "dessert" ? r.kind === "sweet"
      : kind === "side" ? r.kind === "side"
      : (r.kind === "snack" || /suppe|salat|soup|salad|bruschetta|carpaccio|antipasti|dip/i.test(r.title));
    const render_view = () => {
      const q = search.value.trim().toLowerCase();
      const hits = all.filter((r) => !q || r.title.toLowerCase().includes(q))
        .sort((a, b) => (fits(b) - fits(a)) || a.title.localeCompare(b.title));
      hint.textContent = this._recipeCount(hits.length);
      items.replaceChildren(...hits.map((r) => {
        const b = this._el("button", "course-hits" + (fits(r) ? " fits" : ""));
        b.append(this._imageBox(r, "mini"), this._el("span", null, r.title));
        b.addEventListener("click", () => add({ recipe_id: r.id }));
        return b;
      }));
      free.hidden = !q;
    };
    search.addEventListener("input", render_view);
    search.addEventListener("keydown", (e) => { if (e.key === "Enter") free.click(); });
    render_view(); search.focus();
  }
  // the ready side dishes as buttons, fewer while something is typed
  _readySides(search, add) {
    const box = this._el("div", "ready-sides");
    this._api("sides").then((r) => {
      const draw = () => {
        const term = search.value.trim().toLowerCase();
        box.replaceChildren(...r.sides.filter((s) => s.name.toLowerCase().includes(term))
          .map((s) => this._button(`${s.emoji || "🍽️"} ${s.name}`, () => add(s.name), "button")));
      };
      search.addEventListener("input", draw); draw();
    }).catch(() => {});             // without them: recipes and own text as before
    return box;
  }
  _leadText(lead) {
    // “⏳ Marinate 3–5 days ahead – for Friday, 25.12.: from Sunday, 20.12., at the latest Tuesday, 22.12.”
    const what = { marinate: T("Marinate"), soak: T("Soak"), rest: T("Prepare") }[lead.what] || T("Prepare");
    const days = lead.max === 1 ? T("the day before") : lead.min === lead.max ? T("{0} days ahead", lead.max)
      : T("{0}–{1} days ahead", lead.min, lead.max);
    let text = "⏳ " + what + " " + days;
    if (lead.date) {
      const when = (iso) => this._courseDay(iso);
      text += lead.start === lead.latest ? " – " + T("for {0}: {1}", when(lead.date), when(lead.start))
        : " – " + T("for {0}: from {1}, at the latest {2}", when(lead.date), when(lead.start), when(lead.latest));
    }
    return text;
  }
  _courseDay(iso) {         // “today” or “Tuesday, 2.12.” for the title of the course dialog (not _dayName: that returns [name, date])
    const d = new Date(iso + "T12:00"), h = this._iso(new Date());
    return iso === h ? T("today") : d.toLocaleDateString(fooodieLocale(), { weekday: "long", day: "numeric", month: "numeric" });
  }

  _cookedButton(t) {
    const empty = this._el("span");
    if (!this._may || !t.winner || t.date > this._iso(new Date()) || !this._pantry || !this._pantry.pantry.length) return empty;
    if ((this._pantry.cooked || []).includes(t.date)) return this._el("div", "small", T("✓ Marked as cooked – ingredients deducted from the pantry"));
    return this._button(T("✓ Cooked – deduct ingredients from the pantry"), async () => {
      const r = await this._run(() => this._api("cooked", { date: t.date }));
      if (r) this._message(r.deducted.length ? T("Deducted: ") + r.deducted.join(", ") : T("None of it was in the pantry"));
    }, "button wide");
  }

  // period: page through and choose the length
  _tsBar() {
    const z = this._el("div", "timeline");
    const days = this._plan.days;
    const fmt = (iso) => new Date(iso + "T12:00").toLocaleDateString(fooodieLocale(), { day: "numeric", month: "short" });
    const page = (sign, by, title, label) => {
      const b = this._kept(`period:${by}`, this._button(sign, () => this._period(by), "button round"));
      b.title = title; b.setAttribute("aria-label", label);
      return b;
    };
    z.append(page("‹", -1, T("Earlier"), T("Earlier period")),
      this._el("span", "time-text", days.length ? `${fmt(days[0].date)} – ${fmt(days[days.length - 1].date)}` : ""),
      page("›", 1, T("Later"), T("Later period")));
    if (this._start) z.append(this._kept("period:0", this._button(T("Today"), () => this._period(0), "button")));
    const at = this._el("div", "toggle");
    for (const n of [3, 5, 7, 14]) {
      const cls = "seg" + (this._days() === n ? " on" : "");
      at.append(this._kept(`days:${n}`, this._button(T`${n} days`, () => this._period(null, n), cls)));
    }
    z.append(at);
    return z;
  }

  // ---------- recipes page: all recipes to browse, last cooked, suggest directly for the plan
  _recipesView() {
    const w = this._el("div", "recipe-page");
    const z = this._el("div", "row");
    const term = this._el("input", "input"); term.placeholder = T("Search recipes …"); term.value = this._rsuche || "";
    const sort = this._sortBar(() => { if (this._rz) fill(this._rz); });
    z.append(term, sort);
    const filter = this._filterBar("filter_recipes", false, () => { if (this._rz) fill(this._rz); });
    const hint = this._el("div", "small filter-hint");
    const raster = this._el("div", "raster");
    w.append(z, filter.el, hint, raster);
    // the keyboard stays on its recipe; one that is no longer there hands it to the order bar
    const show = (nodes) => {
      const at = this.shadowRoot.activeElement, held = at && raster.contains(at) ? at.closest(".tile") : null;
      raster.replaceChildren(...nodes);
      if (!held) return;
      const again = nodes.find((x) => x.dataset.recipe === held.dataset.recipe);
      const part = at.classList.contains("c-plus") ? ".c-plus" : ".tile-button";
      (again?.querySelector(part) || sort.querySelector(".on"))?.focus({ preventScroll: true });
    };
    const fill = (rz) => {
      const f = filter.apply_now(rz, term.value);
      const l = this._inOrder(f.items, sort.value);
      hint.textContent = [f.active || f.terms ? this._recipeCount(l.length) : "", f.hint].filter(Boolean).join(" · ");
      const reset = f.active ? () => { term.value = ""; this._rsuche = ""; filter.off(); } : null;
      show(l.length ? l.map((r) => this._tile(r)) : [this._searchLeft(f.terms, reset)]);
    };
    let wait = null;
    term.addEventListener("input", () => {
      this._rsuche = term.value; clearTimeout(wait);
      wait = setTimeout(() => { if (this._rz) fill(this._rz); }, 150);
    });
    raster.append(this._el("div", "small", T("Loading recipes …")));
    const load = (again) => this._recipes().then(fill).catch((e) => {
      show([this._el("div", "hint", e.message)]);
      // too many requests at once: again in a moment, as for the plan (_loadLater) – also while the card is taken out
      // for a moment: put back, it would ask for nothing by itself
      if (again && Number(e.status) === 429) setTimeout(() => load(again - 1), 3e3);
    });
    load(3);
    return w;
  }

  // the order of the recipes, one for every list of them (remembered per person)
  _sortBar(atChange) {
    // short labels: the segment must never wrap (iPhone, iPad) – the full text is the tooltip
    const bar = this._segment([["az", "A–Z", T("Alphabetical")], ["long", T("Rarely"), T("Not cooked for a while")],
      ["often", T("Often"), T("Cooked often")], ["new", T("New"), T("Newest first")]], this._rsort || "az",
      (order) => { this._rsort = order; this._mem("sorting", order); atChange(); });
    bar.classList.add("sort-seg");
    // the remembered order arrives while a dialog is open: only the bar and its list follow
    bar.follow = () => {
      const at = this.shadowRoot.activeElement;
      bar.choose(this._rsort); atChange();
      // the keyboard was on a tile that is drawn anew, and nothing took it over: it goes on at the bar
      if (!at || this.shadowRoot.contains(at) || this.shadowRoot.contains(this.shadowRoot.activeElement)) return;
      bar.querySelector(".on")?.focus({ preventScroll: true });
    };
    return bar;
  }
  // equal ones stay as they come: by name, in a search those with the word in the title first
  _inOrder(recipes, order) {
    const before = {
      long: (a, b) => (a.last_used || "").localeCompare(b.last_used || ""),      // never cooked comes first
      often: (a, b) => (b.times || 0) - (a.times || 0),
      new: (a, b) => (b.created || 0) - (a.created || 0),
    }[order];
    return before ? recipes.slice().sort(before) : recipes;
  }
  _recipeCount(n) { return `${n} ${n === 1 ? T("Recipe") : T("Recipes")}`; }

  // the recipes to choose a dish from in a dialog: filters, order and every match of the search as a tile
  async _dishChoice(dialog, term, grid, tile) {
    let recipes = null, wait = null;
    const draw = () => {
      // closed meanwhile – but not when Home Assistant only takes the card out for a moment
      if (!recipes || !this.shadowRoot.contains(dialog)) return;
      const found = filter.apply_now(recipes, term.value);
      hint.textContent = [this._recipeCount(found.items.length), found.hint].filter(Boolean).join(" · ");
      grid.replaceChildren(...this._inOrder(found.items, sort.value).map(tile));
      if (found.items.length) return;
      grid.append(this._searchLeft(found.terms, found.active ? () => { term.value = ""; filter.off(); } : null));
    };
    const filter = this._filterBar(null, true, draw), sort = this._sortBar(draw);
    const hint = this._el("div", "small filter-hint");
    dialog.append(filter.el, sort, hint, grid);
    term.addEventListener("input", () => { clearTimeout(wait); wait = setTimeout(draw, 150); });
    recipes = await this._recipes();
    draw(); term.focus();
  }

  _tile(r) {
    // (tapping opens the recipe – it is mirrored to the TV)
    const k = this._el("div", "tile new"); k.dataset.recipe = r.id;
    const top = this._el("button", "tile-button");
    const image = this._imageBox(r, "tile-image");
    if (r.stars) image.append(this._el("span", "c-star", `★ ${String(r.stars).replace(".", ",")}`));
    if (r.minutes) image.append(this._el("span", "c-time", T`${r.minutes} min`));
    top.append(image);
    top.append(this._el("div", "kname", r.title));
    const year = r.last_used && r.last_used.slice(0, 4) !== String(new Date().getFullYear()) ? "numeric" : undefined;
    // “last cooked …” only when it was cooked; otherwise an empty line of the same height (all tiles equally tall)
    const when = r.last_used ? T`last cooked ${new Date(r.last_used + "T12:00").toLocaleDateString(fooodieLocale(), { day: "numeric", month: "short", year: year })}` + (r.times > 1 ? ` · ${r.times}×` : "") : "";
    const source = r.status === "without_source" ? (when ? T(" · no source") : T("no source")) : "";
    const meta = this._el("div", "meta", (when + source) || "\u00a0");
    if (!when && !source) meta.setAttribute("aria-hidden", "true");
    top.append(meta);
    top.addEventListener("click", () => this._show("recipe", { id: r.id }));
    k.append(top);
    if (this._may) {
      const p = this._button("", () => this._show("day_choice", { recipe: r }), "c-plus"); p.append(this._icon("plus"));
      p.title = T("Suggest for the plan"); p.setAttribute("aria-label", T`Suggest “${r.title}” for the plan`); k.append(p);
    }
    return k;
  }

  async _f_day_choice({ recipe }) {
    const f = this._window(T`Suggest “${recipe.title}” for …`);
    const items = this._el("div", "list");
    for (const t of this._plan.days) {
      const [name, date] = this._dayName(t.date);
      const g = t.suggestions.find((v) => v.id === t.winner);
      const already = t.suggestions.some((v) => v.recipe_id === recipe.id);
      const z = this._el("button", "line");
      const tx = this._el("div", "text");
      tx.append(this._el("div", "v-name", `${name}, ${date}`), this._el("div", "meta", already ? T("already suggested – tapping votes for it") : g ? T`so far: ${g.title}` : T("still free")));
      z.append(tx);
      z.addEventListener("click", async () => {
        const ok = await this._run(() => this._api("suggestion", { date: t.date, recipe_id: recipe.id, change: t.suggestions.length > 0 && !already }));
        if (ok) { this._to(); this._message(T`Suggested for ${name}`); }
      });
      items.append(z);
    }
    f.append(items);
  }

  _searchLeft(q, filterOff) {
    const w = this._el("div", "nothing");
    const empty = !q && !filterOff && this._status && this._status.recipes === 0;
    w.append(this._el("div", "v-name", empty ? T("No recipes yet") : q ? T`Nothing found for “${q}”` : T("Nothing found")));
    if (empty) w.append(this._el("div", "small", T("Add your first recipes: paste a link, a recipe text or a photo – or write one yourself.")));
    if (filterOff) w.append(this._button(T("Reset filters"), filterOff, "button"));
    w.append(this._el("div", "small", T("Search the web (opens in your own browser) and then import with “＋ Recipe”. For sites that block imports, copy and paste the recipe text.")));
    const z = this._el("div", "row");
    const enc = encodeURIComponent;
    const targets = [["Google", `https://www.google.com/search?q=${enc((q || T("dinner")) + " " + T("recipe"))}`]];
    if (FOOODIE_LANGUAGE === "de") targets.push(["REWE", `https://www.google.com/search?q=${enc("site:rewe.de/rezepte " + (q || ""))}`],
      ["EDEKA", `https://www.google.com/search?q=${enc("site:edeka.de/rezepte " + (q || ""))}`]);
    else targets.push(["BBC Good Food", `https://www.bbcgoodfood.com/search?q=${enc(q || "")}`],
      ["RecipeTin Eats", `https://www.recipetineats.com/?s=${enc(q || "")}`]);
    for (const [name, url] of targets) { const a = this._el("a", "button", T`Search ${name} ↗`); a.href = url; a.target = "_blank"; a.rel = "noopener"; z.append(a); }
    if (this._may) z.append(this._button(T("＋ Import recipe"), () => this._show("import"), "button blue"));
    w.append(z);
    return w;
  }

  // ---------- filtering recipes (adding, making the plan yourself, recipes page)
  // the search text understands “kein Fleisch”/“vegetarisch” and “ohne Pilze”; searches title and ingredients.
  _searchUnderstand(text) {
    let t = this._negatedOut(` ${(text || "").toLowerCase()} `);
    // understood: for the screen, translated; wish: the same as typed, for the server (it reads German and English)
    // whole: words of “without” so short that they hide only the word itself (“eggs” hides no eggplant)
    const res = { veggie: false, withoutFish: false, without: [], whole: new Set(), terms: [], understood: [], wish: [] };
    const veg = /\s(?:(?:kein|keine|keinen|ohne|no|without)\s+(?:fleisch|meat)|vegetarisch\w*|vegetarian|veggie|vegan\w*)(?=[\s,.;:?!)–—])/g;
    if (/\s(?:vegetari|veggie|vegan)/.test(t)) res.withoutFish = true;         // “Vegetarier”, “vegan-freundlich”, too
    t = t.replace(veg, (m) => { res.wish.push(m.trim()); return " "; });
    if (res.wish.length) { res.veggie = true; res.understood.push(T("without meat")); }
    t = t.replace(/\s(kein|keine|keinen|ohne|no|without)\s+([^\s,]+)/g, (_, not, w) => {
      // German and English (Gemini 4.4), each word cut by its own language's plural – a German rule on an English word
      // cut “chicken” to “chick” and hid every chickpea recipe: “Pilze” -> “pilz”, “Reis” stays; “mushrooms” ->
      // “mushroom”, “tomatoes” -> “tomato”, “eggs” -> “egg”; “…ies” has two singulars (“cherry”, “cookie”): both
      const english = not === "no" || not === "without";
      const stems = english ? (w.length < 4 ? [w] : /ies$/.test(w) ? [w.slice(0, -3) + "y", w.slice(0, -1)]
        : /([sxzo]|ch|sh)es$/.test(w) ? [w.slice(0, -2)] : [w.replace(/([^s])s$/, "$1")])
        : [w.length <= 4 ? w : w.replace(/(en|n|e)$/, "")];      // no lookbehind: older Safari cannot run it
      if (w === "fisch" || w === "fish") res.withoutFish = true; else {
        res.without.push(...stems);
        if (english) for (const x of stems) if (x.length < 4 && /^\p{L}+$/u.test(x)) res.whole.add(x);
      }
      res.understood.push(T`without ${w}`); res.wish.push(`${not} ${w}`); return " ";
    });
    res.terms = t.split(/[\s,]+/).filter((w) => w.length > 1 && /[\p{L}\p{N}]/u.test(w) && !this._filler_word.has(w));
    return res;
  }
  // “not vegetarian again”, “nicht ohne Fleisch”: no wish for a dish without meat, but none for meat only either – taken
  // out before the words are looked for. “nicht ohne Pilze” wants the mushrooms: searched like “Pilze”. “keine vegetarische
  // Lasagne”: a lasagne, but not that one – searched like “Lasagne”; “ohne vegane Wurst” leaves out the sausage.
  // Every repetition has a limit (a long text takes no longer than its length); the server reads the same: learning.py
  _negatedOut(text) {
    const fill = "(?:\\s+(?:schon|wieder|immer|nur|so|zu|ganz|rein|unbedingt|mehr|mal|wirklich|oft|viel|ein\\p{L}*|again|always|only|just|too|so|a|an|any|more|another|really|often|much|want|like)){0,3}";
    const veg = "(?:vegetari|veggie|vegan)\\p{L}*", never = "nichts?|nie(?:mals)?|not|never|\\p{L}*n['’]t";
    const both = `(?:\\s*(?:und|oder|noch|and|or|nor|/)\\s*${veg}){0,4}`;        // “not vegetarian or vegan”
    const dish = "(?:\\s+(?!(?:ohne|kein\\p{L}*|nicht|no|not|without|mit|with|und|and|oder|or|aber|but|sondern)(?!\\p{L}))(\\p{L}[\\p{L}-]*))?";
    // “Ideen zu vegetarischen Gerichten” is a wish, “zu vegetarisch” and “zu oft …” are none
    const zu = "zu(?=\\s+(?:(?:oft|viel)\\s|(?:vegetarisch|vegan|veggie)(?!\\p{L})))";
    const not = `(${never}|kein\\p{L}*|ohne|weniger|${zu}|schon\\s+wieder|no|non|without|less|too)`;
    // “vegetarisch, bitte nicht”: only at the end of the part – “vegetarisch, nicht scharf” stays vegetarian
    const after = "(?:\\s*[,.;:?!(–—-]{1,3}\\s*|\\s+)(?:(?:bitte|please|lieber|rather|heute|today|mal|mag\\s+ich|will\\s+ich|möchte\\s+ich)\\s+){0,4}(?:nicht|not|nein|no)"
      + "(?:,?\\s+(?:bitte|please|danke|thanks|thank\\s+you|heute|today|schon|wieder|again|mehr)){0,4}(?=\\s*(?:[,.;:?!)|–—]|$))";
    // “warum nicht mal vegetarisch?” and “ab und zu vegetarisch” are wishes: their “nicht” and “zu” mean something else
    const none = `\\s(?:ab\\s+und\\s+zu(?!\\p{L})|(?:warum|wieso|weshalb|why)\\s+(?:nicht|not)${fill}(?=[\\s-]+(?:${veg}|(?:ohne|kein\\p{L}*|without|no)\\s)))`;
    const anyDish = /^(?:bitte|gerichte?n?|essen|rezepte?n?|mahlzeit(?:en)?|sachen|zeug|dish(?:es)?|food|meals?|recipes?|dinner|lunch|stuff|heute|morgen|today|tonight|tomorrow|mal|danke|thanks)$/;
    return text.replace(new RegExp(none, "gu"), " ").replace(new RegExp(`\\s${veg}${both}${after}`, "gu"), " ")
      // “vegetarische Lasagne bitte nicht”: one word between, only after the German ending
      .replace(new RegExp(`\\s(?:vegetarisch|vegan)e[nmrs]?(?:\\s+(?:und|oder)\\s+${veg}){0,4}${dish}${after}`, "gu"), (_, noun) => (!noun || anyDish.test(noun) ? " " : ` ${noun}`))
      .replace(new RegExp(`\\s${not}${fill}[\\s-]+(${veg}${both})(?:\\s+(?:again|wieder|bitte|please)){0,3}${dish}`, "gu"), (_, no, what, noun) => {
        if (!noun || anyDish.test(noun)) return " ";
        const its = no === "without" || (no === "ohne" && !/(?:vegetarisch|vegan)$/.test(what));   // “ohne vegetarisch, Curry”: the curry is wanted
        return its ? ` ${no} ${noun}` : ` ${noun}`;
      }).replace(new RegExp(`\\s(?:${never})${fill}\\s+(?:ohne|kein\\p{L}*|without|no)\\s+(?:any\\s+)?([^\\s,]+)`, "gu"),
        (_, w) => (/^(?:fleisch|meat)(?!\p{L})/u.test(w) ? " " : ` ${w}`));
  }
  // does the text have a word of “without …”? whole: only the word itself, singular or plural
  _has_without(text, w, whole) {
    return whole.has(w) ? new RegExp(`(^|[^\\p{L}])${w}s?(?!\\p{L})`, "u").test(text) : text.includes(w);
  }
  get _filler_word() {
    return new Set(["mit", "und", "oder", "für", "rezept", "rezepte", "heute", "morgen", "bitte", "mal", "was", "etwas", "anderes", "andere",
      "gericht", "essen", "lust", "auf", "mir", "wir", "uns", "mag", "gerne", "gern", "lieber", "eher", "wieder", "schon", "zu", "sehr", "nicht", "kein", "keine"]);
  }
  // filters come from the server (admins manage them in the settings, the AI assigns own filters)
  async _filterLoad(fresh) {
    if (!this._fl || fresh || Date.now() - this._flTs > 60e3) { this._fl = (await this._api("filter")).filter; this._flTs = Date.now(); }
    return this._fl;
  }
  // -> { el, apply(items, search text) -> {items, hint, words, active}, off() }
  // memName: remember the choice per person (recipes page); without: start with the preselected filters every time
  _filterBar(memName, withPreselection, atChange) {
    let defs = [];
    let isOn = new Set();
    const el = this._el("div", "filter-bar");
    // fade at the right edge as long as there are more chips to scroll to (phone)
    const fade = () => el.classList.toggle("more", el.scrollLeft + el.clientWidth < el.scrollWidth - 2);
    el.addEventListener("scroll", fade, { passive: true });
    if (window.ResizeObserver) new ResizeObserver(fade).observe(el);
    const buttons = {};
    const paint = () => { for (const f of defs) buttons[f.id].classList.toggle("on", isOn.has(f.id)); };
    const remember = () => { if (memName) this._mem(memName, [...isOn]); };
    this._filterLoad().then((fl) => {
      defs = fl;
      const ids = new Set(defs.map((f) => f.id));
      const start = memName ? this._remembered(memName, null) : null;
      isOn = new Set(Array.isArray(start) ? start.filter((i) => ids.has(i)) : withPreselection ? defs.filter((f) => f.preselected).map((f) => f.id) : []);
      for (const f of defs) {
        buttons[f.id] = this._button(f.name, () => {
          if (isOn.has(f.id)) isOn.delete(f.id);
          else { if (f.group_name) defs.filter((x) => x.group_name === f.group_name).forEach((x) => isOn.delete(x.id)); isOn.add(f.id); }
          remember(); paint(); atChange();
        }, "chip filter-chip");
        buttons[f.id].title = f.description || "";
        el.append(buttons[f.id]);
      }
      paint(); atChange(); requestAnimationFrame(fade);
    }).catch(() => { /* continue without filters */ });
    const apply_now = (items, text) => {
      const q = this._searchUnderstand(text);
      const has = (r, w) => r.title.toLowerCase().includes(w) || (r.zt || "").includes(w);
      let l = items.filter((r) => [...isOn].every((id) => (r.f || []).includes(id))
        && (!q.veggie || !r.meat) && (!q.withoutFish || r.meat !== "fish")
        && !q.without.some((w) => this._has_without(r.title.toLowerCase(), w, q.whole) || this._has_without(r.zt || "", w, q.whole)) && q.terms.every((w) => has(r, w)));
      if (q.terms.length) {          // hits in the title first, then only in the ingredients
        const inTitle = (r) => q.terms.every((w) => r.title.toLowerCase().includes(w));
        l = [...l.filter(inTitle), ...l.filter((r) => !inTitle(r))];
      }
      const parts = [];
      if (q.understood.length) parts.push(T("Understood: ") + q.understood.join(", "));
      if (q.terms.length && l.some((r) => !q.terms.every((w) => r.title.toLowerCase().includes(w)))) parts.push(T("also matches in ingredients"));
      const ai = defs.filter((f) => isOn.has(f.id) && f.ai && f.assigned < f.total);
      if (ai.length) parts.push(T`AI is still classifying “${ai.map((f) => f.name).join("“, „")}”`);
      return { items: l, hint: parts.join(" · "), terms: q.terms.join(" "), active: isOn.size > 0 || q.veggie || q.without.length > 0 || q.withoutFish };
    };
    const off = () => { isOn = new Set(); remember(); paint(); atChange(); };
    return { el, apply_now, off };
  }

  // ---------- cooking mode: full screen, one step per page, timer, screen stays on
  // subheading in the ingredient list (“## Für die Rösti”) -> text, otherwise null
  _about(z) { const m = /^\s*##\s*(.+)$/.exec(z || ""); return m ? m[1] : null; }
  // ingredient line as <li>: headings as their own line without a dot, otherwise scaled
  _zLi(z, f, css_class) {
    const u = this._about(z);
    return u ? this._el("li", "i-group", u) : this._el("li", css_class || null, this._scale(z, f));
  }
  // ingredient j of a recipe, with its mark: every view draws its ingredients with this
  _zShown(r, j, f, css_class) {
    const li = this._zLi(r.ingredients[j], f, css_class);
    this._zMark(li, r.ingredients[j], this._allergyAt(r, "ingredients", j));
    return li;
  }
  // somebody in the family must not eat what is named there (the server's answer: only the places, preferences.marks)
  _allergyAt(r, part, j) { return !!(r.allergy && (r.allergy[part] || []).includes(j)); }
  _allergyInSteps(r) {
    const places = r.allergy || {};
    return [places.steps, places.info].some((lines) => (lines || []).length > 0);
  }
  // what the marks cannot say: not (fully) checked, and found without a place this view shows (elsewhere)
  _allergyNotice(r, elsewhere = false, partlySaid = false) {
    const allergy = r.allergy || { unknown: true }, notices = [];
    if (allergy.more || elsewhere) notices.push(this._fitsNot());
    if (allergy.unknown) notices.push(this._el("div", "warning", T(FOOODIE_ALLERGY_UNCHECKED)));
    if (!partlySaid && (allergy.read_partly || []).length) notices.push(this._readPartly());
    return notices;
  }
  // draw now, and again once my own list is there (the first time in this page): the family's marks do not wait for it
  _withMine(draw) {
    const known = !!this._vl || !this._c.direct;
    draw();
    if (!known) this._myPreferences().then(draw);
  }
  // a recipe read before – not one whose marks are older than the last change of an allergy or comparison. One not
  // fully checked (or without marks, as saving returns it) is asked for again, but not at every redraw: once a minute
  _cached(id) {
    const r = this._rcache[id], a = r && (r.allergy || { unknown: true }), now = this._plan && this._plan.allergies;
    if (a && now && a.state !== now) return undefined;
    return a && a.unknown && Date.now() - ((this._rcacheAt || {})[id] || 0) >= 60000 ? undefined : r;
  }
  // a recipe changed here: kept as it is now, or (without r) read anew the next time. Counted, by which a read that is
  // still on its way sees that its answer is older than the change
  _recipeChanged(id, r) {
    const changes = this._rcacheChanges = this._rcacheChanges || {};
    changes[id] = (changes[id] || 0) + 1;
    if (r) this._rcache[id] = r; else delete this._rcache[id];
  }
  // the same for one part (picture, notes) of a recipe r that is open. change: recipe -> the part as it is now, asked
  // for r and for the kept one each: either may have been read later than the other
  _recipePartChanged(r, change) {
    const kept = this._rcache[r.id], now = kept && { ...kept, ...change(kept) };
    Object.assign(r, change(r));
    this._recipeChanged(r.id, now);
  }
  // read it now, and again if it or the language was changed here meanwhile: the answer may be the old one, without
  // what was added and the allergy warning at it. Overtaken by the answer to a later question: that one counts as long
  // as it is what is kept, also if this one failed. Refused for good is an answer, too: then nothing is kept
  async _recipeReadLatest(id) {
    const answered = this._rcacheRead = this._rcacheRead || {};
    const changes = this._rcacheChanges = this._rcacheChanges || {};
    const first = (this._recipeReads || 0) + 1;    // no answer in the end: what came since the first question is newer
    for (;;) {
      const no = this._recipeReads = (this._recipeReads || 0) + 1, kept = this._rcache, before = changes[id];
      let r, error = null;
      try { r = await this._api(`recipe/${id}`); }
      catch (e) { error = e; }
      // a sign-in page or a proxy answered, no recipe
      if (!error && (!r || !r.id)) error = new Error(T("Home Assistant not reachable"));
      const same = kept === this._rcache && before === changes[id], refused = error && fooodieSaidNo(error);
      const later = answered[id];
      if (later && later.no > (error && !refused ? first : no) && later.r === this._rcache[id]) return later.r;
      if (error && !refused) throw error;
      if (!same) continue;
      if (refused) { this._recipeChanged(id); throw error; }
      answered[id] = { no, r };
      kept[id] = r;
      (this._rcacheAt = this._rcacheAt || {})[id] = Date.now();
      return r;
    }
  }
  // read it now; Fooodie out of reach: the one read before, which then says that its marks may be old
  async _recipeFresh(id) {
    try {
      return await this._recipeReadLatest(id);
    } catch (e) {
      const old = this._rcache[id], refused = [401, 403].includes(Number(e && e.status));
      if (!old || refused) throw e;
      return this._marksOld(old);
    }
  }
  _marksOld(r) { return { ...r, allergy: { ...r.allergy, unknown: true } }; }
  // a view that stays open (recipe dialog, cooking mode, day, TV): after every load of the plan its marks are read
  // again if they are older than it, or incomplete. open(): is it still there? show(): draws the marks of r;
  // first: the answer the view did not wait for – its marks count only as long as nothing newer was asked;
  // renew: a recipe changed elsewhere is shown as it is now (nobody is cooking or writing in this view)
  _followMarks(r, open, show, first, renew) {
    let shown = r.allergy, asked = 0;         // its own: another view may share the recipe and draw first
    const take = (late) => {
      const now = this._plan && this._plan.allergies;
      if (renew && late && !this._sameText(late, r)) {
        Object.assign(r, late);
        shown = null;
      }
      const fits = late && this._sameText(late, r);         // else its places do not fit the text on the screen
      // another state than the plan's: older or newer, nobody knows – its marks, and that they may be old
      const old = !fits || (now && (late.allergy || {}).state !== now);
      const allergy = (old ? this._marksOld(fits ? late : r) : late).allergy;
      if (JSON.stringify(allergy) === JSON.stringify(shown)) return;
      r.allergy = shown = allergy;                   // in the recipe itself: a note being saved is written into it, too
      if (!old) r.compared = late.compared;
      show();
    };
    const look = async () => {
      const now = this._plan && this._plan.allergies;
      if (!open()) {
        if (this.isConnected) this._marksOpen.delete(look);     // else the card is only out of the page for a moment
        return;
      }
      if (!now) return;
      const no = asked += 1;                                // an answer still on its way was asked for another state
      if (shown && shown.state === now && !shown.unknown) return;
      const late = await this._recipeFresh(r.id).catch(() => null);
      if (open() && no === asked) take(late);             // else closed, or a newer question is on its way
    };
    (this._marksOpen = this._marksOpen || new Set()).add(look);
    if (first) first.then((late) => {
      if (open() && !asked && late !== r) take(late);       // r: it came in time and is what the view shows
      if (open()) this._marksCompare(shown);
    }).catch(() => {});
    else this._marksCompare(shown);
  }
  // an allergy was entered while the recipe was on its way: only a new plan says which of the two is older. Once for
  // these two: a load that fails draws the day anew, which comes back here
  _marksCompare(marks) {
    const now = this._plan && this._plan.allergies, pair = `${marks && marks.state} ${now}`;
    if (!now || !marks || marks.state === now || this._marksPair === pair) return;
    this._marksPair = pair;
    this._ts = 0;
    this._load();
  }
  // the recipe of a view drawn with the plan (day, TV): shown at once if it was read before, else when it is there
  async _showFollowed(id, box, show) {
    let r;
    try { r = this._cached(id) || await this._recipeFresh(id); }
    catch (e) {                                           // and none kept: asked again after the next load of the plan
      const retry = () => {
        if (!box.isConnected && this.isConnected) this._marksOpen.delete(retry);
        if (!box.isConnected) return;
        this._marksOpen.delete(retry);
        this._showFollowed(id, box, show);
      };
      (this._marksOpen = this._marksOpen || new Set()).add(retry);
      return;
    }
    // its own copy: cooking mode or a dialog may show the kept one, and the text there must not change
    r = { ...r };
    show(r);
    this._followMarks(r, () => box.isConnected, () => {
      const at = this.shadowRoot.activeElement, inside = at && box.contains(at);
      show(r);
      const same = inside && [...box.querySelectorAll("button")].find((b) => b.textContent === at.textContent);
      if (same) same.focus({ preventScroll: true });       // drawn anew: the keyboard goes on at the same place
    }, null, true);
  }
  // do the places of the marks in one fit the other?
  _sameText(a, b) {
    const text = (r) => JSON.stringify([r.ingredients, r.steps, r.view_steps, r.view_info]);
    return text(a) === text(b);
  }
  // the sign stays with the word after it; the line may break before it, or a long word pushes the mark off the screen
  _allergyMark(mine) {
    return this._el("span", "brand", (mine ? T(" ⚠ your allergy") : T(" ⚠ allergy")).replace("⚠ ", "⚠\u00a0"));
  }
  // one of my allergies or dislikes in an ingredient line; family: someone else's, as the server found it
  _zMark(li, z, family) {
    const heading = this._about(z), kind = heading ? this._stepAllergy(heading) && "allergy" : this._myHits(z);
    const mine = kind === "allergy";
    if (mine || family) {
      li.classList.add("allergy");
      li.title = mine ? T("Your allergy/intolerance") : T("Allergy or intolerance in the family");
      li.append(this._allergyMark(mine));
    } else if (kind) {
      li.classList.add("dislike");
      li.title = T("You don't like this");
      li.append(this._el("span", "brand", T(" · you don't like this")));
    }
  }
  // a mixed fraction (“1 1/2”, “1 1/16”) – “1 14/15 oz can” and “12 16/20 prawns” give a size (ingredients.py: MIXED)
  get _mixed() {
    return "\\d+\\s+(?:\\d\\s*\\/\\s*\\d|1\\s*\\/\\s*\\d\\d|[57]\\s*\\/\\s*12|(?:[3579]|1[13])\\s*\\/\\s*16|"
      + "15\\s*\\/\\s*16(?!\\s*(?:-\\s*(?:oz|ounces?)(?![a-z])|(?:oz|ounces?)\\.?[\\s-]+(?:cans?|tins?|jars?|bottles?|"
      + "bags?|box(?:es)?|cartons?|containers?|pack(?:s|ets?|ages?)?|pkgs?|tubs?)(?![a-z]))))(?!\\d)";
  }

  // ---------- servings: convert amounts at the start of the line (“2 EL”, “½ Bund”, “2-3 Zwiebeln”, “1,5 l”)
  _scale(line, f) {
    const same = !f || Math.abs(f - 1) < 1e-9;
    if (same && !/^\s*(?:ca\.\s*)?\d+\.\d/i.test(line)) return line;      // unchanged – except “0.5 Bund” from the import: in German as “½ Bund”
    if (same) f = 1;
    const BR = { "½": 0.5, "⅓": 1 / 3, "⅔": 2 / 3, "¼": 0.25, "¾": 0.75, "⅛": 0.125 };
    // mixed fractions (“1 1/2”) before simple numbers; “ca.”/“etwa” in front stays
    const number = "(" + this._mixed + "|\\d+[.,]\\d+|\\d+\\s*\\/\\s*\\d+|\\d+\\s*[½⅓⅔¼¾⅛]|\\d+|[½⅓⅔¼¾⅛])";
    const m = line.match(new RegExp("^(\\s*(?:ca\\.|circa|etwa|ungefähr|ggf\\.)?\\s*)" + number + "(?:(\\s*(?:[-–‑‒−]|bis|to|oder|or|o|ou)\\s*)" + number + ")?", "i"));
    if (!m) return line;
    // “1.000 g” is a thousand grams, “1.250 kg” one and a quarter kilos: a dot before three digits groups thousands except
    // before a large unit (kg, l, EL, cup) – and “0.125 l” never; the server reads it the same way
    const small = !/^\s*(?:kg|kilo\p{L}*|l|lit(?:er|re|ro|ri|res|ers)?|dl|cl|el|tl|tbsp|tsp|tablespoons?|teaspoons?|cups?|lbs?|pounds?|oz|ounces?|esslöffel|teelöffel|tbs|tbsps|tsps|cucharadas?|cucharaditas?|cuillères?|cucchiai[oa]?|cucchiain[oi]|eetlepels?|theelepels?|tazas?|tasses?|tazz[ae]|kopjes?)(?![\p{L}])/iu.test(line.slice(m[0].length));
    const value = (t) => {
      t = t.trim();
      if (small && /^[1-9]\d{0,2}\.\d{3}$/.test(t)) t = t.replace(".", "");
      t = t.replace(",", ".");
      const mm = t.match(/^(\d+)\s*([½⅓⅔¼¾⅛])$/); if (mm) return Number(mm[1]) + BR[mm[2]];
      const gb = t.match(/^(\d+)\s+(\d+)\s*\/\s*(\d+)$/);
      if (gb) return Number(gb[1]) + Number(gb[2]) / Math.max(1, Number(gb[3]));
      if (BR[t]) return BR[t];
      if (t.includes("/")) { const [x, y] = t.split("/"); return Number(x) / Math.max(1, Number(y)); }
      return Number(t);
    };
    const fmt = (x) => {
      if (x >= 20) return String(Math.round(x));
      if (x > 0 && x < 0.2) return String(Number(x.toPrecision(x < 0.01 ? 1 : 2))).replace(".", ",");   // ½ of 0.1 g saffron: not “0”
      const g = Math.round(x * 4) / 4, d = Math.round(x * 3);
      if (x < 3 && d % 3 && Math.abs(x - d / 3) < 0.02) return (Math.floor(d / 3) || "") + (d % 3 === 1 ? "⅓" : "⅔");
      if (Math.abs(x - g) > 0.06) return String(Math.round(x * 10) / 10).replace(".", ",");
      const whole = Math.floor(g), rest = g - whole, br = { 0.25: "¼", 0.5: "½", 0.75: "¾" }[rest] || "";
      return (whole ? String(whole) : "") + br || "0";
    };
    let fresh = m[1] + fmt(value(m[2]) * f);
    // a range keeps its dash, a choice its word: “2–3 eggs” → “4–6”, “2 or 4 eggs” → “4 or 8”
    if (m[4]) fresh += (/^\s*(?:[-–‑‒−]|bis|to)\s*$/i.test(m[3]) ? "–" : m[3]) + fmt(value(m[4]) * f);
    return fresh + line.slice(m[0].length);
  }
  // amounts inside a step text follow the servings – only where an ingredient of the list follows the amount directly
  // (“200 g Mehl”, “2 EL Öl”, “3 Eier”, “3 large eggs”, “2 slices of bread”). Everything else stays as written
  // (“20 Minuten”, “180 degrees”, “a 2 l saucepan”, “mit 2 Gabeln”, “gas mark 4”): the list beside it has the amounts
  _scaleText(text, f, ingredients = []) {
    if (!f || Math.abs(f - 1) < 1e-9) return text;
    const tail = String(text).slice(5000);                    // a step, not a book: only the first 5000 characters are read
    text = String(text).slice(0, 5000);
    const names = new Set(), mods = new Set();
    // words of the list, each as written and without its ending (Eier, Eiern – Ei; eggs – egg; onions – onion); a size
    // or time in the list (“1 cm Ingwer”) is no name
    // whole words with or without their ending: “saucepans” is no “sauce”, “Tomate” is “Tomaten”
    const IRREGULAR = { uova: "uovo", eieren: "ei", eier: "ei", eiern: "ei", oeufs: "oeuf", "œufs": "œuf", huevos: "huevo" };   // eggs
    const keys = (w) => {
      w = IRREGULAR[w] || w;
      const bare = w.length > 3 ? w.replace(/(?:ern|er|en|es|s|n)$/, "") : w;
      return [w, bare, bare.length > 3 ? bare.replace(/e$/, "") : bare];
    };
    const NOT = new Set(["cm", "mm", "min", "minute", "minuten", "std", "stunde", "stunden", "sek", "sekunden", "grad", "stufe", "tage",
      "minutos", "minuti", "minuut", "heure", "heures", "hora", "horas", "ore", "uur", "secondes", "segundos", "secondi", "grados", "gradi", "degrés",
      "inch", "inches", "minutes", "hour", "hours", "seconds", "days", "mins", "hrs", "hr", "secs", "sec", "h", "day", "tag", "minuto",
      "mn", "degrees", "degree", "f", "c", "watt", "w", "mal", "times", "percent", "prozent", "pourcent", "per", "cento", "procent",
      // every time word of the six languages: “30 seconden de melk” is no milk
      "seconde", "seconden", "minuten", "uur", "uren", "dag", "dagen", "segundo", "segundos", "minuto", "secondo", "giorno", "giorni",
      "día", "días", "jour", "jours", "minute", "seconde", "semaine", "semaines", "woche", "wochen", "week", "weeks", "weken", "settimana", "semana", "s"]);
    const SIZE = /^(?:groß|gross|klein|mittel|mittelgroß|frisch)(?:e[nmrs]?)?$|^(?:large|small|medium|big|fresh)$/;   // “4 große Stücke”, not “Frischkäse”
    const LINK = new Set(["und", "oder", "mit", "von", "vom", "zum", "zur", "für", "der", "die", "das", "ein", "eine", "and", "or", "with",
      "of", "for", "the", "an", "de", "du", "la", "le", "et", "ou", "avec", "con", "en", "van", "met", "het", "een"]);
    // “Roll chocolate, nuts and the dough into”: things joined by “and” – not a second action (“… and stir into”)
    const ARTICLE = "(?:(?:the|an?|die|den|das|de|het)\\s+)?", THING = ARTICLE + "\\p{L}+";
    const JOINED = THING + "(?:\\s+\\p{L}+)?(?:,\\s+" + THING + ")*,?\\s+(?:and|und|en)\\s+" + ARTICLE;
    // (an instruction, not “rolled oats”; the last thing is an ingredient or the dough, else it is a second action)
    const INTO = new RegExp("(?:^|[^\\p{L}])(?:rolle?|shape|forme?|divide|teile|rol|vorm|verdeel|"
      + "(?:rollen|formen|teilen)\\s+sie)\\s+" + JOINED
      + "(\\p{L}+)\\s+(?:into|to|zu|in|tot)\\s+$", "iu");
    const DOUGH = /^(?:doughs?|teig|mass[ea]?|mixture|mischung|deeg|mengsel|nuts|nüsse|noten|herbs|kräuter|kruiden)$/;
    // German names the action last: “Die Schokolade und den Teig zu 20 g Schokolade Kugeln rollen”
    const SHAPING = /^(?:rollen|formen|teilen|drehen)$/;
    // “façonner en boules de 20 g”, “bolas de 20 g”, “palline da 20 g”, “balletjes van 20 g”
    const PIECES_OF = new RegExp("(?:^|[^\\p{L}])(?:en|in|into|zu|tot|shape|form(?:e[rz]?|a|are?|ate)?|"
      + "vorm|maak|haz|fai|rolle?|(?:rollen|formen)\\s+sie)\\s+(?:des\\s+)?"
      + "(?:boules?|boulettes?|bolas?|bolitas?|albóndigas?|pallin[ae]|polpett[ae]|balletjes?|bolletjes?|balls?|"
      + "kugeln?|bällchen)\\s+(?:(?:de|da|di|van|of|von|à|zu)\\s+|d['’])"
      + "(?:(?:je|ca\\.?|circa|etwa|about|environ|un[oa]s|ongeveer)\\s+)?$", "iu");
    const joined = (text) => {
      const said = text.replace(/(die|der|einer?|the|a)\s+form(?=\s)/giu, "$1");       // “die Form”: a tin
      const last = ((INTO.exec(said) || [])[1] || "").toLowerCase();
      return DOUGH.test(last) || isName(last);
    };
    // “in 4 Stücke schneiden”
    const CUT = new RegExp("^(?:stück(?:e|en)?|scheiben?|streifen|teil(?:e|en)?|hälften?|viertel|kugeln?|pieces?|"
      + "chunks?|slices?|cubes?|strips?|half|halves|quarters?|balls?|balletjes?|bolletjes?)$");
    const skip = (w) => NOT.has(w) || LINK.has(w) || SIZE.test(w) || CUT.test(w);          // “4 and”, “2 Minuten” (“Minutensteak”!)
    const num = "(?:" + this._mixed + "|\\d+[.,]\\d+|\\d+\\s*\\/\\s*\\d+|\\d+\\s*[½⅓⅔¼¾⅛]|\\d+|[½⅓⅔¼¾⅛])";
    const unit = "(?:kg|g|mg|ml|cl|dl|l|L|Liter|Gramm|Kilo|grams?|liters?|litres?|gramos?|grammes?|grammi|grammo|kilos?|litros?|litri|mililitros?|millilitres?|millilitri|cucharadas?|cucharaditas?|cuillères?|cucchiai|cucchiaini|eetlepels?|theelepels?|tazze|tazas?|tasses?|kopjes?|EL|TL|Esslöffel|Teelöffel|Prisen?|Tassen?|Becher|Dosen?|tablespoons?|teaspoons?|Packung(?:en)?|Päckchen|Pck\\.|Messerspitzen?|Msp\\.|Spritzer|Handvoll|Bund|Stück|Scheiben?|Zehen?|Zweige?|Stiele?|slices?|pieces?|cups?|tbsp|tsp|oz|lbs?)";
    const re = new RegExp(`(^|[^\\p{L}\\d.,/:⁄])(${num}(?![:⁄]\\d)(?:\\s*(?:[-–‑‒−]|bis|to|oder|or|o|ou)\\s*${num})?)(\\s*)(${unit}\\.?(?:\\s*\\/\\s*${num}\\s*${unit}\\.?)?(?!\\p{L})|\\p{L}+|×)`, "giu");   // “100g/3.5oz”: one amount, two units
    const isUnit = new RegExp(`^${unit}$`, "iu");                       // “Tbsp”, “EL”, “Ml”
    const unitWord = new RegExp(`^${unit}$`, "iu");                   // “2 cups flour”: “cups” is no name
    // the names of the list only, as the server reads them: “Fett für das Blech” or “(für die Form)” name no Blech or Form
    for (const z of ingredients || []) {
      if (/^\s*#/.test(String(z))) continue;                     // “## Cake tins”: a heading, no ingredient
      // only the name: no note in brackets, nothing after a comma (“butter, at room temperature”) or a purpose
      // (“Öl zum Frittieren”, “salt to taste”, “Fett für das Blech”)
      const name = String(z).slice(0, 500).toLowerCase().replace(/\([^)]*\)/g, " ").split(/,(?!\d)/)[0]
        .split(/(?:^|[^\p{L}])(?:für|for|pour|per|para|voor|zum|zur|to|at|as|nach|à|au|al|typ|type|tipo|größe|grösse|size|klasse)(?![\p{L}])/u)[0];
      // the ingredient itself is the last word of each part (“1 red onion” – onion, “Salz und Pfeffer” – Salz, Pfeffer)
      for (const part of name.split(/(?:^|[^\p{L}])(?:und|and|oder|or|&)(?![\p{L}])/u)) {
        // a preparation after the name is no name: “200 g Parmesan gerieben”, “1 onion, chopped”
        const words = (part.match(/\p{L}{2,}(?:-\p{L}+)*/gu) || []).filter((w) => !skip(w) && !unitWord.test(w)
          && !/^(?:gerieben|gehackt|gewürfelt|geschnitten|geschält|gekocht|zerlassen|grated|chopped|diced|sliced|minced|melted|cooked|peeled)$/.test(w));
        if (words.length) keys(words[words.length - 1]).forEach((k) => names.add(k));
        // the base word of a German compound counts too: “Olivenöl” – “2 EL Öl”, “Weizenmehl” – “200 g Mehl”
        const head = words.length && /(öl|mehl|zucker|milch|sahne|butter|käse|brühe|essig|salz|pfeffer|nudeln|reis|saft|wein|soße|sauce)$/.exec(words[words.length - 1]);
        if (head && head.index > 0) keys(head[1]).forEach((k) => names.add(k));
        words.slice(0, -1).forEach((w) => mods.add(w));          // “olive” of “olive oil”, “brown” of “brown sugar”
      }
    }
    const PACK = /^(?:dosen?|cans?|tins?|packung(?:en)?|päckchen|packs?|packages?|becher|gläser|glas|jars?|beutel|bags?|x|×)$/i;   // a package, “2 x 400 g”
    const PACK_LEAD = new RegExp(`(?:^|[^\\p{L}])${PACK.source.slice(1, -1)}\\s*(?:of|à|a|zu|containing|with|mit|je|\\()?\\s*$`, "iu");   // “2 Dosen à …”
    const isName = (w) => !skip(w) && keys(w).some((k) => names.has(k));
    return String(text).replace(re, (all, before, amount, space, dual, at, whole) => {
      if (/(?:^|\D)[1-9]\d{0,2}[.,]\d{3}(?!\d)/.test(amount)) return all;     // “1,000 g”, “1.125 l”: a thousand or one? left as is
      if (/^0\d/.test(amount) || /\b(?:typ|type|tipo)\s*$/i.test(whole.slice(0, at + before.length))) return all;
      // a range goes up: “2 to 1 flour to water” is a ratio, not a range
      const ends = amount.split(/\s*(?:[-–‑‒−]|bis|to)\s*/i).map((x) => Number(x.replace(",", ".")));   // a choice (“4 or 2”) may go down
      if (ends.length === 2 && ends.every(Number.isFinite) && ends[1] <= ends[0]) return all;   // “Type 405 Mehl”, “00 flour”
      const two = dual.match(/^(\S+?)(\s*\/\s*)(.+)$/s), cut = two && isUnit.test(two[1].replace(/\.$/, "")) ? 1 : -1;   // “g / 3.5 oz”
      const word = cut > 0 ? two[1] : dual, low = word.toLowerCase().replace(/\.$/, "");     // “tbsp.”: the unit
      if (cut > 0 && /(?:^|\D)[1-9]\d{0,2}[.,]\d{3}(?!\d)/.test(two[3])) return all;              // “1000 g / 2.205 lb”: ambiguous
      // only the text right before the amount: every check looks at its end, and a whole long step before each amount
      // let the patterns with spaces backtrack for seconds (F16)
      const lead = whole.slice(Math.max(0, at + before.length - 200), at + before.length);
      if (/\d(?:\s|[ \u00a0]{2,})$/.test(lead)) return all;   // “1 500 g”: part of a bigger number
      if (new RegExp(`\\d\\s*${unit}\\.?\\s+$`, "iu").test(lead)) return all;           // “1 lb 8 oz”: the second part of one amount
      if (/\d\s*[:⁄/]\s*$/.test(lead) || /^\s*[:⁄]\s*\d/.test(whole.slice(at + before.length + amount.length))) return all;   // “2 : 1”
      if (/\d\s*\p{L}{0,12}\.?\s*(?:[-–‑‒−]|\s(?:bis|to|oder|or|ou|o))\s*$/iu.test(lead)) return all;            // “100 g–200 g”: the end of a range, kept with its start
      if ((CUT.test(low) || /^würfel/.test(low)) && /(?:^|[^\p{L}])(?:in|into|en|zu)\s*$/iu.test(lead)) return all;   // “in 12 Scheiben/Würfel schneiden”
      // the size of one piece: “je 50 g”, “50 g each”, “40 g pro Stück”
      if (/(?:^|[^\p{L}])(?:je|à|each|per|pro|for\s+every|each\s+with|(?:pro|per|por|par)\s+(?:person|persona|personne|persoon|serving|portion|porción|portion|porzione))\s*$/iu.test(lead)) return all;   // “pro 100 g”, “Pro Person 1 Ei”
      if (/^\s+(?:each(?!\s+of(?![\p{L}]))|je\s+stück|pro\s+(?:stück|kugel|portion)|per\s+piece)(?![\p{L}])/iu.test(whole.slice(at + all.length))) return all;
      // a number that names something: “aus Schritt 1”, “Stufe 2”, “gas mark 4”, “Nr. 3”
      if (/(?:^|[^\p{L}])(?:schritt|step|étape|paso|passo|stap|stufe|mark|level|nr\.?|no\.?|nummer|number|punkt|seite|page)\s*$/iu.test(lead)) return all;
      // what one package holds: “2 cans of 400 g”, “2 Dosen à 400 g”, “1 Packung (500 g)” – the count already changes
      if (PACK_LEAD.test(lead) || /\d\s*[x×]\s*$/i.test(lead)) return all;                  // also “2 x 400 g”
      // an ingredient of the list right after the amount: the word itself (“3 Eier”), or the word after the unit,
      // a size word (“3 large eggs”) or “of”/“de” (“2 slices of bread”) – nothing else between
      let rest = whole.slice(at + all.length);
      if (PACK.test(low)) rest = rest.replace(/^\s*(?:of|à|a|zu|containing|with|mit|je|\()?\s*\d+(?:[.,]\d+)?\s*\p{L}+\.?\)?/u, " ");   // “2 cans of 400 g tomatoes”
      // a share or a concentration: “1 egg per person”, “100 g pasta per person”, “2 g salt per 100 g flour”,
      // “10 g salt per litre of water”, “je Liter”, “for each serving”, “at a time” – the amount is not the recipe's
      if (/^(?:\s+\p{L}+){0,3}\s*(?:(?:per|pro|je|por|par|for\s+every|for\s+each|für\s+jede[nr]?|auf\s+je|à\s+la|chaque|cada|ogni|elke?)\s+[\p{L}\d]|(?:at\s+a\s+time|a\s+persona|a\s+testa)(?![\p{L}]))/iu.test(rest)) return all;
      if (NOT.has(low)) return all;                                          // “3 cm Ingwer”, “20 Minuten Reis”: a size or time
      // “d’huile”, “l’olio”: the elided article is no word of its own
      const ahead = (rest.replace(/(\s)(?:d|l|dell|dall|all|nell|sull|qu)['’]/giu, "$1").match(/^(?:\s+\p{L}+(?:-\p{L}+)*){1,4}/u) || [""])[0].trim().toLowerCase().split(/\s+/);
      const COUNT = /^(?:cloves?|sprigs?|stalks?|heads?|leaves|leaf|bunch(?:es)?|handfuls?|pinch(?:es)?|dash(?:es)?|knobs?|rashers?|fillets?|gousses?|brins?|feuilles?|spicchi|rametti|dientes|ramitas|teentjes|takjes|blaadjes)$/;
      const OF = /^(?:of|de|di|d|van|du|des|del|dei|della|dello|delle|degli|dal|dalla)$/, ART = /^(?:the|der|die|das|den|dem|le|la|les|il|el|los|las|het)$/;
      // between amount and ingredient may stand how it is cut or prepared: “200 g gehackte Mandeln”, “cubes of tofu”
      const PREP = /^(?:each|sliced|chopped|diced|grated|minced|melted|cooked|cubes?|pieces?|gehackte?n?|geriebene?n?|gewürfelte?n?|geschnittene?n?|geschälte?n?|gekochte?n?|zerlassene?n?|weiche?n?|kalte?n?|warme?n?)$/;
      // the next words up to the ingredient: at most three that describe it (“all-purpose”, “large”, “of”, “olive”)
      const reach = (from) => {
        for (const x of ahead.slice(from, from + 4)) {
          if (isName(x)) return true;
          if (!(SIZE.test(x) || OF.test(x) || PREP.test(x) || mods.has(x) || ART.test(x))) return false;     // “100 g of the flour”
        }
        return false;
      };
      // a word between number and ingredient describes it (“2 red onions”, “3 large eggs”) – not “2 remaining eggs”
      const REST = /^(?:remaining|other|more|übrigen|restlichen|anderen|weiteren|mehr|autres|otros|altri|andere|parts?|teile?|parties?|partes?|parti|delen?)$/;   // “2 parts flour”: a ratio
      const counted = isUnit.test(word.replace(/\.$/, "")) || PACK.test(low);
      if (/\.$/.test(dual) && /^\s+\p{Lu}/u.test(rest)) return all;               // “Use 2 g. Oil the pan.”: the sentence ended
      if (counted && !PACK.test(low) && PACK.test(ahead[0] || "")) return all;          // “a 400 g can of tomatoes”: the size of the can
      // without a unit a word in between must describe the ingredient – not “½ the butter”, “2 remaining eggs”
      const named = isName(low) || (counted ? reach(0) : !REST.test(low) && !LINK.has(low) && !OF.test(low) && low.length > 2
        && (isName(ahead[0]) || (COUNT.test(low) && OF.test(ahead[0]) && isName(ahead[1] || ""))));   // “2 cloves of garlic”, not “2 pots of water”
      if (!named) return all;
      const at2 = ahead.findIndex((x) => isName(x));                                 // “20 g chocolate balls”: the size of one ball
      if (counted && at2 >= 0 && CUT.test(ahead[at2 + 1] || "")
        && /(?:^|[^\p{L}])(?:roll|shape|form|formen|rollen|forme|façonner|formar|formare|vormen|rollen|divide|teilen)[\p{L}]*\s+(?:(?!(?:and|und|then|dann|et|puis|y|luego|e|poi|en|dan)\s)\p{L}+\s+){0,5}$/iu.test(lead.slice(-80))) return all;   // a shaping verb before it
      if (counted && at2 >= 0 && CUT.test(ahead[at2 + 1] || "")
        && (joined(lead.slice(-120)) || (SHAPING.test(ahead[at2 + 2] || "") && /\szu\s+$/iu.test(lead)))) return all;
      if (counted && PIECES_OF.test(lead.slice(-60))) return all;
      // “Kugeln von 20 g Schokolade formen”
      if (counted && at2 >= 0 && SHAPING.test(ahead[at2 + 1] || "")
        && /(?:kugeln|bällchen)\s+von\s+$/iu.test(lead)) return all;
      return before + this._scale(amount + space + word, f) + (cut > 0 ? two[2] + this._scale(two[3], f) : "");
    }) + tail;
  }
  _portionsChoice(r, atChange) {
    this._servingsMap();
    const base = r.servings || 4;
    const z = this._el("div", "servings");
    const number = this._el("span", "p-number");
    AppleFooodieCard.servingsOpen();               // lets closed controls go (a wall panel is never reloaded)
    (window.__fooodieServingsOpen = window.__fooodieServingsOpen || new Map()).set(z, String(r.id));
    let last = 0;
    const reveal = () => { const n = last = this._servingsMap()[r.id] || base; number.textContent = `${n} ${n === 1 ? T("serving") : T("Servings")}`; };
    // (only a number that changed: a redraw of the cooking mode takes a note being typed with it)
    z._refresh = () => { window.__fooodieServingsOpen.set(z, String(r.id)); if ((this._servingsMap()[r.id] || base) === last) return; reveal(); atChange(this._factor(r)); };
    // (known again: the card may have been off the page for a while)
    const put = (d) => { window.__fooodieServingsOpen.set(z, String(r.id)); this._servingsChange(r, d); };
    z.append(this._button("−", () => put(-1), "button round"), number, this._button("+", () => put(1), "button round"));
    if (!r.servings) z.append(this._el("span", "small", T("(recipe gives no number – 4 assumed)")));
    reveal();
    return z;
  }
  _factor(r) {
    this._servingsMap();
    return (this._servings[r.id] || r.servings || 4) / (r.servings || 4);
  }

  // notes (comments) on the recipe: list + input. step = index or null (whole recipe)
  // typed: the field of the same place drawn before, which may hold a note being typed
  _notes(r, step, afterSave, typed) {
    const w = this._el("div", "notes");
    const items = (r.comments || []).filter((k) => (step === undefined ? true : (k.step ?? null) === step));
    const others = (recipe, id) => (recipe.comments || []).filter((k) => k.id !== id);
    for (const k of items) {
      const z = this._el("div", "note");
      const when = new Date(k.ts * 1000).toLocaleDateString(fooodieLocale(), { day: "numeric", month: "short", year: "2-digit" });
      // (a step not shown as one, e.g. a tip: without a number)
      const shownAt = step === undefined && k.step != null ? this._recipeSteps(r).origin.indexOf(k.step) : -1;
      z.append(this._el("div", "meta", `💬 ${this._before(k.who || "?")} · ${when}` + (shownAt >= 0 ? T` · for step ${shownAt + 1}` : "")),
        this._el("div", "note-text", k.text));
      if (this._may && (k.who === this._who || this._admin)) z.append(this._button(T("delete"), async () => {
        if (await this._run(() => this._api(`recipe/${r.id}/comment_away`, { id: k.id }), false)) {
          this._recipePartChanged(r, (x) => ({ comments: others(x, k.id) })); afterSave();
        }
      }, "link"));
      w.append(z);
    }
    if (this._may) {
      const field = typed || this._el("textarea", "input"); field.rows = 2;
      field.placeholder = step == null ? T("Note on the recipe – e.g. “less salt next time”") : T("Note on this step …");
      const save = this._button(T("Save note"), async () => {
        const text = field.value.trim();
        if (field._saving) return;             // sent already with the button drawn before (Copilot): not twice
        if (!text) { this._message(T("Write the note in the field first.")); field.focus(); return; }
        field._saving = true;
        const x = await this._run(() => this._api(`recipe/${r.id}/comment`, { text, step: step ?? null }), false);
        field._saving = false;
        if (x && field.value.trim() === text) field.value = "";          // the field may be kept (typed)
        if (!x) return;
        const note = { id: x.id, who: this._who, text, step: step ?? null, ts: Date.now() / 1000 };
        this._recipePartChanged(r, (x) => ({ comments: [...others(x, note.id), note] }));
        this._message(T("Note saved")); afterSave();
      }, "button");
      w.append(field, save);
    }
    return w;
  }

  // ---------- cooking mode: full screen, step by step, ingredients per step, servings, notes, timer
  // Keep the display on in cooking mode. The browser's own lock exists only over https, and in the Home Assistant app
  // on an iPhone it often does not hold. There a silent video helps, but Safari lets the display sleep while a video is
  // muted, has no sound track or runs in a loop. So it plays with its silent sound and jumps back before its end.
  // Firefox is content with a muted one. Chrome would need it large or audible, there only the lock counts.
  _awakeWay() {
    const agent = navigator.userAgent;
    const apple = /iPad|iPhone|iPod/.test(agent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    if (apple && (!navigator.wakeLock || /Home Assistant/.test(agent))) return "sound";
    return !navigator.wakeLock && /Firefox/.test(agent) ? "muted" : "lock";
  }
  _awakeOn() {
    this._awakeOff();
    this._awake = true;
    const way = this._awakeWay(), rest = () => this._awakeRest();
    const grab = async (event) => {
      if (!this._awake) return;
      if (document.visibilityState !== "visible") { rest(); return; }
      const lock = this._awakeLock();
      const held = await (way === "lock" ? lock : this._awakePlay());
      if (held) clearTimeout(this._awakeLook);
      else this._awakeMissed(Boolean(event && event.type === "click"));
    };
    const listen = (how) => {
      document[how]("visibilitychange", grab);
      this.shadowRoot[how]("click", grab, true);           // before the buttons, which keep their click to themselves
      window[how]("pagehide", rest); window[how]("pageshow", grab);           // Home Assistant takes the frame away
    };
    listen("addEventListener");
    this._awakeQuit = () => listen("removeEventListener");
    this._awakeFetch = grab;
    grab();
  }
  // in the tap that opens cooking mode, before the recipe loads: only a video started by a tap may play by itself later
  _awakeTap() {
    if (this._awakeWay() === "sound") this._awakePlay().then(() => { if (!this._awake) this._awakeOff(); });
  }
  async _awakeLock() {
    if (this._lock && !this._lock.released) return true;
    try {
      const lock = await navigator.wakeLock.request("screen");
      const needed = this._awake && (!this._lock || this._lock.released);      // not ended or answered twice meanwhile
      if (!needed) { lock.release(); return true; }
      this._lock = lock;
      // given back by the browser while cooking mode is open (a low battery): asked for again a moment later. Only the
      // lock: a video may be resting for another player of this page
      lock.onrelease = () => setTimeout(async () => {
        if (!this._awake || this._lock !== lock) return;
        if (!await this._awakeLock() && this._awakeWay() === "lock") this._awakeMissed(false);
      }, 1000);
      return true;
    } catch (x) { return false; }                               // not there without https, or refused
  }
  // “ambient” plays beside the music of other apps; where that is not possible, the video would stop it
  _awakeBesideMusic() {
    const sound = navigator.audioSession;
    if (sound && sound.type === "auto") { sound.type = "ambient"; this._awakeSound = true; }
    return Boolean(this._awakeSound && sound.type === "ambient");     // no other part of the page has changed it
  }
  _awakeSoundBack() {
    if (this._awakeSound && navigator.audioSession.type === "ambient") navigator.audioSession.type = "auto";
    this._awakeSound = false;
  }
  async _awakePlay() {
    const muted = this._awakeWay() === "muted";
    if (!muted && !this._awakeBesideMusic()) { this._awakeRest(); return false; }
    const v = this._awakeVideo = this._awakeVideo || this._awakeVideoNew();
    if (!v.isConnected) this.shadowRoot.append(v);
    v.muted = muted;
    try { if (v.paused) await v.play(); } catch (x) { /* needs a tap, or cannot be read */ }
    const plays = !v.paused && !v.error;
    if (!plays) this._awakeSoundBack();
    return plays;
  }
  _awakeVideoNew() {
    const v = document.createElement("video");
    v.playsInline = true;
    v.setAttribute("playsinline", ""); v.setAttribute("aria-hidden", "true");
    v.style.cssText = "position:fixed;left:0;bottom:0;width:2px;height:2px;opacity:0.01;pointer-events:none;";
    v.addEventListener("timeupdate", () => { if (v.currentTime > 20) v.currentTime = 0; });
    // stopped by something else, such as a call: not at once again, it would stop another player of this page
    v.addEventListener("pause", () => {
      if (v.paused) { v.muted = true; this._awakeSoundBack(); }                       // else it plays again already
      if (document.visibilityState === "visible") this._awakeMissed(false);
    });
    // Safari goes on by itself after Siri: first beside the music again, then with its sound
    v.addEventListener("play", () => {
      if (v.muted && this._awake && this._awakeWay() === "sound") this._awakeFetch();
    });
    v.src = AWAKE_VIDEO;
    return v;
  }
  // the app is in the background or the phone locked: muted, so that no player shows on the lock screen
  _awakeRest() {
    clearTimeout(this._awakeLook);
    if (this._awakeVideo) { this._awakeVideo.muted = true; this._awakeVideo.pause(); }
    this._awakeSoundBack();
  }
  // the display may go dark: say so, unless it is held after all a moment later
  _awakeMissed(tapped) {
    clearTimeout(this._awakeLook);
    this._awakeLook = setTimeout(() => {
      const video = this._awakeVideo, locked = this._lock && !this._lock.released && this._awakeWay() === "lock";
      const held = locked || (video && !video.paused && !video.error);
      if (!this._awake || document.visibilityState !== "visible" || held) return;
      const sound = navigator.audioSession;                       // in use by another part of the page: no tap helps
      const ours = !sound || ["auto", "ambient"].includes(sound.type);
      if (video && !tapped && ours) this._message(T("Tap the screen once so that the display stays on."));
      else this._awakeHint();
    }, 2000);
  }
  _awakeHint() {
    try {
      if (localStorage.getItem("fooodie_awake_hint")) return;
      localStorage.setItem("fooodie_awake_hint", "1");
    } catch (x) { /* then it comes each time */ }
    this._message(T("Fooodie cannot keep the display on here. Set a longer time in the settings of your device."));
  }
  _awakeOff() {
    this._awake = false;
    if (this._awakeQuit) this._awakeQuit();
    this._awakeQuit = null;
    if (this._lock) this._lock.release().catch(() => { /* released already */ });
    this._lock = null;
    this._awakeRest();
    if (this._awakeVideo) this._awakeVideo.remove();              // kept: started by a tap once, it may play again
  }
  // phone: the recipe is loaded first – the cooking mode already counts as opening (no welcome/news dialog in between)
  async _cookFromPlan(id, date) {
    this._awakeTap();
    const from = this.shadowRoot.activeElement;      // before loading: the button that was pressed
    this._cookLoading = (this._cookLoading || 0) + 1;      // a count: another start (or _cooking_mode) keeps its own mark
    const gone = this._cookGone, asked = this._viewCall, page = fooodieCook();
    const no = ++page.starts;                        // its place from the tap on: one after it, on any card, comes first
    page.loading.add(this);
    let rz;
    try {
      rz = this._cached(id) || await this._run(() => this._recipeFresh(id), false);
    } finally {
      this._cookLoading -= 1;              // _cooking_mode, called right after, sets its own mark before it waits
      this._cookLoaded();
    }
    if (gone !== this._cookGone) return;   // the card was taken away while the recipe loaded
    if (rz && !(rz.steps || []).length) this._message(T("This recipe has no steps."));      // (nothing came of it: others are not touched)
    else if (rz && no > page.last && asked === this._viewCall) this._cooking_mode(rz, date, from, null, no);
    this._tapLater();                    // no cooking mode came of it: what waited for it goes on
  }

  // the recipe is there, or nothing comes of the start any more (over): the other cards need not wait for it (they look
  // again a moment later: if cooking mode opens, they go on waiting)
  _cookLoaded(over = false) {
    if (!over && (this._cookStarting || this._cookLoading > 0)) return;
    fooodieCook().loading.delete(this); this._tapOthers();
  }
  _tapOthers() {
    for (const page of Object.values(window.__fooodieTimerPages || {})) {
      for (const c of page.cards) if (c !== this) c._tapLater();
    }
  }
  // cooking mode ends – also one still loading its recipe: its answer coming later opens nothing (the card is gone for
  // good; it would hide the page's scroll bars for good – Gemini 3.4)
  _cookEnd() {
    this._cookCalledOff();
    this._cookRun = (this._cookRun || 0) + 1;
    this._cookGone = (this._cookGone || 0) + 1;      // also for a start from the plan, which has no run of its own yet
    this._cookCleanup?.();
    this._cookLoaded(true);
  }
  // someone closed or left what was still opening again (_cookWaits): the browser forgets it at once – the page may be
  // loaded anew, or another card come, before the recipe has answered
  _cookCalledOff() {
    const x = this._cookWaits;
    if (!x || this._cookOut) return;
    this._cookWaits = null;
    if (fooodieCook().card !== this) return;
    // Fooodie knows it from before the reload
    this._cookKeep(null); this._cookEnded(x.recipe.id, x.step || 0, x.session);
  }
  // for anything around the card (a wall tablet that hides its bars, another card): “fooodie-cooking” on the window when
  // cooking mode opens and closes; also on the page around the frame Home Assistant shows Fooodie in
  _cookSay(active, recipe_id) {
    const all = [window];
    try { if (window.parent && window.parent !== window && window.parent.document) all.push(window.parent); } catch (e) { /* other origin */ }
    for (const w of all) w.dispatchEvent(new CustomEvent("fooodie-cooking", { detail: { active, recipe_id } }));
  }
  _cookTell(active, recipe_id) { fooodieCook().said = { active, recipe_id }; this._cookSay(active, recipe_id); }
  // after a lost connection what is true now is said once more: whoever passes it on to Home Assistant may have lost it.
  // And Fooodie hears again which step is shown (voice).
  _cookListen() {
    const page = fooodieCook(), conn = this._h.connection;
    if (!conn || !conn.addEventListener || page.conn === conn) return;
    page.conn = conn;
    const again = () => {
      if (page.conn !== conn) return;
      if (page.said) this._cookSay(page.said.active, page.said.recipe_id);
      for (const s of Object.values(page.sent)) if (s.sync) s.sync(); else if (s.end) s.end.send();
    };
    conn.addEventListener("ready", again);
    // the connection belongs to the page around the frame of the sidebar entry: it must not keep a frame taken away
    window.addEventListener("pagehide", (e) => { if (!e.persisted) conn.removeEventListener("ready", again); });
  }
  // the card was taken out while cooking, the page is still the same: it waits directly in the page, only cooking mode
  // to be seen, until that ends. A comment keeps its place in the dashboard (which may come back).
  _cookHold() {
    if (this.isConnected || !this._cookCleanup || fooodieCook().card !== this || fooodieCookPlace() !== this._cookPlace) return;
    if (this._cookSpot !== undefined) { document.body.append(this); return; }       // taken out of the page itself: in again
    this._cookSpot = this.parentNode ? document.createComment("fooodie") : null;
    if (this._cookSpot) this.parentNode.replaceChild(this._cookSpot, this);
    this.classList.add("cook-held");
    this._cookMoved = () => { if (fooodieCookPlace() !== this._cookPlace) this._cookEnd(); };   // another page was opened
    window.addEventListener("location-changed", this._cookMoved); window.addEventListener("popstate", this._cookMoved);
    document.body.append(this);
  }
  _cookBack() {                                  // -> the comment at its place, if there is one
    const spot = this._cookSpot;
    this._cookSpot = undefined; this.classList.remove("cook-held");
    window.removeEventListener("location-changed", this._cookMoved); window.removeEventListener("popstate", this._cookMoved);
    return spot;
  }
  _cookRelease() {                               // cooking mode ended: back to its place, or away
    if (this._cookSpot === undefined || this._cookCleanup) return;
    const spot = this._cookBack();
    if (spot && spot.parentNode) spot.parentNode.replaceChild(this, spot); else this.remove();
    // the card shown now does not know yet what was done in cooking mode (stars, pantry)
    for (const c of this._timerPage().cards) if (c !== this && c.isConnected && c._h) { c._ts = 0; c._load(); }
  }
  // closed: Fooodie hears of it (voice: “next step” no longer means this recipe). Without a connection, later: tried
  // again until it is there, also by a page loaded anew – every recipe closed meanwhile. While cooking here again it
  // waits: Fooodie is told what is open now.
  _cookEnded(recipe_id, step, session) {
    const page = fooodieCook(), sent = this._cookSent();
    if (recipe_id) {
      this._cookEnds((all) => [...all.filter((r) => r.recipe_id !== recipe_id),
        { recipe_id, step, session, at: Date.now() }].slice(-5));
    }
    if (!this._cookEnds().length) return;
    let clock = null, pause = 30e3;
    const x = sent.end = {};
    x.send = async () => {
      clearTimeout(clock);
      for (const r of this._cookEnds()) {
        if (sent.end !== x || sent.sync) return;                         // asked anew each time: opened here again meanwhile?
        if (!this._cookEnds().some((o) => o.recipe_id === r.recipe_id && o.at === r.at)) continue;      // or in another tab
        const heard = Date.now() - r.at >= 6 * 3600e3                    // Fooodie itself forgets it after 6 hours
          // ago (seconds), session: opened since then, by whichever card or device of this person, it stays open
          || await this._api("assist/cooking", { action: "close", recipe_id: r.recipe_id, step: r.step,
            session: r.session, ago: Math.max(0, Math.round((Date.now() - r.at) / 1000)) })
            .then(() => true, fooodieSaidNo);
        // started again before this was answered: it may have got there after the start, so that is said once more
        if (heard && sent.sync && page.said.recipe_id === r.recipe_id) sent.sync();
        if (heard) this._cookEnds((all) => all.filter((o) => !(o.recipe_id === r.recipe_id && o.at === r.at)));
      }
      if (sent.end !== x || sent.sync) return;
      if (!this._cookEnds().length) { sent.end = null; return; }
      clearTimeout(clock); clock = setTimeout(x.send, pause); pause = Math.min(2 * pause, 600e3);
    };
    x.send();
  }
  // what this page tells the card's Fooodie (cards may ask different ones, each hears its own): sync (says what is open
  // now, while cooking), end (tells what was closed), ends (see _cookEnds)
  _cookSent(source = this._snapSource()) { const all = fooodieCook().sent; return all[source] = all[source] || { sync: null, end: null, ends: [], here: false }; }
  // the ends Fooodie has not heard of, for all tabs of this person in this browser (without storage: of this page)
  _cookEnds(change = (all) => all) {
    const sent = this._cookSent(), key = `${this._snapSource()}cookend`;
    let all = sent.ends;
    if (!sent.here) try { all = JSON.parse(localStorage.getItem(key) || "null")?.all; } catch (e) { /* no storage */ }
    all = Array.isArray(all) ? all.filter((r) => r && r.recipe_id) : [];       // (damaged: as if it were not there)
    const now = sent.ends = change(all);
    if (now !== all) {
      try {
        if (window.__fooodieLoginOver) throw new Error("login over");
        if (now.length) localStorage.setItem(key, JSON.stringify({ at: Date.now(), all: now })); else localStorage.removeItem(key);
        sent.here = false;
      } catch (e) { sent.here = true; }                              // full, none, or the login over: what this page knows counts
    }
    return now;
  }
  // what a page loaded anew needs to go on: kept in this browser with the saved plans (same person, same source: it goes
  // with them when access ends). state null: cooking mode ended.
  _cookKey() { return `${this._snapSource()}cooking:${fooodieTab()}`; }
  _cookKeep(state, left = false) {
    if (state === null) {
      try { localStorage.removeItem(this._cookKey()); } catch (e) { /* no storage */ }
      this._cookKept = null;
      return;
    }
    const now = JSON.stringify([state.step, state.all, state.timers, this._cookTouched]), last = this._cookKept;
    if (!left && last && last.now === now && Date.now() - last.at < 30e3) return;
    if (window.__fooodieLoginOver || fooodieRefusedAt(this._snapSource()) >= state.began) return;
    this._cookKept = { now, at: Date.now() };
    try {
      localStorage.setItem(this._cookKey(), JSON.stringify({ ...state, at: Date.now(), left, touched: this._cookTouched,
        place: this._cookPlace, size: this._c.size, tab: fooodieTab() }));
    } catch (e) { /* full or no storage: only a reload does not go on */ }
  }
  // a cooking mode this tab was in – or one whose page is gone (the tablet's app was started anew)
  _cookFound() {
    const source = this._snapSource(), place = fooodieCookPlace(), now = Date.now(), over = [], alive = [];
    let found = null;
    this._cookOther = false;                               // one for a card of another size on this page
    try {
      for (let j = localStorage.length - 1; j >= 0; j--) {
        const key = localStorage.key(j);
        if (!key || !key.startsWith(`${source}cooking:`)) continue;
        let x = null;
        try { x = JSON.parse(localStorage.getItem(key)); } catch (e) { /* unreadable: goes */ }
        const bad = !x || !x.recipe || !Array.isArray(x.timers) || !(x.began > fooodieRefusedAt(source));
        const free = !bad && (x.tab === fooodieTab() || x.left || Math.abs(now - x.at) > 150e3);         // its page is gone (clock set back: at lies ahead)
        if (bad || !(now - x.touched < COOK_REST)) {
          localStorage.removeItem(key);
          // too long ago to go on: over then, and Fooodie has not heard of it
          if (free) over.push({ recipe_id: x.recipe.id, step: x.step || 0, at: x.at || 0 });
          else if (!bad) alive.push(x.recipe.id);          // still on the screen of another tab
          continue;
        }
        alive.push(x.recipe.id);
        if (free && x.place === place && x.size !== this._c.size) this._cookOther = true;
        if (free && x.place === place && x.size === this._c.size && !(found && found.touched > x.touched)) found = { ...x, key };
      }
      if (found && found.key !== this._cookKey()) {           // this tab goes on with it, no other
        localStorage.setItem(this._cookKey(), localStorage.getItem(found.key)); localStorage.removeItem(found.key);
      }
    } catch (e) { /* no storage */ }
    const gone = over.filter((o) => !alive.includes(o.recipe_id));         // (still cooked in another tab: not over)
    // the latest end of each recipe counts
    if (gone.length) this._cookEnds((all) => [...all, ...gone].sort((a, b) => a.at - b.at)
      .filter((r, j, l) => !l.slice(j + 1).some((o) => o.recipe_id === r.recipe_id)).slice(-5));
    return found;
  }
  // once per card, when it is first shown: goes on with the cooking mode this page was in. What is true now is said
  // either way: a script on a page loaded anew need not guess.
  _cookResume() {
    if (this._cookAsked || !this._h || !this._c || !this.shadowRoot || !this.isConnected) return;
    if (this._c.size === "tv") return;               // nobody cooks there: it does not speak for the page
    this._cookAsked = true;
    const page = fooodieCook(), c = page.card;
    const cooking = c && c._cookCleanup || [...page.loading].some((s) => s._cookStarting && s.isConnected);        // on this page
    const x = cooking ? null : this._cookFound();
    if (!this._cookSent().end) this._cookEnded();         // closed or over before, not heard yet?
    if (cooking) return;
    if (!x) {
      const none = () => { if (!page.said && !page.card) this._cookTell(false, null); };
      if (this._cookOther) setTimeout(none, 3000); else none();       // the card it belongs to may follow
      return;
    }
    this._cookTouched = x.touched;
    this._cooking_mode(x.recipe, x.date, null, x);
  }
  // cooking mode is open -> a function for its end (called twice: said once). A page that is only loaded again says
  // nothing: cooking goes on there. Left for another one (Home Assistant takes the frame of the sidebar entry away) it
  // is over, for Fooodie as well (told); one the browser brings back is open again.
  _cookOpened(recipe_id, keep = () => {}, told = () => {}) {
    let on = false;
    const say = (active) => { if (on !== active) { on = active; this._cookTell(active, recipe_id); } };
    const hide = () => {
      if (fooodieCookPlace() === this._cookPlace) { keep(true); return; }
      if (on) told(false);
      say(false); this._cookKeep(null);
    };
    const show = (e) => {
      if (!e.persisted) return;
      if (!on) told(true);
      say(true); this._cookKept = null; keep(false);
    };
    window.addEventListener("pagehide", hide); window.addEventListener("pageshow", show);
    say(true);
    return () => { window.removeEventListener("pagehide", hide); window.removeEventListener("pageshow", show); say(false); this._cookKeep(null); };
  }
  // from: the control that started it, taken before anything is loaded (Tab pressed while waiting does not change it)
  // kept: what this page was in before it was loaded anew (_cookResume)
  // no: its place among the starts of the page, when it was tapped before the recipe was there (_cookFromPlan)
  async _cooking_mode(r0, date, from = this.shadowRoot.activeElement, kept = null, no = 0) {
    if (!kept) this._cookCalledOff();                // another recipe is wanted now
    this._cookCleanup?.();
    const page = fooodieCook();
    this._cookPlace = fooodieCookPlace();
    if (page.card && page.card !== this) page.card._cookCleanup?.();       // one cooking mode on a page
    this._awakeTap();
    const e = this.shadowRoot.querySelector(".level");
    // opened from the recipe dialog: the dialog stays underneath (hidden) and comes back when the cooking mode closes
    let under = [...e.children];
    if (!under.length) this._to();
    const run = this._cookRun = (this._cookRun || 0) + 1;      // a double tap must not open two cooking modes
    let r = this._marksOld(r0);                      // until it is read anew: an allergy may have been entered since
    this._cookStarting = run; this._cookWaits = kept;
    // the last start of the page counts, also between two cards; what is only opened again is behind each of them
    if (!kept) page.last = no || ++page.starts;
    const last = page.last, source = this._snapSource(), refusals = fooodieRefusals(source), sent = this._cookSent(source);
    page.loading.add(this);
    if (kept) page.card = this;                      // no other card of this page goes on with it as well
    const refused = (x) => [401, 403].includes(Number(x && x.status));       // (one deleted meanwhile can still be cooked)
    let over = false, answer = null;
    const asked = this._viewCall, known = this._rcache[r0.id], fresh = this._recipeReadLatest(r0.id);
    // whenever it comes, also when this card is long gone: what the browser kept of this source is not opened again
    fresh.catch((e) => { if (refused(e)) fooodieRefusedNow(source); });
    try {
      // going on: Fooodie may be out of reach still, then with the recipe as it was
      answer = await (kept ? Promise.race([fresh, new Promise((ok) => setTimeout(ok, 4000, null))]) : fresh);
      if (!answer) fresh.catch((e) => { if (refused(e) && run === this._cookRun) this._cookEnd(); });
    } catch (e) { over = !!kept && refused(e); }
    const now = this._rcache[r0.id];
    if (answer) r = answer;
    else if (now && now !== known) r = this._marksOld(now);        // saved here meanwhile; else what is there is taken
    if (this._cookStarting === run) this._cookStarting = 0;
    this._cookLoaded();
    // access refused meanwhile, by whatever was asked (counted, too: the clock may have been set back)
    if (kept && (fooodieRefusals(source) !== refusals || fooodieRefusedAt(source) >= kept.began)) over = true;
    // another card was faster, or another view was asked for since (going on after a reload: that one stays underneath)
    const late = page.last !== last || (kept ? page.card !== this : asked !== this._viewCall);
    const waits = this._cookWaits; if (kept) this._cookWaits = null;             // null: someone called it off
    if (run !== this._cookRun || over || late) {      // (closed meanwhile, or no longer allowed)
      if (kept && page.card === this && !this._cookCleanup) {       // (not when this card is cooking something else by now)
        page.card = null;
        if (over || (!late && !waits)) { this._cookKeep(null); this._cookTell(false, r0.id); }
        else {                                        // the card was taken out meanwhile: the next one goes on, or this one put back
          this._cookAsked = false;
          if (!late) this._cookResume();
        }
      }
      this._tapLater(); return;
    }
    page.card = this; this._cookTops = null; this._cookRecipe = r;
    if (!kept) this._cookTouched = Date.now();
    else {                                           // a window opened in the meantime: underneath, too, and back afterwards
      under = [...e.children]; from = under.length ? this.shadowRoot.activeElement : null;
    }
    const k = this._el("div", "cook");
    const hidden = under.filter((x) => x.isConnected).map((x) => [x, x.style.display]);
    const back = this._placed(from);                 // the cooking button: focus goes back there afterwards
    hidden.forEach(([x]) => { x.style.display = "none"; });
    e.append(k);
    k.tabIndex = -1; k.focus({ preventScroll: true });
    let i = 0, allIngredients = !!(kept && kept.all), lock = null, clock = null, factor = 1;
    let unsubscribe = null, askClock = null, sessionOpen = true;
    let listAsked = 0;                                 // when the list applied last was asked for
    // Fooodie hears each step shown here. turns: how often; telling: under way; untold: it did not arrive
    let turns = 0, telling = null, untold = false;
    let since = "", moved = 0;                         // how far it has heard; when somebody tapped, or said a step
    const newName = () => Math.random().toString(36).slice(2);
    let session = (kept && kept.session) || newName();                  // this cooking mode, for Fooodie
    // how far Fooodie's clock is ahead of this one (seconds): it hears by it when a step was tapped, however long the
    // request takes. Counted as if the question had arrived at once: a tap then never seems earlier than it was, and
    // is not undone by a step said before it. Only from an answer that came quickly, so it is right to a fraction of a
    // second – and only until this clock is set (it then moves against the time since the page was opened)
    let ahead = null, setAt = 0;
    const clockSet = () => Date.now() - performance.now();
    const clockMoved = (before) => Math.abs(clockSet() - before) > 100;
    const hearClock = (x, asked) => {
      if (!x || typeof x.now !== "number" || clockMoved(asked.wall - asked.ticks) || passed(asked) > 500) return;
      ahead = x.now - asked.wall / 1000; setAt = clockSet();
    };
    // a moment by Fooodie's clock (there: as soon as that is known) and by both clocks of the device: the one on the
    // wall can be set back, the other may stop while it sleeps. What passed since then (ms) says the one that went on
    const moment = () => {
      if (clockMoved(setAt)) ahead = null;
      const wall = Date.now();
      return { wall, ticks: performance.now(), there: ahead === null ? undefined : ahead + wall / 1000 };
    };
    const passed = (m) => Math.max(Date.now() - m.wall, performance.now() - m.ticks);
    let settled = moment();                            // when the step shown was tapped, or compared with what was said
    // a page left open for an hour (the screen stays on) asks less often until somebody goes on
    const idle = () => Date.now() - moved > 3600e3;
    const active = () => {
      const wasIdle = idle();
      moved = Date.now();
      if (wasIdle && askClock) { clearTimeout(askClock); askClock = setTimeout(ask, 2000); }
    };
    // at: since when the step shown counts, if it is told late or again: it then does not undo what was said after it
    // (ago, in seconds). Without it somebody has just opened or turned the page
    const syncCooking = (action, at) => {
      const turn = turns += 1, asked = moment(), ago = at === undefined ? 0 : passed(at) / 1000;
      const tapped = (at || asked).there ?? (asked.there && asked.there - ago);
      if (at === undefined) { settled = asked; active(); }
      const done = (failed) => { if (turn === turns) { telling = null; untold = failed; } };
      const report = { action, recipe_id: r.id, step: i, ago, at: tapped, session };
      telling = _withDeadline(this._api("assist/cooking", report), 10000).then((x) => {
        hearClock(x, asked);
        if (turn === turns && x && typeof x.last === "string") since = x.last;
        done(false);
      },
          (e) => done(!fooodieSaidNo(e)));
      return telling;
    };
    let ask = null, reopen = false;                    // ask: this card asks Fooodie what was said (see below)
    const stopCooking = () => {
      if (!sessionOpen) return;
      sessionOpen = false;
      if (this._timerPage().cooking === takesOver) this._timerPage().cooking = null;
      if (unsubscribe) { unsubscribe(); unsubscribe = null; }
      clearTimeout(askClock);
      sent.sync = null;
      if (page.card === this) page.card = null;
      this._cookEnded(r.id, i, session);
    };
    this._awakeOn();
    // hold the page behind while the cooking mode is open (otherwise the plan scrolls along on the iPad)
    const roots = [document.documentElement, document.body];
    const previous = roots.map((w) => w.style.overflow);
    roots.forEach((w) => { w.style.overflow = "hidden"; });
    const end_date = () => {
      if (this._cookCleanup !== end_date) return;       // ended already: a late second call leaves the next one alone
      closed();
      clearInterval(clock); clearInterval(syncClock); document.removeEventListener("keydown", keyBtn); this._awakeOff();
      silence();
      if (audio) audio.close().catch(() => { /* already closed */ });
      if (timers.length) {                             // still running: shown (and rung) outside cooking mode
        this._twWanted = true;                          // also when the card is away for a moment: on reconnect
        // handed over as known here (with their end): shown even if the network is away
        this._twSeed = timers.filter((t) => t.id).map((t) => ({ id: t.id, key: t.key, label: t.label, end: t.end }));
        if (this.isConnected) this._timersWatch();
      }
      roots.forEach((w, j) => { w.style.overflow = previous[j]; });
      stopCooking();
      this._sheetInert(k, false);                      // ended with the timer sheet open: the page is in reach again
      this._cookCleanup = null; this._cookRecipe = null;
      const keys = k.contains(this.shadowRoot.activeElement);
      k.remove();
      hidden.forEach(([x, d]) => {
        if (!x.isConnected) return;
        x.style.display = d;
      });
      const button = keys && this._nowThere(back);
      if (button && button.getClientRects().length) button.focus({ preventScroll: true });
      // a message said at the end stays to be read
      if (this._cookSpot !== undefined) setTimeout(() => this._cookRelease(), this.shadowRoot.querySelector(".toast") ? 4000 : 0);
      this._tapLater();
      this._tapOthers();                             // what waited in the other cards goes on
    };
    this._cookCleanup = end_date;
    const began = Date.now();
    // (not after a refusal, counted, too: the clock may have been set back)
    const keep = (left) => fooodieRefusals(source) === refusals && this._cookKeep({
      began, session, recipe: r, date, step: i, all: allIngredients,
      timers: timers.filter((t) => t.id).map((t) => ({ id: t.id, key: t.key, label: t.label, seconds: t.min * 60, end: t.end })) }, left);
    const told = (open) => {                         // Fooodie: this recipe is open – or no longer
      sent.sync = !open ? null : () => {
        if (!ask) { syncCooking("open"); return; }
        reopen = true;                                 // first what was said meanwhile, then the step
        if (askClock) { clearTimeout(askClock); ask(); }
      };
      if (!open) {
        this._cookEnded(r.id, i, session);
        session = newName();                           // this one is over: brought back, it is another
        return;
      }
      this._cookEnds((all) => all.filter((x) => x.recipe_id !== r.id));       // open again: its end is no longer true
      sent.sync();
    };
    const closed = this._cookOpened(r.id, keep, told);
    k.addEventListener("pointerdown", active, { capture: true });
    const keyBtn = (ev) => {
      this._cookTouched = Date.now(); active();
      const target = (ev.composedPath && ev.composedPath()[0]) || ev.target;
      if (target && /^(TEXTAREA|INPUT)$/.test(target.tagName)) return;      // do not page while typing a note
      if (k.querySelector(".cook-sheet")) return;        // the timer sheet is open: its keys stay in it
      if (ev.key === "ArrowRight" || ev.key === "PageDown") { ev.preventDefault(); go_to(1); }
      if (ev.key === "ArrowLeft" || ev.key === "PageUp") { ev.preventDefault(); go_to(-1); }
      if (ev.key === "Escape") { ev.preventDefault(); end_date(); }
    };
    document.addEventListener("keydown", keyBtn);
    const shown = this._recipeSteps(r);
    const steps = shown.steps, n = steps.length, origin = shown.origin;
    const mapping = shown.mapping, components = shown.components;
    if (kept) i = Math.max(0, Math.min(n, Math.trunc(kept.step) || 0));      // the recipe may be shorter now
    const firstPart = (j) => j === 0 || origin[j] !== origin[j - 1];       // the step picture only on the first part
    const go_to = (d) => { const j = i + d; if (j >= 0 && j <= n) { i = j; draw(); syncCooking("step"); } };
    // kitchen timers keep running while you page through the steps: they sit in the bottom bar, one per step,
    // counted from their end time (a phone that slept a while still shows the right rest)
    const timers = [];
    let timerBar = null, stepTimer = null;
    // one that waits to be sent (a stop of its step is still on its way) stands still
    const restOf = (t) => (t.waits ? t.min * 60 : Math.max(0, Math.ceil((t.end - Date.now()) / 1000)));
    const clockOf = (t) => {
      const s = restOf(t);
      return t.waits ? "…" : `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
    };
    // the sound of an old egg timer: a little hammer on a bell, made in the browser (no sound file). The AudioContext is
    // made on the tap that starts a timer – iPhone and iPad only play sound that a tap allowed – and used again later.
    let audio = null, lastRing = 0, burst = [];
    const silence = () => {                             // answered: the ring and the vibration stop at once
      for (const o of burst) { try { o.stop(); } catch (x) { /* already over */ } }
      burst = [];
      try { if (navigator.vibrate) navigator.vibrate(0); } catch (x) { /* no vibration */ }
    };
    const unlock = () => {
      // “suspended”, or “interrupted” on iPhone/iPad after leaving the page: both need resume()
      try { audio = audio || new AudioContext(); if (audio.state !== "running") audio.resume(); } catch (x) { /* without sound */ }
    };
    const ring = () => {
      silence();                                        // the round before ends: every sound stays stoppable
      lastRing = Date.now();
      try { if (navigator.vibrate) navigator.vibrate([400, 150, 400, 150, 400]); } catch (x) { /* no vibration */ }
      try {
        const a = audio = audio || new AudioContext();     // kept: used again and closed with cooking mode
        if (a.state !== "running") a.resume().catch(() => { /* not allowed now: the vibration and the red edge remain */ });
        for (let n = 0; n < 22; n++) {                 // about 22 strikes in 1.8 s, each a short bright ring that dies away
          const at = a.currentTime + n * 0.082;
          for (const [f, v] of [[2093, 0.22], [3136, 0.12], [4699, 0.06]]) {
            const o = a.createOscillator(), g = a.createGain();
            o.type = "sine"; o.frequency.value = f + (n % 2) * 9;
            g.gain.setValueAtTime(v, at); g.gain.exponentialRampToValueAtTime(0.0008, at + 0.075);
            o.connect(g); g.connect(a.destination); o.start(at); o.stop(at + 0.08);
            burst.push(o);
          }
        }
      } catch (x) { /* without sound */ }
    };
    const rings = (t) => t.alarm && !this._timerPage().quiet.has(t.id);
    const drop = (t) => {                               // gone from this cooking mode (answered here or elsewhere)
      const j = timers.indexOf(t);
      if (j < 0) return false;                          // already answered
      timers.splice(j, 1);
      if (t.chip) t.chip.remove();
      if (!timers.some(rings)) silence();      // another one still ringing: it goes on
      return true;
    };
    const gone = (ids) => { for (const id of ids || []) { const t = timers.find((x) => x.id === id); if (t) drop(t); } };
    const stopTimer = (t) => {                          // tapped: this alarm is answered – on every device
      if (!drop(t)) return;
      paintTimers();
      t.stopped = true;                                 // not answered by the server yet: stopped there once its id comes
      const all = !t.alarm && restOf(t) > 0;            // a running one (not due a moment ago): its earlier time that still rings goes, too
      if (t.id) stopThere(t, all).then((ended) => { gone(ended); paintTimers(); if (all) sync(); });
    };
    // shown here already: it, or the one its step has (own timers have no step)
    const shownAs = (t) => timers.find((x) => x.id === t.id || (x.key === t.key && t.key !== "null|null"));
    const toBar = (t) => {                    // cooking mode is closed: the bar outside shows it, also offline
      const to = this._timerCard();
      to._twSeed = [...(to._twSeed || []), { id: t.id, key: t.key, label: t.label, end: t.end }];
      to._twWanted = true;
      if (to.isConnected) to._timersWatch();
    };
    const bringBack = (t) => {                          // its stop never got through: it runs on there
      const page = this._timerPage();
      if (t.alarm) page.quiet.add(t.id);
      if (!sessionOpen) { if (page.cooking) page.cooking(t); else toBar(t); return; }
      // maybe from an earlier cooking mode: a chip of its own here, and its step only if it is of this recipe
      const mine = t.key.startsWith(`${r.id}|`);
      // idAt: a list asked for before this one came back does not take it away again
      timers.push({ ...t, idAt: Date.now(), stopped: false, chip: null, step: mine ? t.step : null });
      if (!clock) clock = setInterval(tickTimers, 1000);
    };
    // one whose stop never got through comes back – not while its step waits to be started anew: the server gives that
    // one the same timer (instead: back if that fails, too). Of two for one step the newer number is the one that runs
    const takeIn = (t) => {
      const known = sessionOpen && shownAs(t);          // closed: its old chips show nothing any more
      if (known && !known.id) { if (!known.instead || known.instead.id < t.id) known.instead = t; return; }
      if (known && known.id >= t.id) return;
      if (known) drop(known);
      bringBack(t);
    };
    const takesOver = this._timerPage().cooking = (t) => { takeIn(t); paintTimers(); };
    // stops it on the server. If that never gets through it comes back at once, also without a connection
    const stopThere = (t, all = false) => this._timerStop(t.id, t.key, all).then((ended) => {
      if (!ended) takeIn(t);
      return ended;
    });
    // the timers run on the server (timers.py): they go on when cooking mode closes, on every device and through a
    // restart. This list mirrors it – counted here from the rest it reports (no clock of the server needed).
    const fromServer = (list, asked = Date.now()) => {
      if (!sessionOpen || asked < listAsked) return;    // after closing, or older than the list applied already
      listAsked = asked;
      const seen = new Set();
      for (const s of this._timersFresh(list, asked)) {      // not one answered here a moment ago (an older list)
        seen.add(s.id);
        let t = timers.find((x) => x.id === s.id);
        if (!t) {                             // started here, its answer still on its way: that one, not a second
          t = timers.find((x) => x.mine && !x.id && !x.waits && x.key === this._timerKey(s));
          if (t && !t.marks.includes(s.start)) continue;   // begun on another device: the answer says so
          if (t) t.id = s.id;
        }
        if (!t) {
          if (timers.some((x) => x.waits && x.key === this._timerKey(s))) continue;   // the one that is being replaced
          const [rid, st] = this._timerKey(s).split("|").map((x) => (/^\d+$/.test(x) ? Number(x) : null));   // handed over: from its key
          t = { id: s.id, key: this._timerKey(s), step: rid === Number(r.id) ? st : null, label: s.label, min: Math.round(s.seconds / 60), alarm: false };
          timers.push(t);
        }
        t.end = asked + s.rest * 1000;                  // counted from the question: never later than the server
        if (t.alarm && restOf(t) > 2) t.alarm = false;  // the clock of this device had jumped ahead: it still runs
        if (s.recipe_id === r.id && s.step != null) { t.step = s.step; t.key = this._timerKey(s); }   // its step (a hand-over lacks it)
      }
      // answered on another device – not one whose id came after this list was asked for (that list cannot know it)
      for (const t of [...timers]) if (t.id && !seen.has(t.id) && !(t.idAt > asked)) drop(t);
      if (timers.length && !clock) clock = setInterval(tickTimers, 1000);
      paintTimers();
    };
    // a start or stop in the timer sheet: its list as any other – and the timer it changed for sure, even when a newer
    // list was applied meanwhile (that list may not know it yet); other timers keep what was seen last
    const acknowledged = (list, asked, change = {}) => {
      if (!sessionOpen) return;
      fromServer(list, asked);
      gone(change.stopped);                             // also when the list was older
      // a new timer: not one answered meanwhile (a late answer to its start); a list asked before this answer cannot know it
      const a = change.added;
      const had = a && timers.find((x) => x.id === a.id);
      if (had) had.idAt = Date.now();                   // also when its list brought it: an older list keeps it
      else if (a && this._timersFresh([a]).length) {
        timers.push({ id: a.id, idAt: Date.now(), key: "null|null", step: null, label: a.label,
                      min: Math.round((a.seconds || a.rest) / 60), end: asked + a.rest * 1000, alarm: false });
        if (!clock) clock = setInterval(tickTimers, 1000);
      }
      paintTimers();
    };
    let syncing = null;                                // one question at a time: a slow answer is not asked for again
    const look = (asked = Date.now()) => this._timerList().then((x) => fromServer(x.timers, asked));
    const sync = () => syncing || (syncing = look().catch(() => { /* offline a moment: next round */ })
      .finally(() => { syncing = null; }));
    const pageOwner = this._timerPage().owner;
    const bar = this._tw || (pageOwner && pageOwner._tw);   // the page's bar (maybe in another card)
    if (bar && bar.list.length) {                      // timers the bar knows: shown at once (also if the network is away)
      const w = bar, known = w.list.map((t) => ({ seconds: t.rest, ...t })), at = w.at;
      Promise.resolve().then(() => fromServer(known, at));   // after this setup: the painting below is defined by then
    } else if (kept && kept.timers.length) {           // as they ran before the page was loaded anew, until Fooodie answers
      const at = Date.now(), known = kept.timers.map((t) => ({ ...t, rest: (t.end - at) / 1000 }));
      Promise.resolve().then(() => fromServer(known, at));
    }
    sync();
    const syncClock = setInterval(() => { sync(); keep(); }, 5000);
    const sure = this._twoTaps(() => paintTimers());
    const paintTimers = () => {
      if (stepTimer) {
        const t = timers.find((x) => x.step === stepTimer.step);
        stepTimer.button.textContent = !t ? T`⏱ Timer ${stepTimer.min} min` : t.alarm ? T("⏰ Time's up!") : `⏱ ${clockOf(t)}`;
        stepTimer.button.classList.toggle("alarm", !!(t && t.alarm));
        stepTimer.hint.hidden = !t || t.alarm || t.waits;   // this button starts it, but never stops a running one
      }
      // a red, pulsing edge around the cooking mode while a timer rings – until its button is tapped
      k.classList.toggle("alarming", timers.some(rings));
      if (!timerBar) return;
      for (const t of timers) {                 // one chip per timer, kept while it runs: a focused chip stays focused
        this._timerChip(t, sure, stopTimer, clockOf(t));
        if (t.chip.parentNode !== timerBar) timerBar.append(t.chip);
      }
    };
    const tickTimers = () => {
      let due = false;
      for (const t of timers) if (!t.alarm && restOf(t) <= 0) { t.alarm = true; due = due || rings(t); }
      // one ring for all that are due now, then again every 4 s until answered
      if (due || (timers.some(rings) && Date.now() - lastRing > 4000)) ring();
      if (!timers.length) { clearInterval(clock); clock = null; }
      paintTimers();
    };
    const timer = (min, step) => {
      unlock();
      const running = timers.find((x) => x.step === step);
      if (running) { if (running.alarm) stopTimer(running); return; }   // ringing: this tap answers it
      // shown at once, kept on the server (its id comes with the answer)
      const t = { mine: true, key: `${r.id}|${step}`, step, min, end: Date.now() + min * 60000, alarm: false, label: `${r.title} · ${T`Step ${step + 1}`}` };
      timers.push(t);
      if (!clock) clock = setInterval(tickTimers, 1000);
      // a stop of this same step still on its way first (the server would hand back that timer); other stops don't hold it
      const stops = () => [...this._timerPage().stopping.values()].filter((x) => x.key === t.key).map((x) => x.p);
      // looked again after each: a stop that began meanwhile would end the timer the server hands back
      const free = () => (t.stopped || !stops().length ? null : Promise.all(stops()).then(free));
      t.waits = stops().length > 0;                     // counts from when it is sent: it cannot ring before
      paintTimers();
      return Promise.resolve(free()).then(() => {
        if (t.stopped) return null;                     // called off while it waited: never sent
        t.mark = `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 10)}`;   // see _timerCalledOff
        t.asked = Date.now();                           // the list in the answer is as old as this question
        t.waits = false; t.end = t.asked + min * 60000;
        // and those of the starts before it: the server may hand back a timer one of them began
        const sent = this._timerPage().sent, earlier = sent.get(t.key);
        t.marks = [t.mark, ...(earlier ? earlier.marks : [])].slice(0, 9);
        sent.set(t.key, t);
        const body = { seconds: min * 60, label: t.label, recipe_id: r.id, step, mark: t.mark };
        return this._api("timers", body).then((x) => {
          if (!x || !x.timer) throw new Error(T`App not responding (${T("no response")})`);
          started(t, x);
        });
      }).catch((e) => notStarted(t, e));
    };
    // a newer start of the same step still on its way, or with this timer: the server gives it the same one
    const heirOf = (t, id) => {
      const last = this._timerPage().sent.get(t.key);
      return last !== t && last.over === undefined && (!last.id || last.id === id) ? last : null;
    };
    const started = (t, x) => {
      const id = x.timer.id, page = this._timerPage();
      if (t.stopped) {                                  // stopped before the answer came
        if (t.id === id) return;                        // … a list named it already: its stop is on its way
        // begun by somebody else or on another device: not the one stopped here
        if (x.timer.existing && !t.marks.includes(x.timer.start)) {
          t.over = 0;
          if (t.instead) { takeIn(t.instead); paintTimers(); }   // kept back for this start: shown again
          return;
        }
        // started again meanwhile (same step): the timer lives on there, nothing to stop
        const heir = heirOf(t, id);
        if (heir) {                                     // its start fails: then this one is stopped
          if (!heir.id) heir.replaces = { ...t, id, end: t.asked + x.timer.rest * 1000, alarm: false };
          return;
        }
      }
      const twin = timers.find((o) => o !== t && o.id === id);   // a sync was quicker: one timer, not two
      if (twin) drop(twin);
      t.id = id; t.idAt = Date.now();
      t.end = t.asked + x.timer.rest * 1000;  // the server's (another device may have started this step first)
      if (t.stopped) { stopThere(t).then(() => paintTimers()); return; }
      // started here on purpose: shown – unless someone answered it after this start was sent
      if (page.answered.get(id) < t.asked) page.answered.delete(id);
      if (t.end > Date.now()) t.alarm = false;          // rang here meanwhile: its real end is still ahead
      if (sessionOpen) fromServer(x.timers, t.asked);
      else toBar(t);
    };
    const notStarted = (t, e) => {
      if (t.id && !t.stopped) return;                   // only the answer was lost: a list has shown that it runs
      // no answer of Fooodie: it may run there (see _apiAsk), though it was stopped here
      const unknown = !e.own && (!e.status || e.status >= 502);
      t.over = unknown ? Date.now() : 0;
      const heir = t.replaces && heirOf(t, t.replaces.id);
      if (heir) { if (!heir.id) heir.replaces = t.replaces; }   // started once more: the timer lives on there
      // the restart did not come through: the answered one is stopped
      else if (t.replaces) this._timerStopUnseen(t.replaces);
      else if (t.stopped && !t.id && unknown) this._timerStopLost(t).then(sync);
      drop(t);
      if (t.instead && !t.id) takeIn(t.instead);        // with a number it was that timer: stopped since
      paintTimers(); this._message(String(e.message || e), true);
    };
    let drawn = null;                    // the step shown now
    const notes = {};                    // step -> its note field: what is typed and not saved yet stays when paging
    const draw = () => {
      factor = this._factor(r);          // the servings in the header may have changed since (another card, the server's answer)
      const focused = timers.find((t) => t.chip && t.chip === this.shadowRoot.activeElement);   // paging by keys: keep it
      const timerSheet = k.querySelector(".cook-sheet");   // the timer sheet stays open (and keeps what was typed)
      const typing = timerSheet && timerSheet.contains(this.shadowRoot.activeElement) ? this.shadowRoot.activeElement : null;
      const inside = k.contains(this.shadowRoot.activeElement);   // e.g. on “Next”, which is drawn anew
      // the same step drawn anew: the focus stays on its button (the one at the same place, of the same kind)
      const buttons = () => [...k.querySelectorAll("button, summary")].filter((b) => !b.closest(".cook-sheet, .c-timers"));
      const at = inside && drawn === i ? buttons().indexOf(this.shadowRoot.activeElement) : -1, atClass = at < 0 ? "" : this.shadowRoot.activeElement.className;
      // the same step drawn anew (servings changed by another card or the server's answer): the note being typed stays (Copilot)
      const typed = k.querySelector(".notes textarea");
      if (typed) notes[drawn] = typed;
      const note = notes[i] || null;
      const noteAt = note && note === this.shadowRoot.activeElement ? [note.selectionStart, note.selectionEnd] : null;
      // and what was scrolled stays where it was read
      const parts = [".c-middle", ".c-sheet", ".c-ingr"], where = drawn === i ? parts.map((x) => (k.querySelector(x) || {}).scrollTop || 0) : [];
      drawn = i;
      k.replaceChildren();
      if (inside && !focused && !typing) k.focus({ preventScroll: true });   // the keys stay in cooking mode (Escape, arrows)
      if (timerSheet) queueMicrotask(() => {
        k.append(timerSheet);
        if (this._cookCleanup === end_date) this._sheetInert(k, true);     // (not when cooking mode ended meanwhile)
        if (typing) typing.focus();                                        // and where you typed
      });
      stepTimer = null;
      const header = this._el("div", "c-head");
      header.append(this._el("div", "c-title", r.title), this._portionsChoice(r, () => draw()),
        this._button(allIngredients ? T("Ingredients for this step") : T("All ingredients"), () => { allIngredients = !allIngredients; draw(); }, "button"));
      const hasImages = r.image || (r.step_images || []).some(Boolean);
      if (hasImages) {
        const isOn = this._remembered("cook_images", true);
        const bk = this._button(isOn ? T("🖼 Pictures off") : T("🖼 Pictures on"), () => { this._mem("cook_images", !isOn); draw(); }, "button" + (isOn ? " on" : ""));
        bk.title = T("Show or hide recipe and step pictures");
        header.append(bk);
      }
      // own timers (h/m/s, repeating, daily) – only here in cooking mode; they keep running when it closes
      // this tap allows the ring of cooking mode too; a timer set there shows at once (not at the next sync)
      header.append(this._button(T("⏱ Timer"), () => {
        unlock();
        if (!k.querySelector(".cook-sheet")) this._f_timers({ within: k, started: acknowledged });   // one sheet
      }, "button cook-timer"));
      // turn to landscape without turning the phone (for locked screen rotation) – only visible on narrow screens
      const landscape = this._remembered("cook_landscape", false);
      k.classList.toggle("rotated", landscape);
      const qk = this._button(landscape ? T("⟲ Portrait") : T("⟳ Landscape"), () => { this._mem("cook_landscape", !landscape); draw(); }, "button c-rotate" + (landscape ? " on" : ""));
      qk.title = T("Show cooking mode in landscape even if screen rotation is locked");
      header.append(qk, this._button("✕", end_date, "closed"));
      k.append(header);
      const strip = this._el("div", "c-progress");
      for (let j = 0; j < n; j++) strip.append(this._el("i", j < i ? "done" : j === i ? "now" : ""));
      k.append(strip, ...this._allergyNotice(r));
      const middle = this._el("div", "c-middle");
      // ingredients: for this step (or all, with the current step highlighted)
      const box = this._el("div", "c-ingr");
      const here = i < n ? mapping[i] || [] : [];
      const made = i < n && !allIngredients ? (components[i] || []).filter((c) => c && Number.isInteger(c.step) && c.step >= 0 && c.step < i) : [];
      if (allIngredients || i >= n) {
        box.append(this._el("div", "c-ingr-head", T("All ingredients")));
        const ul = this._el("ul");
        r.ingredients.forEach((_z, j) => ul.append(this._zShown(r, j, factor, here.includes(j) ? "now" : "")));
        box.append(ul);
      } else {
        box.append(this._el("div", "c-ingr-head", T("For this step")));
        if (here.length) {
          const ul = this._el("ul"); for (const j of here) ul.append(this._zShown(r, j, factor)); box.append(ul);
        }
        // made in an earlier step (“Marinade from step 2”): a tap goes back to that step
        if (made.length) {
          const ul = this._el("ul", "c-made-list");
          for (const c of made) {
            const li = this._el("li");
            li.append(this._button(`${c.name} · ${T`from step ${c.step + 1}`}`, () => {
              i = c.step; draw(); syncCooking("step");
              const heading = k.querySelector(".c-number");
              if (heading) { heading.tabIndex = -1; heading.focus(); }
            }, "c-made"));
            ul.append(li);
          }
          box.append(ul);
        }
      }
      // a step without ingredients: no empty box – the text gets the whole width
      const withBox = allIngredients || i >= n || here.length > 0 || made.length > 0;
      if (withBox) middle.append(box);
      middle.classList.toggle("no-ingr", !withBox);
      const sheet = this._el("div", "c-sheet");
      if (i < n) {
        sheet.append(this._el("div", "c-number", T`Step ${i + 1} of ${n}`));
        // only real step pictures – the recipe photo (finished dish) does not belong to a step, it comes at the end
        const sb = firstPart(i) && this._remembered("cook_images", true) && this._stepImage(r, origin[i], false);
        if (sb) sheet.append(sb);
        const text = this._el("div", "c-text" + (steps[i].length > 320 ? " long" : ""), this._scaleText(steps[i], factor, r.ingredients || []));
        this._stepMark(text, [steps[i], ...((shown.tips || [])[i] || [])], this._allergyAt(r, "steps", i));
        sheet.append(text);
        sheet.append(...this._stepTips(((shown.tips || [])[i] || []).map((x) => this._scaleText(x, factor, r.ingredients || []))));   // amounts follow the servings
        if (i === n - 1) (r.view_info || []).forEach((x, j) => {        // trivia: shown, but no step
          const info = this._el("div", "small step-info", x);
          this._stepMark(info, [x], this._allergyAt(r, "info", j)); sheet.append(info);
        });
        // at most 4 digits, not inside a longer number (no lookbehind: old Safari): linear on any step text
        const min = fooodieStepMinutes(steps[i]);
        if (min) {
          const tk = this._button(T`⏱ Timer ${min} min`, () => timer(min, i), "button c-timer");
          const hint = this._el("div", "small c-timer-hint",
            T("It is running. To stop it, tap twice on the small timer at the bottom."));
          hint.hidden = true;
          stepTimer = { button: tk, hint, step: i, min };
          sheet.append(tk, hint);
        }
        sheet.append(this._notes(r, origin[i], draw, note));
      } else {
        sheet.append(this._el("div", "c-number", T("Done!")));
        const fb = this._remembered("cook_images", true) && r.image && this._stepImage({ ...r, step_images: [] }, -1, true);
        if (fb) sheet.append(fb);
        sheet.append(this._el("div", "c-text", T("Enjoy your meal! 🍽")));
        if (this._may && r.id) {
          sheet.append(this._el("div", "c-ingr-head", T("How was it?")));
          sheet.append(this._doneStars(r, date));
        }
        sheet.append(this._el("div", "c-ingr-head", T("Note on the recipe")), this._notes(r, null, draw, note));
        const today = this._iso(new Date());
        if (this._may && date && date <= today && this._pantry && this._pantry.pantry.length && !(this._pantry.cooked || []).includes(date)) {
          sheet.append(this._button(T("✓ Done – deduct ingredients from the pantry"), async () => {
            const x = await this._run(() => this._api("cooked", { date }));
            if (x) { this._message(x.deducted.length ? T("Deducted: ") + x.deducted.join(", ") : T("None of it was in the pantry")); end_date(); }
          }, "button blue"));
        }
      }
      middle.append(sheet);
      k.append(middle);
      // side by side (tablet, PC, phone in landscape): step picture below the ingredients on the left – there is room, the text on the right does not squeeze it
      const sbx = sheet.querySelector(":scope > .s-image");
      if (sbx && withBox && getComputedStyle(middle).flexDirection === "row") { sbx.classList.add("left"); box.append(sbx); }
      const bottom = this._el("div", "c-bottom");
      const to = this._button(T("‹ Back"), () => go_to(-1), "button c-large"); to.disabled = i === 0;
      const before = this._button(i < n - 1 ? T("Next ›") : i === n - 1 ? T("Done ✓") : T("Close"), () => (i < n ? go_to(1) : end_date()), "button c-large blue");
      timerBar = this._el("div", "c-timers");
      bottom.append(to, timerBar, before);
      k.append(bottom);
      paintTimers();
      if (focused && focused.chip.isConnected) focused.chip.focus();
      const same = at < 0 ? null : buttons()[at];
      if (same && same.className.split(" ")[0] === atClass.split(" ")[0] && !same.disabled) same.focus({ preventScroll: true });
      if (noteAt) { note.focus({ preventScroll: true }); note.setSelectionRange(...noteAt); }
      where.forEach((top, x) => { const part = top && k.querySelector(parts[x]); if (part) part.scrollTop = top; });
    };
    this._withMine(() => { if (sessionOpen) draw(); });
    this._followMarks(r, () => sessionOpen, () => { draw(); keep(); }, fresh);
    told(true);
    keep();
    if (!this.isConnected) this._cookHold();           // taken out while the recipe loaded
    // “next step” said to the voice assistant: the page follows
    const follow = (data) => {
      if (!sessionOpen || !data || Number(data.recipe_id) !== Number(r.id)) return;
      if (data.who && data.who !== this._who) return;
      moved = Date.now();
      if (data.action === "end") { end_date(); return; }
      const target = Number(data.step);
      if (Number.isInteger(target) && target >= 0 && target <= n && target !== i) { i = target; draw(); }
    };
    // Home Assistant lets only administrators follow this event: everybody else's card asks Fooodie itself
    let missed = 0;
    const listen = async () => {
      // first Fooodie hears of the step shown here: it then leaves out what was said before it was tapped
      if (untold && !telling) syncCooking("step", settled);
      while (telling) await telling;
      if (untold) throw new Error("not reached");
      const turn = turns, asked = moment();
      const x = await _withDeadline(this._api(`assist/cooking?since=${since}`), 10000);
      if (x && x.on === false) return false;                           // no voice assistant: nothing to wait for
      if (!x || typeof x.last !== "string") throw new Error("no answer");
      hearClock(x, asked);
      if (!sessionOpen || turn !== turns) return true;                 // turned here meanwhile: asked again
      since = x.last; if (passed(asked) < passed(settled)) settled = asked;
      (x.events || []).forEach(follow);
      return true;
    };
    const startAsking = () => {
      if (!sessionOpen) return;                        // refused only after the page was closed
      ask = async () => {
        askClock = null;
        let pause = 0, more = true;
        try {
          if (!document.hidden || reopen) more = await listen();
          missed = 0;
        } catch (e) {
          more = !fooodieSaidNo(e);                                    // an older Fooodie, or not for this person
          missed += 1; pause = Math.min(30000, 2000 * 2 ** missed);
        }
        if (!sessionOpen) return;
        if (!more) ask = null;
        if (reopen && !(more && missed)) { reopen = false; syncCooking("open", more ? settled : undefined); }
        if (more) askClock = setTimeout(ask, pause || (idle() ? 30000 : 2000));
      };
      ask();
    };
    const connection = this._h && this._h.connection;
    if (connection && connection.subscribeEvents && !(this._h.user && this._h.user.is_admin === false)) {
      connection.subscribeEvents((event) => follow(event && event.data), "fooodie_cooking_step").then((off) => {
        if (sessionOpen) unsubscribe = off; else off();
      }).catch(startAsking);
    } else startAsking();
  }

  // ---------- pantry
  _pantryView() {
    // pantry: overview at the top, shelf life as a colour bar, shelves by section as glass tiles
    const w = this._el("div", "vr");
    const v = this._pantry;
    if (!v) { w.append(this._el("div", "hint", T("Pantry not reachable."))); return w; }
    const all = v.pantry || [], soon = v.soon || [];
    const low = all.filter((g) => g.low);
    const filter = this._vfilter || "all";

    // 1) overview: three glass numbers, at the same time filters
    const header = this._el("div", "vr-head");
    const number = (kind, value, text, color) => {
      const k = this._el("button", "vr-number" + (filter === kind ? " on" : "")); k.style.setProperty("--vf", color);
      k.append(this._el("b", null, String(value)), this._el("span", null, text));
      this._kept(`filter:${kind}`, k);
      k.addEventListener("click", () => { this._vfilter = filter === kind ? "all" : kind; this._render(); });
      return k;
    };
    header.append(number("all", all.length, all.length === 1 ? T("item at home") : T("items at home"), "#0A84FF"),
      number("soon", soon.length, T("expiring soon"), "#FF9F0A"),
      number("low", low.length, low.length === 1 ? T("is running low") : T("are running low"), "#FF453A"));
    w.append(header);

    // 2) actions
    if (this._may) {
      const ak = this._el("div", "vr-actions");
      const large = this._button("", () => this._show("scan", { mode: "rein" }), "vr-scan");
      large.append(this._el("span", "vr-ic", "📷"), (() => { const tx = this._el("span", "vr-tx"); tx.append(this._el("b", null, T("Scan groceries in")), this._el("small", null, T("goes on the shelf, gets ticked off the list"))); return tx; })());
      ak.append(large,
        this._button(T("➖ Used up"), () => this._show("scan", { mode: "out" }), "vr-side"),
        this._button(T("✍️ Without barcode"), () => this._show("check_in", { p: { name: "", ingredient: "", amount: 1, unit: "stk", shelf_life_days: 7 } }), "vr-side"));
      w.append(ak);
    }

    // 3) name unknown barcodes from the wall tablet
    if (this._may && (v.unknown || []).length) {
      const b = this._el("div", "vr-hint");
      b.append(this._el("b", null, T("Unknown barcodes from the scanner")));
      for (const u of v.unknown) {
        const line = this._el("div", "row");
        const field = Object.assign(this._el("input", "input"), { placeholder: T`What is ${u.ean}? (e.g. dishwasher tabs)` });
        const go = async () => {
          if (field.value.trim().length < 2) return;
          const x = await this._run(() => this._api("products/unknown", { ean: u.ean, name: field.value.trim() }));
          if (x) { v.unknown = x.unknown; this._message(T`Remembered: ${x.text}`); this._render(); }
        };
        field.addEventListener("keydown", (e) => { if (e.key === "Enter") go(); });
        line.append(field, this._button(T("Save"), go, "button blue"));
        b.append(line);
      }
      b.append(this._el("div", "small", T("Next time the app knows the code; the shopping list entry is renamed right away.")));
      w.append(b);
    }

    // 4) expires soon: horizontal shelf, tapping shows matching recipes
    if (soon.length && filter !== "low") {
      w.append(this._el("div", "vr-title", T("Use up soon")));
      const rowEl = this._el("div", "vr-soon");
      for (const x of soon) {
        const c = this._el("button", "vr-soon-k"); c.style.setProperty("--vf", this._vColor(x.days));
        c.append(this._el("b", null, x.days < 0 ? "!" : String(x.days)), this._el("span", "vr-bn", x.name),
          this._el("small", null, x.days < 0 ? T("expired!") : x.days === 0 ? T("today") : x.days === 1 ? T("tomorrow") : T`${x.days} days left`));
        c.addEventListener("click", () => this._show("soon", { ingredient: x.ingredient, name: x.name }));
        rowEl.append(c);
      }
      w.append(rowEl, this._el("div", "small", T("Tap to see matching recipes – the AI plan uses these items first.")));
    }

    if (!all.length) {
      const l = this._el("div", "vr-empty");
      l.append(this._el("div", "vr-empty-image", "🧺"), this._el("b", null, T("The shelf is still empty")),
        this._el("div", "small", T("After shopping, use “Scan groceries in” – that also ticks the items off the shopping list.")));
      w.append(l); return w;
    }

    // 5) search
    const term = Object.assign(this._el("input", "input vr-search"), { placeholder: T("🔍  Search the pantry …"), value: this._vsuche || "" });
    w.append(term);

    // 6) shelves by section
    let items = all;
    if (filter === "low") items = low;
    if (filter === "soon") { const z = new Set(soon.map((x) => x.ingredient)); items = all.filter((g) => z.has(g.ingredient) || (g.earliest !== null && g.earliest <= 3)); }
    const shelves = this._el("div", "vr-shelves");
    const groups = new Map();
    for (const g of items) { if (!groups.has(g.section)) groups.set(g.section, []); groups.get(g.section).push(g); }
    for (const [dept, gs] of groups) {
      const reg = this._el("section", "vr-shelf");
      const h = this._el("div", "vr-rhead");
      h.append(this._el("span", "vr-ric", this._vSymbol(dept)), this._el("b", null, dept || T("Other")), this._el("span", "small", String(gs.length)));
      const raster = this._el("div", "vr-raster");
      for (const g of gs) raster.append(this._vTile(g));
      reg.append(h, raster); shelves.append(reg);
    }
    if (!groups.size) shelves.append(this._el("div", "nothing", filter === "low" ? T("Nothing is running low. 👍") : T("Nothing expires soon. 👍")));
    w.append(shelves);
    const apply_filter = () => {
      const q = (this._vsuche = term.value).trim().toLowerCase();
      for (const k of shelves.querySelectorAll(".vr-k")) k.hidden = !!q && !k.dataset.q.includes(q);
      for (const r of shelves.querySelectorAll(".vr-shelf")) r.hidden = ![...r.querySelectorAll(".vr-k")].some((k) => !k.hidden);
    };
    term.addEventListener("input", apply_filter);
    if (this._vsuche) apply_filter();
    return w;
  }

  _pantryOn() { return !(this._status && this._status.pantry === false); }
  _vColor(t) { return t === null || t === undefined ? "#8E8E93" : t <= 0 ? "#FF453A" : t <= 2 ? "#FF9F0A" : t <= 6 ? "#FFD60A" : "#30D158"; }
  _vSymbol(dept) {
    const a = String(dept || "").toLowerCase();
    const tab = [["tiefkühl", "❄️"], ["obst", "🍎"], ["gemüse", "🥦"], ["kühl", "🧊"], ["milch", "🥛"], ["käse", "🧀"], ["meat", "🥩"], ["wurst", "🥓"], ["fish", "🐟"], ["brot", "🍞"], ["back", "🥐"],
      ["getränk", "🧃"], ["nudel", "🍝"], ["reis", "🍚"], ["konserv", "🥫"], ["gewürz", "🧂"], ["süß", "🍫"], ["snack", "🥨"], ["drogerie", "🧴"], ["household", "🧽"], ["frühstück", "🥣"], ["trocken", "🌾"]];
    for (const [k, e] of tab) if (a.includes(k)) return e;
    return "📦";
  }
  _vTile(g) {
    const k = this._el("div", "vr-k" + (g.low ? " low" : "") + (!g.total ? " empty" : ""));
    k.dataset.q = `${g.display} ${g.ingredient || ""}`.toLowerCase();
    const t = g.earliest;
    k.style.setProperty("--vf", this._vColor(t));
    const top = this._el("div", "vr-ktop");
    top.append(this._el("div", "vr-kname" + (/\S{14,}/.test(g.display) ? " vr-long" : ""), g.display));
    if (g.low) top.append(this._el("span", "vr-brand", T("low")));
    const amount = this._el("div", "vr-amount", g.total ? this._amount(g.total.amount, g.total.unit) : T("empty"));
    if (g.packages.length > 1) amount.append(this._el("small", null, T` · ${g.packages.length} packages`));
    // shelf life: the bar empties in 14 days, colour from green to red
    const halt = this._el("div", "vr-keep");
    const bal = this._el("i"); bal.style.width = t === null ? "100%" : `${Math.max(4, Math.min(100, (t / 14) * 100))}%`;
    halt.append(bal);
    const bottom = this._el("div", "vr-kbottom");
    bottom.append(this._el("span", "small", t === null ? T("no expiry date") : t < 0 ? T("expired!") : t === 0 ? T("expires today") : t === 1 ? T("1 day left") : T`${t} days left`));
    if (g.min) bottom.append(this._el("span", "small", T`min. ${this._amount(g.min.amount, g.min.unit)}`));
    k.append(top, amount, halt, bottom);
    if (this._may) {
      const kn = this._el("div", "vr-kn");
      if (g.packages.length) {
        const out = () => this._run(async () => { await this._api("stock/out", { id: g.packages[0].id }); });
        kn.append(this._kept(`out:${g.ingredient || g.display}`, this._button("−", out, "vr-round")));
        kn.lastChild.title = T("One package used up");
      }
      const least = this._button("⚑", () => this._show("min", { g }), "vr-round vr-min");
      kn.append(this._kept(`min:${g.ingredient || g.display}`, least));
      kn.lastChild.title = T("Minimum stock");
      k.append(kn);
    }
    return k;
  }

  _amount(m, e) {
    if (e === "stk") return T`${Math.round(m * 10) / 10} pcs`;
    if (m >= 1000) return `${String(Math.round(m / 100) / 10).replace(".", ",")} ${e === "g" ? "kg" : "l"}`;
    return `${Math.round(m)} ${e}`;
  }

  async _barcode(file) {
    const image = await createImageBitmap(file, { imageOrientation: "from-image" });
    if ("BarcodeDetector" in window) {
      try {
        const codes = await new window.BarcodeDetector({ formats: ["ean_13", "ean_8", "upc_a", "upc_e"] }).detect(image);
        if (codes.length) return codes[0].rawValue;
      } catch (e) { /* continue with ZXing */ }
    }
    if (!window.ZXing) {
      await new Promise((ok, f) => { const sc = document.createElement("script"); sc.src = "https://unpkg.com/@zxing/library@0.21.3/umd/index.min.js"; sc.integrity = "sha384-BzBxP10ZE72aitqj5UMmUsbKFliP/DZqA8Wq+BNNhlIJDGoEd1tpkMYXOg9+n6sB"; sc.crossOrigin = "anonymous"; sc.onload = ok; sc.onerror = () => f(new Error(T("Barcode reader could not be loaded"))); document.head.append(sc); });
    }
    const c = document.createElement("canvas"); const f = Math.min(1, 1600 / Math.max(image.width, image.height));
    c.width = Math.round(image.width * f); c.height = Math.round(image.height * f); c.getContext("2d").drawImage(image, 0, 0, c.width, c.height);
    const img = new Image(); img.src = c.toDataURL("image/jpeg", 0.9); await img.decode();
    const r = await new window.ZXing.BrowserMultiFormatReader().decodeFromImage(img);
    return r.getText();
  }

  async _f_scan({ mode }) {
    const f = this._window(mode === "rein" ? T("Scan groceries in") : T("Scan used-up items"));
    f.append(this._el("div", "small", mode === "rein"
      ? T("Photograph the barcode (close and sharp). Then pick the expiry date – the item goes on the shelf and is ticked off the shopping list.")
      : T("Photograph the barcode – the oldest package is taken out.")));
    const choice = this._el("input"); choice.type = "file"; choice.accept = "image/*"; choice.setAttribute("capture", "environment"); choice.hidden = true;
    const code = this._el("input", "input"); code.placeholder = T("… or type the barcode number"); code.inputMode = "numeric";
    const status = this._el("div", "small");
    const z = this._el("div", "row");
    z.append(choice, this._button(T("📷 Photograph barcode"), () => choice.click(), "button blue"));
    f.append(z, code, this._button(T("Next"), () => go(code.value), "button"), status);
    const go = async (ean) => {
      ean = String(ean || "").replace(/\D/g, "");
      if (ean.length < 8) { status.textContent = T("Not a valid barcode."); return; }
      status.textContent = T("Looking up product …");
      if (mode === "out") {
        const r = await this._run(() => this._api("stock/out", { ean }));
        status.textContent = r ? T`Taken out: ${r.ingredient}${r.refilled ? T(" – below minimum stock, now on the shopping list") : ""}` : "";
        code.value = ""; return;
      }
      try { const p = await this._api(`product/${ean}`); this._show("check_in", { p, next: true }); }
      catch (e) { status.textContent = e.message; }
    };
    choice.addEventListener("change", async () => {
      if (!choice.files[0]) return;
      status.textContent = T("Reading barcode …");
      try { const ean = await this._barcode(choice.files[0]); code.value = ean; go(ean); }
      catch (e) { status.textContent = T("No barcode detected – get closer, hold it straight, or type the number."); }
      choice.value = "";
    });
    code.addEventListener("keydown", (e) => { if (e.key === "Enter") go(code.value); });
  }

  _f_check_in({ p, next }) {
    const f = this._window(p.known ? T("Known product") : p.name ? T("New product") : T("Add without barcode"));
    if (p.source === "openfoodfacts" && !p.known) f.append(this._el("div", "small", T("Details from Open Food Facts – please check briefly, the app remembers them.")));
    if (p.ean && !p.name) f.append(this._el("div", "hint", T`Barcode ${p.ean} is unknown – please enter it once, then the app knows it.`));
    const field = (label, el) => { const l = this._el("label", "plan-row"); l.append(this._el("span", "p-name", label), el); f.append(l); return el; };
    const name = field(T("Product"), Object.assign(this._el("input", "input"), { value: [p.brand, p.name].filter(Boolean).join(" ") || p.name || "", placeholder: T("e.g. UHT milk 3.5 %") }));
    const ingredient = field(T("Ingredient"), Object.assign(this._el("input", "input"), { value: p.ingredient || "", placeholder: T("e.g. milk (for recipes/shopping)") }));
    const mz = this._el("div", "row");
    const amount = Object.assign(this._el("input", "input"), { type: "number", value: p.amount || 1, min: 0, step: "any" });
    const unit = this._segment([["g", "g"], ["ml", "ml"], ["stk", T("pcs")]], p.unit || "stk");
    const count = Object.assign(this._el("input", "input"), { type: "number", value: 1, min: 1, max: 24 }); count.style.maxWidth = "80px";
    mz.append(amount, unit, this._el("span", "small", "×"), count);
    field(T("Quantity"), mz);
    const expiry = Object.assign(this._el("input", "input"), { type: "date" });
    const plus = (days) => { const d = new Date(); d.setDate(d.getDate() + days); return this._iso(d); };
    expiry.value = plus(p.shelf_life_days || 7);
    const chips = this._el("div", "chips");
    for (const [t, n] of [[T("+3 days"), 3], [T("+1 week"), 7], [T("+2 weeks"), 14], [T("+1 month"), 30], [T("+3 months"), 90], [T("+1 year"), 365]]) chips.append(this._button(t, () => { expiry.value = plus(n); }, "chip"));
    field(T("Best before"), expiry); f.append(chips);
    f.append(this._button(T("Add to stock"), async () => {
      const r = await this._run(() => this._api("stock", { ean: p.ean, brand: p.brand, name: name.value.trim(), ingredient: ingredient.value.trim(), amount: Number(amount.value),
        unit: unit.value, count: Number(count.value), expiry: expiry.value || null }));
      if (!r) return;
      this._message(T`Added to stock: ${name.value || r.ingredient}` + (r.struck ? T` – ticked off the shopping list (“${r.struck}”)` : ""));
      if (next) this._show("scan", { mode: "rein" }); else this._to();
    }, "button wide blue"));
  }

  _f_min({ g }) {
    const f = this._window(T`Minimum stock: ${g.display}`);
    f.append(this._el("div", "small", T("If the stock falls below this, it goes on the shopping list automatically. 0 = no minimum.")));
    const z = this._el("div", "row");
    const e0 = (g.min && g.min.unit) || (g.total && g.total.unit) || "stk";
    const amount = Object.assign(this._el("input", "input"), { type: "number", value: g.min ? g.min.amount : 0, min: 0, step: "any" });
    const unit = this._segment([["g", "g"], ["ml", "ml"], ["stk", T("pcs")]], e0);
    z.append(amount, unit); f.append(z);
    f.append(this._button(T("Save"), async () => {
      const r = await this._run(() => this._api("min", { ingredient: g.ingredient, amount: Number(amount.value), unit: unit.value }));
      if (r) { this._to(); if (r.refilled) this._message(T("Below minimum – now on the shopping list")); }
    }, "button wide blue"));
  }

  async _f_soon({ ingredient, name }) {
    const f = this._window(T`Recipes with ${name}`);
    const r = (await this._api(`recipes_with/${encodeURIComponent(ingredient)}`)).recipes;
    if (r.length) {
      const raster = this._el("div", "raster");
      for (const x of r) raster.append(this._tile(x));
      f.append(raster);
    } else f.append(this._el("div", "small", T("No recipe of your own with it.")));
    f.append(this._searchLeft(name));
  }

  async _f_move({ date }) {
    const [name] = this._dayName(date);
    const f = this._window(T`Move ${name} to …`);
    f.append(this._el("div", "small",
      T("If the day is already taken, the two days are swapped. Suggestions, votes and courses move along.")));
    const items = this._el("div", "list");
    for (const t of this._plan.days) {
      if (t.date === date) continue;
      const [n, dat] = this._dayName(t.date);
      const g = t.suggestions.find((v) => v.id === t.winner);
      const there = [g || t.suggestions[0], ...(t.courses || [])].filter(Boolean).map((x) => x.title).join(", ");
      const z = this._el("button", "line");
      const tx = this._el("div", "text");
      tx.append(this._el("div", "v-name", `${n}, ${dat}`),
        this._el("div", "meta", there ? T`swap with: ${there}` : T("still free")));
      z.append(g ? this._imageBox(g, "mini") : this._el("div", "mini empty-image", "–"), tx);
      z.addEventListener("click", () => this._move(date, t.date, this._planned(t)));
      items.append(z);
    }
    f.append(items);
  }
  async _move(author, after, swapped) {
    if (author === after) return;
    const ok = await this._run(() => this._api("plan/move", { author, after }));
    if (ok) { this._to(); this._pending = after; this._render(); this._message(swapped ? T("Days swapped") : T("Moved")); }
  }
  // on the PC: drag a dish to another day
  _draggable(el, t) {
    if (!this._may || this._c.size === "tv" || this._c.size === "calendar") return;
    if (this._planned(t)) {
      el.draggable = true;
      el.addEventListener("dragstart", (e) => { e.dataTransfer.setData("text/fooodie-day", t.date); e.dataTransfer.effectAllowed = "move"; el.classList.add("pulling"); });
      el.addEventListener("dragend", () => el.classList.remove("pulling"));
    }
    el.addEventListener("dragover", (e) => { if ([...e.dataTransfer.types].includes("text/fooodie-day")) { e.preventDefault(); el.classList.add("target"); } });
    el.addEventListener("dragleave", () => el.classList.remove("target"));
    el.addEventListener("drop", (e) => {
      e.preventDefault(); el.classList.remove("target");
      const author = e.dataTransfer.getData("text/fooodie-day");
      if (author && author !== t.date) this._move(author, t.date, this._planned(t));
    });
  }

  async _aiPlan() {
    const r = await this._run(() => this._api("plan/ai", { days: this._days(), start: this._start || undefined }));
    if (r) this._message((r.days.length === 1 ? T("AI plan: 1 day filled") : T`AI plan: ${r.days.length} days filled`) + ((r.hints || []).length ? " – " + r.hints.map((h) => h.text).join("; ") : ""));
  }

  // ---------- levels (dialogs above the card)
  async _recipes(all) {
    if (!this._rz || all || Date.now() - this._rzTs > 60e3) {
      for (;;) {                               // a list read while a recipe was accepted lacks it: read it again
        const round = this._rzRound;
        const list = (await this._api("recipes")).recipes;
        if (round === this._rzRound) { this._rz = list; this._rzTs = Date.now(); break; }
      }
    }
    return this._rz;
  }
  _to() {
    const level = this.shadowRoot.querySelector(".level");
    const inside = level.contains(this.shadowRoot.activeElement);
    this._cookCalledOff();
    this._cookRun = (this._cookRun || 0) + 1;         // one still loading its recipe opens nothing any more
    this._cookCleanup?.();                            // a cooking mode in here ends properly (keys, wake lock, scrolling)
    level.replaceChildren(); clearInterval(this._poll);
    if (!this._back) { clearInterval(this._ipoll); this._ipoll = null; this._importSession = null; }   // late answers of a closed import change nothing
    if (this._roundActive && this._status.round.recipe_id) this._focus({ recipe_id: null });
    // keyboard and screen reader: back to the button that opened the dialog, if it is still there
    const from = this._opener; this._opener = null;
    if (inside) this._focusBack(from);
    this._votesDone();
    this._tapLater();
  }
  // the keyboard goes on at a control, also if the page was drawn anew; the hint of the votes goes with the last one:
  // the tab then
  _focusBack(control) {
    const back = this._nowThere(control);
    (back?.hidden ? this.shadowRoot.querySelector(".toggle .on") : back)?.focus({ preventScroll: true });
  }
  // a control that opens something remembers its place on the page (for _nowThere)
  _placed(x) {
    const card = this.shadowRoot.querySelector(".card");
    if (!x || !card || !card.contains(x)) return x;
    // within its day, if it is in one: hints above the days come and go
    const path = [], at = x.fooodieAt = { path };
    let y = x;
    for (; y !== card && !(y.dataset && y.dataset.date); y = y.parentElement) {
      path.unshift([...y.parentElement.children].indexOf(y));
    }
    if (y !== card) { at.date = y.dataset.date; at.nth = this._ofDay(card, at.date).indexOf(y); }
    return x;
  }
  _ofDay(card, date) { return [...card.querySelectorAll("[data-date]")].filter((x) => x.dataset.date === date); }
  // the same control if the page was drawn anew meanwhile: named alike and with the most alike around it, of several
  // the one at its place. That one, too, if none has anything alike around it (its day or product was changed)
  _nowThere(x) {
    if (!x || x.isConnected) return x;
    const card = this.shadowRoot.querySelector(".card"), name = (y) => y.getAttribute("aria-label") || y.textContent;
    if (!card) return null;
    const { path, date, nth } = x.fooodieAt || { path: [] }, days = date ? this._ofDay(card, date) : [card];
    const at = path.reduce((y, n) => y && y.children[n], days[nth] || days[0]);
    const there = at && x.fooodieAt && at.tagName === x.tagName ? at : null;
    let best = null, most = -1;
    for (const y of [there, ...card.querySelectorAll(x.tagName)].filter(Boolean)) {
      if (name(y) !== name(x)) continue;
      let alike = 0;
      for (let a = x.parentElement, b = y.parentElement; a && b && a.textContent === b.textContent;) {
        if (a.textContent !== x.textContent) alike++;          // (a frame around nothing but itself says nothing)
        a = a.parentElement; b = b.parentElement;
      }
      if (alike > most) { best = y; most = alike; }
    }
    return most > 0 ? best : there || best;
  }
  // what a tapped notification asked for waited for a dialog or the cooking mode to close (_show closes, too: it
  // waits on)
  _tapLater() {
    if (!this._tapWaits || this._busy() || this._cookSpot !== undefined) return;
    this._tapWaits = false; setTimeout(() => { if (this.isConnected) this._tapCheck(); }, 400);
  }
  // a dialog for keyboard and screen reader: named by its title, Escape closes it, Tab stays inside
  _dialogRole(f, title, close) {
    f.setAttribute("role", "dialog"); f.setAttribute("aria-modal", "true"); f.tabIndex = -1;
    title.id = `fooodie-dialog-${this._dialogs = (this._dialogs || 0) + 1}`; f.setAttribute("aria-labelledby", title.id);
    f.addEventListener("keydown", (e) => {
      if (!f.getClientRects().length) return;        // hidden under the cooking mode: its keys are not ours
      const at = (e.composedPath && e.composedPath()[0]) || e.target;
      if (e.key === "Escape") {
        // a text field with something typed in keeps it: Escape there does not throw the input away
        const typing = at.tagName === "TEXTAREA" || (at.tagName === "INPUT" && /^(text|search|url|email|number|tel|password)$/.test(at.type));
        if (e.defaultPrevented || (typing && at.value && !at.readOnly)) return;
        e.preventDefault(); e.stopPropagation(); close(); return;
      }
      if (e.key !== "Tab") return;
      const all = [...f.querySelectorAll("button, input, select, textarea, summary, a[href], [tabindex]:not([tabindex='-1'])")]
        .filter((x) => !x.disabled && x.getClientRects().length);
      if (!all.length) { e.preventDefault(); return; }
      const now = this.shadowRoot.activeElement, first = all[0], last = all[all.length - 1];
      const known = now !== f && f.contains(now);    // also a text that got the focus: Tab goes on from there by itself
      if (e.shiftKey && (now === first || !known)) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && (now === last || !known)) { e.preventDefault(); first.focus(); }
    });
  }
  _window(title, o = {}) {
    const e = this.shadowRoot.querySelector(".level");
    const now = this.shadowRoot.activeElement;
    // (a dialog that follows another keeps the first opener)
    if (!e.children.length && now && !e.contains(now)) this._opener = this._placed(now);
    this._windows = (this._windows || 0) + 1;
    this._cookCleanup?.();                           // a window that was slow to come: cooking mode opened meanwhile ends properly
    e.replaceChildren();
    const hg = this._el("div", "hg"); hg.addEventListener("click", (x) => { if (x.target === hg) this._to(); });
    this._scrollLock(hg);
    const f = this._el("div", "dialog");
    const name = this._el("b", null, title);
    const k = this._el("div", "f-head"); k.append(name);
    const kn = this._el("div", "row f-buttons");
    if (o.minimize) { const m = this._button("–", () => this._minimize(hg, title), "closed"); m.setAttribute("aria-label", T("Minimize")); kn.append(m); }
    const x = this._button("✕", () => this._to(), "closed"); x.setAttribute("aria-label", T("Close"));
    kn.append(x); k.append(kn);
    const content = this._el("div", "f-content");
    f.append(k, content); hg.append(f); e.append(hg);
    this._dialogRole(f, name, () => this._to());
    f.focus({ preventScroll: true });
    return content;
  }
  // iPad/iPhone: never pass swiping in a dialog on to the page behind. Only an area that still has room in the
  // swipe direction scrolls (list, filter bar sideways); at the start/end or outside, the movement is swallowed.
  _scrollLock(hg) {
    let x0 = 0, y0 = 0;
    hg.addEventListener("touchstart", (e) => { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; }, { passive: true });
    hg.addEventListener("touchmove", (e) => {
      if (e.touches.length > 1) return;                       // do not disturb two-finger zoom
      const dx = e.touches[0].clientX - x0, dy = e.touches[0].clientY - y0;
      const landscape = Math.abs(dx) > Math.abs(dy);
      for (let el of e.composedPath()) {
        if (el === hg) break;
        if (!(el instanceof Element)) continue;
        const st = getComputedStyle(el);
        if (landscape && /(auto|scroll)/.test(st.overflowX) && el.scrollWidth > el.clientWidth + 1) {
          if ((dx > 0 && el.scrollLeft > 0) || (dx < 0 && el.scrollLeft + el.clientWidth < el.scrollWidth - 1)) return;
        }
        if (!landscape && /(auto|scroll)/.test(st.overflowY) && el.scrollHeight > el.clientHeight + 1) {
          if ((dy > 0 && el.scrollTop > 0) || (dy < 0 && el.scrollTop + el.clientHeight < el.scrollHeight - 1)) return;
        }
      }
      if (e.cancelable) e.preventDefault();
    }, { passive: false });
  }
  // minimise a dialog (import): it keeps running, bottom right as a pill with progress; tapping brings it back
  _minimize(hg, title) {
    const had = hg.contains(this.shadowRoot.activeElement);
    const h = this.shadowRoot.querySelector(".back");
    h.replaceChildren();
    this.shadowRoot.querySelector(".level").replaceChildren();
    hg.hidden = true; h.append(hg);
    const pill = this._el("button", "mini-pill");
    const b = this._meter(); this._miniBar = b;
    b.put(...(this._lastState || [0, T("Not started yet – tap")]));
    pill.append(this._el("b", null, title), b.el);
    pill.addEventListener("click", () => this._restore());
    h.append(pill);
    if (had) pill.focus({ preventScroll: true });
    hg._opener = this._opener; this._opener = null;     // kept with the dialog: another dialog meanwhile has its own
    this._back = hg;
  }
  _restore() {
    const hg = this._back; if (!hg) return;
    this._cookEnd();                                  // a cooking mode opened meanwhile ends properly (timers, keys, wake lock)
    this._back = null; this._miniBar = null;
    this.shadowRoot.querySelector(".back").replaceChildren();
    const e = this.shadowRoot.querySelector(".level"); clearInterval(this._poll); e.replaceChildren(hg); hg.hidden = false;
    if (hg._opener) this._opener = hg._opener;
    const d = hg.querySelector(".dialog"); if (d) d.focus({ preventScroll: true });
  }
  // the import window was closed by the user (not minimised, not just taken out while the dashboard is rearranged):
  // its late answers must not touch a newer import
  _importGone(session) { return this._importSession !== session; }
  _importTo() {
    clearInterval(this._ipoll); this._ipoll = null; this._importSession = null; this._back = null; this._miniBar = null; this._lastState = null;
    this.shadowRoot.querySelector(".back").replaceChildren();
    if (this.shadowRoot.querySelector(".level .import")) this._to();
  }
  // progress bar: put(percent, text). Between the requests it creeps on slowly so that you see it is running.
  _meter() {
    const el = this._el("div", "f-bar");
    const spur = this._el("div", "f-track"); const fill_up = this._el("div", "f-fill"); spur.append(fill_up);
    const tx = this._el("div", "f-text"); el.append(spur, tx);
    let target = 0, now = 0;
    const paint = () => { fill_up.style.width = now.toFixed(1) + "%"; };
    let was = false;
    const t = setInterval(() => {
      if (el.isConnected) was = true;
      else if (was && !el.parentNode) { clearInterval(t); return; }      // dialog closed: stop (minimised it is still in the DOM)
      if (target > 0 && target < 100 && now < Math.min(target + 12, 97)) { now += 0.4; paint(); }      // 0 = not started yet: stands still
    }, 500);
    return { el, put: (p, text, error) => {
      target = p; now = Math.max(now, p); if (p >= 100) clearInterval(t); paint();
      tx.textContent = text || ""; el.classList.toggle("red", !!error); el.classList.toggle("green", p >= 100 && !error);
    } };
  }
  _state(p, text, error) {
    this._lastState = [p, text, error];
    if (this._importBar) this._importBar.put(p, text, error);
    if (this._miniBar) this._miniBar.put(p, text, error);
  }

  // another view is wanted now: what was asked for before and still loads opens nothing any more
  _viewAsked() { this._viewCall = (this._viewCall || 0) + 1; }
  // -> asks later: is it still the view of now, with nothing opened, closed, replaced or asked for since, no cooking
  // mode begun or ended?
  _sameView() {
    const level = this.shadowRoot.querySelector(".level");
    const view = () => [level.lastChild, this._viewCall, this._cookRun], before = view();
    return () => view().every((x, i) => x === before[i]);
  }
  // a recipe read for a view; null: that view is no longer the one open, the recipe comes too late and opens nothing
  // (_sameView). What opens by itself waits meanwhile
  async _recipeForView(id) {
    this._viewAsked();                       // two tapped in a row: only the later one opens
    const same = this._sameView();
    this._viewsLoading = (this._viewsLoading || 0) + 1;
    try {
      const r = await this._recipeReadLatest(id);
      return same() ? r : null;
    } finally {
      this._viewsLoading -= 1;
      this._tapLater();                    // no view came of it: what waited for it goes on
    }
  }
  // the control that asks for a view now, its place remembered before the page is drawn anew; null: a dialog is open
  _asking() {
    const level = this.shadowRoot.querySelector(".level"), now = this.shadowRoot.activeElement;
    return level && !level.children.length && now && !level.contains(now) ? this._placed(now) : null;
  }
  // from: the control that asked for this view – taken before the view loads anything, so Tab pressed while it loads
  // does not become the dialog's opener. Each call keeps its own; it counts only if no newer view was asked for
  // meanwhile (that one's dialog is the one open then) and this call did open a dialog where none was open before
  async _show(kind, o = {}, from = this._asking()) {
    const level = this.shadowRoot.querySelector(".level");
    const call = this._showCall = (this._showCall || 0) + 1, windows = this._windows || 0;
    this._viewAsked();
    try { await this["_f_" + kind](o); }
    catch (e) { this._message(this._locked ? this._error : String(e.message || e), true); }   // locked: no plan to show
    if (from && call === this._showCall && (this._windows || 0) > windows && level.children.length) this._opener = from;
  }

  // ---------- own kitchen timers: once, “every 30 min, 4 times” or “daily at 18:00, 3 days”; chosen people get a push
  // the timer window: opened from cooking mode (its ⏱ button), as a sheet on top of it – closing it keeps cooking mode
  // everything but the timer sheet, in cooking mode and on the page behind it: out of reach (inert) while it is open
  _sheetInert(k, on) {
    for (const c of k.children) if (!c.classList.contains("cook-sheet")) c.inert = on;
    for (const c of this.shadowRoot.querySelectorAll(".card, .back")) c.inert = on;
  }
  async _f_timers(o = {}) {
    let f, close;
    if (o.within) {
      const sheet = this._el("div", "cook-sheet"); const box = this._el("div", "dialog cook-sheet-box");
      close = () => {                                   // cooking mode usable again, the keyboard back on its ⏱ button
        sheet.remove(); this._sheetInert(o.within, false);
        const back = o.within.querySelector(".cook-timer"); if (back) back.focus();
      };
      const head = this._el("div", "row"); head.append(this._el("h3", null, T("⏱ Timers")), this._button("✕", () => close(), "button small"));
      f = this._el("div", "cook-sheet-body"); box.append(head, f); sheet.append(box); o.within.append(sheet);
      this._sheetInert(o.within, true);                 // Tab stays in the sheet: cooking mode below cannot be reached
      box.tabIndex = -1; box.setAttribute("role", "dialog"); box.setAttribute("aria-modal", "true"); box.setAttribute("aria-label", T("⏱ Timers")); box.focus();   // keys go to the sheet at once
      sheet.addEventListener("click", (e) => { if (e.target === sheet) close(); });
      sheet.addEventListener("keydown", (e) => {
        if (e.key === "Escape") { e.stopPropagation(); close(); return; }
        if (e.key !== "Tab") return;                      // Tab and Shift+Tab go round inside the sheet
        const all = [...box.querySelectorAll("button, input, select, textarea, [tabindex]:not([tabindex='-1'])")].filter((x) => !x.disabled);
        if (!all.length) { e.preventDefault(); return; }
        const now = this.shadowRoot.activeElement, first = all[0], last = all[all.length - 1];
        if (e.shiftKey && (now === first || now === box || !box.contains(now))) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && (now === last || !box.contains(now))) { e.preventDefault(); first.focus(); }
      });
    } else {
      f = this._window(T("⏱ Timers")); close = () => this._to();
    }
    let data;
    this._timerDialog = f;
    const firstAsked = Date.now();                       // the rest the answer reports counts from here
    try { data = await this._timerList(); } catch (x) {
      f.append(this._el("div", "none-yet", String(x.message || x)));
      return;
    }
    if (this._timerDialog !== f || !this.shadowRoot.contains(f)) return;   // closed (or another one opened) meanwhile
    const num = (max, v, name) => {
      const i = this._el("input", "input timer-num"); i.type = "number"; i.min = "0"; i.max = String(max); i.value = String(v);
      i.inputMode = "numeric"; i.setAttribute("aria-label", name); return i;
    };
    const label = Object.assign(this._el("input", "input"), { placeholder: T("What for? e.g. Turn the roast") });
    label.setAttribute("aria-label", T("What for?"));
    const h = num(167, 0, T("Hours")), m = num(59, 10, T("Minutes")), sec = num(59, 0, T("Seconds"));
    const duration = this._el("div", "row timer-row");
    duration.append(h, this._el("span", "small", T("h")), m, this._el("span", "small", T("min")), sec, this._el("span", "small", T("s")));
    const kind = this._gselect("input select-field");
    kind.setAttribute("aria-label", T("How often"));
    const modes = [["once", T("Once")], ["repeat", T("Repeat every …")], ["daily", T("Daily at …")]];
    for (const [v, n] of (this._status && this._status.demo ? modes.slice(0, 1) : modes)) {   // the demo: once only
      const o = this._el("option", null, n); o.value = v; kind.append(o);
    }
    const at = this._el("input", "input"); at.type = "time"; at.value = "18:00"; at.setAttribute("aria-label", T("Daily at …"));
    const times = num(60, 3, T("How often")); times.min = "1";
    const timesText = this._el("span", "small");
    const timesRow = this._el("div", "row timer-row"); timesRow.append(times, timesText);
    const remind = new Set();
    const people = this._el("div", "row timer-people");
    for (const n of data.people || []) {
      const l = this._el("label", "row"); const c = this._el("input"); c.type = "checkbox"; c.className = "switch";
      c.addEventListener("change", () => { if (c.checked) remind.add(n); else remind.delete(n); });
      l.append(c, this._el("span", "small", n)); people.append(l);
    }
    const show = () => {
      duration.hidden = kind.value === "daily"; at.hidden = kind.value !== "daily"; timesRow.hidden = kind.value === "once";
      timesText.textContent = kind.value === "daily" ? T("days") : T("times");
    };
    kind.addEventListener("change", show); show();
    const go = this._button(T("Start timer"), async () => {
      this._timerSound().unlock();                         // this tap allows the ring later (a browser rule)
      const secs = Number(h.value || 0) * 3600 + Number(m.value || 0) * 60 + Number(sec.value || 0);
      const n = Math.max(1, Math.min(60, Number(times.value) || 1));
      const body = { label: label.value.trim() || T("Timer"), remind: [...remind] };
      if (kind.value === "daily") {
        const [hh, mm] = (at.value || "18:00").split(":").map(Number);
        const next = new Date(); next.setHours(hh, mm, 0, 0);
        if (next <= new Date()) next.setDate(next.getDate() + 1);   // today's time has passed: from tomorrow
        Object.assign(body, { seconds: Math.max(1, Math.round((next - Date.now()) / 1000)), every: 86400, times: n - 1 });
      } else {
        if (secs < 1) { this._message(T("A timer needs at least 1 second."), true); return; }
        if (kind.value === "repeat" && n > 1 && secs < 60) { this._message(T("A repeating timer needs at least 1 minute."), true); return; }
        Object.assign(body, { seconds: secs }, kind.value === "repeat" && n > 1 ? { every: secs, times: n - 1 } : {});
      }
      const asked = Date.now();                          // the rest is counted from the question (the answer may wait)
      const r = await this._run(() => this._api("timers", body), false);   // shown at once, the plan after
      if (!r) return;
      this._twSeed = [...(this._twSeed || []), { id: r.timer.id, key: "null|null", label: r.timer.label, end: asked + r.timer.rest * 1000 }];
      this._twWanted = true; this._timersWatch();   // shown in the bar at once
      this._message(T`⏱ ${r.timer.label} started`);
      if (o.started) o.started(r.timers || [], asked, { added: r.timer });   // cooking mode: shown and rung at once
      this._load();
      if (f.isConnected) close();                        // only this window – not one opened meanwhile
    }, "button blue wide");
    f.append(label, this._el("div", "small", T("How long")), duration, kind, at, timesRow);
    if (o.within) setTimeout(() => label.focus(), 0);   // the keyboard starts in the sheet
    // only someone who may plan can remind others (a kiosk tablet sets timers without)
    if ((data.people || []).length && (data.people || []).includes(this._who)) {
      f.append(this._el("div", "small", T("Remind by push (on their phones)")), people);
    }
    f.append(go);
    // running timers (drawn again from the server every 5 s): a repeating timer that runs ends as a whole here
    const head = this._el("h4", null, T("Running timers"));
    const list = this._el("div", "list");
    f.append(head, list);
    let shown = [], listAt = 0;                      // the list and when it was asked for
    const paintStops = () => list.querySelectorAll("[data-timer]").forEach((b) => {
      const asks = sure.asks(b.dataset.timer); b.textContent = T(asks ? "Stop?" : "Stop"); b.classList.toggle("red", asks);
    });
    const sure = this._twoTaps(paintStops);
    sure.held(go);                       // the focus goes there once a timer is stopped: a key still held starts no new one
    const line = (t) => {
      const rest = Math.max(0, Math.round(t.rest - (Date.now() - listAt) / 1000));
      const more = t.every && t.times && rest > 0 ? " · " + T`${t.times} more` : "";
      return `${rest <= 0 ? "⏰" : "⏱"} ${t.label} · ${this._timerClock(rest)}${more}`;
    };
    const fill = (timers, asked) => {
      if (asked < listAt) return;                          // an older list than the one shown: not drawn
      shown = this._timersFresh(timers, asked); listAt = asked;
      if (shown.length) {                                // one from another device: the bar rings too (known even offline)
        this._twSeed = [...(this._twSeed || []), ...shown.map((t) => ({ id: t.id, key: `${t.recipe_id}|${t.step}`, label: t.label, end: asked + t.rest * 1000 }))];
        this._twWanted = true; this._timersWatch();
      }
      const focused = this.shadowRoot.activeElement && this.shadowRoot.activeElement.dataset.timer;   // keyboard: stay on it
      list.replaceChildren(); head.hidden = !shown.length;
      for (const t of shown) {
        const z = this._el("div", "line"); const text = this._el("div", "text", line(t)); text.dataset.id = t.id;
        z.append(text, sure.held(this._button(T("Stop"), async () => {
          const runs = t.rest - (Date.now() - listAt) / 1000 > 0;
          if (runs && !sure.tap(String(t.id))) return;   // still running: asked first
          // … then a repeating timer ends as a whole. One that rings: one tap, and only this ringing – its next time stays
          const askedStop = Date.now();
          const r = await this._run(() => this._api(`timers/${t.id}/stop`, { series: runs && !!t.every }), false);
          if (!r) return;
          for (const id of new Set([t.id, ...(r.stopped || [])])) this._timerAnswered(id);   // every time this stop ended: a late list cannot bring one back
          if (this._tw && this._tw.at <= askedStop) {     // the bar: what the server no longer has stops ringing at once
            const open = new Set((r.timers || []).map((x) => x.id));
            // handed over while this stop was on its way: its answer cannot know that one yet
            for (const x of this._tw.seeds || []) if (x.at >= askedStop) open.add(x.id);
            this._tw.list = this._tw.list.filter((x) => open.has(x.id));
          }
          if (o.started) o.started(r.timers || [], askedStop, { stopped: r.stopped || [t.id] });   // a series: all its times   // cooking mode stops ringing it at once too
          fill(r.timers || [], askedStop);
        }, "button small")));
        z.lastChild.dataset.timer = String(t.id);
        list.append(z);
        if (focused === String(t.id)) z.lastChild.focus();
      }
      paintStops();                                      // drawn again while one asks: it goes on asking
      // its timer is gone (stopped here or elsewhere): the keyboard stays in the window, on Start
      if (focused && !shown.some((t) => String(t.id) === focused)) go.focus();
    };
    fill(data.timers || [], firstAsked);
    let ticks = 0;
    clearInterval(this._timerDialogTick);
    const tick = this._timerDialogTick = setInterval(() => {
      if (!this.shadowRoot.contains(f)) { clearInterval(tick); return; }   // closed: stop counting (not when the card is away a moment)
      if (!this.isConnected) return;                       // away a moment: no requests meanwhile
      list.querySelectorAll(".text").forEach((el) => { const t = shown.find((x) => String(x.id) === el.dataset.id); if (t) el.textContent = line(t); });
      if (++ticks % 5) return;
      const asked = Date.now();                          // new timers, answered ones, the next time of a series
      this._timerList().then((x) => { if (f.isConnected) fill(x.timers, asked); })
        .catch(() => { /* offline a moment */ });
    }, 1000);
  }

  async _f_choose({ date, change }) {
    const [name] = this._dayName(date);
    const f = this._window(T`${change ? T("Different dish") : T("Dish")} for ${name}`);
    const note = this._el("input", "input"); note.placeholder = T("Why? (optional)");
    if (change) f.append(note);
    const term = this._el("input", "input"); term.placeholder = T("Search recipes …"); f.append(term);
    let sameFixed = this._admin;
    if (this._admin) {
      const l = this._el("label", "row admin-choice"); const c = this._el("input"); c.type = "checkbox"; c.checked = true;
      c.addEventListener("change", () => { sameFixed = c.checked; });
      l.append(c, this._el("span", "small", T("📌 Fix right away (admin – no vote)"))); f.append(l);
    }
    // 🤖 the AI picks another dish – “Why?” counts as a wish (“No meat”, “too elaborate”) and it learns from it
    f.append(this._button(change ? T("🤖 AI: suggest something else") : T("🤖 AI: suggest a dish"), async () => {
      const reason = (note.value.trim() || this._searchUnderstand(term.value).wish.join(", ")) || null;
      const r = await this._run(() => this._api("plan/ai_day", { date, reason, fixed: sameFixed }));
      if (!r) return;
      this._pending = date; this._render(); this._to();       // (drawn first: the keyboard goes back into the new page)
      if (r.days && r.days.length) {
        const t = r.day && r.day.suggestions.find((v) => v.id === r.days[0].suggestion_id);
        this._message(T`🤖 Suggestion for ${name}: ${t ? t.title : T("new dish")}`);
      } else this._message((r.hints || []).map((h) => h.text).join("; ") || T("No matching recipe found"), !(r.searched || []).length);
    }, "button wide ai"));
    const choose = async (rid) => {
      const ok = await this._run(async () => {
        const v = await this._api("suggestion", { date, recipe_id: rid, change: !!change, note: note.value.trim() || null });
        if (sameFixed) await this._api("suggestion/fixed", { id: v.id });
        return v;
      });
      if (ok) { this._pending = date; this._render(); this._to(); }
    };
    // enter activities (leftovers, eating out …) with one tap
    const actRow = this._el("div", "row act-choice"); f.append(actRow);
    this._api("activities").then((x) => {
      for (const ak of x.activities || []) {
        const b = this._button(`${ak.emoji || "📅"} ${ak.name}`, () => choose(ak.recipe_id), "button");
        b.title = T("No cooking on this day"); actRow.append(b);
      }
    }).catch(() => actRow.remove());
    await this._dishChoice(f, term, this._el("div", "list choice-grid"), (r) => {
      const z = this._el("button", "line choice-k");
      z.append(this._imageBox(r, "mini"), this._el("div", "v-name", r.title));
      z.addEventListener("click", () => choose(r.id));
      return z;
    });
  }

  async _f_manual() {
    // the selection stays while switching between plan and recipe choice
    if (!this._manual || this._manual.start !== this._plan.days[0].date) this._manual = { start: this._plan.days[0].date, choice: {} };
    const choice = this._manual.choice;
    const f = this._window(T("Make the plan yourself"));
    f.append(this._el("div", "small", T("Tap a day and choose a dish. The others approve the plan or suggest something else for single days.")));
    const tab = this._el("div", "list");
    for (const t of this._plan.days) {
      const [name, date] = this._dayName(t.date);
      const g = t.suggestions.find((v) => v.id === t.winner);
      const fresh = choice[t.date];
      const z = this._el("button", "entry manual-row" + (fresh ? " active" : ""));
      z.append(fresh ? this._imageBox(fresh, "mini") : g ? this._imageBox(g, "mini") : this._el("div", "mini empty-image", "＋"));
      const tx = this._el("div", "text");
      tx.append(this._el("div", "meta", `${name}, ${date}`), this._el("div", "v-name", fresh ? fresh.title : g ? g.title : T("still free")));
      if (!fresh && g) tx.append(this._el("div", "meta", T("stays as planned")));
      if (fresh) tx.append(this._el("div", "meta", T("newly chosen")));
      z.append(tx, this._el("div", "arrow", "›"));
      z.addEventListener("click", () => this._show("manual_choice", { date: t.date }));
      tab.append(z);
    }
    f.append(tab);
    const count = Object.keys(choice).length;
    f.append(this._button(count ? T`Propose plan (${count} ${count === 1 ? T("day") : T("days")})` : T("Propose plan"), async () => {
      if (!count) return this._message(T("No dish chosen yet."), true);
      const days = Object.fromEntries(Object.entries(choice).map(([d, r]) => [d, r.id]));
      const r = await this._run(() => this._api("plan/manual", { days }));
      if (r) { this._manual = null; this._to(); this._message(T("Plan is up for approval") + ((r.hints || []).length ? T(" – note: ") + r.hints.map((h) => h.text).join("; ") : "")); }
    }, "button wide blue"));
  }

  async _f_manual_choice({ date }) {
    const [name, dat] = this._dayName(date);
    const f = this._window(`${name}, ${dat}`);
    const t = this._plan.days.find((x) => x.date === date);
    const g = t && t.suggestions.find((v) => v.id === t.winner);
    const back = () => this._show("manual");
    f.append(this._button(g ? T`Stays as planned: ${g.title}` : T("Leave free"), () => { delete this._manual.choice[date]; back(); }, "button wide"));
    const term = this._el("input", "input"); term.placeholder = T("Search recipes …"); f.append(term);
    await this._dishChoice(f, term, this._el("div", "raster small-grid"), (r) => {
      const k = this._el("button", "tile tile-button");
      k.append(this._imageBox(r, "tile-image"), this._el("div", "kname", r.title));
      k.addEventListener("click", () => { this._manual.choice[date] = r; back(); });
      return k;
    });
  }

  async _f_import() {
    if (this._back) return this._restore();     // an import is already running: bring it back
    const session = this._importSession = {};
    const f = this._window(T("Import recipe"), { minimize: true });
    f.classList.add("import");
    this._lastState = null;
    // link field: one line, grows with the text; “▾” expands it for many links (then one link per line, Enter = new line)
    const url = this._el("textarea", "input link-field"); url.rows = 1; url.spellcheck = false;
    url.placeholder = T("Paste a recipe link"); url.title = T("Separate several links with spaces, or use ▾ for one per line");
    let openEl = false;
    const fit = () => { url.style.height = "auto"; url.style.height = Math.min(url.scrollHeight + 2, 260) + "px"; };
    const fold = this._button("▾", () => {
      openEl = !openEl; url.classList.toggle("on", openEl); fold.textContent = openEl ? "▴" : "▾";
      fold.title = openEl ? T("Collapse") : T("Expand for several links");
      if (openEl && url.value.trim() && !url.value.endsWith("\n")) url.value = url.value.trim().split(/\s+/).join("\n") + "\n";
      fit(); url.focus();
    }, "button round fold");
    fold.title = T("Expand for several links");
    url.addEventListener("input", fit);
    url.addEventListener("paste", () => setTimeout(() => { if (/\s\S/.test(url.value.trim()) && !openEl) fold.click(); fit(); }, 0));
    const go = this._button(T("Import"), () => start(), "button blue");
    const z = this._el("div", "row link-row"); z.append(url, fold, go); f.append(z);
    const self = this._el("div", "row");
    self.append(this._el("span", "small", T("No link, no photo? Family recipe or from memory:")),
      this._button(T("✍️ Write it yourself"), () => this._show("self"), "button"));
    const lz = this._el("div", "row");
    lz.append(this._el("span", "small", T("Some sites block automatic downloads: open the recipe in your own browser, copy it with the bookmarklet (⚙ Settings → Planning) and paste it below.")));
    f.append(lz);
    if (this._status && this._status.variant === "integration") {
      f.append(this._el("div", "small hint", T("Integration: links are read as the site delivers them (recipe data), without the import browser of the app. If a site only shows its recipe with JavaScript, use the bookmarklet or paste the text. Photos and PDFs are read by the AI.")));
    }
    const text = this._el("textarea", "input"); text.rows = 4; text.placeholder = T("… or paste recipe text");
    f.append(text);
    // photos (cookbook) and PDFs – uploading only in the sidebar (via the dashboard the files would be too large)
    let files = [], reading = false, choices = 0, previewedFrom = "";
    const fz = this._el("div", "row");
    const dinfo = this._el("span", "small");
    if (this._c.direct) {
      const choice = this._el("input"); choice.type = "file"; choice.accept = "image/*,application/pdf"; choice.multiple = true; choice.hidden = true;
      choice.addEventListener("change", async () => {
        const mine = ++choices;                     // files chosen before may still be read: the last choice counts
        files = []; reading = choice.files.length <= 8; dinfo.textContent = reading ? T("Preparing …") : "";
        if (!reading) { this._message(T("At most 8 photos/PDFs at once."), true); return; }
        let read = [], error = null;
        try { read = await Promise.all([...choice.files].map((d) => this._fileRead(d))); } catch (e) { error = e; }
        if (mine !== choices) return;
        if (error) this._message(T("Could not read the file: ") + error.message, true);
        files = read; reading = false;
        dinfo.textContent = files.length ? T`${files.length} ${files.length === 1 ? T("file") : T("files")} selected – tap “Import”` : "";
      });
      // emptied first, or the browser would not report the same photo chosen again
      const choose = () => { choice.value = ""; choice.click(); };
      fz.append(choice, this._button(T("📷 Photo / PDF"), choose), dinfo);
    } else {
      fz.append(this._button(T("📷 Photo / PDF – in the sidebar"), () => { this._to(); this._sidebar(); }));
    }
    f.append(fz);
    f.append(self);
    const off = this._el("div"); f.append(off);
    // Enter starts; expanded, Enter gives a new line (then start with Ctrl+Enter or the button)
    url.addEventListener("keydown", (e) => { if (e.key === "Enter" && (!openEl || e.ctrlKey || e.metaKey)) { e.preventDefault(); start(); } });
    url.focus();
    const start = async (anyway = false) => {
      if (go.disabled) return;                                             // running or under review: Enter/Ctrl+Enter wait too
      if (off.querySelector(".row.bottom [data-busy]")) return;           // “Accept”/“Discard” of the preview still on its way
      if (reading) { this._message(T("Preparing …")); return; }              // the photo is still being read
      const left = url.value.trim().split(/\s+/).filter((x) => /^https?:\/\//.test(x));
      const shownNow = off.querySelector(".row.bottom") ? off.fooodieRecipe : null;
      if (shownNow && left.length === 1 && [shownNow.source, previewedFrom].includes(left[0]) && !text.value.trim() && !files.length) {
        this._message(T("This recipe is open below – accept or discard it first.")); return;      // not read a second time
      }
      // a single link still open for review goes first in the queue of the new links
      // also a single new link while one is open: first the open one, then the new one
      if ((left.length > 1 || (shownNow && left.length === 1)) && !text.value.trim() && !files.length) return this._batchImport(left, off, go, shownNow, session);
      const t = text.value.trim();
      if (!url.value.trim() && !t && !files.length) { this._message(T("Paste a recipe link or a recipe text first – or choose a photo.")); url.focus(); return; }
      go.disabled = true;
      this._importBar = this._meter();
      off.replaceChildren(this._importBar.el, this._el("div", "small", files.length ? T("Photos/PDFs take 1–3 minutes – with “–” at the top you can minimise the window meanwhile.")
        : T("With AI it can take 1–2 minutes – with “–” at the top you can minimise the window meanwhile.")));
      this._state(files.length ? 3 : 2, files.length ? T("Uploading …") : T("Starting …"));
      const from = url.value.trim(), sent = files;
      let r = await this._run(() => this._api("import", { url: from, text: t, files, anyway }), false);
      if (this._importGone(session)) return;   // closed meanwhile: a newer import keeps its progress (this one waits under “Review”)
      if (r && r.already_there) {
        const old = r.already_there; r = null;
        go.disabled = false; this._lastState = null; this._importBar = null;
        if (this._back) this._restore();
        const z = this._el("div", "row");
        z.append(this._el("span", null, T`Already there: “${old.title}”`),
          this._button(T("View"), () => this._show("recipe", { id: old.id }), "button blue"),
          this._button(T("Import again anyway"), () => start(true), "button"));
        off.replaceChildren(z);
        return;
      }
      if (!r || !r.job) {
        go.disabled = false; off.replaceChildren(); this._lastState = null; this._importBar = null;
        if (this._back) { this._restore(); this._message(T("Import could not be started – please tap “Import” again"), true); }
        return;
      }
      clearInterval(this._ipoll);
      let asking = false;
      const mine = this._ipoll = setInterval(async () => {
        if (asking) return;                    // one request at a time
        asking = true;
        let j; try { j = await this._api(`import/${r.job}`); } catch (e) { return; } finally { asking = false; }
        if (this._ipoll !== mine) return;      // a newer import took over meanwhile: this late answer changes nothing
        if (j.status === "error") {
          clearInterval(this._ipoll); go.disabled = false; this._state(100, T("Didn't work – tap"), true);
          off.replaceChildren(this._el("div", "hint", T("Didn't work: ") + j.error));
          if (j.draft) {                         // the pasted text is not lost: the form for own recipes starts with it
            const own = this._el("div", "row"); own.style.marginTop = "10px";
            own.append(this._button(T("✍️ Write it yourself"), () => this._show("self", { draft: Object.assign({ source: from }, j.draft) }), "button blue"));
            off.append(own);
          }
        } else if (j.status === "done") {
          clearInterval(this._ipoll); this._state(100, T("Done – tap to view"));
          if (this._back) this._message(T("Recipe read – tap bottom right to view"));
          go.disabled = false;                   // ready for review: more links may follow (this one is reviewed first)
          previewedFrom = from; this._preview(off, j.recipe);
          if (text.value.trim() === t) text.value = "";            // read: not sent again with the next links
          if (files === sent && sent.length) { files = []; dinfo.textContent = ""; }
        } else this._state(j.progress || 0, j.step || T("Waiting …"));
      }, 2500);
    };
  }

  _f_bookmark() {
    const f = this._window(T("Bookmarklet “To Fooodie”"));
    this._bookmarkBox(f, false);
  }

  // several links: import one after the other (progress per link), then review them one by one like a single link –
  // the next recipe comes after “Accept” or “Discard”; closed meanwhile, the rest wait under “Review”.
  // open: a single link's preview still open – it is reviewed first, then the new ones
  async _batchImport(left, off, go, open = null, session = this._importSession) {
    go.disabled = true;
    const box = this._el("div"); off.replaceChildren(box);           // the open preview's buttons go now: it is decided in the queue
    const r = await this._run(() => this._api("import/batch", { urls: left, report: false, review: true }), false);
    if (this._importGone(session)) return;     // closed meanwhile (see above)
    if (!r) {                                  // not started: the open preview comes back to be decided
      go.disabled = false;
      if (open && open.id) this._preview(off, open);
      return;
    }
    this._importBar = this._meter();
    box.append(this._el("h4", null, T`${left.length} links`), this._importBar.el);
    this._state(1, T`0 of ${r.jobs.length} done`);
    const items = this._el("div", "list"); box.append(items);
    for (const n of r.already_there) items.append(this._el("div", "small", "↺ " + T`Already there: “${n}”`));
    for (const f of r.error) items.append(this._el("div", "small", `✗ ${f}`));
    const lines = {}, read = {};
    for (const j of r.jobs) { lines[j] = this._el("div", "small", T("⏳ waiting …")); items.append(lines[j]); }
    // one by one; “Import” stays off until the last one is reviewed (a new import would share the window and its timer)
    const reviewAll = (queue, failed) => {
      const review = this._el("div"); box.append(review);
      const next = async (i) => {
        for (; i < queue.length; i++) {
          if (this._importGone(session)) return;   // the window was closed (maybe another import started): the rest waits under “Review”
          let now = queue[i];
          try { now = (await this._api(`recipe/${now.id}`)) || now; }
          catch (e) { if (fooodieSaidNo(e) && e.status !== 403) continue; }   // discarded on another device: skipped
          if (this._importGone(session)) return;   // (network trouble: shown as read, “Accept” can be tried again)
          if (now.status === "ok") continue;                                         // accepted on another device
          this._preview(review, now, () => next(i + 1), T`Recipe ${i + 1} of ${queue.length}`); review.scrollIntoView({ block: "start" });
          return;
        }
        if (this._importGone(session)) return;
        review.replaceChildren(this._el("div", "small", T("All recipes reviewed.")));
        go.disabled = false;
        if (!failed) this._importTo();          // errors: leave it open so that you see which link did not work
      };
      next(0);
    };
    if (!r.jobs.length) {                      // nothing new to read: the preview still open is reviewed all the same
      if (open && open.id) reviewAll([open], 1); else go.disabled = false;      // 1: stays open, the list says why
      return;
    }
    clearInterval(this._ipoll);
    let asking = false, finished = false;
    const mine = this._ipoll = setInterval(async () => {
      if (asking || finished || this._ipoll !== mine) return;          // one round at a time, and only while it is the current import
      asking = true;
      let pending = 0, ok = 0, total = 0;
      try {
        for (const j of r.jobs) {
          if (read[j]) { ok++; total += 100; continue; }
          let x; try { x = await this._api(`import/${j}`); } catch (e) { pending++; continue; }   // asked again next round
          const z = lines[j];
          total += x.status === "done" || x.status === "error" ? 100 : (x.progress || 0);
          if (x.status === "done") { ok++; read[j] = x.recipe; z.textContent = `✓ ${(x.recipe && x.recipe.title) || x.url}`; z.className = "v-name"; }
          else if (x.status === "error") z.textContent = `✗ ${x.url} – ${x.error || T("Error")}`;
          else { pending++; z.textContent = `${x.status === "running" ? T("⏳ reading") : T("⏳ waiting")} … ${x.url}`; }
        }
      } finally { asking = false; }
      if (this._ipoll !== mine) return;
      const done = r.jobs.length - pending;
      this._state(Math.max(1, total / r.jobs.length), pending ? T`${done} of ${r.jobs.length} done` : T`${ok} of ${r.jobs.length} imported – tap`, !pending && ok < r.jobs.length);
      if (!pending) {
        finished = true; clearInterval(this._ipoll); this._rz = null;
        this._ts = 0; this._load();
        const queue = [open, ...r.jobs.map((j) => read[j])].filter((x) => x && x.id);
        if (!queue.length) { go.disabled = false; this._message(T`${ok} of ${r.jobs.length} recipes imported`, true); return; }   // the list shows why
        reviewAll(queue, r.jobs.length - ok + r.error.length);              // failures: only this batch's links
      }
    }, 2500);
  }

  // shrink a photo (max. 2400 px, JPEG) or keep a PDF unchanged -> {name, data: base64}
  async _fileRead(d) {
    const b64 = (blob) => new Promise((ok, f) => { const r = new FileReader(); r.onload = () => ok(String(r.result).split(",")[1]); r.onerror = f; r.readAsDataURL(blob); });
    if (d.type === "application/pdf" || /\.pdf$/i.test(d.name)) return { name: d.name, data: await b64(d) };
    const image = await createImageBitmap(d, { imageOrientation: "from-image" });
    const f = Math.min(1, 2400 / Math.max(image.width, image.height));
    const c = document.createElement("canvas"); c.width = Math.round(image.width * f); c.height = Math.round(image.height * f);
    c.getContext("2d").drawImage(image, 0, 0, c.width, c.height);
    const blob = await new Promise((ok) => c.toBlob(ok, "image/jpeg", 0.88));
    return { name: d.name, data: await b64(blob) };
  }

  _recipeView(target, r, newDraw) {
    newDraw = newDraw || ((n) => { target.replaceChildren(); this._recipeView(target, n); });
    const imageSpace = this._el("div", "image-slot");
    const imageShow = () => {
      imageSpace.replaceChildren();
      if (r.image) imageSpace.append(this._imageBox(r, "detail-image", true));
      if (r.id && this._may) imageSpace.append(this._imageField(r, imageShow));
    };
    imageShow();
    target.append(imageSpace);
    const buttons = this._el("div", "row");
    if ((r.steps || []).length && r.id && r.status !== "preview") buttons.append(this._button(T("👩‍🍳 Cooking mode – step by step"), () => this._cooking_mode(r), "button blue"));
    const edit = this._button(T("✏️ Edit"), () => this._recipeEditor(target, r, newDraw), "button");
    if (r.id && this._may) buttons.append(edit);
    if (r.id) buttons.append(this._button(T("🖨 Print"), () => this._print(r), "button"));
    if (r.id) buttons.append(this._button(T("📄 Save as PDF"), () => this._savePdf(r), "button"));
    if (r.id && this._admin && r.status !== "preview") {
      // delete in two steps (without a browser dialog): first “Really delete?”, then tap again within 5 s
      let sharp = null;
      const away = this._button(T("🗑 Delete"), async () => {
        if (!sharp) {
          away.textContent = T("Really delete?"); away.classList.add("red");
          sharp = setTimeout(() => { sharp = null; away.textContent = T("🗑 Delete"); away.classList.remove("red"); }, 5000);
          return;
        }
        clearTimeout(sharp); sharp = null;
        if (await this._run(() => this._api(`recipe/${r.id}/delete`, {}))) {
          this._recipeChanged(r.id); this._to(); this._message(T`“${r.title}” deleted`);
        }
        else { away.textContent = T("🗑 Delete"); away.classList.remove("red"); }
      }, "button");
      buttons.append(away);
    }
    if (buttons.children.length) target.append(buttons);
    const spr = r.id && this._may && r.status !== "preview" ? fooodieRecipeLanguage(r) : "";
    if (spr && spr !== FOOODIE_LANGUAGE) {
      // recipe in another language: offer a translation (editor – only “Save” takes it over)
      const h = this._el("div", "small", T("This recipe looks like it is in {0}.", fooodieLanguageName(spr)) + " ");
      h.append(this._button(T("🌐 Translate into my language"), () => this._recipeEditor(target, r, newDraw, true), "button small ai"));
      target.append(h);
    }
    const meta = [r.minutes && T`${r.minutes} min`].filter(Boolean).join(" · ");
    if (meta) target.append(this._el("div", "small", meta));
    const rating = this._rating(r);
    if (rating) target.append(rating);
    if (r.lead) target.append(this._el("div", "small lead", this._leadText(r.lead)));
    if (r.id && r.status !== "preview") target.append(this._classification(r));
    if (r.id && r.status !== "preview" && this._admin) target.append(this._filterTags(r));
    if (r.hint) target.append(this._el("div", "hint", r.hint));
    const zkopf = this._el("div", "row i-head"); zkopf.append(this._el("h4", null, T("Ingredients")));
    const ul = this._el("ul");
    const fill = (f) => {
      ul.replaceChildren();
      note.hidden = !(r.allergy || {}).checked && !(this._vl || []).some((v) => v.kind === "allergy");      // only with allergies in the family
      r.ingredients.forEach((_z, j) => ul.append(this._zShown(r, j, f)));
    };
    const note = this._el("div", "small allergy-note", T(FOOODIE_ALLERGY_NOTE));
    this._myPreferences().then(() => fill(r.id ? this._factor(r) : 1));
    if (r.id && r.ingredients.length) {
      zkopf.append(this._portionsChoice(r, fill));        // follows a change in the cooking mode or another card, too
    }
    fill(r.id ? this._factor(r) : 1);
    const notices = this._el("div", "notices"), method = this._recipeMethod(r);
    // compared, but changed elsewhere: drawn anew – not in place of the editor, nor while “Accept” is on its way
    const changed = (n) => {
      if (!edit.isConnected || edit.disabled) return;
      const inside = target.contains(this.shadowRoot.activeElement);
      const pane = target.closest(".f-content") || target, top = pane.scrollTop;
      newDraw(n);
      pane.scrollTop = top;
      if (!inside) return;                                  // the keyboard goes on above the new list
      const head = target.querySelector(".i-head h4");
      head.tabIndex = -1;
      head.focus({ preventScroll: true });
    };
    const warn = () => {
      const at = this.shadowRoot.activeElement, inside = at && notices.contains(at);
      const lines = [...this._allergyNotice(r), ...this._comparedWithOriginal(r, warn, changed)];
      notices.replaceChildren(...lines);
      if (!inside) return;                                  // drawn anew: the keyboard goes on at the same place
      const same = [...notices.querySelectorAll("button")].find((b) => b.textContent === at.textContent);
      const next = same || lines.at(-1) || notices;
      if (!same) next.tabIndex = -1;
      next.focus({ preventScroll: true });
    };
    warn();
    target.append(zkopf, notices, ul, note, this._el("h4", null, T("Method")), ...method.nodes);
    // an allergy entered while the recipe is open: only the marks are drawn again, an open tip stays open
    if (r.id) this._followMarks(r, () => ul.isConnected, () => {
      warn(); fill(this._factor(r)); method.mark();
    });
    if (r.source_text || r.source) target.append(this._sourceShown(r.source, r.source_text));
    if (r.id && r.status !== "preview") {
      target.append(this._el("h4", null, T("Notes & comments")));
      const box = this._el("div");
      const reveal = () => { box.replaceChildren(this._notes(r, undefined, reveal)); if (!(r.comments || []).length && !this._may) box.append(this._el("div", "small", T("No notes yet."))); };
      reveal();
      target.append(box);
    }
  }

  // below the notices of a recipe: what an import could not read, and the button that says the ingredients are complete
  // all the same (two taps, it takes a warning away) – or who has said so. Editing does not take the warning away.
  // confirmed(): only the notices, a note being typed stays; changed(n): the recipe reads otherwise by now
  _comparedWithOriginal(r, confirmed, changed) {
    const parts = (r.allergy || {}).read_partly || [], by = r.compared;
    if (!parts.length) {
      const day = by && new Date(by.ts * 1000).toLocaleDateString(fooodieLocale());
      return by ? [this._el("div", "small", T("Compared with the original by {0} on {1}", by.who, day))] : [];
    }
    const reasons = parts.filter((k) => FOOODIE_NOT_READ[k]).map((k) => T(FOOODIE_NOT_READ[k])).join(" ");
    const box = [this._el("div", "small", reasons)];
    if (!r.id || !this._may) return box;
    const label = T("Compared with the original, the ingredients are complete");
    let sure = null, asked = 0;
    const button = this._button(label, async () => {
      if (sure && Date.now() - asked < 600) return;             // a double tap is no answer to the question
      if (!sure) {
        asked = Date.now();
        button.textContent = T("Really complete? Tap again to confirm");
        sure = setTimeout(() => { sure = null; button.textContent = label; }, 5000);
        return;
      }
      clearTimeout(sure); sure = null; button.textContent = label;
      const changes = () => (this._rcacheChanges || {})[r.id], before = changes(), kept = this._rcache[r.id];
      let now = await this._run(() => this._api(`recipe/${r.id}/compared`, { ingredients: r.ingredients }), false);
      // refused (changed elsewhere), the answer lost on its way, or saved here or read meanwhile: as it is stored now
      const late = !now || changes() !== before || this._rcache[r.id] !== kept;
      if (late) now = await this._recipeFresh(r.id).catch(() => null);
      if (now && (now.compared || !late)) this._recipeStored(now);
      if (!now) return;
      if (!this._sameText(now, r)) changed(now);
      else if (now.compared) {
        Object.assign(r, { allergy: now.allergy, compared: now.compared });
        confirmed();
      }
    }, "button");
    const row = this._el("div", "row confirm");
    row.append(button);
    return [...box, row];
  }

  // the steps of a recipe view and the trivia below them; mark(): their marks, again when they have changed
  _recipeMethod(r) {
    const list = this._el("ol"), shown = this._recipeSteps(r), lines = [];
    shown.steps.forEach((step, i) => {
      const li = this._el("li", null, step);
      li.append(...this._stepTips(shown.tips[i]));
      const first = i === 0 || shown.origin[i] !== shown.origin[i - 1];
      lines.push([li, [step, ...(shown.tips[i] || [])], "steps", i]);
      const image = first && this._remembered("cook_images", true) && this._stepImage(r, shown.origin[i], false);
      if (image) { image.classList.add("small"); li.append(image); }
      list.append(li);
    });
    const trivia = (r.view_info || []).map((line, j) => {                  // no step to cook
      const info = this._el("div", "small step-info", line);
      lines.push([info, [line], "info", j]);
      return info;
    });
    const mark = () => {
      for (const [node, texts, kind, i] of lines) this._stepMark(node, texts, this._allergyAt(r, kind, i));
    };
    mark();
    return { nodes: [list, ...trivia], mark };
  }

  // kind / effort / cost – the AI plan follows them (only main dishes, nothing elaborate/expensive on weekdays)
  _classification(r) {
    const NAMES_E = { kind: { main: T("Main dish"), sweet: T("Cake/dessert"), side: T("Side/bread/dip"), breakfast: T("Breakfast"), snack: "Snack", other: T("Other") },
      effort: { simple: T("easy"), medium: T("medium"), elaborate: T("elaborate") }, cost: { cheap: T("cheap"), medium: T("medium"), expensive: T("expensive") } };
    const BEFORE = { kind: "", effort: T("Effort: "), cost: T("Cost: ") };
    if (!this._may) return this._el("div", "small", ["kind", "effort", "cost"].filter((k) => r[k]).map((k) => BEFORE[k] + NAMES_E[k][r[k]]).join(" · "));
    const z = this._el("div", "row classification");
    for (const k of ["kind", "effort", "cost"]) {
      const s = this._el("select", "input");
      s.title = T("For the AI plan – once set by hand, the AI won't change it");
      // not classified yet: say so instead of showing an empty box (the dash cannot be chosen back)
      if (!r[k]) { const o = this._el("option", null, `${BEFORE[k] || T("Dish") + ": "}–`); o.value = ""; o.disabled = true; o.hidden = true; s.append(o); }
      for (const [w, n] of Object.entries(NAMES_E[k])) { const o = this._el("option", null, BEFORE[k] + n); o.value = w; s.append(o); }
      s.value = r[k] || "";
      s.addEventListener("change", async () => {
        const x = await this._run(() => this._api("recipes/classification", { id: r.id, [k]: s.value }), false);
        if (x) { Object.assign(r, x); this._rz = null; this._recipeChanged(r.id); }
      });
      z.append(s);
    }
    return z;
  }

  // a recipe as it is stored now: first kept here, then everything on screen is drawn anew with it (also with the same plan)
  _recipeStored(r) {
    // a view without its notes (they could not be read just now): shown, but read again when opened next time
    this._recipeChanged(r.id, r.view_incomplete ? null : r);
    this._rz = null; this._dataState = null; this._ts = 0; this._load();
  }

  // the ingredients were changed elsewhere while they were being edited: the stored ones, to choose from
  _ingredientsStored(list, use, keep) {
    const box = this._el("div", "hint"), lines = this._el("ul");
    lines.append(...list.map((x) => this._el("li", null, x)));
    const row = this._el("div", "row");
    row.append(this._button(T("Use the stored ingredients"), use, "button blue"),
      this._button(T("Keep my ingredients"), keep, "button"));
    const text = T("This is how the ingredients are stored now. Your own ones are still in the fields above.");
    box.append(this._el("p", null, text), lines, row);
    return box;
  }

  // correct a recipe: title, servings, time, source, ingredients (one per line), steps (one per line)
  _recipeEditor(target, r, done, sameTranslate) {
    const newCreate = !r.id;
    target.replaceChildren(this._el("h3", null, newCreate ? T("New recipe") : T("Edit recipe")));
    // 🌐 translate: the AI puts the translation in here – it is only saved with “Save”
    const trLine = this._el("div", "row");
    const trButton = this._button(T("🌐 Translate into my language"), () => {}, "button ai"); trButton.type = "button";
    trButton.title = T("The AI translates title, ingredients and steps into {0}. Check it, then save.", fooodieLanguageName(FOOODIE_LANGUAGE));
    const trStatus = this._el("span", "small");
    trLine.append(trButton, trStatus);
    if (!newCreate) target.append(trLine);
    const undo = this._el("div", "row");
    let undoing = null;                          // on its way: Save and Cancel wait for it, they would go by the list it replaces
    if (!newCreate && r.headings_undo) {         // subheadings fetched from the recipe's page: the list as it was can come back
      undo.append(this._el("span", "small", T("Fooodie added subheadings from the recipe page to the ingredients.")),
        this._button(T("↩ Ingredients as before"), () => (undoing = (async () => {
          const old = await this._run(() => this._api(`recipe/${r.id}/headings_undo`, {}), false);
          if (!old) return;
          // what was typed into the editor stays; ingredients changed there only lose the headings that were fetched
          const at = this.shadowRoot.activeElement, gone = at && (undo.contains(at) || zliste.contains(at));
          if (JSON.stringify(ingredientsRead()) === JSON.stringify(shown)) { zliste.replaceChildren(); for (const x of old.ingredients) lineNew(x); }
          else for (const [row, x] of rows) if (x.startsWith("##") && !old.ingredients.includes(x) && row.querySelector("input").value.trim() === x) row.remove();
          if (!zliste.children.length) lineNew("");
          Object.assign(r, old); stored = seen = old.ingredients;
          undo.remove(); this._recipeStored(r); this._message(T("Ingredients as before"));
          // the button or the field is gone: the keyboard goes on at the ingredients; anywhere else it stays where it is
          if (gone && !zliste.contains(at)) ([...zliste.querySelectorAll("input")].find((i) => i.value === at.value) || zliste.querySelector("input")).focus({ preventScroll: true });
        })()), "button small"));
      target.append(undo);
    }
    const field = (label, el) => { const l = this._el("label", "plan-row"); l.append(this._el("span", "p-name", label), el); target.append(l); return el; };
    const title = field(T("Title"), Object.assign(this._el("input", "input"), { value: r.title || "" }));
    const numbers = this._el("div", "row");
    const servings = Object.assign(this._el("input", "input"), { type: "number", min: 1, max: 40, value: r.servings || "", placeholder: T("Servings") });
    const minutes = Object.assign(this._el("input", "input"), { type: "number", min: 0, value: r.minutes || "", placeholder: T("Minutes") });
    numbers.append(servings, this._el("span", "small", T("Servings")), minutes, this._el("span", "small", T("min")));
    field(T("Servings & time"), numbers);
    const source = field(T("Source"), Object.assign(this._el("input", "input"), { value: r.source_text || r.source || "", placeholder: newCreate ? T("e.g. Grandma's cookbook or https://… (optional)") : T("https://… (optional)") }));
    // ingredients one by one: one field per ingredient, Enter creates the next one, pasting several lines spreads them over fields
    target.append(this._el("h4", null, T("Ingredients")));
    target.append(this._el("div", "small editor-help", T("One ingredient per field, e.g. “500 g potatoes”. Enter adds the next ingredient. Subheading: “## For the sauce”. Pasting several lines works too – they are split into fields.")));
    const zliste = this._el("div", "ingredient-list");
    const lineNew = (value, after) => {
      const row = this._el("div", "ingredient-row");
      const inp = Object.assign(this._el("input", "input"), { value: value || "", placeholder: T("e.g. 500 g potatoes") });
      const away = this._button("✕", () => { row.remove(); if (!zliste.children.length) lineNew(""); });
      away.className = "g-away"; away.title = T("Remove ingredient"); away.type = "button";
      inp.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") { ev.preventDefault(); lineNew("", row).focus(); }
        else if (ev.key === "Backspace" && !inp.value && zliste.children.length > 1) {
          ev.preventDefault(); const before = row.previousElementSibling || row.nextElementSibling; row.remove(); if (before) before.querySelector("input").focus();
        }
      });
      inp.addEventListener("paste", (ev) => {
        const t = (ev.clipboardData || window.clipboardData).getData("text");
        if (!t.includes("\n")) return;
        ev.preventDefault();
        const parts = t.split(/\r?\n/).map((x) => x.trim()).filter(Boolean);
        inp.value = parts.shift() || "";
        let act = row;
        for (const x of parts) act = lineNew(x, act).parentElement;
      });
      row.append(inp, away);
      if (after) after.after(row); else zliste.append(row);
      return inp;
    };
    for (const zz of (r.ingredients || [])) lineNew(zz);
    if (!zliste.children.length) lineNew("");
    const rows = [...zliste.children].map((row) => [row, row.querySelector("input").value.trim()]);     // as opened
    const shown = rows.map(([, x]) => x).filter(Boolean);
    let stored = shown;                          // the list as Fooodie has it now: after an undo the one that came back
    let seen = r.ingredients, latest = r;        // the stored list this person knows; the recipe as last read
    let own = false;                             // their list is to replace one that was changed elsewhere
    const elsewhere = this._el("div");
    const changedElsewhere = async (sent) => {
      const now = await this._recipeFresh(r.id).catch(() => null);
      if (!now) return;
      latest = now;
      const same = (list) => JSON.stringify(now.ingredients) === JSON.stringify(list);
      if (same(seen) || same(sent)) return;                          // refused for another reason
      undo.remove();
      const chosen = (mine) => {
        seen = stored = now.ingredients; own = mine;
        if (!mine) { zliste.replaceChildren(); for (const x of now.ingredients) lineNew(x); }
        if (!zliste.children.length) lineNew("");
        elsewhere.replaceChildren(); (mine ? save : zliste.querySelector("input")).focus();
      };
      const box = this._ingredientsStored(now.ingredients, () => chosen(false), () => chosen(true));
      box.tabIndex = -1;
      elsewhere.replaceChildren(box);
      box.focus({ preventScroll: true });        // read out, and on a phone not hidden below the button that was tapped
      box.scrollIntoView({ block: "start" });
    };
    const zplus = this._button(T("＋ Ingredient"), () => lineNew("").focus(), "button small");
    zplus.type = "button";
    target.append(zliste, zplus);
    const ingredientsRead = () => [...zliste.querySelectorAll("input")].map((i) => i.value.trim()).filter(Boolean);
    target.append(this._el("h4", null, T("Method")));
    target.append(this._el("div", "small editor-help", T("Each step on its own line – press Enter for the next step.")));
    const sch = this._el("textarea", "input editor"); sch.value = (r.steps || []).join("\n"); const stepsBefore = sch.value;
    if (newCreate) sch.placeholder = T("Peel and dice the potatoes.\nSauté the onion in oil …"); sch.rows = Math.min(16, Math.max(6, (r.steps || []).length * 2));
    target.append(sch);
    const z = this._el("div", "row bottom");
    const save = this._button(T("Save"), async () => {
      await undoing;
      undo.inert = true;                         // from here on the list is on its way: no undo in between
      const lines = (t) => t.value.split("\n").map((x) => x.trim()).filter(Boolean);
      const data = { title: title.value.trim(), servings: servings.value, minutes: minutes.value,
        source: source.value.trim() };
      // steps, too: only when changed (the lines of one step would become steps of their own, away from its picture)
      if (newCreate || sch.value !== stepsBefore) data.steps = lines(sch);
      // only a list that was changed: subheadings may have been fetched since, and a list that is sent counts as written by hand
      const list = ingredientsRead();
      if (newCreate || JSON.stringify(list) !== JSON.stringify(stored)) data.ingredients = list;
      if (data.ingredients && !newCreate) Object.assign(data, { ingredients_seen: seen }, own && { compared: false });
      const fresh = await this._run(() => this._api(newCreate ? "recipe/new" : `recipe/${r.id}/edit`, data), false);
      undo.inert = false;
      if (!fresh && data.ingredients_seen) await changedElsewhere(list);
      if (!fresh) return;
      this._recipeStored(fresh); this._message(newCreate ? T("Recipe created – add a picture?") : T("Recipe saved"));
      done(fresh);
    }, "button blue");
    z.append(save, this._button(T("Cancel"), async () => { await undoing; done(latest); }, "button"));
    target.append(elsewhere, z);
    const translate = async () => {
      const began = seen;
      trButton.disabled = true; trStatus.textContent = T("Translating … (takes about 10–60 seconds)");
      const x = await this._run(() => this._api(`recipe/${r.id}/translate`, { target: FOOODIE_LANGUAGE }), false);
      trButton.disabled = false; trStatus.textContent = "";
      if (!x) return;
      title.value = x.title; undo.remove();       // the list as it was is not in this language
      seen = began;                              // translated from this list, also if another one was seen meanwhile
      zliste.replaceChildren(); for (const zz of x.ingredients) lineNew(zz); if (!zliste.children.length) lineNew("");
      sch.value = x.steps.join("\n");
      trStatus.textContent = T("Translated – please check, then save.");
    };
    trButton.addEventListener("click", translate);
    if (sameTranslate && !newCreate) translate(); else title.focus();
  }

  // set a picture afterwards: upload a file/photo or a picture link
  _imageField(r, done) {
    const w = this._el("div", "image-field");
    const openEl = this._button(r.image ? T("🖼 Change picture") : T("🖼 Add picture"), () => { openEl.hidden = true; form.hidden = false; }, "button");
    const form = this._el("div", "image-shape"); form.hidden = true;
    let ai = null;                                                         // stands outside the form while there is no picture
    const choice = this._el("input"); choice.type = "file"; choice.accept = "image/*"; choice.hidden = true;
    const link = this._el("input", "input"); link.placeholder = T("… or paste an image link (right-click the image → copy image address)"); link.type = "url";
    const status = this._el("span", "small"); status.setAttribute("role", "status");
    const focused = () => { const x = this.shadowRoot.activeElement; return x && w.contains(x) ? x : null; };
    // nothing has the focus (what had it was disabled meanwhile): the person did not go on elsewhere
    const idle = (from) => from && [null, document.body].includes(document.activeElement);
    const changed = (version, message, from = focused()) => {
      const place = from && w.parentNode;
      this._recipePartChanged(r, () => ({ image: version }));
      this._rz = null; this._ts = 0; this._dataState = null; this._load(); if (message) this._message(message);
      done();
      const next = place && place.querySelector(".image-field > button");        // drawn anew: keys go on at the same place
      if (next) next.focus({ preventScroll: true });
    };
    // one change at a time: until it is through nothing else here can be pressed (status stays outside, it is read out)
    const change = async (path, data, message, note = "") => {
      const was = r.image || 0, from = focused(), painting = ai.disabled;
      form.inert = true; if (!painting) ai.disabled = true; status.textContent = note;
      const x = await this._run(() => this._api(`recipe/${r.id}/${path}`, data), false);
      form.inert = false; if (!painting) ai.disabled = false;
      status.textContent = "";
      if (x) { changed(x.image, message, idle(from) ? from : focused()); return; }
      if (idle(from)) from.focus({ preventScroll: true });
      await look(was);
    };
    // refused, as someone else changed the picture meanwhile: show theirs, else every further try would fail as well
    // (not over one that was set here since)
    const look = async (was) => {
      const now = await this._api(`recipe/${r.id}`).catch(() => null);
      if (now && (r.image || 0) === was && (now.image || 0) !== was) changed(now.image || 0);
    };
    const send = (data) => change("image", data, T("Picture saved"), T("Loading picture …"));
    choice.addEventListener("change", async () => {
      if (!choice.files[0]) return;
      try { send({ data: (await this._fileRead(choice.files[0])).data }); }
      catch (e) { this._message(T("Could not read the picture: ") + e.message, true); }
    });
    const z = this._el("div", "row");
    z.append(choice, this._button(T("📷 Photo / file"), () => choice.click(), "button"), link,
      this._button(T("Accept"), () => { if (link.value.trim()) send({ url: link.value.trim() }); }, "button blue"));
    form.append(z);
    // ✨ AI picture on request: for a recipe without a picture; behind “Change picture” a new one takes the old one's place
    // (always there: “no-ai-images” hides it, so an open recipe shows it as soon as its setting is switched on)
    const wish = this._el("input", "input"); wish.maxLength = 200; wish.placeholder = T("Wish for the new picture (optional), e.g. “with more noodles”");
    const proposal = this._el("div", "ai-proposal"); proposal.hidden = true;
    ai = this._button(r.image ? T("✨ New AI image") : T("✨ AI image"), async () => {
      const from = focused(), old = ai.textContent; ai.disabled = true;     // (a disabled button loses the focus)
      ai.textContent = T("✨ Painting image …"); const was = r.image;
      const x = await this._run(() => this._api(`recipe/${r.id}/ai_image`, was ? { preview: true, wish: wish.value.trim(), asked: was } : { asked: 0 }), false);
      ai.disabled = false; ai.textContent = old;
      if (!form.isConnected && (!x || x.preview)) return;               // closed, or the picture changed: nothing to choose any more
      if (!x) { if (idle(from)) from.focus({ preventScroll: true }); await look(was || 0); return; }
      if (!x.preview) { changed(x.image, x.away === "pollinations" ? T("AI image saved (free service Pollinations)") : T("AI image saved"), idle(from) ? from : focused()); return; }
      // shown only: the picture there stays until this one is taken over
      const picture = this._el("img"); picture.alt = T("New picture"); picture.src = x.preview;
      const row = this._el("div", "row"), take = this._button(T("Use this picture"), () => send({ data: x.preview, asked: was }), "button blue");
      row.append(take, this._button(T("Keep the old one"), () => { proposal.hidden = true; proposal.replaceChildren(); ai.focus({ preventScroll: true }); }, "button"));
      proposal.replaceChildren(picture, row); proposal.hidden = false;
      if (idle(from)) take.focus({ preventScroll: true });
      this._message(T("The new picture is ready – use it or keep the old one"));
    }, "button ai ai-image");                         // its own setting (ai_images), not the text AI
    ai.title = T("The AI paints a matching photo of the dish (takes 10 seconds to 2 minutes)");
    if (r.image) {
      wish.setAttribute("aria-label", wish.placeholder);
      wish.addEventListener("keydown", (ev) => { if (ev.key === "Enter" && !ev.isComposing && !ai.disabled) ai.click(); });
      const row = this._el("div", "row new-ai ai-wish");
      row.append(wish, ai);
      form.append(row, proposal);
    } else w.append(ai);
    if (r.image) {
      // tap twice instead of a browser dialog (kiosk apps suppress dialogs)
      const row = this._el("div", "row new-ai");
      let sharp = null;
      const blunt = () => { clearTimeout(sharp); sharp = null; away.textContent = T("🗑 Delete picture"); away.classList.remove("red"); };
      const away = this._button(T("🗑 Delete picture"), async () => {
        if (!sharp) {
          away.textContent = T("Really delete?"); away.classList.add("red");
          sharp = setTimeout(blunt, 5000);
          return;
        }
        blunt();
        await change("image_remove", { asked: r.image }, T("Picture deleted"));
      }, "button");
      row.append(away);
      form.append(row);
    }
    w.prepend(openEl); w.append(form, status);
    return w;
  }

  // then: what comes after “Accept” or “Discard” (several links: the next recipe), otherwise the window closes;
  // count: “Recipe 2 of 3” above the title
  _preview(target, r, then = null, count = "") {
    target.replaceChildren(this._el("h3", null, r.title));
    target.fooodieRecipe = r;                  // the recipe as shown now (after an edit: the saved one)
    if (count) target.prepend(this._el("div", "small", count));
    const again = (fresh) => this._preview(target, fresh, then, count);
    this._recipeView(target, r, again);
    const sp = fooodieRecipeLanguage(r);
    if (this._may && r.id && sp && sp !== FOOODIE_LANGUAGE) {
      // recipe imported from another language: offer a translation (only on request)
      const h = this._el("div", "hint", T("This recipe looks like it is in {0}.", fooodieLanguageName(sp)) + " ");
      h.append(this._button(T("🌐 Translate into my language"), () => this._recipeEditor(target, r, again, true), "button ai"));
      target.querySelector("h3").after(h);
    }
    const z = this._el("div", "row bottom");
    // one decision at a time: while it is on its way every button of this preview waits (Accept, Discard, Edit,
    // Translate), so nothing replaces it meanwhile; afterwards the window moves on only if this preview is still shown
    const decide = async (act) => {
      const free = [...target.querySelectorAll("button")].filter((b) => !b.disabled);
      free.forEach((b) => { b.disabled = true; });
      // how it ended: "ok" (accepted, here or elsewhere), "gone" (removed, here or elsewhere) or unknown
      let end = await this._run(() => this._api(`recipe/${r.id}/${act}`, {}), false) ? (act === "accept" ? "ok" : "gone") : null;
      if (!end) {                              // maybe done after all (an answer lost on the way) or decided elsewhere
        try { const now = await this._api(`recipe/${r.id}`); end = now && now.status === "ok" ? "ok" : null; }
        catch (e) { end = fooodieSaidNo(e) && e.status !== 403 ? "gone" : null; }
        if (!end) { free.forEach((b) => { b.disabled = false; }); return; }   // still a preview, or unknown: try again
      }
      this._recipeChanged(r.id);
      this._rz = null; this._rzRound = (this._rzRound || 0) + 1;     // the recipe list is read again (with it, or without)
      if (act === "accept" && end === "ok") this._message(T("Recipe saved"));   // gone elsewhere: the error says so
      this._ts = 0; this._dataState = null; this._load();     // drawn again even if plan and counts look the same (recipes page)
      // only if this preview is still in the open (or minimised) window: a new import may have replaced it, or the window
      // was closed and another opened – that one stays (a card only taken out for a moment keeps its window)
      const minimised = !!this._back && this._back.contains(target);
      if (!target.contains(z) || !(minimised || this.shadowRoot.querySelector(".level").contains(target))) return;
      if (then) then(); else if (minimised) this._importTo(); else this._to();   // minimised: only that import ends
    };
    z.append(this._button(T("✓ Accept"), () => decide("accept"), "button blue"),
      this._button(T("Discard"), () => decide("discard"), "button"));
    target.append(z);
  }

  _f_self({ draft } = {}) {
    const f = this._window(T("Write a recipe yourself"));
    this._recipeEditor(f, Object.assign({ title: "", ingredients: [], steps: [] }, draft, { id: undefined }), (fresh) => {
      if (!fresh || !fresh.id) return this._to();
      this._show("recipe", { id: fresh.id });
    });
  }

  // Tinder-like: right = 👍, left = 👎, up = ⭐ must. Buttons below for everyone who does not like swiping.
  _f_swipe({ cards, author }) {
    this._voteTapped = false;
    const f = this._window(T("Vote on the meal plan"));
    f.classList.add("swipe");
    const counter = this._el("div", "small w-counter");
    const stack = this._el("div", "w-stack");
    const buttons = this._el("div", "w-buttons");
    const help = this._el("div", "small w-help", T("Swipe: right 👍 · left 👎 · up ⭐ must-have"));
    const failed = this._el("div", "hint w-failed"); failed.setAttribute("role", "alert"); failed.hidden = true;
    f.append(counter, stack, failed, buttons, help);
    let i = 0, rated = 0, sending = false;
    const yes = new Map();                          // day -> the dish: one 👍 per day, a later one takes the earlier one back
    const several = new Set(cards.map((k) => k.date)).size < cards.length;
    if (several) help.append(this._el("div", null, T("Several dishes for one day: only your last 👍 of that day counts.")));
    const fresh = (...next) => {                    // the keyboard stays on the button at the same place
      const at = [...buttons.children].indexOf(this.shadowRoot.activeElement);
      buttons.replaceChildren(...next);
      if (at >= 0) next[Math.min(at, next.length - 1)].focus({ preventScroll: true });
    };
    const done = () => {
      stack.replaceChildren(this._el("div", "w-done", "🎉"), this._el("h3", null, T("Done – thanks!")),
        this._el("div", "small", rated === 1
          ? (yes.size ? T("1 dish rated 👍.") : T("1 dish rated."))
          : T`${rated} dishes rated, ${yes.size} of them 👍.`));
      fresh(this._button(T("To the plan"), () => this._to(), "button blue"));
      counter.textContent = ""; help.hidden = true;
    };
    const show = () => {
      if (i >= cards.length) return done();
      const k = cards[i];
      counter.textContent = T`${i + 1} of ${cards.length}` + (author ? T` · sent by ${this._before(author)}` : "");
      const [day, date] = this._dayName(k.date);
      const card = this._el("div", "w-card");
      const image = this._imageBox(k, "w-image", true);
      const brand = { yes: this._el("div", "w-brand yes", "👍"), no: this._el("div", "w-brand no", "👎"), must: this._el("div", "w-brand top", "⭐") };
      const tx = this._el("div", "w-text");
      tx.append(this._el("div", "w-day", `${day} · ${date}`), this._el("div", "w-title", k.title));
      const meta = [k.minutes ? T`${k.minutes} min` : "", k.source === "ai" ? T("✨ AI plan") : T`by ${this._before(k.author || "")}`,
        k.for_it.length ? `👍 ${k.for_it.map((n) => this._before(n)).join(", ")}` : "", k.other ? T`+${k.other} other suggestions` : ""].filter(Boolean);
      tx.append(this._el("div", "small", meta.join(" · ")));
      if (k.note) tx.append(this._el("div", "small", `„${k.note}“`));
      const view = this._button(T("View recipe"), () => this._recipeShort(k.recipe_id, view), "link");
      tx.append(view);
      card.append(image, brand.yes, brand.no, brand.must, tx);
      stack.replaceChildren(card);
      // drag with a finger or the mouse
      let x0 = null, y0 = 0, dx = 0, dy = 0;
      const value = () => (dy < -90 && Math.abs(dy) > Math.abs(dx) ? "must" : dx > 90 ? "yes" : dx < -90 ? "no" : null);
      const male = () => {
        card.style.transform = `translate(${dx}px, ${Math.min(dy, 0)}px) rotate(${dx / 18}deg)`;
        const w = value();
        for (const [n, m] of Object.entries(brand)) m.style.opacity = n === w ? 1 : 0;
      };
      card.addEventListener("pointerdown", (e) => { if (e.target.closest("button")) return; x0 = e.clientX; y0 = e.clientY; card.setPointerCapture(e.pointerId); card.classList.add("pulling"); });
      card.addEventListener("pointermove", (e) => { if (x0 === null) return; dx = e.clientX - x0; dy = e.clientY - y0; male(); });
      const go = () => {
        if (x0 === null) return; x0 = null; card.classList.remove("pulling");
        const w = value();
        if (w) ballot(w); else { dx = dy = 0; male(); }
      };
      card.addEventListener("pointerup", go); card.addEventListener("pointercancel", go);
      const at = i;
      const ballot = async (w) => {
        if (sending) return;                          // keys and swipes, too: one vote at a time
        sending = true; failed.hidden = true;
        const away = { yes: [700, 0], no: [-700, 0], must: [0, -800] }[w];
        card.classList.add("drops"); brand[w].style.opacity = 1;
        card.style.transform = `translate(${away[0]}px, ${away[1]}px) rotate(${away[0] / 30}deg)`;
        try {
          const x = await this._api("vote", { suggestion_id: k.suggestion_id, value: w });
          // stored is only what the answer shows as this person's vote – an empty or foreign page (a proxy) is no answer
          const now = (((x || {}).day || {}).suggestions || []).find((v) => v.id === k.suggestion_id);
          if (!now || !now.votes.some((v) => v.who === this._who && v.value === w)) throw new Error(T("no response"));
        }
        catch (e) {
          // not stored: the dish comes back and says why – never “Done – thanks!” for votes that did not arrive.
          // Without an answer (or one of the proxy) it may be stored all the same: voting again does no harm.
          const refused = e.status >= 400 && e.status < 500;
          const why = refused ? `${T("Your vote was not saved.")} ${String(e.message || e)}`
            : `${k.title}: ${T("No answer – maybe your vote did not arrive. Please vote again, that does no harm.")} (${String(e.message || e)})`;
          if (!refused) this._votesChanged(!f.isConnected);
          if (!f.isConnected || i !== at) { this._message(refused ? `${k.title}: ${why}` : why, true); return; }   // closed, or “Later” meanwhile
          sending = false; dx = dy = 0; card.classList.remove("drops"); male();
          failed.textContent = why; failed.hidden = false;
          return;
        }
        rated++;
        this._votesNow((this._votes || []).filter((v) => v.suggestion_id !== k.suggestion_id));
        this._votesChanged(!f.isConnected);                 // (closed before the answer came)
        if (w !== "no") yes.set(k.date, k.suggestion_id); else if (yes.get(k.date) === k.suggestion_id) yes.delete(k.date);
        if (i !== at) { if (i >= cards.length && f.isConnected) done(); return; }
        setTimeout(() => { if (f.isConnected && i === at) { sending = false; i++; show(); } }, 260);
      };
      fresh(
        this._button("👎", () => ballot("no"), "w-button no"),
        this._button("⭐", () => ballot("must"), "w-button top"),
        this._button("👍", () => ballot("yes"), "w-button yes"),
        // also while a vote is under way: after 👎 Fooodie may look for another dish first
        this._button(T("Later"), () => { sending = false; failed.hidden = true; i++; show(); }, "link"));
      this._swipeButton = (e) => { if (!card.isConnected || this._cookCleanup || this._cookElsewhere() || this.shadowRoot?.querySelector(".hg.top")) return; if (e.key === "ArrowRight") ballot("yes"); if (e.key === "ArrowLeft") ballot("no"); if (e.key === "ArrowUp") ballot("must"); };
    };
    if (!this._swipeButtonThere) { this._swipeButtonThere = true; document.addEventListener("keydown", (e) => this._swipeButton && this._swipeButton(e)); }
    show();
  }
  // look at a recipe briefly above the cards (the swipe dialog stays underneath); from: the button on its card
  async _recipeShort(id, from) {
    const r = await this._recipeForView(id);
    if (!r || !from.isConnected) return;             // closed, or already voted: another dish is shown by now
    const h = this._el("div", "hg top"); const f = this._el("div", "dialog");
    const name = this._el("b", null, r.title);
    const shut = () => { h.remove(); if (from && from.isConnected) from.focus({ preventScroll: true }); };
    const x = this._button("✕", shut, "closed"); x.setAttribute("aria-label", T("Close"));
    const k = this._el("div", "f-head"); k.append(name, x);
    const content = this._el("div", "f-content"); f.append(k, content); h.append(f);
    h.addEventListener("click", (e) => { if (e.target === h) shut(); });
    this.shadowRoot.querySelector(".level").append(h);
    this._dialogRole(f, name, shut);
    f.focus({ preventScroll: true });
    this._recipeView(content, r);
  }

  // First time a person ever opens Fooodie (sidebar, may plan): ask for allergies once – remembered per person on the server,
  // so it does not come again on another device. Anyone who already entered allergies before is not asked.
  async _welcomeCheck() {
    if (!this._c.direct || !this._may || this._welcomeShown || this._trMissing) return;
    await this._rememberLoad();
    const s = window.__fooodieRemembered;
    if (!s || s.welcome || this._busy()) return;
    this._welcomeShown = true;
    const own = await this._myPreferences(true);
    if (own.some((p) => p.kind === "allergy")) { this._mem("welcome", true); return; }     // only "don't like" entries: still ask
    // the swipe vote (or anything else) may have opened while the preferences loaded: do not replace it, ask on a later load
    if (this._busy()) { this._welcomeShown = false; return; }
    this._show("welcome");
  }

  // After an update: admins see once what is new in this version, in their language (sidebar only)
  async _newsCheck() {
    if (!this._c.direct || !this._status || !this._status.configure || this._newsShown || this._newsLoading || this._trMissing) return;
    this._newsLoading = true;
    try {
      await this._rememberLoad();
      const s = window.__fooodieRemembered;
      if (!s || this._busy()) return;
      let n = null;
      try { n = await this._api("news"); } catch (e) { return; }
      if (!n || !n.version || s.news_seen === n.version || this._newsShown || this._busy()) return;
      this._newsShown = true;
      if (this._setupShown) { this._mem("news_seen", n.version); return; }      // a new installation: nothing is new yet
      this._news = n;
      this._show("news");
    } finally { this._newsLoading = false; }
  }

  async _myPreferences(fresh) {
    if (!this._c.direct) { this._vl = []; return []; }                // only in the sidebar – there it is certain who you are
    // one read for all who ask meanwhile (each step of a recipe does); failed or never answered: a list already here stays,
    // without one the next to ask reads again
    if (fresh || !this._vl && !this._vlRead) {
      const read = _withDeadline(this._api("preferences")).then((r) => { if (this._vlRead === read) this._prefs(r); })
        .catch(() => { if (this._vlRead === read) this._vlRead = null; });
      this._vlRead = read;
    }
    while (this._vlRead) await this._vlRead;          // a newer read or a change saved meanwhile wins
    return this._vl || [];
  }
  _prefs(r) { this._vl = r.owned; this._vu = r.unreadable || []; this._vlRead = null; }      // unreadable: only id and kind (key lost)
  _unreadableLines(kind, again) {
    return (this._vu || []).filter((e) => e.kind === kind).map((e) => {
      const z = this._el("div", "line");
      z.append(this._el("div", "v-name small", T("not readable – please remove and enter again")), this._button(T("Remove"), async () => {
        const r = await this._run(() => this._api("preferences/away", { id: e.id, unreadable: true }), false); if (r) { this._prefs(r); again(r.owned); }
      }, "button small"));
      return z;
    });
  }
  // named only in the method, not among the ingredients – the plan looks here, too
  _stepMark(node, texts, family) {
    const draw = () => {
      const mine = texts.some((x) => this._stepAllergy(x)), before = node.querySelector(".step-allergy");
      if (before) before.remove();
      if (!mine && !family) return;
      const mark = this._allergyMark(mine); mark.className += " step-allergy";
      node.append(mark, ...node.querySelectorAll(".s-image"));      // at the text, the picture stays below
    };
    if (family) draw();                    // the family's does not wait for my own list
    return this._myPreferences().then(draw);
  }
  // does a step name one of my allergies? (as preferences.hits: allergens.Group.in_step, own words as allergens.word_in_step)
  _stepAllergy(step) {
    const ready = new Map();        // the step for own words, made once and not for every entry
    const hung = this._myHung(step);
    return (this._vl || []).some((v) => {
      if (v.kind !== "allergy") return false;
      if (v.match) return fooodieAllergenHit(v, step, true);
      if (hung(v)) return true;
      const stem = this._myStem(v.value);
      if (!stem) return false;
      const full = this._myNorm(v.value).trim();
      // as preferences._step_texts: its parts and the whole; other characters as a space, and left out as in _myNorm (“E-120” is “e120” there)
      if (!ready.has(v.tools)) {
        const tools = v.tools && new RegExp(v.tools, "g");
        ready.set(v.tools, [...fooodieStepParts(step), String(step).normalize("NFC")].map((part) => {
          const s = part.replace(/t\u00f6pfen/gi, "toepfen");
          const own = " " + `${this._myNorm(s.replace(/[^\p{L}\p{N}]/gu, " "))} | ${this._myNorm(s)}`.split(" ").filter(Boolean).join(" ") + " ";
          const food = fooodieStepFood(own);
          return tools ? food.replace(tools, " ") : food;
        }));
      }
      return ready.get(v.tools).some((t) => {
        // curd cheese: its stem is a pot, only the whole word counts, not stuffing (allergens._STUFF)
        if (full === "topfen") return t.replace(/ (?:aus|voll|hinein|zu|nach)?stopfen(?= )/g, " ").includes(full);
        if (full.length > 4 && t.includes(full)) return true;
        if (this._myAlso(v).some((x) => t.includes(x.split(" ").filter(Boolean).join(" ")))) return true;
        return stem.length > 4 ? t.includes(stem) : t.includes(" " + stem) || stem.length === 4 && t.includes(stem + " ");
      });
    });
  }
  _myNorm(t) { return (t || "").normalize("NFC").toLowerCase().replace(/[\u00a8\u00af\u00b4\u00b8\u02d8-\u02dd]/g, "").normalize("NFKD").replace(/ß/g, "ss").replace(/œ/g, "oe").replace(/æ/g, "ae").replace(/[^a-z0-9 ]/g, "").replace(/ {2,}/g, " ").trim(); }
  _myStem(t) {                                          // a single one shorter for each accent (not ä, ö, ü), not under 5: preferences._stem
    const n = this._myNorm(t);
    const accents = ((t || "").toLowerCase().normalize("NFD").replace(/([aou])\u0308/g, "$1").match(/[\u0300-\u036f]/g) || []).length;
    return n.length > 4 ? n.slice(0, Math.max(4, Math.min(n.length - 2, n.includes(" ") ? n.length : Math.max(5, n.length - 2 - accents)))) : n;
  }
  // the names the recipes show instead of a brand entered as an own word (brands.products), as whole words
  _myAlso(v) { return (v.also || []).map((x) => this._myNorm(x)); }
  // is an own word meant by a hanging one, “Himbeeren” in “Him- und Brombeeren”? (preferences._in_hung)
  _myHung(text) {
    const words = new Map();
    for (const pair of fooodieHung(text)) {
      const [word, last] = pair.map((x) => this._myNorm(x));
      words.set(word, (words.get(word) || new Set()).add(last));
    }
    return (v) => [v.value, ...(v.also || [])].some((name, n) => {
      const full = this._myNorm(name), stem = n ? full.length : this._myStem(name).length;
      for (let i = 2; words.size && full.length > 5 && i < full.length - 3; i++) {
        if ([...(words.get(full.slice(0, i)) || [])].some((last) => last.includes(full.slice(i, Math.max(stem, i + 4))))) return true;
      }
      return false;
    });
  }
  _myHits(ingredient) {
    const z = this._myNorm(ingredient), hung = this._myHung(ingredient);
    let kind = null;
    for (const v of this._vl || []) {
      const stem = this._myStem(v.value);
      const hit = v.match ? fooodieAllergenHit(v, ingredient) : (stem && z.includes(stem)) || this._myAlso(v).some((x) => z.includes(x)) || hung(v);
      if (hit) { if (v.kind === "allergy") return "allergy"; kind = "dislike"; }
    }
    return kind;
  }
  // print a recipe: the app prints the sheet (A4: picture, ingredients in the chosen servings, steps) on the network
  // printer itself – the HA app on iPhone/iPad cannot print a page
  _print(r) {
    return this._serverPrint(`recipe/${r.id}/print`, { servings: Math.round((r.servings || 4) * this._factor(r)) });
  }
  // “Save as PDF”: the same sheet as a file – shared (iPhone/iPad: Files, AirDrop …) or downloaded
  async _savePdf(r) {
    const servings = Math.round((r.servings || 4) * this._factor(r));
    this._message(T("Making the PDF …"));
    const a = await this._run(() => this._api(`recipe/${r.id}/pdf?servings=${servings}`), false);
    if (!a || !a.pdf) return;
    const bytes = Uint8Array.from(atob(a.pdf), (c) => c.charCodeAt(0));
    const file = new File([bytes], a.name || "Fooodie.pdf", { type: "application/pdf" });
    try {
      if (navigator.canShare && navigator.canShare({ files: [file] })) { await navigator.share({ files: [file], title: r.title }); return; }
    } catch (e) { if (e && e.name === "AbortError") return; }
    const url = URL.createObjectURL(file);
    const link = Object.assign(document.createElement("a"), { href: url, download: file.name });
    document.body.append(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
    this._message(T("✓ PDF saved"));
  }
  // printing on the server (recipe and shopping list): the printer of the settings, otherwise the one found in the
  // home network; several found: the person picks one (kept for next time). Never silent: printed or a reason.
  async _serverPrint(path, data) {
    const busy = this._message(T("Printing …"), false, Infinity);   // stays until the answer (finding a printer takes a while)
    const r = await this._run(() => this._api(path, data), false);
    busy.remove();                                        // only its own message, not one shown meanwhile (e.g. the error)
    if (!r) return;
    if (r.ok) { this._message(r.printer ? T`✓ Printed on ${r.printer}` : T("✓ Printed")); return; }
    if (r.choose) { this._printerChoice(r.choose, (address) => this._serverPrint(path, { ...data, printer: address })); return; }
    if (r.no_printer) { this._noPrinter(); return; }
    this._message(r.error || T("Printing failed"), true);
  }
  _printerChoice(list, pick) {
    const f = this._window(T("Which printer?"));
    f.append(this._el("p", "small", T("Fooodie found several printers in the home network. The one you pick is kept for next time.")));
    const box = this._el("div", "people-list");
    for (const pr of list) box.append(this._button(`🖨 ${pr.name || T("Printer")} · ${pr.address}`, () => { this._to(); pick(pr.address); }, "button"));
    f.append(box);
  }
  _noPrinter() {
    // only an administrator's print searches the home network – for anyone else no printer is set yet (F12)
    const admin = this._status && this._status.configure;
    const f = this._window(admin ? T("No printer found") : T("No printer set"));
    if (admin) f.append(this._el("p", null, T("Fooodie found no printer in the home network. Is it switched on and in the same network? You can also type its IP address in the settings.")));
    if (admin) {
      // the printer is one of the rarely needed settings: shown right away from here
      f.append(this._button(T("🖨 Printer settings"), () => { this._mem("sett_advanced", true); this._to(); this._show("settings", { category: "Shopping" }); }, "button blue"));
    } else f.append(this._el("p", "small", T("A Home Assistant administrator can set the printer in ⚙ Settings → Shopping → More settings.")));
  }

  async _f_recipe({ id }) {
    // (editing redraws the view in the same dialog)
    this._focus({ recipe_id: id });
    const r = await this._recipeForView(id);
    if (!r) return;
    const f = this._window(r.title);
    this._recipeView(f, r);
  }

  async _f_review() {
    const f = this._window(T("To review"));
    const rz = (await this._api("recipes?status=preview,without_source,import_error")).recipes;
    f.append(this._el("div", "small", T("Freshly imported (preview), without source, or re-import failed. Tap to view.")));
    const items = this._el("div", "list");
    for (const r of rz) {
      const z = this._el("button", "line");
      const tx = this._el("div", "text"); tx.append(this._el("div", "v-name", r.title), this._el("div", "meta", r.hint || ({ preview: T("Preview") })[r.status] || ""));
      z.append(this._imageBox(r, "mini"), tx);
      z.addEventListener("click", async () => {
        const v = await this._run(() => this._recipeForView(r.id), false);
        if (v) this._preview(this._window(v.title), v);
      });
      items.append(z);
    }
    if (!rz.length) items.append(this._el("div", "small", T("All reviewed.")));
    f.append(items);
  }

  // shopping list in two steps: 1. choose dishes, 2. “Next” computes (with a bar) and shows the ingredients to tick off
  async _f_missing() {
    const f = this._window(T("Still to buy"));
    f.append(this._el("div", "small", T("What the reminder names. “I still have it” leaves it out from now on – spices and tins for two months, fresh things until Sunday.")));
    const box = this._el("div", "shop-choice"); f.append(box);
    box.append(this._el("div", "small", T("Loading …")));
    let r; try { r = await this._api("shopping/missing"); } catch (e) { box.replaceChildren(this._el("div", "small", String(e.message || e))); return; }
    box.replaceChildren();
    if (!(r.missing || []).length) { box.append(this._el("div", "small", T("Nothing missing for the next days."))); return; }
    for (const m of r.missing) {
      const [name, dat] = this._dayName(m.date);
      box.append(this._el("h4", null, `${m.title} – ${name}, ${dat}`));
      // not on the list yet: the ingredients by name; on the list but open: the list lines themselves
      const rows = m.kind === "not_on_list" ? m.ingredients.map((x, i) => [x, (m.names || [])[i] || x]) : m.ingredients.map((x) => [x, x]);
      for (const [shown, key] of rows) {
        const row = this._el("div", "row");
        const have = this._button(T("I still have it"), async () => {
          have.disabled = true;
          try { await this._api("bought", { names: [key] }); row.remove(); } catch (e) { have.disabled = false; this._message(String(e.message || e)); }
        }, "button small");
        row.append(this._el("span", "choice-text", shown), have);
        box.append(row);
      }
    }
    f.append(this._button(T("To the shopping list"), () => this._show("shopping"), "button wide blue"));
  }
  async _f_shopping(o = {}) {
    const f = this._window(T("Shopping list"));
    const z0 = { start: this._start || undefined, days: this._days() };
    const st = this._shoppingState = o.back && this._shoppingState ? this._shoppingState : { daysOff: new Set(), ingredientOff: new Set() };
    f.append(this._el("div", "small", T("Step 1 of 2: Which dishes should go on the shopping list? Deselected ones come back next time.")));
    const cart = this._el("div", "retailer-bar"); f.append(cart);
    this._retailerBar(cart).catch(() => {});   // shopping at retailers: only when one is switched on and ready
    const items = this._el("div", "shop-choice"); f.append(items);
    items.append(this._el("div", "small", T("Loading dishes …")));
    let ans;
    try { ans = await this._api("shopping", { present: [], ...z0, only_days: true }); }
    catch (e) {
      // most often the list is being written right now: said in the window, with a way on – not “Loading …” for good
      const said = this._el("div", "small red", String(e.message || e));
      said.setAttribute("role", "alert");
      items.replaceChildren(said, this._button(T("Try again"), () => this._show("shopping", { back: true }), "button"));
      return;
    }
    const k = ans.days, already = ans.already || [], atHome = ans.at_home || [];
    if (!st.retry) st.retry = new Set();           // days already taken over that should go on the list once more anyway
    // one choice per dish or course ("date|key"): a new side ticked must not bring back the main dish deselected on
    // that day, nor one taken over before (Codex 7); an older server sends no key – then the day
    const tok = (t) => (t.key != null ? `${t.date}|${t.key}` : t.date);
    const chosen = () => [...k.map(tok).filter((x) => !st.daysOff.has(x)), ...already.map(tok).filter((x) => st.retry.has(x))];
    const next = this._button(T("Next →"), () => this._show("shopping2", { days_choice: chosen() }), "button wide blue");
    // “whole day at home” (off by default): the day is done for the shopping list; tapping again takes it back
    const home = (t, on) => this._button(on ? T("🏠 All at home") : T("↺ Not all at home"), async () => {
      // the plan is loaded again (its “all at home” buttons show the new state)
      if (await this._run(() => this._api("shopping/home", { date: t.date, home: on }))) {
        if (!on) for (const x of [...st.daysOff]) if (x === t.date || x.startsWith(t.date + "|")) st.daysOff.delete(x);   // taken back: the day is ticked again
        // only while this chooser is still open: the user may have closed it or opened something else meanwhile
        if (f.isConnected) this._show("shopping", { back: true });
      }
    }, "link");
    const line = (t, isOn, apply, homeButton) => {
      const z = this._el("label", "choice-row");
      const cb = this._el("input"); cb.type = "checkbox"; cb.checked = isOn;
      cb.addEventListener("change", () => { apply(cb.checked); paint(); });
      const [name, dat] = this._dayName(t.date);
      z.append(cb, this._el("span", "choice-text", t.title), this._el("span", "small choice-date", `${name}, ${dat}`));
      if (!(homeButton && this._may && this._status && this._status.home_days && t.date >= this._iso(new Date()))) return z;
      // the button beside the label, not inside it (a label holds one control)
      const row = this._el("div", "home-row");
      row.append(z, home(t, true));
      return row;
    };
    const paint = () => {
      items.replaceChildren(this._el("h4", null, T("Dishes")));
      if (!k.length) { items.append(this._el("div", "small", already.length || atHome.length ? T("No new dishes.") : T("No dishes in this period."))); }
      else {
        const off = k.some((t) => st.daysOff.has(tok(t)));      // only rows shown count (a stale token does not)
        const all = this._button(off ? T("Select all") : T("None"), () => {
          if (off) st.daysOff.clear(); else k.forEach((t) => st.daysOff.add(tok(t)));
          paint();
        }, "link");
        items.append(all);
        for (const t of k) items.append(line(t, !st.daysOff.has(tok(t)), (isOn) => { if (isOn) st.daysOff.delete(tok(t)); else st.daysOff.add(tok(t)); }, true));
      }
      if (already.length) {
        items.append(this._el("h4", null, T("Already put on the list once")));
        items.append(this._el("div", "small", T("List cleared or something missing? Tick it – then the dish goes on again.")));
        const allS = this._button(already.every((t) => st.retry.has(tok(t))) ? T("None") : T("Select all"), () => {
          if (already.every((t) => st.retry.has(tok(t)))) st.retry.clear(); else already.forEach((t) => st.retry.add(tok(t)));
          paint();
        }, "link");
        items.append(allS);
        for (const t of already) items.append(line(t, st.retry.has(tok(t)), (isOn) => { if (isOn) st.retry.add(tok(t)); else st.retry.delete(tok(t)); }));
      }
      const allDishes = () => [...new Set([...chosen(), ...already.map(tok)])];
      if (ans.again) this._shoppingAgain(items, allDishes);
      if (atHome.length) {
        items.append(this._el("h4", null, T("Everything at home")));
        for (const t of atHome) {
          const [name, dat] = this._dayName(t.date);
          const z = this._el("div", "choice-row");
          z.append(this._el("span", "choice-text", t.title), this._el("span", "small choice-date", `${name}, ${dat}`));
          if (this._may) z.append(home(t, false));
          items.append(z);
        }
      }
      const n = chosen().length;
      next.textContent = n ? T`Next → (${n} ${n === 1 ? T("dish") : T("dishes")})` : this._pantryOn() ? T("Next → (pantry/minimum stock only)") : T("Choose a dish first");
      next.disabled = !n && !this._pantryOn();
    };
    paint();
    f.append(next);
  }

  // the plan was changed after the list was made: its amounts are replaced, a tick above would add them once more
  _shoppingAgain(box, dishes) {
    const go = () => this._show("shopping2", { days_choice: dishes(), again: true });
    const said = [
      T("The amounts of these dishes are replaced, not added – also one you typed yourself for the same ingredient."),
      T("Everything else stays, also the ingredients of a side or day you removed from the plan."),
    ].join(" ");
    box.append(this._el("h4", null, T("Plan changed?")), this._el("div", "small", said),
      this._button(T("🔄 Work the list out again"), go, "button wide"));
  }

  async _f_shopping2({ days_choice, again = false }) {
    const f = this._window(T("Shopping list"));
    const st = this._shoppingState || { daysOff: new Set(), ingredientOff: new Set() };
    const z0 = { start: this._start || undefined, days: this._days() };
    if (again) {
      f.append(this._el("div", "small",
        T("Step 2 of 2: Ingredients – worked out again, in place of the old amounts. Untick = not this time.")));
    } else {
      f.append(this._el("div", "small", T("Step 2 of 2: Ingredients – added up and sorted by supermarket section. Untick = not this time. What's already on the list stays.")));
    }
    const top = this._el("div", "row");
    top.append(this._button(T("← Dishes"), () => this._show("shopping", { back: true }), "button"));
    f.append(top);
    const before = this._el("div", "shop-choice"); f.append(before);
    const bottom = this._el("div", "shop-bottom"); f.append(bottom);
    const meter = this._meter(); bottom.append(meter.el);
    meter.put(2, T("Starting …"));
    let v = null;
    try {
      const { job } = await this._api("shopping/preview", { ...z0, days_choice });
      for (;;) {
        const j = await this._api(`shopping/preview/${job}`);
        meter.put(j.progress, j.step, !!j.error);
        if (j.done) { if (j.error) throw new Error(j.error); v = j.result; break; }
        if (!f.isConnected) return;
        await new Promise((r) => setTimeout(r, 700));
      }
    } catch (e) { meter.put(100, T("Error: ") + (e.message || e), true); return; }
    if (!f.isConnected) return;
    bottom.replaceChildren();
    if (!fooodieToConfirm(v)) {
      const said = again ? T("Nothing to buy. Only the old amounts are taken off the list.")
        : T("Nothing new for the shopping list.");
      before.append(this._el("div", "small", said));
    }
    for (const g of v.sections) {
      before.append(this._el("div", "section", g.name));
      for (const e of g.post) {
        const line = this._el("label", "choice-row");
        const cb = this._el("input"); cb.type = "checkbox"; cb.checked = !st.ingredientOff.has(e.name); cb.value = e.name;
        cb.addEventListener("change", () => { if (cb.checked) st.ingredientOff.delete(e.name); else st.ingredientOff.add(e.name); });
        const tx = this._el("span", "choice-text", e.text);
        const short = (t) => t.split(/ – | - | \/ |: /)[0];          // “Kassler mit Sauerkraut – nach Hausfrauenart” -> front part
        if ((e.recipes || []).length) tx.append(this._el("span", "choice-for", T("for ") + e.recipes.map(short).join(" · ")));
        line.append(cb, tx);
        if (this._may) line.append(this._button(T("always at home"), async () => { if (await this._run(() => this._api("pantry", { name: e.name, staple: true }), false)) { line.remove(); pantryShow(); } }, "link"));
        before.append(line);
      }
    }
    if (v.left_out.length) {
      before.append(this._el("div", "small", T("Already at home, not on the list: ") + v.left_out.join(", ")));
    }
    // fresh shortly before (off by default): held back for days further away, they come onto the list by themselves later –
    // ticked like the rest (unticked: not wanted at all)
    if ((v.held || []).length) {
      before.append(this._el("div", "section", T`Fresh – comes onto the list ${v.fresh_days} days before cooking or preparing`));
      for (const e of v.held) {
        const line = this._el("label", "choice-row");
        // a box of its own, for the meals it was held back for: the same name may be on the list for a nearer day
        // unticked is remembered by name (the meals may change when going back to step 1), sent with its meals
        const key = "fresh:" + e.name;
        const cb = this._el("input"); cb.type = "checkbox"; cb.checked = !st.ingredientOff.has(key); cb.value = e.token || key;
        cb.addEventListener("change", () => { if (cb.checked) st.ingredientOff.delete(key); else st.ingredientOff.add(key); });
        const tx = this._el("span", "choice-text", e.text);
        tx.append(this._el("span", "choice-for", T("for ") + e.recipe));
        line.append(cb, tx);
        before.append(line);
      }
    }
    const runOut = new Set();
    const chips = this._el("div", "chips");
    // “run out” taps still being saved: confirming waits, or the list would miss them; and while the list is written
    // no further tap: its choice is already sent, the chip would say “goes on the list” for nothing
    let marking = 0, writing = false, items = [];
    // “goes on the list” only for what this confirming really sends: tapped here, or a ticked line above
    const goes = (name) => runOut.has(name)
      || [...before.querySelectorAll("input[type=checkbox]")].some((b) => b.checked && b.value === name);
    const ready = () => {
      go.disabled = marking > 0 || !again && !fooodieToConfirm(v) && !runOut.size;   // again: may only take off
      chips.querySelectorAll("button").forEach((b) => { b.disabled = writing; });
      for (const { x, c } of items) {
        const on = goes(x.name);
        c.className = on ? "chip on" : "chip";
        c.textContent = x.display + (on ? T(" – goes on the list") : T(" · run out?"));
      }
    };
    before.addEventListener("change", ready);
    const z = this._el("div", "row");
    const go = this._button(T("🛒 Put ticked items on the shopping list"), async () => {
      const classify = [...before.querySelectorAll("input[type=checkbox]")].filter((c) => c.checked).map((c) => c.value);
      // which held boxes the preview showed (ticked or not): a plain ticked name then means the meals shown for the list
      classify.push(...(v.held || []).map((e) => "shown:" + (e.token || "fresh:" + e.name)));
      classify.push(...runOut);         // tapped as “run out” below the preview: “goes on the list”
      classify.push("shown:");          // this card says which held boxes it showed – also when there were none (Codex 12)
      writing = true; ready();
      const r = await this._run(() => this._api("shopping/fill", { ...z0, classify, days_choice, new: again }), false);
      writing = false; ready();
      if (r) {
        this._shoppingState = null;
        if (f.isConnected) this._to();         // closed meanwhile: whatever is open now stays
        // short: dish names can be long – the first two, shortened, then “+3”
        const names = r.days.map((t) => t.title.split(/ – | - | \/ |: /)[0]).map((t) => (t.length > 28 ? t.slice(0, 27) + "…" : t));
        const shown = names.slice(0, 2).join(", ") + (names.length > 2 ? ` +${names.length - 2}` : "");
        this._message(T`Shopping list: ${r.entries} items` + (names.length ? T` (new: ${shown})` : ""));
      }
    }, "button blue");
    ready();          // also with only fresh things held back for later (they are saved then)
    z.append(go, this._button(T("🖨 Print"), () => this._serverPrint("print", {})));
    bottom.append(z);
    const pantryShow = async () => {
      const vr = (await this._api("pantry")).pantry;
      chips.replaceChildren(); items = [];
      if (!vr.length) chips.append(this._el("span", "small", T("Nothing marked as “always at home” yet.")));
      for (const x of vr) {
        const c = this._el("button", "chip");          // its text: ready()
        items.push({ x, c });
        let busy = false;                    // (not disabled: the focus would be lost)
        c.addEventListener("click", async () => {
          if (busy || writing || goes(x.name)) return;
          busy = true; marking++; ready();
          try {
            if (await this._run(() => this._api("pantry", { name: x.name, all: true }), false)) runOut.add(x.name);
          } finally { busy = false; marking--; ready(); }
        });
        const away = this._button("×", async () => {
          if (await this._run(() => this._api("pantry", { name: x.name, staple: false }), false)) pantryShow();        // “run out” before: still wanted
        }, "chip");
        away.title = T("no longer “always at home”");
        chips.append(c, away);
      }
      ready();                               // drawn anew while the list is written
    };
    f.append(this._el("h4", null, T("Always at home – tap “run out”")), chips, bottom);     // buttons stay visible at the bottom
    await pantryShow();
  }
}
// Shopping at retailers: one button per retailer that is switched on and ready (“In den Warenkorb bei: Picnic”) – only
// for people who may plan; the server sends the shopping list from Home Assistant, the card only says which retailer
AppleFooodieCard.prototype._retailerBar = async function (box) {
  if (!this._may) return;
  const r = await this._api("retailers");
  const ready = (r && r.offered ? r.retailers : []).filter((x) => x.state === "ok");
  box.replaceChildren();
  for (const x of ready) {
    const b = this._button(T`🛒 Into the cart at: ${x.name}`, () => this._retailerSend(x, false), "button wide blue");
    box.append(b);
    if ((x.sent || []).length) box.append(this._el("div", "small", T`${x.sent.length} of the list already sent to ${x.name}`));
  }
};

AppleFooodieCard.prototype._retailerSend = async function (x, again) {
  const level = this.shadowRoot && this.shadowRoot.querySelector(".level");
  const owner = level && level.firstChild;           // the dialog the press came from
  const r = await this._run(() => this._api("retailers/send", { retailer: x.id, again }), false);
  if (!r) return;
  if (!r.items.length && !r.more && !r.left_out) { this._message(T("Nothing new on the shopping list for this cart.")); return; }
  const count = (s) => r.items.filter((i) => i.state === s).length;
  const rest = r.more + count("not_sent");            // past the 100 or past the time: a normal press sends them
  if (level && level.firstChild !== owner) {          // another dialog opened meanwhile: keep it, say it briefly
    this._message(T`${count("found") + count("sent")} items sent to ${r.retailer} – please check before ordering.`
      + (count("unclear") ? " " + T`${count("unclear")} unclear – please check.` : "") + (rest ? " " + T`${rest} more items – press again to send them.` : ""));
    return;
  }
  const list = x.id === "todo";                       // a to-do list gets the lines, there is no cart
  const f = this._window(list ? T`Sent to ${r.retailer}` : T`In the cart at ${r.retailer}`);
  // the retailer picks the product: the cart needs a look before ordering – Fooodie never orders
  if (!list) f.append(this._el("div", "retailer-note", T("The retailer picks the products itself – please check the cart in its app before you order. Fooodie only fills the cart, it never orders or pays.")));
  // “found”: the retailer put it into the cart; “sent”: handed to the list or script – what happens there is theirs
  const sum = [[count("found"), T("put into the cart")], [count("sent"), T("handed over")], [count("not_found"), T("not found")], [count("unclear"), T("unclear – please check")],
    [count("not_sent"), T("not sent this time")]].filter(([n]) => n).map(([n, t]) => `${n} ${t}`).join(" · ");
  if (sum) f.append(this._el("div", "small", sum));
  const explain = (text) => f.append(this._el("div", "small", text));
  if (count("not_found")) explain(
    T("✗: nothing found, or an error from Home Assistant. These lines go again at the next press, after the others."));
  if (count("unclear")) explain(T("?: no answer in time – the line may have arrived all the same. It counts as sent."));
  const SHOWN = { found: "✓", sent: "✓", not_found: "✗", unclear: "?", not_sent: "…" };
  const ul = this._el("ul", "retailer-result");
  for (const i of r.items) {
    const li = this._el("li", "r-" + i.state);
    li.append(this._el("span", "r-mark", SHOWN[i.state] || ""), this._el("span", null, i.text));
    // only where a count went into a cart: not for what was not sent, nor for a line copied to a to-do list as it is
    const counted = !list && (i.state === "found" || i.state === "unclear");
    if (counted) li.append(this._el("span", "small", ` → ${i.what} × ${i.amount}`));
    if (i.check && (counted || (i.state === "sent" && x.id === "script"))) li.append(this._el("span", "chip warn", T("check the amount")));
    ul.append(li);
  }
  if (r.items.length) f.append(ul);
  else f.append(this._el("div", "small", T("Nothing new on the shopping list for this cart.")));
  if (rest) f.append(this._el("div", "small", T`${rest} more items – press again to send them.`));
  const end = this._el("div", "row bottom");
  if (rest) end.append(this._button(T("Send the rest"), () => this._retailerSend(x, false), "button blue"));
  if (r.left_out) {
    f.append(this._el("div", "small", T`${r.left_out} already sent to ${r.retailer} before – not sent again.`));
    // starts over: everything on the list goes once more, also what this press just added
    end.append(this._button(T("Send all again"), () => {
      if (confirm(list ? T`Send the whole list to ${r.retailer} once more? Every line goes on it again – also what was just added.`
        : T`Send the whole list to ${r.retailer} once more? Everything goes into the cart again – also what was just added.`)) return this._retailerSend(x, true);
    }, "button"));
  }
  end.append(this._button(T("Got it"), () => this._to(), "button blue"));
  f.append(end);
};

AppleFooodieCard.prototype._f_admin = async function () {
  const f = this._window(T("Help"));
  // own language (per person) – moved here from the top bar in 0.9.2
  const lr = this._el("label", "row help-language");
  lr.append(this._el("span", null, T("Language")), this._languageButton());
  f.append(lr);
  if (typeof window.fooodieDesign === "function") {
    const dr = this._el("label", "row help-language");
    dr.append(this._el("span", null, T("Design")), this._designButton());
    f.append(dr);
  }
  const part = (title, text) => f.append(this._el("h4", null, title), this._el("div", "small", text));
  part(T("Plan"), T("“AI plan” fills free days (no meat or the same side dish twice in a row). Tap a day to suggest something yourself ")
    + T("– with “AI: suggest a dish” the AI looks for something for exactly that day. With “Send for vote” everyone gets a phone notification and votes by swiping (right 👍, left 👎, up ⭐). On a PC you move a dish by dragging it to another day, otherwise use “📅 Move to another day” inside the day."));
  part(T("Import recipes"), T("Via “Recipe” (＋): link (expand ▾ for several, one per line), recipe text/bookmarklet, photo/PDF – or “✍️ Write it yourself”. ")
    + T("With “–” at the top of the window the import keeps running in the background. For sites that block imports there is a bookmarklet under ⚙ Settings → Planning."));
  part(T("Cooking"), T("In a recipe, “👩‍🍳 Cooking mode”: step by step with the ingredients of each step; adjust servings with − / +. Notes stay with the recipe, ✏️ Edit corrects it."));
  part(T("Shopping list"), T("Filled via “Shopping” (you choose what goes on it). Items you add yourself are sorted into sections after a minute."));
  // shopping at retailers: only where it is offered (for now Germany) – the notes the maintainer asked for, in short
  const shop = this._el("div"); f.append(shop);
  this._api("retailers?only=offered").then((r) => {
    if (!r || !r.offered) return;
    shop.append(this._el("h4", null, T("Shopping at retailers")), this._el("div", "small",
      T("“🛒 Into the cart at …” in the shopping list sends its lines through Home Assistant to the chosen destination: a retailer's cart, a to-do list or an admin's script. Fooodie never orders or pays. A retailer picks the products itself, so check its cart in its app before you order. Set up under ⚙ Settings → Shopping (admins).") + " "
      + T("The retailer integrations are made by third parties, without any guarantee; unofficial ones may break the retailer's terms of use – at your own risk. The lines of your list go to the chosen destination: through the integration to the retailer, to the service of the to-do list (e.g. Bring!) or to the admin's script. Brand names belong to their owners.")));
  }).catch(() => {});
  part(T("Settings"), T("Who may vote (voters), who may only view (read_only; with “only_listed_users” everyone else sees nothing), admins, planning period, AI and TV are set in HA under Settings → Apps → Fooodie → Configuration."));
  if (this._c.direct && this._may) f.append(this._button(T("🥜 My allergies & preferences"), () => this._show("preferences"), "button wide"));
  this._feedback(f);
};
// “Report a bug” / “Suggest an idea” at the end of the help: opens the GitHub form in a new tab
AppleFooodieCard.prototype._feedback = function (f) {
  const info = { version: "", ha_version: (this._h && this._h.config && this._h.config.version) || "", language: FOOODIE_LANGUAGE,
    browser: fooodieBrowser(navigator.userAgent) };
  this._api("about").then((x) => { info.version = x.version || ""; info.ha_version = x.ha_version || info.ha_version; }).catch(() => { /* without versions */ });
  const hint = T("Please add logs yourself and remove personal data first.");
  const row = this._el("div", "row");
  for (const [kind, label] of [["bug", T("🐞 Report a bug")], ["idea", T("💡 Suggest an idea")]]) {
    const b = this._button(label, () => window.open(fooodieIssueUrl(kind, info), "_blank", "noopener"), "button");
    b.title = hint; row.append(b);
  }
  f.append(this._el("h4", null, T("Feedback")), row,
    this._el("div", "small", T("Opens a form on GitHub in a new tab. Only the Fooodie and Home Assistant version, the language and the browser are filled in.") + " " + hint));
};
// own allergies/intolerances and “I don't like” – stored encrypted, visible only to yourself
AppleFooodieCard.prototype._f_preferences = async function () {
  const f = this._window(T("My allergies & preferences"));
  f.append(this._el("div", "small", T("Only you see this list. It is stored encrypted. The AI plan never picks anything with your ")
    + T("allergies and less often what you don't like.") + " " + T(FOOODIE_ALLERGY_SHOWN)));
  f.append(this._el("div", "small allergy-note", T(FOOODIE_ALLERGY_NOTE)));
  const items = this._el("div", "list"); f.append(items);
  const render_view = (owned) => {
    items.replaceChildren();
    for (const [kind, title] of [["allergy", T("⚠ Allergies & intolerances")], ["dislike", T("👎 I don't like")]]) {
      items.append(this._el("h4", null, title));
      const there = owned.filter((e) => e.kind === kind);
      for (const e of there) {
        const z = this._el("div", "line");
        z.append(this._el("div", "v-name", e.value), this._button(T("Remove"), async () => {
          const left = await this._run(() => this._api("preferences/away", { id: e.id }), false);
          if (left) { this._prefs(left); render_view(left.owned); this._ts = 0; this._dataState = null; this._load(); }
        }, "button small"));
        items.append(z);
      }
      const lost = this._unreadableLines(kind, render_view); items.append(...lost);
      if (!there.length && !lost.length) items.append(this._el("div", "small", T("– nothing entered –")));
    }
  };
  render_view(await this._myPreferences(true));
  const fresh = this._el("div", "row");
  const value = this._el("input", "input"); value.placeholder = T("e.g. nuts, celery, coriander");
  let kind = "allergy";
  const choice = this._segment([["allergy", T("Allergy")], ["dislike", T("I don't like")]], kind, (w) => { kind = w; });
  const extra = this._button(T("Add"), async () => {
    const r = await this._run(() => this._api("preferences", { kind, value: value.value.trim() }), false);
    if (r) {
      this.shadowRoot.querySelectorAll(".toast.red").forEach((x) => x.remove());   // an earlier “at least 3 letters” is answered
      value.value = ""; this._prefs(r); render_view(r.owned); this._ts = 0; this._dataState = null; this._load();
    }
  }, "button blue");
  value.addEventListener("keydown", (e) => { if (e.key === "Enter") extra.click(); });
  fresh.append(value, choice, extra);
  f.append(this._el("h4", null, T("New")), fresh, this._el("div", "small", T("Tip: enter general terms and specifics, e.g. “nuts” and “almonds”, or “milk”, “cream”, “cheese” for lactose.")));
};

// Welcome: allergies on the first ever start of a person (common ones as one-tap chips, anything else typed in)
const FOOODIE_ALLERGENS = ["nuts", "peanuts", "gluten", "milk", "eggs", "fish", "shellfish", "soy", "celery", "mustard", "sesame", "lupin", "sulphites"];
// an import that read only a part of the recipe, as long as nobody has compared it with the original – and what it was
const FOOODIE_READ_PARTLY = "⚠ The ingredients were not read completely – please compare them with the original.";
const FOOODIE_NOT_READ = { text: "The AI only read a part of the long text.",
  pages: "Not all pages of the PDF could be read.",
  pictures: "Not all pictures could be read.", length: "The recipe is longer than Fooodie can keep." };
const FOOODIE_ALLERGY_UNCHECKED = "⚠ Allergies cannot be fully checked right now – please check the ingredients yourself.";
const FOOODIE_DAMAGED =
  "⚠ The settings file cannot be read. Fooodie uses the last good state, changed settings are not saved.";
// said where allergies are entered: what the others see of them
const FOOODIE_ALLERGY_SHOWN = "In recipes your allergies are marked for everyone who cooks, on every device and in print: as “⚠ allergy” at the ingredient or step, without names. The voice assistant says them, too.";
// Shown wherever allergies are entered or highlighted: matching only sees the words of the ingredient list
const FOOODIE_ALLERGY_NOTE = "Fooodie only recognises allergens by the words in the ingredient list and the steps. It can miss some – e.g. in ready-made products, under unusual names, with typos, or as traces. Always check the ingredients and packaging yourself. We accept no responsibility.";
// A common allergen: the server sends its words with the entry (v.match, from allergens.py) – matched exactly like
// allergens.Group.hits there: folded text, look-alikes (v.match.skip) cut out, words anywhere, "whole" only as a word.
const fooodieFold = (t) => fooodieLetters(t).replace(/[^a-z0-9]+/g, " ").trim();
// lower case without accents, punctuation stays – allergens._letters
const fooodieLetters = (t) => String(t || "").replace(FOOODIE_INVISIBLE, "").toLowerCase().normalize("NFKD")
  .replace(/ß/g, "ss").replace(/œ/g, "oe").replace(/æ/g, "ae").replace(/[̀-ͯ]/g, "")
  .replace(/[\u1680\u2028\u2029]/g, " ");
const FOOODIE_INVISIBLE = /[\u00ad\u034f\u061c\u180b-\u180f\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufe00-\ufe0f\ufeff]/g;      // allergens.INVISIBLE
// a text as it is meant: without invisible characters, hanging words completed as parts of their own (“Erd- und Walnüsse”) – allergens._written_out
const FOOODIE_WHOLE = ["Erdnuss", "Kuhmilch", "Schlagsahne", "Vollkornmehl"];        // allergens._WHOLE
const FOOODIE_HANGING = (() => {
  const and = "(?:[,/&+]|(?:und|oder|bzw|sowie|en|of|u(?=\\.))\\b\\.?)", end = "(?![a-zäöüß]))", any = "[a-zäöüß]{0,15}?";
  // the last word only gives a size or shape (allergens._NO_SIZE): it names no food, so no hanging word is completed from it
  const noSize = "(?![a-zäöüß]*?(?:gro(?:ß|ss)|dick|förmig|formig)(?:e[nrs]?)?(?![a-zäöüß]))";
  const to = ")[-‐‑–](?=\\s?" + and + "(?:\\s|" + and + "|[a-zäöüß]{2,15}[-‐‑–]){0,12}" + noSize;
  return new RegExp("(?:^|[^a-zäöüß])(?:(erd" + to + "(?!muskat|butternu|genu)" + any + "(?:n[uü](?:ss|ß)[a-zäöüß]{0,12}|kerne?n?)" + end
    + "|(kuh|ziegen|schafs?|stuten|büffel|voll|mager|frisch|roh|heu|weide|kondens|trocken|dick|sauer|h|koe(?:ien)?|geiten|schapen|(?:half)?volle|magere|karne|rauwe" + to + any + "(?:milch|melk)" + end
    + "|(schlag|slag" + to + any + "(?:sahne|room)" + end + "|(vollkorn|volkoren" + to + any + "(?:mehl|meel|bloem)" + end + ")", "gi");
})();
// meant: patterns of the server and the food each stands for (allergen_words.MEANT)
const fooodieWritten = (text, meant, umlaut) => {
  let t = String(text || "").normalize("NFC").replace(/[\x1c-\x1f\x85]/g, " ");      // blanks for Python only
  const seen = t.replace(FOOODIE_INVISIBLE, "");
  if (seen !== t) t = seen + "\n" + t.replace(FOOODIE_INVISIBLE, " ");
  const plain = fooodieLetters(t);
  return [t, ...[...t.matchAll(FOOODIE_HANGING)].map((m) => FOOODIE_WHOLE[m.slice(1).findIndex(Boolean)]),
    ...meant.filter(([pattern]) => pattern.test(plain)).map(([, name]) => name),
    ...(plain.match(umlaut) || []).map((word) => word.replace(/([aou])e/g, "$1"))].join("\n");      // “Kaese”
};
// exclusions as in allergens.Group: whole word plus an inflection ending; *word: also at the end of a compound (suffix), *word*: anywhere (inner)
const fooodieSkip = (m, esc) => {   // no lookbehind: Safari before 16.4 cannot compile it
  const parts = [];
  const end = "(?:e|n|s|en|er|es|ns|ern|nen)?(?= )";
  const pan = (w) => esc(w) + (w.endsWith(" pan") ? "(?! (?:fried|fry|seared|roasted|toasted|cooked|grilled|browned|crisped|crisp|sauteed|charred|braised) )" : "");   // allergens._pan
  if (m.skip.length) parts.push(" (?:" + m.skip.map(pan).join("|") + ")" + end);
  if ((m.suffix || []).length) parts.push("(?:" + m.suffix.map(esc).join("|") + ")" + end);
  if ((m.inner || []).length) parts.push(m.inner.map(esc).join("|"));
  return parts.length ? new RegExp(parts.join("|"), "g") : null;
};
// a folded step: the wrap to eat, not the verb (allergens._A_WRAP), and the butter without the moulds (allergens._BUTTERED)
const fooodieStepFood = (t) => t.replace(/ (an?|the|each|every|one|your|this|per|another|[0-9]+)( (?!(?:plastic|cling|saran|foil|film) )[a-z]+)? wrap(?= )/g, " $1$2 wraps")
  .replace(FOOODIE_BUTTERED, " $1");
const FOOODIE_BUTTERED = new RegExp(" (beurr(?:er|ez)) (?:(?:un|le|les|des|vos) )?(?:moules?"
  + "(?: (?:a|en) (?:muffins?|gateaux?"
  + "|cakes?|tartes?|tartelettes?|manque|silicone|kouglof|madeleines?|financiers?|souffles?|cupcakes?))?"
  + "|fonds?(?= (?:$|(?:et|avec|puis|(?:des|de vos|de ces) moules) )))(?= )", "g");
// a step in parts, at the separators and at the end of a sentence (allergens.step_parts)
// each hanging word with the last one, for own words: “Him- und Brombeeren” (allergens.hung)
const FOOODIE_HUNG = (() => {
  const and = "(?:[,/&+]|(?:und|oder|bzw|sowie|en|of|u(?=\\.))\\b\\.?)";
  const noSize = "(?!\\p{L}*?(?:gro(?:ß|ss)|dick|förmig|formig)(?:e[nrs]?)?(?!\\p{L}))";    // the last word is only a size/shape
  return new RegExp("(?:^|[^\\p{L}])(\\p{L}{2,15})[‐‑–\\-](?=\\s?" + and + "(?:\\s|" + and + "|\\p{L}{2,15}[‐‑–\\-]){0,12}" + noSize + "(\\p{L}{4,30})(?![\\p{L}‐‑–\\-]))", "giu");
})();
const fooodieHung = (text) => [...String(text || "").normalize("NFC").replace(FOOODIE_INVISIBLE, "").matchAll(FOOODIE_HUNG)].map((m) => [m[1], m[2]]);
const fooodieStepParts = (text) => String(text || "").normalize("NFC").replace(/\b(ste?|k?gr?|in(?=\. pans?\b))\./gi, "$1")
  .split(/[+,;/&|()[\]\n]|[.!?:…]["”“’»')]*(?=\s|$)|\s[-–—]+\s/);
// step: running text of the method, tools and shapes with a food's name do not count (as allergens.Group.in_step)
const fooodieAllergenHit = (v, text, step = false) => {
  if (!v._re) {
    const esc = (w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const m = v.match;
    v._re = { skip: fooodieSkip(m, esc), meant: (m.meant || []).map(([pattern, name]) => [new RegExp(pattern), name]),
      umlaut: new RegExp(m.umlaut || "$^", "g"),
      hit: new RegExp([...m.words.map(esc), ...m.whole.map((w) => " " + esc(w) + " ")].join("|")) };
    // the bare name of a dish counts in the ingredients only (allergen_dishes.LINES_ONLY)
    const here = (w) => !(m.lines || []).includes(w);
    v._re.step = new RegExp([...m.words.filter(here).map(esc), ...m.whole.filter(here).map((w) => " " + esc(w) + " ")].join("|"));
  }
  if (step && v.match.tools && !v._re.tools) v._re.tools = new RegExp(v.match.tools, "g");
  const tools = step ? v._re.tools : null;
  const line = fooodieWritten(text, v._re.meant, v._re.umlaut);
  // each part of the line on its own (as allergens.SEPARATORS): “coconut + milk” must not fold into “coconut milk”; and once
  // more split as a step (allergens._line_food): “For the rice: milk” holds no rice milk
  // pots in a step (“Töpfen”): folded they would read like Topfen, the curd cheese (allergens.POTS)
  return (step ? fooodieStepParts(line) : [...new Set([...line.split(/[+,;/&|()[\]\n]/), ...fooodieStepParts(line)])]).some((part) => {
    let t = " " + fooodieFold(step ? part.replace(/t\u00f6pfen/gi, " ") : part) + " ";
    if (step) t = fooodieStepFood(t);
    if (tools) t = t.replace(tools, " ");
    if (v._re.skip) t = t.replace(v._re.skip, " ");
    return (step ? v._re.step : v._re.hit).test(t);
  });
};
AppleFooodieCard.prototype._f_welcome = async function () {
  this._mem("welcome", true);                 // shown once – everything can be changed later in the menu
  const f = this._window(T("Welcome to Fooodie"));
  f.append(this._el("div", "small", T("Do you have food allergies or intolerances? Fooodie then never plans dishes with them and highlights them for you in recipes. Only you see this list; it is stored encrypted.") + " " + T(FOOODIE_ALLERGY_SHOWN)));
  const mine = this._el("div", "list");
  const show = (owned) => {
    mine.replaceChildren(this._el("h4", null, T("Your allergies:")));
    const al = owned.filter((e) => e.kind === "allergy");
    for (const e of al) {
      const z = this._el("div", "line");
      z.append(this._el("div", "v-name", e.value), this._button(T("Remove"), async () => {
        const r = await this._run(() => this._api("preferences/away", { id: e.id }), false); if (r) { this._prefs(r); show(r.owned); }
      }, "button small"));
      mine.append(z);
    }
    const lost = this._unreadableLines("allergy", show); mine.append(...lost);
    if (!al.length && !lost.length) mine.append(this._el("div", "small", T("– nothing entered –")));
  };
  const add = async (value) => {
    if (!value) return;
    const r = await this._run(() => this._api("preferences", { kind: "allergy", value }), false);
    if (r) { this._prefs(r); show(r.owned); this._ts = 0; this._dataState = null; }
  };
  f.append(this._el("h4", null, T("Common allergies – tap to add:")));
  const chips = this._el("div", "row");
  for (const a of FOOODIE_ALLERGENS) {
    const b = this._button(T(a), () => { b.disabled = true; add(T(a)); }, "button small");
    chips.append(b);
  }
  const other = this._el("div", "row");
  const value = this._el("input", "input"); value.placeholder = T("Other allergy, e.g. kiwi");
  const plus = this._button(T("Add"), () => { const v = value.value.trim(); value.value = ""; add(v); }, "button");
  value.addEventListener("keydown", (e) => { if (e.key === "Enter") plus.click(); });
  other.append(value, plus);
  f.append(chips, other, mine, this._el("div", "small allergy-note", T(FOOODIE_ALLERGY_NOTE)), this._el("div", "small", T("You can change this any time in the menu under “🥜 My allergies & preferences” – also what you don't like.")));
  show(await this._myPreferences(true));
  const end = this._el("div", "row bottom");
  end.append(this._button(T("✓ Done"), () => { this._to(); this._load(); }, "button blue"),
    this._button(T("I have no allergies"), () => this._to(), "button"));
  f.append(end);
};

// What's new in this version (admins): the newest changelog entry in the person's language; **bold** and `code` only
function fooodieInline(el, text) {
  for (const part of String(text).split(/(\*\*[^*]+\*\*|`[^`]+`)/)) {
    if (!part) continue;
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) { const b = document.createElement("b"); b.textContent = part.slice(2, -2); el.append(b); }
    else if (part.startsWith("`") && part.endsWith("`") && part.length > 2) { const c = document.createElement("code"); c.textContent = part.slice(1, -1); el.append(c); }
    else el.append(document.createTextNode(part));
  }
  return el;
}
AppleFooodieCard.prototype._f_news = async function () {
  let n = this._news;
  if (!n) { try { n = await this._api("news"); } catch (e) { n = null; } }
  const f = this._window(n && n.version ? T("New in Fooodie {0}", n.version) : T("📰 What's new"));
  if (!n || !n.version) { f.append(this._el("div", "small", T("Nothing to show."))); return; }
  this._mem("news_seen", n.version);
  // the changelog writes “0.9.2.11 – small card fixes”: as a heading of its own the text starts with a capital letter
  if (n.title) f.append(this._el("h4", null, n.title.charAt(0).toLocaleUpperCase(fooodieLocale()) + n.title.slice(1)));
  for (const g of n.groups || [{ title: "", items: n.items || [] }]) {          // (without groups: an older app)
    if (g.title) f.append(fooodieInline(this._el("h5", "news-head"), g.title));
    const list = document.createElement("ul"); list.className = "news";
    for (const item of g.items) list.append(fooodieInline(document.createElement("li"), item));
    f.append(list);
  }
  const end = this._el("div", "row bottom");
  end.append(this._button(T("Got it"), () => this._to(), "button blue"));
  f.append(end);
};

// duplicate recipes (admins): look at pairs and merge them – plan, notes, stars move along
AppleFooodieCard.prototype._f_duplicates = async function () {
  const f = this._window(T("Duplicate recipes"));
  const items = this._el("div", "list"); f.append(items);
  const render_view = ({ duplicates: pairs, stopped }) => {
    items.replaceChildren();
    if (stopped) items.append(this._el("div", "small", T("The search took too long and was stopped – there may be more duplicates.")));
    else if (!pairs.length) { items.append(this._el("div", "small", T("No duplicate recipes found. 👍"))); return; }
    for (const p of pairs) {
      const box = this._el("div", "duplicate");
      box.append(this._el("div", "small", p.reason));
      for (const [keep, away] of [[p.a, p.b], [p.b, p.a]]) {
        const z = this._el("div", "line");
        const tx = this._el("div", "text"); tx.append(this._el("div", "v-name", keep.title), this._el("div", "meta", keep.source_text || keep.source || T("no source")));
        z.append(this._imageBox(keep, "mini"), tx, this._button(T("Keep"), async () => {
          if (!confirm(T`Keep “${keep.title}” and merge “${away.title}” into it? Plan, notes and stars move along.`)) return;
          const r = await this._run(() => this._api("duplicates/together", { keep: keep.id, away: away.id }));
          if (!r) return;
          for (const { id } of [keep, away]) this._recipeChanged(id);
          this._rz = null; this._message(T("Merged")); render_view(r);
        }, "button small"));
        box.append(z);
      }
      items.append(box);
    }
  };
  items.append(this._el("div", "small", T("Searching …")));
  render_view(await this._api("duplicates"));
};

// settings (admins only, sidebar only): everything of the app configuration, by group
// ---------- Settings: one field (shared by the settings window and the first-start setup)
AppleFooodieCard.prototype._settField = function (fd, w, values, mem) {
  const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  const NAMES = { auto: T("Auto (HA language)"), en: "English", de: "Deutsch", es: "Español", fr: "Français", nl: "Nederlands", it: "Italiano", majority: T("Majority"), all: T("All"), none: T("None"), never: T("Never"), if_full: T("When full"), always: T("Always"),
    only_with_key: T("Only with API key"), all_: T("All"), simple: T("Easy"), medium: T("Medium"), any: T("Any"), cheap: T("Cheap"),
    home_assistant: "Home Assistant", pollinations: T("Free (Pollinations)"), off: T("Off"), on: T("On"), providers: T("AI provider"), custom: T("Own server"),
    a1111: "Automatic1111 / Forge", fooocus: "Fooocus-API", openai: T("OpenAI-compatible"),
    Mon: T("Mon"), Tue: T("Tue"), Wed: T("Wed"), Thu: T("Thu"), Fri: T("Fri"), Sat: T("Sat"), Sun: T("Sun") };
  // a list of several controls is no label: a click on a name would switch the first control of the list
  const z = this._el(["phones", "speakers", "push_people"].includes(fd.field_type) ? "div" : "label", "sett-row");
  z.dataset.key = fd.key;                            // the settings dialog finds the line again after drawing it anew
  const label = this._el("span", "sett-text", fd.text);
  if (fd.note) label.append(this._el("small", "sett-note", fd.note));   // short label, the details in small type below
  z.append(label);
  let el;
  const selectionField = (pairs, empty) => {
    const sel = this._gselect("input select-field");
    sel._offer = (found, chosen) => {
      const items = [["", empty], ...found];
      if (chosen && !items.some(([v]) => v === chosen)) items.push([chosen, chosen]);
      sel._options(items.map(([v, n]) => Object.assign(this._el("option", null, n), { value: v })), chosen || "");
    };
    sel._offer(pairs, w);
    sel.addEventListener("change", () => mem(fd.key, sel.value, true));
    return sel;
  };
  if (fd.field_type === "secret") {
    el = Object.assign(this._el("input", "input"), { type: "password", autocomplete: "off",
      placeholder: fd.is_set ? T("•••••• stored – type to replace") : T("not set") });
    el.addEventListener("change", () => { if (el.value.trim()) mem(fd.key, el.value.trim(), true); });
  } else if (fd.field_type === "ha_ai") {
    // AIs already set up in Home Assistant (Google, OpenAI, Anthropic, Ollama … integrations): Fooodie never sees their keys
    const found = fd.classify || [];
    el = this._el("div", "ha-ai-box");
    el.append(selectionField(found, found.length ? T("– not used –") : T("– no AI set up in Home Assistant –")));
    if (found.length && !w) el.append(this._el("div", "small ha-ai-hint", T`Found in Home Assistant: ${found.map((x) => x[1]).join(", ")} – pick one to use it.`));
  } else if (fd.field_type === "providers") {
    el = this._providersList(fd, w || [], mem);
    z.classList.add("wide");
  } else if (fd.field_type === "todo") {
    el = this._el("div", "ha-ai-box");
    el.append(selectionField(fd.classify || [], (fd.classify || []).length ? T("– no shopping list –") : T("– no to-do list in Home Assistant yet –")));
    if (fd.key === "retailer_todo") {              // the shopping list itself is not offered: another was chosen
      const list = el.firstChild;
      el.classList.add("retailer-list");
      el._offer = (found) => list._offer(found, list.value);
    }
    if (fd.info_url) {
      const link = this._el("a", "small", T("Open Einkaufsliste in HACS ↗"));
      link.href = fd.info_url; link.target = "_blank"; link.rel = "noopener noreferrer";
      el.append(link);
    }
  } else if (fd.field_type === "storage_place") {
    el = selectionField(fd.classify || [], (fd.classify || []).length ? T("– keep everything here –") : T("– no network storage in Home Assistant yet –"));
  } else if (fd.field_type === "model") {
    if ((fd.classify || []).length) el = selectionField(fd.classify, T("– choose –"));
    else {
      el = Object.assign(this._el("input", "input"), { value: w || "", placeholder: T("e.g. gemma3:4b (list appears once Ollama is reachable)") });
      el.addEventListener("input", () => mem(fd.key, el.value.trim()));
    }
  } else if (fd.field_type === "phones") {
    const mapping = new Map((w || []).map((x) => { const [n, d] = String(x).split("="); return [(d || "").trim(), (n || "").trim()]; }));
    const devices = [...(fd.classify || [])];
    for (const d of mapping.keys()) if (d && !devices.some(([g]) => g === d)) devices.push([d, d]);
    const folks = (values && values.voters) || [];
    el = this._el("div", "phone-list");
    const write = () => mem(fd.key, [...mapping].filter(([d, n]) => d && n).map(([d, n]) => `${n}=${d}`), true);
    if (!devices.length) el.append(this._el("div", "small", T("No phones found – install the Home Assistant companion app on the phones.")));
    for (const [call_service, name] of devices) {
      const line = this._el("div", "phone-row");
      const sel = this._gselect("input");
      sel.setAttribute("aria-label", name);
      for (const [v, n] of [["", T("– nobody –")], ...folks.map((x) => [x, x])]) { const o = this._el("option", null, n); o.value = v; sel.append(o); }
      sel.value = mapping.get(call_service) || "";
      sel.addEventListener("change", () => { mapping.set(call_service, sel.value); write(); });
      line.append(this._el("span", null, "📱 " + name), sel);
      el.append(line);
    }
    z.classList.add("wide");
  } else if (fd.field_type === "speakers" || fd.field_type === "push_people") {
    // a list of choices, each with its own volume: ["media_player.kitchen=40", "Alex=80"]
    const chosen = new Map((w || []).map((x) => { const [n, v] = String(x).split("="); return [n.trim(), Number(v) || 50]; }));
    // the people who may plan as they are in the dialog right now (added a moment ago included)
    const items = fd.field_type === "push_people" ? ((values && values.voters) || []).map((n) => [n, n]) : [...(fd.classify || [])];
    for (const n of chosen.keys()) if (!items.some(([g]) => g === n)) items.push([n, n]);
    el = this._el("div", "phone-list");
    const write = () => mem(fd.key, [...chosen].map(([n, v]) => `${n}=${v}`), true);
    let lacking = false;
    if (!items.length) {
      el.append(this._el("div", "small", fd.field_type === "speakers" ? T("No speakers found in Home Assistant.") : T("Nobody may plan yet.")));
    }
    for (const [id, name] of items) {
      const line = this._el("div", "phone-row vol-row");   // name and switch in one line, the volume below
      const on = this._el("input"); on.type = "checkbox"; on.className = "switch"; on.checked = chosen.has(id);
      on.setAttribute("aria-label", name);
      const vol = this._el("input"); vol.type = "range"; vol.min = "1"; vol.max = "100"; vol.step = "1";
      vol.value = String(chosen.get(id) || 50); vol.hidden = !on.checked;      // the volume only for a chosen one
      vol.setAttribute("aria-label", T`Volume for ${name}`);
      const shown = this._el("span", "small", `${vol.value} %`);
      on.addEventListener("change", () => {
        if (on.checked) chosen.set(id, Number(vol.value)); else chosen.delete(id);
        vol.hidden = shown.hidden = !on.checked;
        if (noPhone && !on.checked) on.disabled = true;   // taken off without a phone: not chosen again until it has one
        write();
      });
      vol.addEventListener("input", () => { shown.textContent = `${vol.value} %`; });
      vol.addEventListener("change", () => { if (on.checked) { chosen.set(id, Number(vol.value)); write(); } });
      shown.hidden = !on.checked;
      // who has a phone: as the server knows it (also phones only in the app options) – once “Phones for reminders”
      // was changed in this dialog, as chosen there (what will apply from now on)
      const withPhone = this._settNotifyEdited && values && Array.isArray(values.notify)
        ? values.notify.map((x) => String(x).split("=")[0].trim()) : fd.phones || [];
      const noPhone = fd.field_type === "push_people" && !withPhone.includes(id);
      const away = (fd.away || []).includes(id);        // Home Assistant cannot play on it right now
      // no phone yet: greyed out, one note below the list says why (not the reason in every line)
      if (noPhone) { lacking = true; line.classList.add("off"); if (!on.checked) on.disabled = true; }
      line.append(this._el("span", null, (fd.field_type === "speakers" ? "🔊 " : "📱 ") + name
        + (away ? " " + T("(not reachable in Home Assistant right now)") : "")), on, vol, shown);
      el.append(line);
    }
    if (lacking) el.append(this._el("div", "small", T("Greyed out: no phone chosen for them under “Phones for reminders” yet.")));
    if (fd.field_type === "push_people") {
      el.append(this._el("div", "small", T("iPhone/iPad: allow critical alerts once – Settings → Notifications → Home Assistant → Critical Alerts.")));
    }
    z.classList.add("wide");
  } else if (fd.field_type === "bool") {
    el = this._el("input"); el.type = "checkbox"; el.checked = !!w; el.className = "switch";
    z.classList.add("inline");                      // a switch: in the label's line at the right edge (also on a phone)
    el.addEventListener("change", () => mem(fd.key, el.checked, true));
  } else if (fd.field_type === "number") {
    el = this._stepper(w, fd.limits ? fd.limits[0] : null, fd.limits ? fd.limits[1] : null, (n) => mem(fd.key, n), fd.text);
    z.classList.add("inline");
  } else if (fd.field_type === "clock") {
    el = this._clockField(w, (v) => mem(fd.key, v, true), fd.text);
  } else if (fd.field_type === "entity") {
    // an entity from Home Assistant by its friendly name (TV, script …); typing an entity id stays possible
    const items = fd.classify || [];
    const known = !w || items.some(([v]) => v === w);
    el = this._el("div", "entity-field");
    const sel = this._gselect("input select-field");
    sel.setAttribute("aria-label", fd.text);
    for (const [v, n, lab] of [["", T("– none –")], ...items.map(([v, n]) => [v, `${n} · ${v}`, n]), ["__other", T("Other entity (type in) …")]]) {
      const o = this._el("option", null, n); o.value = v; if (lab) o.dataset.label = lab; sel.append(o);
    }
    sel.value = known ? (w || "") : "__other";
    const free = Object.assign(this._el("input", "input"), { value: known ? "" : w, placeholder: `${(fd.domains || ["script"])[0]}.…` });
    free.setAttribute("aria-label", fd.text); free.hidden = known;
    sel.addEventListener("change", () => {
      free.hidden = sel.value !== "__other";
      if (sel.value === "__other") free.focus(); else mem(fd.key, sel.value, true);
    });
    free.addEventListener("input", () => mem(fd.key, free.value.trim()));
    el.append(sel, free);
    if (fd.key === "retailer_script") {          // no fitting script yet: Home Assistant's script editor (example in the README)
      const a = this._el("a", "small link", T("Create a script in Home Assistant ↗"));
      a.href = "/config/script/edit/new"; a.target = "_top";
      el.append(a);
    }
  } else if (fd.field_type === "choice" && fd.key === "language") {
    // many languages: a list instead of a segment that is cut off on narrow screens (0.9.2)
    el = this._gselect("input select-field");
    el.setAttribute("aria-label", fd.text);
    for (const a of fd.classify) { const o = this._el("option", null, a === "auto" ? (NAMES[a] || a) : `${NAMES[a] || fooodieLanguageName(a)}`); o.value = a; el.append(o); }
    el.value = w || "auto";
    el.addEventListener("change", async () => {
      const v = el.value;
      window.FOOODIE_LANGUAGE = v === "auto" ? undefined : v;
      this._mem("language", null);
      await this._run(() => this._api("settings", { values: { language: v } }), false);
      FOOODIE_LANGUAGE = fooodieLanguage(this._h); this._rz = null; this._rcache = {}; this._ts = 0;
      await this._load(); this._render(); this._show("settings", { category: "Language" });
    });
  } else if (fd.field_type === "choice") {
    el = this._segment(fd.classify.map((a) => [a, fd.key === "home_network_write" && a === "all" ? T("All") : fd.key === "ai_images" && a === "auto" ? T("Automatic") : NAMES[a] || a]), w,
      fd.key === "language" ? async (v) => {        // applies at once, no reload needed
        window.FOOODIE_LANGUAGE = v === "auto" ? undefined : v;
        this._mem("language", null);
        await this._run(() => this._api("settings", { values: { language: v } }), false);
        FOOODIE_LANGUAGE = fooodieLanguage(this._h); this._rz = null; this._rcache = {}; this._ts = 0;
        await this._load(); this._render(); this._show("settings", { category: "Language" });
      } : (v) => mem(fd.key, v, true));
    // too long for the control column (it was cut off and scrolled sideways): below the text, at full width
    if (el.textContent.length > 30 || el.children.length > 4) z.classList.add("wide");
  } else if (fd.field_type === "days") {
    el = this._el("div", "row"); const chosen = new Set(w || []);
    for (const t of DAYS) {
      const b = this._button(T(t), () => { chosen.has(t) ? chosen.delete(t) : chosen.add(t); b.classList.toggle("on"); mem(fd.key, DAYS.filter((x) => chosen.has(x)), true); }, "seg" + (chosen.has(t) ? " on" : ""));
      b.type = "button"; el.append(b);
    }
  } else if (fd.field_type === "people") {
    // people from Home Assistant as chips (names not in HA stay and can be removed)
    const wt = new Set(w || []);
    const names = [...new Set([...(fd.classify || []), ...(w || [])])];
    el = this._el("div", "person-choice");
    for (const n of names) {
      const b = this._button((wt.has(n) ? "✓ " : "") + n, () => {
        wt.has(n) ? wt.delete(n) : wt.add(n);
        b.classList.toggle("on", wt.has(n)); b.textContent = (wt.has(n) ? "✓ " : "") + n;
        mem(fd.key, names.filter((x) => wt.has(x)), true);
      }, "seg" + (wt.has(n) ? " on" : ""));
      b.type = "button"; el.append(b);
    }
    if (!names.length) el.append(this._el("span", "small", T("No people found in Home Assistant.")));
  } else if (fd.field_type === "retailers") {
    // shopping at retailers: on/off per retailer that is ready; one that is missing shows why (Picnic: a link to
    // Home Assistant's own “add integration”), the others are greyed out
    const on = new Set(w || []);
    // the state changes once a list or script is chosen below: _settSaver asks this field to redraw from the server
    const draw = (retailers) => {
      el.replaceChildren();
      const WHY = { missing: T("integration not installed"), signed_out: T("installed, but not signed in"),
        not_set: T("choose the list or script below"), unreachable: T("Home Assistant not reachable"),
        starting: T("not running right now – Home Assistant tries again"), disabled: T("switched off in Home Assistant") };
      for (const r of retailers || []) {
        if (r.state === "region") continue;
        if (r.state === "missing" && r.install && !on.has(r.id)) {   // only while not installed: signed out or starting is fixed in Home Assistant
          const a = this._el("a", "seg install", `${r.name} – ${T("install ↗")}`);
          a.href = r.install; a.target = "_top"; a.title = WHY.missing;
          el.append(a); continue;
        }
        const b = this._button((on.has(r.id) ? "✓ " : "") + r.name, () => {
          on.has(r.id) ? on.delete(r.id) : on.add(r.id);
          b.classList.toggle("on", on.has(r.id)); b.textContent = (on.has(r.id) ? "✓ " : "") + r.name;
          mem(fd.key, (fd.retailers || []).map((x) => x.id).filter((x) => on.has(x)), true);
        }, "seg" + (on.has(r.id) ? " on" : ""));
        b.type = "button";
        if (r.state !== "ok") {                  // a list or script still to choose below looks usable, it is: no grey
          b.title = WHY[r.state] || "";
          if (r.state !== "not_set") { b.classList.add("off"); if (!on.has(r.id)) b.disabled = true; }
        }
        el.append(b);
      }
      const note = this._el("div", "small", T("Fooodie only puts things into the cart – ordering and paying stay with you, in the retailer's app."));
      note.addEventListener("click", (e) => e.preventDefault());       // the row is a label: a click here must not toggle a retailer
      el.append(note);
    };
    el = this._el("div", "person-choice retailer-choice");
    let asked = 0;
    el._refresh = async () => {
      const mine = ++asked;                      // two saves in a row: only the answer to the last one counts
      const f = await this._api("settings").catch(() => null);
      const fresh = f && (f.fields || []).find((x) => x.key === "retailers");
      if (fresh && mine === asked) { fd.retailers = fresh.retailers; draw(fresh.retailers); }
    };
    draw(fd.retailers);
    z.classList.add("wide");
  } else if (fd.field_type === "list") {
    el = this._el("textarea", "input sett-list"); el.value = (w || []).join("\n"); el.rows = Math.max(2, (w || []).length + 1);
    el.placeholder = T("one line per entry");
    el.addEventListener("input", () => mem(fd.key, el.value.split("\n").map((x) => x.trim()).filter(Boolean)));
  } else {
    el = Object.assign(this._el("input", "input"), { value: w || "" });
    el.addEventListener("input", () => mem(fd.key, el.value.trim()));
  }
  z.append(el);
  return z;
};

// another shopping list was chosen: which lists are offered for retailers now – also when that field is not shown or is
// drawn anew before the answer is there
AppleFooodieCard.prototype._newDestinations = async function (dialog, fields) {
  const fd = fields.find((x) => x.key === "retailer_todo");
  if (!fd) return;
  const mine = fd.asked = (fd.asked || 0) + 1;     // two saves in a row: only the answer to the last one counts
  const form = await this._api("settings").catch(() => null);
  const now = mine === fd.asked && form && (form.fields || []).find((x) => x.key === fd.key);
  if (!now) return;
  fd.classify = now.classify || [];
  dialog.querySelectorAll(".retailer-list").forEach((el) => el._offer(fd.classify));
};

// The stored settings for a dialog that opens. A change made in a dialog closed since may still be on its way: read
// before it is stored, this one would show the old state. After ten seconds without an answer it opens anyway
AppleFooodieCard.prototype._settRead = async function () {
  if (this._settSaves) {
    let clock;
    const enough = new Promise((ok) => { clock = setTimeout(ok, 10000); });
    await Promise.race([this._settSaves.now().catch(() => false), enough]);
    clearTimeout(clock);
  }
  return this._api("settings");
};

// Saves at once (text fields after a short pause) – no “Save” button to forget
// onRefused: a save that did not go through – the dialog shows what the server holds again (what you see is what applies);
// it gets what was not saved, without what was changed again meanwhile, and what did go through before
AppleFooodieCard.prototype._settSaver = function (values, status, onRefused) {
  const pending = {}, through = {};              // through: what the last successful save of each setting sent
  const sent = {};                               // sent: what the last save of each setting sent, answered or not
  let clock = null, loud = false;
  let running = Promise.resolve(true), stale = false;   // stale: a save failed and the stored values could not be read back
  const send = () => (running = running.then(() => sendNow(), () => sendNow()));   // one after the other: now() waits for all
  const sendNow = async () => {
    clearTimeout(clock); clock = null;
    const fresh = { ...pending }; for (const k of Object.keys(pending)) delete pending[k];
    if (!Object.keys(fresh).length) {
      if (stale && onRefused) {                          // read back what is stored now (the network may be back)
        try {
          for (const [k, v] of Object.entries((await this._api("settings")).values || {})) if (!(k in pending)) values[k] = v;   // newer edits stay
          stale = false; onRefused();
        } catch (x) { /* still away */ }
      }
      return !stale;
    }
    // a message only for a tap (switch, choice) – not at every pause while typing; the line below shows each save
    const shout = loud; loud = false;
    const mine = status ? (status._seq = (status._seq || 0) + 1) : 0;   // on the line itself: one per dialog, every saver
    if (status) status.textContent = T("Saving …");
    Object.assign(sent, fresh);
    const r = await this._run(() => this._api("settings", { values: fresh }), false);
    if (!r && status && status._seq === mine) status.textContent = "";              // the error is shown as a message
    const wasStale = stale;
    if (r && r.allergies_unlisted && this._unlisted) this._unlisted(r.allergies_unlisted);   // the people changed
    if (r) {
      Object.assign(through, fresh);
      stale = false;                                      // the answer holds every stored value
      // changed again while this save was on its way: the newer value stays (it is saved next)
      for (const [k, v] of Object.entries(r.values || {})) if (!(k in pending)) values[k] = v; if (status && status._seq === mine) status.textContent = r.saved ? T("✓ Saved – applies immediately") : T("✓ Applied (not saved permanently)"); }
    if (r && wasStale && onRefused) onRefused();          // shown before was perhaps not what is stored (an earlier save failed): drawn again
    if (r && ["ai_providers", "ai_ha", "ai_images"].some((k) => k in fresh)) { this._ts = 0; this._load(); }   // AI buttons show at once
    if (r && ("retailer_todo" in fresh || "retailer_script" in fresh)) {   // a retailer may be ready now
      this.shadowRoot.querySelectorAll(".retailer-choice").forEach((e) => e._refresh && e._refresh());
    }
    if (r && "shopping_list" in fresh && mem.listChanged) mem.listChanged();
    if (r && r.voice_assistant && r.voice_assistant.message) this._message(r.voice_assistant.message);
    else if (r && shout && (!status || status._seq === mine)) this._message(r.saved ? T("✓ Saved – applies immediately") : T("✓ Applied (not saved permanently)"));   // the line below is often out of view
    if (r && status) setTimeout(() => { if (status._seq === mine) status.textContent = ""; }, 4000);   // only this save's line, not a newer one
    if (!r && onRefused) {                               // refused (the message says why) or offline: show what applies
      try {
        for (const [k, v] of Object.entries((await this._api("settings")).values || {})) if (!(k in pending)) values[k] = v;   // newer edits stay
        stale = false;
      } catch (x) { stale = true; }                       // offline: the dialog may show what is not stored – “Try” waits
      onRefused(Object.fromEntries(Object.entries(fresh).filter(([k]) => !(k in pending))), through);
    }
    return !!r;
  };
  const mem = (k, v, instant) => { pending[k] = v; loud = loud || !!instant; clearTimeout(clock); clock = setTimeout(send, instant ? 50 : 900); };
  mem.sent = sent; mem.through = through;
  this._settSaves = mem;                                 // the next dialog waits for these saves (_settRead)
  // everything shown is stored: also edits made while this flush ran (a readback redraws, a tap comes in)
  mem.now = async () => {
    let ok = await send();
    for (let i = 0; i < 3 && Object.keys(pending).length; i++) ok = await send();
    return ok && !Object.keys(pending).length;
  };
  return mem;
};

// the settings file cannot be read: nothing can be changed until the last good state is back
AppleFooodieCard.prototype._damagedSettings = function (f) {
  const back = this._button(T("Bring back the last good state"), async () => {
    if (!await this._run(() => this._api("settings/restore", {}), false)) return;
    if (f.isConnected) this._to();                 // not a dialog opened meanwhile
    this._ts = 0; this._load(); this._message(T("The settings are back."));
  }, "button blue");
  f.append(this._el("div", "warning", T(FOOODIE_DAMAGED)),
    this._el("div", "small", T("The damaged file is kept beside it, unchanged, with any keys in it.")), back);
};

// locked: what this person can do about it (only a Home Assistant administrator can)
AppleFooodieCard.prototype._wayOut = async function () {
  try { return (await this._api("settings/anew")).next; } catch (e) { return null; }
};

// neither the settings file nor its copy can be read: an administrator starts with empty settings
AppleFooodieCard.prototype._f_anew = async function () {
  const f = this._window(T("Set up the settings anew?"));
  const go = this._button(T("Yes, set up anew"), async () => {
    if (!await this._run(() => this._api("settings/anew", {}), false)) return;
    this._ts = 0; this._load();
    if (f.isConnected) this._show("setup");        // closed meanwhile: the card offers it
  }, "button red");
  f.append(this._el("p", null,
    T("If you have a backup of Home Assistant, restore that instead: all settings are in it.")),
    this._el("p", null, T("All settings start empty: people and rights, AI keys, shopping list, reminders. "
      + "Recipes, plan and allergies stay. Fooodie opens again as soon as people are entered.")),
    this._el("div", "small", T("The damaged file is kept beside it, unchanged, with any keys in it.")),
    this._el("div", "row bottom"));
  f.lastChild.append(this._button(T("Cancel"), () => this._to(), "button"), go);
};

AppleFooodieCard.prototype._f_settings = async function (o = {}) {
  const f = this._window(T("Settings"));
  this._settNotifyEdited = false;                // phones changed in this dialog (see the push list)
  this._actDraft = null;                         // an unsaved activity change belongs to this opening of the dialog only
  this._sidesDraft = null;
  this._settOpening = (this._settOpening || 0) + 1;   // (a save of an earlier opening that answers late leaves it alone)
  f.classList.add("sett-window"); (f.closest(".dialog") || f).classList.add("wide-dialog", "sett-dialog");
  let e;
  try { e = await this._settRead(); } catch (x) {
    f.append(this._el("div", "none-yet", String(x.message || x)));
    return;
  }
  if (!f.isConnected) return;                    // closed or replaced while it loaded: it draws and saves nothing
  if (e.damaged) { this._damagedSettings(f); return; }
  if (this._status && this._status.variant === "integration") {
    const box = this._el("details", "small hint sett-variant");
    box.append(this._el("summary", null, T("Fooodie runs as a Home Assistant integration – what only the app has")),
      this._el("div", null, T("A few things only the Fooodie app can do: open recipe sites that build their recipe only in the browser (use the bookmarklet or paste the text instead), recognise the text in photos itself (here the AI has to read the photo), and keep pictures on a network drive.")));
    f.before(box);
  }
  const kats = [...(e.categories || []), ["Tools", T("Tools")]];
  // six tabs (0.9.3.4) – a category the server adds later goes to “System”
  const GROUPS = [["family", "👪", T("Family"), ["People", "Voting"]], ["planning", "🗓", T("Planning"), ["Planning", "Import"]],
    ["reminders", "🔔", T("Reminders & timers"), ["Reminders"]], ["shopping", "🛒", T("Shopping"), ["Shopping"]],
    ["ai", "✨", T("AI"), ["AI"]], ["system", "⚙️", T("System"), ["Language", "Storage & security", "Tools"]]];
  const known = new Set(GROUPS.flatMap((g) => g[3]));
  for (const [k] of kats) if (!known.has(k)) GROUPS.find((x) => x[0] === "system")[3].push(k);
  const groupOf = (k) => (GROUPS.find((g) => g[0] === k || g[3].includes(k)) || GROUPS[0])[0];
  const nav = this._el("div", "sett-nav");
  const content = this._el("div", "sett-content");
  const status = this._el("div", "small sett-status");
  nav.setAttribute("role", "tablist");
  f.before(nav); f.append(content);           // the tab bar stays above the scrolling content
  let mem = null;
  let trying = false;                           // an announcement being tried: also for a Try button drawn again meanwhile
  // a switch that has details (fields that “require” it): show or hide them at once when it changes
  // requires: "switch" (on, or a list that is not empty) or "key=value" (that setting has this value)
  const reqKey = (r) => String(r).split("=")[0];
  const shown = (r) => {
    if (!r) return true;
    const [k, want] = String(r).split("="), x = e.values[k];
    return want !== undefined ? String(x) === want : Array.isArray(x) ? x.length > 0 : !!x;
  };
  const switches = new Set(e.fields.map((fd) => fd.requires).filter(Boolean).map(reqKey));
  const advanced = () => this._remembered("sett_advanced", false);
  const renderCat = (k, content) => {
    const fields = e.fields.filter((fd) => fd.category === k)
      .filter((fd) => shown(fd.requires) && (!fd.advanced || advanced()));
    if (fields.length) {
      const box = this._el("div", "sett-group");
      // what the details of a switch show: drawn again only when that changes (typing in a free field: not per keystroke)
      const opens = (key) => e.fields.filter((fd) => fd.requires && reqKey(fd.requires) === key).map((fd) => shown(fd.requires)).join();
      const save = (key, v, instant) => {
        const before = switches.has(key) ? opens(key) : null;
        mem(key, v, instant); e.values[key] = v;
        // a switch whose details appear or go, or a phone given to someone (the push list below greys out who has none)
        if (key === "notify") this._settNotifyEdited = true;
        if ((switches.has(key) && opens(key) !== before) || key === "notify") setTimeout(() => render_view(this._settCat), 0);
      };
      save.through = mem.through;
      save.sent = mem.sent;                       // the provider list asks which keys a save has already taken along
      for (const fd of fields) box.append(this._settField(fd, e.values[fd.key], e.values, save));
      content.append(box);
    }
    if (k === "Reminders" && e.values.timer_announce) {
      const res = this._el("div", "small try-announce");
      // the line of the dialog as drawn now: a save (failed, or one after a failure) draws the dialog again meanwhile
      const line = () => f.querySelector(".try-announce") || res;
      const go = this._button(T("🔊 Try the timer announcement"), async () => {
        if (trying) return;
        trying = true;
        try {
          if (!(await mem.now())) { line().textContent = T("The last change is not saved yet – not tried."); return; }   // not with old settings
          const r = await this._run(() => this._api("timers/announce", {}), false);
          line().textContent = !r ? "" : T`Announced on: ${r.announced.join(", ") || "–"}`
            + ((r.unreachable || []).length ? " · " + T`not reachable now: ${r.unreachable.join(", ")}` : "")
            + ((r.not_through || []).length ? " · " + T`did not get through: ${r.not_through.join(", ")}` : "");
        } finally {
          trying = false;
          const drawn = f.querySelector(".try-go");   // the button as drawn now
          if (drawn) this._buttonBusy(drawn, false);
        }
      }, "button try-go");
      this._buttonBusy(go, trying);                     // drawn again while one is being tried
      content.append(go, res);
    }
    if (k === "People") content.append(this._el("div", "small editor-help", T("Names as shown in Home Assistant. Only Home Assistant administrators can open these settings.")));
    if (k === "People") content.append(this._unlistedHint(e));
    if (k === "Planning") {
      const activities = this._el("div"), sides = this._el("div"); content.append(activities, sides);
      this._activitiesConfigure(activities); this._sidesConfigure(sides);
    }
    if (k === "Reminders") {
      const preview = this._el("div", "small");
      content.append(this._button(T("View reminders"), async () => {
        const r = await this._run(() => this._api("reminders/test", {}), false);
        if (!r) return;
        const pending = Object.entries(r.pending).map(([n, x]) => `${this._before(n)}: ${x}`).join(", ") || T("nobody");
        const onEl = r.shopping.map((x) => `${x.title}: ${x.kind === "pending" ? T("open – ") + x.ingredients.join(", ") : T("not on the list")}`).join(" · ") || T("everything there");
        preview.textContent = T`Vote open: ${pending} · Thaw tomorrow: ${r.thaw ? r.thaw.title + " (" + r.thaw.ingredients.join(", ") + ")" : T("nothing")} · Shopping (checked: ${r.days.join(", ")}): ${onEl}`;
      }, "button"), preview);
    }
    if (k === "Import") { this._bookmarkBox(content, true); if (advanced()) this._mealieBox(content); }   // Mealie: rarely needed
    if (k === "AI") {
      const res = this._el("div", "small try-ai"), line = () => f.querySelector(".try-ai") || res;    // (a save draws the dialog again)
      content.append(this._button(T("Test the AI"), async () => {
        await mem.now(); line().textContent = T("Asking the AI …");
        const r = await this._run(() => this._api("ai/test", {}), false);
        line().textContent = r && r.ok ? T`✓ The AI answers (${r.source}).` : T`✗ No answer: ${(r && r.error) || T("no AI set up")}`;
      }, "button"), res);
    }
    if (k === "Language") this._languageConfigure(content);
    if (k === "Storage & security") {
      const sp = this._el("div", "small", T("Loading …")); content.append(sp);   // filled when the numbers arrive (the area is called “Storage & security” already)
      this._api("db").then((x) => {
        const nas = x.nas ? T`Offload storage: ${x.nas_folder}` + ` (${({ never: T("never use"), if_full: T`when less than ${x.from_mb} MB is free`, always: T("Always") })[x.mode] || x.mode}${x.nas_active ? T(", currently active") : ""})`
          : x.nas_folder ? T`Offload storage: ${x.nas_folder} – set, but not reachable right now` : T("Offload storage: not set up");
        sp.textContent = T`Free on the VM: ${(x.free_mb / 1024).toFixed(1)} GB · database ${x.db_mb} MB · images on the VM ${x.images_vm_mb} MB`
          + (x.images_nas_mb ? T`, offloaded ${x.images_nas_mb} MB` : "") + ` · ${nas}` + (x.last_backup ? T` · last backup: ${x.last_backup}` : "");
      }).catch(() => { sp.textContent = T("Storage status not available."); });
    }
    if (k === "Tools") {
      const wz = this._el("div", "row");
      wz.append(this._button(T("🏷 Manage filters"), () => this._show("filter"), "button"), this._button(T("🔁 Find duplicate recipes"), () => this._show("duplicates"), "button"),
        this._button(T("🔑 API keys"), () => this._show("key"), "button"), this._button(T("🧭 Run the setup again"), () => this._show("setup"), "button"),
        this._button(T("📰 What's new"), () => { this._news = null; this._show("news"); }, "button"));
      content.append(wz);
    }
  };
  const render_view = (g) => {
    if (mem) mem.now();                         // still typing? save before switching
    const again = g === this._settCat && content.isConnected;   // the same tab drawn again (a switch): stay where you were
    const scroll = again ? f.scrollTop : 0;
    // the keyboard stays on the control it was on (its name), not lost with the old drawing
    const was = again && this.shadowRoot.activeElement && content.contains(this.shadowRoot.activeElement) ? this.shadowRoot.activeElement : null;
    const FOCUSABLE = "button, input, select, textarea";
    const wasRow = was && was.closest(".sett-row[data-key]");   // a setting: its key and which of its controls
    const wasKey = wasRow && wasRow.dataset.key, wasAt = wasRow ? [...wasRow.querySelectorAll(FOCUSABLE)].indexOf(was) : -1;
    const wasMark = was && !wasRow && was.dataset.focus;   // a button whose text changes (“More settings”): by its mark
    const wasName = was && !wasRow && !wasMark && (was.getAttribute("aria-label") || was.textContent);   // anything else: by its name
    const act = this.shadowRoot.activeElement;
    const fromList = !again && !!act && content.contains(act);   // opened from the list of areas (a phone): the keyboard goes to “‹ All settings”
    this._settCat = g;
    nav.querySelectorAll("button").forEach((b) => { b.classList.toggle("on", b.dataset.k === g); b.setAttribute("aria-selected", String(b.dataset.k === g)); });
    const on = nav.querySelector("button.on"); if (on) on.scrollIntoView({ block: "nearest", inline: "nearest" });
    f.scrollTop = 0;
    content.replaceChildren();
    status.textContent = "";
    // a save that did not go through: drawn again where you are (the list of areas on a phone, too)
    // (the phones read back are what is stored: an earlier change saved in this dialog stays what applies)
    mem = mem || this._settSaver(e.values, status, (lost, through) => {
      this._providersLost(e.fields, lost, through);
      return this._settCat ? render_view(this._settCat) : render_list();
    });   // one save queue for the whole dialog: saves never overtake
    mem.listChanged = () => this._newDestinations(f, e.fields);
    if (narrow) {                                 // a phone: no tab bar – back to the list of areas, the area's name as heading
      const head = this._el("div", "sett-back-row");
      const back = this._button(T("‹ All settings"), () => render_list(g), "button small sett-back"); back.type = "button";
      const gr = GROUPS.find((x) => x[0] === g) || GROUPS[0];
      head.append(back, this._el("h3", "sett-area-head", `${gr[1]} ${gr[2]}`));
      content.append(head);
    }
    const group = GROUPS.find((x) => x[0] === g) || GROUPS[0];
    const parts = group[3].filter((k) => kats.some(([x]) => x === k));
    for (const k of parts) {
      const name = (kats.find(([x]) => x === k) || [])[1];
      const part = this._el("section", "sett-part");
      // a tab with one part: its name is the tab's already (emojis only on the tabs)
      if (parts.length > 1) part.append(this._el("h3", "sett-part-head", name));
      renderCat(k, part);
      if (part.children.length > (parts.length > 1 ? 1 : 0)) content.append(part);
    }
    // rarely needed settings (home network, network storage, printer, TV, fine rules, Mealie): at the end of the tab,
    // one line with how many there are – remembered on this device
    const rare = e.fields.filter((fd) => fd.advanced && group[3].includes(fd.category) && shown(fd.requires)).length
      + (group[3].includes("Import") ? 1 : 0);                                // Mealie
    if (rare) {
      const more = this._button(advanced() ? T("Fewer settings") : T`More settings (${rare})`, () => {
        this._mem("sett_advanced", !advanced()); render_view(this._settCat);
      }, "button sett-more-toggle");
      more.type = "button"; more.setAttribute("aria-expanded", String(advanced())); more.dataset.focus = "more";
      content.append(more);
    }
    content.append(status);
    f.scrollTop = scroll;
    const row = wasKey && [...content.querySelectorAll(".sett-row[data-key]")].find((x) => x.dataset.key === wasKey);
    const back = row ? [...row.querySelectorAll(FOCUSABLE)][Math.max(0, wasAt)]
      : wasMark ? [...content.querySelectorAll("[data-focus]")].find((x) => x.dataset.focus === wasMark)
      : wasName && [...content.querySelectorAll(FOCUSABLE)].find((x) => (x.getAttribute("aria-label") || x.textContent) === wasName);
    const to = back || (fromList && content.querySelector(".sett-back"));
    if (to) to.focus({ preventScroll: true });
    if (to && to.type === "password") to.setSelectionRange(to.value.length, to.value.length);   // half a key: typing goes on at its end
  };
  const areas = GROUPS.filter(([, , , members]) => members.some((k) => kats.some(([x]) => x === k)));
  for (const [g, icon, name] of areas) {
    const b = this._button(`${icon} ${name}`, () => render_view(g), "sett-cat"); b.dataset.k = g; b.type = "button"; b.setAttribute("role", "tab");
    nav.append(b);
  }
  // a phone: six tabs do not fit side by side – first the list of areas (as the phone's own settings), one tap opens one
  const render_list = (from) => {
    if (mem) mem.now();
    const keys = this.shadowRoot.activeElement && content.contains(this.shadowRoot.activeElement);   // the keyboard was in there
    this._settCat = null; f.scrollTop = 0;
    content.replaceChildren();
    const list = this._el("div", "sett-group sett-areas");
    let open = null;
    for (const [g, icon, name] of areas) {
      const b = this._button("", () => render_view(g), "sett-area"); b.type = "button";
      b.append(this._el("span", "sett-area-icon", icon), this._el("span", "sett-area-name", name), this._el("span", "sett-area-go", "›"));
      b.lastChild.setAttribute("aria-hidden", "true");
      list.append(b);
      if (g === from) open = b;
    }
    content.append(list);
    if (keys && open) open.focus({ preventScroll: true });   // the keyboard back on the area that was open
  };
  const narrow = window.matchMedia && window.matchMedia("(max-width: 640px)").matches;
  nav.hidden = narrow;
  if (narrow && !o.category) render_list();
  else render_view(groupOf(o.category || this._settCat || "People"));
};

// ---------- AI providers: list with kind, address, model, key; order = order asked
// a refused save (lost: its values): handed to the field, the list drawn next keeps the keys typed for it – not those
// that were saved before (through) and only went along again: they are stored
AppleFooodieCard.prototype._providersLost = function (fields, lost, through) {
  for (const fd of fields) if (fd.field_type === "providers" && lost && lost[fd.key]) {
    const saved = (through && through[fd.key]) || [];
    fd.refused = lost[fd.key].map((a) => (saved.some((x) => x.id === a.id && x.kind === a.kind && x.url === a.url && x.key === a.key) ? { ...a, key: "" } : a));
  }
};
AppleFooodieCard.prototype._providersList = function (fd, start, mem) {
  const kinds = fd.kinds || {};
  const pick = (a) => ({ id: a.id, kind: a.kind, url: a.url || "", model: a.model || "", key: a.key || "", is_set: !!a.is_set });
  const origin = (u) => { try { return new URL(u).origin; } catch (x) { return ""; } };
  // drawn again before a save was answered, start is what this list sent: its key stays (Gemini 1.1).
  // sent: the last complete state – it stays stored while the provider is being changed
  const items = start.map((a) => { const x = pick({ ...a, is_set: a.is_set || !!a.key }); return { ...x, sent: x }; });
  // key and “stored” mark from an earlier state, but only of the same service – a key never goes to another one
  const keyFrom = (a, old) => {
    const same = old && old.kind === a.kind && origin(old.url) === origin(a.url);
    a.key = same ? old.key : ""; a.is_set = !!same && old.is_set;
  };
  const box = this._el("div", "provider-list");
  // only complete providers are saved (no error messages while still typing); new ones get their id at once
  const done = (a) => { const x = kinds[a.kind] || []; return (!x[1] || /^https?:\/\//.test(a.url || "")) && (!x[2] || a.key || a.is_set) && (a.kind !== "compatible" || a.model); };
  // what is typed for a provider that is not complete yet, or in a field not left yet (live), is not saved: it lives with
  // the field of this opened dialog (nowhere else) and is there again when the settings are drawn anew
  // a save that was refused (or never arrived): the stored values are shown again, but a typed key stays, marked as not
  // saved, with the service and address it was typed for – sent again with the next change of the list
  const kept = new Map((fd.unfinished || []).map(([i, a]) => [a.id, [i, a]]));
  (fd.refused || []).forEach((a, i) => {
    const mine = kept.get(a.id);
    if (a.key && !(mine && !done(mine[1]))) kept.set(a.id, [i, { ...a, live: mine && mine[1].live, refused: true }]);
  });
  delete fd.refused;
  for (const [i, a] of [...kept.values()].sort((x, y) => x[0] - y[0])) {
    const at = items.findIndex((x) => x.id === a.id), old = at < 0 ? undefined : items[at].sent;
    const same = old && old.kind === a.kind && origin(old.url) === origin(a.url);
    if (at < 0) items.splice(i, 0, { ...a, sent: undefined, is_set: !!a.key });
    else if (!done(a) || a.refused) items[at] = { ...a, sent: old, is_set: !!a.key || (!!same && old.is_set) };
    else if (same) items[at].live = a.live;          // stored otherwise meanwhile: what was being typed does not go there
  }
  const typing = (a, name) => !!a.live && a.live[name] !== undefined;
  const keep = () => { fd.unfinished = items.map((a, i) => [i, { ...a }]).filter(([, a]) => !done(a) || a.refused || (a.live && Object.keys(a.live).length)); };
  // (what is sent now is newer than what was refused: a field taken away in the middle of a key sends once more)
  const send = () => { delete fd.refused; items.forEach((a) => { a.refused = false; }); keep(); mem(fd.key, items.map((a) => { if (done(a)) a.sent = pick(a); return a.sent; }).filter(Boolean)); };
  // did a save take a key of this provider to the server it points to? (sent: on its way or there, through: there)
  const took = (which, a, key) => ((mem[which] && mem[which][fd.key]) || [])
    .some((x) => x.id === a.id && x.kind === a.kind && (key ? x.key === key : x.key) && origin(x.url) === origin(a.url));
  // a key the server holds is not kept here: the field says “stored” instead of dots one would type on to
  const settle = (a) => {
    if (!a.key || a.refused || typing(a, "key") || !done(a) || !took("through", a, a.key) || !took("sent", a, a.key)) return;   // (sent: a newer save may be on its way)
    a.key = ""; a.is_set = true; a.keyAt = "";
    if (a.sent) a.sent = { ...a.sent, key: "", is_set: true };
  };
  const draw = () => {
    items.forEach(settle);
    keep();
    box.replaceChildren();
    items.forEach((a, i) => {
      const [name, withUrl, withKey, modelStd, urlStd] = kinds[a.kind] || [a.kind, false, false, "", ""];
      const k = this._el("div", "provider");
      const header = this._el("div", "provider-head");
      const kind = this._gselect("input");
      kind.setAttribute("aria-label", T("AI provider"));
      for (const [w, x] of Object.entries(kinds)) { const o = this._el("option", null, T(x[0])); o.value = w; kind.append(o); }
      kind.value = a.kind;
      // another kind has its own key; back to the one still stored (a slip): everything as it was
      kind.addEventListener("change", () => {
        Object.assign(a, a.sent && a.sent.kind === kind.value ? a.sent : { kind: kind.value, model: "", url: "", key: "", is_set: false }, { keyAt: "", live: undefined, refused: false });
        send(); draw();
      });
      const up = this._button("↑", () => { [items[i - 1], items[i]] = [items[i], items[i - 1]]; send(); draw(); }, "button small"); up.disabled = i === 0; up.title = T("Ask earlier");
      const down = this._button("↓", () => { [items[i + 1], items[i]] = [items[i], items[i + 1]]; send(); draw(); }, "button small"); down.disabled = i === items.length - 1; down.title = T("Ask later");
      const away = this._button("✕", () => { items.splice(i, 1); send(); draw(); }, "button small"); away.title = T("Remove provider");
      for (const b of [up, down, away]) b.type = "button";
      header.append(this._el("span", "provider-no", String(i + 1)), kind, up, down, away);
      k.append(header);
      const fields = this._el("div", "provider-fields");
      let keyTake = null;
      // a value counts when its field is left; until then each letter is only remembered for a new drawing
      const entry = (el, name, commit) => {
        const take = () => {
          if (typing(a, name)) { a.live = { ...a.live }; delete a.live[name]; }
          commit();
          hint();
          if (keyTake && typing(a, "key")) keyTake();       // a key shown again after a new drawing counts with the next change
        };
        el.addEventListener("input", () => { a.live = { ...a.live, [name]: el.value }; keep(); });
        el.addEventListener("change", take);
        if (typing(a, name)) {
          el.value = a.live[name];
          // no “change” comes when nothing more is typed; a field left because it is drawn anew does not count
          el.addEventListener("blur", () => setTimeout(() => { if (el.isConnected && typing(a, name)) take(); }, 0));
        }
        return take;
      };
      const s2 = withKey || a.kind === "compatible" ? Object.assign(this._el("input", "input"), { type: "password", autocomplete: "off" }) : null;
      // typedHere: the key was typed in this drawing; one only shown again belongs to the address it was typed for
      let typedHere = false;
      const hint = () => {
        if (!s2) return;
        const open = a.key && !done(a) ? T("•••••• typed, not saved yet – fill in the rest") : a.refused ? T("•••••• typed, not saved yet") : "";
        s2.placeholder = open || (a.is_set ? T("•••••• stored – type to replace") : (withKey ? T("API key") : T("API key (if needed)")));
        s2.title = open;                             // the field shows dots then, not its placeholder
      };
      hint();
      // a typed key is there again (as dots), not an empty field: drawn anew in the middle of a key, typing goes on with it –
      // Chrome says “change” for a field it takes away, so half a key counts as typed. A saved one comes back without its key
      if (s2) s2.value = a.key || "";
      if (withUrl) {
        const u = Object.assign(this._el("input", "input"), { value: a.url || "", placeholder: T("Address, e.g. ") + urlStd });
        entry(u, "url", () => {
          // keyAt: where a typed key belongs, also while the address is empty or half typed
          const before = origin(a.url) || a.keyAt; a.url = u.value.trim();
          // another server: the key of the old one does not go there – one typed in the field right here does, unless a save
          // has taken it to the old one meanwhile (CodeRabbit on #220), or will: with the model missing the state before stays the
          // one that is saved, with this key for its own address
          const goes = !!origin(a.url) && !done(a) && !!a.sent && a.sent.key === a.key && origin(a.sent.url) !== origin(a.url);
          const stored = goes || ((mem.sent && mem.sent[fd.key]) || []).some((x) => x.id === a.id && x.kind === a.kind && x.key === a.key && origin(x.url) === before);
          if (before && before !== origin(a.url) && (!typedHere || stored)) {
            if (typing(a, "key")) { a.live = { ...a.live }; delete a.live.key; }
            typedHere = false; keyFrom(a, a.sent); a.keyAt = ""; if (s2) s2.value = a.key; hint();
          }
          else if (a.key) a.keyAt = origin(a.url) || a.keyAt;
          else if (!typing(a, "key")) { keyFrom(a, a.sent); if (s2) s2.value = a.key; hint(); }       // back at the address of the stored one: it counts again
          send(); if (a.kind === "ollama") modelsLoad();
        });
        fields.append(u);
      }
      const m = Object.assign(this._el("input", "input"), { value: a.model || "", placeholder: modelStd ? T("Model, e.g. ") + modelStd : T("Model name") });
      m.setAttribute("list", "fooodie-models-" + i);
      const dl = this._el("datalist"); dl.id = "fooodie-models-" + i;
      entry(m, "model", () => { a.model = m.value.trim(); send(); });
      fields.append(m, dl);
      const modelsLoad = async () => {
        if (a.kind !== "ollama" || !/^https?:\/\//.test(a.url || "")) return;
        try { const r = await this._api(`ai/models?url=${encodeURIComponent(a.url)}`); dl.replaceChildren(...(r.models || []).map((x) => Object.assign(this._el("option"), { value: x }))); } catch (e) { /* not reachable */ }
      };
      modelsLoad();
      if (s2) {
        // the key stays with the provider: one not complete yet (no model) or a save still waiting (900 ms) sends it
        // later – never an empty key instead (Gemini 1.1). Emptied again: as before it was typed
        // (was: the state before, kept with the field of this dialog – the list may be drawn anew in between)
        const was = fd.was = fd.was || new Map();
        keyTake = entry(s2, "key", () => {
          const key = s2.value.trim();
          if (key) { if (!a.key) was.set(a.id, a.sent); typedHere = true; a.key = key; a.is_set = true; a.keyAt = origin(a.url); }
          else if (a.key) {
            const before = was.has(a.id) ? was.get(a.id) : { ...a.sent, key: "" };
            typedHere = false; keyFrom(a, before); a.keyAt = "";
            // another service stood here before: it was replaced by the save meanwhile and does not come back
            if (!before || (before.kind === a.kind && origin(before.url) === origin(a.url))) a.sent = before;
            if (took("sent", a)) { a.is_set = true; if (a.sent) a.sent = { ...a.sent, is_set: true }; }     // emptying never deletes the key there
          }
          send();
        });
        fields.append(s2);
      }
      k.append(fields);
      box.append(k);
    });
    if (!items.length) box.append(this._el("div", "small", T("No own providers – Fooodie uses the AI from Home Assistant above.")));
    const plus = this._button(T("＋ Add provider"), () => { items.push({ id: "a" + Date.now().toString(36), kind: "ollama", url: "", model: "" }); draw(); }, "button small provider-plus");
    plus.type = "button"; plus.disabled = items.length >= 10;       // the server takes ten (providers.py): one more would block every save
    box.append(plus);
  };
  draw();
  return box;
};

// ---------- Bookmarklet: for sites that block imports (setup and Settings → Planning)
AppleFooodieCard.prototype._bookmarkBox = function (f, withTitle) {
  if (withTitle) f.append(this._el("h4", null, T("Bookmarklet “To Fooodie”")));
  f.append(this._el("div", "small", T("Use it to get recipes from sites that block automatic downloads: open the recipe in your browser as usual, tap the bookmark – it copies the recipe data (with picture and source) – and paste it here under “＋ Recipe → Paste recipe text”. Works on any recipe page.")));
  const a = this._el("a", "button blue bm-link", T("🔖 To Fooodie"));
  const bookmark = fooodieBookmark();
  a.href = bookmark; a.title = T("Drag into the bookmarks bar");
  a.addEventListener("click", (x) => { x.preventDefault(); this._message(T("Don't tap here – drag it into the bookmarks or copy the code (see below).")); });
  const code = this._el("textarea", "input bm-code"); code.value = bookmark; code.rows = 3; code.readOnly = true; code.hidden = true;
  const z = this._el("div", "row"); z.append(a, this._button(T("Copy code"), () => {
    const t = this._el("textarea"); t.value = bookmark; this.shadowRoot.append(t); t.select();
    let ok = false; try { ok = document.execCommand("copy"); } catch (x) { ok = false; }
    t.remove();
    if (ok) this._message(T("Code copied")); else { code.hidden = false; code.select(); }
  }));
  f.append(z, code);
  const openEl = this._el("details", "bm-help");
  openEl.append(this._el("summary", null, T("How do I set it up?")));
  openEl.append(this._el("b", null, T("On a PC (Chrome, Edge, Firefox)")));
  const ol1 = this._el("ol");
  for (const t of [T("Show the bookmarks bar (Ctrl+Shift+B)."), T("Drag the blue “🔖 To Fooodie” button into the bar with the mouse."), T("On a recipe page, click the bookmark – done, the recipe is copied.")]) ol1.append(this._el("li", null, t));
  openEl.append(ol1, this._el("b", null, T("On the phone (Chrome on Android, Safari on iPhone)")));
  const ol2 = this._el("ol");
  for (const t of [T("Tap “Copy code”."), T("Bookmark any page (☆ or Share → Bookmark) and name it “To Fooodie”."),
    T("Edit the bookmark and paste the copied code as its address (delete the old address first)."),
    T("On the recipe page, type “To Fooodie” into the address bar and tap the suggestion with the 🔖 star (Android). On iPhone: open bookmarks and tap it.")]) ol2.append(this._el("li", null, t));
  openEl.append(ol2, this._el("div", "small", T("The bookmarklet only reads what the page already shows in your browser and sends nothing anywhere – it just puts the data on the clipboard.")));
  f.append(openEl);
};

// ask again in a moment, while its box is on screen. The card itself away: nothing is asked – Home Assistant may only be
// moving it, so it goes on when it is back within a minute; otherwise given up (gone)
AppleFooodieCard.prototype._pollLater = function (el, ask, ms, gone = () => {}, until = 0) {
  if (!this.shadowRoot.contains(el) || (until && Date.now() > until)) { gone(); return; }
  return setTimeout(() => {
    if (this.isConnected === false) return this._pollLater(el, ask, ms, gone, until || Date.now() + 60000);
    return ask();
  }, ms);
};

// ---------- Switch from Mealie (setup and Settings → Planning)
AppleFooodieCard.prototype._mealieBox = function (f) {
  f.append(this._el("h4", null, T("Switch from Mealie")));
  const mz = this._el("div", "mealie");
  const mtext = this._el("div", "small", T("Copies all recipes from Mealie (ingredients, steps, servings, picture, source). Running it again skips what is already here; Mealie itself stays unchanged."));
  const murl = Object.assign(this._el("input", "input"), { placeholder: T("Mealie address, e.g. http://mealie.local:9000"), autocomplete: "off" });
  const mtoken = Object.assign(this._el("input", "input"), { type: "password", placeholder: T("API token from Mealie (profile → API tokens)"), autocomplete: "off" });
  const mstand = this._el("div", "small");
  const mbutton = this._button(T("Copy recipes from Mealie"), async () => {
    const r = await this._run(() => this._api("mealie", { url: murl.value.trim(), token: mtoken.value.trim() }), false);
    mtoken.value = "";
    if (r) showState(r);
  }, "button blue");
  const showState = (s) => {
    mstand.textContent = s.total ? T`${s.text} (${s.completed} of ${s.total})` + ((s.error || []).length ? T` · ${s.error.length} errors` : "") : (s.text || "");
    mbutton.disabled = !!s.running;
    if (s.running) this._pollLater(mstand, poll, 2000);
    else if (s.done) { this._rz = null; this._ts = 0; this._load(); }
  };
  // one failed question (Home Assistant just reloading) does not end it: asked again while this box is on screen
  const poll = async () => {
    let s; try { s = await this._api("mealie"); } catch (x) { this._pollLater(mstand, poll, 3000); return; }
    showState(s);
  };
  mz.append(mtext, murl, mtoken, mbutton, mstand);
  f.append(mz);
  this._api("mealie").then((s) => {
    if (s.ha_integration) { mtoken.style.display = "none"; murl.placeholder = T("Mealie address for pictures (optional) – the Mealie integration in HA is used"); }
    if (s.running || s.done) showState(s);
  }).catch(() => { /* older app */ });
};

// ---------- Language: the AI translates Fooodie into the Home Assistant language; translations can be edited
AppleFooodieCard.prototype._languageConfigure = async function (f) {
  f.append(this._el("h4", null, T("Translation")));
  const box = this._el("div", "lang-box"); f.append(box);
  let s;
  try { s = await this._api("languages"); } catch (x) { box.append(this._el("div", "small", String(x.message || x))); return; }
  const name = (c) => fooodieLanguageName(c);
  const ha = String(s.ha || "").slice(0, 2).toLowerCase();
  box.append(this._el("div", "small", T`Home Assistant language: ${ha ? name(ha) : "?"}. Six languages are built in – the AI can translate Fooodie into any other.`));
  const launch = async (code, button, line, fresh = false) => {
    button.disabled = true;
    const r = await this._run(() => this._api(`language/${code}/translate`, { texts: Object.keys(FOOODIE_DE), new: fresh }), false);
    if (!r) { button.disabled = false; return; }
    const check = async () => {
      let st;
      try { st = await this._api(`language/${code}/state`); } catch (x) {      // just reloading: asked again, not stuck with a grey button
        this._pollLater(line, check, 3000, () => { button.disabled = false; });
        return;
      }
      line.textContent = T`${name(code)}: ${st.done} of ${st.total} texts translated` + (st.running ? " …" : "") + (st.error ? " · " + st.error : "");
      if (st.running) this._pollLater(line, check, 3000, () => { button.disabled = false; });
      else { button.disabled = false; delete (window.__fooodieTr || {})[code]; await this._trLoad(true); }
    };
    check();
  };
  // built-in languages are complete – just a hint; editing/translating again is folded away under “Advanced”
  const with_ = s.bundled || [];
  const lineBuild = (code, target) => {
    const line = this._el("div", "small");
    const rowEl = this._el("div", "row");
    const there = (s.present || []).includes(code);
    const go = this._button(there ? T("✨ Translate missing texts") : T`✨ Translate Fooodie into ${name(code)}`, () => launch(code, go, line), there ? "button" : "button blue");
    rowEl.append(this._el("b", null, name(code)), go);
    if (there) rowEl.append(this._button(T("✏️ Edit translation"), () => this._show("translation", { code }), "button"));
    if (there && !with_.includes(code)) rowEl.append(this._button(T("🔄 Translate everything again"), () => {     // (shipped texts come before the AI's)
      if (confirm(T("Translate all texts again with the AI? Texts you changed by hand stay as they are."))) launch(code, go, line, true);
    }, "button"));
    target.append(rowEl, line);
    if (there) this._api(`language/${code}/state`).then((st) => { line.textContent = T`${st.done} of ${st.total} texts translated` + (st.running ? " …" : "") + (st.error ? " · " + st.error : "") + (st.hints ? " · " + T`Check: ${st.hints} hints` : ""); }).catch(() => {});
  };
  if (with_.length) box.append(this._el("div", "small", T("✓ Built in, nothing to do:") + " " + ["en", "de", ...with_].map(name).join(", ")));
  const languages = [...new Set([...(s.present || []), ...(ha && !["en", "de"].includes(ha) ? [ha] : [])])].filter((c) => !with_.includes(c));
  for (const code of languages) lineBuild(code, box);
  if (with_.length) {
    const more = this._el("details", "sett-more");
    more.append(this._el("summary", "small", T("Advanced: correct a built-in language")));
    for (const code of with_) lineBuild(code, more);
    box.append(more);
  }
  // another language (e.g. for family members abroad)
  const other = this._el("div", "row");
  const input_el = Object.assign(this._el("input", "input short"), { placeholder: T("Language code, e.g. fr"), maxLength: 3 });
  const z2 = this._el("div", "small");
  const k2 = this._button(T("✨ Translate"), () => { const c = input_el.value.trim().toLowerCase(); if (/^[a-z]{2,3}$/.test(c) && !["en", "de"].includes(c)) launch(c, k2, z2); else this._message(T("Please enter a two-letter language code, e.g. fr, es, it, nl."), true); }, "button");
  other.append(input_el, k2);
  box.append(this._el("div", "small", T("Another language:")), other, z2);
};

const TR_REASON = { empty: () => T("empty"), markup: () => T("HTML differs"), placeholder: () => T("placeholders differ"), font: () => T("wrong script"),
  untranslated: () => T("not translated"), salutation: () => T("formal address"), emoji: () => T("emoji missing"),
  breaks: () => T("line breaks differ"), length: () => T("much longer than the original") };
AppleFooodieCard.prototype._f_translation = async function ({ code }) {
  const f = this._window(T("Edit translation"));
  (f.closest(".dialog") || f).classList.add("wide-dialog");
  let d, hints = {};
  try {
    const [l, p] = await Promise.all([this._api(`language/${code}/items`), this._api(`language/${code}/check`)]);
    d = l; for (const h of p.hints || []) hints[h.en] = h;
  } catch (x) { f.append(this._el("div", "none-yet", String(x.message || x))); return; }
  f.append(this._el("div", "small", d.name + ": " + T("change any text and save. Your changes stay even when the AI translates again. Keep placeholders in curly braces or with % unchanged.")));
  const term = Object.assign(this._el("input", "input"), { placeholder: T("Search …") });
  const onlyMissing = this._el("label", "row"); const cb = this._el("input"); cb.type = "checkbox"; cb.className = "switch";
  onlyMissing.append(cb, this._el("span", "small", T("Only untranslated")));
  // check: placeholders, formal address, not translated, wrong script, emoji, line breaks, length
  const count = Object.keys(hints).length;
  const checkLine = this._el("div", "row");
  checkLine.append(this._el("b", count ? "small red" : "small green", count ? T`Check: ${count} hints` : T("Check: everything fits")));
  const onlyHint = this._el("label", "row"); const cb2 = this._el("input"); cb2.type = "checkbox"; cb2.className = "switch";
  onlyHint.append(cb2, this._el("span", "small", T("Only with hints")));
  const newBar = Object.values(hints).filter((h) => !h.manual && !h.with_).length;
  if (newBar) checkLine.append(this._button(T`✨ Retranslate flagged texts (${newBar})`, async () => {
    if (await this._run(() => this._api(`language/${code}/translate`, { texts: Object.keys(FOOODIE_DE), only_hints: true }), false)) {
      this._to(); this._message(T("Translation") + " …");
    }
  }, "button"));
  if (count > newBar) checkLine.append(this._el("div", "small", T("Texts you changed by hand or that come with Fooodie are not translated again – correct them here.")));
  const items = this._el("div", "tr-list");
  const changed = {};
  const save = this._button(T("Save"), async () => {
    const r = await this._run(() => this._api(`language/${code}/change`, { changes: changed }), false);
    if (r) { for (const k of Object.keys(changed)) delete changed[k]; d = r; save.disabled = true; this._message(T("Translation saved")); delete (window.__fooodieTr || {})[code]; await this._trLoad(true); render_view(); }
  }, "button blue");
  save.disabled = true;
  const render_view = () => {
    items.replaceChildren();
    const q = term.value.trim().toLowerCase();
    const hits = d.texts.filter((t) => (!cb.checked || !t.text) && (!cb2.checked || hints[t.en]) && (!q || t.en.toLowerCase().includes(q) || (t.text || "").toLowerCase().includes(q)));
    for (const t of hits.slice(0, 120)) {
      const z = this._el("div", "tr-row" + (t.manual ? " manual" : ""));
      const onEl = this._el("textarea", "input"); onEl.value = changed[t.en] !== undefined ? changed[t.en] : t.text;
      onEl.rows = Math.max(t.en.length > 70 ? 3 : 1, (onEl.value.match(/\n/g) || []).length + 1);   // show texts with line breaks completely
      onEl.placeholder = t.en;
      onEl.addEventListener("input", () => { changed[t.en] = onEl.value; save.disabled = false; });
      z.append(this._el("div", "small tr-source", t.en), onEl);
      if (hints[t.en]) z.append(this._el("div", "small red", "⚠ " + hints[t.en].reasons.map((g) => (TR_REASON[g] || (() => g))()).join(" · ")));
      items.append(z);
    }
    if (hits.length > 120) items.append(this._el("div", "small", T`… ${hits.length - 120} more – narrow it down with the search.`));
    if (!hits.length) items.append(this._el("div", "none-yet", T("Nothing found")));
  };
  term.addEventListener("input", render_view); cb.addEventListener("change", render_view); cb2.addEventListener("change", render_view);
  const bottom = this._el("div", "row bottom"); bottom.append(save);
  f.append(checkLine, term, onlyMissing, onlyHint, items, bottom);
  render_view();
};

// ---------- First start: guided setup (HA administrators only)
// Network printer for the shopping list: search the home network or type the address, then a test page.
AppleFooodieCard.prototype._printerBox = function (z, values, mem) {
  z.append(this._el("h4", null, T("🖨 Printer")));
  z.append(this._el("p", "small", T("Fooodie prints recipes and the shopping list itself on a network printer (AirPrint/IPP, in colour and on both sides if it can). Search the home network or type the printer's IP address.")));
  const input = Object.assign(this._el("input", "input"), { placeholder: T("IP address, e.g. 192.168.1.20"), autocomplete: "off", value: values.printer || "" });
  input.setAttribute("aria-label", T("🖨 Printer"));
  input.addEventListener("change", () => mem("printer", input.value.trim(), true));
  const found = this._el("div", "people-list");
  const res = this._el("div", "small");
  const search = this._button(T("🔎 Find printer"), async () => {
    res.textContent = T("Searching the home network …"); found.replaceChildren();
    const r = await this._run(() => this._api("printer/find", {}), false);
    const list = (r && r.printers) || [];
    res.textContent = list.length ? T("Tap your printer:") : T("No printer found – type its IP address.");
    for (const pr of list) {
      found.append(this._button(`${pr.name || T("Printer")} · ${pr.address}`, () => {
        input.value = pr.address; mem("printer", pr.address, true); res.textContent = T`✓ ${pr.address} chosen.`;
      }, "button"));
    }
  }, "button");
  const test = this._button(T("Print a test page"), async () => {
    await mem.now(); res.textContent = T("Printing …");
    const r = await this._run(() => this._api("printer/test", { address: input.value.trim() }), false);
    res.textContent = r && r.ok ? T("✓ Sent – is the page coming out?") : "";
  }, "button");
  const row = this._el("div", "row");
  row.append(search, test);
  z.append(input, row, found, res);
};

// first step of the setup: who plans and votes, who decides
AppleFooodieCard.prototype._setupPeople = function (z, values, info, mem) {
  z.append(this._el("p", null, T("Fooodie plans meals together: everyone votes, the AI suggests, the shopping list fills itself. A few questions and you're ready – everything can be changed later in ⚙ Settings.")));
  z.append(this._el("h4", null, T("Who plans and votes?")));
  const folks = [...new Set([...(info.people || []), ...(values.voters || [])])];
  // the settings are gone: who may do what is never guessed
  const lost = info.nobody && !(values.voters || []).length;
  const wt = new Set((values.voters || []).length ? values.voters : lost ? [] : folks);
  const admins = new Set((values.admins || []).length ? values.admins
    : (info.admins_ha || []).filter((n) => folks.includes(n)));
  const items = this._el("div", "people-list");
  const hint = this._el("div");
  let unlisted = info.allergies_unlisted || [];
  const show = () => hint.replaceChildren(...this._allergiesUnlisted(unlisted.filter((n) => !wt.has(n))));
  this._unlisted = (names) => { unlisted = names; show(); };
  const write = () => {
    show();
    const w = folks.filter((n) => wt.has(n)), a = w.filter((n) => admins.has(n));
    if (w.length) mem("voters", w, true);
    if (a.length) mem("admins", a, true);
    // it opens with the first person: the card behind this dialog shows it at once
    if (w.length && (this._locked || this._noAccess)) mem.now().then(() => { this._ts = 0; this._load(); });
  };
  for (const n of folks) {
    const line = this._el("div", "person-row");
    const c1 = this._el("input", "switch"); c1.type = "checkbox"; c1.checked = wt.has(n);
    c1.setAttribute("aria-label", T`${n} plans and votes`);
    c1.addEventListener("change", () => { c1.checked ? wt.add(n) : wt.delete(n); write(); });
    const c2 = this._el("input"); c2.type = "checkbox"; c2.checked = admins.has(n);
    c2.title = T("May fix dishes without a vote and clear days");
    c2.addEventListener("change", () => { c2.checked ? admins.add(n) : admins.delete(n); write(); });
    const l2 = this._el("label", "small"); l2.append(c2, document.createTextNode(" " + T("📌 decides")));
    line.append(c1, this._el("span", "p-name", n), l2);
    items.append(line);
  }
  if (!folks.length) items.append(this._el("div", "small", T("No people found in Home Assistant.")));
  z.append(items, this._el("div", "small editor-help",
    T("“📌 decides” may fix dishes without a vote and clear days. "
      + "Settings stay with the Home Assistant administrators.")), hint);
  write();
};

// for the admin: allergies stored under names nobody in Fooodie has (any more) – never what they are
AppleFooodieCard.prototype._allergiesUnlisted = function (names) {
  if (!names.length) return [];
  const text = T("⚠ Allergies are stored for names that are not entered here: {0}. They still count. "
    + "Whoever has a new name has to enter their allergies again under it.");
  return [this._el("div", "warning", text.replace("{0}", () => names.join(", ")))];
};

// the same in the settings (e: their form): it follows each saved change of the people
AppleFooodieCard.prototype._unlistedHint = function (e) {
  const hint = this._el("div");
  this._unlisted = (names) => {
    e.allergies_unlisted = names; hint.replaceChildren(...this._allergiesUnlisted(names));
  };
  this._unlisted(e.allergies_unlisted || []);
  return hint;
};

AppleFooodieCard.prototype._f_setup = async function () {
  const f = this._window(T("Welcome to Fooodie"));
  f.classList.add("setup"); (f.closest(".dialog") || f).classList.add("wide-dialog");
  let e, info;
  try {
    e = await this._settRead();
    info = await this._api("setup");             // after it: who is entered may have been changed just before
  } catch (x) {
    f.append(this._el("div", "none-yet", String(x.message || x)));
    return;
  }
  if (!f.isConnected) return;                    // closed or replaced while it loaded: it draws and saves nothing
  if (e.damaged) { this._damagedSettings(f); return; }
  // as the server will with the first people (settings.apply)
  if (info.close_again) e.values.only_listed_users = true;
  const field = (k) => e.fields.find((fd) => fd.key === k);
  const points = this._el("div", "step-dots");
  const content = this._el("div", "setup-content");
  const bottom = this._el("div", "row bottom setup-buttons");
  f.append(points, content, bottom);
  const status = this._el("div", "small sett-status");
  const mem = this._settSaver(e.values, status);
  const fields = (target, keys) => { const box = this._el("div", "sett-group"); for (const k of keys) if (field(k)) box.append(this._settField(field(k), e.values[k], e.values, mem)); target.append(box, status); };
  const steps = [
    [T("👥 People"), (z) => {
      this._setupPeople(z, e.values, info, mem);
      if (info.nobody) fields(z, ["only_listed_users"]);
      z.append(status);
    }],
    [T("✨ AI"), (z) => {
      z.append(this._el("p", null, T("The AI reads recipes from text and photos, plans varied weeks, sorts the shopping list and can translate Fooodie. Pick one – an AI already set up in Home Assistant is easiest (Fooodie never sees its key).")));
      fields(z, ["ai_ha", "ai_providers"]);
      const res = this._el("div", "small");
      z.append(this._button(T("Test the AI"), async () => {
        await mem.now(); res.textContent = T("Asking the AI …");
        const r = await this._run(() => this._api("ai/test", {}), false);
        res.textContent = r && r.ok ? T`✓ The AI answers (${r.source}).` : T`✗ No answer: ${(r && r.error) || T("no AI set up")}`;
      }, "button"), res);
      z.append(this._el("div", "small editor-help", T("Without AI Fooodie still works – recipes from sites with recipe data, written by hand, planning and voting.")));
    }],
    [T("🛒 Shopping list"), (z) => {
      z.append(this._el("p", null, T("Fooodie puts the ingredients of the planned dishes on a to-do list in Home Assistant – the built-in shopping list, Bring!, Todoist … Ingredients are added up and sorted by shop section.")));
      fields(z, ["shopping_list", "no_shopping_days"]);
      this._printerBox(z, e.values, mem);
    }],
    [T("📥 Recipes"), (z) => {
      z.append(this._el("p", null, T("Bring your recipes along: from Mealie in one go, or later with ＋ Recipe (link, text, photo, PDF or written yourself).")));
      this._mealieBox(z);
      this._bookmarkBox(z, true);
    }],
    [T("💾 Storage"), (z) => {
      z.append(this._el("p", null, T("Recipe pictures need space. If Home Assistant runs on a small disk, Fooodie can move them to a network storage (NAS). Add one in Home Assistant under Settings → System → Storage → “Add network storage” (usage “Share”), then pick it here.")));
      fields(z, ["nas_folder", "nas_mode"]);
    }],
    [T("🌍 Language"), (z) => {
      fields(z, ["language"]);
      this._languageConfigure(z);
    }],
    [T("✅ Done"), (z) => {
      z.append(this._el("p", null, T("Fooodie is ready. Next: add a few recipes with ＋ Recipe, then let the ✨ AI plan the week or suggest dishes yourself. Everything set here can be changed in ⚙ Settings.")));
    }],
  ].filter(([t]) => !(t === T("💾 Storage") && this._status && this._status.variant === "integration"));   // integration: no network storage
  let i = 0;
  const render_view = async () => {
    await mem.now();
    points.replaceChildren(...steps.map(([t], n) => this._el("span", "dot" + (n === i ? " on" : n < i ? " done" : ""), t)));
    content.replaceChildren(); status.textContent = "";
    steps[i][1](content);
    bottom.replaceChildren();
    if (i > 0) bottom.append(this._button(T("← Back"), () => { i--; render_view(); }, "button"));
    if (i < steps.length - 1) {
      bottom.append(this._button(T("Skip"), () => { i++; render_view(); }, "button"), this._button(T("Next →"), () => { i++; render_view(); }, "button blue"));
    } else {
      bottom.append(this._button(T("Start with Fooodie"), async () => {
        await mem.now();
        if (await this._run(() => this._api("setup", { done: true }), false)) { this._to(); this._ts = 0; this._load(); this._message(T("Fooodie is set up – have fun!")); }
      }, "button blue"));
    }
    content.scrollTop = 0;
  };
  render_view();
};

// activities (days without cooking): name, icon, how often the AI suggests them, on which days
AppleFooodieCard.prototype._activitiesConfigure = async function (f) {
  const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  f.append(this._el("h4", null, T("Activities")));
  f.append(this._el("div", "small editor-help", T("Days without cooking, e.g. leftovers or eating out. The AI plans them as often as set here – only on the chosen days and never two in a row. You can always add one yourself via “Suggest something else”.")));
  const box = this._el("div", "act-list"); f.append(box);
  let data;
  // drawn again (a switch above): what the old editor still has to send goes first, then its saves are waited for –
  // the list read now is never older than a change already made
  const gen = this._actGen = (this._actGen || 0) + 1;   // only the newest editor takes over the save queue
  if (this._actFlush) this._actFlush();
  try { await this._actPending; } catch (e) { /* that save reported its own error */ }
  try { data = await this._api("activities"); } catch (e) { box.append(this._el("div", "small", T("Could not load activities."))); return; }
  const H = Object.entries(data.frequency).map(([k, v]) => [Number(k), v]).sort((x, y) => x[0] - y[0]);
  if (gen !== this._actGen) return;               // drawn again meanwhile: this editor is gone
  // a change whose save failed is not lost by drawing again: it comes back unsaved, “Save” ready
  const draft = this._actDraft, opening = this._settOpening;
  const items = (draft || data.activities).map((x) => ({ ...x }));
  let clock = null, dirty = false, round = 0;
  // the list this editor started from: a save from an older one does not overwrite another admin's edit (the server
  // answers with the list as it is now – shown again, this editor's change dropped with a message)
  let rev = draft ? this._actDraftRev : data.revision, conflicts = 0;
  // one queue for all saves: a change made while one is under way is sent after it, with the ids it brought back
  const send = () => {
    clearTimeout(clock); clock = null; dirty = false;
    const mine = ++round;                           // only the newest save decides whether “Save” is needed again
    // the values as they are now, when this save was asked for: an edit made while an earlier save is still under way
    // (e.g. a new activity without a name yet) goes out with its own save, not with this one
    const asked = items.map((x) => ({ x, name: x.name, emoji: x.emoji, frequency: x.frequency, weekdays: [...(x.weekdays || [])] }));
    const sent = asked.map((a) => a.x);             // the ids that come back belong to these, even if one is removed meanwhile
    const seen = conflicts;                         // queued before a conflict: its values are older than the list shown now
    const p = Promise.resolve(this._actPending).catch(() => null).then(() => (seen !== conflicts ? { skipped: true } : this._run(() => this._api("activities",
      // the id and the revision only now: a new activity gets its id from the save before this one, and so the revision
      { activities: asked.map((a) => ({ id: a.x.id, name: a.name, emoji: a.emoji, frequency: a.frequency, weekdays: a.weekdays })),
        revision: rev }), false)));
    this._actPending = p;
    return p.then((r) => {
      const ours = mine === round && opening === this._settOpening;
      if (!r) { if (mine === round) save.disabled = false; if (ours) { this._actDraft = items; this._actDraftRev = rev; } return; }   // not saved: “Save” stays for trying again
      if (r.skipped) return;
      if (r.conflict) {                             // changed by someone else meanwhile: theirs is shown
        rev = r.revision; conflicts++; dirty = false; clearTimeout(clock); clock = null;
        // whichever save of this opening met it: a kept draft is older than the list shown now (Copilot on #203)
        if (opening === this._settOpening) this._actDraft = null;
        // drawn anew: the focus goes to the same field of the same activity, and the page stays where it was
        const field = this.shadowRoot && this.shadowRoot.activeElement, line = field && box.contains(field) ? field.closest(".act-row") : null;
        const id = line && (items[[...box.children].indexOf(line)] || {}).id, kind = line && field.className.split(" ").slice(0, 2).join(".");
        const pane = box.closest && box.closest(".f-content"), top = pane ? pane.scrollTop : 0;
        items.splice(0, items.length, ...r.activities.map((x) => ({ ...x })));
        save.disabled = true; draw();
        const now = id ? items.findIndex((x) => x.id === id) : -1, again = now < 0 ? null : box.children[now].querySelector("." + kind);
        if (again) again.focus({ preventScroll: true }); else if (line) { box.tabIndex = -1; box.focus({ preventScroll: true }); }
        if (pane) pane.scrollTop = top;
        this._message(T("Changed by someone else meanwhile – shown again."), true);
        return;
      }
      rev = r.revision;
      if (this._actDraft === items) this._actDraftRev = rev;   // a draft kept meanwhile goes on from this save
      r.activities.forEach((x, i) => { if (sent[i]) Object.assign(sent[i], { id: x.id, recipe_id: x.recipe_id }); });
      if (ours && !dirty) this._actDraft = null;   // edited since (a draft kept by a redraw): it stays
      if (mine === round && !dirty && !clock) save.disabled = true;   // do not rebuild: whoever is typing keeps the cursor
      this._message(T("Activities saved"));
    });
  };
  const save = this._button(T("Save activities"), () => send(), "button blue act-save");
  save.disabled = !draft;
  const valid = () => items.every((x) => (x.name || "").trim());
  // drawn again: changes not sent yet go out now – or, while a name is still empty, stay as this opening's draft
  this._actFlush = () => {
    if (!dirty) return;
    if (valid()) send();
    else if (opening === this._settOpening) { clearTimeout(clock); clock = null; this._actDraft = items; this._actDraftRev = rev; }
  };
  const changed = () => {            // like the other settings: save right away (shortly after typing), the button stays as a fallback
    save.disabled = false; dirty = true; clearTimeout(clock);
    clock = setTimeout(() => { clock = null; if (valid()) send(); }, 1200);
  };
  const draw = () => {
    box.replaceChildren();
    items.forEach((a, i) => {
      const k = this._el("div", "act-row");
      const top = this._el("div", "act-top");
      const emo = Object.assign(this._el("input", "input act-emoji"), { value: a.emoji || "", placeholder: "🙂", maxLength: 8 });
      emo.setAttribute("aria-label", T("Icon"));
      emo.addEventListener("input", () => { a.emoji = emo.value.trim(); changed(); });
      const nm = Object.assign(this._el("input", "input act-name"), { value: a.name || "", placeholder: T("e.g. Order pizza"), maxLength: 60 });
      nm.setAttribute("aria-label", T("Name"));
      nm.addEventListener("input", () => { a.name = nm.value; changed(); });
      let sharp = null;
      const away = this._button("✕", () => {
        if (!sharp) {
          away.textContent = T("Remove?"); away.classList.add("red");
          sharp = setTimeout(() => { sharp = null; away.textContent = "✕"; away.classList.remove("red"); }, 4000);
          return;
        }
        clearTimeout(sharp); items.splice(i, 1); changed(); draw();
      }, "button small");
      away.type = "button"; away.title = T("Remove activity – days already planned stay");
      top.append(emo, nm, away);
      const sel = this._gselect("input act-freq");
      sel.setAttribute("aria-label", T("How often the AI suggests it"));
      for (const [value, text] of H) {
        const o = this._el("option", null, T(text)); o.value = value;
        if (Math.abs(value - (a.frequency || 0)) < 0.01) o.selected = true;
        sel.append(o);
      }
      sel.addEventListener("change", () => { a.frequency = Number(sel.value); changed(); });
      const days = this._el("div", "row act-days");
      const wt = new Set(a.weekdays && a.weekdays.length ? a.weekdays : DAYS);
      for (const t of DAYS) {
        const b = this._button(T(t), () => { wt.has(t) ? wt.delete(t) : wt.add(t); b.classList.toggle("on"); a.weekdays = DAYS.filter((x) => wt.has(x)); changed(); }, "seg" + (wt.has(t) ? " on" : ""));
        b.type = "button"; days.append(b);
      }
      const bottom = this._el("div", "act-bottom");
      bottom.append(this._el("span", "small", T("AI plans:")), sel, this._el("span", "small", T("on")), days);
      k.append(top, bottom); box.append(k);
    });
    if (!items.length) box.append(this._el("div", "small", T("No activities – the AI plans dishes only.")));
  };
  draw();
  const plus = this._button(T("＋ Activity"), () => {
    items.push({ name: "", emoji: "", frequency: 0, weekdays: [...DAYS] }); changed(); draw();
    const n = box.querySelectorAll(".act-name"); if (n.length) n[n.length - 1].focus();
  }, "button small");
  plus.type = "button";
  const rowEl = this._el("div", "row"); rowEl.append(plus, save); f.append(rowEl);
};

// the ready side dishes (admins only): emoji, name, amount per person, order
AppleFooodieCard.prototype._sidesConfigure = async function (f) {
  f.append(this._el("h4", null, T("Side dishes")), this._el("div", "small editor-help",
    T("Offered as buttons for a side. The shopping list multiplies the amount per person by the day's servings.")));
  const box = this._el("div", "act-list"); f.append(box);
  try { await this._sidesSaving; } catch (e) { /* that save reported its own error */ }
  let list = this._sidesDraft;                    // not saved yet when the page was drawn again
  try { list = list || await this._api("sides"); } catch (e) {
    box.append(this._el("div", "small", T("Could not load the side dishes."))); return;
  }
  const fields = (row) => [...row.querySelectorAll("input, button")];
  const show = () => {
    const now = this.shadowRoot.activeElement, rows = [...box.children];
    const at = rows.findIndex((row) => row.contains(now));
    const which = at < 0 ? -1 : fields(rows[at]).indexOf(now);
    box.replaceChildren(...list.sides.map((_side, i) => this._sideRow(list.sides, i, changed)));
    if (at < 0) return;
    // the focus stays in the same field, or goes to the last row, or with no row left to “＋ Side”
    const next = box.children[Math.min(at, list.sides.length - 1)], all = next ? fields(next) : [plus];
    // “down” is off in the last row: another button there
    const target = [all[which], ...all.filter((x) => x.tagName === now.tagName), ...all].find((x) => x && !x.disabled);
    target.focus({ preventScroll: true });         // somebody may have scrolled on while it was saved
    if (target.setSelectionRange) target.setSelectionRange(now.selectionStart, now.selectionEnd);
  };
  // one save at a time: the next one needs the revision this one brings back
  const changed = (redraw) => { this._sidesDraft = list; save.disabled = !!this._sidesSaving; if (redraw) show(); };
  const send = async () => {
    save.disabled = true;
    const mine = list, sent = JSON.stringify(mine.sides);
    const r = await (this._sidesSaving = this._run(() => this._api("sides", mine), false));
    this._sidesSaving = null;
    if (!r) { save.disabled = false; return; }
    this._ts = 0; this._load();                    // the plan behind the settings shows the signs of the sides
    if (!r.conflict && JSON.stringify(mine.sides) !== sent) {              // typed on meanwhile
      mine.revision = r.revision; save.disabled = false; return;
    }
    if (this._sidesDraft === mine) this._sidesDraft = null;
    list = r; show();
    this._message(r.conflict ? T("Changed by someone else meanwhile – shown again.") : T("Saved"), !!r.conflict);
  };
  const save = this._button(T("Save"), async () => {
    const focus = () => this.shadowRoot.activeElement, had = focus() === save;
    await send();                                  // a button switched off loses the focus
    if (had && (!focus() || focus() === save)) (save.disabled ? plus : save).focus({ preventScroll: true });
  }, "button blue");
  save.disabled = !this._sidesDraft;
  const plus = this._button("＋ " + T("Side"), () => {
    list.sides.push({ emoji: "", name: "", amount: "" }); changed(true);
    [...box.children].at(-1).querySelector(".act-name").focus();
  }, "button small");
  const buttons = this._el("div", "row"); buttons.append(plus, save); f.append(buttons);
  show();
};
AppleFooodieCard.prototype._sideRow = function (sides, i, changed) {
  const row = this._el("div", "act-row side-row");
  const field = (key, cls, label, placeholder, maxLength) => {
    const input = Object.assign(this._el("input", "input " + cls), { value: sides[i][key], placeholder, maxLength });
    input.setAttribute("aria-label", label);
    input.addEventListener("input", () => { sides[i][key] = input.value; changed(); });
    return input;
  };
  const button = (sign, label, act, off) => {
    const b = this._button(sign, act, "button small"); b.disabled = off; b.title = label;
    b.setAttribute("aria-label", sides[i].name ? `${label}: ${sides[i].name}` : label);
    return b;
  };
  // all rows are drawn anew: the focus goes on to the same button of the row at “to”, or the next one that works there
  const redraw = (to, which) => {
    const box = row.parentNode; changed(true);
    const next = box.children[Math.min(to, sides.length - 1)];
    const all = next ? [...next.querySelector(".side-buttons").children] : [];
    const target = [all[which], ...all].find((b) => b && !b.disabled);
    if (!target) return;
    target.focus({ preventScroll: true });
    target.scrollIntoView({ block: "nearest" });   // moves nothing unless the row has left the screen
  };
  const move = (by, which) => { sides.splice(i + by, 0, ...sides.splice(i, 1)); redraw(i + by, which); };
  const buttons = this._el("div", "side-buttons");
  buttons.append(
    button("↑", T("Move up"), () => move(-1, 0), i === 0),
    button("↓", T("Move down"), () => move(1, 1), i === sides.length - 1),
    button("✕", T("Remove"), () => { sides.splice(i, 1); redraw(i, 2); }, false));
  row.append(
    field("emoji", "act-emoji", T("Icon"), "🍽️", 8),
    field("name", "act-name", T("Name"), T("e.g. rice"), 40),
    field("amount", "side-amount", T("Amount per person"), T("e.g. 75 g"), 20), buttons);
  return row;
};

// filters for choosing recipes (admins only, sidebar): create, change, sort, delete. The AI assigns own filters.
AppleFooodieCard.prototype._f_filter = async function (o = {}) {
  const f = this._window(T("Manage filters"));
  f.append(this._el("div", "small", T("Filters appear when adding dishes and on the recipes page. Describe your own filters in ")
    + T("one sentence – the AI then reads every recipe and assigns it (takes a few minutes depending on the AI). Single recipes can be ")
    + T("corrected by hand in the recipe view.")));
  const items = this._el("div", "list"); f.append(items);
  const form = this._el("div", "filter-form"); f.append(this._el("h4", null, o.edit ? T("Edit filter") : T("New filter")), form);
  const r = await this._api("filter");
  this._fl = r.filter; this._flTs = Date.now(); this._rz = null;
  const send = async (data, message) => {
    const x = await this._run(() => this._api("filter", data), false);
    if (x) { this._fl = null; this._rz = null; if (message) this._message(message); this._show("filter"); }
  };
  let away = null;
  r.filter.forEach((fi, i) => {
    const z = this._el("div", "line filter-row");
    const tx = this._el("div", "text");
    const kind = fi.ai ? (fi.assigned < fi.total ? T`🤖 AI is assigning … ${fi.assigned} of ${fi.total}` : T`🤖 AI · ${fi.fit} of ${fi.total} recipes match`) : T("⚙︎ Rule");
    tx.append(this._el("div", "v-name", fi.name), this._el("div", "meta", [kind, fi.group_name ? T`Group “${fi.group_name}”` : "", fi.preselected ? T("preselected") : "", fi.description].filter(Boolean).join(" · ")));
    const kn = this._el("div", "filter-buttons");
    const up = this._button("↑", () => send({ move: fi.id, direction: -1 }), "button small"); up.disabled = i === 0;
    const down = this._button("↓", () => send({ move: fi.id, direction: 1 }), "button small"); down.disabled = i === r.filter.length - 1;
    const del = this._button("🗑", () => {
      if (away !== fi.id) { away = fi.id; del.textContent = T("Sure?"); del.classList.add("red"); setTimeout(() => { if (away === fi.id) { away = null; del.textContent = "🗑"; del.classList.remove("red"); } }, 4000); return; }
      send({ delete: fi.id }, T`“${fi.name}” deleted`);
    }, "button small");
    kn.append(up, down, this._button("✎", () => this._show("filter", { edit: fi }), "button small"), del);
    z.append(tx, kn); items.append(z);
  });
  if (!r.filter.length) items.append(this._el("div", "small", T("No filters yet.")));
  const b = o.edit || {};
  const name = Object.assign(this._el("input", "input"), { value: b.name || "", placeholder: T("Name with emoji, e.g. “🎂 Kids' party”") });
  const text = Object.assign(this._el("textarea", "input"), { value: b.description || "", rows: 3,
    placeholder: T("Which recipes match? e.g. “Dishes kids like: mild, not spicy, no mushrooms”") });
  const group_name = Object.assign(this._el("input", "input"), { value: b.group_name || "", placeholder: T("Group (optional) – only one filter of a group is on at a time") });
  const line = (el, t) => { const l = this._el("label", "row admin-choice"); l.append(el, this._el("span", "small", t)); return l; };
  const before = Object.assign(this._el("input"), { type: "checkbox", checked: !!b.preselected });
  const aiChoice = Object.assign(this._el("input"), { type: "checkbox", checked: !!b.ai });
  form.append(name, text, group_name, line(before, T("Already switched on when adding dishes")));
  if (b.id && b.rule) form.append(line(aiChoice, T("Let the AI decide instead of the built-in rule (based on the description)")));
  const ruleChoice = Object.assign(this._el("input"), { type: "checkbox", checked: false });
  if (b.id && !b.rule && b.rule_old) form.append(line(ruleChoice, T("Back to the built-in rule (instead of AI)")));
  const bottom = this._el("div", "row bottom");
  bottom.append(this._button(b.id ? T("Save") : T("＋ Create filter"), () => send({ id: b.id || null, name: name.value.trim(), description: text.value.trim(),
    group_name: group_name.value.trim(), preselected: before.checked, ai: b.id && b.rule ? aiChoice.checked : !(b.rule_old && ruleChoice.checked) },
  b.id ? T("Saved") : T("Filter created – the AI is now assigning the recipes")), "button blue"));
  if (b.id) bottom.append(this._button(T("Cancel"), () => this._show("filter"), "button"));
  form.append(bottom);
  if (r.filter.some((x) => x.ai && x.assigned < x.total)) setTimeout(() => { if (f.isConnected && !o.edit && !name.value && !text.value && !group_name.value) this._show("filter"); }, 20e3);
};

// recipe view (admins): correct AI filters by hand – tapping toggles fits / does not fit
AppleFooodieCard.prototype._filterTags = function (r) {
  const w = this._el("div", "filter-tags");
  this._filterLoad().then((fl) => {
    const ai = fl.filter((f) => f.ai);
    if (!ai.length) return;
    w.append(this._el("span", "small", T("🏷 AI filters:")));
    const tags = r.filter_tags || {}, manual = new Set(r.filter_manual || []);
    for (const f of ai) {
      const k = String(f.id);
      const fits = tags[k] === 1;
      const c = this._button((fits ? "✓ " : "") + f.name + (manual.has(k) ? " ✎" : ""), async () => {
        const x = await this._run(() => this._api("filter/mapping", { recipe_id: r.id, filter_id: f.id, fits: !fits }), false);
        if (!x) return;
        r.filter_tags = x.tags; r.filter_manual = [...manual, k];
        this._rz = null; this._recipeChanged(r.id); w.replaceWith(this._filterTags(r));
      }, "chip filter-chip" + (fits ? " on" : ""));
      c.title = tags[k] === undefined ? T("AI hasn't assigned yet") : manual.has(k) ? T("set by hand") : T("assigned by the AI – tap to correct");
      w.append(c);
    }
  }).catch(() => {});
  return w;
};

// API keys (admins only, sidebar only): create – the key is shown exactly once –, view, delete
AppleFooodieCard.prototype._f_key = async function () {
  const f = this._window(T("API keys"));
  f.append(this._el("div", "small", T("For shortcuts, scripts or other programs. Send the key in the header: “X-Api-Key: …” ")
    + T("to http://<hostname>:8098/api/… from Home Assistant (e.g. a rest_command; the hostname, like a1b2c3d4-fooodie, is on the app's Info page). Other computers need the direct port switched on (see the documentation). “full” acts as the chosen person (plan, vote), “read only” may only query.")
    + " " + T("“Shopping only” may just fill the shopping list and scan barcodes – the right one for automations. Never put a key into an address or the data.")));
  f.append(this._el("div", "small", "⚠️ " + T("Every user of Home Assistant can call a rest_command with any path and data, also people who may only view: a key in it gives all of them its rights. So never put a “full” key there; a “read only” key also shows the family data to people who are not listed in Fooodie.")));
  const items = this._el("div", "list"); f.append(items);
  const fresh = this._el("div", "key-new");
  f.append(this._el("h4", null, T("New key")), fresh);
  const load = async () => {
    const r = await this._api("key");
    items.replaceChildren();
    for (const k of r.key) {
      const z = this._el("div", "line");
      const tx = this._el("div", "text");
      const when = (t) => (t ? new Date(t * 1000).toLocaleDateString(fooodieLocale()) : T("never"));
      tx.append(this._el("div", "v-name", k.name), this._el("div", "meta",
        T`${k.permission === "full" ? T`full, as ${this._before(k.who)}` : k.permission === "shopping" ? T`shopping only, as ${this._before(k.who)}`
          : k.permission === "person" ? T`device of ${this._before(k.who)}` : T("read only")} · created ${when(k.created)} · last used ${when(k.last_used)}`));
      z.append(tx, this._button(T("Delete"), async () => {
        if (!confirm(T`Delete key “${k.name}”? Whatever uses it will lose access.`)) return;
        if (await this._run(() => this._api("key/away", { id: k.id }), false)) load().catch(() => {});
      }, "button small red"));
      items.append(z);
    }
    if (!r.key.length) items.append(this._el("div", "small", T("No keys yet.")));
  };
  const name = this._el("input", "input"); name.placeholder = T("What for? e.g. “iPhone shortcut Alex”");
  let permission = "read";
  const kind = this._segment([["read", T("Read only")], ["shopping", T("Shopping only")], ["full", T("Full")]], permission, (w) => { permission = w; });
  const asPerson = this._segment(this._plan.voters.map((w) => [w, this._before(w)]), this._who, () => {}); asPerson.hidden = true;
  const off = this._el("div");
  fresh.append(name, kind, asPerson, this._button(T("Create key"), async () => {
    const r = await this._run(() => this._api("key", { name: name.value.trim(), permission, as_person: asPerson.value }), false);
    if (!r) return;
    const field = this._el("input", "input key-field"); field.value = r.key; field.readOnly = true;
    const copy = this._button(T("Copy"), () => { field.select(); try { document.execCommand("copy"); this._message(T("Key copied")); } catch (e) { /* marked */ } }, "button");
    off.replaceChildren(this._el("div", "hint", T("Copy it now – the key is shown only this once.")), field, copy);
    name.value = ""; load().catch(() => {});
  }, "button blue"), off);
  load().catch((e) => items.replaceChildren(this._el("div", "hint", String(e.message || e))));
};

AppleFooodieCard.css = `
:host(.cook-held) { height:0; position:static; } :host(.cook-held) .card { display:none; }   /* see _cookHold */
:host { display:block; height:100%; position:relative;
  --ef-text: var(--primary-text-color, #f2f2f7);
  --ef-muted: var(--secondary-text-color, rgba(235,235,245,.62));
  --ef-accent: var(--primary-color, #0A84FF);
  --ef-surface: rgba(120,120,128,.14); --ef-surface2: rgba(120,120,128,.24); --ef-line: var(--divider-color, rgba(120,120,128,.3));
  --ef-today: var(--fooodie-accent, #FF9F0A); --ef-good: #30D158;      /* --fooodie-*: set by the sidebar page from the HA theme */
  --ef-font: var(--fooodie-font, -apple-system, BlinkMacSystemFont, "SF Pro Text", Inter, "Segoe UI", Roboto, system-ui, sans-serif); }
.card { box-sizing:border-box; height:100%; overflow:auto; scrollbar-width:thin; display:flex; flex-direction:column; gap:14px; padding:16px;
  border-radius: var(--ha-card-border-radius, 22px); background: var(--apple-glas-hg, var(--ha-card-background, var(--card-background-color, rgba(28,28,30,.72))));
  border:.5px solid var(--apple-glas-rand, var(--ef-line)); box-shadow: var(--apple-glas-schatten, var(--ha-card-box-shadow, none));
  -webkit-backdrop-filter: blur(24px) saturate(180%); backdrop-filter: blur(24px) saturate(180%);
  color: var(--ef-text); font-family: var(--ef-font); font-size:15px; }
button { all:unset; box-sizing:border-box; cursor:pointer; -webkit-tap-highlight-color:transparent; }
button:disabled { cursor:default; }
[hidden] { display:none !important; }
button:focus-visible, .input:focus-visible { outline:3px solid var(--ef-accent); outline-offset:2px; }
.head { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:10px; padding:0 2px; }
.title { font-size:22px; font-weight:750; letter-spacing:-.01em; }
.bar { display:flex; flex-wrap:wrap; gap:6px; }
.button { padding:8px 14px; border-radius:999px; background: var(--ef-surface2); font-size:14px; font-weight:600; white-space:nowrap; transition: background .2s, transform .15s; }
.button:hover { background: rgba(120,120,128,.34); } .button:active { transform: scale(.97); }
.button.round { padding:8px 11px; }
.button.blue { background: var(--ef-accent); color:#fff; } .button.yellow { background: rgba(255,159,10,.28); }
.button.wide { display:block; text-align:center; margin-top:4px; white-space:normal; overflow-wrap:anywhere; }
.button:disabled { opacity:.5; }
.read-only { font-size:12.5px; color: var(--ef-muted); }
.banner { display:flex; flex-direction:column; gap:8px; padding:12px 14px; border-radius:16px; background: rgba(10,132,255,.14); box-shadow: inset 0 0 0 1px rgba(10,132,255,.35); font-size:14px; }
.row { display:flex; flex-wrap:wrap; align-items:center; gap:8px; } .row.bottom { margin-top:12px; }
.hint { padding:9px 12px; border-radius:12px; background: rgba(255,159,10,.16); font-size:13.5px; }
.small { font-size:12.5px; color: var(--ef-muted); }
/* hero: first day large with picture */
.day { display:flex; flex-direction:column; gap:6px; }
.hero { position:relative; display:flex; align-items:flex-end; min-height:190px; border-radius:20px; overflow:hidden;
  background: linear-gradient(135deg, #FFD60A, #FF9500); color:#fff; transition: transform .15s, box-shadow .2s; }
.hero:active { transform: scale(.99); }
.hero.free { background: var(--ef-surface); color: var(--ef-text); min-height:110px; }
.hero.active { box-shadow: 0 0 0 3px var(--ef-accent); }
.g-compact .hero { min-height:140px; } .g-large .hero { min-height:250px; }
.hero-image { position:absolute; inset:0; display:grid; place-items:start center; padding-top:26px; }
.hero-image img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
.hero-image .placeholder { font-size:56px; opacity:.6; }
.about { position:relative; width:100%; padding:44px 18px 16px; background: linear-gradient(180deg, transparent, rgba(0,0,0,.72)); }
.hero.free .about { background:none; padding:16px 18px; }
.hero-day { display:flex; align-items:baseline; gap:8px; font-size:13px; }
.hero-day b { color: var(--ef-today); text-transform:uppercase; letter-spacing:.06em; font-size:12.5px; }
.hero.free .hero-day b { color: var(--ef-accent); }
.hero-day span { opacity:.85; } .hero-day .number { margin-left:auto; }
.hero-name { font-size:24px; font-weight:750; line-height:1.15; margin-top:4px; text-shadow: 0 1px 8px rgba(0,0,0,.35); }
.hero.free .hero-name { font-size:18px; text-shadow:none; }
.hero-meta { font-size:13.5px; opacity:.9; margin-top:4px; }
.g-large .hero-name { font-size:30px; }
/* weekdays */
.date { display:flex; align-items:baseline; gap:8px; padding:0 4px; }
.date b { font-size:15px; font-weight:700; text-transform:capitalize; } .date span { font-size:13px; color: var(--ef-muted); }
.date .number { margin-left:auto; font-size:12px; }
.date.large b { font-size:20px; } .date.large span { font-size:15px; }
.entry { display:grid; grid-template-columns:auto 1fr auto; align-items:center; gap:14px; padding:8px 14px 8px 8px; border-radius:16px; background: var(--ef-surface); transition: background .2s, transform .15s; }
.entry:hover { background: var(--ef-surface2); } .entry:active { transform: scale(.985); }
.entry.active { box-shadow: inset 0 0 0 2px var(--ef-accent); background: var(--ef-surface2); }
.entry.free { grid-template-columns:1fr auto; padding:14px; }
.image, .mini, .detail-image { position:relative; border-radius:12px; overflow:hidden; display:grid; place-items:center; background: linear-gradient(135deg, #FFD60A, #FF9500); flex:none; }
.image { width:64px; height:64px; } .g-large .image { width:84px; height:64px; }
.mini { width:44px; height:44px; border-radius:10px; }
.detail-image { width:100%; aspect-ratio: 16/9; max-height:320px; border-radius:16px; }
.placeholder { font-size:24px; opacity:.75; } .detail-image .placeholder { font-size:48px; }
.image img, .mini img, .detail-image img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
.name { font-weight:650; font-size:16px; line-height:1.25; } .g-large .name { font-size:17px; }
.meta { font-size:12.5px; color: var(--ef-muted); margin-top:3px; }
.arrow { font-size:20px; color: var(--ef-muted); }
.none-yet { font-size:14px; color: var(--ef-muted); font-style:italic; }
/* two columns (wide) */
.grid { display:grid; grid-template-columns: minmax(300px, 1fr) minmax(360px, 1.15fr); gap:18px; align-items:start; }
.column { display:flex; flex-direction:column; gap:12px; min-width:0; }
.column.right { position:sticky; top:0; overflow:auto; overscroll-behavior:contain; scrollbar-width:thin; }
.detail { display:flex; flex-direction:column; gap:10px; padding:16px; border-radius:20px; background: var(--ef-surface); }
.detail-name { font-size:24px; font-weight:750; line-height:1.2; }
.detail h4, .f-content h4 { margin:8px 0 2px; font-size:14px; }
.detail ul { margin:0; padding-left:20px; line-height:1.55; }
.ingredients { display:flex; flex-direction:column; gap:6px; align-items:flex-start; }
/* voting */
.details { display:flex; flex-direction:column; gap:8px; padding:4px 0 6px 12px; border-left:2px solid var(--ef-line); margin-left:8px; }
.details.embedded { padding:0; border:0; margin:0; }
.suggestion { display:flex; flex-direction:column; gap:8px; padding:10px; border-radius:14px; background: var(--ef-surface); }
.detail .suggestion { background: rgba(120,120,128,.12); }
.suggestion.winner { box-shadow: inset 0 0 0 1.5px rgba(48,209,88,.65); }
.v-head, .line { display:flex; align-items:center; gap:10px; }
.v-name { font-weight:600; font-size:15px; }
.votes { display:flex; flex-wrap:wrap; align-items:center; gap:6px; }
.vote { padding:7px 13px; border-radius:999px; background: var(--ef-surface2); font-size:15px; min-width:28px; text-align:center; }
.vote.on { background: var(--ef-accent); color:#fff; }
.link { font-size:12.5px; color: var(--ef-muted); text-decoration:underline; min-height:24px; padding:4px 2px; }
.head-left { display:flex; align-items:center; gap:12px; flex-wrap:wrap; }
.toggle { display:inline-flex; padding:3px; border-radius:999px; background: var(--ef-surface); }
.seg { padding:6px 14px; border-radius:999px; font-size:13.5px; font-weight:600; color: var(--ef-muted); }
.seg.on { background: var(--ef-surface2); color: var(--ef-text); }
.recipe-page { display:flex; flex-direction:column; gap:14px; }
.input.sort-choice { flex:0 0 auto; width:auto; }
.raster { display:grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); gap:12px; }
.g-large .raster { grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); }
.tile { display:flex; flex-direction:column; gap:8px; padding:8px; border-radius:18px; background: var(--ef-surface); }
.tile-button { display:flex; flex-direction:column; gap:4px; }
.tile-image { position:relative; width:100%; aspect-ratio: 4/3; border-radius:12px; overflow:hidden; display:grid; place-items:center; background: linear-gradient(135deg, #FFD60A, #FF9500); }
.tile-image img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
.tile-image .placeholder { font-size:36px; }
.kname { font-weight:650; font-size:15px; line-height:1.25; padding:2px 2px 0; }
.tile .meta { padding:0 2px; }
.button.small2 { padding:6px 10px; font-size:13px; text-align:center; }
a.button { color: inherit; text-decoration:none; display:inline-block; }
.nothing { grid-column: 1 / -1; display:flex; flex-direction:column; gap:8px; padding:14px; border-radius:16px; background: var(--ef-surface); }
.timeline { display:flex; flex-wrap:wrap; align-items:center; gap:8px; }
.time-text { font-weight:650; font-size:15px; min-width:120px; text-align:center; }
.v-row { display:flex; align-items:center; gap:10px; padding:10px 12px; border-radius:14px; background-color: var(--ef-glass); background-image: var(--ef-sheen);
  border:.5px solid var(--ef-glass-edge); box-shadow: var(--ef-gloss); }
.v-row .text { flex:1; min-width:0; }
.v-row.low { border-color: rgba(255,69,58,.55); }
.banner.soon { background-color: rgba(255,159,10,.14); border-color: rgba(255,159,10,.45); }
.chip.red { background-color: rgba(255,69,58,.3); border-color: rgba(255,69,58,.55); }
/* the iPhone status bar and home bar lie over the page (HA app): keep the header and the buttons clear of them */
.cook { position:fixed; inset:0; z-index:30; display:flex; flex-direction:column; gap:14px; box-sizing:border-box;
  padding: calc(18px + env(safe-area-inset-top, 0px)) clamp(14px, 4vw, 48px) calc(22px + env(safe-area-inset-bottom, 0px));
  background: var(--ha-card-background, var(--card-background-color, rgba(28,28,30,.85)));
  -webkit-backdrop-filter: blur(40px) saturate(180%); backdrop-filter: blur(40px) saturate(180%); color: var(--ef-text); font-family: var(--ef-font); }
.c-head { display:flex; align-items:center; gap:10px; } .c-title { flex:1; font-size:18px; font-weight:700; }
.c-progress { display:flex; gap:5px; } .c-progress i { flex:1; height:5px; border-radius:3px; background: var(--ef-surface2); }
.c-progress i.done { background: var(--ef-good); } .c-progress i.now { background: var(--ef-accent); }
.c-middle { flex:1; min-height:0; display:flex; gap:18px; overflow:auto; }
.c-ingr { flex:0 0 min(320px, 40%); margin:0; padding:14px 14px 14px 32px; border-radius:20px; line-height:1.7; font-size:17px;
  background-color: var(--ef-glass); border:.5px solid var(--ef-glass-edge); box-shadow: var(--ef-gloss); overflow:auto; }
.s-image { flex-shrink:0; }
.c-ingr .s-image.left { margin:16px 0 0 -18px; width:calc(100% + 18px); }
.c-ingr .s-image.left img { width:100%; max-width:none; max-height:none; }
.c-sheet { flex:1; min-height:0; overflow-y:auto; display:flex; flex-direction:column; justify-content:flex-start; align-items:flex-start; gap:20px; padding:10px clamp(0px, 3vw, 40px); }
/* centred while it fits – with long text start at the top and scroll instead of cutting off at the top (justify-content:center cuts off) */
.c-sheet > :first-child { margin-top:auto; } .c-sheet > :last-child { margin-bottom:auto; }
.cook, .c-middle, .c-sheet, .c-ingr { overscroll-behavior:contain; }      /* do not pass swiping at the end on to the page behind */
.c-text.long { font-size: clamp(19px, 2.3vw, 28px); line-height:1.4; }
.c-number { font-size:15px; font-weight:700; letter-spacing:.06em; text-transform:uppercase; color: var(--ef-accent); }
.c-text { font-size: clamp(22px, 3.4vw, 40px); line-height:1.35; font-weight:550; max-width: 30em; }
:host(.no-ai-images) .ai-image, :host(.no-ai-images) .ai-wish,
:host(.no-ai-images) .ai-proposal { display:none !important; }
:host(.no-ai) .ai:not(.ai-image) { display: none !important; }   /* the image button has its own setting */
.timer-pill { all:unset; position:fixed; left:50%; transform:translateX(-50%); bottom:calc(16px + env(safe-area-inset-bottom, 0px));
  z-index:14; box-sizing:border-box; cursor:pointer; padding:10px 16px; border-radius:999px; font: 600 15px var(--ef-font);
  color:#fff; background: rgba(40,40,42,.92); box-shadow: 0 6px 24px rgba(0,0,0,.35); max-width:90vw; white-space:nowrap;
  overflow:hidden; text-overflow:ellipsis; }
.timer-pill.alarm { background: rgba(255,59,48,.95); animation: puls 1s infinite; }
.cook-sheet { position:absolute; inset:0; z-index:5; display:grid; place-items:center; padding:16px; background: rgba(0,0,0,.35); }
.dialog.cook-sheet-box { max-height:90%; overflow:auto; padding:18px; box-sizing:border-box; }
.cook-sheet-box > .row { justify-content:space-between; align-items:center; }
.cook-sheet-body { display:flex; flex-direction:column; gap:10px; }
.cook.alarming { box-shadow: inset 0 0 0 6px rgba(255,59,48,.9), inset 0 0 140px rgba(255,59,48,.35); animation: fooodie-alarm 1.2s ease-in-out infinite; }
@keyframes fooodie-alarm { 50% { box-shadow: inset 0 0 0 3px rgba(255,59,48,.45), inset 0 0 60px rgba(255,59,48,.15); } }
@media (prefers-reduced-motion: reduce) { .cook.alarming { animation:none; } }
.c-timer-hint { font-size:15px; }
.c-timer { font-size:18px; padding:12px 20px; } .c-timer.alarm { background-color: rgba(255,69,58,.5); animation: puls 1s infinite; }
@keyframes puls { 50% { transform: scale(1.06); } }
.c-bottom { display:flex; gap:12px; } .c-large { flex:1; text-align:center; padding:18px; font-size:19px; }
.c-timers { display:flex; flex-wrap:wrap; gap:6px; align-items:center; justify-content:flex-end; min-width:0; } .c-timers:empty { display:none; }
@media (max-width: 520px) { .cook:not(.rotated) .c-bottom { flex-wrap:wrap; } .cook:not(.rotated) .c-timers { order:-1; flex:0 0 100%; } }
.c-bottom .c-chip { max-width:100%; white-space:normal; overflow-wrap:anywhere; padding:8px 12px; font-size:15px; font-variant-numeric:tabular-nums; background-color: rgba(255,159,10,.22); border-color: rgba(255,159,10,.5); }
.c-bottom .c-chip.red { background-color: rgba(255,69,58,.35); border-color: rgba(255,69,58,.7); }
.c-bottom .c-chip.alarm { background-color: rgba(255,69,58,.5); animation: puls 1s infinite; }
.c-close { flex:0 0 52px; width:52px; min-height:48px; padding:0; border-radius:16px; font-size:20px; }
.c-large:disabled { opacity:.35; }
@media (max-width: 700px) { .c-middle { flex-direction:column; } .c-ingr { flex:none; max-height:35vh; } }
/* phone in portrait: wrap the header (title on its own line), ingredients/picture smaller, so that the step text stays visible */
@media (max-width: 600px) and (orientation: portrait) {
  .cook { gap:10px; padding:calc(12px + env(safe-area-inset-top, 0px)) 14px calc(12px + env(safe-area-inset-bottom, 0px)); }
  .c-head { flex-wrap:wrap; gap:8px; } .c-title { flex:1 1 calc(100% - 52px); order:-2; font-size:19px; line-height:1.2; }
  .c-head .closed { order:-1; } .c-head .button { padding:8px 12px; font-size:14px; } .c-head .p-number { min-width:84px; }
  .c-middle { gap:12px; } .c-ingr { max-height:24vh; font-size:15px; line-height:1.5; padding:10px 10px 10px 28px; }
  .c-sheet { justify-content:flex-start; gap:12px; padding:0 2px; }
  .c-text { font-size:21px; } .s-image img { max-height:24vh; } .s-image.recipe-photo img { max-height:20vh; }
  .c-large { padding:14px; font-size:18px; }
}
/* phone in landscape (turned or via the “Landscape” button): compact header in one line, ingredients left, step right (scrolls on its own) */
@media (orientation: landscape) and (max-height: 520px) {
  .cook { gap:8px; padding:calc(8px + env(safe-area-inset-top, 0px)) max(14px, env(safe-area-inset-right)) calc(8px + env(safe-area-inset-bottom)) max(14px, env(safe-area-inset-left)); }
  .c-head { flex-wrap:nowrap; gap:8px; } .c-title { order:0; flex:1 1 auto; font-size:16px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; min-width:0; }
  .c-head .closed { order:0; } .c-head .button { padding:6px 10px; font-size:13px; } .c-head .p-number { min-width:76px; font-size:14px; }
  .c-middle { flex-direction:row; gap:14px; overflow:hidden; }
  .c-ingr { flex:0 0 34%; max-height:none; font-size:15px; line-height:1.5; padding:8px 8px 8px 26px; }
  .c-sheet { overflow:auto; justify-content:flex-start; gap:10px; padding:0 4px; }
  .c-text { font-size:20px; } .s-image img { max-height:38vh; } .s-image.recipe-photo img { max-height:34vh; }
  .c-large { padding:10px; font-size:17px; }
}
/* “Landscape” button: only on phones in portrait – rotates the whole cooking mode by 90° (screen rotation can stay locked) */
.c-rotate { display:none; }
@media (max-width: 600px) and (orientation: portrait) {
  .c-rotate { display:inline-block; }
  .cook.rotated { inset:auto; top:0; left:0; width:100vh; width:100dvh; height:100vw; box-sizing:border-box;
    transform-origin: top left; transform: translateX(100vw) rotate(90deg);
    /* turned by 90°: its left side is at the top of the phone (camera), its right side at the bottom (home bar) */
    gap:8px; padding:8px max(14px, env(safe-area-inset-bottom, 0px)) 10px max(14px, env(safe-area-inset-top, 0px)); }
  .cook.rotated .c-head { flex-wrap:nowrap; gap:8px; }
  .cook.rotated .c-title { order:0; flex:1 1 auto; font-size:16px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; min-width:0; }
  .cook.rotated .c-head .closed { order:0; } .cook.rotated .c-head .button { padding:6px 10px; font-size:13px; }
  .cook.rotated .c-head .p-number { min-width:76px; font-size:14px; }
  .cook.rotated .c-middle { flex-direction:row; gap:14px; overflow:hidden; }
  .cook.rotated .c-ingr { flex:0 0 34%; max-height:none; font-size:15px; line-height:1.5; padding:8px 8px 8px 26px; }
  .cook.rotated .c-sheet { overflow:auto; justify-content:flex-start; gap:10px; padding:0 4px; }
  .cook.rotated .c-text { font-size:20px; } .cook.rotated .s-image img { max-height:38vw; }
  .cook.rotated .c-large { padding:10px; font-size:17px; }
}
.choice-row { display:flex; align-items:center; gap:10px; padding:5px 4px; border-radius:10px; cursor:pointer; }
.home-row { display:flex; align-items:center; gap:6px; }
.home-row > .choice-row { flex:1; }
.choice-row:hover { background: var(--ef-surface); }
.choice-row input { width:20px; height:20px; accent-color: var(--ef-accent); flex:none; }
.choice-text { flex:1; }
.choice-row input:not(:checked) + .choice-text { opacity:.45; text-decoration: line-through; }
.manual-row { grid-template-columns:auto 1fr auto; padding:8px 14px 8px 8px; }
.empty-image { display:grid; place-items:center; font-size:20px; color: var(--ef-muted); background: var(--ef-surface2); }
.small-grid { grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); }
.servings { display:inline-flex; align-items:center; gap:8px; }
.p-number { min-width:96px; text-align:center; font-weight:650; }
.i-head { justify-content:space-between; margin-top:6px; } .i-head h4 { margin:0; }
.notes { display:flex; flex-direction:column; gap:8px; width:100%; max-width:42em; }
.note { padding:8px 12px; border-radius:12px; background-color: var(--ef-glass); border:.5px solid var(--ef-glass-edge); }
.note-text { white-space:pre-wrap; margin-top:2px; }
.c-ingr-head { font-size:13px; font-weight:700; letter-spacing:.05em; text-transform:uppercase; color: var(--ef-muted); margin-bottom:6px; }
li.i-group { list-style:none; margin:10px 0 2px; font-weight:700; opacity:.85; }
li.i-group:first-child { margin-top:0; }
.new-ai { margin-top:10px; }
.ai-proposal { margin-top:10px; }
.ai-proposal img { display:block; width:100%; max-width:480px; border-radius:14px; margin-bottom:10px; }
.c-ingr ul { padding-left:0; }      /* the dots stand in the box's own left padding, headings and lines below “All ingredients” */
.c-ingr li.now { color: var(--ef-accent); font-weight:650; }
.c-made-list { margin-top:8px; }
.retailer-bar { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin:8px 0; }
.retailer-bar:empty { display:none; }
.retailer-note { padding:10px 12px; border-radius:12px; background: color-mix(in srgb, var(--ef-accent) 14%, transparent); margin-bottom:10px; }
.retailer-result { list-style:none; padding:0; margin:8px 0; }
.retailer-result li { display:flex; gap:8px; align-items:baseline; flex-wrap:wrap; padding:4px 0; }
.retailer-result .r-mark { width:1.2em; text-align:center; font-weight:700; }
.retailer-result .r-not_found { opacity:.7; } .retailer-result .r-unclear .r-mark { color:#FF9F0A; }
.retailer-result .chip.warn { font-size:11px; padding:1px 7px; border-radius:999px; background: color-mix(in srgb, #FF9F0A 25%, transparent); }
.person-choice .seg.install { color: var(--ef-accent); text-decoration:none; border:.5px solid var(--ef-accent); }
.person-choice .seg.off { opacity:.45; }
.c-made { all:unset; cursor:pointer; color: var(--ef-accent); text-decoration: underline dotted; text-underline-offset:3px; }
.c-made:focus-visible { outline:2px solid var(--ef-accent); outline-offset:2px; border-radius:4px; }
.c-sheet .notes { margin-top:6px; }
.bm-link { cursor:grab; }
.bm-code { font-family: ui-monospace, Consolas, monospace; font-size:11px; }
.calendar { display:grid; grid-template-columns: repeat(auto-fit, minmax(104px, 1fr)); gap:10px; }
@supports (container-type: inline-size) { .calendar.seven { grid-template-columns: repeat(7, minmax(0, 1fr)); } }   /* (else it could not get narrow) */
.calendar .kname { -webkit-hyphens:auto; hyphens:auto; overflow-wrap:anywhere; }
.c-day { position:relative; display:flex; flex-direction:column; gap:6px; padding:8px; border-radius:18px;
  background-color: var(--ef-glass); background-image: var(--ef-sheen); border:.5px solid var(--ef-glass-edge); box-shadow: var(--ef-gloss);
  transition: transform .15s, background-color .2s; min-width:0; }
.c-day:hover { background-color: var(--ef-glass2); } .c-day:active { transform: scale(.98); }
.c-day.today { border-color: rgba(255,159,10,.6); box-shadow: var(--ef-gloss), 0 0 0 1.5px rgba(255,159,10,.55); }
.c-day-head { display:flex; align-items:baseline; justify-content:space-between; gap:4px; padding:0 2px; }
.c-day-head b { font-size:13px; text-transform:capitalize; } .c-day-head span { font-size:12px; color: var(--ef-muted); }
.c-day.today .c-day-head b { color: var(--ef-today); }
.c-image { position:relative; width:100%; aspect-ratio: 1/1; border-radius:12px; overflow:hidden; display:grid; place-items:center;
  background: linear-gradient(135deg, #FFD60A, #FF9500); }
.c-image img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
.c-image .placeholder { font-size:26px; }
.c-image.empty-image { background: var(--ef-surface2); color: var(--ef-muted); font-size:22px; }
.c-day .kname { font-size:13px; font-weight:650; line-height:1.25; padding:0 2px; display:-webkit-box; -webkit-line-clamp:3; -webkit-box-orient:vertical; overflow:hidden; text-align:left; }
.c-day.free .kname { color: var(--ef-muted); font-weight:500; font-style:italic; }
.c-status { position:absolute; top:40px; right:14px; font-size:12px; padding:2px 6px; border-radius:999px; background: rgba(0,0,0,.45); color:#fff; }
.g-calendar { gap:12px; }
.image-slot { display:flex; flex-direction:column; gap:8px; }
.image-field .row .input { flex:1 1 260px; }
.g-tv { position:relative; padding: 2.2vw 2.6vw; gap: 1.6vw; border-radius: 0; background: radial-gradient(120% 120% at 0% 0%, #2a2a32, #0b0b10 70%); color:#f2f2f7; overflow:hidden; }
.tv-head { display:flex; align-items:baseline; gap: 1.4vw; }
.tvtitel { font-size: 3vw; font-weight:800; letter-spacing:-.02em; }
.tv-time { font-size: 1.6vw; color: rgba(235,235,245,.65); }
.tv-who { margin-left:auto; font-size: 1.3vw; padding:.4vw 1vw; border-radius:999px; background: rgba(10,132,255,.25); border:.5px solid rgba(10,132,255,.5); }
.tv-calendar { grid-template-columns: repeat(auto-fit, minmax(10vw, 1fr)); gap: 1vw; }
.tv-calendar .c-day { padding: .8vw; border-radius: 1.4vw; gap:.6vw; transition: transform .35s cubic-bezier(.2,.8,.2,1), box-shadow .35s; }
.tv-calendar .c-day-head b { font-size: 1.25vw; } .tv-calendar .c-day-head span { font-size: 1vw; }
.tv-calendar .kname { font-size: 1.25vw; -webkit-line-clamp: 3; }
.tv-calendar .c-image { border-radius: 1vw; }
.tv-calendar .c-day.focus { transform: scale(1.06); box-shadow: 0 0 0 .3vw var(--ef-accent), 0 1.5vw 3vw rgba(0,0,0,.45); z-index:1; }
.tvstatus { font-size: 1vw; color: rgba(235,235,245,.7); padding: 0 .2vw; }
.tv-recipe { position:absolute; left: 6vw; right: 6vw; bottom: 3vw; display:flex; gap: 2vw; padding: 1.6vw; border-radius: 2vw;
  background: rgba(28,28,30,.78); -webkit-backdrop-filter: blur(30px) saturate(180%); backdrop-filter: blur(30px) saturate(180%);
  border:.5px solid rgba(255,255,255,.18); box-shadow: inset 0 1px 0 rgba(255,255,255,.18), 0 2vw 5vw rgba(0,0,0,.55); animation: tvrein .35s ease-out; }
@keyframes tvrein { from { transform: translateY(2vw); opacity:0; } to { transform:none; opacity:1; } }
.tv-image { position:relative; flex: 0 0 34vw; aspect-ratio: 16/10; border-radius: 1.4vw; overflow:hidden; display:grid; place-items:center; background: linear-gradient(135deg,#FFD60A,#FF9500); }
.tv-image img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
.tvtext { flex:1; min-width:0; display:flex; flex-direction:column; gap:.6vw; }
.tv-rtitle { font-size: 2.4vw; font-weight:800; line-height:1.15; }
.tvmeta, .tvtext .warning { font-size: 1.2vw; } .tvmeta { color: rgba(235,235,245,.7); }
.tvtext ul { margin:0; padding-left: 1.4vw; columns: 2; column-gap: 2vw; font-size: 1.2vw; line-height: 1.5; }
.tvbanner .row { justify-content:space-between; }
textarea.input.editor { min-height:8em; font-size:14px; line-height:1.5; }
textarea.input.link-field { flex:1; min-height:0; resize:none; overflow-y:hidden; text-overflow:ellipsis; line-height:1.45; white-space:pre-wrap; word-break:break-all; }
textarea.input.link-field.on { min-height:9.5em; resize:vertical; overflow-y:auto; }
textarea.input.link-field::placeholder { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.link-row { align-items:flex-start; }
.button.help { font-weight:700; font-size:16px; }
.link-row .fold { width:40px; height:40px; font-size:17px; line-height:1; flex:none; }
[draggable="true"] { cursor:grab; }
.pulling { opacity:.45; }
.target { box-shadow: inset 0 0 0 2px var(--ef-accent), 0 0 0 3px rgba(10,132,255,.25) !important; }
.empty { margin:auto; color: var(--ef-muted); text-align:center; }
/* dialog */
.level .hg { position:fixed; inset:0; z-index:10; background: rgba(0,0,0,.5); display:grid; place-items:center; padding:16px;
  overscroll-behavior:contain; }
.dialog:focus, .cook:focus { outline:none; }
.dialog { width:min(620px, 100%); max-height:90vh; display:flex; flex-direction:column; border-radius:22px; overflow:hidden;
  background: var(--card-background-color, #1c1c1e); color: var(--ef-text); box-shadow: 0 20px 60px rgba(0,0,0,.5); font-family: var(--ef-font); }
.f-head { display:flex; align-items:center; justify-content:space-between; padding:14px 18px; border-bottom:.5px solid var(--ef-line); font-size:17px; }
.closed { font-size:18px; color: var(--ef-muted); padding:2px 6px; }
.f-content { overflow:auto; padding:16px 18px 20px; display:flex; flex-direction:column; gap:10px; font-size:14.5px;
  min-height:0; overscroll-behavior:contain; -webkit-overflow-scrolling:touch; }   /* iPad: scrolls inside the dialog, not the page behind */
.f-content > * { flex-shrink:0; }
.f-content h3 { margin:0; }
.f-content .news-head { margin:6px 0 -4px; font-size:14px; }
.f-content ul, .f-content ol { margin:0; padding-left:20px; line-height:1.55; }
.input { box-sizing:border-box; width:100%; flex:1; min-width:0; padding:10px 12px; border-radius:12px; border:1px solid var(--ef-line);
  background: var(--ef-surface); color:inherit; font:inherit; }
textarea.input { resize:vertical; flex:none; min-height:5.5em; }   /* otherwise the column squeezes the field into a line */
select.input option, select.input optgroup { color:#1c1c1e; background-color:#fff; }   /* native dropdown: always readable */
.list { display:flex; flex-direction:column; gap:6px; }
.line { padding:6px; border-radius:12px; } .line:hover { background: var(--ef-surface); }
.plan-row { display:grid; grid-template-columns: 130px 1fr; align-items:center; gap:8px; }
.p-name { font-size:13px; font-weight:600; text-transform:capitalize; }
.section { font-weight:700; font-size:12px; text-transform:uppercase; letter-spacing:.05em; color: var(--ef-muted); margin-top:6px; }
.item { padding-left:8px; }
.chips { display:flex; flex-wrap:wrap; gap:6px; }
.chip { padding:6px 11px; border-radius:999px; background: var(--ef-surface2); font-size:13.5px; }
.chip.on { background: rgba(48,209,88,.3); }
.filter-bar { display:flex; gap:6px; overflow-x:auto; padding:2px 1px 4px; scrollbar-width:none; -webkit-overflow-scrolling:touch; flex:none; }
.filter-bar::-webkit-scrollbar { display:none; }
.hints { border-radius:16px; padding:8px 14px; font-size:14px; background: color-mix(in srgb, #FF9F0A 14%, transparent); border:.5px solid color-mix(in srgb, #FF9F0A 40%, transparent); }
.hints > summary { cursor:pointer; font-weight:600; list-style-position:inside; }
.hints ul { margin:6px 0 2px; padding-left:20px; line-height:1.5; }
.badge { position:relative; }
.badge .day-hint { position:absolute; top:-6px; right:-6px; font-size:12px; line-height:1; color:#FF9F0A; }
.hero-day .day-hint { color:#FFB340; font-size:14px; }
.filter-bar.more { -webkit-mask-image: linear-gradient(to right, #000 calc(100% - 40px), transparent); mask-image: linear-gradient(to right, #000 calc(100% - 40px), transparent); }
/* recipes: the sort segment never wraps (0.9.2) */
.sort-seg { flex-wrap:nowrap; flex:none; } .sort-seg .seg { white-space:nowrap; }
.f-content > .sort-seg { display:flex; } .f-content > .sort-seg .seg { flex:1 1 0; min-width:0; text-align:center; }
@media (max-width: 600px) {
  .recipe-page > .row { flex-wrap:wrap; } .recipe-page > .row > .input { flex:1 1 100%; min-width:0; }
  .sort-seg { display:flex; width:100%; box-sizing:border-box; } .sort-seg .seg { flex:1 1 0; min-width:0; padding:7px 4px; text-align:center; }
}
.filter-chip { flex:none; white-space:nowrap; border:.5px solid var(--ef-glass-edge, transparent); color:inherit; cursor:pointer; font:inherit; font-size:13.5px; }
.filter-chip.on { background: rgba(10,132,255,.38); border-color: rgba(10,132,255,.7); }
.filter-hint { min-height:1.2em; opacity:.75; }
.f-content:has(> .shop-bottom) { padding-bottom:0; }
.shop-bottom { position:sticky; bottom:0; margin:6px -18px 0; padding:10px 18px 14px; z-index:2;
  background: rgba(28,28,30,.97); -webkit-backdrop-filter: blur(20px); backdrop-filter: blur(20px); border-top:.5px solid var(--ef-line); }
@media (prefers-color-scheme: light) { .shop-bottom { background: rgba(255,255,255,.97); } }
.shop-bottom:empty { display:none; }
.choice-text { display:flex; flex-direction:column; flex:1; min-width:0; }
.choice-for { font-size:12px; opacity:.6; text-decoration:none; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.filter-tags { display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin:4px 0 8px; }
.filter-form { display:flex; flex-direction:column; gap:8px; }
.filter-form .admin-choice { flex-wrap:nowrap; } .filter-form .admin-choice .small { flex:1; min-width:0; }
.filter-tags:empty { display:none; }
.filter-row { align-items:center; } .filter-row .text { flex:1; min-width:0; }
.filter-buttons { display:grid; grid-template-columns: repeat(4, 40px); gap:4px; flex:none; }
.filter-buttons .button { padding:6px 0; text-align:center; }
.log { margin:0; max-height:220px; overflow:auto; font-size:12px; background: var(--ef-surface); padding:8px 10px; border-radius:10px; white-space:pre-wrap; }
.toast { position:fixed; left:50%; bottom:calc(24px + env(safe-area-inset-bottom, 0px)); transform:translateX(-50%);
  z-index:31; padding:10px 16px; font-family: var(--ef-font); border-radius:14px; background: rgba(40,40,42,.95);
  color:#fff; font-size:14px; line-height:1.35; text-align:center; box-shadow: 0 8px 30px rgba(0,0,0,.4);
  width:max-content; max-width:min(90vw, 420px); box-sizing:border-box; overflow-wrap:anywhere; }
[data-busy] { opacity:.6; cursor:progress; }
.step-tip { margin-top:8px; font-size:14px; }
.step-tip summary { cursor:pointer; display:inline-block; padding:3px 10px; border-radius:999px; background: var(--ef-surface);
  font-weight:600; list-style:none; }
.step-tip summary::-webkit-details-marker { display:none; }
.step-tip[open] summary { margin-bottom:6px; }
.step-tip > div { opacity:.85; line-height:1.4; }
/* the spinner lies over the button and takes no room: round icon buttons and chips keep their size
   (the button keeps its place for the spinner: see the end of the styles) */
[data-busy]::after { content:""; position:absolute; top:50%; left:50%; width:.9em; height:.9em; margin:-.45em 0 0 -.45em;
  border:2px solid currentColor; border-right-color:transparent; border-radius:50%; animation: fooodie-spin .8s linear infinite; }
@keyframes fooodie-spin { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) { [data-busy]::after { animation:none; border-right-color:currentColor; opacity:.5; } }
/* above the buttons of cooking mode; a tap goes through to what lies below */
.level:has(.cook) ~ .toast { bottom:calc(104px + env(safe-area-inset-bottom, 0px)); pointer-events:none; }
.toast.red { background: rgba(160,30,30,.95); }
.f-buttons { gap:8px; flex-wrap:nowrap; }
.f-bar { display:flex; flex-direction:column; gap:6px; margin:4px 0 6px; }
.f-track { height:8px; border-radius:999px; background: rgba(120,120,128,.24); overflow:hidden; }
.f-fill { height:100%; width:0; border-radius:inherit; background: linear-gradient(90deg, var(--ef-accent, #0A84FF), color-mix(in srgb, var(--ef-accent, #0A84FF) 45%, #5E5CE6)); transition: width .5s linear; }
.f-bar.green .f-fill { background: linear-gradient(90deg, #30D158, #34C759); }
.f-bar.red .f-fill { background: linear-gradient(90deg, #FF453A, #FF375F); }
.f-text { font-size:13px; color: var(--ef-muted); }
.mini-pill { position:fixed; right:20px; bottom:20px; z-index:15; width:min(300px, calc(100vw - 40px)); box-sizing:border-box; padding:12px 14px;
  border-radius:18px; display:flex; flex-direction:column; gap:6px; background: rgba(40,40,42,.72); color: var(--ef-text, #fff);
  border:.5px solid rgba(255,255,255,.14); box-shadow: 0 10px 34px rgba(0,0,0,.45);
  -webkit-backdrop-filter: blur(30px) saturate(180%); backdrop-filter: blur(30px) saturate(180%); font-family: var(--ef-font); font-size:14px; cursor:pointer; }
.mini-pill .f-bar { margin:0; }
/* ---------- Liquid Glass (like the other Apple cards): translucent, glass edge, light edge.
   Real blur only on large areas (card, today bubble, dialogs) – spares the TV. */
:host { --ef-glass: var(--apple-glanz-top, rgba(255,255,255,.075)); --ef-glass2: color-mix(in srgb, var(--primary-text-color, #fff) 13%, transparent); --ef-glass-edge: var(--apple-glas-rand, rgba(255,255,255,.14));
  --ef-gloss: inset 0 1px 0 rgba(255,255,255,.22), inset 0 -1px 0 rgba(0,0,0,.10);
  --ef-shadow: 0 1px 2px rgba(0,0,0,.18), 0 8px 24px rgba(0,0,0,.18);
  --ef-sheen: linear-gradient(180deg, rgba(255,255,255,.12) 0%, rgba(255,255,255,.03) 38%, rgba(255,255,255,0) 60%); }
.card { -webkit-backdrop-filter: blur(24px) saturate(180%); backdrop-filter: blur(24px) saturate(180%);
  box-shadow: var(--apple-glas-schatten, var(--ha-card-box-shadow, var(--ef-shadow)), inset 0 1px 0 rgba(255,255,255,.10)); }
.entry, .detail, .tile, .suggestion, .banner, .hint, .nothing, .hero.free, .toggle, .log {
  background-color: var(--ef-glass); background-image: var(--ef-sheen); border:.5px solid var(--ef-glass-edge); box-shadow: var(--ef-gloss); }
.entry:hover, .tile:hover { background-color: var(--ef-glass2); }
.entry.active { background-color: var(--ef-glass2); box-shadow: var(--ef-gloss), 0 0 0 2px var(--ef-accent); }
.detail .suggestion { background-color: color-mix(in srgb, var(--primary-text-color, #fff) 6%, transparent); }
.suggestion.winner { box-shadow: var(--ef-gloss), inset 0 0 0 1.5px rgba(48,209,88,.65); }
.banner { background-color: rgba(10,132,255,.16); border-color: rgba(10,132,255,.42); }
.hint { background-color: rgba(255,159,10,.16); border-color: rgba(255,159,10,.38); }
.button, .vote, .chip, .seg.on, .closed {
  background-color: var(--ef-glass2); background-image: var(--ef-sheen); border:.5px solid var(--ef-glass-edge);
  box-shadow: var(--ef-gloss), 0 1px 3px rgba(0,0,0,.15); }
.button:hover, .vote:hover, .chip:hover { background-color: color-mix(in srgb, var(--primary-text-color, #fff) 20%, transparent); }
.button.blue, .vote.on { background-color: var(--ef-accent); color:#fff; border-color: rgba(255,255,255,.35);
  background-image: linear-gradient(180deg, rgba(255,255,255,.28), rgba(255,255,255,0) 55%); box-shadow: var(--ef-gloss), 0 4px 14px rgba(10,132,255,.35); }
.button.yellow { background-color: rgba(255,159,10,.30); border-color: rgba(255,159,10,.5); }
.f-content.swipe { align-items:center; gap:12px; overflow:hidden; }
.w-counter { align-self:stretch; text-align:center; }
.w-stack { position:relative; width:min(360px, 100%); min-height:440px; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:8px; text-align:center; }
.w-card { position:relative; width:100%; border-radius:24px; overflow:hidden; touch-action:none; user-select:none; cursor:grab;
  background: var(--ef-surface2, rgba(44,44,46,.9)); border:.5px solid var(--ef-glass-edge, rgba(255,255,255,.14));
  box-shadow: 0 18px 40px rgba(0,0,0,.45); transition: transform .25s ease; }
.w-card.pulling { transition:none; cursor:grabbing; }
.w-card.drops { transition: transform .3s ease-in, opacity .3s; opacity:0; }
.w-image { position:relative; width:100%; aspect-ratio: 4 / 3; overflow:hidden; display:grid; place-items:center; background: linear-gradient(135deg, #FFD60A, #FF9500); pointer-events:none; }
.w-image img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
.w-image .placeholder { font-size:64px; opacity:.7; }
.w-text { padding:14px 16px 16px; text-align:left; display:flex; flex-direction:column; gap:4px; }
.w-day { font-size:12.5px; font-weight:700; letter-spacing:.06em; text-transform:uppercase; color: var(--ef-today); }
.w-title { font-size:21px; font-weight:700; line-height:1.2; }
.w-brand { position:absolute; top:18px; font-size:54px; opacity:0; transition: opacity .12s; pointer-events:none; filter: drop-shadow(0 4px 10px rgba(0,0,0,.5)); }
.w-brand.yes { left:18px; } .w-brand.no { right:18px; } .w-brand.top { left:50%; transform:translateX(-50%); }
.w-buttons { display:flex; gap:18px; align-items:center; justify-content:center; flex-wrap:wrap; }
.w-button { width:62px; height:62px; border-radius:50%; display:grid; place-items:center; font-size:27px; cursor:pointer;
  background: rgba(120,120,128,.22); border:.5px solid rgba(255,255,255,.18); box-shadow: 0 6px 18px rgba(0,0,0,.3); transition: transform .12s; }
.w-button:active { transform: scale(.92); }
.w-button.yes { background: rgba(48,209,88,.28); } .w-button.no { background: rgba(255,69,58,.26); } .w-button.top { width:50px; height:50px; font-size:22px; background: rgba(255,214,10,.24); }
.w-help { text-align:center; } .w-failed[hidden] { display:none; }
.w-done { font-size:64px; }
.hg.top { z-index:12; }
.s-image { margin: 6px 0 10px; border-radius:16px; overflow:hidden; max-width:100%; width:fit-content; background: var(--ef-surface2); }
.s-image img { display:block; max-width:100%; max-height:min(42vh, 420px); width:auto; height:auto; object-fit:contain; }
.s-image.recipe-photo img { max-height:min(30vh, 300px); }
.s-image.small { margin:6px 0 4px; border-radius:10px; }
.s-image.small img { max-height:140px; }
.empty.closed { display:flex; flex-direction:column; align-items:center; gap:8px; text-align:center;
  width:auto; height:auto; padding:20px; border-radius:16px; color: var(--ef-text); }
.i-symbol { font-size:46px; }
.key-new { display:flex; flex-direction:column; gap:10px; }
.key-field { font-family: ui-monospace, Menlo, Consolas, monospace; font-size:13px; }
.sett-row { display:grid; grid-template-columns: minmax(0, 1fr) var(--sett-control, 340px); align-items:center; column-gap:20px; row-gap:6px; padding:7px 0; }
.sett-row > .sett-text { grid-column:1; min-width:0; }
.sett-row > :not(.sett-text) { grid-column:2; min-width:0; width:100%; box-sizing:border-box; }
.sett-row > input[type=checkbox], .sett-row > .toggle { justify-self:start; width:auto; max-width:100%; }
.sett-row > .toggle { overflow-x:auto; scrollbar-width:none; } .sett-row > .toggle::-webkit-scrollbar { display:none; }
.sett-row.wide { grid-template-columns: minmax(0, 1fr); } .sett-row.wide > * { grid-column:1; }
@media (max-width: 640px) { .sett-row { grid-template-columns: minmax(0, 1fr); } .sett-row > :not(.sett-text) { grid-column:1; } }
.gsel { position:relative; display:block; min-width:0; }
.gsel-btn { all:unset; box-sizing:border-box; display:flex; align-items:center; gap:8px; width:100%; min-height:42px; padding:9px 12px 9px 14px; border-radius:14px; cursor:pointer;
  background: color-mix(in srgb, var(--ef-text) 6%, transparent); border:.5px solid var(--ef-glass-edge, var(--ef-line)); box-shadow: inset 0 1px 2px rgba(0,0,0,.15);
  color: var(--ef-text); font: inherit; font-size:14.5px; }
.gsel-btn:focus-visible, .gsel.open .gsel-btn { box-shadow: 0 0 0 3px color-mix(in srgb, var(--ef-accent, #0A84FF) 40%, transparent); border-color: var(--ef-accent, #0A84FF); }
.gsel-btn:disabled { opacity:.5; cursor:default; }
.gsel-label { flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.gsel-chev { flex:none; width:7px; height:7px; margin:0 3px 4px 0; border-right:2px solid currentColor; border-bottom:2px solid currentColor; opacity:.65; transform: rotate(45deg); }
.gsel.open .gsel-chev { transform: translateY(3px) rotate(225deg); }
.gsel.input { padding:0; border:0; background:none; box-shadow:none; }
.gsel-list { position:fixed; z-index:30; overflow:auto; padding:6px; border-radius:16px; outline:none; box-sizing:border-box;
  background: var(--apple-glas-hg, var(--ha-card-background, var(--card-background-color, rgba(28,28,30,.92))));
  -webkit-backdrop-filter: blur(30px) saturate(180%); backdrop-filter: blur(30px) saturate(180%);
  border:.5px solid var(--ef-glass-edge, var(--ef-line)); box-shadow: 0 18px 50px rgba(0,0,0,.45); color: var(--ef-text); font-family: var(--ef-font); font-size:14.5px; }
.gsel-option { padding:9px 12px; border-radius:10px; cursor:pointer; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.gsel-option.active { background: color-mix(in srgb, var(--ef-text) 12%, transparent); }
.gsel-option.on { font-weight:700; } .gsel-option.on::before { content:"✓ "; }
.stepper { display:flex; align-items:center; gap:6px; }
/* number fields in the settings: a compact stepper on the right, also on phones (0.9.2) */
.sett-row > .stepper { width:132px; justify-self:end; gap:4px; }
.sett-row > .stepper .step-btn { width:36px; height:36px; }
.sett-row > .stepper .step-value { flex:1 1 52px; min-width:52px; padding-left:4px; padding-right:4px; }
.sett-row:has(> .stepper) { grid-template-columns: minmax(0, 1fr) 132px; }
.sett-row:has(> .stepper) > .stepper { grid-column:2; }
.stepper .step-value, .sett-row .stepper .step-value { flex:1 1 auto; width:auto; min-width:0; text-align:center; font-variant-numeric: tabular-nums; }
.sett-row > .toggle .seg { white-space:nowrap; flex:none; }
.sett-row.wide > .toggle { flex-wrap:wrap; overflow-x:visible; border-radius:18px; }
@media (max-width: 640px) { .sett-row > .toggle { flex-wrap:wrap; overflow-x:visible; border-radius:18px; } }   /* on a phone no choice scrolls sideways */   /* a long choice wraps on a phone instead of being cut off */
.step-btn { all:unset; flex:none; width:40px; height:40px; border-radius:12px; display:grid; place-items:center; cursor:pointer; font-size:18px; font-weight:700;
  background: color-mix(in srgb, var(--ef-text) 8%, transparent); border:.5px solid var(--ef-glass-edge, var(--ef-line)); color: var(--ef-text); }
.step-btn:hover:not(:disabled) { background: color-mix(in srgb, var(--ef-text) 14%, transparent); }
.step-btn:focus-visible { box-shadow: 0 0 0 3px color-mix(in srgb, var(--ef-accent, #0A84FF) 40%, transparent); }
.step-btn:disabled { opacity:.35; cursor:default; }
.entity-field { display:flex; flex-direction:column; gap:6px; } .entity-field > * { flex:none; } .entity-field > [hidden] { display:none !important; }
.ha-ai-box > * { flex:none; }
.sett-text { flex:1 1 220px; min-width:200px; font-size:14px; }
.sett-note { display:block; margin-top:2px; font-size:13px; line-height:1.35; opacity:.72; }
/* settings as grouped boxes: one box per part, a fine line between two settings, the same height for every line */
.sett-dialog .sett-group { background: rgba(127,127,127,.10); border-radius:14px; padding:0 14px; gap:0; }
.sett-dialog .f-content h4 { font-size:15px; font-weight:700; margin:20px 2px 4px; }   /* below a part heading, not above it (beats the general .f-content h4 further down) */
.sett-dialog .sett-group > .sett-row { padding:11px 0; }
.sett-dialog .sett-group > .sett-row + .sett-row { border-top:1px solid rgba(127,127,127,.2); }
/* a switch or a number: in the label's line at the right edge – on a phone too */
.sett-row.inline, .sett-row.inline:has(> .stepper) { grid-template-columns: minmax(0, 1fr) auto; }
.sett-row.inline > :not(.sett-text) { grid-column:2; justify-self:end; }
.sett-part { margin-bottom:18px; } .sett-part-head { margin:4px 0 8px 4px; font-size:13px; font-weight:600; text-transform:uppercase; letter-spacing:.04em; opacity:.7; }
.sett-dialog [hidden] { display:none !important; }
.phone-row.off > span:first-child { opacity:.5; }
.sett-more-toggle { display:block; margin:4px auto 10px; }
.sett-back-row { display:flex; flex-direction:column; align-items:flex-start; gap:6px; margin:0 0 14px; } .sett-area-head { margin:0; font-size:20px; }
.phone-row.vol-row { grid-template-columns: minmax(0, 1fr) auto; row-gap:4px; padding:6px 0; }
.phone-row.vol-row > .switch { justify-self:end; } .phone-row.vol-row > input[type=range] { grid-column:1; width:100%; } .phone-row.vol-row > .small { grid-column:2; justify-self:end; }
.sett-areas { padding:0; } .sett-area { display:flex; align-items:center; gap:12px; width:100%; min-height:52px; padding:0 14px; border:0; background:none;
  color:inherit; font:inherit; font-size:16px; text-align:left; cursor:pointer; }
.sett-area + .sett-area { border-top:1px solid rgba(127,127,127,.2); }
.sett-area-icon { width:26px; text-align:center; font-size:18px; } .sett-area-name { flex:1; } .sett-area-go { opacity:.5; font-size:20px; }
.sett-row .input { flex:none; }
.sett-list { min-height:3em !important; }
.switch { width:46px; height:26px; accent-color: var(--ef-accent); }
.stars { display:inline-flex; gap:2px; }
.star { font-size:22px; line-height:1; padding:2px 3px; color: var(--ef-muted); cursor:pointer; }
.star.on { color:#FFD60A; }
.rate { align-items:center; flex-wrap:wrap; gap:10px; margin-top:6px; }
.sett-row.wide { flex-wrap:wrap; } .sett-row.wide .sett-text { flex-basis:100%; }
.phone-list { display:flex; flex-direction:column; gap:6px; width:100%; }
.phone-row { display:flex; align-items:center; justify-content:space-between; gap:10px; }
.phone-row { display:grid; grid-template-columns: minmax(0, 1fr) var(--sett-control, 340px); column-gap:20px; padding:3px 0; }
@media (max-width: 640px) { .phone-row { grid-template-columns: minmax(0, 1fr) minmax(0, 1.2fr); } }
.mealie { display:flex; flex-direction:column; gap:8px; }
.ingredient-list { display:flex; flex-direction:column; gap:6px; margin:6px 0; }
.ingredient-row { display:flex; align-items:center; gap:6px; }
.ingredient-row .input { flex:1; }
.ingredient-row .g-away { background:none; border:0; color:var(--ef-muted, #999); font-size:16px; cursor:pointer; padding:4px 8px; }
.editor-help { margin:-2px 0 6px; opacity:.8; }
.classification { gap:6px; flex-wrap:wrap; margin:6px 0; align-items:center; }
.menu-row { font-size:12px; opacity:.75; margin-top:2px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.notices { display:contents; }
.menu { margin:10px 0 6px; } .menu h4 { margin:0 0 6px; }
.menu .course { display:flex; align-items:center; gap:8px; padding:6px 10px; margin:4px 0; border-radius:12px; background:var(--ef-surface, rgba(127,127,127,.12)); }
.menu .g-name { flex:1; text-align:left; background:none; border:0; color:inherit; font:inherit; padding:0; cursor:pointer; }
.menu span.g-name { cursor:default; }
.menu .g-away { background:none; border:0; color:var(--ef-muted, #999); font-size:15px; cursor:pointer; padding:2px 6px; }
.course-buttons { gap:6px; flex-wrap:wrap; margin-top:6px; }
.course-list { display:flex; flex-direction:column; gap:6px; margin-top:10px; }
.course-hits { display:flex; align-items:center; gap:10px; text-align:left; padding:6px; border-radius:12px; border:0; background:rgba(127,127,127,.10); color:inherit; font:inherit; cursor:pointer; }
.course-hits.fits { background:rgba(10,132,255,.14); }
.course-hits .mini, .menu .mini { flex:none; }
.ready-sides { display:grid; grid-template-columns:repeat(auto-fill, minmax(140px, 1fr)); gap:8px; margin-top:10px; }
.ready-sides:empty { display:none; }
.ready-sides .button { min-height:44px; padding:8px 10px; text-align:left; white-space:normal; overflow-wrap:anywhere; }
.classification select.input { width:auto; padding:4px 8px; }
.warning { font-size:12.5px; color:#FF9F0A; margin-top:2px; }
.notices .confirm { margin: 6px 0 10px; } .notices .confirm .button { white-space: normal; }
li.allergy, .step-allergy { color:#FF6961; font-weight:600; } li.dislike { color: var(--ef-muted); }
li .brand { font-size:12px; font-weight:500; }
.cook .brand, .cook > .warning, .tvtext .brand { font-size:inherit; }     /* read from a distance: as large as the text */
.duplicate { border:.5px solid var(--ef-line); border-radius:14px; padding:8px 10px; margin-bottom:10px; display:flex; flex-direction:column; gap:4px; }
.button.small { padding:4px 10px; font-size:12.5px; }
.button.fixed.on { background-color: rgba(255,159,10,.30); border-color: rgba(255,159,10,.55); }
.admin-choice { align-items:center; gap:8px; }
.help-language { align-items:center; gap:12px; margin-bottom:6px; } .help-language > span { font-weight:600; min-width:6.5em; } .help-language .lang-choice { flex:0 1 240px; min-width:0; }
.button.red { background-color: rgba(255,69,58,.32); border-color: rgba(255,69,58,.55); color:#fff; }
.chip.on { background-color: rgba(48,209,88,.32); border-color: rgba(48,209,88,.55); }
.seg { border:.5px solid transparent; }
.closed { border-radius:999px; width:30px; height:30px; display:grid; place-items:center; padding:0; font-size:15px; }
.input { background: rgba(255,255,255,.06); border:.5px solid var(--ef-glass-edge); box-shadow: inset 0 1px 2px rgba(0,0,0,.15); }
/* today tile: text in a floating glass bubble above the picture */
.hero { box-shadow: var(--ef-shadow); border:.5px solid var(--ef-glass-edge); }
.hero:not(.free) .about { margin:10px; width:calc(100% - 20px); box-sizing:border-box; padding:12px 16px 14px; border-radius:18px;
  /* darker glass (0.9.2): white text stays ≥ 4.5:1 even on a white photo (16·.66 + 255·.34 ≈ 97 → 5.9:1) */
  background: rgba(16,16,18,.66); background-image: none; border:.5px solid rgba(255,255,255,.22);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.22), 0 8px 24px rgba(0,0,0,.25);
  -webkit-backdrop-filter: blur(18px) saturate(140%) brightness(.85); backdrop-filter: blur(18px) saturate(140%) brightness(.85); }
.hero.active { box-shadow: var(--ef-shadow), 0 0 0 3px var(--ef-accent); }
.hero:not(.free) .hero-day b { color:#FFD27A; text-shadow: 0 1px 6px rgba(0,0,0,.35); }
.image, .mini, .detail-image, .tile-image { box-shadow: inset 0 0 0 .5px rgba(255,255,255,.25); }
/* dialog: glass */
.level .hg { -webkit-backdrop-filter: blur(6px); backdrop-filter: blur(6px); background: rgba(0,0,0,.35); }
.dialog { background: var(--apple-glas-hg, var(--ha-card-background, var(--card-background-color, rgba(28,28,30,.72))));
  -webkit-backdrop-filter: blur(30px) saturate(180%); backdrop-filter: blur(30px) saturate(180%);
  border:.5px solid var(--ef-glass-edge); box-shadow: inset 0 1px 0 rgba(255,255,255,.14), 0 24px 70px rgba(0,0,0,.45); border-radius:28px; }
.toast { -webkit-backdrop-filter: blur(20px) saturate(180%); backdrop-filter: blur(20px) saturate(180%); background: rgba(40,40,42,.72);
  border:.5px solid rgba(255,255,255,.18); box-shadow: inset 0 1px 0 rgba(255,255,255,.18), 0 10px 30px rgba(0,0,0,.35); border-radius:999px; }
.toast.red { background: rgba(160,30,30,.78); }

/* ---------- pantry: overview, expiring-soon shelf, section shelves with glass tiles ---------- */
.vr { display:flex; flex-direction:column; gap:14px; }
.vr-head { display:grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap:12px; }
.vr-number { all:unset; box-sizing:border-box; cursor:pointer; padding:14px 16px; border-radius:20px; display:flex; flex-direction:column; gap:2px;
  background-color: var(--ef-glass); background-image: linear-gradient(160deg, color-mix(in srgb, var(--vf) 26%, transparent), transparent 70%), var(--ef-sheen);
  border:.5px solid var(--ef-glass-edge); box-shadow: var(--ef-gloss), var(--ef-shadow); transition: transform .15s, box-shadow .2s; }
.vr-number b { font-size:34px; font-weight:800; line-height:1; color: var(--vf); letter-spacing:-.02em; }
.vr-number span { font-size:13px; color: var(--ef-muted); }
.vr-number:active { transform: scale(.97); }
.vr-number.on { box-shadow: var(--ef-gloss), 0 0 0 2px var(--vf), var(--ef-shadow); }
.vr-actions { display:grid; grid-template-columns: 2fr 1fr 1fr; gap:10px; }
.vr-scan, .vr-side { all:unset; box-sizing:border-box; cursor:pointer; border-radius:18px; border:.5px solid var(--ef-glass-edge); transition: transform .12s; }
.vr-scan:active, .vr-side:active { transform: scale(.97); }
.vr-scan { display:flex; align-items:center; gap:12px; padding:12px 16px; color:#fff;
  background: linear-gradient(180deg, rgba(255,255,255,.28), rgba(255,255,255,0) 55%), linear-gradient(135deg, var(--ef-accent, #0A84FF), color-mix(in srgb, var(--ef-accent, #0A84FF) 45%, #5E5CE6));
  box-shadow: inset 0 1px 0 rgba(255,255,255,.45), 0 8px 22px color-mix(in srgb, var(--ef-accent, #0A84FF) 35%, transparent); }
.vr-ic { font-size:26px; width:44px; height:44px; border-radius:14px; display:grid; place-items:center; background: rgba(255,255,255,.2); box-shadow: inset 0 1px 0 rgba(255,255,255,.4); }
.vr-tx { display:flex; flex-direction:column; min-width:0; } .vr-tx b { font-size:16px; } .vr-tx small { font-size:12px; opacity:.85; }
.vr-side { display:grid; place-items:center; padding:12px; font-size:14px; font-weight:600; text-align:center;
  background-color: var(--ef-glass2); background-image: var(--ef-sheen); box-shadow: var(--ef-gloss); }
.vr-hint { display:flex; flex-direction:column; gap:8px; padding:14px 16px; border-radius:18px; background-color: rgba(255,159,10,.14); border:.5px solid rgba(255,159,10,.45); box-shadow: var(--ef-gloss); }
.vr-title { font-size:17px; font-weight:700; margin:4px 2px -4px; }
.vr-soon { display:grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap:10px; }
.vr-soon-k { all:unset; box-sizing:border-box; cursor:pointer; padding:12px; border-radius:18px; display:flex; flex-direction:column; gap:4px;
  background-color: var(--ef-glass); background-image: linear-gradient(180deg, color-mix(in srgb, var(--vf) 22%, transparent), transparent 75%), var(--ef-sheen);
  border:.5px solid color-mix(in srgb, var(--vf) 55%, transparent); box-shadow: var(--ef-gloss), var(--ef-shadow); }
.vr-soon-k b { width:38px; height:38px; border-radius:50%; display:grid; place-items:center; font-size:18px; color:#fff; background: var(--vf);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.45), 0 4px 12px color-mix(in srgb, var(--vf) 45%, transparent); }
.vr-bn { font-size:14.5px; font-weight:650; line-height:1.2; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; }
.vr-soon-k small { font-size:12px; color: var(--ef-muted); }
.vr-search { width:100%; box-sizing:border-box; border-radius:14px; padding:11px 14px; }
.vr-shelves { display:flex; flex-direction:column; gap:16px; }
.vr-shelf { display:flex; flex-direction:column; gap:10px; }
.vr-rhead { display:flex; align-items:center; gap:8px; } .vr-rhead b { font-size:16px; } .vr-rhead .small { margin-left:auto; }
.vr-ric { width:30px; height:30px; border-radius:10px; display:grid; place-items:center; font-size:17px; background-color: var(--ef-glass2); box-shadow: var(--ef-gloss); }
.vr-raster { display:grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap:10px; }
.vr-k { position:relative; padding:12px 12px 10px; border-radius:18px; display:flex; flex-direction:column; gap:6px; overflow:hidden;
  background-color: var(--ef-glass); background-image: var(--ef-sheen); border:.5px solid var(--ef-glass-edge); box-shadow: var(--ef-gloss), 0 1px 3px rgba(0,0,0,.12); }
.vr-k.low { border-color: rgba(255,69,58,.6); box-shadow: var(--ef-gloss), 0 0 0 1px rgba(255,69,58,.35); }
.vr-k.empty { opacity:.6; }
.vr-ktop { display:block; min-height:22px; }
/* room for the − and ⚑ buttons only beside the first line: a long name moves below them instead of breaking mid-word */
.vr-ktop::before { content:""; float:right; width:62px; height:30px; }
.vr-ktop .vr-brand { display:inline-block; margin-top:4px; }
.vr-kname { font-size:14.5px; font-weight:650; line-height:1.25; min-width:0; max-width:100%; -webkit-hyphens:auto; hyphens:auto; }
.vr-kname.vr-long { overflow-wrap:break-word; }   /* a word too long even for the whole tile may break; a shorter one moves below the buttons */
.vr-brand { font-size:10.5px; font-weight:700; padding:2px 7px; border-radius:999px; background:#FF453A; color:#fff; white-space:nowrap; }
.vr-amount { font-size:20px; font-weight:750; letter-spacing:-.01em; } .vr-amount small { font-size:12px; font-weight:500; color: var(--ef-muted); }
.vr-keep { height:6px; border-radius:3px; background: color-mix(in srgb, var(--ef-text) 12%, transparent); overflow:hidden; }
.vr-keep i { display:block; height:100%; border-radius:3px; background: var(--vf); box-shadow: 0 0 10px color-mix(in srgb, var(--vf) 60%, transparent); transition: width .6s ease; }
.vr-kbottom { display:flex; justify-content:space-between; gap:6px; flex-wrap:wrap; }
.vr-kn { position:absolute; top:8px; right:8px; display:flex; gap:6px; }
.vr-round { all:unset; cursor:pointer; width:28px; height:28px; border-radius:50%; display:grid; place-items:center; font-size:17px; font-weight:700;
  background-color: var(--ef-glass2); border:.5px solid var(--ef-glass-edge); box-shadow: var(--ef-gloss); transition: transform .12s; }
.vr-round:active { transform: scale(.9); }
.vr-min { font-size:13px; }
.vr-empty { display:flex; flex-direction:column; align-items:center; gap:8px; text-align:center; padding:34px 16px; border-radius:22px;
  background-color: var(--ef-glass); background-image: var(--ef-sheen); border:.5px solid var(--ef-glass-edge); }
.vr-empty-image { font-size:54px; }
@media (max-width: 640px) { .vr-actions { grid-template-columns: 1fr 1fr; } .vr-scan { grid-column: 1 / -1; } .vr-number b { font-size:28px; } .vr-raster { grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); } }
@media (max-width: 520px) { .hero-name { font-size:21px; } .plan-row { grid-template-columns: 1fr; } }
/* ====================== redesign 2.0 – Liquid Glass ====================== */
.card { gap:16px; padding:20px; }
.head { padding:2px 2px 0; gap:14px; }
.head-left { display:flex; align-items:center; gap:14px; flex-wrap:wrap; }
.title { font-size:30px; font-weight:800; letter-spacing:-.025em; }
.toggle { padding:3px; border-radius:999px; background-color: color-mix(in srgb, var(--ef-text) 8%, transparent); background-image:none;
  border:.5px solid var(--ef-glass-edge); box-shadow: inset 0 1px 2px rgba(0,0,0,.12); }
.seg { padding:7px 16px; font-size:14px; }
.seg.on { color: var(--ef-text); background-color: color-mix(in srgb, var(--ef-text) 16%, transparent); background-image: var(--ef-sheen);
  box-shadow: var(--ef-gloss), 0 2px 8px rgba(0,0,0,.18); }
.bar { align-items:center; gap:8px; }
.tool { display:inline-flex; align-items:center; gap:2px; padding:4px; border-radius:999px;
  background-color: var(--ef-glass); background-image: var(--ef-sheen); border:.5px solid var(--ef-glass-edge); box-shadow: var(--ef-gloss), var(--ef-shadow); }
.wk { all:unset; cursor:pointer; padding:8px 14px; border-radius:999px; font-size:14px; font-weight:600; white-space:nowrap; transition: background .15s, transform .12s; }
.wk:hover { background-color: color-mix(in srgb, var(--ef-text) 12%, transparent); }
.wk:active { transform: scale(.95); }
.wk.round { width:34px; height:34px; padding:0; display:grid; place-items:center; }
.bar > .button { padding:10px 16px; }
.timeline { padding:6px; border-radius:999px; width:fit-content; max-width:100%;
  background-color: var(--ef-glass); background-image: var(--ef-sheen); border:.5px solid var(--ef-glass-edge); box-shadow: var(--ef-gloss); }
.time-text { font-weight:700; padding:0 6px; }
/* days */
.column { gap:10px; }
.entry.new { grid-template-columns: auto auto 1fr auto; gap:14px; padding:10px 16px 10px 10px; border-radius:22px;
  box-shadow: var(--ef-gloss), 0 2px 10px rgba(0,0,0,.12); }
.entry.new.free { grid-template-columns: auto 1fr auto; padding:10px 16px 10px 10px; }
.entry.new .image { width:76px; height:76px; border-radius:16px; }
.entry.new .name { font-size:16.5px; font-weight:700; line-height:1.25; }
.entry.new .text { display:flex; flex-direction:column; gap:7px; min-width:0; }
.entry.new .none-yet { font-weight:650; color: var(--ef-muted); }
.entry.new .arrow { font-size:20px; color: var(--ef-muted); }
.entry.new .arrow.plus { width:34px; height:34px; border-radius:50%; display:grid; place-items:center; font-size:18px; color: var(--ef-accent);
  background-color: color-mix(in srgb, var(--ef-accent) 16%, transparent); }
.badge { width:52px; height:58px; border-radius:16px; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:1px;
  background-color: color-mix(in srgb, var(--ef-text) 8%, transparent); border:.5px solid var(--ef-glass-edge); box-shadow: var(--ef-gloss); }
.badge span { font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:.04em; color: var(--ef-muted); }
.badge b { font-size:22px; font-weight:800; line-height:1; letter-spacing:-.02em; }
.badge.today { background: linear-gradient(160deg, var(--ef-today, #FF9F0A), #FF375F); color:#fff; border-color: rgba(255,255,255,.35); box-shadow: inset 0 1px 0 rgba(255,255,255,.4), 0 4px 14px rgba(255,55,95,.35); }
.badge.today span { color: rgba(255,255,255,.9); }
.bottom { display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
.status-chip, .number-chip { font-size:12px; font-weight:700; padding:3px 9px; border-radius:999px; white-space:nowrap; border:.5px solid transparent; }
.status-chip.green { background: rgba(48,209,88,.20); color:#30D158; border-color: rgba(48,209,88,.35); }
.status-chip.blue { background: rgba(10,132,255,.20); color:#409CFF; border-color: rgba(10,132,255,.35); }
.status-chip.orange { background: rgba(255,159,10,.20); color:#FF9F0A; border-color: rgba(255,159,10,.35); }
.status-chip.purple { background: rgba(191,90,242,.20); color:#BF5AF2; border-color: rgba(191,90,242,.35); }
.status-chip.red { background: rgba(255,69,58,.20); color:#FF453A; border-color: rgba(255,69,58,.35); }
.status-chip.grey, .number-chip { background: color-mix(in srgb, var(--ef-text) 10%, transparent); color: var(--ef-muted); }
.avatars { display:inline-flex; }
.avatars i { font-style:normal; width:22px; height:22px; border-radius:50%; display:grid; place-items:center; font-size:11px; font-weight:800; color:#fff;
  margin-left:-6px; border:2px solid color-mix(in srgb, var(--ef-text) 25%, transparent); box-shadow: 0 1px 3px rgba(0,0,0,.25); position:relative; }
.avatars i:first-child { margin-left:0; }
.avatars i.star::after { content:"⭐"; position:absolute; font-size:9px; right:-5px; top:-6px; }
/* today large */
.hero { border-radius:26px; min-height:240px; }
.hero:not(.free) .about { border-radius:20px; padding:14px 18px 16px; }
.hero .bottom { margin-top:8px; }
.hero .status-chip.grey, .hero .number-chip { color: rgba(255,255,255,.85); background: rgba(255,255,255,.18); }
.hero .status-chip:not(.grey) { background: rgba(0,0,0,.62); -webkit-backdrop-filter: blur(6px); backdrop-filter: blur(6px); }
.hero .status-chip.green { color:#5BE584; } .hero .status-chip.blue { color:#7AB8FF; } .hero .status-chip.purple { color:#D69BFF; } .hero .status-chip.orange { color:#FFC25C; } .hero .status-chip.red { color:#FF7A70; }
.dialog.wide-dialog { width:min(880px, 100%); }
.sett-window .sett-row { gap:12px; } .sett-window .sett-row > .sett-text { flex:1; min-width:0; }
.person-choice { display:flex; flex-wrap:wrap; gap:6px; justify-content:flex-start; align-content:flex-start; }
.person-choice .seg { min-height:34px; }
.sett-nav { display:flex; flex-wrap:wrap; gap:6px; overflow-x:auto; scrollbar-width:none; padding:4px 18px 12px; margin:0; flex:none; overscroll-behavior-x:contain; }   /* every category visible (wraps); phones: one line, sideways */
.sett-nav::-webkit-scrollbar { display:none; }
.sett-nav .sett-cat { flex:none; white-space:nowrap; }
.hint.sett-variant { margin:0 18px 10px; padding:8px 14px; flex:none; }   /* integration only: lined up with the tabs below, not edge to edge */
.sett-variant > summary { cursor:pointer; } .sett-variant > div { margin-top:6px; line-height:1.45; }
.dialog.sett-dialog { width:min(720px, calc(100vw - 32px)); min-width:0; height:min(80vh, 720px); max-height:min(80vh, 720px); align-self:start; margin-top:max(4vh, 12px); }
.sett-dialog .sett-nav, .sett-dialog .f-content { min-width:0; }
.sett-dialog .f-content { overflow-x:hidden; }
.sett-dialog .sett-content, .sett-dialog .sett-group, .sett-dialog .sett-row, .sett-dialog .provider-list, .sett-dialog .provider-fields { min-width:0; max-width:100%; box-sizing:border-box; }
.sett-dialog .provider-fields { grid-template-columns: repeat(auto-fit, minmax(min(180px, 100%), 1fr)); }
.sett-window h4 { margin:20px 0 4px; font-size:15px; } .sett-window > h4:first-child, .sett-window > div > h4:first-child { margin-top:6px; }
.sett-window h4 + .small, .sett-window h4 + .editor-help { margin:0 0 10px; font-size:13px; line-height:1.45; color: var(--ef-muted); }
.sett-cat { border:0; border-radius:999px; padding:7px 13px; font:inherit; font-size:13.5px; font-weight:600; cursor:pointer;
  background: color-mix(in srgb, var(--ef-text) 8%, transparent); color: var(--ef-text); min-height:36px; }
.sett-cat.on { background: var(--ef-accent, #0A84FF); color:#fff; }
.sett-group { display:flex; flex-direction:column; gap:2px; }
.sett-status { min-height:18px; margin:6px 0; color: var(--ef-muted); }
.bm-help { margin:8px 0; } .bm-help summary { cursor:pointer; font-weight:600; margin-bottom:6px; }
.lang-box { display:flex; flex-direction:column; gap:8px; } .sett-more > summary { cursor:pointer; padding:4px 0; } .sett-more[open] { display:flex; flex-direction:column; gap:8px; } .lang-box .row { align-items:center; gap:8px; flex-wrap:wrap; }
.input.short { width:170px; flex:none; }
.person-choice .seg { border:1px solid color-mix(in srgb, var(--ef-text) 22%, transparent); border-radius:999px; padding:5px 12px; }
.person-choice .seg.on { border-color: transparent; }
.tr-row textarea.input { min-height:0; padding:6px 10px; }
.setup-content { min-height:340px; }
@media (max-width: 600px) {
  .sett-nav { flex-wrap:nowrap; overflow-x:auto; scrollbar-width:none; padding-bottom:4px; margin-left:-2px; }
  .sett-nav::-webkit-scrollbar { display:none; }
  .sett-cat { flex:none; }
  .sett-window .sett-row:has(.person-choice), .sett-window .sett-row:has(.phone-list) { flex-wrap:wrap; }
  .person-choice { max-width:100%; width:100%; justify-content:flex-start; }
  .setup-content { min-height:0; }
}
.tr-list { display:flex; flex-direction:column; gap:8px; margin:8px 0; max-height:55vh; overflow:auto; }
.tr-row { display:flex; flex-direction:column; gap:3px; padding:8px; border-radius:12px; background: color-mix(in srgb, var(--ef-text) 5%, transparent); }
.tr-row.manual { box-shadow: inset 3px 0 0 var(--ef-accent, #0A84FF); }
.small.red { color:#FF6B60; } .small.green { color:#30D158; }
.tr-source { opacity:.75; }

.step-dots { display:flex; flex-wrap:wrap; gap:6px; margin-bottom:12px; }
.step-dots .dot { font-size:12.5px; padding:4px 10px; border-radius:999px; background: color-mix(in srgb, var(--ef-text) 7%, transparent); opacity:.65; }
.step-dots .dot.on { background: var(--ef-accent, #0A84FF); color:#fff; opacity:1; }
.step-dots .dot.done { opacity:.9; }
.setup-content p { margin:4px 0 10px; line-height:1.45; }
.setup-buttons { justify-content:flex-end; gap:8px; }
.people-list { display:flex; flex-direction:column; gap:6px; margin:6px 0; }
.person-row { display:flex; align-items:center; gap:10px; padding:6px 10px; border-radius:12px; background: color-mix(in srgb, var(--ef-text) 5%, transparent); }
.person-row .p-name { flex:1; font-weight:600; }
.provider-list { display:flex; flex-direction:column; gap:8px; width:100%; }
.provider { display:flex; flex-direction:column; gap:6px; padding:10px; border-radius:14px; background: color-mix(in srgb, var(--ef-text) 6%, transparent); }
.provider-head { display:flex; gap:6px; align-items:center; min-width:0; }
.provider-head > .gsel { flex:1 1 0; min-width:0; }
.provider-head .button { min-width:36px; min-height:36px; flex:none; }
.provider-no { width:24px; height:24px; border-radius:50%; display:grid; place-items:center; font-size:12px; font-weight:700;
  background: color-mix(in srgb, var(--ef-text) 12%, transparent); flex:none; }
.provider-fields { display:grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap:6px; }
.ha-ai-box { display:flex; flex-direction:column; gap:4px; min-width:0; } .ha-ai-hint { opacity:.85; }
.ha-ai-box .select-field { flex:none; width:100%; }
.provider-plus { align-self:flex-start; width:auto; min-height:36px; }

.sett-row.wide { flex-wrap:wrap; } .sett-row.wide > .provider-list { flex-basis:100%; }
.act-list { display:flex; flex-direction:column; gap:10px; margin:6px 0 10px; }
.act-row { display:flex; flex-direction:column; gap:8px; padding:10px; border-radius:14px; background: color-mix(in srgb, var(--ef-text) 6%, transparent); }
.act-top { display:flex; align-items:center; gap:6px; } .act-top .act-name { flex:1; min-width:0; }
.act-emoji { width:52px; flex:none; text-align:center; font-size:18px; }
.act-bottom { display:flex; flex-wrap:wrap; align-items:center; gap:6px 8px; }
.act-freq { width:auto; min-width:170px; }
.act-days { flex-wrap:wrap; gap:4px; } .act-days .seg { padding:4px 9px; min-height:32px; min-width:40px; }
.side-row { flex-flow:row wrap; align-items:center; } .side-row .act-name { flex:1 1 150px; min-width:0; }
.side-row .side-amount { width:110px; flex:none; } .side-buttons { display:flex; gap:6px; margin-left:auto; }
.side-buttons .button, .act-top .button, .act-list + .row .button { min-height:32px; min-width:32px; }
.timeline .button.round { min-width:32px; min-height:32px; }
.act-choice { flex-wrap:wrap; gap:6px; margin:6px 0; }
.ingredient-list + .button.small { align-self:flex-start; width:auto; }
@media (max-width: 520px) { .button.small { min-height:36px; padding:6px 12px; } .timeline .button.round { min-width:40px; min-height:40px; } }
.hero-name { font-size:26px; letter-spacing:-.015em; }
.g-large .hero-name { font-size:32px; }
/* detail on the right */
.detail { border-radius:26px; padding:16px; gap:12px; }
.detail-image { border-radius:20px; overflow:hidden; box-shadow: 0 10px 30px rgba(0,0,0,.28); }
.detail-name { font-size:24px; font-weight:800; letter-spacing:-.015em; line-height:1.2; }
.ingredients ul { align-self:stretch; width:100%; box-sizing:border-box; margin:0; display:grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap:6px 14px; padding:0; list-style:none; }
.ingredients li.i-group { grid-column:1 / -1; background:none; padding:6px 0 0; font-weight:700; }
.ingredients li { padding:7px 10px; border-radius:12px; background-color: color-mix(in srgb, var(--ef-text) 6%, transparent); font-size:14px; }
.suggestion { border-radius:20px; }
.votes { gap:6px; }
.vote { padding:7px 14px; border-radius:999px; font-weight:700; }
.button { border-radius:999px; }
.button.wide { border-radius:16px; padding:12px 16px; }
.hint, .banner { border-radius:18px; padding:12px 16px; }
@media (max-width: 520px) {
  .title { font-size:24px; } .card { padding:14px; }
  /* phone: the date badge stays visible (it was hidden before – you could no longer see which day is which), everything a bit more compact */
  .entry.new { grid-template-columns: auto auto 1fr auto; gap:10px; padding:8px 12px 8px 8px; }
  .entry.new.free { grid-template-columns: auto 1fr auto; }
  .entry.new .badge { width:42px; height:50px; border-radius:13px; }
  .entry.new .badge span { font-size:10px; } .entry.new .badge b { font-size:19px; }
  .entry.new .image { width:62px; height:62px; border-radius:14px; }
  .entry.new .name { font-size:15.5px; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; }
  .entry.new:not(.free) { min-height:104px; box-sizing:border-box; align-items:center; }   /* all days the same height */
  .entry.new .bottom { gap:6px; }
  .entry.new .status-chip, .entry.new .number-chip { font-size:11px; padding:2px 7px; }
  .entry.new .avatars i { width:20px; height:20px; font-size:10px; }
  .entry.new .bottom .meta { flex-basis:100%; font-size:12px; }   /* “waiting for …” on its own line */
  .tool { flex-wrap:wrap; border-radius:22px; }
  /* phone (1.20.8): bar, period and toggle full width and equally wide – nothing wraps any more */
  .head { align-self:stretch; } .head > .bar, .head > .head-left { width:100%; }
  .head-left > .toggle { display:flex; flex:1 1 100%; box-sizing:border-box; } .head-left > .toggle .seg { flex:1; text-align:center; }
  .timeline { width:100%; box-sizing:border-box; border-radius:22px; gap:6px; }
  .timeline .time-text { flex:1; min-width:0; }
  .timeline .toggle { flex-basis:100%; display:flex; box-sizing:border-box; }
  .timeline .toggle .seg { flex:1; padding:7px 4px; white-space:nowrap; text-align:center; }
}

/* ---------- glass bar at the top (1.20.1): one piece with groups, line icons, tinted main actions ---------- */
.tool { gap:0; padding:5px; }
.votes-hint { all:unset; position:relative; margin-left:auto; cursor:pointer; box-sizing:border-box;
  min-height:36px; padding:8px 14px; border-radius:999px;
  font-size:14px; font-weight:700; white-space:nowrap; color: var(--ef-text);
  background-color: color-mix(in srgb, var(--ef-accent) 22%, transparent);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--ef-accent) 55%, transparent); }
.votes-hint::after { content:""; position:absolute; inset:-4px; }     /* easier to hit */
.votes-hint:focus-visible { outline:2px solid var(--ef-accent); outline-offset:2px; }
.wk-group { display:flex; align-items:center; gap:2px; }
.wk-group + .wk-group { margin-left:6px; padding-left:6px; border-left:1px solid color-mix(in srgb, var(--ef-text) 14%, transparent); }
.wk { display:inline-flex; align-items:center; gap:7px; padding:8px 13px; font-size:14px; font-weight:600; color: var(--ef-text); }
.wk .ik { width:18px; height:18px; display:inline-grid; place-items:center; flex:none; }
.wk .ik svg { width:18px; height:18px; }
.wk.round { width:36px; height:36px; padding:0; justify-content:center; }
.wk.round .ik, .wk.round .ik svg { width:19px; height:19px; }
.wk.blue, .wk.red, .wk.purple, .wk.green, .wk.orange { --wf: var(--ef-accent); }
.wk.red { --wf:#FF453A; } .wk.purple { --wf:#BF5AF2; } .wk.green { --wf:#30D158; } .wk.orange { --wf:#FF9F0A; }
.wk.blue .ik, .wk.red .ik, .wk.purple .ik, .wk.green .ik, .wk.orange .ik { color: var(--wf); }
.wk.blue, .wk.red { background-color: color-mix(in srgb, var(--wf) 20%, transparent); box-shadow: inset 0 0 0 .5px color-mix(in srgb, var(--wf) 55%, transparent), inset 0 1px 0 rgba(255,255,255,.18); }
.wk.blue:hover, .wk.red:hover { background-color: color-mix(in srgb, var(--wf) 30%, transparent); }
.bar { justify-content:flex-end; }
@media (max-width: 520px) {   /* phone: glass bar in one line across the full width – every button the same size, spread evenly (0.9.2) */
  .tool { display:flex; flex-wrap:nowrap; width:100%; max-width:100%; min-width:0; box-sizing:border-box; justify-content:space-evenly; overflow-x:auto; overflow-y:hidden; overscroll-behavior-x:contain; -webkit-overflow-scrolling:touch; scrollbar-width:none; }
  .tool .wk, .tool .wk.round { flex:0 0 36px; width:36px; height:36px; padding:0; justify-content:center; }
  .wk-group { flex:0 0 auto; gap:2px; justify-content:center; min-width:0; }
  .wk-group + .wk-group { margin-left:4px; padding-left:4px; }
}

/* ---------- recipes (1.20.1): picture cards with floating glass labels ---------- */
.raster { grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap:14px; }
.tile.new { position:relative; padding:0; gap:0; border-radius:22px; overflow:hidden; box-shadow: var(--ef-gloss), var(--ef-shadow); }
.tile.new .tile-button { gap:4px; padding-bottom:12px; }
.tile.new .tile-image { border-radius:0; aspect-ratio: 4 / 3; }
.tile.new .kname { padding:10px 12px 0; font-size:15px; font-weight:700; line-height:1.25; }
.tile.new .meta { padding:0 12px; }
.c-star, .c-time { position:absolute; bottom:8px; z-index:1; font-size:12px; font-weight:700; padding:4px 9px; border-radius:999px; color:#fff;
  background: rgba(20,20,24,.38); border:.5px solid rgba(255,255,255,.3); -webkit-backdrop-filter: blur(12px) saturate(180%); backdrop-filter: blur(12px) saturate(180%); }
.c-star { left:8px; color:#FFD60A; } .c-time { right:8px; }
.c-plus { all:unset; cursor:pointer; position:absolute; top:8px; right:8px; z-index:2; width:34px; height:34px; border-radius:50%; display:grid; place-items:center; color:#fff;
  background: rgba(20,20,24,.38); border:.5px solid rgba(255,255,255,.35); box-shadow: inset 0 1px 0 rgba(255,255,255,.3), 0 4px 12px rgba(0,0,0,.25);
  -webkit-backdrop-filter: blur(12px) saturate(180%); backdrop-filter: blur(12px) saturate(180%); transition: transform .12s, background .15s; }
.c-plus:hover { background: var(--ef-accent); } .c-plus:active { transform: scale(.9); }
.c-plus .ik svg { width:18px; height:18px; }
.recipe-page > .row .input { border-radius:999px; padding:11px 16px; }
/* ---------- dialogs (1.20.1): glass sheet with a large title ---------- */
.level .hg { background: rgba(0,0,0,.22); -webkit-backdrop-filter: blur(4px); backdrop-filter: blur(4px); }
.dialog { border-radius:30px; border:.5px solid var(--ef-glass-edge); box-shadow: var(--apple-glas-schatten, 0 30px 80px rgba(0,0,0,.45)), 0 30px 80px rgba(0,0,0,.35); }
.f-head { padding:18px 20px 12px; border-bottom:0; font-size:21px; letter-spacing:-.01em; }
.f-head b { font-weight:800; }
.f-buttons .closed { width:32px; height:32px; border-radius:50%; font-size:14px; background-color: color-mix(in srgb, var(--ef-text) 12%, transparent); background-image:none; border:0; }
.f-content { padding:6px 20px 22px; gap:12px; }
.list { gap:8px; }
.line { padding:10px 12px; border-radius:16px; background-color: var(--ef-glass); background-image: var(--ef-sheen); border:.5px solid var(--ef-glass-edge); box-shadow: var(--ef-gloss); }
.line:hover { background-color: var(--ef-glass2); }
.input { border-radius:14px; padding:11px 14px; background: color-mix(in srgb, var(--ef-text) 6%, transparent); }
.input:focus { outline:none; box-shadow: 0 0 0 3px color-mix(in srgb, var(--ef-accent) 40%, transparent); border-color: var(--ef-accent); }
.chip { border-radius:999px; padding:7px 13px; }
.toast { border-radius:22px; padding:11px 18px; border:.5px solid var(--ef-glass-edge); box-shadow: 0 10px 30px rgba(0,0,0,.3); }

/* ---------- dialog contents (1.20.3): recipe, shopping, choice ---------- */
.dialog:has(.image-slot) { width:min(880px, 100%); }
.image-slot .detail-image { border-radius:22px; aspect-ratio: 16 / 9; height:auto; box-shadow: 0 12px 34px rgba(0,0,0,.3); }
.f-content h4 { margin:8px 2px 0; font-size:17px; font-weight:800; letter-spacing:-.01em; }
.i-head { align-items:center; justify-content:space-between; }
.i-head h4 { margin:0; }
.i-head ~ ul { list-style:none; padding:0; margin:0; display:grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap:6px 10px; line-height:1.35; }
.i-head ~ ul li { padding:8px 12px; border-radius:12px; background-color: color-mix(in srgb, var(--ef-text) 6%, transparent); }
.i-head ~ ul li.i-group { grid-column: 1 / -1; background:none; padding:8px 0 0; font-weight:700; }
.i-head ~ ul li.allergy { background-color: rgba(255,69,58,.16); } .i-head ~ ul li.dislike { background-color: rgba(255,159,10,.14); }
.i-head ~ ol { list-style:none; padding:0; margin:0; counter-reset: schritt; display:flex; flex-direction:column; gap:10px; line-height:1.5; }
.i-head ~ ol > li { counter-increment: schritt; position:relative; padding:12px 14px 12px 54px; border-radius:18px;
  background-color: var(--ef-glass); background-image: var(--ef-sheen); border:.5px solid var(--ef-glass-edge); box-shadow: var(--ef-gloss); }
.i-head ~ ol > li::before { content: counter(schritt); position:absolute; left:12px; top:11px; width:30px; height:30px; border-radius:50%;
  display:grid; place-items:center; font-weight:800; font-size:14px; color:#fff; background: linear-gradient(160deg, #FF9F0A, #FF375F);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.4), 0 3px 10px rgba(255,55,95,.3); }
.i-head ~ ol > li img { border-radius:12px; margin-top:8px; }
/* tick rows (shopping, choice) */
.choice-row { gap:12px; padding:10px 12px; border-radius:14px; background-color: var(--ef-glass); border:.5px solid var(--ef-glass-edge); box-shadow: var(--ef-gloss); margin-bottom:6px; }
.choice-row:hover { background-color: var(--ef-glass2); }
.choice-row input { appearance:none; -webkit-appearance:none; width:24px; height:24px; border-radius:50%; margin:0; cursor:pointer;
  border:2px solid color-mix(in srgb, var(--ef-text) 35%, transparent); display:grid; place-items:center; transition: background .15s, border-color .15s; }
.choice-row input:checked { background: var(--ef-accent); border-color: var(--ef-accent); box-shadow: 0 2px 8px color-mix(in srgb, var(--ef-accent) 45%, transparent); }
.choice-row input:checked::after { content:""; width:6px; height:11px; border:solid #fff; border-width:0 2.5px 2.5px 0; transform: translateY(-1px) rotate(45deg); }
.choice-text { font-weight:600; flex:1; min-width:0; }
.choice-date { text-align:right; }
@media (max-width: 520px) { .choice-row { flex-wrap:wrap; row-gap:2px; } .choice-date { flex-basis:100%; text-align:left; padding-left:36px; } }
.button.wide.blue { background: linear-gradient(180deg, rgba(255,255,255,.22), rgba(255,255,255,0) 55%), var(--ef-accent); box-shadow: inset 0 1px 0 rgba(255,255,255,.4), 0 8px 22px color-mix(in srgb, var(--ef-accent) 40%, transparent); }
.servings { padding:3px; border-radius:999px; background-color: color-mix(in srgb, var(--ef-text) 8%, transparent); }
select { appearance:none; -webkit-appearance:none; font:inherit; font-size:14px; color: var(--ef-text); padding:9px 34px 9px 14px; border-radius:12px; cursor:pointer;
  border:.5px solid var(--ef-glass-edge); background-color: color-mix(in srgb, var(--ef-text) 7%, transparent);
  background-image: linear-gradient(45deg, transparent 50%, currentColor 50%), linear-gradient(135deg, currentColor 50%, transparent 50%);
  background-position: right 16px center, right 11px center; background-size:5px 5px; background-repeat:no-repeat; }
select option { color: var(--ef-text); background: var(--card-background-color, #1c1c1e); }   /* the open list follows the theme instead of a white box */
/* ---------- cooking mode (1.20.3): glass over moving light ---------- */
.cook { background: var(--apple-glas-hg, var(--ha-card-background, rgba(28,28,30,.85))); -webkit-backdrop-filter: blur(50px) saturate(190%); backdrop-filter: blur(50px) saturate(190%); }
.c-progress i { height:6px; background: color-mix(in srgb, var(--ef-text) 12%, transparent); }
.c-progress i.done { background: linear-gradient(90deg, #30D158, #34C759); }
.c-progress i.now { background: linear-gradient(90deg, var(--ef-today, #FF9F0A), #FF375F); box-shadow: 0 0 10px rgba(255,120,60,.5); }
.c-ingr { background-color: var(--ef-glass); background-image: var(--ef-sheen); border:.5px solid var(--ef-glass-edge); box-shadow: var(--ef-gloss), var(--ef-shadow); }
.c-number { display:inline-block; padding:5px 12px; border-radius:999px; color:#fff; letter-spacing:.04em; font-size:13px;
  background: linear-gradient(160deg, #FF9F0A, #FF375F); box-shadow: inset 0 1px 0 rgba(255,255,255,.4), 0 4px 14px rgba(255,55,95,.3); }
.c-text { font-weight:600; letter-spacing:-.01em; }
.c-sheet .button:not(.c-timer) { width:auto; }
.c-timer { padding:12px 20px; font-size:17px; background-color: rgba(255,159,10,.22); border-color: rgba(255,159,10,.5); }
.c-large { border-radius:20px; }
/* ---------- choosing a dish, voting (1.20.4) ---------- */
.dialog:has(.choice-grid) { width:min(860px, 100%); }
.choice-grid { display:grid; grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)); gap:10px; }
.line.choice-k { all:unset; box-sizing:border-box; cursor:pointer; display:flex; flex-direction:column; gap:0; border-radius:18px; overflow:hidden;
  background-color: var(--ef-glass); background-image: var(--ef-sheen); border:.5px solid var(--ef-glass-edge); box-shadow: var(--ef-gloss), 0 2px 8px rgba(0,0,0,.12);
  transition: transform .12s, box-shadow .15s; }
.line.choice-k:hover { box-shadow: var(--ef-gloss), 0 0 0 2px var(--ef-accent); } .line.choice-k:active { transform: scale(.97); }
.line.choice-k .mini { width:100%; height:auto; aspect-ratio: 4 / 3; border-radius:0; }
.line.choice-k .v-name { margin:9px 11px 11px; font-size:13.5px; font-weight:650; }
.line.choice-k .v-name, .small-grid .kname { min-height:2.5em; line-height:1.25; display:-webkit-box;
  -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden;
  -webkit-hyphens:auto; hyphens:auto; overflow-wrap:anywhere; }
/* switches instead of boxes (e.g. “Fix right away”) */
.admin-choice { gap:10px; padding:10px 12px; border-radius:14px; background-color: var(--ef-glass); border:.5px solid var(--ef-glass-edge); }
.admin-choice input, .sett-row input[type=checkbox] { appearance:none; -webkit-appearance:none; width:44px; height:26px; border-radius:999px; margin:0; position:relative; cursor:pointer; flex:none;
  background: color-mix(in srgb, var(--ef-text) 22%, transparent); transition: background .2s; }
.admin-choice input::after, .sett-row input[type=checkbox]::after { content:""; position:absolute; top:2px; left:2px; width:22px; height:22px; border-radius:50%; background:#fff;
  box-shadow: 0 2px 5px rgba(0,0,0,.3); transition: transform .2s cubic-bezier(.3,1.3,.5,1); }
.admin-choice input:checked, .sett-row input[type=checkbox]:checked { background:#30D158; }
.admin-choice input:checked::after, .sett-row input[type=checkbox]:checked::after { transform: translateX(18px); }
/* swipe vote */
.w-card { background-color: var(--ef-glass); background-image: var(--ef-sheen); border:.5px solid var(--ef-glass-edge); box-shadow: var(--ef-gloss), 0 20px 50px rgba(0,0,0,.35); border-radius:28px; }
.w-image { aspect-ratio: 4 / 3; }
.w-button { -webkit-backdrop-filter: blur(16px) saturate(180%); backdrop-filter: blur(16px) saturate(180%); border:.5px solid var(--ef-glass-edge);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.3), 0 8px 22px rgba(0,0,0,.25); }
.w-button.yes { background: rgba(48,209,88,.30); } .w-button.no { background: rgba(255,69,58,.28); } .w-button.top { background: rgba(255,214,10,.28); }
.button.wide.ai { color:#fff; border-color: rgba(255,255,255,.3); background: linear-gradient(180deg, rgba(255,255,255,.22), rgba(255,255,255,0) 55%), linear-gradient(135deg, #BF5AF2, #5E5CE6);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.4), 0 8px 22px rgba(140,80,240,.4); }
.avatars i.photo { background-size:cover !important; background-position:center !important; }
@media (max-width: 760px) { .wk span:not(.ik):not(.gsel-label) { display:none; } .wk, .wk.round { padding:0; width:38px; height:38px; justify-content:center; } }
@media (max-width: 520px) { .tool .wk, .tool .wk.round { width:36px; height:36px; } }
/* a narrow card on a wide screen (e.g. one dashboard column): the bar follows the card's own width, as on a phone */
.card { container-type:inline-size; }
/* seven days: never 6 + 1. Narrow: today over the whole width, below it 3 + 3 (480 px inside is a card of about 520) */
@container (max-width: 760px) { .calendar.seven { gap:6px; } .calendar.seven .c-day { padding:5px; border-radius:14px; } .calendar.seven .kname { font-size:12px; } }
/* the date below the weekday, for every day alike: the pictures stay in one row, the sign on them */
@container (min-width: 480.1px) and (max-width: 640px) {
  .calendar.seven .c-day-head { flex-direction:column; align-items:flex-start; gap:0; } .calendar.seven .c-status { top:48px; right:8px; }
}
@container (max-width: 480px) {
  .calendar.seven { grid-template-columns: repeat(3, minmax(0, 1fr)); gap:8px; }
  .calendar.seven .c-day { padding:8px; } .calendar.seven .kname { font-size:13px; }
  .calendar.seven .c-day:first-child { grid-column: 1 / -1; } .calendar.seven .c-day:first-child .c-image { aspect-ratio: 16/7; }
}
@container (max-width: 640px) { .wk span:not(.ik):not(.gsel-label) { display:none; } .wk, .wk.round { padding:0; width:38px; height:38px; justify-content:center; } }
@container (max-width: 520px) {
  .head { position:relative; } .votes-hint { position:absolute; top:0; right:0; padding:8px 10px; }
  .head-left > .toggle { flex:1 1 100%; box-sizing:border-box; }
  .head { align-self:stretch; } .head > .bar, .head > .head-left { width:100%; }
  .tool { display:flex; flex-wrap:nowrap; width:100%; max-width:100%; min-width:0; box-sizing:border-box; justify-content:space-evenly; overflow-x:auto; overflow-y:hidden; overscroll-behavior-x:contain; -webkit-overflow-scrolling:touch; scrollbar-width:none; }
  .tool .wk, .tool .wk.round { flex:0 0 36px; width:36px; height:36px; padding:0; justify-content:center; }
  .wk-group { flex:0 0 auto; gap:2px; justify-content:center; min-width:0; }
  .wk-group + .wk-group { margin-left:4px; padding-left:4px; }
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration:.01ms !important; animation-iteration-count:1 !important; transition-duration:.01ms !important; scroll-behavior:auto !important; }
}
/* last, so no button reset (all:unset) above puts it back to static: the spinner then sits on the pressed button,
   not on its container. The round plus on a recipe tile is placed absolutely already and stays so. */
[data-busy]:not(.c-plus) { position:relative; }
`;

if (!customElements.get("fooodie-card")) customElements.define("fooodie-card", AppleFooodieCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: "fooodie-card", name: "Fooodie", description: T("Fooodie: meal plan with voting, recipes, shopping list") });
