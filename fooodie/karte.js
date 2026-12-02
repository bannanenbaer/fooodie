// fooodie-card (Fooodie): meal plan with voting, plan approval, AI plan, recipe import, shopping list.
// On a dashboard it talks to the Fooodie app through Home Assistant (rest_command); in the sidebar (Ingress) it talks to the app directly.
// Language: English by default, German when the Home Assistant user language is German (or the app option "language" is set).

// ---------- i18n: T("English") / T`English ${x}` -> German if the language is German
const ESSEN_DE = {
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
"<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>{0}</title><style>\n      @page { size: A4; margin: 16mm 15mm; }\n      :root { color-scheme: light; } html, body { background:#fff; }\n      body { font: 11pt/1.45 -apple-system, \"Segoe UI\", Roboto, Arial, sans-serif; color:#111; margin:0; }\n      h1 { font-size: 20pt; margin: 0 0 4pt; } .meta { color:#555; font-size: 9.5pt; margin-bottom: 10pt; }\n      .foto { width: 100%; max-height: 70mm; object-fit: cover; border-radius: 6pt; margin: 4pt 0 10pt; }\n      .spalten { display: grid; grid-template-columns: 34% 1fr; gap: 14pt; }\n      h2 { font-size: 12pt; margin: 0 0 6pt; border-bottom: 1px solid #ccc; padding-bottom: 3pt; }\n      ul { padding-left: 14pt; margin: 0; } li { margin: 0 0 3pt; break-inside: avoid; }\n      li.g { list-style: none; margin: 7pt 0 2pt -14pt; font-weight: 700; break-after: avoid; } li.g:first-child { margin-top: 0; }\n      ol { padding-left: 16pt; margin: 0; } ol li { margin-bottom: 6pt; }\n      .fuss { margin-top: 14pt; font-size: 8.5pt; color:#777; }\n      @media screen { body { max-width: 190mm; margin: 12mm auto; } }\n    </style></head><body>\n      <h1>{1}</h1>\n      <div class=\"meta\">{2}</div>\n      {3}\n      <div class=\"spalten\"><div><h2>Ingredients</h2><ul>{4}</ul></div>\n      <div><h2>Method</h2><ol>{5}</ol></div></div>\n      <div class=\"fuss\">{6}Fooodie</div>\n    </body></html>": "<!doctype html><html lang=\"de\"><head><meta charset=\"utf-8\"><title>{0}</title><style>\n      @page { size: A4; margin: 16mm 15mm; }\n      :root { color-scheme: light; } html, body { background:#fff; }\n      body { font: 11pt/1.45 -apple-system, \"Segoe UI\", Roboto, Arial, sans-serif; color:#111; margin:0; }\n      h1 { font-size: 20pt; margin: 0 0 4pt; } .meta { color:#555; font-size: 9.5pt; margin-bottom: 10pt; }\n      .foto { width: 100%; max-height: 70mm; object-fit: cover; border-radius: 6pt; margin: 4pt 0 10pt; }\n      .spalten { display: grid; grid-template-columns: 34% 1fr; gap: 14pt; }\n      h2 { font-size: 12pt; margin: 0 0 6pt; border-bottom: 1px solid #ccc; padding-bottom: 3pt; }\n      ul { padding-left: 14pt; margin: 0; } li { margin: 0 0 3pt; break-inside: avoid; }\n      li.g { list-style: none; margin: 7pt 0 2pt -14pt; font-weight: 700; break-after: avoid; } li.g:first-child { margin-top: 0; }\n      ol { padding-left: 16pt; margin: 0; } ol li { margin-bottom: 6pt; }\n      .fuss { margin-top: 14pt; font-size: 8.5pt; color:#777; }\n      @media screen { body { max-width: 190mm; margin: 12mm auto; } }\n    </style></head><body>\n      <h1>{1}</h1>\n      <div class=\"meta\">{2}</div>\n      {3}\n      <div class=\"spalten\"><div><h2>Zutaten</h2><ul>{4}</ul></div>\n      <div><h2>Zubereitung</h2><ol>{5}</ol></div></div>\n      <div class=\"fuss\">{6}Fooodie</div>\n    </body></html>",
"<b>Scan groceries in</b><small>goes on the shelf, gets ticked off the list</small>": "<b>Einkauf einscannen</b><small>kommt ins Regal, wird auf der Liste abgehakt</small>",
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
"All {0} recipes imported": "Alle {0} Rezepte importiert",
"Already put on the list once": "Schon einmal auf die Liste gesetzt",
"Already switched on when adding dishes": "Beim Hinzufügen von Gerichten schon eingeschaltet",
"Already there: “{0}”": "Schon vorhanden: „{0}“",
"Always at home – tap “run out”": "Immer im Haus – „ist alle“ antippen",
"Always at home, not on the list: ": "Immer im Haus, nicht auf der Liste: ",
"An admin can add you in the app settings (waehler or nur_lesen).": "Ein Admin kann dich in den Einstellungen der App eintragen (waehler oder nur_lesen).",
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
"If the day is already taken, the two days are swapped. Suggestions and votes move along.": "Ist der Tag schon belegt, werden die beiden Tage getauscht. Vorschläge und Stimmen ziehen mit.",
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
"NAS: not set up (setting nas_ordner)": "NAS: nicht eingerichtet (Einstellung nas_ordner)",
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
"No duplicate recipes found. 👍": "Keine doppelten Rezepte gefunden. 👍",
"No filters yet.": "Noch keine Filter.",
"No ingredients detected in this step.": "Keine Zutaten in diesem Schritt erkannt.",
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
"Preparing …": "Bereite vor …",
"Printing failed: ": "Drucken ging nicht: ",
"Printing …": "Wird gedruckt …",
"Product": "Produkt",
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
"Send the plan {0} to {1} out for a vote? Everyone else gets a notification on their phone.": "Plan {0} bis {1} zur Abstimmung schicken? Alle anderen bekommen eine Nachricht aufs Handy.",
"Servings": "Portionen",
"Settings": "Einstellungen",
"Shopping": "Einkauf",
"Shopping list": "Einkaufsliste",
"Shopping list: {0} items": "Einkaufsliste: {0} Einträge",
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
"Who may vote (waehler), who may only view (nur_lesen; with “nur_eingetragene” everyone else sees nothing), admins, planning period, AI and TV are set in HA under Settings → Apps → Fooodie → Configuration.": "Wer abstimmen darf (waehler), wer nur ansehen darf (nur_lesen, mit „nur_eingetragene“ sehen alle anderen nichts), Admins, Planungszeitraum, KI und Fernseher stellst du in HA unter Einstellungen → Apps → Fooodie → Konfiguration ein.",
"Whole week ›": "Ganze Woche ›",
"With AI it can take 1–2 minutes – with “–” at the top you can minimise the window meanwhile.": "Mit KI kann es 1–2 Minuten dauern – mit „–“ oben kannst du das Fenster solange klein machen.",
"With “–” at the top of the window the import keeps running in the background. “🔖 Set up the bookmarklet” gives you the bookmarklet for sites that block imports.": "Mit „–“ oben im Fenster läuft der Import im Hintergrund weiter. Unter „🔖 Lesezeichen einrichten“ gibt es das Lesezeichen für REWE, EDEKA & Co.",
"Write a recipe yourself": "Rezept selbst schreiben",
"You don't like this": "Magst du nicht",
"Your allergy/intolerance": "Deine Allergie/Unverträglichkeit",
"allergies and less often what you don't like; the others only see “not suitable for everyone” – without names. It is highlighted for you in recipes.": "Allergien und seltener, was du nicht magst; die anderen sehen nur „passt nicht für alle“ – ohne Namen. In Rezepten wird es bei dir markiert.",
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
"javascript:(()=>{const f=o=>{if(!o||typeof o!=='object')return null;if(Array.isArray(o)){for(const x of o){const r=f(x);if(r)return r}return null}const t=o['@type'];if(t==='Recipe'||(Array.isArray(t)&&t.includes('Recipe')))return o;return f(o['@graph'])||f(o.mainEntity)};let r=null;for(const s of document.querySelectorAll('script[type=\"application/ld+json\"]')){try{r=f(JSON.parse(s.textContent));if(r)break}catch(e){}}const txt=r?JSON.stringify(Object.assign({},r,{url:location.href,image:(x=>typeof x==='string'?x:Array.isArray(x)?(typeof x[0]==='string'?x[0]:x[0]&&(x[0].url||x[0].contentUrl)):x&&(x.url||x.contentUrl))(r.image)||(document.querySelector('meta[property=\"og:image\"]')||{}).content})):location.href+'\\n\\n'+document.body.innerText.slice(0,20000);const ok=()=>alert(r?'Recipe copied ✓\\nIn Fooodie: ＋ Recipe → paste into “Paste recipe text” (Ctrl+V or long-press).':'No recipe data found – page text copied.\\nPaste it in Fooodie under “Paste recipe text”.');const alt=()=>{const a=document.createElement('textarea');a.value=txt;document.body.appendChild(a);a.select();document.execCommand('copy');a.remove();ok()};navigator.clipboard?navigator.clipboard.writeText(txt).then(ok,alt):alt()})()": "javascript:(()=>{const f=o=>{if(!o||typeof o!=='object')return null;if(Array.isArray(o)){for(const x of o){const r=f(x);if(r)return r}return null}const t=o['@type'];if(t==='Recipe'||(Array.isArray(t)&&t.includes('Recipe')))return o;return f(o['@graph'])||f(o.mainEntity)};let r=null;for(const s of document.querySelectorAll('script[type=\"application/ld+json\"]')){try{r=f(JSON.parse(s.textContent));if(r)break}catch(e){}}const txt=r?JSON.stringify(Object.assign({},r,{url:location.href,image:(x=>typeof x==='string'?x:Array.isArray(x)?(typeof x[0]==='string'?x[0]:x[0]&&(x[0].url||x[0].contentUrl)):x&&(x.url||x.contentUrl))(r.image)||(document.querySelector('meta[property=\"og:image\"]')||{}).content})):location.href+'\\n\\n'+document.body.innerText.slice(0,20000);const ok=()=>alert(r?'Rezept kopiert ✓\\nIn Fooodie: ＋ Rezept → im Feld „Rezepttext einfügen“ einfügen (Strg+V bzw. lange drücken).':'Keine Rezeptdaten gefunden – Seitentext kopiert.\\nIn Fooodie unter „Rezepttext einfügen“ einfügen.');const alt=()=>{const a=document.createElement('textarea');a.value=txt;document.body.appendChild(a);a.select();document.execCommand('copy');a.remove();ok()};navigator.clipboard?navigator.clipboard.writeText(txt).then(ok,alt):alt()})()",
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
"set by hand": "von Hand gesetzt",
"so far: {0}": "bisher: {0}",
"stays as planned": "bleibt wie geplant",
"still free": "noch frei",
"swap with: {0}": "tauschen mit: {0}",
"to http://<home-assistant>:<port>/api/… – “full” acts as the chosen person (plan, vote), “read only” may only query.": "an http://<home-assistant>:<port>/api/… – „voll“ handelt als die gewählte Person (planen, abstimmen), „nur lesen“ darf nur abfragen.",
"today": "heute",
"tomorrow": "morgen",
"waiting for ": "wartet auf ",
"when less than {0} MB is free": "wenn weniger als {0} MB frei sind",
"withdraw": "zurückziehen",
"{0} days": "{0} Tage",
"{0} days left": "noch {0} Tage",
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
"⏳ reading": "⏳ wird gelesen",
"⏳ still open – missing {0}": "⏳ noch offen – es fehlen {0}",
"⏳ waiting": "⏳ wartet",
"⏳ waiting …": "⏳ wartet …",
"⚠ Allergies & intolerances": "⚠ Allergien & Unverträglichkeiten",
"⚠ not suitable for everyone (allergy)": "⚠ passt nicht für alle (Allergie)",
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
"🥜 My allergies & preferences": "🥜 Meine Allergien & Vorlieben"
};
Object.assign(ESSEN_DE, {" (new: {0})": " (neu: {0})", " min": " Min.", " · no source": " · ohne Quelle", " · {0} packages": " · {0} Packungen", " ⚠ your allergy": " ⚠ deine Allergie", " ⭐ must-have": " ⭐ unbedingt", "+1 month": "+1 Monat", "+1 year": "+1 Jahr", "+3 months": "+3 Monate", "Add to stock": "Einbuchen", "Allergy": "Allergie", "Always": "Immer", "Any": "Egal", "Best before": "Haltbar bis", "Code copied": "Code kopiert", "Collapse": "Zuklappen", "Cooked often": "Oft gekocht", "Copy": "Kopieren", "Copy code": "Code kopieren", "Cost: ": "Kosten: ", "Deducted: ": "Abgezogen: ", "Done!": "Geschafft!", "Easy": "Einfach", "Effort: ": "Aufwand: ", "Enjoy your meal! 🍽": "Guten Appetit! 🍽", "Full": "Voll", "Google": "Chefkoch", "How was it?": "Wie war's?", "Import": "Importieren", "Import again anyway": "Trotzdem neu importieren", "Ingredient": "Ist", "Keep": "Behalten", "Leave free": "Frei lassen", "Majority": "Mehrheit", "Manage filters": "Filter verwalten", "Meal plan": "Essensplan", "Medium": "Mittel", "Never": "Nie", "None": "Keine", "Nothing found": "Nichts gefunden", "On a PC (Chrome, Edge, Firefox)": "Am PC (Chrome, Edge, Firefox)", "Other": "Sonstiges", "Preview": "Vorschau", "Quantity": "Menge", "Really clear {0}?": "Wirklich {0} leeren?", "Remove": "Entfernen", "Saved": "Gespeichert", "Scan package": "Packung scannen", "Servings & time": "Menge & Zeit", "Show the bookmarks bar (Ctrl+Shift+B).": "Lesezeichenleiste einblenden (Strg+Umschalt+B).", "Source": "Quelle", "Source: ": "Quelle: ", "Storage": "Speicher", "Sure?": "Sicher?", "Swipe: right 👍 · left 👎 · up ⭐ must-have": "Wischen: rechts 👍 · links 👎 · hoch ⭐ unbedingt", "Title": "Titel", "Tools": "Werkzeuge", "Understood: ": "Verstanden: ", "Unknown barcodes from the scanner": "Unbekannte Strichcodes vom Scanner", "View": "Ansehen", "When full": "Wenn voll", "Why? (optional)": "Warum? (optional)", "easy": "einfach", "elaborate": "aufwendig", "expensive": "teuer", "expired!": "abgelaufen!", "file": "Datei", "files": "Dateien", "from Mealie": "aus Mealie", "medium": "mittel", "min": "Min.", "no source": "ohne Quelle", "serving": "Portion", "without meat": "ohne Fleisch", "{0} links": "{0} Links", "{0} min": "{0} Min.", "{0} ★ saved": "{0} ★ gespeichert", "⏱ Timer {0} min": "⏱ Timer {0} Min.", "⏳ open": "⏳ offen", "⚙︎ Rule": "⚙︎ Regel", "✓ decided": "✓ steht", "✓ majority": "✓ Mehrheit", "✗ rejected": "✗ abgelehnt", "⟳ Landscape": "⟳ Quer", "＋ Create filter": "＋ Filter anlegen", "＋ Suggest something else": "＋ Etwas anderes vorschlagen", "🎲 drawn": "🎲 ausgelost", "🏷 AI filters:": "🏷 KI-Filter:", "🏷 Manage filters": "🏷 Filter verwalten", "👩‍🍳 Cooking mode": "👩‍🍳 Kochmodus", "📌 fixed": "📌 steht", "📷 Photo / PDF": "📷 Foto / PDF", "📷 Photo / file": "📷 Foto / Datei", "🔖 To Fooodie": "🔖 Zu Fooodie", "🤖 AI: suggest something else": "🤖 KI: etwas anderes vorschlagen"});
Object.assign(ESSEN_DE, {"🥗 Starter": "🥗 Vorspeise", "🍚 Side": "🍚 Beilage", "🍰 Dessert": "🍰 Nachtisch", "＋ Starter": "＋ Vorspeise", "＋ Side": "＋ Beilage", "＋ Dessert": "＋ Nachtisch", "Menu": "Menü", "Starter": "Vorspeise", "Side": "Beilage", "Dessert": "Nachtisch", "{0} for {1}": "{0} für {1}", "Search recipes or just type, e.g. rice": "Rezept suchen oder einfach eintragen, z. B. Reis", "✓ Add as text": "✓ Als Text eintragen", "today": "heute"});
Object.assign(ESSEN_DE, {"Auto (HA language)": "Automatisch (Sprache in HA)"});
Object.assign(ESSEN_DE, {"Switch from Mealie": "Umstieg von Mealie", "Copies all recipes from Mealie (ingredients, steps, servings, picture, source). Running it again skips what is already here; Mealie itself stays unchanged.": "Übernimmt alle Rezepte aus Mealie (Zutaten, Schritte, Portionen, Bild, Quelle). Nochmal ausführen überspringt, was schon da ist; Mealie selbst bleibt unverändert.", "Mealie address, e.g. http://192.168.1.10:9000": "Mealie-Adresse, z. B. http://192.168.1.10:9000", "API token from Mealie (profile → API tokens)": "API-Schlüssel aus Mealie (Profil → API-Tokens)", "Copy recipes from Mealie": "Rezepte aus Mealie übernehmen", "{0} ({1} of {2})": "{0} ({1} von {2})", " · {0} errors": " · {0} Fehler", "Mealie address for pictures (optional) – the Mealie integration in HA is used": "Mealie-Adresse für die Bilder (optional) – die Mealie-Integration in HA wird benutzt"});
Object.assign(ESSEN_DE, {"•••••• stored – type to replace": "•••••• hinterlegt – zum Ersetzen neu eintippen", "not set": "nicht gesetzt", "– not used –": "– nicht benutzen –", "– no AI set up in Home Assistant –": "– keine KI in Home Assistant eingerichtet –", "– keep everything here –": "– alles hier behalten –", "– no network storage in Home Assistant yet –": "– noch kein Netzwerkspeicher in Home Assistant –", "– choose –": "– auswählen –", "e.g. gemma3:4b (list appears once Ollama is reachable)": "z. B. gemma3:4b (Liste erscheint, sobald Ollama erreichbar ist)", "No phones found – install the Home Assistant companion app on the phones.": "Keine Handys gefunden – auf den Handys die Home-Assistant-App installieren.", "– nobody –": "– niemand –"});
Object.assign(ESSEN_DE, {"Offload storage: not set up": "Speicher auslagern: nicht eingerichtet", ", offloaded {0} MB": ", ausgelagert {0} MB", "Offload storage: {0}": "Speicher ausgelagert: {0}"});
Object.assign(ESSEN_DE, {"Ingredients": "Zutaten", "One ingredient per field, e.g. “500 g potatoes”. Enter adds the next ingredient. Subheading: “## For the sauce”. Pasting several lines works too – they are split into fields.": "Eine Zutat pro Feld, z. B. „500 g Kartoffeln“. Enter fügt die nächste Zutat hinzu. Zwischenüberschrift: „## Für die Soße“. Mehrere Zeilen einfügen geht auch – sie werden auf Felder verteilt.", "e.g. 500 g potatoes": "z. B. 500 g Kartoffeln", "Remove ingredient": "Zutat entfernen", "＋ Ingredient": "＋ Zutat", "Method": "Zubereitung", "Each step on its own line – press Enter for the next step.": "Jeder Schritt in eine eigene Zeile – mit Enter kommt der nächste Schritt."});
Object.assign(ESSEN_DE, {"Earlier period": "Früherer Zeitraum", "Earlier": "Früher", "Later period": "Späterer Zeitraum", "Later": "Später", "Paste a recipe link": "Link zum Rezept einfügen", "Separate several links with spaces, or use ▾ for one per line": "Mehrere Links mit Leerzeichen trennen oder mit ▾ untereinander"});
Object.assign(ESSEN_DE, {"No cooking on this day – nothing to buy.": "Heute wird nicht gekocht – nichts einzukaufen.", "No cooking on this day": "Kein Kochen an diesem Tag", "Activities": "Aktivitäten", "Days without cooking, e.g. leftovers or eating out. The AI plans them as often as set here – only on the chosen days and never two in a row. You can always add one yourself via “Suggest something else”.": "Tage ohne Kochen, z. B. Reste oder Essen gehen. Die KI plant sie so oft ein wie hier eingestellt – nur an den gewählten Tagen und nie zwei direkt hintereinander. Selbst eintragen geht immer über „Etwas anderes vorschlagen“.", "Could not load activities.": "Aktivitäten nicht abrufbar.", "Save activities": "Aktivitäten speichern", "Activities saved": "Aktivitäten gespeichert", "Icon": "Symbol", "e.g. Order pizza": "z. B. Pizza bestellen", "Name": "Name", "Remove?": "Entfernen?", "Remove activity – days already planned stay": "Aktivität entfernen – schon geplante Tage bleiben", "How often the AI suggests it": "Wie oft die KI sie vorschlägt", "AI plans:": "KI plant:", "on": "an", "No activities – the AI plans dishes only.": "Keine Aktivitäten – die KI plant nur Gerichte.", "＋ Activity": "＋ Aktivität", "Mon": "Mo", "Tue": "Di", "Wed": "Mi", "Thu": "Do", "Fri": "Fr", "Sat": "Sa", "Sun": "So"});
Object.assign(ESSEN_DE, {"✨ AI image": "✨ KI-Bild", "✨ Painting image …": "✨ Bild wird gemalt …", "AI image saved": "KI-Bild gespeichert", "AI image saved (free service Pollinations)": "KI-Bild gespeichert (kostenloser Dienst Pollinations)", "The AI paints a matching photo of the dish (takes about 10–60 seconds)": "Die KI malt ein passendes Foto zum Gericht (dauert etwa 10–60 Sekunden)"});
Object.assign(ESSEN_DE, {"Automatic": "Automatisch", "Free (Pollinations)": "Kostenlos (Pollinations)", "Off": "Aus"});
Object.assign(ESSEN_DE, {"– no shopping list –": "– keine Einkaufsliste –", "– no to-do list in Home Assistant yet –": "– noch keine To-do-Liste in Home Assistant –", "Saving …": "Speichere …", "✓ Saved – applies immediately": "✓ Gespeichert – gilt sofort", "✓ Applied (not saved permanently)": "✓ Übernommen (nicht dauerhaft gespeichert)", "Names as shown in Home Assistant. Only Home Assistant administrators can open these settings.": "Namen wie in Home Assistant. Diese Einstellungen können nur Administratoren von Home Assistant öffnen.", "nobody": "niemand", "everything there": "alles da", "nothing": "nichts", " · last backup: {0}": " · letzte Sicherung: {0}", "🧭 Run the setup again": "🧭 Einrichtung nochmal starten", "Bookmarklet “To Fooodie”": "Lesezeichen „Zu Fooodie“", "How do I set it up?": "Wie richte ich es ein?", "Translation": "Übersetzung", "Home Assistant language: {0}. English, German, Spanish, French, Dutch and Italian are built in; the AI set up under “AI” can translate Fooodie into any other language – you can correct every text afterwards.": "Sprache von Home Assistant: {0}. Englisch, Deutsch, Spanisch, Französisch, Niederländisch und Italienisch sind eingebaut; die unter „KI“ eingerichtete KI kann Fooodie in jede andere Sprache übersetzen – jeden Text kannst du danach korrigieren.", "{0}: {1} of {2} texts translated": "{0}: {1} von {2} Texten übersetzt", "{0} of {1} texts translated": "{0} von {1} Texten übersetzt", "✨ Translate missing texts": "✨ Fehlende Texte übersetzen", "✨ Translate Fooodie into {0}": "✨ Fooodie auf {0} übersetzen", "✏️ Edit translation": "✏️ Übersetzung bearbeiten", "Language code, e.g. fr": "Sprachcode, z. B. fr", "✨ Translate": "✨ Übersetzen", "Please enter a two-letter language code, e.g. fr, es, it, nl.": "Bitte einen zweibuchstabigen Sprachcode eingeben, z. B. fr, es, it, nl.", "Another language:": "Weitere Sprache:", "Edit translation": "Übersetzung bearbeiten", "change any text and save. Your changes stay even when the AI translates again. Keep placeholders in curly braces or with % unchanged.": "Texte ändern und speichern. Deine Änderungen bleiben, auch wenn die KI neu übersetzt. Platzhalter in geschweiften Klammern oder mit % unverändert lassen.", "Search …": "Suchen …", "Only untranslated": "Nur Unübersetztes", "Translation saved": "Übersetzung gespeichert", "… {0} more – narrow it down with the search.": "… {0} weitere – mit der Suche eingrenzen.", "Welcome to Fooodie": "Willkommen bei Fooodie", "👥 People": "👥 Personen", "Fooodie plans meals together: everyone votes, the AI suggests, the shopping list fills itself. A few questions and you're ready – everything can be changed later in ⚙ Settings.": "Fooodie plant das Essen gemeinsam: alle stimmen ab, die KI macht Vorschläge, die Einkaufsliste füllt sich von selbst. Ein paar Fragen, dann geht's los – alles lässt sich später unter ⚙ Einstellungen ändern.", "Who plans and votes?": "Wer plant und stimmt ab?", "May fix dishes without a vote and clear days": "Darf Gerichte ohne Abstimmung festlegen und Tage leeren", "📌 decides": "📌 entscheidet", "No people found in Home Assistant.": "Keine Personen in Home Assistant gefunden.", "“📌 decides” may fix dishes without a vote and clear days. Settings stay with the Home Assistant administrators.": "„📌 entscheidet“ darf Gerichte ohne Abstimmung festlegen und Tage leeren. Die Einstellungen bleiben bei den Administratoren von Home Assistant.", "✨ AI": "✨ KI", "The AI reads recipes from text and photos, plans varied weeks, sorts the shopping list and can translate Fooodie. Pick one – an AI already set up in Home Assistant is easiest (Fooodie never sees its key).": "Die KI liest Rezepte aus Text und Fotos, plant abwechslungsreiche Wochen, sortiert die Einkaufsliste und kann Fooodie übersetzen. Wähle eine – am einfachsten eine, die schon in Home Assistant eingerichtet ist (Fooodie sieht ihren Schlüssel nie).", "Test the AI": "KI testen", "Asking the AI …": "Frage die KI …", "✓ The AI answers ({0}).": "✓ Die KI antwortet ({0}).", "✗ No answer: {0}": "✗ Keine Antwort: {0}", "no AI set up": "keine KI eingerichtet", "Without AI Fooodie still works – recipes from sites with recipe data, written by hand, planning and voting.": "Ohne KI geht Fooodie trotzdem – Rezepte von Seiten mit Rezeptdaten, selbst geschrieben, planen und abstimmen.", "🛒 Shopping list": "🛒 Einkaufsliste", "Fooodie puts the ingredients of the planned dishes on a to-do list in Home Assistant – the built-in shopping list, Bring!, Todoist … Ingredients are added up and sorted by shop section.": "Fooodie setzt die Zutaten der geplanten Gerichte auf eine To-do-Liste in Home Assistant – die eingebaute Einkaufsliste, Bring!, Todoist … Gleiche Zutaten werden zusammengerechnet und nach Abteilungen sortiert.", "📥 Recipes": "📥 Rezepte", "Bring your recipes along: from Mealie in one go, or later with ＋ Recipe (link, text, photo, PDF or written yourself).": "Bring deine Rezepte mit: aus Mealie in einem Rutsch oder später mit ＋ Rezept (Link, Text, Foto, PDF oder selbst geschrieben).", "💾 Storage": "💾 Speicher", "Recipe pictures need space. If Home Assistant runs on a small disk, Fooodie can move them to a network storage (NAS). Add one in Home Assistant under Settings → System → Storage → “Add network storage” (usage “Share”), then pick it here.": "Rezeptbilder brauchen Platz. Läuft Home Assistant auf einer kleinen Platte, kann Fooodie sie auf einen Netzwerkspeicher (NAS) auslagern. Den legst du in Home Assistant unter Einstellungen → System → Speicher → „Netzwerkspeicher hinzufügen“ an (Verwendung „Share“) und wählst ihn hier aus.", "🌍 Language": "🌍 Sprache", "✅ Done": "✅ Fertig", "Fooodie is ready. Next: add a few recipes with ＋ Recipe, then let the ✨ AI plan the week or suggest dishes yourself. Everything set here can be changed in ⚙ Settings.": "Fooodie ist bereit. Als Nächstes ein paar Rezepte mit ＋ Rezept hinzufügen, dann die ✨ KI die Woche planen lassen oder selbst Gerichte vorschlagen. Alles hier Eingestellte lässt sich unter ⚙ Einstellungen ändern.", "← Back": "← Zurück", "Skip": "Überspringen", "Next →": "Weiter →", "Start with Fooodie": "Mit Fooodie loslegen", "Fooodie is set up – have fun!": "Fooodie ist eingerichtet – viel Spaß!", "Some sites block automatic downloads: open the recipe in your own browser, copy it with the bookmarklet (⚙ Settings → Import) and paste it below.": "Manche Seiten sperren automatische Abrufe: Rezept im eigenen Browser öffnen, mit dem Lesezeichen kopieren (⚙ Einstellungen → Import) und unten einfügen.", "With “–” at the top of the window the import keeps running in the background. For sites that block imports there is a bookmarklet under ⚙ Settings → Import.": "Mit „–“ oben im Fenster läuft der Import im Hintergrund weiter. Für Seiten, die Importe sperren, gibt es unter ⚙ Einstellungen → Import ein Lesezeichen.", "recipe": "Rezept", "No recipes yet": "Noch keine Rezepte", "Add your first recipes: paste a link, a recipe text or a photo – or write one yourself.": "Füge die ersten Rezepte hinzu: Link, Rezepttext oder Foto einfügen – oder selbst schreiben.", "Google": "Google"});
Object.assign(ESSEN_DE, {"Found in Home Assistant: {0} – pick one to use it.": "In Home Assistant gefunden: {0} – zum Benutzen eine auswählen.", "AI provider": "KI-Anbieter", "Own server": "Eigener Server", "OpenAI-compatible": "OpenAI-kompatibel", "Ask earlier": "Früher fragen", "Ask later": "Später fragen", "Remove provider": "Anbieter entfernen", "Address, e.g. ": "Adresse, z. B. ", "Model, e.g. ": "Modell, z. B. ", "Model name": "Modellname", "API key": "API-Schlüssel", "API key (if needed)": "API-Schlüssel (falls nötig)", "No own providers – Fooodie uses the AI from Home Assistant above.": "Keine eigenen Anbieter – Fooodie nutzt die KI aus Home Assistant oben.", "＋ Add provider": "＋ Anbieter hinzufügen", "Ollama": "Ollama", "Google Gemini": "Google Gemini", "Anthropic Claude": "Anthropic Claude", "OpenAI": "OpenAI", "OpenAI-compatible (OpenRouter, LM Studio, LocalAI …)": "OpenAI-kompatibel (OpenRouter, LM Studio, LocalAI …)"});
Object.assign(ESSEN_DE, {"Close": "Schließen", "Minimize": "Minimieren", "Help": "Hilfe", "{0} plans and votes": "{0} plant und stimmt ab"});
Object.assign(ESSEN_DE, {"🔄 Translate everything again": "🔄 Alles neu übersetzen", "Translate all texts again with the AI? Texts you changed by hand stay as they are.": "Alle Texte mit der KI neu übersetzen? Von Hand geänderte Texte bleiben, wie sie sind."});
Object.assign(ESSEN_DE, {"last cooked {0}": "zuletzt {0}"});
Object.assign(ESSEN_DE, {"Language": "Sprache", "On": "An", "✓ Built in, nothing to do:": "✓ Eingebaut, nichts zu tun:", "Advanced: correct a built-in language": "Für Fortgeschrittene: eingebaute Sprache korrigieren"});
Object.assign(ESSEN_DE, {"🌐 Translate into my language": "🌐 In meine Sprache übersetzen", "The AI translates title, ingredients and steps into {0}. Check it, then save.": "Die KI übersetzt Titel, Zutaten und Schritte (Sprache: {0}). Prüfe es, dann speichern.", "Translating … (takes about 10–60 seconds)": "Übersetze … (dauert etwa 10–60 Sekunden)", "Translated – please check, then save.": "Übersetzt – bitte prüfen, dann speichern.", "This recipe looks like it is in {0}.": "Das Rezept ist anscheinend auf {0}."});
Object.assign(ESSEN_DE, {"Check: everything fits": "Prüfung: alles passt", "Check: {0} hints": "Prüfung: {0} Hinweise", "Only with hints": "Nur mit Hinweis", "✨ Retranslate flagged texts ({0})": "✨ Texte mit Hinweis neu übersetzen ({0})", "Texts you changed by hand or that come with Fooodie are not translated again – correct them here.": "Von Hand geänderte und mitgelieferte Texte werden nicht neu übersetzt – korrigiere sie hier.", "empty": "leer", "placeholders differ": "Platzhalter fehlen oder sind anders", "wrong script": "falsche Schrift", "not translated": "nicht übersetzt", "formal address": "förmliche Anrede", "emoji missing": "Emoji fehlt", "line breaks differ": "Zeilenumbrüche anders", "much longer than the original": "viel länger als das Original"});
let ESSEN_SPRACHE = "en";
function essenSprache(h) {
  // 1. what this person picked with the EN/DE button (remembered per person), 2. app option, 3. HA user language
  let eigen = window.__essenGemerkt && window.__essenGemerkt.sprache;
  if (!eigen) { try { eigen = JSON.parse(localStorage.getItem("essen_sprache") || "null"); } catch (e) { /* none */ } }
  const ueb = window.__essenUeb || {};
  if (eigen === "de" || eigen === "en" || (eigen && ueb[eigen])) return eigen;
  const fest = window.FOOODIE_LANGUAGE;
  if (fest === "de" || fest === "en" || (fest && ueb[fest])) return fest;
  const l = essenHaSprache(h);
  if (l === "de") return "de";
  return ueb[l] ? l : "en";
}
function essenHaSprache(h) {
  let l = (h && ((h.locale && h.locale.language) || h.language)) || "";
  if (!l) { try { l = window.parent.document.documentElement.lang || ""; } catch (e) { /* other origin */ } }
  if (!l) l = navigator.language || "en";
  return String(l).toLowerCase().slice(0, 2);
}
function essenLocale() { return ESSEN_SPRACHE === "de" ? "de-DE" : ESSEN_SPRACHE === "en" ? "en-GB" : ESSEN_SPRACHE; }
function essenSprachName(c) { try { return new Intl.DisplayNames([essenLocale()], { type: "language" }).of(c) || c; } catch (e) { return c; } }
// Grob erkennen, in welcher Sprache ein Rezept geschrieben ist (häufige Wörter zählen) – nur für den Übersetzungs-Hinweis
const ESSEN_SPRACHWOERTER = {
  en: "the and with until into add stir minutes then heat over cook",
  de: "und die der das mit bis dann minuten zugeben etwas den im",
  es: "y el los las con hasta añadir minutos del una al se",
  fr: "et le les avec jusqu dans ajouter des une du au puis",
  nl: "en het met tot een toevoegen van op ze dan voeg minuten",
  it: "e il con fino aggiungere minuti gli della nel una poi le",
};
function essenRezeptSprache(r) {
  const woerter = [r.titel, ...(r.zutaten || []), ...(r.schritte || [])].join(" ").toLowerCase().match(/[\p{L}]+/gu) || [];
  const punkte = Object.entries(ESSEN_SPRACHWOERTER).map(([c, w]) => { const s = new Set(w.split(" ")); return [c, woerter.filter((x) => s.has(x)).length]; })
    .sort((a, b) => b[1] - a[1]);
  return punkte[0][1] >= 5 && punkte[0][1] >= 2 * punkte[1][1] ? punkte[0][0] : "";
}
function T(s, ...werte) {
  let key = s;
  if (Array.isArray(s)) key = s.reduce((a, x, i) => a + (i ? "{" + (i - 1) + "}" : "") + x, "");
  let text = key;
  if (ESSEN_SPRACHE === "de") { if (Object.prototype.hasOwnProperty.call(ESSEN_DE, key)) text = ESSEN_DE[key]; }
  else if (ESSEN_SPRACHE !== "en") { const u = (window.__essenUeb || {})[ESSEN_SPRACHE]; if (u && u[key]) text = u[key]; }
  return werte.length ? text.replace(/\{(\d+)\}/g, (m, i) => (werte[+i] !== undefined ? werte[+i] : m)) : text;
}

const ESSEN_LESEZEICHEN = T('javascript:(()=>{const f=o=>{if(!o||typeof o!==\'object\')return null;if(Array.isArray(o)){for(const x of o){const r=f(x);if(r)return r}return null}const t=o[\'@type\'];if(t===\'Recipe\'||(Array.isArray(t)&&t.includes(\'Recipe\')))return o;return f(o[\'@graph\'])||f(o.mainEntity)};let r=null;for(const s of document.querySelectorAll(\'script[type="application/ld+json"]\')){try{r=f(JSON.parse(s.textContent));if(r)break}catch(e){}}const txt=r?JSON.stringify(Object.assign({},r,{url:location.href,image:(x=>typeof x===\'string\'?x:Array.isArray(x)?(typeof x[0]===\'string\'?x[0]:x[0]&&(x[0].url||x[0].contentUrl)):x&&(x.url||x.contentUrl))(r.image)||(document.querySelector(\'meta[property="og:image"]\')||{}).content})):location.href+\'\\n\\n\'+document.body.innerText.slice(0,20000);const ok=()=>alert(r?\'Recipe copied \u2713\\nIn Fooodie: \uFF0B Recipe \u2192 paste into \u201CPaste recipe text\u201D (Ctrl+V or long-press).\':\'No recipe data found \u2013 page text copied.\\nPaste it in Fooodie under \u201CPaste recipe text\u201D.\');const alt=()=>{const a=document.createElement(\'textarea\');a.value=txt;document.body.appendChild(a);a.select();document.execCommand(\'copy\');a.remove();ok()};navigator.clipboard?navigator.clipboard.writeText(txt).then(ok,alt):alt()})()');
// 2 s schwarzes, stummes Mini-Video (16×16) – hält iPads/iPhones ohne Wake-Lock wach
const WACH_VIDEO = "data:video/mp4;base64,AAAAIGZ0eXBpc29tAAACAGlzb21pc28yYXZjMW1wNDEAAAXCbW9vdgAAAGxtdmhkAAAAAAAAAAAAAAAAAAAD6AAAB9AAAQAAAQAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAwAAAlt0cmFrAAAAXHRraGQAAAADAAAAAAAAAAAAAAABAAAAAAAAB9AAAAAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAABAAAAAABAAAAAQAAAAAAAkZWR0cwAAABxlbHN0AAAAAAAAAAEAAAfQAAAAAAABAAAAAAHTbWRpYQAAACBtZGhkAAAAAAAAAAAAAAAAAABAAAAAgABVxAAAAAAALWhkbHIAAAAAAAAAAHZpZGUAAAAAAAAAAAAAAABWaWRlb0hhbmRsZXIAAAABfm1pbmYAAAAUdm1oZAAAAAEAAAAAAAAAAAAAACRkaW5mAAAAHGRyZWYAAAAAAAAAAQAAAAx1cmwgAAAAAQAAAT5zdGJsAAAAunN0c2QAAAAAAAAAAQAAAKphdmMxAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAAABAAEABIAAAASAAAAAAAAAABFUxhdmM2MC4zMS4xMDIgbGlieDI2NAAAAAAAAAAAAAAAGP//AAAAMGF2Y0MBQsAK/+EAF2dCwAqmEXsBEAAAAwAQAAADACDxImEYAQAGaMhCDxMgAAAAEHBhc3AAAAABAAAAAQAAABRidHJ0AAAAAAAAClgAAApYAAAAGHN0dHMAAAAAAAAAAQAAAAIAAEAAAAAAFHN0c3MAAAAAAAAAAQAAAAEAAAAcc3RzYwAAAAAAAAABAAAAAQAAAAEAAAABAAAAHHN0c3oAAAAAAAAAAAAAAAIAAAKLAAAACwAAABhzdGNvAAAAAAAAAAIAAAYHAAAIsgAAApF0cmFrAAAAXHRraGQAAAADAAAAAAAAAAAAAAACAAAAAAAAB9AAAAAAAAAAAAAAAAEBAAAAAAEAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAAAAkZWR0cwAAABxlbHN0AAAAAAAAAAEAAAfQAAAEAAABAAAAAAIJbWRpYQAAACBtZGhkAAAAAAAAAAAAAAAAAAAfQAAAQoBVxAAAAAAALWhkbHIAAAAAAAAAAHNvdW4AAAAAAAAAAAAAAABTb3VuZEhhbmRsZXIAAAABtG1pbmYAAAAQc21oZAAAAAAAAAAAAAAAJGRpbmYAAAAcZHJlZgAAAAAAAAABAAAADHVybCAAAAABAAABeHN0YmwAAAB+c3RzZAAAAAAAAAABAAAAbm1wNGEAAAAAAAAAAQAAAAAAAAAAAAEAEAAAAAAfQAAAAAAANmVzZHMAAAAAA4CAgCUAAgAEgICAF0AVAAAAAAAfQAAAAT8FgICABRWIVuUABoCAgAECAAAAFGJ0cnQAAAAAAAAfQAAAAT8AAAAgc3R0cwAAAAAAAAACAAAAEAAABAAAAAABAAACgAAAAChzdHNjAAAAAAAAAAIAAAABAAAAAQAAAAEAAAACAAAACAAAAAEAAABYc3RzegAAAAAAAAAAAAAAEQAAABUAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAABAAAAAQAAAAEAAAAHHN0Y28AAAAAAAAAAwAABfIAAAiSAAAIvQAAABpzZ3BkAQAAAHJvbGwAAAACAAAAAf//AAAAHHNiZ3AAAAAAcm9sbAAAAAEAAAARAAAAAQAAAGJ1ZHRhAAAAWm1ldGEAAAAAAAAAIWhkbHIAAAAAAAAAAG1kaXJhcHBsAAAAAAAAAAAAAAAALWlsc3QAAAAlqXRvbwAAAB1kYXRhAAAAAQAAAABMYXZmNjAuMTYuMTAwAAAACGZyZWUAAALzbWRhdN4CAExhdmM2MC4zMS4xMDIAAjBADgAAAnQGBf//cNxF6b3m2Ui3lizYINkj7u94MjY0IC0gY29yZSAxNjQgcjMxMDggMzFlMTlmOSAtIEguMjY0L01QRUctNCBBVkMgY29kZWMgLSBDb3B5bGVmdCAyMDAzLTIwMjMgLSBodHRwOi8vd3d3LnZpZGVvbGFuLm9yZy94MjY0Lmh0bWwgLSBvcHRpb25zOiBjYWJhYz0wIHJlZj0xNiBkZWJsb2NrPTE6LTM6LTMgYW5hbHlzZT0weDE6MHgxMzEgbWU9dW1oIHN1Ym1lPTEwIHBzeT0xIHBzeV9yZD0yLjAwOjAuNzAgbWl4ZWRfcmVmPTEgbWVfcmFuZ2U9MjQgY2hyb21hX21lPTEgdHJlbGxpcz0yIDh4OGRjdD0wIGNxbT0wIGRlYWR6b25lPTIxLDExIGZhc3RfcHNraXA9MSBjaHJvbWFfcXBfb2Zmc2V0PS00IHRocmVhZHM9MSBsb29rYWhlYWRfdGhyZWFkcz0xIHNsaWNlZF90aHJlYWRzPTAgbnI9MCBkZWNpbWF0ZT0xIGludGVybGFjZWQ9MCBibHVyYXlfY29tcGF0PTAgY29uc3RyYWluZWRfaW50cmE9MCBiZnJhbWVzPTAgd2VpZ2h0cD0wIGtleWludD0yNTAga2V5aW50X21pbj0xIHNjZW5lY3V0PTQwIGludHJhX3JlZnJlc2g9MCByY19sb29rYWhlYWQ9NjAgcmM9Y3JmIG1idHJlZT0xIGNyZj0yMy4wIHFjb21wPTAuNjAgcXBtaW49MCBxcG1heD02OSBxcHN0ZXA9NCBpcF9yYXRpbz0xLjQwIGFxPTE6MS4yMACAAAAAD2WIggL5z///h6KAAKvPwAEYIAcBGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHAAAAB0GaHAXznUABGCAHARggBwEYIAcBGCAHARggBwEYIAcBGCAHARggBw==";

class AppleEssenCard extends HTMLElement {
  static getConfigForm() {
    return { schema: [
      { name: "groesse", selector: { select: { mode: "dropdown", options: [
        { value: "kalender", label: T("Calendar – just the week at a glance (use the sidebar to operate)") },
        { value: "kompakt", label: T("Compact – today and tomorrow") },
        { value: "tv", label: T("TV – planning round (for the “Meals TV” dashboard)") },
        { value: "woche", label: T("Week") },
        { value: "gross", label: T("Large – week with pictures, two wide columns") }] } } },
      { name: "tage", selector: { number: { min: 1, max: 14, mode: "box" } } },
      { name: "basis", selector: { text: {} } },
    ], computeLabel: (s) => ({ groesse: T("Size"), tage: T("Days"), basis: T("App address for images (http)") }[s.name]) };
  }
  static getStubConfig() { return { groesse: "woche", tage: 7 }; }
  setConfig(c) {
    this._c = { tage: 7, groesse: "woche", ...c };
    // alte Mealie-Kartenkonfiguration (basis auf Port 9000, config_entry_id, gruppe) wird übernommen: Bilder kommen jetzt von der App
    if (this._c.basis && /:9000/.test(this._c.basis)) this._c.basis = "";   // old setting
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" }).innerHTML = `<style>${AppleEssenCard.css}</style><div class="karte"></div><div class="ebene"></div><div class="hinten"></div>`;
      this._ro = new ResizeObserver(() => this._messen());
      if (this.isConnected) this._ro.observe(this);
    }
    // Bilder (https: als data:-URL über HA) für alle Essen-Karten auf dem Gerät gemeinsam merken – beim Seitenwechsel nicht neu holen
    this._bilder = window.__essenBilder = window.__essenBilder || {};
    this._rcache = this._rcache || {};
    this._offen = this._offen || null;
    if (this._ansicht === undefined && ["woche", "gross"].includes(this._c.groesse)) this._ansicht = this._gemerkt("ansicht", "woche");
    if (this._rsort === undefined) this._rsort = this._gemerkt("sortierung", "az");
    this._render();
  }
  set hass(h) {
    const erst = !this._h; this._h = h;
    ESSEN_SPRACHE = essenSprache(h);
    if (this._c && this._c.groesse === "tv") {
      // Fernseh-Ansicht folgt der Planungsrunde (sensor.fooodie_round) – sofort, ohne Nachfragen
      const st = h.states && h.states["sensor.fooodie_round"];
      const a = (st && st.attributes) || {};
      if (a.stand !== this._tvStand) {
        const neuLaden = a.start !== this._start || a.tage !== this._tvTage || this._tvStand === undefined || (a.stand || 0) > (this._tvStand || 0);
        this._tvStand = a.stand; this._runde = a; this._start = a.start || null; this._tvTage = a.tage || null;
        if (neuLaden) { this._zeit = 0; this._laden(); } else this._render();
      }
      return;
    }
    if (erst) this._merkenLaden();
    if (erst || Date.now() - (this._zeit || 0) > 2 * 60e3) this._laden();
  }
  getCardSize() { return { kalender: 4, kompakt: 4, woche: 9, gross: 12 }[this._c && this._c.groesse] || 9; }
  getGridOptions() { return { columns: 12, rows: this.getCardSize(), min_rows: 3 }; }
  connectedCallback() {
    this._uhr = setInterval(() => { if (!document.hidden) this._laden(); }, 2 * 60e3);
    if (this._ro) this._ro.observe(this);
  }
  disconnectedCallback() { clearInterval(this._uhr); if (this._ro) this._ro.disconnect(); this._wachAus(); }
  _messen() {
    const breit = this._c.groesse === "gross" && this.clientWidth >= 820;
    if (breit !== this._breit) { this._breit = breit; this._render(); }
  }

  // Merken: Sortierung, letzte Ansicht, Portionen je Rezept, Kochmodus-Bilder/Quer – pro Person auf dem Server (gilt auf allen
  // Geräten, auch wenn die HA-App zwischen Heim- und Nabu-Casa-Adresse wechselt), dazu lokal als schneller Zwischenstand.
  _gemerkt(name, standard) {
    const s = window.__essenGemerkt;
    if (s && name in s) return s[name];
    try { const v = localStorage.getItem("essen_" + name); return v === null ? standard : JSON.parse(v); } catch (e) { return standard; }
  }
  _merk(name, wert) {
    try { localStorage.setItem("essen_" + name, JSON.stringify(wert)); } catch (e) { /* egal */ }
    if (window.__essenGemerkt) window.__essenGemerkt[name] = wert;
    if (!this._wer) return;
    const z = (window.__essenMerkZeit = window.__essenMerkZeit || {});
    clearTimeout(z[name]);
    z[name] = setTimeout(() => this._api("merken", { name, wert }).catch(() => { /* nächstes Mal */ }), 600);
  }
  async _merkenLaden() {
    if (!this._wer || window.__essenGemerkt) return;
    if (!window.__essenMerkLaden) window.__essenMerkLaden = this._api(`merken?wer=${encodeURIComponent(this._wer)}`).catch(() => null);
    const s = await window.__essenMerkLaden;
    if (!s || window.__essenGemerkt) { if (s) this._merkenAnwenden(); return; }
    // Erstes Mal: was nur lokal gemerkt war, auf den Server übernehmen
    for (const n of ["sortierung", "ansicht", "kochbilder", "kochquer", "portionen"]) {
      if (!(n in s)) { try { const v = localStorage.getItem("essen_" + n); if (v !== null) { s[n] = JSON.parse(v); this._api("merken", { name: n, wert: s[n] }).catch(() => {}); } } catch (e) { /* egal */ } }
    }
    window.__essenGemerkt = s;
    this._merkenAnwenden();
  }
  _merkenAnwenden() {
    const s = window.__essenGemerkt || {};
    let neu = false;
    const sp = essenSprache(this._h);           // Sprache dieser Person (auf einem anderen Gerät gewählt) kam erst jetzt an
    if (sp !== ESSEN_SPRACHE) { ESSEN_SPRACHE = sp; this._rz = null; this._rcache = {}; this._fl = null; this._zeit = 0; this._laden(); neu = true; }
    if (s.sortierung && s.sortierung !== this._rsort) { this._rsort = s.sortierung; neu = true; }
    if (s.ansicht && this._ansicht !== undefined && s.ansicht !== this._ansicht && !this._ebeneOffen()) { this._ansicht = s.ansicht; neu = true; }
    if (s.portionen) this._portionen = s.portionen;
    if (neu && !this._ebeneOffen()) this._render();
  }
  _ebeneOffen() { const e = this.shadowRoot && this.shadowRoot.querySelector(".ebene"); return !!(e && e.children.length); }

  _tage() {
    if (this._c.groesse === "kompakt") return 2;
    if (this._c.groesse === "kalender") return this._c.tage;
    if (this._c.groesse === "tv") return this._tvTage || this._c.tage;
    if (!this._tageWahl) { try { this._tageWahl = Number(localStorage.getItem("essen_tage")) || 0; } catch (e) { this._tageWahl = 0; } }
    return this._tageWahl || this._c.tage;
  }
  _zeitraum(delta, tage) {
    if (tage) { this._tageWahl = tage; try { localStorage.setItem("essen_tage", String(tage)); } catch (e) { /* egal */ } }
    if (delta === 0) this._start = null;
    else if (delta) {
      const basis = new Date((this._start || this._iso(new Date())) + "T12:00");
      basis.setDate(basis.getDate() + delta * this._tage());
      this._start = this._iso(basis) === this._iso(new Date()) ? null : this._iso(basis);
    }
    this._offen = null; this._zeit = 0; this._laden();
    this._fokus({ start: this._start, tage: this._tage(), datum: null });
  }
  get _wer() { return (this._h && this._h.user && this._h.user.name) || ""; }
  get _darf() { return !!(this._plan && this._plan.waehler.includes(this._wer)); }
  // admin buttons only in the sidebar: there the HA user is verified (the app rejects admin actions from the dashboard)
  get _admin() { return !!(this._c && this._c.direkt && this._plan && (this._plan.admins || []).includes(this._wer)); }
  _vor(n) { return n.split(" ")[0]; }

  async _api(pfad, daten) {
    const post = daten !== undefined;
    if (this._c.direkt) {
      const r = await fetch(`${this._c.direkt}/api/${pfad}`, post ? { method: "POST", headers: { "Content-Type": "application/json", "X-Language": ESSEN_SPRACHE },
        body: JSON.stringify({ wer: this._wer, ...daten }) } : { cache: "no-store", headers: { "X-Language": ESSEN_SPRACHE } });
      let inhalt = null; try { inhalt = await r.json(); } catch (e) { /* leer */ }
      if (!r.ok) throw new Error((inhalt && inhalt.fehler) || T`App not responding (${r.status})`);
      return inhalt;
    }
    const r = await this._h.callWS({ type: "call_service", domain: "rest_command", service: post ? (this._c.post || "fooodie_post") : (this._c.get || "fooodie_get"),
      service_data: post ? { pfad: pfad + (pfad.includes("?") ? "&" : "?") + "lang=" + ESSEN_SPRACHE, daten: { wer: this._wer, schluessel: this._personSchluessel(), ...daten } } : { pfad: this._mitSchluessel(pfad + (pfad.includes("?") ? "&" : "?") + "lang=" + ESSEN_SPRACHE) }, return_response: true });
    const a = (r && r.response) || {};
    let inhalt = a.content;
    if (typeof inhalt === "string") { try { inhalt = JSON.parse(inhalt); } catch (e) { /* bleibt Text */ } }
    if (a.status !== 200) throw new Error((inhalt && inhalt.fehler) || T`App not responding (${a.status || T("no response")})`);
    return inhalt;
  }
  // Dashboard-Karten: dieses Gerät gehört dieser Person (Schlüssel bekommt die Seitenleiste, wo HA sicher sagt, wer man ist)
  _mitSchluessel(pfad) {          // reading via rest_command (GET): send the device key (for "registered only")
    const k = this._personSchluessel();
    return k ? `${pfad}${pfad.includes("?") ? "&" : "?"}schluessel=${encodeURIComponent(k)}` : pfad;
  }
  _personSchluessel() { try { return localStorage.getItem("fooodie_person:" + this._wer) || undefined; } catch (e) { return undefined; } }
  async _geraetBestaetigen() {
    if (!this._wer || this._geraetLaeuft) return;
    this._geraetLaeuft = true;            // einmal je Sitzung: gilt der Schlüssel noch (gelöscht, ersetzt)? sonst neuer
    try {
      const alt = this._personSchluessel() || "";
      const daten = { alt };
      if (!this._c.direkt) {
        // Dashboard-Karte: die HA-Anmeldung dieses Geräts mitschicken – die App fragt HA, wem sie gehört, und speichert sie nicht.
        // So muss niemand erst die Seitenleiste öffnen.
        const auth = this._h && this._h.auth;
        if (!auth || !auth.data) return;
        if (auth.expired && auth.refreshAccessToken) await auth.refreshAccessToken();
        daten.ha_token = auth.data.access_token;
      }
      const r = await this._api("geraet", daten);
      if (r && r.schluessel && (!r.wer || r.wer === this._wer)) {
        localStorage.setItem("fooodie_person:" + this._wer, r.schluessel);
        if (r.schluessel !== alt && !this._c.direkt) { this._rz = null; this._datenStand = null; this._zeit = 0; this._laden(); }    // jetzt mit Rezepten & Ändern
      }
    } catch (e) { /* nächstes Mal */ }
  }
  async _laden() {
    if (!this._h || this._laedt) return;
    this._laedt = true; this._zeit = Date.now();
    try {
      let [p, s, v] = await Promise.all([this._api(`plan?tage=${this._tage()}${this._start ? "&start=" + this._start : ""}${this._wer ? "&wer=" + encodeURIComponent(this._wer) : ""}`), this._api("status"),
        this._api("bestand").catch(() => null)]);
      if (s && s.vorrat === false) v = null;      // Vorrat in den App-Einstellungen (HA) abgeschaltet
      const stand = JSON.stringify([p, s, v]);
      const gleich = stand === this._datenStand && !this._fehler;      // nicht this._stand – das ist die Import-Fortschrittsanzeige
      this._plan = p; this._status = s; this._vorrat = v; this._fehler = null; this._datenStand = stand;
      this._laedt = false;
      if (!gleich) this._render();
      this._uebLaden();
      if (s && s.einrichtung && this._c.direkt && !this._einrichtungGezeigt && !this.shadowRoot.querySelector(".ebene .fenster")) {
        this._einrichtungGezeigt = true;             // first start: guided setup (HA administrators only)
        this._zeige("einrichtung");
        return;
      }
      this._geraetBestaetigen();
      this._wischPruefen();
      return;
    } catch (e) { this._fehler = String(e.message || e); this._datenStand = null; }
    this._laedt = false;
    this._render();
  }
  // ---------- Wisch-Abstimmung: Karten, zu denen man noch nichts gesagt hat
  // translation into the Home Assistant language (made by the AI, see Settings → Language)
  async _uebLaden(neu) {
    const da = (this._status && this._status.sprachen) || [];
    const wunsch = da;                                   // all translated languages (small) – the language button offers them
    const ueb = window.__essenUeb = window.__essenUeb || {};
    let geladen = false;
    for (const c of wunsch) {
      if (ueb[c] && !neu) continue;
      try { ueb[c] = (await this._api(`sprache/${c}`)).texte || {}; geladen = true; } catch (e) { /* later */ }
    }
    if (!geladen) return;
    const alt = ESSEN_SPRACHE; ESSEN_SPRACHE = essenSprache(this._h);
    if (alt !== ESSEN_SPRACHE || neu) { this._rz = null; this._rcache = {}; this._fl = null; this._zeit = 0; this._render(); this._laden(); }
  }
  async _wischPruefen() {
    if (!this._darf || this._wischOffen || ["tv", "kalender", "kompakt"].includes(this._c.groesse)) return;
    if (this.shadowRoot.querySelector(".ebene").children.length) return;   // Fenster oder Kochmodus offen – nicht dazwischenfunken
    let r; try { r = await this._api(`abstimmung?wer=${encodeURIComponent(this._wer)}`); } catch (e) { return; }
    if (this._wischOffen || this.shadowRoot.querySelector(".ebene").children.length) return;   // inzwischen etwas anderes geöffnet
    const neu = (r.karten || []).filter((k) => !(this._wischGesehen || new Set()).has(k.vorschlag_id));
    if (neu.length) this._zeige("wischen", { karten: r.karten, von: r.von });
  }
  async _abstimmungSchicken() {
    const [a] = this._tagName(this._plan.tage[0].datum), [b] = this._tagName(this._plan.tage[this._plan.tage.length - 1].datum);
    if (!confirm(T`Send the plan ${a} to ${b} out for a vote? Everyone else gets a notification on their phone.`)) return;
    const r = await this._tu(() => this._api("abstimmung", { start: this._plan.tage[0].datum, tage: this._tage() }));
    if (r) this._meldung(r.benachrichtigt && r.benachrichtigt.length
      ? `Geschickt an ${r.benachrichtigt.map((n) => this._vor(n)).join(", ")}` : T("Put up for a vote (no phones set up)"));
  }

  async _tu(fn, nachher = true) {
    try { const r = await fn(); if (nachher) { this._zeit = 0; await this._laden(); } return r; }
    catch (e) { this._meldung(String(e.message || e), true); return null; }
  }
  _meldung(text, fehler) {
    const m = this._el("div", "toast" + (fehler ? " rot" : ""), text);
    this.shadowRoot.append(m); setTimeout(() => m.remove(), fehler ? 6000 : 3500);
  }

  // ---------- Bilder: Seitenleiste und http-Dashboard direkt von der App, sonst (https) über HA als data:-URL
  _bild(id, el, gross, v = 1) {
    const datei = `${id}${gross ? "" : "_klein"}.jpg?v=${v}`;     // v = Bildversion: neues Bild -> neue Adresse
    if (this._c.direkt) { el.src = `${this._c.direkt}/bild/${datei}`; return; }
    if (location.protocol === "http:" && this._c.basis) { el.src = `${this._c.basis}/bild/${datei}`; return; }
    const key = `${id}:${v}`;
    if (this._bilder[key]) { el.src = this._bilder[key]; return; }
    const laufend = window.__essenBilderLaden = window.__essenBilderLaden || {};      // gleiches Bild nur einmal gleichzeitig holen
    if (!laufend[key]) laufend[key] = this._api(`bild64/${id}`).then((r) => { if (r && r.bild) this._bilder[key] = r.bild; return r && r.bild; })
      .finally(() => { delete laufend[key]; });
    laufend[key].then((b) => { if (b) el.src = b; else el.remove(); }).catch(() => el.remove());
  }
  _schrittBild(r, i, ersatz) {
    const v = (r.schritt_bilder || [])[i];
    if (v) { const b = this._el("div", "sbild"); const img = this._el("img"); img.alt = ""; img.onerror = () => b.remove(); this._bild(`${r.id}_s${i}`, img, true, v); b.append(img); return b; }
    if (ersatz && r.bild) { const b = this._el("div", "sbild rezeptfoto"); const img = this._el("img"); img.alt = ""; img.onerror = () => b.remove(); this._bild(r.id, img, true, r.bild); b.append(img); return b; }
    return null;
  }
  // ⭐ 1–5: eigene Bewertung für ein Gericht an einem Tag (nochmal auf denselben Stern = zurücknehmen)
  _sterne(rezeptId, datum, meine, nachher) {
    const w = this._el("div", "sterne");
    for (let n = 1; n <= 5; n++) {
      const b = this._knopf(n <= (meine || 0) ? "★" : "☆", async () => {
        const neu = n === meine ? 0 : n;
        const r = await this._tu(() => this._api("bewertung", { rezept_id: rezeptId, datum, sterne: neu }));
        if (r) { this._meldung(neu ? T`${neu} ★ saved` : T("Rating removed")); if (nachher) nachher(neu); }
      }, "stern" + (n <= (meine || 0) ? " an" : ""));
      b.title = `${n} Stern${n > 1 ? "e" : ""}`;
      w.append(b);
    }
    return w;
  }
  _bildKasten(r, cls = "bild", gross = false) {
    const b = this._el("div", cls);
    b.append(this._el("span", "platzhalter", (r && r.emoji) || "🍽"));
    if (r && r.bild) { const img = this._el("img"); img.alt = ""; img.loading = "lazy"; img.onerror = () => img.remove(); this._bild(r.rezept_id || r.id, img, gross, r.bild); b.append(img); }
    return b;
  }

  // Segment-Knöpfe im Glas-Stil statt <select>: liefert Element mit .wert, ruft beiAenderung(wert)
  _segment(optionen, wert, beiAenderung) {
    const um = this._el("div", "umschalter");
    um.wert = wert;
    const knoepfe = optionen.map(([w, text]) => {
      const b = this._knopf(text, () => { um.wert = w; knoepfe.forEach((k) => k.classList.toggle("an", k.dataset.w === w)); if (beiAenderung) beiAenderung(w); }, "seg" + (w === wert ? " an" : ""));
      b.dataset.w = w;
      return b;
    });
    um.append(...knoepfe);
    return um;
  }
  _el(t, c, x) { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; }
  _knopf(text, fn, cls = "knopf") {
    const b = this._el("button", cls, text); b.addEventListener("click", (e) => { e.stopPropagation(); fn(); });
    if (text === "✕" || text === "–") b.setAttribute("aria-label", text === "✕" ? T("Close") : T("Minimize"));   // Symbol ohne Namen für Vorlesehilfen
    return b;
  }
  _iso(d) { return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; }
  _tagName(iso) {
    const h = this._iso(new Date()), m = this._iso(new Date(Date.now() + 864e5));
    const d = new Date(iso + "T12:00");
    return [iso === h ? T("Today") : iso === m ? T("Tomorrow") : d.toLocaleDateString(essenLocale(), { weekday: "long" }), d.toLocaleDateString(essenLocale(), { day: "numeric", month: "long" })];
  }
  _seitenleiste() {
    history.pushState(null, "", "/local_familie_essen");
    window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
  }

  // ---------- Hauptansicht
  _render() {
    if (this._ansicht === "vorrat" && !this._vorratAn()) this._ansicht = "woche";
    if (!this.shadowRoot) return;
    const k = this.shadowRoot.querySelector(".karte");
    const alteRechts = k.querySelector(".spalte.rechts"), merkOben = k.scrollTop;
    const merkRechts = alteRechts && alteRechts.dataset.datum === String(this._offen) ? alteRechts.scrollTop : 0;
    k.replaceChildren();
    k.className = `karte g-${this._c.groesse}${this._breit ? " breit" : ""}`;
    if (this._fehler && !this._plan && /^Kein Zugriff/.test(this._fehler)) {
      const b = this._el("div", "leer zu"); b.append(this._el("div", "zusymbol", "🔒"), this._el("h3", null, T("No access to Fooodie")),
        this._el("div", "klein", T("An admin can add you in the app settings (waehler or nur_lesen).")));
      k.append(b); return;
    }
    if (this._fehler && !this._plan) { k.append(this._el("div", "leer", T("Fooodie not reachable: ") + this._fehler)); return; }
    if (!this._plan) { k.append(this._el("div", "leer", T("Loading meal plan …"))); return; }
    if (this._c.groesse === "kalender") { this._kalender(k); return; }
    if (this._c.groesse === "tv") { this._tvAnsicht(k); return; }
    const kompakt = this._c.groesse === "kompakt";
    k.append(this._kopf(kompakt));
    if (!kompakt && this._ansicht === "rezepte") { k.append(this._rezepteAnsicht()); return; }
    if (!kompakt && this._ansicht === "vorrat" && this._vorratAn()) { k.append(this._vorratAnsicht()); return; }
    if (!kompakt && this._rundeAktiv) {
      const b = this._el("div", "banner tvbanner");
      const z = this._el("div", "reihe");
      z.append(this._el("span", null, T("📺 Planning on the TV – whatever you tap, everyone sees.")), this._knopf(T("End"), () => this._rundeEnde(), "knopf"));
      b.append(z); k.append(b);
    }
    if (!kompakt) k.append(this._zeitLeiste());
    for (const p of this._plan.plaene) {
      if (p.art !== "hand" || p.genehmigt) continue;
      const b = this._el("div", "banner");
      b.append(this._el("div", null, T`Plan by ${this._vor(p.von)} is waiting for approval – in favour: ${p.freigaben.map((x) => this._vor(x)).join(", ")} (${p.freigaben.length}/${this._plan.waehler.length})`));
      const z = this._el("div", "reihe");
      if (this._darf && !p.freigaben.includes(this._wer)) {
        z.append(this._knopf(T("👍 Approve the whole plan"), () => this._tu(() => this._api("plan/genehmigen", { plan_id: p.id }))));
        if (!kompakt) z.append(this._el("span", "klein", T("or tap a day and suggest something else")));
      }
      if (this._admin) z.append(this._knopf(T("✅ Approve for everyone"), () => this._tu(() => this._api("plan/fuer_alle", { plan_id: p.id })), "knopf blau"));
      if (z.children.length) b.append(z);
      k.append(b);
    }
    if (!kompakt) for (const h of this._plan.hinweise || []) k.append(this._el("div", "hinweis", "⚠︎ " + h.text));

    const tage = kompakt ? this._plan.tage.slice(0, 2) : this._plan.tage;
    if (this._breit) {
      const wahl = tage.find((t) => t.datum === this._offen) || tage[0];
      const gitter = this._el("div", "gitter"), links = this._el("div", "spalte"), rechts = this._el("div", "spalte rechts");
      tage.forEach((t, i) => links.append(i === 0 ? this._held(t, t === wahl) : this._tag(t, t === wahl)));
      rechts.append(this._detailSpalte(wahl));
      gitter.append(links, rechts);
      k.append(gitter);
      // Rechte Spalte klebt oben und scrollt für sich – nie höher als der sichtbare Bereich, sonst kommt man nicht ans Ende
      rechts.dataset.datum = String(this._offen);
      const sicht = k.scrollHeight > k.clientHeight + 1 ? Math.min(k.clientHeight, window.innerHeight) : window.innerHeight - 70;      // Karte scrollt selbst / ganze Seite scrollt (HA-Kopfleiste)
      rechts.style.maxHeight = Math.max(320, sicht - 32) + "px";
      k.scrollTop = merkOben; rechts.scrollTop = merkRechts;
    } else {
      tage.forEach((t, i) => k.append(i === 0 ? this._held(t) : this._tag(t)));
    }
    if (this._fehler) k.append(this._el("div", "klein", T("Refresh failed: ") + this._fehler));
  }

  // ---------- Fernseh-Ansicht der Planungsrunde: Woche groß als Kalender, gewählter Tag hervorgehoben, gewähltes Rezept groß
  _tvAnsicht(k) {
    const a = this._runde || {};
    const tage = this._plan.tage;
    const fmt = (iso) => new Date(iso + "T12:00").toLocaleDateString(essenLocale(), { day: "numeric", month: "long" });
    const kopf = this._el("div", "tvkopf");
    kopf.append(this._el("div", "tvtitel", T("Meal plan")), this._el("div", "tvzeit", tage.length ? `${fmt(tage[0].datum)} – ${fmt(tage[tage.length - 1].datum)}` : ""));
    if (a.wer) kopf.append(this._el("div", "tvwer", T`📺 Planning with ${this._vor(a.wer)}`));
    k.append(kopf);
    const reihe = this._el("div", "kalender tvkalender");
    const heute = this._iso(new Date());
    for (const t of tage) {
      const d = new Date(t.datum + "T12:00");
      const g = t.vorschlaege.find((v) => v.id === t.gewinner);
      const z = this._el("div", "ktag" + (t.datum === heute ? " heute" : "") + (t.datum === a.datum ? " fokus" : "") + (g ? "" : " frei"));
      const kz = this._el("div", "ktagkopf");
      kz.append(this._el("b", null, t.datum === heute ? T("Today") : d.toLocaleDateString(essenLocale(), { weekday: "long" })), this._el("span", null, d.toLocaleDateString(essenLocale(), { day: "numeric", month: "numeric" })));
      z.append(kz, g ? this._bildKasten(g, "kbild", true) : this._el("div", "kbild leerbild", "–"));
      z.append(this._el("div", "kname", g ? g.titel : t.sucht ? T("🔎 searching") : T("still free")));
      const n = t.vorschlaege.length;
      const st = { fest: T("📌 fixed"), mehrheit: T("✓ decided"), meiste: T("✓ decided"), ausgelost: T("🎲 drawn"), offen: T("⏳ open") }[t.status] || (n > 1 ? T`${n} suggestions` : "");
      if (st) z.append(this._el("div", "tvstatus", st));
      reihe.append(z);
    }
    k.append(reihe);
    if (a.rezept_id) {
      const ov = this._el("div", "tvrezept");
      k.append(ov);
      const zeig = (r) => {
        ov.replaceChildren();
        ov.append(this._bildKasten(r, "tvbild", true));
        const tx = this._el("div", "tvtext");
        tx.append(this._el("div", "tvrtitel", r.titel));
        const meta = [r.portionen && T`${r.portionen} servings`, r.minuten && T`${r.minuten} min`].filter(Boolean).join(" · ");
        if (meta) tx.append(this._el("div", "tvmeta", meta));
        if (r.zutaten.length) {
          const ul = this._el("ul"); for (const zz of r.zutaten.slice(0, 16)) ul.append(this._zLi(zz, 1));
          tx.append(ul);
        }
        ov.append(tx);
      };
      const id = Number(a.rezept_id);
      if (this._rcache[id]) zeig(this._rcache[id]);
      else this._api(`rezept/${id}`).then((r) => { this._rcache[id] = r; if ((this._runde || {}).rezept_id == id) zeig(r); }).catch(() => ov.remove());
    }
  }

  // ---------- Steuerung der Planungsrunde (Seitenleiste)
  get _rundeAktiv() { return !!(this._status && this._status.runde && this._status.runde.aktiv); }
  _fokus(d) {
    if (!this._rundeAktiv || this._c.groesse === "tv") return;
    Object.assign(this._status.runde, d);
    this._api("runde", d).catch(() => {});
  }
  async _rundeStart() {
    const r = await this._tu(() => this._api("runde", { aktion: "start", start: this._start || undefined, tage: this._tage() }), false);
    if (r) { this._status.runde = r; this._meldung(T("Planning on the TV – tap days and recipes, the TV shows along.")); this._render(); }
  }
  async _rundeEnde() {
    const r = await this._tu(() => this._api("runde", { aktion: "ende" }), false);
    if (r) { this._status.runde = r; this._render(); }
  }

  // Kalender: nur die Woche im Überblick (fürs Dashboard). Antippen öffnet die Seitenleiste „Fooodie“.
  _kalender(k) {
    const kopf = this._el("div", "kopf");
    kopf.append(this._el("div", "titel", T("Meal plan")));
    const scan = this._scanKnopf();             // nur am Wand-Tablet
    if (scan) kopf.append(scan);
    if (!this._c.direkt) kopf.append(this._knopf(T("Open ›"), () => this._seitenleiste(), "knopf"));
    k.append(kopf);
    const reihe = this._el("div", "kalender");
    const heute = this._iso(new Date());
    for (const t of this._plan.tage) {
      const d = new Date(t.datum + "T12:00");
      const g = t.vorschlaege.find((v) => v.id === t.gewinner);
      const z = this._el("button", "ktag" + (t.datum === heute ? " heute" : "") + (g ? "" : " frei"));
      const kopfz = this._el("div", "ktagkopf");
      kopfz.append(this._el("b", null, t.datum === heute ? T("Today") : d.toLocaleDateString(essenLocale(), { weekday: "short" })),
        this._el("span", null, d.toLocaleDateString(essenLocale(), { day: "numeric", month: "numeric" })));
      z.append(kopfz);
      z.append(g ? this._bildKasten(g, "kbild") : this._el("div", "kbild leerbild", "–"));
      const zeichen = { fest: "📌", mehrheit: "✓", meiste: "✓", ausgelost: "🎲", offen: "⏳", steht: "" }[t.status] || "";
      z.append(this._el("div", "kname", g ? g.titel : "frei"));
      if (zeichen) z.append(this._el("div", "kstatus", zeichen));
      z.addEventListener("click", () => {
        if (g && g.rezept_id) return this._zeige("rezept", { id: g.rezept_id });
        if (!this._c.direkt) this._seitenleiste();
      });
      reihe.append(z);
    }
    k.append(reihe);
    if (this._fehler) k.append(this._el("div", "klein", T("Refresh failed: ") + this._fehler));
  }

  _kopf(kompakt) {
    const kopf = this._el("div", "kopf");
    const links = this._el("div", "kopflinks");
    links.append(this._el("div", "titel", kompakt ? T("Meal plan") : ({ rezepte: T("Recipes"), vorrat: T("Pantry") })[this._ansicht] || T("Meal plan")));
    if (!kompakt) {
      const um = this._el("div", "umschalter");
      for (const [wert, text] of [["woche", T("Week")], ["rezepte", T("Recipes")], ["vorrat", T("Pantry")]].filter(([w]) => w !== "vorrat" || this._vorratAn())) {
        um.append(this._knopf(text, () => { this._ansicht = wert; this._merk("ansicht", wert); this._render(); }, "seg" + ((this._ansicht || "woche") === wert ? " an" : "")));
      }
      links.append(um);
    }
    kopf.append(links);
    const leiste = this._el("div", "leiste");
    if (kompakt) {
      if (!this._c.direkt) leiste.append(this._knopf(T("Whole week ›"), () => this._seitenleiste(), "knopf"));
    } else if (this._darf) {
      // Eine Glasleiste für alles: Planen | Werkzeuge | Hilfe – Hauptaktion farbig getönt statt eigener Knopf
      const s = this._status || {};
      const bar = this._el("div", "werkzeug");
      const gruppe = () => { const g = this._el("div", "wkgruppe"); bar.append(g); return g; };
      const g1 = gruppe();
      if (this._rundeAktiv) g1.append(this._wk("tv", T("End TV"), () => this._rundeEnde(), "rot"));   // „Am Fernseher planen“ entfernt
      if ((this._ansicht || "woche") === "woche" && this._plan.tage.some((t) => t.vorschlaege.length))
        g1.append(this._wk("senden", T("Send for vote"), () => this._abstimmungSchicken()));
      if (!g1.children.length) g1.remove();
      gruppe().append(this._wk("funken", T("AI plan"), () => this._kiPlan(), "lila"),
        this._wk("plus", T("Recipe"), () => this._zeige("import")), this._wk("korb", T("Shopping"), () => this._zeige("einkauf"), "gruen"));
      if (s.ohne_quelle || s.vorschau) gruppe().append(this._wk("liste", T`Review ${s.ohne_quelle + s.vorschau}`, () => this._zeige("durchsehen"), "orange"));
      const g3 = gruppe();
      g3.append(this._wk("hilfe", "", () => this._zeige("verwaltung"))); g3.lastChild.title = T("Help"); g3.lastChild.setAttribute("aria-label", T("Help"));
      g3.append(this._sprachKnopf());
      g3.lastChild.title = T("Help");
      if (this._status && this._status.einstellen && this._c.direkt) { g3.append(this._wk("zahnrad", "", () => this._zeige("einstellungen"))); g3.lastChild.title = T("Settings"); }
      leiste.append(bar);
    } else leiste.append(this._el("span", "nurlesen", "nur ansehen"));
    // Wand-Tablet (Kiosk Satellite): leere Packung scannen -> Einkaufsliste (auch für den Kiosk-Benutzer, der sonst nur ansieht)
    const scan = this._scanKnopf();
    if (scan) leiste.prepend(scan);
    kopf.append(leiste);
    return kopf;
  }
  // Knopf der Glasleiste: Linien-Symbol (wie SF Symbols) + Text, optional farbig getönt
  // EN/DE: switches at once – no saving, no page reload; remembered per person
  _sprachKnopf() {
    // cycles through English, German and the languages the AI translated
    const alle = ["en", "de", ...Object.keys(window.__essenUeb || {}).filter((c) => !["en", "de"].includes(c))];
    // shows the CURRENT language; tapping opens the list (each language in its own name)
    const s = this._el("select", "wk sprachwahl");
    s.title = T("Language");
    s.setAttribute("aria-label", T("Language"));
    const eigenName = (c) => { try { const n = new Intl.DisplayNames([c], { type: "language" }).of(c); return n[0].toUpperCase() + n.slice(1); } catch (e) { return c; } };
    const kurz = () => { for (const o of s.options) o.textContent = o.value.toUpperCase(); };
    const lang = () => { for (const o of s.options) o.textContent = `${o.value.toUpperCase()} · ${eigenName(o.value)}`; };
    for (const c of alle) { const o = this._el("option", null, c.toUpperCase()); o.value = c; s.append(o); }
    s.value = alle.includes(ESSEN_SPRACHE) ? ESSEN_SPRACHE : "en";
    s.addEventListener("pointerdown", lang); s.addEventListener("focus", lang); s.addEventListener("keydown", lang);
    s.addEventListener("blur", kurz);
    s.addEventListener("change", () => { kurz(); if (s.value !== ESSEN_SPRACHE) this._spracheWechseln(s.value); });
    return s;
  }
  async _spracheWechseln(s) {
    this._merk("sprache", s);
    ESSEN_SPRACHE = s;
    this._rz = null; this._rcache = {};          // server texts (filters, messages) come in the new language
    this._zeit = 0;
    this._render();
    try { await this._laden(); } catch (e) { /* stays as it is */ }
    this._render();
  }
  _wk(ikon, text, fn, farbe) {
    const b = this._knopf("", fn, "wk" + (text ? "" : " rund") + (farbe ? " " + farbe : ""));
    b.append(this._ikon(ikon)); if (text) b.append(this._el("span", null, text));
    return b;
  }
  _ikon(n) {
    const P = {
      tv: '<rect x="3" y="5" width="18" height="12" rx="2.5"/><path d="M8 21h8M12 17v4"/>',
      senden: '<path d="M21 3 10 14"/><path d="M21 3l-7 18-4-7-7-4z"/>',
      funken: '<path d="M12 3l1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/>',
      stift: '<path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16z"/><path d="M13.5 6.5l4 4"/>',
      plus: '<path d="M12 5v14M5 12h14"/>',
      korb: '<path d="M3 4h2l2.4 11.2a2 2 0 0 0 2 1.6h7.7a2 2 0 0 0 2-1.5L21 8H6.2"/><circle cx="10" cy="20.5" r="1"/><circle cx="17" cy="20.5" r="1"/>',
      liste: '<path d="M9 6h11M9 12h11M9 18h11"/><path d="M4 6h.01M4 12h.01M4 18h.01"/>',
      hilfe: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6v.6"/><path d="M12 17h.01"/>',
      zahnrad: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
      kamera: '<path d="M4 8h3l2-3h6l2 3h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z"/><circle cx="12" cy="13" r="3.5"/>',
    };
    const i = this._el("span", "ik");
    i.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">${P[n] || ""}</svg>`;
    return i;
  }
  _scanKnopf() {
    const scan = this._scanTaste();
    if (!scan) return null;
    const bar = this._el("div", "werkzeug");
    bar.append(this._wk("kamera", T("Scan package"), async () => {
      try { await this._h.callService("button", "press", { entity_id: scan }); this._meldung(T("Hold the package in front of the camera …")); }
      catch (e) { this._meldung(T("Scanner won't start: ") + (e.message || e)); }
    }, "blau"));
    return bar;
  }
  // Scan-Taste des Plugins „Barcode Scanner“ – nur auf dem Wand-Tablet (Kiosk Satellite) und nur, wenn HA sie kennt
  _scanTaste() {
    let kiosk = false;
    try { kiosk = !!(window.kioskSatellite || (window.parent && window.parent.kioskSatellite)); } catch (e) { /* anderer Ursprung */ }
    if (!kiosk || !this._h || !this._h.states || !this._h.callService) return null;
    return Object.keys(this._h.states).find((id) => /^button\..*barcode_scanner_scan_barcode$/.test(id)) || null;
  }

  _statusText(t, g) {
    const fehlen = t.fehlen.map((x) => this._vor(x));
    const dafuer = g ? g.dafuer.map((x) => this._vor(x)) : [];
    const unb = g ? g.unbedingt.map((x) => this._vor(x)) : [];
    const wer = dafuer.length ? T` · in favour: ${dafuer.map((n) => unb.includes(n) ? n + " ⭐" : n).join(", ")}` : "";
    switch (t.status) {
      case "fest": return T`📌 set by ${this._vor(t.fest_von || T("Admin"))}`;
      case "mehrheit": return T("✓ majority") + wer;
      case "ausgelost": return T("🎲 drawn by lot (no majority)") + wer;
      case "meiste": return T("✓ most votes") + wer;
      case "steht": return (g.quelle === "ki" ? T("✨ AI plan") : g.quelle === "mealie" ? T("from Mealie") : T("Suggestion")) + wer + (fehlen.length && g.quelle !== "ki" ? T` · waiting for ${fehlen.join(", ")}` : "");
      case "offen": return T`⏳ still open – missing ${fehlen.join(", ")}` + wer;
      case "abgelehnt": return T("✗ all suggestions rejected");
      default: return "";
    }
  }

  _klick(t) {
    this._fokus({ datum: t.datum, rezept_id: null });
    if (!t.vorschlaege.length && this._darf) return this._zeige("waehlen", { datum: t.datum });
    if (this._breit) this._offen = t.datum;
    else this._offen = this._offen === t.datum ? null : t.datum;
    this._render();
  }

  // Großes Bild für den ersten Tag (meist heute)
  _held(t, aktiv) {
    const [name, datum] = this._tagName(t.datum);
    const box = this._el("div", "tag");
    const g = t.vorschlaege.find((v) => v.id === t.gewinner);
    const h = this._el("button", "held" + (aktiv ? " aktiv" : "") + (g ? "" : " frei"));
    if (g) h.append(this._bildKasten(g, "heldbild", true));
    const ueber = this._el("div", "ueber");
    const zeile = this._el("div", "heldtag"); zeile.append(this._el("b", null, name), this._el("span", null, datum));
    if (t.vorschlaege.length > 1) zeile.append(this._el("span", "zahl", T`${t.vorschlaege.length} suggestions`));
    ueber.append(zeile);
    if (g) {
      ueber.append(this._el("div", "heldname", g.titel));
      const unten = this._el("div", "unten");
      const chip = this._statusChip(t, g); if (chip) unten.append(chip);
      unten.append(this._avatare(g));
      ueber.append(unten);
    } else {
      ueber.append(this._el("div", "heldname", t.sucht ? T("🔎 Searching for a recipe …") : t.status === "abgelehnt" ? T("All suggestions rejected") : T("Nothing planned yet")));
      if (this._darf) ueber.append(this._el("div", "heldmeta", T("Tap to suggest something")));
    }
    h.append(ueber);
    h.addEventListener("click", () => this._klick(t));
    this._ziehbar(h, t);
    box.append(h);
    if (!this._breit && this._offen === t.datum) box.append(this._details(t));
    return box;
  }

  _tag(t, aktiv) {
    const box = this._el("div", "tag");
    const g = t.vorschlaege.find((v) => v.id === t.gewinner);
    const offen = !this._breit && this._offen === t.datum;
    const z = this._el("button", "eintrag neu" + (g ? "" : " frei") + (aktiv ? " aktiv" : ""));
    z.append(this._plakette(t.datum));
    if (g) {
      z.append(this._bildKasten(g));
      const tx = this._el("div", "text");
      tx.append(this._el("div", "name", g.titel));
      if ((t.gaenge || []).length) tx.append(this._el("div", "menuezeile", t.gaenge.map((x) => ({ vorspeise: "🥗", beilage: "🍚", nachtisch: "🍰" })[x.art] + " " + x.titel).join(" · ")));
      const unten = this._el("div", "unten");
      const chip = this._statusChip(t, g); if (chip) unten.append(chip);
      unten.append(this._avatare(g));
      if (t.vorschlaege.length > 1) unten.append(this._el("span", "zahlchip", T`${t.vorschlaege.length} suggestions`));
      if ((t.fehlen || []).length && ["offen", "steht"].includes(t.status) && g.quelle !== "ki") unten.append(this._el("span", "meta", T("waiting for ") + t.fehlen.map((x) => this._vor(x)).join(", ")));
      tx.append(unten);
      z.append(tx, this._el("div", "pfeil", this._breit ? "›" : offen ? "⌃" : "⌄"));
    } else {
      const tx = this._el("div", "text");
      tx.append(this._el("div", "nix", t.sucht ? T("🔎 The AI is searching the web for a well-rated recipe …") : t.status === "abgelehnt" ? T("All suggestions rejected") : T("Nothing planned yet")));
      if (this._darf && !t.sucht) tx.append(this._el("div", "meta", T("Tap to suggest something")));
      z.append(tx, this._el("div", "pfeil plus", this._darf ? "＋" : ""));
    }
    z.addEventListener("click", () => this._klick(t));
    this._ziehbar(z, t);
    box.append(z);
    if (offen) box.append(this._details(t));
    return box;
  }

  // Datumsplakette wie im Kalender: Wochentag klein, Tag groß
  _plakette(iso) {
    const d = new Date(iso + "T12:00"), h = this._iso(new Date());
    const p = this._el("div", "plakette" + (iso === h ? " heute" : ""));
    p.append(this._el("span", null, iso === h ? T("Today") : d.toLocaleDateString(essenLocale(), { weekday: "short" }).replace(".", "")), this._el("b", null, String(d.getDate())));
    return p;
  }
  // Wer dafür ist – farbige Runden mit Anfangsbuchstaben (⭐ = unbedingt)
  _avatare(g) {
    const w = this._el("span", "avatare");
    const farben = ["#0A84FF", "#FF375F", "#30D158", "#FF9F0A", "#BF5AF2", "#64D2FF", "#FFD60A"];
    const alle = this._plan.waehler || [];
    for (const n of g.dafuer || []) {
      const a = this._el("i", (g.unbedingt || []).includes(n) ? "stern" : null, this._vor(n).slice(0, 1).toUpperCase());
      a.style.background = farben[Math.max(0, alle.indexOf(n)) % farben.length];
      const foto = this._fotos()[n];
      if (foto) { a.textContent = ""; a.classList.add("foto"); a.style.backgroundImage = `url("${foto}")`; }
      a.title = this._vor(n) + ((g.unbedingt || []).includes(n) ? T(" ⭐ must-have") : T(" is in favour"));
      w.append(a);
    }
    return w;
  }
  // Profilbilder aus HA (Personen): Name der Person = Name in „waehler“ (oder gleicher Vorname). Ohne Bild bleibt der farbige Kreis.
  _fotos() {
    if (this._fotoCache && Date.now() - this._fotoZeit < 60000) return this._fotoCache;
    let st = this._h && this._h.states;
    if (!st) { try { const ha = window.parent && window.parent !== window && window.parent.document.querySelector("home-assistant"); st = ha && ha.hass && ha.hass.states; } catch (e) { /* anderer Ursprung */ } }
    const m = {};
    if (st) {
      const personen = Object.values(st).filter((x) => x.entity_id.startsWith("person.") && x.attributes.entity_picture);
      for (const n of (this._plan && this._plan.waehler) || []) {
        const p = personen.find((x) => x.attributes.friendly_name === n) || personen.find((x) => this._vor(x.attributes.friendly_name || "") === this._vor(n));
        if (p) m[n] = p.attributes.entity_picture;
      }
    }
    this._fotoCache = m; this._fotoZeit = Date.now();
    return m;
  }
  _statusChip(t, g) {
    const art = { fest: [T("📌 fixed"), "blau"], mehrheit: [T("✓ majority"), "gruen"], meiste: [T("✓ most votes"), "gruen"], ausgelost: [T("🎲 drawn"), "lila"],
      offen: [T("⏳ open"), "orange"], abgelehnt: [T("✗ rejected"), "rot"] }[t.status];
    if (art) return this._el("span", "statuschip " + art[1], art[0]);
    if (t.status === "steht") return this._el("span", "statuschip grau", g.quelle === "ki" ? T("✨ AI plan") : T("Suggestion"));
    return null;
  }

  // Rechte Spalte (breit): Gericht des gewählten Tages mit Zutaten und Abstimmung
  _detailSpalte(t) {
    const d = this._el("div", "detail");
    const [name, datum] = this._tagName(t.datum);
    const kopf = this._el("div", "datum gross"); kopf.append(this._el("b", null, name), this._el("span", null, datum));
    d.append(kopf);
    const g = t.vorschlaege.find((v) => v.id === t.gewinner);
    if (g) {
      d.append(this._bildKasten(g, "detailbild", true));
      d.append(this._el("div", "detailname", g.titel));
      const unten = this._el("div", "unten");
      const chip = this._statusChip(t, g); if (chip) unten.append(chip);
      unten.append(this._avatare(g));
      const st = this._statusText(t, g); if (st) unten.append(this._el("span", "meta", st.replace(/^[^·]*· ?/, "")));
      d.append(unten);
      const zut = this._el("div", "zutaten"); d.append(zut);
      if (!g.aktivitaet) d.append(this._gekochtKnopf(t));
      const zeigen = (r) => {
        if (!r.zutaten.length) { zut.replaceChildren(this._el("div", "nix", r.status === "notiz" ? T("Note – no recipe") : T("No ingredients stored."))); return; }
        zut.replaceChildren(this._el("h4", null, T("Ingredients") + (r.portionen ? T` (${r.portionen} servings)` : "")));
        const ul = this._el("ul"); for (const z of r.zutaten.slice(0, 14)) ul.append(this._zLi(z, 1)); zut.append(ul);
        if (r.zutaten.length > 14) zut.append(this._el("div", "klein", T`… and ${r.zutaten.length - 14} more`));
        const kz = this._el("div", "reihe");
        kz.append(this._knopf(T("View full recipe"), () => this._zeige("rezept", { id: g.rezept_id }), "knopf"));
        if ((r.schritte || []).length) kz.append(this._knopf(T("👩‍🍳 Cooking mode"), () => this._kochmodus(r, t.datum), "knopf blau"));
        zut.append(kz);
      };
      if (g.aktivitaet) zut.replaceChildren(this._el("div", "nix", T("No cooking on this day – nothing to buy.")));
      else if (this._rcache[g.rezept_id]) zeigen(this._rcache[g.rezept_id]);
      else this._api(`rezept/${g.rezept_id}`).then((r) => { this._rcache[g.rezept_id] = r; zeigen(r); }).catch(() => {});
    } else d.append(this._el("div", "nix", t.sucht ? T("🔎 The AI is searching the web for a well-rated recipe for this day – it will appear in a few minutes.") : T("Nothing planned yet.")));
    d.append(this._el("h4", null, t.vorschlaege.length > 1 ? T("Suggestions and votes") : T("Vote")));
    d.append(this._details(t, true));
    return d;
  }

  _details(t, eingebettet) {
    const d = this._el("div", "details" + (eingebettet ? " eingebettet" : ""));
    for (const v of t.vorschlaege) {
      const r = this._el("div", "vorschlag" + (v.id === t.gewinner ? " sieger" : ""));
      const kopf = this._el("button", "vkopf");
      kopf.append(this._bildKasten(v, "mini"));
      const tx = this._el("div", "text");
      tx.append(this._el("div", "vname", v.titel));
      const von = v.quelle === "ki" ? T("AI plan") : v.quelle === "mealie" ? T("from Mealie") : T`by ${this._vor(v.von)}${v.quelle === "aenderung" ? T(" (change)") : v.quelle === "plan" ? T(" (plan)") : ""}`;
      tx.append(this._el("div", "meta", [von, v.sterne ? `★ ${String(v.sterne).replace(".", ",")}` : "", v.notiz].filter(Boolean).join(" · ")));
      if (v.passt_nicht) tx.append(this._el("div", "warnung", T("⚠ not suitable for everyone (allergy)")));
      kopf.append(tx);
      if (!v.aktivitaet) kopf.addEventListener("click", () => this._zeige("rezept", { id: v.rezept_id }));
      r.append(kopf);
      const st = this._el("div", "stimmen");
      const meine = (v.stimmen.find((s) => s.wer === this._wer) || {}).wert;
      for (const [wert, sym, liste] of [["ja", "👍", v.dafuer.filter((n) => !v.unbedingt.includes(n))], ["unbedingt", "⭐", v.unbedingt], ["nein", "👎", v.dagegen]]) {
        const b = this._el("button", "stimme" + (meine === wert ? " an" : ""), `${sym} ${liste.length || ""}`);
        b.title = liste.map((n) => this._vor(n)).join(", ") || (wert === "unbedingt" ? "unbedingt" : wert);
        if (this._darf) b.addEventListener("click", () => this._tu(() => this._api("stimme", { vorschlag_id: v.id, wert: meine === wert ? null : wert })));
        else b.disabled = true;
        st.append(b);
      }
      const namen = v.stimmen.map((s) => `${this._vor(s.wer)} ${({ ja: "👍", nein: "👎", unbedingt: "⭐" })[s.wert]}`).join("  ");
      if (namen) st.append(this._el("span", "klein", namen));
      if (this._darf && !this._admin && v.von === this._wer && !v.stimmen.some((s) => s.wer !== this._wer && s.wert !== "nein"))
        st.append(this._knopf(T("withdraw"), () => this._tu(() => this._api("vorschlag/weg", { id: v.id })), "link"));
      if (this._admin) st.append(v.fest
        ? this._knopf(T("📌 fixed – release"), () => this._tu(() => this._api("vorschlag/fest", { id: v.id, fest: false })), "knopf klein fest an")
        : this._knopf(T("📌 Fix"), () => this._tu(() => this._api("vorschlag/fest", { id: v.id })), "knopf klein fest"));
      if (this._admin) {
        // einzelnen Vorschlag löschen – zweimal tippen statt Browser-Dialog (Kiosk-Apps unterdrücken Dialoge)
        let scharf = null;
        const weg = this._knopf(T("🗑 Delete"), async () => {
          if (!scharf) {
            weg.textContent = T("Really delete?"); weg.classList.add("rot");
            scharf = setTimeout(() => { scharf = null; weg.textContent = T("🗑 Delete"); weg.classList.remove("rot"); }, 5000);
            return;
          }
          clearTimeout(scharf); scharf = null;
          if (await this._tu(() => this._api("vorschlag/loeschen", { id: v.id }))) this._meldung(T`“${v.titel}” deleted`);
        }, "knopf klein fest");
        st.append(weg);
      }
      r.append(st);
      d.append(r);
    }
    const akt = (t.vorschlaege.find((v) => v.id === t.gewinner) || {}).aktivitaet;
    if (!akt) d.append(...this._menue(t));
    // Handy (aufgeklappt): Kochmodus direkt – wie in der rechten Spalte am Tablet
    const sieger = t.vorschlaege.find((v) => v.id === t.gewinner);
    if (sieger && !akt && !eingebettet) d.append(this._knopf(T("👩‍🍳 Cooking mode"), async () => {
      const rz = this._rcache[sieger.rezept_id] || await this._tu(() => this._api(`rezept/${sieger.rezept_id}`), false);
      if (rz && (rz.schritte || []).length) this._kochmodus(rz, t.datum); else if (rz) this._meldung(T("This recipe has no steps."));
    }, "knopf breit blau"));
    if (this._darf) d.append(this._knopf(T("＋ Suggest something else"), () => this._zeige("waehlen", { datum: t.datum, aenderung: t.vorschlaege.length > 0 }), "knopf breit"));
    if (this._darf && t.vorschlaege.length) d.append(this._knopf(T("📅 Move to another day"), () => this._zeige("verschieben", { datum: t.datum }), "knopf breit"));
    if (this._admin && t.vorschlaege.length) {
      // zweimal tippen statt Browser-Dialog (den unterdrücken manche Kiosk-Apps – dann ging der Knopf nie)
      let scharf = null;
      const leer = this._knopf(T("🗑 Remove from plan"), async () => {
        const [name] = this._tagName(t.datum);
        if (!scharf) {
          leer.textContent = T`Really clear ${name}?`;
          scharf = setTimeout(() => { scharf = null; leer.textContent = T("🗑 Remove from plan"); }, 5000);
          return;
        }
        clearTimeout(scharf); scharf = null;
        if (await this._tu(() => this._api("tag/leeren", { datum: t.datum }))) this._meldung(T`${name} is free again`);
      }, "knopf breit rot");
      d.append(leer);
    }
    if (this._darf && t.gewinner && !akt && t.datum <= this._iso(new Date())) {
      const g = t.vorschlaege.find((v) => v.id === t.gewinner);
      const z = this._el("div", "reihe bewerten");
      z.append(this._el("span", "klein", T("How was it?")), this._sterne(g.rezept_id, t.datum, (t.meine_sterne || {})[g.rezept_id]));
      d.append(z);
    }
    if (!eingebettet && !akt) d.append(this._gekochtKnopf(t));
    return d;
  }

  // „Gekocht“: zieht die Zutaten des Gerichts vom Vorrat ab (nur heute oder vergangene Tage, nur wenn Vorrat geführt wird)
  // Menu: starter, sides, dessert for the day's dish – a recipe or free text ("rice")
  _menue(t) {
    const gg = t.gaenge || [];
    if (!gg.length && !(this._darf && t.vorschlaege.length)) return [];
    const NAME = { vorspeise: T("🥗 Starter"), beilage: T("🍚 Side"), nachtisch: T("🍰 Dessert") };
    const KNOPF = { vorspeise: T("＋ Starter"), beilage: T("＋ Side"), nachtisch: T("＋ Dessert") };
    const m = this._el("div", "menue");
    m.append(this._el("h4", null, T("Menu")));
    for (const g of gg) {
      const z = this._el("div", "gang");
      const n = this._el(g.rezept_id ? "button" : "span", "gname", `${NAME[g.art] || g.art}: ${g.titel}`);
      if (g.rezept_id) n.addEventListener("click", () => this._zeige("rezept", { id: g.rezept_id }));
      z.append(n);
      if (this._darf) { const x = this._knopf("✕", () => this._tu(() => this._api("gang/weg", { id: g.id }))); x.className = "gweg"; x.title = T("Remove"); z.append(x); }
      m.append(z);
    }
    if (this._darf) {
      const k = this._el("div", "reihe gangknoepfe");
      for (const art of ["vorspeise", "beilage", "nachtisch"]) {
        if (art !== "beilage" && gg.some((g) => g.art === art)) continue;
        k.append(this._knopf(KNOPF[art], () => this._gangWaehlen(t, art), "knopf klein"));
      }
      m.append(k);
    }
    return [m];
  }
  async _gangWaehlen(t, art) {
    const titel = { vorspeise: T("Starter"), beilage: T("Side"), nachtisch: T("Dessert") }[art];
    const f = this._fenster(T`${titel} for ${this._gangTag(t.datum)}`);
    const suche = Object.assign(this._el("input", "eingabe"), { placeholder: art === "beilage" ? T("Search recipes or just type, e.g. rice") : T("Search recipes …") });
    const frei = this._knopf(T("✓ Add as text"), async () => {
      const v = suche.value.trim(); if (!v) return;
      if (await this._tu(() => this._api("gang", { datum: t.datum, art, text: v }))) this._zu();
    }, "knopf blau");
    const liste = this._el("div", "gangliste");
    f.append(suche, frei, liste);
    const alle = await this._rezepte();
    // matching kind first: dessert -> cake/dessert, side -> sides, starter -> soups/salads/snacks
    const passt = (r) => art === "nachtisch" ? r.art === "suess"
      : art === "beilage" ? r.art === "beilage"
      : (r.art === "snack" || /suppe|salat|soup|salad|bruschetta|carpaccio|antipasti|dip/i.test(r.titel));
    const zeigen = () => {
      const q = suche.value.trim().toLowerCase();
      const treffer = alle.filter((r) => !q || r.titel.toLowerCase().includes(q))
        .sort((a, b) => (passt(b) - passt(a)) || a.titel.localeCompare(b.titel)).slice(0, 40);
      liste.replaceChildren(...treffer.map((r) => {
        const b = this._el("button", "gangtreffer" + (passt(r) ? " passt" : ""));
        b.append(this._bildKasten(r, "mini"), this._el("span", null, r.titel));
        b.addEventListener("click", async () => { if (await this._tu(() => this._api("gang", { datum: t.datum, art, rezept_id: r.id }))) this._zu(); });
        return b;
      }));
      frei.style.display = q ? "" : "none";
    };
    suche.addEventListener("input", zeigen);
    suche.addEventListener("keydown", (e) => { if (e.key === "Enter") frei.click(); });
    zeigen(); suche.focus();
  }
  _gangTag(iso) {         // „heute“ bzw. „Dienstag, 2.12.“ für den Titel des Gang-Fensters (nicht _tagName: das liefert [Name, Datum])
    const d = new Date(iso + "T12:00"), h = this._iso(new Date());
    return iso === h ? T("today") : d.toLocaleDateString(essenLocale(), { weekday: "long", day: "numeric", month: "numeric" });
  }

  _gekochtKnopf(t) {
    const leer = this._el("span");
    if (!this._darf || !t.gewinner || t.datum > this._iso(new Date()) || !this._vorrat || !this._vorrat.vorrat.length) return leer;
    if ((this._vorrat.gekocht || []).includes(t.datum)) return this._el("div", "klein", T("✓ Marked as cooked – ingredients deducted from the pantry"));
    return this._knopf(T("✓ Cooked – deduct ingredients from the pantry"), async () => {
      const r = await this._tu(() => this._api("gekocht", { datum: t.datum }));
      if (r) this._meldung(r.abgezogen.length ? T("Deducted: ") + r.abgezogen.join(", ") : T("None of it was in the pantry"));
    }, "knopf breit");
  }

  // Zeitraum: blättern und Länge wählen
  _zeitLeiste() {
    const z = this._el("div", "zeitleiste");
    const tage = this._plan.tage;
    const fmt = (iso) => new Date(iso + "T12:00").toLocaleDateString(essenLocale(), { day: "numeric", month: "short" });
    const zurueck = this._knopf("‹", () => this._zeitraum(-1), "knopf rund"); zurueck.setAttribute("aria-label", T("Earlier period")); zurueck.title = T("Earlier"); z.append(zurueck);
    z.append(this._el("span", "zeittext", tage.length ? `${fmt(tage[0].datum)} – ${fmt(tage[tage.length - 1].datum)}` : ""));
    const vor = this._knopf("›", () => this._zeitraum(1), "knopf rund"); vor.setAttribute("aria-label", T("Later period")); vor.title = T("Later"); z.append(vor);
    if (this._start) z.append(this._knopf(T("Today"), () => this._zeitraum(0), "knopf"));
    const um = this._el("div", "umschalter");
    for (const n of [3, 5, 7, 14]) um.append(this._knopf(T`${n} days`, () => this._zeitraum(null, n), "seg" + (this._tage() === n ? " an" : "")));
    z.append(um);
    return z;
  }

  // ---------- Rezepte-Seite: alle Rezepte zum Stöbern, zuletzt gekocht, direkt für den Plan vorschlagen
  _rezepteAnsicht() {
    const w = this._el("div", "rezeptseite");
    const z = this._el("div", "reihe");
    const such = this._el("input", "eingabe"); such.placeholder = T("Search recipes …"); such.value = this._rsuche || "";
    const sort = this._segment([["az", "A–Z"], ["lange", T("Not cooked for a while")], ["oft", T("Cooked often")], ["neu", T("New")]], this._rsort || "az",
      (w) => { this._rsort = w; this._merk("sortierung", w); if (this._rz) fuellen(this._rz); });
    z.append(such, sort);
    const filter = this._filterLeiste("filter_rezepte", false, () => { if (this._rz) fuellen(this._rz); });
    const hinweis = this._el("div", "klein filterhinweis");
    const raster = this._el("div", "raster");
    w.append(z, filter.el, hinweis, raster);
    const fuellen = (rz) => {
      raster.replaceChildren();
      const f = filter.anwenden(rz, such.value);
      let l = f.liste;
      hinweis.textContent = [f.aktiv || f.worte ? `${l.length} ${l.length === 1 ? T("Recipe") : T("Recipes")}` : "", f.hinweis].filter(Boolean).join(" · ");
      const nie = "0000";
      if (sort.wert === "lange") l = l.slice().sort((a, b) => (a.zuletzt || nie).localeCompare(b.zuletzt || nie));
      if (sort.wert === "oft") l = l.slice().sort((a, b) => (b.mal || 0) - (a.mal || 0));
      if (sort.wert === "neu") l = l.slice().sort((a, b) => (b.erstellt || 0) - (a.erstellt || 0));
      for (const r of l) raster.append(this._kachel(r));
      if (!l.length) raster.append(this._suchLinks(f.worte, f.aktiv ? () => { such.value = ""; this._rsuche = ""; filter.aus(); } : null));
    };
    let warte = null;
    such.addEventListener("input", () => {
      this._rsuche = such.value; clearTimeout(warte);
      warte = setTimeout(() => { if (this._rz) fuellen(this._rz); }, 150);
    });
    raster.append(this._el("div", "klein", T("Loading recipes …")));
    this._rezepte().then(fuellen).catch((e) => raster.replaceChildren(this._el("div", "hinweis", e.message)));
    return w;
  }

  _kachel(r) {
    // (Antippen öffnet das Rezept – _f_rezept spiegelt es an den Fernseher)
    const k = this._el("div", "kachel neu");
    const oben = this._el("button", "kachelknopf");
    const bild = this._bildKasten(r, "kachelbild");
    if (r.sterne) bild.append(this._el("span", "kstern", `★ ${String(r.sterne).replace(".", ",")}`));
    if (r.minuten) bild.append(this._el("span", "kzeit", T`${r.minuten} min`));
    oben.append(bild);
    oben.append(this._el("div", "kname", r.titel));
    const jahr = r.zuletzt && r.zuletzt.slice(0, 4) !== String(new Date().getFullYear()) ? "numeric" : undefined;
    const wann = r.zuletzt ? T`last cooked ${new Date(r.zuletzt + "T12:00").toLocaleDateString(essenLocale(), { day: "numeric", month: "short", year: jahr })}` + (r.mal > 1 ? ` · ${r.mal}×` : "") : T("never cooked");
    oben.append(this._el("div", "meta", wann + (r.status === "ohne_quelle" ? T(" · no source") : "")));
    oben.addEventListener("click", () => this._zeige("rezept", { id: r.id }));
    k.append(oben);
    if (this._darf) { const p = this._knopf("", () => this._zeige("tagwahl", { rezept: r }), "kplus"); p.append(this._ikon("plus")); p.title = T("Suggest for the plan"); k.append(p); }
    return k;
  }

  async _f_tagwahl({ rezept }) {
    const f = this._fenster(T`Suggest “${rezept.titel}” for …`);
    const liste = this._el("div", "liste");
    for (const t of this._plan.tage) {
      const [name, datum] = this._tagName(t.datum);
      const g = t.vorschlaege.find((v) => v.id === t.gewinner);
      const schon = t.vorschlaege.some((v) => v.rezept_id === rezept.id);
      const z = this._el("button", "zeile");
      const tx = this._el("div", "text");
      tx.append(this._el("div", "vname", `${name}, ${datum}`), this._el("div", "meta", schon ? T("already suggested – tapping votes for it") : g ? T`so far: ${g.titel}` : T("still free")));
      z.append(tx);
      z.addEventListener("click", async () => {
        const ok = await this._tu(() => this._api("vorschlag", { datum: t.datum, rezept_id: rezept.id, aenderung: t.vorschlaege.length > 0 && !schon }));
        if (ok) { this._zu(); this._meldung(T`Suggested for ${name}`); }
      });
      liste.append(z);
    }
    f.append(liste);
  }

  _suchLinks(q, filterAus) {
    const w = this._el("div", "nichts");
    const leer = !q && !filterAus && this._status && this._status.rezepte === 0;
    w.append(this._el("div", "vname", leer ? T("No recipes yet") : q ? T`Nothing found for “${q}”` : T("Nothing found")));
    if (leer) w.append(this._el("div", "klein", T("Add your first recipes: paste a link, a recipe text or a photo – or write one yourself.")));
    if (filterAus) w.append(this._knopf(T("Reset filters"), filterAus, "knopf"));
    w.append(this._el("div", "klein", T("Search the web (opens in your own browser) and then import with “＋ Recipe”. For sites that block imports, copy and paste the recipe text.")));
    const z = this._el("div", "reihe");
    const enc = encodeURIComponent;
    const ziele = [["Google", `https://www.google.com/search?q=${enc((q || T("dinner")) + " " + T("recipe"))}`]];
    if (ESSEN_SPRACHE === "de") ziele.push(["REWE", `https://www.google.com/search?q=${enc("site:rewe.de/rezepte " + (q || ""))}`],
      ["EDEKA", `https://www.google.com/search?q=${enc("site:edeka.de/rezepte " + (q || ""))}`]);
    else ziele.push(["BBC Good Food", `https://www.bbcgoodfood.com/search?q=${enc(q || "")}`],
      ["RecipeTin Eats", `https://www.recipetineats.com/?s=${enc(q || "")}`]);
    for (const [name, url] of ziele) { const a = this._el("a", "knopf", T`Search ${name} ↗`); a.href = url; a.target = "_blank"; a.rel = "noopener"; z.append(a); }
    if (this._darf) z.append(this._knopf(T("＋ Import recipe"), () => this._zeige("import"), "knopf blau"));
    w.append(z);
    return w;
  }

  // ---------- Rezepte filtern (Hinzufügen, Plan selbst machen, Rezepte-Seite)
  // Suchtext versteht „kein Fleisch“/„vegetarisch“ und „ohne Pilze“; sucht in Titel und Zutaten.
  _suchVerstehen(text) {
    let t = ` ${(text || "").toLowerCase()} `;
    const erg = { veggie: false, ohneFisch: false, ohne: [], worte: [], verstanden: [] };
    const veg = /\s(?:(?:kein|keine|keinen|ohne)\s+fleisch|vegetarisch\w*|veggie|vegan\w*)(?=\s)/g;
    if (veg.test(t)) { erg.veggie = true; erg.verstanden.push(T("without meat")); t = t.replace(veg, " "); }
    if (/\s(?:vegetarisch|veggie|vegan)/.test(` ${(text || "").toLowerCase()}`)) erg.ohneFisch = true;
    t = t.replace(/\s(?:kein|keine|keinen|ohne)\s+([^\s,]+)/g, (_, w) => {
      if (w === "fisch") erg.ohneFisch = true; else erg.ohne.push(w.length > 4 ? w.replace(/(en|n|e)$/, "") : w);      // „Pilze“ -> „pilz“, „Reis“ bleibt
      erg.verstanden.push("ohne " + w); return " ";
    });
    erg.worte = t.split(/[\s,]+/).filter((w) => w.length > 1 && !this._fuellwort.has(w));
    return erg;
  }
  get _fuellwort() {
    return new Set(["mit", "und", "oder", "für", "rezept", "rezepte", "heute", "morgen", "bitte", "mal", "was", "etwas", "anderes", "andere",
      "gericht", "essen", "lust", "auf", "mir", "wir", "uns", "mag", "gerne", "gern", "lieber", "eher", "wieder", "schon", "zu", "sehr", "nicht", "kein", "keine"]);
  }
  // Filter kommen vom Server (Admins verwalten sie in den Einstellungen, die KI ordnet eigene Filter zu)
  async _filterLaden(neu) {
    if (!this._fl || neu || Date.now() - this._flZeit > 60e3) { this._fl = (await this._api("filter")).filter; this._flZeit = Date.now(); }
    return this._fl;
  }
  // -> { el, anwenden(liste, suchtext) -> {liste, hinweis, worte, aktiv}, aus() }
  // merkName: Auswahl pro Person merken (Rezepte-Seite); ohne: jedes Mal mit den vorausgewählten Filtern beginnen
  _filterLeiste(merkName, mitVorauswahl, beiAenderung) {
    let defs = [];
    let an = new Set();
    const el = this._el("div", "filterleiste");
    const knoepfe = {};
    const zeichne = () => { for (const f of defs) knoepfe[f.id].classList.toggle("an", an.has(f.id)); };
    const merken = () => { if (merkName) this._merk(merkName, [...an]); };
    this._filterLaden().then((fl) => {
      defs = fl;
      const ids = new Set(defs.map((f) => f.id));
      const start = merkName ? this._gemerkt(merkName, null) : null;
      an = new Set(Array.isArray(start) ? start.filter((i) => ids.has(i)) : mitVorauswahl ? defs.filter((f) => f.vorausgewaehlt).map((f) => f.id) : []);
      for (const f of defs) {
        knoepfe[f.id] = this._knopf(f.name, () => {
          if (an.has(f.id)) an.delete(f.id);
          else { if (f.gruppe) defs.filter((x) => x.gruppe === f.gruppe).forEach((x) => an.delete(x.id)); an.add(f.id); }
          merken(); zeichne(); beiAenderung();
        }, "chip filterchip");
        knoepfe[f.id].title = f.beschreibung || "";
        el.append(knoepfe[f.id]);
      }
      zeichne(); beiAenderung();
    }).catch(() => { /* ohne Filter weiter */ });
    const anwenden = (liste, text) => {
      const q = this._suchVerstehen(text);
      const hat = (r, w) => r.titel.toLowerCase().includes(w) || (r.zt || "").includes(w);
      let l = liste.filter((r) => [...an].every((id) => (r.f || []).includes(id))
        && (!q.veggie || !r.fleisch) && (!q.ohneFisch || r.fleisch !== "fisch")
        && q.ohne.every((w) => !hat(r, w)) && q.worte.every((w) => hat(r, w)));
      if (q.worte.length) {          // Treffer im Titel zuerst, dann nur in den Zutaten
        const imTitel = (r) => q.worte.every((w) => r.titel.toLowerCase().includes(w));
        l = [...l.filter(imTitel), ...l.filter((r) => !imTitel(r))];
      }
      const teile = [];
      if (q.verstanden.length) teile.push(T("Understood: ") + q.verstanden.join(", "));
      if (q.worte.length && l.some((r) => !q.worte.every((w) => r.titel.toLowerCase().includes(w)))) teile.push(T("also matches in ingredients"));
      const ki = defs.filter((f) => an.has(f.id) && f.ki && f.zugeordnet < f.gesamt);
      if (ki.length) teile.push(T`AI is still classifying “${ki.map((f) => f.name).join("“, „")}”`);
      return { liste: l, hinweis: teile.join(" · "), worte: q.worte.join(" "), aktiv: an.size > 0 || q.veggie || q.ohne.length > 0 || q.ohneFisch };
    };
    const aus = () => { an = new Set(); merken(); zeichne(); beiAenderung(); };
    return { el, anwenden, aus };
  }

  // ---------- Kochmodus: Vollbild, ein Schritt pro Seite, Timer, Bildschirm bleibt an
  // Zwischenüberschrift in der Zutatenliste („## Für die Rösti“) -> Text, sonst null
  _ueber(z) { const m = /^\s*##\s*(.+)$/.exec(z || ""); return m ? m[1] : null; }
  // Zutatenzeile als <li>: Überschriften als eigene Zeile ohne Punkt, sonst skaliert
  _zLi(z, f, klasse) {
    const u = this._ueber(z);
    return u ? this._el("li", "zgruppe", u) : this._el("li", klasse || null, this._skaliere(z, f));
  }
  // ---------- Portionen: Mengen am Zeilenanfang umrechnen („2 EL“, „½ Bund“, „2-3 Zwiebeln“, „1,5 l“)
  _skaliere(zeile, f) {
    const gleich = !f || Math.abs(f - 1) < 1e-9;
    if (gleich && !/^\s*(?:ca\.\s*)?\d+\.\d/i.test(zeile)) return zeile;      // ungeändert – außer „0.5 Bund“ aus dem Import: deutsch als „½ Bund“
    if (gleich) f = 1;
    const BR = { "½": 0.5, "⅓": 1 / 3, "⅔": 2 / 3, "¼": 0.25, "¾": 0.75, "⅛": 0.125 };
    // gemischte Brüche („1 1/2“) vor einfachen Zahlen; „ca.“/„etwa“ davor bleibt stehen
    const zahl = "(\\d+\\s+\\d+\\s*\\/\\s*\\d+|\\d+[.,]\\d+|\\d+\\s*\\/\\s*\\d+|\\d+\\s*[½⅓⅔¼¾⅛]|\\d+|[½⅓⅔¼¾⅛])";
    const m = zeile.match(new RegExp("^(\\s*(?:ca\\.|circa|etwa|ungefähr|ggf\\.)?\\s*)" + zahl + "(?:\\s*(?:-|–|bis)\\s*" + zahl + ")?", "i"));
    if (!m) return zeile;
    const wert = (t) => {
      t = t.trim();
      if (/^\d{1,3}\.\d{3}$/.test(t)) t = t.replace(".", "");      // „1.000 g“ = tausend
      t = t.replace(",", ".");
      const mm = t.match(/^(\d+)\s*([½⅓⅔¼¾⅛])$/); if (mm) return Number(mm[1]) + BR[mm[2]];
      const gb = t.match(/^(\d+)\s+(\d+)\s*\/\s*(\d+)$/); if (gb) return Number(gb[1]) + Number(gb[2]) / Number(gb[3]);
      if (BR[t]) return BR[t];
      if (t.includes("/")) { const [x, y] = t.split("/"); return Number(x) / Number(y); }
      return Number(t);
    };
    const fmt = (x) => {
      if (x >= 20) return String(Math.round(x));
      const g = Math.round(x * 4) / 4, d = Math.round(x * 3);
      if (x < 3 && d % 3 && Math.abs(x - d / 3) < 0.02) return (Math.floor(d / 3) || "") + (d % 3 === 1 ? "⅓" : "⅔");
      if (Math.abs(x - g) > 0.06) return String(Math.round(x * 10) / 10).replace(".", ",");
      const ganz = Math.floor(g), rest = g - ganz, br = { 0.25: "¼", 0.5: "½", 0.75: "¾" }[rest] || "";
      return (ganz ? String(ganz) : "") + br || "0";
    };
    let neu = m[1] + fmt(wert(m[2]) * f);
    if (m[3]) neu += "–" + fmt(wert(m[3]) * f);
    return neu + zeile.slice(m[0].length);
  }
  _portionsWahl(r, beiAenderung) {
    this._portionen = this._portionen || this._gemerkt("portionen", {});
    const basis = r.portionen || 4;
    const z = this._el("div", "portionen");
    const zahl = this._el("span", "pzahl");
    const zeig = () => { const n = this._portionen[r.id] || basis; zahl.textContent = `${n} ${n === 1 ? T("serving") : T("Servings")}`; };
    const setz = (d) => { const n = Math.max(1, Math.min(40, (this._portionen[r.id] || basis) + d)); this._portionen[r.id] = n; this._merk("portionen", this._portionen); zeig(); beiAenderung(n / basis); };
    z.append(this._knopf("−", () => setz(-1), "knopf rund"), zahl, this._knopf("+", () => setz(1), "knopf rund"));
    if (!r.portionen) z.append(this._el("span", "klein", T("(recipe gives no number – 4 assumed)")));
    zeig();
    return z;
  }
  _faktor(r) {
    this._portionen = this._portionen || this._gemerkt("portionen", {});
    return (this._portionen[r.id] || r.portionen || 4) / (r.portionen || 4);
  }

  // Notizen (Kommentare) zum Rezept: Liste + Eingabe. schritt = Index oder null (ganzes Rezept)
  _notizen(r, schritt, nachSpeichern) {
    const w = this._el("div", "notizen");
    const liste = (r.kommentare || []).filter((k) => (schritt === undefined ? true : (k.schritt ?? null) === schritt));
    for (const k of liste) {
      const z = this._el("div", "notiz");
      const wann = new Date(k.zeit * 1000).toLocaleDateString(essenLocale(), { day: "numeric", month: "short", year: "2-digit" });
      z.append(this._el("div", "meta", `💬 ${this._vor(k.wer || "?")} · ${wann}` + (schritt === undefined && k.schritt != null ? T` · for step ${k.schritt + 1}` : "")),
        this._el("div", "notiztext", k.text));
      if (this._darf && k.wer === this._wer) z.append(this._knopf(T("delete"), async () => {
        if (await this._tu(() => this._api(`rezept/${r.id}/kommentar_weg`, { id: k.id }), false)) { r.kommentare = r.kommentare.filter((x) => x.id !== k.id); nachSpeichern(); }
      }, "link"));
      w.append(z);
    }
    if (this._darf) {
      const feld = this._el("textarea", "eingabe"); feld.rows = 2;
      feld.placeholder = schritt == null ? T("Note on the recipe – e.g. “less salt next time”") : T("Note on this step …");
      const speichern = this._knopf(T("Save note"), async () => {
        const text = feld.value.trim(); if (!text) return;
        const x = await this._tu(() => this._api(`rezept/${r.id}/kommentar`, { text, schritt: schritt ?? null }), false);
        if (x) { r.kommentare = [...(r.kommentare || []), { id: x.id, wer: this._wer, text, schritt: schritt ?? null, zeit: Date.now() / 1000 }]; this._meldung(T("Note saved")); nachSpeichern(); }
      }, "knopf");
      w.append(feld, speichern);
    }
    return w;
  }

  // ---------- Kochmodus: Vollbild, Schritt für Schritt, Zutaten je Schritt, Portionen, Notizen, Timer
  // Bildschirm im Kochmodus anlassen – auf jedem Gerät:
  // Wake-Lock (Chrome, Edge, Safari ab iOS 16.4, Android) und nach dem Zurückkehren in die App neu anfordern
  // (der Browser gibt die Sperre beim Wechseln ab); wo es das nicht gibt (ältere iPads, manche App-Ansichten):
  // stummes Mini-Video in Endlosschleife, das hält den Bildschirm ebenfalls wach.
  _wachAn(k) {
    this._wachAus();
    this._wach = true;
    const hol = async () => {
      if (!this._wach || document.visibilityState !== "visible") return;
      try {
        if (navigator.wakeLock) {
          if (!this._sperre || this._sperre.released) this._sperre = await navigator.wakeLock.request("screen");
          return;
        }
      } catch (x) { /* abgelehnt -> Ersatz */ }
      if (!this._wachVideo) {
        const v = document.createElement("video");
        v.muted = true; v.loop = true; v.playsInline = true;
        v.setAttribute("muted", ""); v.setAttribute("playsinline", ""); v.setAttribute("aria-hidden", "true");
        v.style.cssText = "position:fixed;left:0;bottom:0;width:2px;height:2px;opacity:0.01;pointer-events:none;";
        v.src = WACH_VIDEO;
        this.shadowRoot.append(v);
        this._wachVideo = v;
      }
      if (this._wachVideo.paused) this._wachVideo.play().catch(() => { /* klappt beim nächsten Antippen */ });
    };
    this._wachHol = hol;
    document.addEventListener("visibilitychange", hol);
    k.addEventListener("pointerdown", hol);      // iOS erlaubt manches erst nach einer Berührung
    hol();
  }
  _wachAus() {
    this._wach = false;
    if (this._wachHol) document.removeEventListener("visibilitychange", this._wachHol);
    try { if (this._sperre) this._sperre.release(); } catch (x) { /* egal */ }
    this._sperre = null;
    if (this._wachVideo) { this._wachVideo.pause(); this._wachVideo.remove(); this._wachVideo = null; }
  }
  async _kochmodus(r0, datum) {
    this._zu();
    let r = r0;
    try { r = await this._api(`rezept/${r0.id}`); this._rcache[r.id] = r; } catch (x) { /* mit dem nehmen, was da ist */ }
    const e = this.shadowRoot.querySelector(".ebene");
    const k = this._el("div", "koch");
    e.replaceChildren(k);
    let i = 0, alleZutaten = false, sperre = null, uhr = null, faktor = this._faktor(r);
    this._wachAn(k);
    // Seite dahinter festhalten, solange der Kochmodus offen ist (sonst scrollt man am iPad den Plan mit)
    const wurzeln = [document.documentElement, document.body];
    const vorher = wurzeln.map((w) => w.style.overflow);
    wurzeln.forEach((w) => { w.style.overflow = "hidden"; });
    const ende = () => {
      clearInterval(uhr); document.removeEventListener("keydown", taste); this._wachAus();
      wurzeln.forEach((w, j) => { w.style.overflow = vorher[j]; });
      e.replaceChildren();
    };
    const taste = (ev) => {
      const ziel = (ev.composedPath && ev.composedPath()[0]) || ev.target;
      if (ziel && /^(TEXTAREA|INPUT)$/.test(ziel.tagName)) return;      // beim Tippen einer Notiz nicht blättern
      if (ev.key === "ArrowRight" || ev.key === "PageDown") { ev.preventDefault(); geh(1); }
      if (ev.key === "ArrowLeft" || ev.key === "PageUp") { ev.preventDefault(); geh(-1); }
      if (ev.key === "Escape") { ev.preventDefault(); ende(); }
    };
    document.addEventListener("keydown", taste);
    const schritte = r.schritte, n = schritte.length;
    const zuordnung = r.schritt_zutaten || schritte.map(() => []);
    const geh = (d) => { const j = i + d; if (j >= 0 && j <= n) { i = j; zeichnen(); } };
    const timer = (min, knopf) => {
      clearInterval(uhr);
      let rest = min * 60;
      const zeig = () => { knopf.textContent = `⏱ ${Math.floor(rest / 60)}:${String(rest % 60).padStart(2, "0")}`; };
      zeig();
      uhr = setInterval(() => {
        rest -= 1; zeig();
        if (rest <= 0) {
          clearInterval(uhr); knopf.textContent = T("⏰ Time's up!"); knopf.classList.add("alarm");
          try { const a = new AudioContext(); for (let t = 0; t < 3; t++) { const o = a.createOscillator(); o.frequency.value = 880; o.connect(a.destination); o.start(a.currentTime + t * 0.5); o.stop(a.currentTime + t * 0.5 + 0.25); } } catch (x) { /* ohne Ton */ }
        }
      }, 1000);
    };
    const zeichnen = () => {
      k.replaceChildren();
      const kopf = this._el("div", "kkopf");
      kopf.append(this._el("div", "ktitel", r.titel), this._portionsWahl(r, (f) => { faktor = f; zeichnen(); }),
        this._knopf(alleZutaten ? T("Ingredients for this step") : T("All ingredients"), () => { alleZutaten = !alleZutaten; zeichnen(); }, "knopf"));
      const hatBilder = r.bild || (r.schritt_bilder || []).some(Boolean);
      if (hatBilder) {
        const an = this._gemerkt("kochbilder", true);
        const bk = this._knopf(an ? T("🖼 Pictures off") : T("🖼 Pictures on"), () => { this._merk("kochbilder", !an); zeichnen(); }, "knopf" + (an ? " an" : ""));
        bk.title = T("Show or hide recipe and step pictures");
        kopf.append(bk);
      }
      // Quer drehen ohne das Handy zu drehen (für gesperrte Bildschirmdrehung) – nur auf schmalen Bildschirmen sichtbar
      const quer = this._gemerkt("kochquer", false);
      k.classList.toggle("gedreht", quer);
      const qk = this._knopf(quer ? T("⟲ Portrait") : T("⟳ Landscape"), () => { this._merk("kochquer", !quer); zeichnen(); }, "knopf kdreh" + (quer ? " an" : ""));
      qk.title = T("Show cooking mode in landscape even if screen rotation is locked");
      kopf.append(qk, this._knopf("✕", ende, "zu"));
      k.append(kopf);
      const leiste = this._el("div", "kfortschritt");
      for (let j = 0; j < n; j++) leiste.append(this._el("i", j < i ? "fertig" : j === i ? "jetzt" : ""));
      k.append(leiste);
      const mitte = this._el("div", "kmitte");
      // Zutaten: für diesen Schritt (oder alle, der aktuelle Schritt hervorgehoben)
      const box = this._el("div", "kzutaten");
      const hier = i < n ? zuordnung[i] || [] : [];
      if (alleZutaten || i >= n) {
        box.append(this._el("div", "kzkopf", T("All ingredients")));
        const ul = this._el("ul");
        r.zutaten.forEach((z, j) => ul.append(this._zLi(z, faktor, hier.includes(j) ? "jetzt" : "")));
        box.append(ul);
      } else {
        box.append(this._el("div", "kzkopf", T("For this step")));
        if (hier.length) {
          const ul = this._el("ul"); for (const j of hier) ul.append(this._el("li", null, this._skaliere(r.zutaten[j], faktor))); box.append(ul);
        } else box.append(this._el("div", "klein", T("No ingredients detected in this step.")));
      }
      mitte.append(box);
      const blatt = this._el("div", "kblatt");
      if (i < n) {
        blatt.append(this._el("div", "knummer", T`Step ${i + 1} of ${n}`));
        // Nur echte Schrittbilder – das Rezeptfoto (fertiges Gericht) gehört nicht zu einem Schritt, es kommt erst am Ende
        const sb = this._gemerkt("kochbilder", true) && this._schrittBild(r, i, false);
        if (sb) blatt.append(sb);
        blatt.append(this._el("div", "ktext" + (schritte[i].length > 320 ? " lang" : ""), schritte[i]));
        const m = schritte[i].match(/(\d+)(?:\s*(?:-|–|bis)\s*(\d+))?\s*(Minuten|Min\.?|Stunden?|Std\.?)/i);
        if (m) {
          const min = Number(m[2] || m[1]) * (/^st/i.test(m[3]) ? 60 : 1);
          const tk = this._knopf(T`⏱ Timer ${min} min`, () => timer(min, tk), "knopf ktimer");
          blatt.append(tk);
        }
        blatt.append(this._notizen(r, i, zeichnen));
      } else {
        blatt.append(this._el("div", "knummer", T("Done!")));
        const fb = this._gemerkt("kochbilder", true) && r.bild && this._schrittBild({ ...r, schritt_bilder: [] }, -1, true);
        if (fb) blatt.append(fb);
        blatt.append(this._el("div", "ktext", T("Enjoy your meal! 🍽")));
        if (this._darf && r.id) {
          blatt.append(this._el("div", "kzkopf", T("How was it?")));
          const tagMeins = datum && this._plan ? ((this._plan.tage.find((x) => x.datum === datum) || {}).meine_sterne || {})[r.id] : null;
          blatt.append(this._sterne(r.id, datum || this._iso(new Date()), tagMeins));
        }
        blatt.append(this._el("div", "kzkopf", T("Note on the recipe")), this._notizen(r, null, zeichnen));
        const heute = this._iso(new Date());
        if (this._darf && datum && datum <= heute && this._vorrat && this._vorrat.vorrat.length && !(this._vorrat.gekocht || []).includes(datum)) {
          blatt.append(this._knopf(T("✓ Done – deduct ingredients from the pantry"), async () => {
            const x = await this._tu(() => this._api("gekocht", { datum }));
            if (x) { this._meldung(x.abgezogen.length ? T("Deducted: ") + x.abgezogen.join(", ") : T("None of it was in the pantry")); ende(); }
          }, "knopf blau"));
        }
      }
      mitte.append(blatt);
      k.append(mitte);
      // Nebeneinander (Tablet, PC, Handy quer): Schrittbild unter die Zutaten links – dort ist Platz, der Text rechts drückt es nicht klein
      const sbx = blatt.querySelector(":scope > .sbild");
      if (sbx && getComputedStyle(mitte).flexDirection === "row") { sbx.classList.add("links"); box.append(sbx); }
      const unten = this._el("div", "kunten");
      const zur = this._knopf(T("‹ Back"), () => geh(-1), "knopf kgross"); zur.disabled = i === 0;
      const vor = this._knopf(i < n - 1 ? T("Next ›") : i === n - 1 ? T("Done ✓") : T("Close"), () => (i < n ? geh(1) : ende()), "knopf kgross blau");
      unten.append(zur, vor);
      k.append(unten);
    };
    zeichnen();
  }

  // ---------- Vorrat
  _vorratAnsicht() {
    // Vorrat – neu gestaltet: Überblick oben, Haltbarkeit als Farbbalken, Regale nach Abteilung als Glaskacheln
    const w = this._el("div", "vr");
    const v = this._vorrat;
    if (!v) { w.append(this._el("div", "hinweis", T("Pantry not reachable."))); return w; }
    const alle = v.vorrat || [], bald = v.bald || [];
    const knapp = alle.filter((g) => g.knapp);
    const filter = this._vfilter || "alle";

    // 1) Überblick: drei Glaszahlen, gleichzeitig Filter
    const kopf = this._el("div", "vr-kopf");
    const zahl = (art, wert, text, farbe) => {
      const k = this._el("button", "vr-zahl" + (filter === art ? " an" : "")); k.style.setProperty("--vf", farbe);
      k.append(this._el("b", null, String(wert)), this._el("span", null, text));
      k.addEventListener("click", () => { this._vfilter = filter === art ? "alle" : art; this._render(); });
      return k;
    };
    kopf.append(zahl("alle", alle.length, alle.length === 1 ? T("item at home") : T("items at home"), "#0A84FF"),
      zahl("bald", bald.length, T("expiring soon"), "#FF9F0A"),
      zahl("knapp", knapp.length, knapp.length === 1 ? T("is running low") : T("are running low"), "#FF453A"));
    w.append(kopf);

    // 2) Aktionen
    if (this._darf) {
      const ak = this._el("div", "vr-aktionen");
      const gross = this._knopf("", () => this._zeige("scan", { modus: "rein" }), "vr-scan");
      gross.append(this._el("span", "vr-ic", "📷"), Object.assign(this._el("span", "vr-tx"), { innerHTML: T("<b>Scan groceries in</b><small>goes on the shelf, gets ticked off the list</small>") }));
      ak.append(gross,
        this._knopf(T("➖ Used up"), () => this._zeige("scan", { modus: "raus" }), "vr-neben"),
        this._knopf(T("✍️ Without barcode"), () => this._zeige("einbuchen", { p: { name: "", zutat: "", menge: 1, einheit: "stk", haltbar_tage: 7 } }), "vr-neben"));
      w.append(ak);
    }

    // 3) Unbekannte Strichcodes vom Wand-Tablet benennen
    if (this._darf && (v.unbekannt || []).length) {
      const b = this._el("div", "vr-hinweis");
      b.append(this._el("b", null, T("Unknown barcodes from the scanner")));
      for (const u of v.unbekannt) {
        const zeile = this._el("div", "reihe");
        const feld = Object.assign(this._el("input", "eingabe"), { placeholder: T`What is ${u.ean}? (e.g. dishwasher tabs)` });
        const los = async () => {
          if (feld.value.trim().length < 2) return;
          const x = await this._tu(() => this._api("produkte/unbekannt", { ean: u.ean, name: feld.value.trim() }));
          if (x) { v.unbekannt = x.unbekannt; this._meldung(`Gemerkt: ${x.text}`); this._render(); }
        };
        feld.addEventListener("keydown", (e) => { if (e.key === "Enter") los(); });
        zeile.append(feld, this._knopf(T("Save"), los, "knopf blau"));
        b.append(zeile);
      }
      b.append(this._el("div", "klein", T("Next time the app knows the code; the shopping list entry is renamed right away.")));
      w.append(b);
    }

    // 4) Läuft bald ab: waagerechtes Regal, Antippen zeigt passende Rezepte
    if (bald.length && filter !== "knapp") {
      w.append(this._el("div", "vr-titel", T("Use up soon")));
      const reihe = this._el("div", "vr-bald");
      for (const x of bald) {
        const c = this._el("button", "vr-baldk"); c.style.setProperty("--vf", this._vFarbe(x.tage));
        c.append(this._el("b", null, x.tage < 0 ? "!" : String(x.tage)), this._el("span", "vr-bn", x.name),
          this._el("small", null, x.tage < 0 ? "abgelaufen" : x.tage === 0 ? T("today") : x.tage === 1 ? T("tomorrow") : T`${x.tage} days left`));
        c.addEventListener("click", () => this._zeige("bald", { zutat: x.zutat, name: x.name }));
        reihe.append(c);
      }
      w.append(reihe, this._el("div", "klein", T("Tap to see matching recipes – the AI plan uses these items first.")));
    }

    if (!alle.length) {
      const l = this._el("div", "vr-leer");
      l.append(this._el("div", "vr-leerbild", "🧺"), this._el("b", null, T("The shelf is still empty")),
        this._el("div", "klein", T("After shopping, use “Scan groceries in” – that also ticks the items off the shopping list.")));
      w.append(l); return w;
    }

    // 5) Suche
    const such = Object.assign(this._el("input", "eingabe vr-suche"), { placeholder: T("🔍  Search the pantry …"), value: this._vsuche || "" });
    w.append(such);

    // 6) Regale nach Abteilung
    let liste = alle;
    if (filter === "knapp") liste = knapp;
    if (filter === "bald") { const z = new Set(bald.map((x) => x.zutat)); liste = alle.filter((g) => z.has(g.zutat) || (g.frueheste !== null && g.frueheste <= 3)); }
    const regale = this._el("div", "vr-regale");
    const gruppen = new Map();
    for (const g of liste) { if (!gruppen.has(g.abteilung)) gruppen.set(g.abteilung, []); gruppen.get(g.abteilung).push(g); }
    for (const [abt, gs] of gruppen) {
      const reg = this._el("section", "vr-regal");
      const h = this._el("div", "vr-rkopf");
      h.append(this._el("span", "vr-ric", this._vSymbol(abt)), this._el("b", null, abt || T("Other")), this._el("span", "klein", String(gs.length)));
      const raster = this._el("div", "vr-raster");
      for (const g of gs) raster.append(this._vKachel(g));
      reg.append(h, raster); regale.append(reg);
    }
    if (!gruppen.size) regale.append(this._el("div", "nichts", filter === "knapp" ? T("Nothing is running low. 👍") : T("Nothing expires soon. 👍")));
    w.append(regale);
    const filtern = () => {
      const q = (this._vsuche = such.value).trim().toLowerCase();
      for (const k of regale.querySelectorAll(".vr-k")) k.hidden = !!q && !k.dataset.q.includes(q);
      for (const r of regale.querySelectorAll(".vr-regal")) r.hidden = ![...r.querySelectorAll(".vr-k")].some((k) => !k.hidden);
    };
    such.addEventListener("input", filtern);
    if (this._vsuche) filtern();
    return w;
  }

  _vorratAn() { return !(this._status && this._status.vorrat === false); }
  _vFarbe(t) { return t === null || t === undefined ? "#8E8E93" : t <= 0 ? "#FF453A" : t <= 2 ? "#FF9F0A" : t <= 6 ? "#FFD60A" : "#30D158"; }
  _vSymbol(abt) {
    const a = String(abt || "").toLowerCase();
    const tab = [["tiefkühl", "❄️"], ["obst", "🍎"], ["gemüse", "🥦"], ["kühl", "🧊"], ["milch", "🥛"], ["käse", "🧀"], ["fleisch", "🥩"], ["wurst", "🥓"], ["fisch", "🐟"], ["brot", "🍞"], ["back", "🥐"],
      ["getränk", "🧃"], ["nudel", "🍝"], ["reis", "🍚"], ["konserv", "🥫"], ["gewürz", "🧂"], ["süß", "🍫"], ["snack", "🥨"], ["drogerie", "🧴"], ["haushalt", "🧽"], ["frühstück", "🥣"], ["trocken", "🌾"]];
    for (const [k, e] of tab) if (a.includes(k)) return e;
    return "📦";
  }
  _vKachel(g) {
    const k = this._el("div", "vr-k" + (g.knapp ? " knapp" : "") + (!g.summe ? " leer" : ""));
    k.lang = "de";
    k.dataset.q = `${g.anzeige} ${g.zutat || ""}`.toLowerCase();
    const t = g.frueheste;
    k.style.setProperty("--vf", this._vFarbe(t));
    const oben = this._el("div", "vr-koben");
    oben.append(this._el("div", "vr-kname", g.anzeige));
    if (g.knapp) oben.append(this._el("span", "vr-marke", "knapp"));
    const menge = this._el("div", "vr-menge", g.summe ? this._menge(g.summe.menge, g.summe.einheit) : "leer");
    if (g.packungen.length > 1) menge.append(this._el("small", null, T` · ${g.packungen.length} packages`));
    // Haltbarkeit: Balken leert sich in 14 Tagen, Farbe von grün nach rot
    const halt = this._el("div", "vr-halt");
    const bal = this._el("i"); bal.style.width = t === null ? "100%" : `${Math.max(4, Math.min(100, (t / 14) * 100))}%`;
    halt.append(bal);
    const unten = this._el("div", "vr-kunten");
    unten.append(this._el("span", "klein", t === null ? T("no expiry date") : t < 0 ? T("expired!") : t === 0 ? T("expires today") : t === 1 ? T("1 day left") : T`${t} days left`));
    if (g.mindest) unten.append(this._el("span", "klein", `mind. ${this._menge(g.mindest.menge, g.mindest.einheit)}`));
    k.append(oben, menge, halt, unten);
    if (this._darf) {
      const kn = this._el("div", "vr-kn");
      if (g.packungen.length) kn.append(this._knopf("−", () => this._tu(async () => { await this._api("bestand/raus", { id: g.packungen[0].id }); }), "vr-rund"));
      kn.append(this._knopf("⚑", () => this._zeige("mindest", { g }), "vr-rund vr-mind"));
      kn.lastChild.title = T("Minimum stock");
      k.append(kn);
    }
    return k;
  }

  _menge(m, e) {
    if (e === "stk") return T`${Math.round(m * 10) / 10} pcs`;
    if (m >= 1000) return `${String(Math.round(m / 100) / 10).replace(".", ",")} ${e === "g" ? "kg" : "l"}`;
    return `${Math.round(m)} ${e}`;
  }

  async _strichcode(datei) {
    const bild = await createImageBitmap(datei, { imageOrientation: "from-image" });
    if ("BarcodeDetector" in window) {
      try {
        const codes = await new window.BarcodeDetector({ formats: ["ean_13", "ean_8", "upc_a", "upc_e"] }).detect(bild);
        if (codes.length) return codes[0].rawValue;
      } catch (e) { /* weiter mit ZXing */ }
    }
    if (!window.ZXing) {
      await new Promise((ok, f) => { const sc = document.createElement("script"); sc.src = "https://unpkg.com/@zxing/library@0.21.3/umd/index.min.js"; sc.integrity = "sha384-BzBxP10ZE72aitqj5UMmUsbKFliP/DZqA8Wq+BNNhlIJDGoEd1tpkMYXOg9+n6sB"; sc.crossOrigin = "anonymous"; sc.onload = ok; sc.onerror = () => f(new Error(T("Barcode reader could not be loaded"))); document.head.append(sc); });
    }
    const c = document.createElement("canvas"); const f = Math.min(1, 1600 / Math.max(bild.width, bild.height));
    c.width = Math.round(bild.width * f); c.height = Math.round(bild.height * f); c.getContext("2d").drawImage(bild, 0, 0, c.width, c.height);
    const img = new Image(); img.src = c.toDataURL("image/jpeg", 0.9); await img.decode();
    const r = await new window.ZXing.BrowserMultiFormatReader().decodeFromImage(img);
    return r.getText();
  }

  async _f_scan({ modus }) {
    const f = this._fenster(modus === "rein" ? T("Scan groceries in") : T("Scan used-up items"));
    f.append(this._el("div", "klein", modus === "rein"
      ? T("Photograph the barcode (close and sharp). Then pick the expiry date – the item goes on the shelf and is ticked off the shopping list.")
      : T("Photograph the barcode – the oldest package is taken out.")));
    const wahl = this._el("input"); wahl.type = "file"; wahl.accept = "image/*"; wahl.setAttribute("capture", "environment"); wahl.hidden = true;
    const code = this._el("input", "eingabe"); code.placeholder = T("… or type the barcode number"); code.inputMode = "numeric";
    const status = this._el("div", "klein");
    const z = this._el("div", "reihe");
    z.append(wahl, this._knopf(T("📷 Photograph barcode"), () => wahl.click(), "knopf blau"));
    f.append(z, code, this._knopf(T("Next"), () => los(code.value), "knopf"), status);
    const los = async (ean) => {
      ean = String(ean || "").replace(/\D/g, "");
      if (ean.length < 8) { status.textContent = T("Not a valid barcode."); return; }
      status.textContent = T("Looking up product …");
      if (modus === "raus") {
        const r = await this._tu(() => this._api("bestand/raus", { ean }));
        status.textContent = r ? T`Taken out: ${r.zutat}${r.nachgefuellt ? T(" – below minimum stock, now on the shopping list") : ""}` : "";
        code.value = ""; return;
      }
      try { const p = await this._api(`produkt/${ean}`); this._zeige("einbuchen", { p, weiter: true }); }
      catch (e) { status.textContent = e.message; }
    };
    wahl.addEventListener("change", async () => {
      if (!wahl.files[0]) return;
      status.textContent = T("Reading barcode …");
      try { const ean = await this._strichcode(wahl.files[0]); code.value = ean; los(ean); }
      catch (e) { status.textContent = T("No barcode detected – get closer, hold it straight, or type the number."); }
      wahl.value = "";
    });
    code.addEventListener("keydown", (e) => { if (e.key === "Enter") los(code.value); });
  }

  _f_einbuchen({ p, weiter }) {
    const f = this._fenster(p.bekannt ? T("Known product") : p.name ? T("New product") : T("Add without barcode"));
    if (p.quelle === "openfoodfacts" && !p.bekannt) f.append(this._el("div", "klein", T("Details from Open Food Facts – please check briefly, the app remembers them.")));
    if (p.ean && !p.name) f.append(this._el("div", "hinweis", T`Barcode ${p.ean} is unknown – please enter it once, then the app knows it.`));
    const feld = (label, el) => { const l = this._el("label", "planzeile"); l.append(this._el("span", "pname", label), el); f.append(l); return el; };
    const name = feld(T("Product"), Object.assign(this._el("input", "eingabe"), { value: [p.marke, p.name].filter(Boolean).join(" ") || p.name || "", placeholder: T("e.g. UHT milk 3.5 %") }));
    const zutat = feld(T("Ingredient"), Object.assign(this._el("input", "eingabe"), { value: p.zutat || "", placeholder: T("e.g. milk (for recipes/shopping)") }));
    const mz = this._el("div", "reihe");
    const menge = Object.assign(this._el("input", "eingabe"), { type: "number", value: p.menge || 1, min: 0, step: "any" });
    const einheit = this._segment([["g", "g"], ["ml", "ml"], ["stk", T("pcs")]], p.einheit || "stk");
    const anzahl = Object.assign(this._el("input", "eingabe"), { type: "number", value: 1, min: 1, max: 24 }); anzahl.style.maxWidth = "80px";
    mz.append(menge, einheit, this._el("span", "klein", "×"), anzahl);
    feld(T("Quantity"), mz);
    const ablauf = Object.assign(this._el("input", "eingabe"), { type: "date" });
    const plus = (tage) => { const d = new Date(); d.setDate(d.getDate() + tage); return this._iso(d); };
    ablauf.value = plus(p.haltbar_tage || 7);
    const chips = this._el("div", "chips");
    for (const [t, n] of [[T("+3 days"), 3], [T("+1 week"), 7], [T("+2 weeks"), 14], [T("+1 month"), 30], [T("+3 months"), 90], [T("+1 year"), 365]]) chips.append(this._knopf(t, () => { ablauf.value = plus(n); }, "chip"));
    feld(T("Best before"), ablauf); f.append(chips);
    f.append(this._knopf(T("Add to stock"), async () => {
      const r = await this._tu(() => this._api("bestand", { ean: p.ean, marke: p.marke, name: name.value.trim(), zutat: zutat.value.trim(), menge: Number(menge.value),
        einheit: einheit.wert, anzahl: Number(anzahl.value), ablauf: ablauf.value || null }));
      if (!r) return;
      this._meldung(`Eingebucht: ${name.value || r.zutat}` + (r.gestrichen ? T` – ticked off the shopping list (“${r.gestrichen}”)` : ""));
      if (weiter) this._zeige("scan", { modus: "rein" }); else this._zu();
    }, "knopf breit blau"));
  }

  _f_mindest({ g }) {
    const f = this._fenster(T`Minimum stock: ${g.anzeige}`);
    f.append(this._el("div", "klein", T("If the stock falls below this, it goes on the shopping list automatically. 0 = no minimum.")));
    const z = this._el("div", "reihe");
    const e0 = (g.mindest && g.mindest.einheit) || (g.summe && g.summe.einheit) || "stk";
    const menge = Object.assign(this._el("input", "eingabe"), { type: "number", value: g.mindest ? g.mindest.menge : 0, min: 0, step: "any" });
    const einheit = this._segment([["g", "g"], ["ml", "ml"], ["stk", T("pcs")]], e0);
    z.append(menge, einheit); f.append(z);
    f.append(this._knopf(T("Save"), async () => {
      const r = await this._tu(() => this._api("mindest", { zutat: g.zutat, menge: Number(menge.value), einheit: einheit.wert }));
      if (r) { this._zu(); if (r.nachgefuellt) this._meldung(T("Below minimum – now on the shopping list")); }
    }, "knopf breit blau"));
  }

  async _f_bald({ zutat, name }) {
    const f = this._fenster(T`Recipes with ${name}`);
    const r = (await this._api(`rezepte_mit/${encodeURIComponent(zutat)}`)).rezepte;
    if (r.length) {
      const raster = this._el("div", "raster");
      for (const x of r) raster.append(this._kachel(x));
      f.append(raster);
    } else f.append(this._el("div", "klein", T("No recipe of your own with it.")));
    f.append(this._suchLinks(name));
  }

  async _f_verschieben({ datum }) {
    const [name] = this._tagName(datum);
    const f = this._fenster(T`Move ${name} to …`);
    f.append(this._el("div", "klein", T("If the day is already taken, the two days are swapped. Suggestions and votes move along.")));
    const liste = this._el("div", "liste");
    for (const t of this._plan.tage) {
      if (t.datum === datum) continue;
      const [n, dat] = this._tagName(t.datum);
      const g = t.vorschlaege.find((v) => v.id === t.gewinner);
      const z = this._el("button", "zeile");
      const tx = this._el("div", "text");
      tx.append(this._el("div", "vname", `${n}, ${dat}`), this._el("div", "meta", g ? T`swap with: ${g.titel}` : "frei"));
      z.append(g ? this._bildKasten(g, "mini") : this._el("div", "mini leerbild", "–"), tx);
      z.addEventListener("click", () => this._verschieben(datum, t.datum, !!t.vorschlaege.length));
      liste.append(z);
    }
    f.append(liste);
  }
  async _verschieben(von, nach, getauscht) {
    if (von === nach) return;
    const ok = await this._tu(() => this._api("plan/verschieben", { von, nach }));
    if (ok) { this._zu(); this._offen = nach; this._render(); this._meldung(getauscht ? T("Days swapped") : T("Moved")); }
  }
  // Am PC: Gericht auf einen anderen Tag ziehen
  _ziehbar(el, t) {
    if (!this._darf || this._c.groesse === "tv" || this._c.groesse === "kalender") return;
    if (t.vorschlaege.length) {
      el.draggable = true;
      el.addEventListener("dragstart", (e) => { e.dataTransfer.setData("text/essen-tag", t.datum); e.dataTransfer.effectAllowed = "move"; el.classList.add("zieht"); });
      el.addEventListener("dragend", () => el.classList.remove("zieht"));
    }
    el.addEventListener("dragover", (e) => { if ([...e.dataTransfer.types].includes("text/essen-tag")) { e.preventDefault(); el.classList.add("ziel"); } });
    el.addEventListener("dragleave", () => el.classList.remove("ziel"));
    el.addEventListener("drop", (e) => {
      e.preventDefault(); el.classList.remove("ziel");
      const von = e.dataTransfer.getData("text/essen-tag");
      if (von && von !== t.datum) this._verschieben(von, t.datum, !!t.vorschlaege.length);
    });
  }

  async _kiPlan() {
    const r = await this._tu(() => this._api("plan/ki", { tage: this._tage(), start: this._start || undefined }));
    if (r) this._meldung(T`AI plan: ${r.tage.length} days filled` + ((r.hinweise || []).length ? " – " + r.hinweise.map((h) => h.text).join("; ") : ""));
  }

  // ---------- Ebenen (Fenster über der Karte)
  async _rezepte(alle) {
    if (!this._rz || alle || Date.now() - this._rzZeit > 60e3) { this._rz = (await this._api("rezepte")).rezepte; this._rzZeit = Date.now(); }
    return this._rz;
  }
  _zu() {
    this._wischOffen = false;
    this.shadowRoot.querySelector(".ebene").replaceChildren(); clearInterval(this._poll);
    if (!this._hinten) clearInterval(this._ipoll);
    if (this._rundeAktiv && this._status.runde.rezept_id) this._fokus({ rezept_id: null });
  }
  _fenster(titel, o = {}) {
    const e = this.shadowRoot.querySelector(".ebene"); e.replaceChildren();
    const hg = this._el("div", "hg"); hg.addEventListener("click", (x) => { if (x.target === hg) this._zu(); });
    this._scrollSperre(hg);
    const f = this._el("div", "fenster");
    const k = this._el("div", "fkopf"); k.append(this._el("b", null, titel));
    const kn = this._el("div", "reihe fknoepfe");
    if (o.minimieren) kn.append(this._knopf("–", () => this._minimieren(hg, titel), "zu"));
    kn.append(this._knopf("✕", () => this._zu(), "zu")); k.append(kn);
    const inhalt = this._el("div", "finhalt");
    f.append(k, inhalt); hg.append(f); e.append(hg);
    return inhalt;
  }
  // iPad/iPhone: Wischen im Fenster nie an die Seite dahinter weitergeben. Gescrollt wird nur ein Bereich, der in die
  // Wischrichtung noch Platz hat (Liste, Filterleiste quer); am Anfang/Ende oder außerhalb wird die Bewegung geschluckt.
  _scrollSperre(hg) {
    let x0 = 0, y0 = 0;
    hg.addEventListener("touchstart", (e) => { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; }, { passive: true });
    hg.addEventListener("touchmove", (e) => {
      if (e.touches.length > 1) return;                       // Zoomen mit zwei Fingern nicht stören
      const dx = e.touches[0].clientX - x0, dy = e.touches[0].clientY - y0;
      const quer = Math.abs(dx) > Math.abs(dy);
      for (let el of e.composedPath()) {
        if (el === hg) break;
        if (!(el instanceof Element)) continue;
        const st = getComputedStyle(el);
        if (quer && /(auto|scroll)/.test(st.overflowX) && el.scrollWidth > el.clientWidth + 1) {
          if ((dx > 0 && el.scrollLeft > 0) || (dx < 0 && el.scrollLeft + el.clientWidth < el.scrollWidth - 1)) return;
        }
        if (!quer && /(auto|scroll)/.test(st.overflowY) && el.scrollHeight > el.clientHeight + 1) {
          if ((dy > 0 && el.scrollTop > 0) || (dy < 0 && el.scrollTop + el.clientHeight < el.scrollHeight - 1)) return;
        }
      }
      if (e.cancelable) e.preventDefault();
    }, { passive: false });
  }
  // Fenster (Import) klein machen: läuft weiter, unten rechts als Pille mit Fortschritt; Antippen holt es zurück
  _minimieren(hg, titel) {
    const h = this.shadowRoot.querySelector(".hinten");
    h.replaceChildren();
    this.shadowRoot.querySelector(".ebene").replaceChildren();
    hg.hidden = true; h.append(hg);
    const pille = this._el("button", "minipille");
    const b = this._balken(); this._miniBalken = b;
    b.setze(...(this._letzterStand || [0, T("Not started yet – tap")]));
    pille.append(this._el("b", null, titel), b.el);
    pille.addEventListener("click", () => this._zurueckholen());
    h.append(pille);
    this._hinten = hg;
  }
  _zurueckholen() {
    const hg = this._hinten; if (!hg) return;
    this._hinten = null; this._miniBalken = null;
    this.shadowRoot.querySelector(".hinten").replaceChildren();
    const e = this.shadowRoot.querySelector(".ebene"); clearInterval(this._poll); e.replaceChildren(hg); hg.hidden = false;
  }
  _importZu() {
    clearInterval(this._ipoll); this._hinten = null; this._miniBalken = null; this._letzterStand = null;
    this.shadowRoot.querySelector(".hinten").replaceChildren();
    if (this.shadowRoot.querySelector(".ebene .import")) this._zu();
  }
  // Fortschrittsbalken: setze(prozent, text). Zwischen den Abfragen schleicht er langsam weiter, damit man sieht, dass es läuft.
  _balken() {
    const el = this._el("div", "fbalken");
    const spur = this._el("div", "fspur"); const fuell = this._el("div", "ffuell"); spur.append(fuell);
    const tx = this._el("div", "ftext"); el.append(spur, tx);
    let ziel = 0, jetzt = 0;
    const zeichne = () => { fuell.style.width = jetzt.toFixed(1) + "%"; };
    let war = false;
    const t = setInterval(() => {
      if (el.isConnected) war = true;
      else if (war && !el.parentNode) { clearInterval(t); return; }      // Fenster zu: aufhören (minimiert hängt er noch im DOM)
      if (ziel > 0 && ziel < 100 && jetzt < Math.min(ziel + 12, 97)) { jetzt += 0.4; zeichne(); }      // 0 = noch nicht gestartet: steht still
    }, 500);
    return { el, setze: (p, text, fehler) => {
      ziel = p; jetzt = Math.max(jetzt, p); if (p >= 100) clearInterval(t); zeichne();
      tx.textContent = text || ""; el.classList.toggle("rot", !!fehler); el.classList.toggle("gruen", p >= 100 && !fehler);
    } };
  }
  _stand(p, text, fehler) {
    this._letzterStand = [p, text, fehler];
    if (this._importBalken) this._importBalken.setze(p, text, fehler);
    if (this._miniBalken) this._miniBalken.setze(p, text, fehler);
  }

  async _zeige(art, o = {}) {
    try { await this["_f_" + art](o); } catch (e) { this._meldung(String(e.message || e), true); }
  }

  async _f_waehlen({ datum, aenderung }) {
    const [name] = this._tagName(datum);
    const f = this._fenster(T`${aenderung ? T("Different dish") : T("Dish")} for ${name}`);
    const notiz = this._el("input", "eingabe"); notiz.placeholder = T("Why? (optional)");
    if (aenderung) f.append(notiz);
    const such = this._el("input", "eingabe"); such.placeholder = T("Search recipes …"); f.append(such);
    let gleichFest = this._admin;
    if (this._admin) {
      const l = this._el("label", "reihe adminwahl"); const c = this._el("input"); c.type = "checkbox"; c.checked = true;
      c.addEventListener("change", () => { gleichFest = c.checked; });
      l.append(c, this._el("span", "klein", T("📌 Fix right away (admin – no vote)"))); f.append(l);
    }
    // 🤖 Die KI sucht ein anderes Gericht aus – „Warum?“ gilt dabei als Wunsch („Kein Fleisch“, „zu aufwendig“) und sie lernt daraus
    f.append(this._knopf(aenderung ? T("🤖 AI: suggest something else") : T("🤖 AI: suggest a dish"), async () => {
      const grund = (notiz.value.trim() || this._suchVerstehen(such.value).verstanden.join(", ")) || null;
      const r = await this._tu(() => this._api("plan/ki_tag", { datum, grund, fest: gleichFest }));
      if (!r) return;
      this._offen = datum; this._zu(); this._render();
      if (r.tage && r.tage.length) {
        const t = r.tag && r.tag.vorschlaege.find((v) => v.id === r.tage[0].vorschlag_id);
        this._meldung(T`🤖 Suggestion for ${name}: ${t ? t.titel : T("new dish")}`);
      } else this._meldung((r.hinweise || []).map((h) => h.text).join("; ") || T("No matching recipe found"), !(r.gesucht || []).length);
    }, "knopf breit ki"));
    const waehlen = async (rid) => {
      const ok = await this._tu(async () => {
        const v = await this._api("vorschlag", { datum, rezept_id: rid, aenderung: !!aenderung, notiz: notiz.value.trim() || null });
        if (gleichFest) await this._api("vorschlag/fest", { id: v.id });
        return v;
      });
      if (ok) { this._offen = datum; this._zu(); this._render(); }
    };
    // Aktivitäten (Reste, Essen gehen …) mit einem Tipp eintragen
    const aktReihe = this._el("div", "reihe aktwahl"); f.append(aktReihe);
    this._api("aktivitaeten").then((x) => {
      for (const ak of x.aktivitaeten || []) {
        const b = this._knopf(`${ak.emoji || "📅"} ${ak.name}`, () => waehlen(ak.rezept_id), "knopf");
        b.title = T("No cooking on this day"); aktReihe.append(b);
      }
    }).catch(() => aktReihe.remove());
    let rz = null;
    const filter = this._filterLeiste(null, true, () => { if (rz) zeigen(); });
    const hinweis = this._el("div", "klein filterhinweis");
    f.append(filter.el, hinweis);
    const liste = this._el("div", "liste wahlraster"); f.append(liste);
    rz = await this._rezepte();
    const zeigen = () => {
      liste.replaceChildren();
      const fl = filter.anwenden(rz, such.value);
      hinweis.textContent = [`${fl.liste.length} ${fl.liste.length === 1 ? T("Recipe") : T("Recipes")}`, fl.hinweis].filter(Boolean).join(" · ");
      for (const r of fl.liste.slice(0, 80)) {
        const z = this._el("button", "zeile wahlk"); z.append(this._bildKasten(r, "mini"), this._el("div", "vname", r.titel));
        z.addEventListener("click", () => waehlen(r.id));
        liste.append(z);
      }
      if (!liste.children.length) liste.append(this._suchLinks(fl.worte, fl.aktiv ? () => { such.value = ""; filter.aus(); } : null));
    };
    such.addEventListener("input", zeigen); zeigen(); such.focus();
  }

  async _f_hand() {
    // Auswahl bleibt erhalten, während man zwischen Plan und Rezeptauswahl wechselt
    if (!this._hand || this._hand.start !== this._plan.tage[0].datum) this._hand = { start: this._plan.tage[0].datum, wahl: {} };
    const wahl = this._hand.wahl;
    const f = this._fenster(T("Make the plan yourself"));
    f.append(this._el("div", "klein", T("Tap a day and choose a dish. The others approve the plan or suggest something else for single days.")));
    const tab = this._el("div", "liste");
    for (const t of this._plan.tage) {
      const [name, datum] = this._tagName(t.datum);
      const g = t.vorschlaege.find((v) => v.id === t.gewinner);
      const neu = wahl[t.datum];
      const z = this._el("button", "eintrag handzeile" + (neu ? " aktiv" : ""));
      z.append(neu ? this._bildKasten(neu, "mini") : g ? this._bildKasten(g, "mini") : this._el("div", "mini leerbild", "＋"));
      const tx = this._el("div", "text");
      tx.append(this._el("div", "meta", `${name}, ${datum}`), this._el("div", "vname", neu ? neu.titel : g ? g.titel : "frei"));
      if (!neu && g) tx.append(this._el("div", "meta", T("stays as planned")));
      if (neu) tx.append(this._el("div", "meta", T("newly chosen")));
      z.append(tx, this._el("div", "pfeil", "›"));
      z.addEventListener("click", () => this._zeige("handwahl", { datum: t.datum }));
      tab.append(z);
    }
    f.append(tab);
    const anzahl = Object.keys(wahl).length;
    f.append(this._knopf(anzahl ? T`Propose plan (${anzahl} ${anzahl === 1 ? T("day") : T("days")})` : T("Propose plan"), async () => {
      if (!anzahl) return this._meldung(T("No dish chosen yet."), true);
      const tage = Object.fromEntries(Object.entries(wahl).map(([d, r]) => [d, r.id]));
      const r = await this._tu(() => this._api("plan/hand", { tage }));
      if (r) { this._hand = null; this._zu(); this._meldung(T("Plan is up for approval") + ((r.hinweise || []).length ? T(" – note: ") + r.hinweise.map((h) => h.text).join("; ") : "")); }
    }, "knopf breit blau"));
  }

  async _f_handwahl({ datum }) {
    const [name, dat] = this._tagName(datum);
    const f = this._fenster(`${name}, ${dat}`);
    const t = this._plan.tage.find((x) => x.datum === datum);
    const g = t && t.vorschlaege.find((v) => v.id === t.gewinner);
    const zurueck = () => this._zeige("hand");
    f.append(this._knopf(g ? T`Stays as planned: ${g.titel}` : T("Leave free"), () => { delete this._hand.wahl[datum]; zurueck(); }, "knopf breit"));
    const such = this._el("input", "eingabe"); such.placeholder = T("Search recipes …"); f.append(such);
    let rz = null;
    const filter = this._filterLeiste(null, true, () => { if (rz) zeigen(); });
    const hinweis = this._el("div", "klein filterhinweis");
    const raster = this._el("div", "raster klein-raster"); f.append(filter.el, hinweis, raster);
    rz = await this._rezepte();
    const zeigen = () => {
      raster.replaceChildren();
      const fl = filter.anwenden(rz, such.value);
      hinweis.textContent = [`${fl.liste.length} ${fl.liste.length === 1 ? T("Recipe") : T("Recipes")}`, fl.hinweis].filter(Boolean).join(" · ");
      for (const r of fl.liste) {
        const k = this._el("button", "kachel kachelknopf");
        k.append(this._bildKasten(r, "kachelbild"), this._el("div", "kname", r.titel));
        k.addEventListener("click", () => { this._hand.wahl[datum] = r; zurueck(); });
        raster.append(k);
      }
      if (!raster.children.length) raster.append(this._suchLinks(fl.worte, fl.aktiv ? () => { such.value = ""; filter.aus(); } : null));
    };
    such.addEventListener("input", zeigen); zeigen(); such.focus();
  }

  async _f_import() {
    if (this._hinten) return this._zurueckholen();     // läuft schon ein Import: den zurückholen
    const f = this._fenster(T("Import recipe"), { minimieren: true });
    f.classList.add("import");
    this._letzterStand = null;
    // Link-Feld: einzeilig, wächst mit; „▾“ klappt es für viele Links auf (dann ein Link pro Zeile, Enter = neue Zeile)
    const url = this._el("textarea", "eingabe linkfeld"); url.rows = 1; url.spellcheck = false;
    url.placeholder = T("Paste a recipe link"); url.title = T("Separate several links with spaces, or use ▾ for one per line");
    let auf = false;
    const passen = () => { url.style.height = "auto"; url.style.height = Math.min(url.scrollHeight + 2, 260) + "px"; };
    const klapp = this._knopf("▾", () => {
      auf = !auf; url.classList.toggle("auf", auf); klapp.textContent = auf ? "▴" : "▾";
      klapp.title = auf ? T("Collapse") : T("Expand for several links");
      if (auf && url.value.trim() && !url.value.endsWith("\n")) url.value = url.value.trim().split(/\s+/).join("\n") + "\n";
      passen(); url.focus();
    }, "knopf rund klapp");
    klapp.title = T("Expand for several links");
    url.addEventListener("input", passen);
    url.addEventListener("paste", () => setTimeout(() => { if (/\s\S/.test(url.value.trim()) && !auf) klapp.click(); passen(); }, 0));
    const los = this._knopf(T("Import"), () => start(), "knopf blau");
    const z = this._el("div", "reihe linkreihe"); z.append(url, klapp, los); f.append(z);
    const selbst = this._el("div", "reihe");
    selbst.append(this._el("span", "klein", T("No link, no photo? Family recipe or from memory:")),
      this._knopf(T("✍️ Write it yourself"), () => this._zeige("selbst"), "knopf"));
    const lz = this._el("div", "reihe");
    lz.append(this._el("span", "klein", T("Some sites block automatic downloads: open the recipe in your own browser, copy it with the bookmarklet (⚙ Settings → Import) and paste it below.")));
    f.append(lz);
    const text = this._el("textarea", "eingabe"); text.rows = 4; text.placeholder = T("… or paste recipe text");
    f.append(text);
    // Fotos (Kochbuch) und PDFs – Hochladen nur in der Seitenleiste (über das Dashboard wären die Dateien zu groß)
    let dateien = [];
    const fz = this._el("div", "reihe");
    const dinfo = this._el("span", "klein");
    if (this._c.direkt) {
      const wahl = this._el("input"); wahl.type = "file"; wahl.accept = "image/*,application/pdf"; wahl.multiple = true; wahl.hidden = true;
      wahl.addEventListener("change", async () => {
        dinfo.textContent = T("Preparing …");
        try { dateien = await Promise.all([...wahl.files].slice(0, 8).map((d) => this._dateiLesen(d))); }
        catch (e) { dateien = []; this._meldung(T("Could not read the file: ") + e.message, true); }
        dinfo.textContent = dateien.length ? T`${dateien.length} ${dateien.length === 1 ? T("file") : T("files")} selected – tap “Import”` : "";
      });
      fz.append(wahl, this._knopf(T("📷 Photo / PDF"), () => wahl.click()), dinfo);
    } else {
      fz.append(this._knopf(T("📷 Photo / PDF – in the sidebar"), () => { this._zu(); this._seitenleiste(); }));
    }
    f.append(fz);
    f.append(selbst);
    const aus = this._el("div"); f.append(aus);
    // Enter startet; aufgeklappt gibt Enter eine neue Zeile (Starten dann mit Strg+Enter oder dem Knopf)
    url.addEventListener("keydown", (e) => { if (e.key === "Enter" && (!auf || e.ctrlKey || e.metaKey)) { e.preventDefault(); start(); } });
    url.focus();
    const start = async (trotzdem = false) => {
      const links = url.value.trim().split(/\s+/).filter((x) => /^https?:\/\//.test(x));
      if (links.length > 1 && !text.value.trim() && !dateien.length) return this._sammelImport(links, aus, los);
      const t = text.value.trim();
      if (!url.value.trim() && !t && !dateien.length) return;
      los.disabled = true;
      this._importBalken = this._balken();
      aus.replaceChildren(this._importBalken.el, this._el("div", "klein", dateien.length ? T("Photos/PDFs take 1–3 minutes – with “–” at the top you can minimise the window meanwhile.")
        : T("With AI it can take 1–2 minutes – with “–” at the top you can minimise the window meanwhile.")));
      this._stand(dateien.length ? 3 : 2, dateien.length ? T("Uploading …") : T("Starting …"));
      let r = await this._tu(() => this._api("import", { url: url.value.trim(), text: t, dateien, trotzdem }), false);
      if (r && r.schon_da) {
        const alt = r.schon_da; r = null;
        los.disabled = false; this._letzterStand = null; this._importBalken = null;
        if (this._hinten) this._zurueckholen();
        const z = this._el("div", "reihe");
        z.append(this._el("span", null, T`Already there: “${alt.titel}”`),
          this._knopf(T("View"), () => this._zeige("rezept", { id: alt.id }), "knopf blau"),
          this._knopf(T("Import again anyway"), () => start(true), "knopf"));
        aus.replaceChildren(z);
        return;
      }
      if (!r || !r.job) {
        los.disabled = false; aus.replaceChildren(); this._letzterStand = null; this._importBalken = null;
        if (this._hinten) { this._zurueckholen(); this._meldung(T("Import could not be started – please tap “Import” again"), true); }
        return;
      }
      clearInterval(this._ipoll);
      this._ipoll = setInterval(async () => {
        let j; try { j = await this._api(`import/${r.job}`); } catch (e) { return; }
        if (j.status === "fehler") {
          clearInterval(this._ipoll); los.disabled = false; this._stand(100, T("Didn't work – tap"), true);
          aus.replaceChildren(this._el("div", "hinweis", T("Didn't work: ") + j.fehler));
        } else if (j.status === "fertig") {
          clearInterval(this._ipoll); this._stand(100, T("Done – tap to view"));
          if (this._hinten) this._meldung(T("Recipe read – tap bottom right to view"));
          this._vorschau(aus, j.rezept);
        } else this._stand(j.fortschritt || 0, j.schritt || T("Waiting …"));
      }, 2500);
    };
  }

  _f_lesezeichen() {
    const f = this._fenster(T("Bookmarklet “To Fooodie”"));
    this._lesezeichenBox(f, false);
  }

  // Mehrere Links: nacheinander importieren und direkt übernehmen, Fortschritt pro Link
  async _sammelImport(links, aus, los) {
    los.disabled = true;
    const r = await this._tu(() => this._api("import/sammel", { urls: links, melden: false }), false);
    if (!r) { los.disabled = false; return; }
    this._importBalken = this._balken();
    aus.replaceChildren(this._el("h4", null, T`${links.length} links`), this._importBalken.el);
    this._stand(1, T`0 of ${r.jobs.length} done`);
    const liste = this._el("div", "liste"); aus.append(liste);
    for (const n of r.schon_da) liste.append(this._el("div", "klein", `↺ schon vorhanden: ${n}`));
    for (const f of r.fehler) liste.append(this._el("div", "klein", `✗ ${f}`));
    const zeilen = {};
    for (const j of r.jobs) { zeilen[j] = this._el("div", "klein", T("⏳ waiting …")); liste.append(zeilen[j]); }
    if (!r.jobs.length) { los.disabled = false; return; }
    clearInterval(this._ipoll);
    this._ipoll = setInterval(async () => {
      let offen = 0, ok = 0, summe = 0;
      for (const j of r.jobs) {
        let x; try { x = await this._api(`import/${j}`); } catch (e) { offen++; continue; }
        const z = zeilen[j];
        summe += x.status === "fertig" || x.status === "fehler" ? 100 : (x.fortschritt || 0);
        if (x.status === "fertig") { ok++; z.textContent = `✓ ${(x.rezept && x.rezept.titel) || x.url}`; z.className = "vname"; }
        else if (x.status === "fehler") z.textContent = `✗ ${x.url} – ${x.fehler || T("Error")}`;
        else { offen++; z.textContent = `${x.status === "laeuft" ? T("⏳ reading") : T("⏳ waiting")} … ${x.url}`; }
      }
      const fertig = r.jobs.length - offen;
      this._stand(Math.max(1, summe / r.jobs.length), offen ? T`${fertig} of ${r.jobs.length} done` : T`${ok} of ${r.jobs.length} imported – tap`, !offen && ok < r.jobs.length);
      if (!offen) {
        clearInterval(this._ipoll); los.disabled = false; this._rz = null;
        const alle = ok === r.jobs.length && !r.fehler.length;
        this._meldung(alle ? T`All ${ok} recipes imported` : T`${ok} of ${r.jobs.length} recipes imported`);
        if (alle) this._importZu();   // bei Fehlern offen lassen, damit man sieht, welcher Link nicht ging
        this._zeit = 0; this._laden();
      }
    }, 2500);
  }

  // Foto verkleinern (max. 2400 px, JPEG) bzw. PDF unverändert -> {name, daten: base64}
  async _dateiLesen(d) {
    const b64 = (blob) => new Promise((ok, f) => { const r = new FileReader(); r.onload = () => ok(String(r.result).split(",")[1]); r.onerror = f; r.readAsDataURL(blob); });
    if (d.type === "application/pdf" || /\.pdf$/i.test(d.name)) return { name: d.name, daten: await b64(d) };
    const bild = await createImageBitmap(d, { imageOrientation: "from-image" });
    const f = Math.min(1, 2400 / Math.max(bild.width, bild.height));
    const c = document.createElement("canvas"); c.width = Math.round(bild.width * f); c.height = Math.round(bild.height * f);
    c.getContext("2d").drawImage(bild, 0, 0, c.width, c.height);
    const blob = await new Promise((ok) => c.toBlob(ok, "image/jpeg", 0.88));
    return { name: d.name, daten: await b64(blob) };
  }

  _rezeptAnsicht(ziel, r, neuZeichnen) {
    neuZeichnen = neuZeichnen || ((n) => { ziel.replaceChildren(); this._rezeptAnsicht(ziel, n); });
    const bildPlatz = this._el("div", "bildplatz");
    const bildZeigen = () => {
      bildPlatz.replaceChildren();
      if (r.bild) bildPlatz.append(this._bildKasten(r, "detailbild", true));
      if (r.id && this._darf) bildPlatz.append(this._bildFeld(r, bildZeigen));
    };
    bildZeigen();
    ziel.append(bildPlatz);
    const knoepfe = this._el("div", "reihe");
    if ((r.schritte || []).length && r.id && r.status !== "vorschau") knoepfe.append(this._knopf(T("👩‍🍳 Cooking mode – step by step"), () => this._kochmodus(r), "knopf blau"));
    if (r.id && this._darf) knoepfe.append(this._knopf(T("✏️ Edit"), () => this._rezeptEditor(ziel, r, neuZeichnen), "knopf"));
    if (r.id) knoepfe.append(this._knopf(T("🖨 Print"), () => this._drucken(r), "knopf"));
    if (r.id && this._admin && r.status !== "vorschau") {
      // Löschen in zwei Schritten (ohne Browser-Dialog): erst „Wirklich löschen?“, dann innerhalb von 5 s nochmal tippen
      let scharf = null;
      const weg = this._knopf(T("🗑 Delete"), async () => {
        if (!scharf) {
          weg.textContent = T("Really delete?"); weg.classList.add("rot");
          scharf = setTimeout(() => { scharf = null; weg.textContent = T("🗑 Delete"); weg.classList.remove("rot"); }, 5000);
          return;
        }
        clearTimeout(scharf); scharf = null;
        if (await this._tu(() => this._api(`rezept/${r.id}/loeschen`, {}))) { this._zu(); this._meldung(T`“${r.titel}” deleted`); }
        else { weg.textContent = T("🗑 Delete"); weg.classList.remove("rot"); }
      }, "knopf");
      knoepfe.append(weg);
    }
    if (knoepfe.children.length) ziel.append(knoepfe);
    const spr = r.id && this._darf && r.status !== "vorschau" ? essenRezeptSprache(r) : "";
    if (spr && spr !== ESSEN_SPRACHE) {
      // Rezept in einer anderen Sprache: Übersetzung anbieten (Editor – erst „Speichern“ übernimmt sie)
      const h = this._el("div", "klein", T("This recipe looks like it is in {0}.", essenSprachName(spr)) + " ");
      h.append(this._knopf(T("🌐 Translate into my language"), () => this._rezeptEditor(ziel, r, neuZeichnen, true), "knopf klein ki"));
      ziel.append(h);
    }
    const meta = [r.minuten && T`${r.minuten} min`].filter(Boolean).join(" · ");
    if (meta) ziel.append(this._el("div", "klein", meta));
    if (r.id && r.status !== "vorschau") ziel.append(this._einstufung(r));
    if (r.id && r.status !== "vorschau" && this._admin) ziel.append(this._filterTags(r));
    if (r.hinweis) ziel.append(this._el("div", "hinweis", r.hinweis));
    const zkopf = this._el("div", "reihe zkopf"); zkopf.append(this._el("h4", null, T("Ingredients")));
    const ul = this._el("ul");
    const fuellen = (f) => {
      ul.replaceChildren();
      for (const z of r.zutaten) {
        if (this._ueber(z)) { ul.append(this._zLi(z, f)); continue; }
        const li = this._el("li", null, this._skaliere(z, f));
        const art = this._meinTreffer(z);
        if (art) { li.classList.add(art === "allergie" ? "allergie" : "magnicht"); li.title = art === "allergie" ? T("Your allergy/intolerance") : T("You don't like this"); li.append(this._el("span", "marke", art === "allergie" ? T(" ⚠ your allergy") : T(" · you don't like this"))); }
        ul.append(li);
      }
    };
    this._meineVorlieben().then(() => fuellen(r.id ? this._faktor(r) : 1));
    if (r.id && r.zutaten.length) zkopf.append(this._portionsWahl(r, fuellen));
    fuellen(r.id ? this._faktor(r) : 1);
    ziel.append(zkopf, ul);
    ziel.append(this._el("h4", null, T("Method")));
    const ol = this._el("ol");
    r.schritte.forEach((s, i) => {
      const li = this._el("li", null, s);
      const b = this._gemerkt("kochbilder", true) && this._schrittBild(r, i, false);
      if (b) { b.classList.add("klein"); li.append(b); }
      ol.append(li);
    });
    ziel.append(ol);
    if (r.quelle) { const a = this._el("a", "link", T("Open original page ↗")); a.href = r.quelle; a.target = "_blank"; a.rel = "noopener"; ziel.append(a); }
    if (r.id && r.status !== "vorschau") {
      ziel.append(this._el("h4", null, T("Notes & comments")));
      const box = this._el("div");
      const zeig = () => { box.replaceChildren(this._notizen(r, undefined, zeig)); if (!(r.kommentare || []).length && !this._darf) box.append(this._el("div", "klein", T("No notes yet."))); };
      zeig();
      ziel.append(box);
    }
  }

  // Art / Aufwand / Kosten – danach richtet sich der KI-Plan (nur Mittagsgerichte, werktags nichts Aufwendiges/Teures)
  _einstufung(r) {
    const NAMEN_E = { art: { haupt: T("Main dish"), suess: T("Cake/dessert"), beilage: T("Side/bread/dip"), fruehstueck: T("Breakfast"), snack: "Snack", sonstiges: T("Other") },
      aufwand: { einfach: T("easy"), mittel: T("medium"), aufwendig: T("elaborate") }, kosten: { guenstig: T("cheap"), mittel: T("medium"), teuer: T("expensive") } };
    const VOR = { art: "", aufwand: T("Effort: "), kosten: T("Cost: ") };
    if (!this._darf) return this._el("div", "klein", ["art", "aufwand", "kosten"].filter((k) => r[k]).map((k) => VOR[k] + NAMEN_E[k][r[k]]).join(" · "));
    const z = this._el("div", "reihe einstufung");
    for (const k of ["art", "aufwand", "kosten"]) {
      const s = this._el("select", "eingabe");
      s.title = T("For the AI plan – once set by hand, the AI won't change it");
      for (const [w, n] of Object.entries(NAMEN_E[k])) { const o = this._el("option", null, VOR[k] + n); o.value = w; s.append(o); }
      s.value = r[k] || "";
      s.addEventListener("change", async () => {
        const x = await this._tu(() => this._api("rezepte/einstufung", { id: r.id, [k]: s.value }), false);
        if (x) { Object.assign(r, x); this._rz = null; if (this._rcache) delete this._rcache[r.id]; }
      });
      z.append(s);
    }
    return z;
  }

  // Rezept korrigieren: Titel, Portionen, Zeit, Quelle, Zutaten (eine pro Zeile), Schritte (einer pro Zeile)
  _rezeptEditor(ziel, r, fertig, gleichUebersetzen) {
    const neuAnlegen = !r.id;
    ziel.replaceChildren(this._el("h3", null, neuAnlegen ? T("New recipe") : T("Edit recipe")));
    // 🌐 Übersetzen: die KI trägt die Übersetzung hier ein – gespeichert wird erst mit „Save“
    const uebZeile = this._el("div", "reihe");
    const uebKnopf = this._knopf(T("🌐 Translate into my language"), () => {}, "knopf ki"); uebKnopf.type = "button";
    uebKnopf.title = T("The AI translates title, ingredients and steps into {0}. Check it, then save.", essenSprachName(ESSEN_SPRACHE));
    const uebStatus = this._el("span", "klein");
    uebZeile.append(uebKnopf, uebStatus);
    if (!neuAnlegen) ziel.append(uebZeile);
    const feld = (label, el) => { const l = this._el("label", "planzeile"); l.append(this._el("span", "pname", label), el); ziel.append(l); return el; };
    const titel = feld(T("Title"), Object.assign(this._el("input", "eingabe"), { value: r.titel || "" }));
    const zahlen = this._el("div", "reihe");
    const portionen = Object.assign(this._el("input", "eingabe"), { type: "number", min: 1, max: 40, value: r.portionen || "", placeholder: T("Servings") });
    const minuten = Object.assign(this._el("input", "eingabe"), { type: "number", min: 0, value: r.minuten || "", placeholder: T("Minutes") });
    zahlen.append(portionen, this._el("span", "klein", T("Servings")), minuten, this._el("span", "klein", T("min")));
    feld(T("Servings & time"), zahlen);
    const quelle = feld(T("Source"), Object.assign(this._el("input", "eingabe"), { value: r.quelle || "", placeholder: neuAnlegen ? T("e.g. Grandma's cookbook or https://… (optional)") : T("https://… (optional)") }));
    // Zutaten einzeln: ein Feld je Zutat, Enter legt das nächste an, Einfügen mehrerer Zeilen verteilt sie auf Felder
    ziel.append(this._el("h4", null, T("Ingredients")));
    ziel.append(this._el("div", "klein editorhilfe", T("One ingredient per field, e.g. “500 g potatoes”. Enter adds the next ingredient. Subheading: “## For the sauce”. Pasting several lines works too – they are split into fields.")));
    const zliste = this._el("div", "zutatliste");
    const zeileNeu = (wert, nach) => {
      const row = this._el("div", "zutatzeile");
      const inp = Object.assign(this._el("input", "eingabe"), { value: wert || "", placeholder: T("e.g. 500 g potatoes") });
      const weg = this._knopf("✕", () => { row.remove(); if (!zliste.children.length) zeileNeu(""); });
      weg.className = "gweg"; weg.title = T("Remove ingredient"); weg.type = "button";
      inp.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") { ev.preventDefault(); zeileNeu("", row).focus(); }
        else if (ev.key === "Backspace" && !inp.value && zliste.children.length > 1) {
          ev.preventDefault(); const vor = row.previousElementSibling || row.nextElementSibling; row.remove(); if (vor) vor.querySelector("input").focus();
        }
      });
      inp.addEventListener("paste", (ev) => {
        const t = (ev.clipboardData || window.clipboardData).getData("text");
        if (!t.includes("\n")) return;
        ev.preventDefault();
        const teile = t.split(/\r?\n/).map((x) => x.trim()).filter(Boolean);
        inp.value = teile.shift() || "";
        let akt = row;
        for (const x of teile) akt = zeileNeu(x, akt).parentElement;
      });
      row.append(inp, weg);
      if (nach) nach.after(row); else zliste.append(row);
      return inp;
    };
    for (const zz of (r.zutaten || [])) zeileNeu(zz);
    if (!zliste.children.length) zeileNeu("");
    const zplus = this._knopf(T("＋ Ingredient"), () => zeileNeu("").focus(), "knopf klein");
    zplus.type = "button";
    ziel.append(zliste, zplus);
    const zutatenLesen = () => [...zliste.querySelectorAll("input")].map((i) => i.value.trim()).filter(Boolean);
    ziel.append(this._el("h4", null, T("Method")));
    ziel.append(this._el("div", "klein editorhilfe", T("Each step on its own line – press Enter for the next step.")));
    const sch = this._el("textarea", "eingabe editor"); sch.value = (r.schritte || []).join("\n");
    if (neuAnlegen) sch.placeholder = T("Peel and dice the potatoes.\nSauté the onion in oil …"); sch.rows = Math.min(16, Math.max(6, (r.schritte || []).length * 2));
    ziel.append(sch);
    const z = this._el("div", "reihe unten");
    z.append(this._knopf(T("Save"), async () => {
      const zeilen = (t) => t.value.split("\n").map((x) => x.trim()).filter(Boolean);
      const daten = { titel: titel.value.trim(), portionen: portionen.value, minuten: minuten.value,
        quelle: quelle.value.trim(), zutaten: zutatenLesen(), schritte: zeilen(sch) };
      const neu = await this._tu(() => this._api(neuAnlegen ? "rezept/neu" : `rezept/${r.id}/bearbeiten`, daten));
      if (!neu) return;
      this._rcache[neu.id] = neu; this._rz = null; this._meldung(neuAnlegen ? T("Recipe created – add a picture?") : T("Recipe saved"));
      fertig(neu);
    }, "knopf blau"), this._knopf(T("Cancel"), () => fertig(r), "knopf"));
    ziel.append(z);
    const uebersetzen = async () => {
      uebKnopf.disabled = true; uebStatus.textContent = T("Translating … (takes about 10–60 seconds)");
      const x = await this._tu(() => this._api(`rezept/${r.id}/uebersetzen`, { ziel: ESSEN_SPRACHE }), false);
      uebKnopf.disabled = false; uebStatus.textContent = "";
      if (!x) return;
      titel.value = x.titel;
      zliste.replaceChildren(); for (const zz of x.zutaten) zeileNeu(zz); if (!zliste.children.length) zeileNeu("");
      sch.value = x.schritte.join("\n");
      uebStatus.textContent = T("Translated – please check, then save.");
    };
    uebKnopf.addEventListener("click", uebersetzen);
    if (gleichUebersetzen && !neuAnlegen) uebersetzen(); else titel.focus();
  }

  // Bild nachträglich setzen: Datei/Foto hochladen oder Bild-Link
  _bildFeld(r, fertig) {
    const w = this._el("div", "bildfeld");
    const auf = this._knopf(r.bild ? T("🖼 Change picture") : T("🖼 Add picture"), () => { auf.hidden = true; form.hidden = false; }, "knopf");
    const form = this._el("div", "bildform"); form.hidden = true;
    const wahl = this._el("input"); wahl.type = "file"; wahl.accept = "image/*"; wahl.hidden = true;
    const link = this._el("input", "eingabe"); link.placeholder = T("… or paste an image link (right-click the image → copy image address)"); link.type = "url";
    const status = this._el("span", "klein");
    const senden = async (daten) => {
      status.textContent = T("Loading picture …");
      const x = await this._tu(() => this._api(`rezept/${r.id}/bild`, daten), false);
      status.textContent = "";
      if (!x) return;
      r.bild = x.bild;
      if (this._rcache[r.id]) this._rcache[r.id].bild = x.bild;
      this._rz = null; this._meldung(T("Picture saved")); this._zeit = 0; this._laden();
      fertig();
    };
    wahl.addEventListener("change", async () => {
      if (!wahl.files[0]) return;
      try { senden({ daten: (await this._dateiLesen(wahl.files[0])).daten }); }
      catch (e) { this._meldung(T("Could not read the picture: ") + e.message, true); }
    });
    const z = this._el("div", "reihe");
    z.append(wahl, this._knopf(T("📷 Photo / file"), () => wahl.click(), "knopf"), link,
      this._knopf(T("Accept"), () => { if (link.value.trim()) senden({ url: link.value.trim() }); }, "knopf blau"), status);
    form.append(z);
    // ✨ KI-Bild per Klick: vor allem für selbst geschriebene Rezepte (ohne Foto aus dem Netz)
    const kiAn = !this._status || this._status.ki_bilder !== false;
    if (kiAn && (!r.bild || r.herkunft === "selbst")) {
      const ki = this._knopf(T("✨ AI image"), async () => {
        ki.disabled = true; const alt = ki.textContent; ki.textContent = T("✨ Painting image …");
        const x = await this._tu(() => this._api(`rezept/${r.id}/ki_bild`, {}), false);
        ki.disabled = false; ki.textContent = alt;
        if (!x) return;
        r.bild = x.bild;
        if (this._rcache[r.id]) this._rcache[r.id].bild = x.bild;
        this._rz = null; this._zeit = 0; this._laden();
        this._meldung(x.weg === "pollinations" ? T("AI image saved (free service Pollinations)") : T("AI image saved"));
        fertig();
      }, "knopf ki");
      ki.title = T("The AI paints a matching photo of the dish (takes about 10–60 seconds)");
      w.append(auf, ki, form);
    } else w.append(auf, form);
    return w;
  }

  _vorschau(ziel, r) {
    ziel.replaceChildren(this._el("h3", null, r.titel));
    this._rezeptAnsicht(ziel, r, (neu) => this._vorschau(ziel, neu));
    const sp = essenRezeptSprache(r);
    if (this._darf && r.id && sp && sp !== ESSEN_SPRACHE) {
      // Rezept aus einer anderen Sprache importiert: Übersetzung anbieten (nur auf Wunsch)
      const h = this._el("div", "hinweis", T("This recipe looks like it is in {0}.", essenSprachName(sp)) + " ");
      h.append(this._knopf(T("🌐 Translate into my language"), () => this._rezeptEditor(ziel, r, (neu) => this._vorschau(ziel, neu), true), "knopf ki"));
      ziel.firstChild.after(h);
    }
    const z = this._el("div", "reihe unten");
    z.append(this._knopf(T("✓ Accept"), async () => { if (await this._tu(() => this._api(`rezept/${r.id}/uebernehmen`, {}))) { this._rz = null; this._zu(); this._meldung(T("Recipe saved")); } }, "knopf blau"),
      this._knopf(T("Discard"), async () => { if (await this._tu(() => this._api(`rezept/${r.id}/verwerfen`, {}))) this._zu(); }, "knopf"));
    ziel.append(z);
  }

  _f_selbst() {
    const f = this._fenster(T("Write a recipe yourself"));
    this._rezeptEditor(f, { titel: "", zutaten: [], schritte: [] }, (neu) => {
      if (!neu || !neu.id) return this._zu();
      this._zeige("rezept", { id: neu.id });
    });
  }

  // Tinder-artig: rechts = 👍, links = 👎, hoch = ⭐ unbedingt. Knöpfe darunter für alle, die nicht wischen mögen.
  _f_wischen({ karten, von }) {
    this._wischOffen = true; this._wischGesehen = this._wischGesehen || new Set();
    const f = this._fenster(T("Vote on the meal plan"));
    f.classList.add("wischen");
    const zaehler = this._el("div", "klein wzaehler");
    const stapel = this._el("div", "wstapel");
    const knoepfe = this._el("div", "wknoepfe");
    const hilfe = this._el("div", "klein whilfe", T("Swipe: right 👍 · left 👎 · up ⭐ must-have"));
    f.append(zaehler, stapel, knoepfe, hilfe);
    let i = 0, ja = 0;
    const fertig = () => {
      this._wischOffen = false;
      stapel.replaceChildren(this._el("div", "wfertig", "🎉"), this._el("h3", null, T("Done – thanks!")),
        this._el("div", "klein", T`${karten.length} dishes rated, ${ja} of them 👍.`));
      knoepfe.replaceChildren(this._knopf(T("To the plan"), () => { this._zu(); this._zeit = 0; this._laden(); }, "knopf blau"));
      zaehler.textContent = ""; hilfe.hidden = true;
    };
    const zeige = () => {
      if (i >= karten.length) return fertig();
      const k = karten[i];
      zaehler.textContent = T`${i + 1} of ${karten.length}` + (von ? T` · sent by ${this._vor(von)}` : "");
      const [tag, datum] = this._tagName(k.datum);
      const karte = this._el("div", "wkarte");
      const bild = this._bildKasten(k, "wbild", true);
      const marke = { ja: this._el("div", "wmarke ja", "👍"), nein: this._el("div", "wmarke nein", "👎"), unbedingt: this._el("div", "wmarke top", "⭐") };
      const tx = this._el("div", "wtext");
      tx.append(this._el("div", "wtag", `${tag} · ${datum}`), this._el("div", "wtitel", k.titel));
      const meta = [k.minuten ? T`${k.minuten} min` : "", k.quelle === "ki" ? T("✨ AI plan") : T`by ${this._vor(k.von || "")}`,
        k.dafuer.length ? `👍 ${k.dafuer.map((n) => this._vor(n)).join(", ")}` : "", k.andere ? T`+${k.andere} other suggestions` : ""].filter(Boolean);
      tx.append(this._el("div", "klein", meta.join(" · ")));
      if (k.notiz) tx.append(this._el("div", "klein", `„${k.notiz}“`));
      const ansehen = this._knopf(T("View recipe"), () => this._rezeptKurz(k.rezept_id), "link");
      tx.append(ansehen);
      karte.append(bild, marke.ja, marke.nein, marke.unbedingt, tx);
      stapel.replaceChildren(karte);
      // Ziehen mit Finger oder Maus
      let x0 = null, y0 = 0, dx = 0, dy = 0;
      const wert = () => (dy < -90 && Math.abs(dy) > Math.abs(dx) ? "unbedingt" : dx > 90 ? "ja" : dx < -90 ? "nein" : null);
      const male = () => {
        karte.style.transform = `translate(${dx}px, ${Math.min(dy, 0)}px) rotate(${dx / 18}deg)`;
        const w = wert();
        for (const [n, m] of Object.entries(marke)) m.style.opacity = n === w ? 1 : 0;
      };
      karte.addEventListener("pointerdown", (e) => { if (e.target.closest("button")) return; x0 = e.clientX; y0 = e.clientY; karte.setPointerCapture(e.pointerId); karte.classList.add("zieht"); });
      karte.addEventListener("pointermove", (e) => { if (x0 === null) return; dx = e.clientX - x0; dy = e.clientY - y0; male(); });
      const los = () => {
        if (x0 === null) return; x0 = null; karte.classList.remove("zieht");
        const w = wert();
        if (w) stimme(w); else { dx = dy = 0; male(); }
      };
      karte.addEventListener("pointerup", los); karte.addEventListener("pointercancel", los);
      const stimme = async (w) => {
        const weg = { ja: [700, 0], nein: [-700, 0], unbedingt: [0, -800] }[w];
        karte.classList.add("fliegt"); marke[w].style.opacity = 1;
        karte.style.transform = `translate(${weg[0]}px, ${weg[1]}px) rotate(${weg[0] / 30}deg)`;
        this._wischGesehen.add(k.vorschlag_id);
        try { await this._api("stimme", { vorschlag_id: k.vorschlag_id, wert: w }); if (w !== "nein") ja++; }
        catch (e) { this._meldung(String(e.message || e), true); }
        setTimeout(() => { i++; zeige(); }, 260);
      };
      knoepfe.replaceChildren(
        this._knopf("👎", () => stimme("nein"), "wknopf nein"),
        this._knopf("⭐", () => stimme("unbedingt"), "wknopf top"),
        this._knopf("👍", () => stimme("ja"), "wknopf ja"),
        this._knopf(T("Later"), () => { this._wischGesehen.add(k.vorschlag_id); i++; zeige(); }, "link"));
      this._wischTaste = (e) => { if (!karte.isConnected) return; if (e.key === "ArrowRight") stimme("ja"); if (e.key === "ArrowLeft") stimme("nein"); if (e.key === "ArrowUp") stimme("unbedingt"); };
    };
    if (!this._wischTasteDa) { this._wischTasteDa = true; document.addEventListener("keydown", (e) => this._wischTaste && this._wischTaste(e)); }
    zeige();
  }
  // Rezept kurz über den Karten ansehen (Wisch-Fenster bleibt darunter erhalten)
  async _rezeptKurz(id) {
    const r = await this._api(`rezept/${id}`);
    const h = this._el("div", "hg oben"); const f = this._el("div", "fenster");
    const k = this._el("div", "fkopf"); k.append(this._el("b", null, r.titel), this._knopf("✕", () => h.remove(), "zu"));
    const inhalt = this._el("div", "finhalt"); f.append(k, inhalt); h.append(f);
    h.addEventListener("click", (e) => { if (e.target === h) h.remove(); });
    this.shadowRoot.querySelector(".ebene").append(h);
    this._rezeptAnsicht(inhalt, r);
  }

  async _meineVorlieben(neu) {
    if (!this._c.direkt) { this._vl = []; return []; }                // nur in der Seitenleiste – dort ist sicher, wer man ist
    if (!this._vl || neu) { try { this._vl = (await this._api("vorlieben")).eigene; } catch (e) { this._vl = []; } }
    return this._vl;
  }
  _meinTreffer(zutat) {
    const norm = (t) => (t || "").toLowerCase().replace(/ä/g, "a").replace(/ö/g, "o").replace(/ü/g, "u").replace(/ß/g, "ss").replace(/[^a-z0-9 ]/g, "");
    const z = norm(zutat);
    let art = null;
    for (const v of this._vl || []) {
      const n = norm(v.wert), stamm = n.length > 4 ? n.slice(0, Math.max(4, n.length - 2)) : n;
      if (stamm && z.includes(stamm)) { if (v.art === "allergie") return "allergie"; art = "mag_nicht"; }
    }
    return art;
  }
  // Rezept drucken bzw. als PDF sichern: sauberes Blatt (A4) mit Bild, Zutaten in der gewählten Portion, Schritten
  _drucken(r) {
    const f = this._faktor(r), port = Math.round((r.portionen || 4) * f);
    const esc = (t) => String(t || "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
    const basis = this._c.direkt || (location.protocol === "http:" ? this._c.basis : "");
    const bild = r.bild && basis ? `<img class="foto" src="${basis}/bild/${r.id}.jpg?v=${r.bild}">` : "";
    const html = T`<!doctype html><html lang="en"><head><meta charset="utf-8"><title>${esc(r.titel)}</title><style>
      @page { size: A4; margin: 16mm 15mm; }
      :root { color-scheme: light; } html, body { background:#fff; }
      body { font: 11pt/1.45 -apple-system, "Segoe UI", Roboto, Arial, sans-serif; color:#111; margin:0; }
      h1 { font-size: 20pt; margin: 0 0 4pt; } .meta { color:#555; font-size: 9.5pt; margin-bottom: 10pt; }
      .foto { width: 100%; max-height: 70mm; object-fit: cover; border-radius: 6pt; margin: 4pt 0 10pt; }
      .spalten { display: grid; grid-template-columns: 34% 1fr; gap: 14pt; }
      h2 { font-size: 12pt; margin: 0 0 6pt; border-bottom: 1px solid #ccc; padding-bottom: 3pt; }
      ul { padding-left: 14pt; margin: 0; } li { margin: 0 0 3pt; break-inside: avoid; }
      li.g { list-style: none; margin: 7pt 0 2pt -14pt; font-weight: 700; break-after: avoid; } li.g:first-child { margin-top: 0; }
      ol { padding-left: 16pt; margin: 0; } ol li { margin-bottom: 6pt; }
      .fuss { margin-top: 14pt; font-size: 8.5pt; color:#777; }
      @media screen { body { max-width: 190mm; margin: 12mm auto; } }
    </style></head><body>
      <h1>${esc(r.titel)}</h1>
      <div class="meta">${[port ? port + T(" servings") : "", r.minuten ? r.minuten + T(" min") : ""].filter(Boolean).join(" · ")}</div>
      ${bild}
      <div class="spalten"><div><h2>Ingredients</h2><ul>${r.zutaten.map((z) => this._ueber(z) ? `<li class="g">${esc(this._ueber(z))}</li>` : `<li>${esc(this._skaliere(z, f))}</li>`).join("")}</ul></div>
      <div><h2>Method</h2><ol>${r.schritte.map((x) => `<li>${esc(x)}</li>`).join("")}</ol></div></div>
      <div class="fuss">${r.quelle ? T("Source: ") + esc(r.quelle) + " · " : ""}Fooodie</div>
    </body></html>`;
    const fr = document.createElement("iframe");
    fr.style.cssText = "position:fixed;right:0;bottom:0;width:0;height:0;border:0;";
    document.body.append(fr);
    const doc = fr.contentDocument; doc.open(); doc.write(html); doc.close();
    const los = () => { try { fr.contentWindow.focus(); fr.contentWindow.print(); } catch (e) { this._meldung(T("Printing failed: ") + e.message, true); } setTimeout(() => fr.remove(), 60000); };
    const img = doc.querySelector("img");
    if (img && !img.complete) { img.onload = los; img.onerror = los; } else setTimeout(los, 100);
  }

  async _f_rezept({ id }) {
    // (Bearbeiten zeichnet die Ansicht im selben Fenster neu)
    this._fokus({ rezept_id: id });
    const r = await this._api(`rezept/${id}`);
    const f = this._fenster(r.titel);
    this._rezeptAnsicht(f, r);
  }

  async _f_durchsehen() {
    const f = this._fenster(T("To review"));
    const rz = (await this._api("rezepte?status=vorschau,ohne_quelle,import_fehler")).rezepte;
    f.append(this._el("div", "klein", T("Freshly imported (preview), without source, or re-import failed. Tap to view.")));
    const liste = this._el("div", "liste");
    for (const r of rz) {
      const z = this._el("button", "zeile");
      const tx = this._el("div", "text"); tx.append(this._el("div", "vname", r.titel), this._el("div", "meta", r.hinweis || ({ vorschau: T("Preview") })[r.status] || ""));
      z.append(this._bildKasten(r, "mini"), tx);
      z.addEventListener("click", async () => { const v = await this._tu(() => this._api(`rezept/${r.id}`), false); if (!v) return; const ff = this._fenster(v.titel); this._vorschau(ff, v); });
      liste.append(z);
    }
    if (!rz.length) liste.append(this._el("div", "klein", T("All reviewed.")));
    f.append(liste);
  }

  // Einkaufsliste in zwei Schritten: 1. Gerichte wählen, 2. „Weiter“ rechnet (mit Balken) und zeigt die Zutaten zum Abhaken
  async _f_einkauf(o = {}) {
    const f = this._fenster(T("Shopping list"));
    const z0 = { start: this._start || undefined, tage: this._tage() };
    const st = this._einkaufStand = o.zurueck && this._einkaufStand ? this._einkaufStand : { tageAus: new Set(), zutatAus: new Set() };
    f.append(this._el("div", "klein", T("Step 1 of 2: Which dishes should go on the shopping list? Deselected ones come back next time.")));
    const liste = this._el("div", "einkaufwahl"); f.append(liste);
    liste.append(this._el("div", "klein", T("Loading dishes …")));
    const antw = await this._api("einkauf", { vorhanden: [], ...z0, nur_tage: true });
    const k = antw.tage, schon = antw.schon || [];
    if (!st.nochmal) st.nochmal = new Set();           // schon übernommene Tage, die trotzdem noch einmal drauf sollen
    const gewaehlt = () => [...k.map((t) => t.datum).filter((d) => !st.tageAus.has(d)), ...schon.map((t) => t.datum).filter((d) => st.nochmal.has(d))];
    const weiter = this._knopf(T("Next →"), () => this._zeige("einkauf2", { tage_wahl: gewaehlt() }), "knopf breit blau");
    const zeile = (t, an, setzen) => {
      const z = this._el("label", "wahlzeile");
      const cb = this._el("input"); cb.type = "checkbox"; cb.checked = an;
      cb.addEventListener("change", () => { setzen(cb.checked); zeichne(); });
      const [name, dat] = this._tagName(t.datum);
      z.append(cb, this._el("span", "wahltext", t.titel), this._el("span", "klein", `${name}, ${dat}`));
      return z;
    };
    const zeichne = () => {
      liste.replaceChildren(this._el("h4", null, T("Dishes")));
      if (!k.length) { liste.append(this._el("div", "klein", schon.length ? T("No new dishes.") : T("No dishes in this period."))); }
      else {
        const alle = this._knopf(st.tageAus.size ? T("Select all") : T("None"), () => {
          if (st.tageAus.size) st.tageAus.clear(); else k.forEach((t) => st.tageAus.add(t.datum));
          zeichne();
        }, "link");
        liste.append(alle);
        for (const t of k) liste.append(zeile(t, !st.tageAus.has(t.datum), (an) => { if (an) st.tageAus.delete(t.datum); else st.tageAus.add(t.datum); }));
      }
      if (schon.length) {
        liste.append(this._el("h4", null, T("Already put on the list once")));
        liste.append(this._el("div", "klein", T("List cleared or something missing? Tick it – then the dish goes on again.")));
        const alleS = this._knopf(schon.every((t) => st.nochmal.has(t.datum)) ? T("None") : T("Select all"), () => {
          if (schon.every((t) => st.nochmal.has(t.datum))) st.nochmal.clear(); else schon.forEach((t) => st.nochmal.add(t.datum));
          zeichne();
        }, "link");
        liste.append(alleS);
        for (const t of schon) liste.append(zeile(t, st.nochmal.has(t.datum), (an) => { if (an) st.nochmal.add(t.datum); else st.nochmal.delete(t.datum); }));
      }
      const n = gewaehlt().length;
      weiter.textContent = n ? T`Next → (${n} ${n === 1 ? T("dish") : T("dishes")})` : this._vorratAn() ? T("Next → (pantry/minimum stock only)") : T("Choose a dish first");
      weiter.disabled = !n && !this._vorratAn();
    };
    zeichne();
    f.append(weiter);
  }

  async _f_einkauf2({ tage_wahl }) {
    const f = this._fenster(T("Shopping list"));
    const st = this._einkaufStand || { tageAus: new Set(), zutatAus: new Set() };
    const z0 = { start: this._start || undefined, tage: this._tage() };
    f.append(this._el("div", "klein", T("Step 2 of 2: Ingredients – added up and sorted by supermarket section. Untick = not this time. What's already on the list stays.")));
    const oben = this._el("div", "reihe");
    oben.append(this._knopf(T("← Dishes"), () => this._zeige("einkauf", { zurueck: true }), "knopf"));
    f.append(oben);
    const vor = this._el("div", "einkaufwahl"); f.append(vor);
    const unten = this._el("div", "einkaufunten"); f.append(unten);
    const balken = this._balken(); unten.append(balken.el);
    balken.setze(2, T("Starting …"));
    let v = null;
    try {
      const { job } = await this._api("einkauf/vorschau", { ...z0, tage_wahl });
      for (;;) {
        const j = await this._api(`einkauf/vorschau/${job}`);
        balken.setze(j.fortschritt, j.schritt, !!j.fehler);
        if (j.fertig) { if (j.fehler) throw new Error(j.fehler); v = j.ergebnis; break; }
        if (!f.isConnected) return;
        await new Promise((r) => setTimeout(r, 700));
      }
    } catch (e) { balken.setze(100, T("Error: ") + (e.message || e), true); return; }
    if (!f.isConnected) return;
    unten.replaceChildren();
    if (!v.liste.length) vor.append(this._el("div", "klein", T("Nothing new for the shopping list.")));
    for (const g of v.abteilungen) {
      vor.append(this._el("div", "abteilung", g.name));
      for (const e of g.posten) {
        const zeile = this._el("label", "wahlzeile");
        const cb = this._el("input"); cb.type = "checkbox"; cb.checked = !st.zutatAus.has(e.name); cb.value = e.name;
        cb.addEventListener("change", () => { if (cb.checked) st.zutatAus.delete(e.name); else st.zutatAus.add(e.name); });
        const tx = this._el("span", "wahltext", e.text);
        const kurz = (t) => t.split(/ – | - | \/ |: /)[0];          // „Kassler mit Sauerkraut – nach Hausfrauenart“ -> vorderer Teil
        if ((e.rezepte || []).length) tx.append(this._el("span", "wahlfuer", T("for ") + e.rezepte.map(kurz).join(" · ")));
        zeile.append(cb, tx);
        if (this._darf) zeile.append(this._knopf(T("always at home"), async () => { if (await this._tu(() => this._api("vorrat", { name: e.name, ist_vorrat: true }), false)) { zeile.remove(); vorratZeigen(); } }, "link"));
        vor.append(zeile);
      }
    }
    if (v.weggelassen.length) vor.append(this._el("div", "klein", T("Always at home, not on the list: ") + v.weggelassen.join(", ")));
    const z = this._el("div", "reihe");
    const los = this._knopf(T("🛒 Put ticked items on the shopping list"), async () => {
      const auswahl = [...vor.querySelectorAll("input[type=checkbox]")].filter((c) => c.checked).map((c) => c.value);
      const r = await this._tu(() => this._api("einkauf/fuellen", { ...z0, auswahl, tage_wahl }), false);
      if (r) { this._einkaufStand = null; this._zu(); this._meldung(T`Shopping list: ${r.eintraege} items` + (r.tage.length ? T` (new: ${r.tage.map((t) => t.titel).join(", ")})` : "")); }
    }, "knopf blau");
    los.disabled = !v.liste.length;
    z.append(los, this._knopf(T("🖨 Print"), async () => { if (await this._tu(() => this._api("drucken", {}), false)) this._meldung(T("Printing …")); }));
    unten.append(z);
    const chips = this._el("div", "chips");
    const vorratZeigen = async () => {
      const vr = (await this._api("vorrat")).vorrat;
      chips.replaceChildren();
      if (!vr.length) chips.append(this._el("span", "klein", T("Nothing marked as “always at home” yet.")));
      for (const x of vr) {
        const c = this._el("button", "chip" + (x.alle ? " an" : ""), x.anzeige + (x.alle ? T(" – goes on the list") : T(" · run out?")));
        c.addEventListener("click", async () => { if (!x.alle && await this._tu(() => this._api("vorrat", { name: x.name, alle: true }), false)) { x.alle = true; c.className = "chip an"; c.textContent = x.anzeige + T(" – goes on the list"); } });
        const weg = this._knopf("×", async () => { if (await this._tu(() => this._api("vorrat", { name: x.name, ist_vorrat: false }), false)) vorratZeigen(); }, "chip");
        weg.title = T("no longer “always at home”");
        chips.append(c, weg);
      }
    };
    f.append(this._el("h4", null, T("Always at home – tap “run out”")), chips, unten);     // Knöpfe bleiben unten sichtbar
    await vorratZeigen();
  }
}
AppleEssenCard.prototype._f_verwaltung = async function () {
  const f = this._fenster(T("Help"));
  const teil = (titel, text) => f.append(this._el("h4", null, titel), this._el("div", "klein", text));
  teil(T("Plan"), T("“AI plan” fills free days (no meat or the same side dish twice in a row). Tap a day to suggest something yourself ")
    + T("– with “AI: suggest a dish” the AI looks for something for exactly that day. With “Send for vote” everyone gets a phone notification and votes by swiping (right 👍, left 👎, up ⭐). On a PC you move a dish by dragging it to another day, otherwise use “📅 Move to another day” inside the day."));
  teil(T("Import recipes"), T("Via “Recipe” (＋): link (expand ▾ for several, one per line), recipe text/bookmarklet, photo/PDF – or “✍️ Write it yourself”. ")
    + T("With “–” at the top of the window the import keeps running in the background. For sites that block imports there is a bookmarklet under ⚙ Settings → Import."));
  teil(T("Cooking"), T("In a recipe, “👩‍🍳 Cooking mode”: step by step with the ingredients of each step; adjust servings with − / +. Notes stay with the recipe, ✏️ Edit corrects it."));
  teil(T("Shopping list"), T("Filled via “Shopping” (you choose what goes on it). Items you add yourself are sorted into sections after a minute."));
  teil(T("Settings"), T("Who may vote (waehler), who may only view (nur_lesen; with “nur_eingetragene” everyone else sees nothing), admins, planning period, AI and TV are set in HA under Settings → Apps → Fooodie → Configuration."));
  if (this._c.direkt && this._darf) f.append(this._knopf(T("🥜 My allergies & preferences"), () => this._zeige("vorlieben"), "knopf breit"));
  if (false) {
    f.append(this._knopf(T("🔁 Find duplicate recipes"), () => this._zeige("doppelte"), "knopf breit"));
    f.append(this._knopf(T("🔑 Manage API keys"), () => this._zeige("schluessel"), "knopf breit"));
    // Speicher: wie voll ist die VM, liegen Bilder schon auf dem NAS, wann war die letzte Sicherung
    const sp = this._el("div", "klein"); f.append(this._el("h4", null, T("Storage")), sp);
    this._api("speicher").then((x) => {
      const nas = x.nas ? T`Offload storage: ${x.nas_ordner}` + ` (${({ nie: T("never use"), wenn_voll: T`when less than ${x.ab_mb} MB is free`, immer: T("Always") })[x.modus] || x.modus}${x.nas_aktiv ? T(", currently active") : ""})`
        : T("Offload storage: not set up");
      sp.textContent = T`Free on the VM: ${(x.frei_mb / 1024).toFixed(1)} GB · database ${x.db_mb} MB · images on the VM ${x.bilder_vm_mb} MB`
        + (x.bilder_nas_mb ? T`, offloaded ${x.bilder_nas_mb} MB` : "") + ` · ${nas}` + (x.letzte_sicherung ? ` · letzte Sicherung: ${x.letzte_sicherung}` : "");
    }).catch(() => { sp.textContent = T("Storage status not available."); });
  }
};
// Eigene Allergien/Unverträglichkeiten und „mag ich nicht“ – verschlüsselt gespeichert, nur für einen selbst sichtbar
AppleEssenCard.prototype._f_vorlieben = async function () {
  const f = this._fenster(T("My allergies & preferences"));
  f.append(this._el("div", "klein", T("Only you see this list. It is stored encrypted. The AI plan never picks anything with your ")
    + T("allergies and less often what you don't like; the others only see “not suitable for everyone” – without names. It is highlighted for you in recipes.")));
  const liste = this._el("div", "liste"); f.append(liste);
  const zeigen = (eigene) => {
    liste.replaceChildren();
    for (const [art, titel] of [["allergie", T("⚠ Allergies & intolerances")], ["mag_nicht", T("👎 I don't like")]]) {
      liste.append(this._el("h4", null, titel));
      const da = eigene.filter((e) => e.art === art);
      for (const e of da) {
        const z = this._el("div", "zeile");
        z.append(this._el("div", "vname", e.wert), this._knopf(T("Remove"), async () => {
          const r = await this._tu(() => this._api("vorlieben/weg", { id: e.id }), false); if (r) { this._vl = r.eigene; zeigen(r.eigene); }
        }, "knopf klein"));
        liste.append(z);
      }
      if (!da.length) liste.append(this._el("div", "klein", T("– nothing entered –")));
    }
  };
  zeigen(await this._meineVorlieben(true));
  const neu = this._el("div", "reihe");
  const wert = this._el("input", "eingabe"); wert.placeholder = T("e.g. nuts, celery, coriander");
  let art = "allergie";
  const wahl = this._segment([["allergie", T("Allergy")], ["mag_nicht", T("I don't like")]], art, (w) => { art = w; });
  const dazu = this._knopf(T("Add"), async () => {
    const r = await this._tu(() => this._api("vorlieben", { art, wert: wert.value.trim() }), false);
    if (r) { wert.value = ""; this._vl = r.eigene; zeigen(r.eigene); this._zeit = 0; this._datenStand = null; this._laden(); }
  }, "knopf blau");
  wert.addEventListener("keydown", (e) => { if (e.key === "Enter") dazu.click(); });
  neu.append(wert, wahl, dazu);
  f.append(this._el("h4", null, T("New")), neu, this._el("div", "klein", T("Tip: enter general terms and specifics, e.g. “nuts” and “almonds”, or “milk”, “cream”, “cheese” for lactose.")));
};

// Doppelte Rezepte (Admins): Paare ansehen und zusammenführen – Plan, Notizen, Sterne ziehen mit
AppleEssenCard.prototype._f_doppelte = async function () {
  const f = this._fenster(T("Duplicate recipes"));
  const liste = this._el("div", "liste"); f.append(liste);
  const zeigen = (paare) => {
    liste.replaceChildren();
    if (!paare.length) { liste.append(this._el("div", "klein", T("No duplicate recipes found. 👍"))); return; }
    for (const p of paare) {
      const box = this._el("div", "doppelt");
      box.append(this._el("div", "klein", p.grund));
      for (const [behalten, weg] of [[p.a, p.b], [p.b, p.a]]) {
        const z = this._el("div", "zeile");
        const tx = this._el("div", "text"); tx.append(this._el("div", "vname", behalten.titel), this._el("div", "meta", behalten.quelle || T("no source")));
        z.append(this._bildKasten(behalten, "mini"), tx, this._knopf(T("Keep"), async () => {
          if (!confirm(T`Keep “${behalten.titel}” and merge “${weg.titel}” into it? Plan, notes and stars move along.`)) return;
          const r = await this._tu(() => this._api("doppelte/zusammen", { behalten: behalten.id, weg: weg.id }));
          if (r) { this._rz = null; this._meldung(T("Merged")); zeigen(r.doppelte); }
        }, "knopf klein"));
        box.append(z);
      }
      liste.append(box);
    }
  };
  liste.append(this._el("div", "klein", T("Searching …")));
  zeigen((await this._api("doppelte")).doppelte);
};

// Einstellungen (nur Admins, nur in der Seitenleiste): alles aus der App-Konfiguration, nach Gruppen
// ---------- Settings: one field (shared by the settings window and the first-start setup)
AppleEssenCard.prototype._einstFeld = function (fd, w, werte, merk) {
  const TAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"];
  const NAMEN = { auto: T("Auto (HA language)"), en: "English", de: "Deutsch", es: "Español", fr: "Français", nl: "Nederlands", it: "Italiano", mehrheit: T("Majority"), alle: T("All"), kein: T("None"), nie: T("Never"), wenn_voll: T("When full"), immer: T("Always"),
    nur_mit_schluessel: T("Only with API key"), alle_: T("All"), einfach: T("Easy"), mittel: T("Medium"), egal: T("Any"), guenstig: T("Cheap"),
    home_assistant: "Home Assistant", pollinations: T("Free (Pollinations)"), aus: T("Off"), an: T("On"), anbieter: T("AI provider"), eigener: T("Own server"),
    a1111: "Automatic1111 / Forge", fooocus: "Fooocus-API", openai: T("OpenAI-compatible"),
    Mo: T("Mon"), Di: T("Tue"), Mi: T("Wed"), Do: T("Thu"), Fr: T("Fri"), Sa: T("Sat"), So: T("Sun") };
  const z = this._el("label", "einstzeile"); z.append(this._el("span", "einsttext", fd.text));
  let el;
  const auswahlFeld = (paare, leer) => {
    const sel = this._el("select", "eingabe auswahlfeld");
    const liste = [["", leer], ...paare];
    if (w && !liste.some(([v]) => v === w)) liste.push([w, w]);
    for (const [v, n] of liste) { const o = this._el("option", null, n); o.value = v; sel.append(o); }
    sel.value = w || "";
    sel.addEventListener("change", () => merk(fd.schluessel, sel.value, true));
    return sel;
  };
  if (fd.typ === "geheim") {
    el = Object.assign(this._el("input", "eingabe"), { type: "password", autocomplete: "off",
      placeholder: fd.gesetzt ? T("•••••• stored – type to replace") : T("not set") });
    el.addEventListener("change", () => { if (el.value.trim()) merk(fd.schluessel, el.value.trim(), true); });
  } else if (fd.typ === "ha_ki") {
    // AIs already set up in Home Assistant (Google, OpenAI, Anthropic, Ollama … integrations): Fooodie never sees their keys
    const gefunden = fd.auswahl || [];
    el = this._el("div", "hakibox");
    el.append(auswahlFeld(gefunden, gefunden.length ? T("– not used –") : T("– no AI set up in Home Assistant –")));
    if (gefunden.length && !w) el.append(this._el("div", "klein hakihinweis", T`Found in Home Assistant: ${gefunden.map((x) => x[1]).join(", ")} – pick one to use it.`));
  } else if (fd.typ === "anbieter") {
    el = this._anbieterListe(fd, w || [], merk);
    z.classList.add("breit");
  } else if (fd.typ === "todo") {
    el = auswahlFeld(fd.auswahl || [], (fd.auswahl || []).length ? T("– no shopping list –") : T("– no to-do list in Home Assistant yet –"));
  } else if (fd.typ === "speicherort") {
    el = auswahlFeld(fd.auswahl || [], (fd.auswahl || []).length ? T("– keep everything here –") : T("– no network storage in Home Assistant yet –"));
  } else if (fd.typ === "modell") {
    if ((fd.auswahl || []).length) el = auswahlFeld(fd.auswahl, T("– choose –"));
    else {
      el = Object.assign(this._el("input", "eingabe"), { value: w || "", placeholder: T("e.g. gemma3:4b (list appears once Ollama is reachable)") });
      el.addEventListener("input", () => merk(fd.schluessel, el.value.trim()));
    }
  } else if (fd.typ === "handys") {
    const zuordnung = new Map((w || []).map((x) => { const [n, d] = String(x).split("="); return [(d || "").trim(), (n || "").trim()]; }));
    const geraete = [...(fd.auswahl || [])];
    for (const d of zuordnung.keys()) if (d && !geraete.some(([g]) => g === d)) geraete.push([d, d]);
    const leute = (werte && werte.waehler) || [];
    el = this._el("div", "handyliste");
    const schreiben = () => merk(fd.schluessel, [...zuordnung].filter(([d, n]) => d && n).map(([d, n]) => `${n}=${d}`), true);
    if (!geraete.length) el.append(this._el("div", "klein", T("No phones found – install the Home Assistant companion app on the phones.")));
    for (const [dienst, name] of geraete) {
      const zeile = this._el("div", "handyzeile");
      const sel = this._el("select", "eingabe");
      for (const [v, n] of [["", T("– nobody –")], ...leute.map((x) => [x, x])]) { const o = this._el("option", null, n); o.value = v; sel.append(o); }
      sel.value = zuordnung.get(dienst) || "";
      sel.addEventListener("change", () => { zuordnung.set(dienst, sel.value); schreiben(); });
      zeile.append(this._el("span", null, "📱 " + name), sel);
      el.append(zeile);
    }
    z.classList.add("breit");
  } else if (fd.typ === "bool") {
    el = this._el("input"); el.type = "checkbox"; el.checked = !!w; el.className = "schalter";
    el.addEventListener("change", () => merk(fd.schluessel, el.checked, true));
  } else if (fd.typ === "zahl") {
    el = Object.assign(this._el("input", "eingabe zahl"), { type: "number", value: w });
    if (fd.grenzen) { el.min = fd.grenzen[0]; el.max = fd.grenzen[1]; }
    el.addEventListener("input", () => { if (el.value !== "") merk(fd.schluessel, Number(el.value)); });
  } else if (fd.typ === "uhr") {
    el = Object.assign(this._el("input", "eingabe zahl"), { type: "time", value: w });
    el.addEventListener("change", () => merk(fd.schluessel, el.value, true));
  } else if (fd.typ === "wahl") {
    el = this._segment(fd.auswahl.map((a) => [a, fd.schluessel === "heimnetz_schreiben" && a === "alle" ? T("All") : fd.schluessel === "ki_bilder" && a === "auto" ? T("Automatic") : NAMEN[a] || a]), w,
      fd.schluessel === "language" ? async (v) => {        // applies at once, no reload needed
        window.FOOODIE_LANGUAGE = v === "auto" ? undefined : v;
        this._merk("sprache", null);
        await this._tu(() => this._api("einstellungen", { werte: { language: v } }), false);
        ESSEN_SPRACHE = essenSprache(this._h); this._rz = null; this._rcache = {}; this._zeit = 0;
        await this._laden(); this._render(); this._zeige("einstellungen", { kategorie: "Language" });
      } : (v) => merk(fd.schluessel, v, true));
  } else if (fd.typ === "tage") {
    el = this._el("div", "reihe"); const gewaehlt = new Set(w || []);
    for (const t of TAGE) {
      const b = this._knopf(T(({ Mo: "Mon", Di: "Tue", Mi: "Wed", Do: "Thu", Fr: "Fri", Sa: "Sat", So: "Sun" })[t]), () => { gewaehlt.has(t) ? gewaehlt.delete(t) : gewaehlt.add(t); b.classList.toggle("an"); merk(fd.schluessel, TAGE.filter((x) => gewaehlt.has(x)), true); }, "seg" + (gewaehlt.has(t) ? " an" : ""));
      b.type = "button"; el.append(b);
    }
  } else if (fd.typ === "personen") {
    // people from Home Assistant as chips (names not in HA stay and can be removed)
    const gew = new Set(w || []);
    const namen = [...new Set([...(fd.auswahl || []), ...(w || [])])];
    el = this._el("div", "personwahl");
    for (const n of namen) {
      const b = this._knopf((gew.has(n) ? "✓ " : "") + n, () => {
        gew.has(n) ? gew.delete(n) : gew.add(n);
        b.classList.toggle("an", gew.has(n)); b.textContent = (gew.has(n) ? "✓ " : "") + n;
        merk(fd.schluessel, namen.filter((x) => gew.has(x)), true);
      }, "seg" + (gew.has(n) ? " an" : ""));
      b.type = "button"; el.append(b);
    }
    if (!namen.length) el.append(this._el("span", "klein", T("No people found in Home Assistant.")));
  } else if (fd.typ === "liste") {
    el = this._el("textarea", "eingabe einstliste"); el.value = (w || []).join("\n"); el.rows = Math.max(2, (w || []).length + 1);
    el.placeholder = T("one line per entry");
    el.addEventListener("input", () => merk(fd.schluessel, el.value.split("\n").map((x) => x.trim()).filter(Boolean)));
  } else {
    el = Object.assign(this._el("input", "eingabe"), { value: w || "" });
    el.addEventListener("input", () => merk(fd.schluessel, el.value.trim()));
  }
  z.append(el);
  return z;
};

// Saves at once (text fields after a short pause) – no “Save” button to forget
AppleEssenCard.prototype._einstSpeicherer = function (werte, status) {
  const offen = {};
  let uhr = null;
  const senden = async () => {
    clearTimeout(uhr); uhr = null;
    const neu = { ...offen }; for (const k of Object.keys(offen)) delete offen[k];
    if (!Object.keys(neu).length) return;
    if (status) status.textContent = T("Saving …");
    const r = await this._tu(() => this._api("einstellungen", { werte: neu }), false);
    if (r) { Object.assign(werte, r.werte || {}); if (status) status.textContent = r.gespeichert ? T("✓ Saved – applies immediately") : T("✓ Applied (not saved permanently)"); }
    if (r && r.sprachassistent && r.sprachassistent.meldung) this._meldung(r.sprachassistent.meldung);
    else if (status) status.textContent = "";
  };
  const merk = (k, v, sofort) => { offen[k] = v; clearTimeout(uhr); uhr = setTimeout(senden, sofort ? 50 : 900); };
  merk.jetzt = senden;
  return merk;
};

AppleEssenCard.prototype._f_einstellungen = async function (o = {}) {
  const f = this._fenster(T("Settings"));
  f.classList.add("einstfenster"); (f.closest(".fenster") || f).classList.add("breitfenster");
  let e;
  try { e = await this._api("einstellungen"); } catch (x) { f.append(this._el("div", "nix", String(x.message || x))); return; }
  const ICON = { People: "👥", Planning: "🗓", Voting: "🗳", Reminders: "🔔", Shopping: "🛒", AI: "✨", Import: "📥", Language: "🌍", "Storage & security": "💾", Tools: "🧰" };
  const kats = [...(e.kategorien || []), ["Tools", T("Tools")]];
  const nav = this._el("div", "einstnav");
  const inhalt = this._el("div", "einstinhalt");
  const status = this._el("div", "klein einststatus");
  f.append(nav, inhalt);
  let merk = null;
  const zeigen = (k) => {
    if (merk) merk.jetzt();                         // still typing? save before switching
    this._einstKat = k;
    nav.querySelectorAll("button").forEach((b) => b.classList.toggle("an", b.dataset.k === k));
    inhalt.replaceChildren();
    status.textContent = "";
    merk = this._einstSpeicherer(e.werte, status);
    const felder = e.felder.filter((fd) => fd.kategorie === k);
    if (felder.length) {
      const box = this._el("div", "einstgruppe");
      for (const fd of felder) box.append(this._einstFeld(fd, e.werte[fd.schluessel], e.werte, merk));
      inhalt.append(box, status);
    }
    if (k === "People") inhalt.append(this._el("div", "klein editorhilfe", T("Names as shown in Home Assistant. Only Home Assistant administrators can open these settings.")));
    if (k === "Planning") { const b = this._el("div"); inhalt.append(b); this._aktivitaetenEinstellen(b); }
    if (k === "Reminders") {
      const vorschau = this._el("div", "klein");
      inhalt.append(this._knopf(T("View reminders"), async () => {
        const r = await this._tu(() => this._api("erinnerung/test", {}), false);
        if (!r) return;
        const offen = Object.entries(r.offen).map(([n, x]) => `${this._vor(n)}: ${x}`).join(", ") || T("nobody");
        const ein = r.einkauf.map((x) => `${x.titel}: ${x.art === "offen" ? T("open – ") + x.zutaten.join(", ") : T("not on the list")}`).join(" · ") || T("everything there");
        vorschau.textContent = T`Vote open: ${offen} · Thaw tomorrow: ${r.auftauen ? r.auftauen.titel + " (" + r.auftauen.zutaten.join(", ") + ")" : T("nothing")} · Shopping (checked: ${r.tage.join(", ")}): ${ein}`;
      }, "knopf"), vorschau);
    }
    if (k === "Import") { this._lesezeichenBox(inhalt, true); this._mealieBox(inhalt); }
    if (k === "AI") {
      const erg = this._el("div", "klein");
      inhalt.append(this._knopf(T("Test the AI"), async () => {
        await merk.jetzt(); erg.textContent = T("Asking the AI …");
        const r = await this._tu(() => this._api("ki/test", {}), false);
        erg.textContent = r && r.ok ? T`✓ The AI answers (${r.quelle}).` : T`✗ No answer: ${(r && r.fehler) || T("no AI set up")}`;
      }, "knopf"), erg);
    }
    if (k === "Language") this._spracheEinstellen(inhalt);
    if (k === "Storage & security") {
      const sp = this._el("div", "klein"); inhalt.append(this._el("h4", null, T("Storage")), sp);
      this._api("speicher").then((x) => {
        const nas = x.nas ? T`Offload storage: ${x.nas_ordner}` + ` (${({ nie: T("never use"), wenn_voll: T`when less than ${x.ab_mb} MB is free`, immer: T("Always") })[x.modus] || x.modus}${x.nas_aktiv ? T(", currently active") : ""})`
          : T("Offload storage: not set up");
        sp.textContent = T`Free on the VM: ${(x.frei_mb / 1024).toFixed(1)} GB · database ${x.db_mb} MB · images on the VM ${x.bilder_vm_mb} MB`
          + (x.bilder_nas_mb ? T`, offloaded ${x.bilder_nas_mb} MB` : "") + ` · ${nas}` + (x.letzte_sicherung ? T` · last backup: ${x.letzte_sicherung}` : "");
      }).catch(() => { sp.textContent = T("Storage status not available."); });
    }
    if (k === "Tools") {
      const wz = this._el("div", "reihe");
      wz.append(this._knopf(T("🏷 Manage filters"), () => this._zeige("filter"), "knopf"), this._knopf(T("🔁 Find duplicate recipes"), () => this._zeige("doppelte"), "knopf"),
        this._knopf(T("🔑 API keys"), () => this._zeige("schluessel"), "knopf"), this._knopf(T("🧭 Run the setup again"), () => this._zeige("einrichtung"), "knopf"));
      inhalt.append(wz);
    }
  };
  for (const [k, name] of kats) {
    const b = this._knopf(`${ICON[k] || ""} ${name}`, () => zeigen(k), "einstkat"); b.dataset.k = k; b.type = "button";
    nav.append(b);
  }
  zeigen(kats.some(([k]) => k === (o.kategorie || this._einstKat)) ? (o.kategorie || this._einstKat) : kats[0][0]);
};

// ---------- AI providers: list with kind, address, model, key; order = order asked
AppleEssenCard.prototype._anbieterListe = function (fd, start, merk) {
  const arten = fd.arten || {};
  const liste = start.map((a) => ({ ...a, schluessel: "" }));
  const box = this._el("div", "anbieterliste");
  // only complete providers are saved (no error messages while still typing); new ones get their id at once
  const fertig = (a) => { const x = arten[a.art] || []; return (!x[1] || /^https?:\/\//.test(a.url || "")) && (!x[2] || a.schluessel || a.gesetzt) && (a.art !== "kompatibel" || a.modell); };
  const senden = () => merk(fd.schluessel, liste.filter(fertig).map((a) => ({ id: a.id, art: a.art, url: a.url || "", modell: a.modell || "", schluessel: a.schluessel || "" })));
  const zeichnen = () => {
    box.replaceChildren();
    liste.forEach((a, i) => {
      const [name, mitUrl, mitSchluessel, modellStd, urlStd] = arten[a.art] || [a.art, false, false, "", ""];
      const k = this._el("div", "anbieter");
      const kopf = this._el("div", "anbieterkopf");
      const art = this._el("select", "eingabe");
      for (const [w, x] of Object.entries(arten)) { const o = this._el("option", null, T(x[0])); o.value = w; art.append(o); }
      art.value = a.art;
      art.addEventListener("change", () => { a.art = art.value; a.modell = ""; a.url = ""; senden(); zeichnen(); });
      const hoch = this._knopf("↑", () => { [liste[i - 1], liste[i]] = [liste[i], liste[i - 1]]; senden(); zeichnen(); }, "knopf klein"); hoch.disabled = i === 0; hoch.title = T("Ask earlier");
      const runter = this._knopf("↓", () => { [liste[i + 1], liste[i]] = [liste[i], liste[i + 1]]; senden(); zeichnen(); }, "knopf klein"); runter.disabled = i === liste.length - 1; runter.title = T("Ask later");
      const weg = this._knopf("✕", () => { liste.splice(i, 1); senden(); zeichnen(); }, "knopf klein"); weg.title = T("Remove provider");
      for (const b of [hoch, runter, weg]) b.type = "button";
      kopf.append(this._el("span", "anbieternr", String(i + 1)), art, hoch, runter, weg);
      k.append(kopf);
      const felder = this._el("div", "anbieterfelder");
      if (mitUrl) {
        const u = Object.assign(this._el("input", "eingabe"), { value: a.url || "", placeholder: T("Address, e.g. ") + urlStd });
        u.addEventListener("change", () => { a.url = u.value.trim(); senden(); if (a.art === "ollama") modelleLaden(); });
        felder.append(u);
      }
      const m = Object.assign(this._el("input", "eingabe"), { value: a.modell || "", placeholder: modellStd ? T("Model, e.g. ") + modellStd : T("Model name") });
      m.setAttribute("list", "fooodie-modelle-" + i);
      const dl = this._el("datalist"); dl.id = "fooodie-modelle-" + i;
      m.addEventListener("change", () => { a.modell = m.value.trim(); senden(); });
      felder.append(m, dl);
      const modelleLaden = async () => {
        if (a.art !== "ollama" || !/^https?:\/\//.test(a.url || "")) return;
        try { const r = await this._api(`ki/modelle?url=${encodeURIComponent(a.url)}`); dl.replaceChildren(...(r.modelle || []).map((x) => Object.assign(this._el("option"), { value: x }))); } catch (e) { /* not reachable */ }
      };
      modelleLaden();
      if (mitSchluessel || a.art === "kompatibel") {
        const s2 = Object.assign(this._el("input", "eingabe"), { type: "password", autocomplete: "off",
          placeholder: a.gesetzt ? T("•••••• stored – type to replace") : (mitSchluessel ? T("API key") : T("API key (if needed)")) });
        s2.addEventListener("change", () => { a.schluessel = s2.value.trim(); if (a.schluessel) a.gesetzt = true; senden(); a.schluessel = ""; });
        felder.append(s2);
      }
      k.append(felder);
      box.append(k);
    });
    if (!liste.length) box.append(this._el("div", "klein", T("No own providers – Fooodie uses the AI from Home Assistant above.")));
    const plus = this._knopf(T("＋ Add provider"), () => { liste.push({ id: "a" + Date.now().toString(36), art: "ollama", url: "", modell: "" }); zeichnen(); }, "knopf klein anbieterplus");
    plus.type = "button";
    box.append(plus);
  };
  zeichnen();
  return box;
};

// ---------- Bookmarklet: for sites that block imports (setup and Settings → Import)
AppleEssenCard.prototype._lesezeichenBox = function (f, mitTitel) {
  if (mitTitel) f.append(this._el("h4", null, T("Bookmarklet “To Fooodie”")));
  f.append(this._el("div", "klein", T("Use it to get recipes from sites that block automatic downloads: open the recipe in your browser as usual, tap the bookmark – it copies the recipe data (with picture and source) – and paste it here under “＋ Recipe → Paste recipe text”. Works on any recipe page.")));
  const a = this._el("a", "knopf blau lzlink", T("🔖 To Fooodie"));
  a.href = ESSEN_LESEZEICHEN; a.title = T("Drag into the bookmarks bar");
  a.addEventListener("click", (x) => { x.preventDefault(); this._meldung(T("Don't tap here – drag it into the bookmarks or copy the code (see below).")); });
  const code = this._el("textarea", "eingabe lzcode"); code.value = ESSEN_LESEZEICHEN; code.rows = 3; code.readOnly = true; code.hidden = true;
  const z = this._el("div", "reihe"); z.append(a, this._knopf(T("Copy code"), () => {
    const t = this._el("textarea"); t.value = ESSEN_LESEZEICHEN; this.shadowRoot.append(t); t.select();
    let ok = false; try { ok = document.execCommand("copy"); } catch (x) { ok = false; }
    t.remove();
    if (ok) this._meldung(T("Code copied")); else { code.hidden = false; code.select(); }
  }));
  f.append(z, code);
  const auf = this._el("details", "lzhilfe");
  auf.append(this._el("summary", null, T("How do I set it up?")));
  auf.append(this._el("b", null, T("On a PC (Chrome, Edge, Firefox)")));
  const ol1 = this._el("ol");
  for (const t of [T("Show the bookmarks bar (Ctrl+Shift+B)."), T("Drag the blue “🔖 To Fooodie” button into the bar with the mouse."), T("On a recipe page, click the bookmark – done, the recipe is copied.")]) ol1.append(this._el("li", null, t));
  auf.append(ol1, this._el("b", null, T("On the phone (Chrome on Android, Safari on iPhone)")));
  const ol2 = this._el("ol");
  for (const t of [T("Tap “Copy code”."), T("Bookmark any page (☆ or Share → Bookmark) and name it “To Fooodie”."),
    T("Edit the bookmark and paste the copied code as its address (delete the old address first)."),
    T("On the recipe page, type “To Fooodie” into the address bar and tap the suggestion with the 🔖 star (Android). On iPhone: open bookmarks and tap it.")]) ol2.append(this._el("li", null, t));
  auf.append(ol2, this._el("div", "klein", T("The bookmarklet only reads what the page already shows in your browser and sends nothing anywhere – it just puts the data on the clipboard.")));
  f.append(auf);
};

// ---------- Switch from Mealie (setup and Settings → Import)
AppleEssenCard.prototype._mealieBox = function (f) {
  f.append(this._el("h4", null, T("Switch from Mealie")));
  const mz = this._el("div", "mealie");
  const mtext = this._el("div", "klein", T("Copies all recipes from Mealie (ingredients, steps, servings, picture, source). Running it again skips what is already here; Mealie itself stays unchanged."));
  const murl = Object.assign(this._el("input", "eingabe"), { placeholder: T("Mealie address, e.g. http://192.168.1.10:9000"), autocomplete: "off" });
  const mtoken = Object.assign(this._el("input", "eingabe"), { type: "password", placeholder: T("API token from Mealie (profile → API tokens)"), autocomplete: "off" });
  const mstand = this._el("div", "klein");
  const mknopf = this._knopf(T("Copy recipes from Mealie"), async () => {
    const r = await this._tu(() => this._api("mealie", { url: murl.value.trim(), token: mtoken.value.trim() }), false);
    mtoken.value = "";
    if (r) zeigeStand(r);
  }, "knopf blau");
  const zeigeStand = (s) => {
    mstand.textContent = s.gesamt ? T`${s.text} (${s.erledigt} of ${s.gesamt})` + ((s.fehler || []).length ? T` · ${s.fehler.length} errors` : "") : (s.text || "");
    mknopf.disabled = !!s.laeuft;
    if (s.laeuft) setTimeout(async () => { try { zeigeStand(await this._api("mealie")); } catch (x) { /* later */ } }, 2000);
    else if (s.fertig) { this._rz = null; this._zeit = 0; this._laden(); }
  };
  mz.append(mtext, murl, mtoken, mknopf, mstand);
  f.append(mz);
  this._api("mealie").then((s) => {
    if (s.ha_integration) { mtoken.style.display = "none"; murl.placeholder = T("Mealie address for pictures (optional) – the Mealie integration in HA is used"); }
    if (s.laeuft || s.fertig) zeigeStand(s);
  }).catch(() => { /* older app */ });
};

// ---------- Language: the AI translates Fooodie into the Home Assistant language; translations can be edited
AppleEssenCard.prototype._spracheEinstellen = async function (f) {
  f.append(this._el("h4", null, T("Translation")));
  const box = this._el("div", "sprachbox"); f.append(box);
  let s;
  try { s = await this._api("sprachen"); } catch (x) { box.append(this._el("div", "klein", String(x.message || x))); return; }
  const name = (c) => essenSprachName(c);
  const ha = String(s.ha || "").slice(0, 2).toLowerCase();
  box.append(this._el("div", "klein", T`Home Assistant language: ${ha ? name(ha) : "?"}. English, German, Spanish, French, Dutch and Italian are built in; the AI set up under “AI” can translate Fooodie into any other language – you can correct every text afterwards.`));
  const starten = async (code, knopf, zeile, neu = false) => {
    knopf.disabled = true;
    const r = await this._tu(() => this._api(`sprache/${code}/uebersetzen`, { texte: Object.keys(ESSEN_DE), neu }), false);
    if (!r) { knopf.disabled = false; return; }
    const pruefen = async () => {
      let st; try { st = await this._api(`sprache/${code}/stand`); } catch (x) { return; }
      zeile.textContent = T`${name(code)}: ${st.fertig} of ${st.gesamt} texts translated` + (st.laeuft ? " …" : "") + (st.fehler ? " · " + st.fehler : "");
      if (st.laeuft && this.shadowRoot.contains(zeile)) setTimeout(pruefen, 3000);
      else { knopf.disabled = false; delete (window.__essenUeb || {})[code]; await this._uebLaden(true); }
    };
    pruefen();
  };
  // eingebaute Sprachen sind fertig – nur ein Hinweis; Bearbeiten/Neu-Übersetzen gibt es zugeklappt unter „Advanced“
  const mit = s.mitgeliefert || [];
  const zeileBauen = (code, ziel) => {
    const zeile = this._el("div", "klein");
    const reihe = this._el("div", "reihe");
    const da = (s.vorhanden || []).includes(code);
    const los = this._knopf(da ? T("✨ Translate missing texts") : T`✨ Translate Fooodie into ${name(code)}`, () => starten(code, los, zeile), da ? "knopf" : "knopf blau");
    reihe.append(this._el("b", null, name(code)), los);
    if (da) reihe.append(this._knopf(T("✏️ Edit translation"), () => this._zeige("uebersetzung", { code }), "knopf"),
      this._knopf(T("🔄 Translate everything again"), () => {
        if (confirm(T("Translate all texts again with the AI? Texts you changed by hand stay as they are."))) starten(code, los, zeile, true);
      }, "knopf"));
    ziel.append(reihe, zeile);
    if (da) this._api(`sprache/${code}/stand`).then((st) => { zeile.textContent = T`${st.fertig} of ${st.gesamt} texts translated` + (st.laeuft ? " …" : "") + (st.hinweise ? " · " + T`Check: ${st.hinweise} hints` : ""); }).catch(() => {});
  };
  if (mit.length) box.append(this._el("div", "klein", T("✓ Built in, nothing to do:") + " " + ["en", "de", ...mit].map(name).join(", ")));
  const sprachen = [...new Set([...(s.vorhanden || []), ...(ha && !["en", "de"].includes(ha) ? [ha] : [])])].filter((c) => !mit.includes(c));
  for (const code of sprachen) zeileBauen(code, box);
  if (mit.length) {
    const mehr = this._el("details", "einstmehr");
    mehr.append(this._el("summary", "klein", T("Advanced: correct a built-in language")));
    for (const code of mit) zeileBauen(code, mehr);
    box.append(mehr);
  }
  // another language (e.g. for family members abroad)
  const andere = this._el("div", "reihe");
  const eing = Object.assign(this._el("input", "eingabe kurz"), { placeholder: T("Language code, e.g. fr"), maxLength: 3 });
  const z2 = this._el("div", "klein");
  const k2 = this._knopf(T("✨ Translate"), () => { const c = eing.value.trim().toLowerCase(); if (/^[a-z]{2,3}$/.test(c) && !["en", "de"].includes(c)) starten(c, k2, z2); else this._meldung(T("Please enter a two-letter language code, e.g. fr, es, it, nl."), true); }, "knopf");
  andere.append(eing, k2);
  box.append(this._el("div", "klein", T("Another language:")), andere, z2);
};

const UEB_GRUND = { leer: () => T("empty"), platzhalter: () => T("placeholders differ"), schrift: () => T("wrong script"),
  unuebersetzt: () => T("not translated"), anrede: () => T("formal address"), emoji: () => T("emoji missing"),
  umbrueche: () => T("line breaks differ"), laenge: () => T("much longer than the original") };
AppleEssenCard.prototype._f_uebersetzung = async function ({ code }) {
  const f = this._fenster(T("Edit translation"));
  (f.closest(".fenster") || f).classList.add("breitfenster");
  let d, hinweise = {};
  try {
    const [l, p] = await Promise.all([this._api(`sprache/${code}/liste`), this._api(`sprache/${code}/pruefung`)]);
    d = l; for (const h of p.hinweise || []) hinweise[h.en] = h;
  } catch (x) { f.append(this._el("div", "nix", String(x.message || x))); return; }
  f.append(this._el("div", "klein", d.name + ": " + T("change any text and save. Your changes stay even when the AI translates again. Keep placeholders in curly braces or with % unchanged.")));
  const such = Object.assign(this._el("input", "eingabe"), { placeholder: T("Search …") });
  const nurFehlend = this._el("label", "reihe"); const cb = this._el("input"); cb.type = "checkbox"; cb.className = "schalter";
  nurFehlend.append(cb, this._el("span", "klein", T("Only untranslated")));
  // Prüfung: Platzhalter, förmliche Anrede, nicht übersetzt, falsche Schrift, Emoji, Umbrüche, Länge
  const anzahl = Object.keys(hinweise).length;
  const pruefZeile = this._el("div", "reihe");
  pruefZeile.append(this._el("b", anzahl ? "klein rot" : "klein gruen", anzahl ? T`Check: ${anzahl} hints` : T("Check: everything fits")));
  const nurHinweis = this._el("label", "reihe"); const cb2 = this._el("input"); cb2.type = "checkbox"; cb2.className = "schalter";
  nurHinweis.append(cb2, this._el("span", "klein", T("Only with hints")));
  const neuBar = Object.values(hinweise).filter((h) => !h.hand && !h.mit).length;
  if (neuBar) pruefZeile.append(this._knopf(T`✨ Retranslate flagged texts (${neuBar})`, async () => {
    if (await this._tu(() => this._api(`sprache/${code}/uebersetzen`, { texte: Object.keys(ESSEN_DE), nur_hinweise: true }), false)) {
      this._zu(); this._meldung(T("Translation") + " …");
    }
  }, "knopf"));
  if (anzahl > neuBar) pruefZeile.append(this._el("div", "klein", T("Texts you changed by hand or that come with Fooodie are not translated again – correct them here.")));
  const liste = this._el("div", "uebliste");
  const geaendert = {};
  const speichern = this._knopf(T("Save"), async () => {
    const r = await this._tu(() => this._api(`sprache/${code}/aendern`, { aenderungen: geaendert }), false);
    if (r) { for (const k of Object.keys(geaendert)) delete geaendert[k]; d = r; speichern.disabled = true; this._meldung(T("Translation saved")); delete (window.__essenUeb || {})[code]; await this._uebLaden(true); zeigen(); }
  }, "knopf blau");
  speichern.disabled = true;
  const zeigen = () => {
    liste.replaceChildren();
    const q = such.value.trim().toLowerCase();
    const treffer = d.texte.filter((t) => (!cb.checked || !t.text) && (!cb2.checked || hinweise[t.en]) && (!q || t.en.toLowerCase().includes(q) || (t.text || "").toLowerCase().includes(q)));
    for (const t of treffer.slice(0, 120)) {
      const z = this._el("div", "uebzeile" + (t.hand ? " hand" : ""));
      const ein = this._el("textarea", "eingabe"); ein.value = geaendert[t.en] !== undefined ? geaendert[t.en] : t.text;
      ein.rows = Math.max(t.en.length > 70 ? 3 : 1, (ein.value.match(/\n/g) || []).length + 1);   // Texte mit Zeilenumbruch ganz zeigen
      ein.placeholder = t.en;
      ein.addEventListener("input", () => { geaendert[t.en] = ein.value; speichern.disabled = false; });
      z.append(this._el("div", "klein uebquelle", t.en), ein);
      if (hinweise[t.en]) z.append(this._el("div", "klein rot", "⚠ " + hinweise[t.en].gruende.map((g) => (UEB_GRUND[g] || (() => g))()).join(" · ")));
      liste.append(z);
    }
    if (treffer.length > 120) liste.append(this._el("div", "klein", T`… ${treffer.length - 120} more – narrow it down with the search.`));
    if (!treffer.length) liste.append(this._el("div", "nix", T("Nothing found")));
  };
  such.addEventListener("input", zeigen); cb.addEventListener("change", zeigen); cb2.addEventListener("change", zeigen);
  const unten = this._el("div", "reihe unten"); unten.append(speichern);
  f.append(pruefZeile, such, nurFehlend, nurHinweis, liste, unten);
  zeigen();
};

// ---------- First start: guided setup (HA administrators only)
AppleEssenCard.prototype._f_einrichtung = async function () {
  const f = this._fenster(T("Welcome to Fooodie"));
  f.classList.add("einrichtung"); (f.closest(".fenster") || f).classList.add("breitfenster");
  let e, info;
  try { [e, info] = await Promise.all([this._api("einstellungen"), this._api("einrichtung")]); } catch (x) { f.append(this._el("div", "nix", String(x.message || x))); return; }
  const feld = (k) => e.felder.find((fd) => fd.schluessel === k);
  const punkte = this._el("div", "schrittpunkte");
  const inhalt = this._el("div", "einrichtinhalt");
  const unten = this._el("div", "reihe unten einrichtknoepfe");
  f.append(punkte, inhalt, unten);
  const status = this._el("div", "klein einststatus");
  const merk = this._einstSpeicherer(e.werte, status);
  const felder = (ziel, keys) => { const box = this._el("div", "einstgruppe"); for (const k of keys) if (feld(k)) box.append(this._einstFeld(feld(k), e.werte[k], e.werte, merk)); ziel.append(box, status); };
  const schritte = [
    [T("👥 People"), (z) => {
      z.append(this._el("p", null, T("Fooodie plans meals together: everyone votes, the AI suggests, the shopping list fills itself. A few questions and you're ready – everything can be changed later in ⚙ Settings.")));
      z.append(this._el("h4", null, T("Who plans and votes?")));
      const leute = [...new Set([...(info.personen || []), ...(e.werte.waehler || [])])];
      const gew = new Set((e.werte.waehler || []).length ? e.werte.waehler : leute);
      const admins = new Set((e.werte.admins || []).length ? e.werte.admins : (info.admins_ha || []).filter((n) => leute.includes(n)));
      const liste = this._el("div", "personenliste");
      const schreiben = () => { const w = leute.filter((n) => gew.has(n)), a = w.filter((n) => admins.has(n)); if (w.length) merk("waehler", w, true); if (a.length) merk("admins", a, true); };
      for (const n of leute) {
        const zeile = this._el("div", "personzeile");
        const c1 = this._el("input"); c1.type = "checkbox"; c1.className = "schalter"; c1.checked = gew.has(n); c1.setAttribute("aria-label", T`${n} plans and votes`);
        c1.addEventListener("change", () => { c1.checked ? gew.add(n) : gew.delete(n); schreiben(); });
        const c2 = this._el("input"); c2.type = "checkbox"; c2.checked = admins.has(n); c2.title = T("May fix dishes without a vote and clear days");
        c2.addEventListener("change", () => { c2.checked ? admins.add(n) : admins.delete(n); schreiben(); });
        const l2 = this._el("label", "klein"); l2.append(c2, document.createTextNode(" " + T("📌 decides")));
        zeile.append(c1, this._el("span", "pname", n), l2);
        liste.append(zeile);
      }
      if (!leute.length) liste.append(this._el("div", "klein", T("No people found in Home Assistant.")));
      z.append(liste, this._el("div", "klein editorhilfe", T("“📌 decides” may fix dishes without a vote and clear days. Settings stay with the Home Assistant administrators.")), status);
      schreiben();
    }],
    [T("✨ AI"), (z) => {
      z.append(this._el("p", null, T("The AI reads recipes from text and photos, plans varied weeks, sorts the shopping list and can translate Fooodie. Pick one – an AI already set up in Home Assistant is easiest (Fooodie never sees its key).")));
      felder(z, ["ki_ha", "ki_anbieter"]);
      const erg = this._el("div", "klein");
      z.append(this._knopf(T("Test the AI"), async () => {
        await merk.jetzt(); erg.textContent = T("Asking the AI …");
        const r = await this._tu(() => this._api("ki/test", {}), false);
        erg.textContent = r && r.ok ? T`✓ The AI answers (${r.quelle}).` : T`✗ No answer: ${(r && r.fehler) || T("no AI set up")}`;
      }, "knopf"), erg);
      z.append(this._el("div", "klein editorhilfe", T("Without AI Fooodie still works – recipes from sites with recipe data, written by hand, planning and voting.")));
    }],
    [T("🛒 Shopping list"), (z) => {
      z.append(this._el("p", null, T("Fooodie puts the ingredients of the planned dishes on a to-do list in Home Assistant – the built-in shopping list, Bring!, Todoist … Ingredients are added up and sorted by shop section.")));
      felder(z, ["einkaufsliste", "kein_einkauf_tage"]);
    }],
    [T("📥 Recipes"), (z) => {
      z.append(this._el("p", null, T("Bring your recipes along: from Mealie in one go, or later with ＋ Recipe (link, text, photo, PDF or written yourself).")));
      this._mealieBox(z);
      this._lesezeichenBox(z, true);
    }],
    [T("💾 Storage"), (z) => {
      z.append(this._el("p", null, T("Recipe pictures need space. If Home Assistant runs on a small disk, Fooodie can move them to a network storage (NAS). Add one in Home Assistant under Settings → System → Storage → “Add network storage” (usage “Share”), then pick it here.")));
      felder(z, ["nas_ordner", "nas_modus"]);
    }],
    [T("🌍 Language"), (z) => {
      felder(z, ["language"]);
      this._spracheEinstellen(z);
    }],
    [T("✅ Done"), (z) => {
      z.append(this._el("p", null, T("Fooodie is ready. Next: add a few recipes with ＋ Recipe, then let the ✨ AI plan the week or suggest dishes yourself. Everything set here can be changed in ⚙ Settings.")));
    }],
  ];
  let i = 0;
  const zeigen = async () => {
    await merk.jetzt();
    punkte.replaceChildren(...schritte.map(([t], n) => this._el("span", "punkt" + (n === i ? " an" : n < i ? " fertig" : ""), t)));
    inhalt.replaceChildren(); status.textContent = "";
    schritte[i][1](inhalt);
    unten.replaceChildren();
    if (i > 0) unten.append(this._knopf(T("← Back"), () => { i--; zeigen(); }, "knopf"));
    if (i < schritte.length - 1) {
      unten.append(this._knopf(T("Skip"), () => { i++; zeigen(); }, "knopf"), this._knopf(T("Next →"), () => { i++; zeigen(); }, "knopf blau"));
    } else {
      unten.append(this._knopf(T("Start with Fooodie"), async () => {
        await merk.jetzt();
        if (await this._tu(() => this._api("einrichtung", { fertig: true }), false)) { this._zu(); this._zeit = 0; this._laden(); this._meldung(T("Fooodie is set up – have fun!")); }
      }, "knopf blau"));
    }
    inhalt.scrollTop = 0;
  };
  zeigen();
};

// Aktivitäten (Tage ohne Kochen): Name, Symbol, wie oft die KI sie vorschlägt, an welchen Tagen
AppleEssenCard.prototype._aktivitaetenEinstellen = async function (f) {
  const TAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"];
  f.append(this._el("h4", null, T("Activities")));
  f.append(this._el("div", "klein editorhilfe", T("Days without cooking, e.g. leftovers or eating out. The AI plans them as often as set here – only on the chosen days and never two in a row. You can always add one yourself via “Suggest something else”.")));
  const box = this._el("div", "aktliste"); f.append(box);
  let daten;
  try { daten = await this._api("aktivitaeten"); } catch (e) { box.append(this._el("div", "klein", T("Could not load activities."))); return; }
  const H = Object.entries(daten.haeufigkeit).map(([k, v]) => [Number(k), v]).sort((x, y) => x[0] - y[0]);
  const liste = daten.aktivitaeten.map((x) => ({ ...x }));
  const speichern = this._knopf(T("Save activities"), async () => {
    const r = await this._tu(() => this._api("aktivitaeten", { aktivitaeten: liste.map((x) => ({ id: x.id, name: x.name, emoji: x.emoji, haeufigkeit: x.haeufigkeit, wochentage: x.wochentage })) }), false);
    if (r) { r.aktivitaeten.forEach((x, i) => { if (liste[i]) Object.assign(liste[i], { id: x.id, rezept_id: x.rezept_id }); }); speichern.disabled = true;   /* nicht neu aufbauen: wer gerade tippt, behält den Cursor */ this._meldung(T("Activities saved")); }
  }, "knopf blau");
  speichern.disabled = true;
  let uhr = null;
  const geaendert = () => {            // wie die übrigen Einstellungen: sofort speichern (kurz nach dem Tippen), Knopf bleibt als Rückfall
    speichern.disabled = false; clearTimeout(uhr);
    uhr = setTimeout(() => { if (liste.every((x) => (x.name || "").trim())) speichern.click(); }, 1200);
  };
  const zeichnen = () => {
    box.replaceChildren();
    liste.forEach((a, i) => {
      const k = this._el("div", "aktzeile");
      const oben = this._el("div", "aktoben");
      const emo = Object.assign(this._el("input", "eingabe aktemoji"), { value: a.emoji || "", placeholder: "🙂", maxLength: 8 });
      emo.setAttribute("aria-label", T("Icon"));
      emo.addEventListener("input", () => { a.emoji = emo.value.trim(); geaendert(); });
      const nm = Object.assign(this._el("input", "eingabe aktname"), { value: a.name || "", placeholder: T("e.g. Order pizza"), maxLength: 60 });
      nm.setAttribute("aria-label", T("Name"));
      nm.addEventListener("input", () => { a.name = nm.value; geaendert(); });
      let scharf = null;
      const weg = this._knopf("✕", () => {
        if (!scharf) {
          weg.textContent = T("Remove?"); weg.classList.add("rot");
          scharf = setTimeout(() => { scharf = null; weg.textContent = "✕"; weg.classList.remove("rot"); }, 4000);
          return;
        }
        clearTimeout(scharf); liste.splice(i, 1); geaendert(); zeichnen();
      }, "knopf klein");
      weg.type = "button"; weg.title = T("Remove activity – days already planned stay");
      oben.append(emo, nm, weg);
      const sel = this._el("select", "eingabe akthaeufig");
      sel.setAttribute("aria-label", T("How often the AI suggests it"));
      for (const [wert, text] of H) {
        const o = this._el("option", null, T(text)); o.value = wert;
        if (Math.abs(wert - (a.haeufigkeit || 0)) < 0.01) o.selected = true;
        sel.append(o);
      }
      sel.addEventListener("change", () => { a.haeufigkeit = Number(sel.value); geaendert(); });
      const tage = this._el("div", "reihe akttage");
      const gew = new Set(a.wochentage && a.wochentage.length ? a.wochentage : TAGE);
      for (const t of TAGE) {
        const b = this._knopf(T(({ Mo: "Mon", Di: "Tue", Mi: "Wed", Do: "Thu", Fr: "Fri", Sa: "Sat", So: "Sun" })[t]), () => { gew.has(t) ? gew.delete(t) : gew.add(t); b.classList.toggle("an"); a.wochentage = TAGE.filter((x) => gew.has(x)); geaendert(); }, "seg" + (gew.has(t) ? " an" : ""));
        b.type = "button"; tage.append(b);
      }
      const unten = this._el("div", "aktunten");
      unten.append(this._el("span", "klein", T("AI plans:")), sel, this._el("span", "klein", T("on")), tage);
      k.append(oben, unten); box.append(k);
    });
    if (!liste.length) box.append(this._el("div", "klein", T("No activities – the AI plans dishes only.")));
  };
  zeichnen();
  const plus = this._knopf(T("＋ Activity"), () => {
    liste.push({ name: "", emoji: "", haeufigkeit: 0, wochentage: [...TAGE] }); geaendert(); zeichnen();
    const n = box.querySelectorAll(".aktname"); if (n.length) n[n.length - 1].focus();
  }, "knopf klein");
  plus.type = "button";
  const reihe = this._el("div", "reihe"); reihe.append(plus, speichern); f.append(reihe);
};

// Filter für die Rezeptauswahl (nur Admins, Seitenleiste): anlegen, ändern, sortieren, löschen. Eigene Filter ordnet die KI zu.
AppleEssenCard.prototype._f_filter = async function (o = {}) {
  const f = this._fenster(T("Manage filters"));
  f.append(this._el("div", "klein", T("Filters appear when adding dishes and on the recipes page. Describe your own filters in ")
    + T("one sentence – the AI then reads every recipe and assigns it (takes a few minutes depending on the AI). Single recipes can be ")
    + T("corrected by hand in the recipe view.")));
  const liste = this._el("div", "liste"); f.append(liste);
  const form = this._el("div", "filterform"); f.append(this._el("h4", null, o.bearbeiten ? T("Edit filter") : T("New filter")), form);
  const r = await this._api("filter");
  this._fl = r.filter; this._flZeit = Date.now(); this._rz = null;
  const senden = async (daten, meldung) => {
    const x = await this._tu(() => this._api("filter", daten), false);
    if (x) { this._fl = null; this._rz = null; if (meldung) this._meldung(meldung); this._zeige("filter"); }
  };
  let weg = null;
  r.filter.forEach((fi, i) => {
    const z = this._el("div", "zeile filterzeile");
    const tx = this._el("div", "text");
    const art = fi.ki ? (fi.zugeordnet < fi.gesamt ? T`🤖 AI is assigning … ${fi.zugeordnet} of ${fi.gesamt}` : T`🤖 AI · ${fi.passen} of ${fi.gesamt} recipes match`) : T("⚙︎ Rule");
    tx.append(this._el("div", "vname", fi.name), this._el("div", "meta", [art, fi.gruppe ? T`Group “${fi.gruppe}”` : "", fi.vorausgewaehlt ? T("preselected") : "", fi.beschreibung].filter(Boolean).join(" · ")));
    const kn = this._el("div", "filterknoepfe");
    const hoch = this._knopf("↑", () => senden({ verschieben: fi.id, richtung: -1 }), "knopf klein"); hoch.disabled = i === 0;
    const runter = this._knopf("↓", () => senden({ verschieben: fi.id, richtung: 1 }), "knopf klein"); runter.disabled = i === r.filter.length - 1;
    const loe = this._knopf("🗑", () => {
      if (weg !== fi.id) { weg = fi.id; loe.textContent = T("Sure?"); loe.classList.add("rot"); setTimeout(() => { if (weg === fi.id) { weg = null; loe.textContent = "🗑"; loe.classList.remove("rot"); } }, 4000); return; }
      senden({ loeschen: fi.id }, T`“${fi.name}” deleted`);
    }, "knopf klein");
    kn.append(hoch, runter, this._knopf("✎", () => this._zeige("filter", { bearbeiten: fi }), "knopf klein"), loe);
    z.append(tx, kn); liste.append(z);
  });
  if (!r.filter.length) liste.append(this._el("div", "klein", T("No filters yet.")));
  const b = o.bearbeiten || {};
  const name = Object.assign(this._el("input", "eingabe"), { value: b.name || "", placeholder: T("Name with emoji, e.g. “🎂 Kids' party”") });
  const text = Object.assign(this._el("textarea", "eingabe"), { value: b.beschreibung || "", rows: 3,
    placeholder: T("Which recipes match? e.g. “Dishes kids like: mild, not spicy, no mushrooms”") });
  const gruppe = Object.assign(this._el("input", "eingabe"), { value: b.gruppe || "", placeholder: T("Group (optional) – only one filter of a group is on at a time") });
  const zeile = (el, t) => { const l = this._el("label", "reihe adminwahl"); l.append(el, this._el("span", "klein", t)); return l; };
  const vor = Object.assign(this._el("input"), { type: "checkbox", checked: !!b.vorausgewaehlt });
  const kiWahl = Object.assign(this._el("input"), { type: "checkbox", checked: !!b.ki });
  form.append(name, text, gruppe, zeile(vor, T("Already switched on when adding dishes")));
  if (b.id && b.regel) form.append(zeile(kiWahl, T("Let the AI decide instead of the built-in rule (based on the description)")));
  const regelWahl = Object.assign(this._el("input"), { type: "checkbox", checked: false });
  if (b.id && !b.regel && b.regel_alt) form.append(zeile(regelWahl, T("Back to the built-in rule (instead of AI)")));
  const unten = this._el("div", "reihe unten");
  unten.append(this._knopf(b.id ? T("Save") : T("＋ Create filter"), () => senden({ id: b.id || null, name: name.value.trim(), beschreibung: text.value.trim(),
    gruppe: gruppe.value.trim(), vorausgewaehlt: vor.checked, ki: b.id && b.regel ? kiWahl.checked : !(b.regel_alt && regelWahl.checked) },
  b.id ? T("Saved") : T("Filter created – the AI is now assigning the recipes")), "knopf blau"));
  if (b.id) unten.append(this._knopf(T("Cancel"), () => this._zeige("filter"), "knopf"));
  form.append(unten);
  if (r.filter.some((x) => x.ki && x.zugeordnet < x.gesamt)) setTimeout(() => { if (f.isConnected && !o.bearbeiten && !name.value && !text.value && !gruppe.value) this._zeige("filter"); }, 20e3);
};

// Rezeptansicht (Admins): KI-Filter von Hand korrigieren – Antippen wechselt passt / passt nicht
AppleEssenCard.prototype._filterTags = function (r) {
  const w = this._el("div", "filtertags");
  this._filterLaden().then((fl) => {
    const ki = fl.filter((f) => f.ki);
    if (!ki.length) return;
    w.append(this._el("span", "klein", T("🏷 AI filters:")));
    const tags = r.filter_tags || {}, hand = new Set(r.filter_hand || []);
    for (const f of ki) {
      const k = String(f.id);
      const passt = tags[k] === 1;
      const c = this._knopf((passt ? "✓ " : "") + f.name + (hand.has(k) ? " ✎" : ""), async () => {
        const x = await this._tu(() => this._api("filter/zuordnung", { rezept_id: r.id, filter_id: f.id, passt: !passt }), false);
        if (x) { r.filter_tags = x.tags; r.filter_hand = [...hand, k]; this._rz = null; if (this._rcache) delete this._rcache[r.id]; w.replaceWith(this._filterTags(r)); }
      }, "chip filterchip" + (passt ? " an" : ""));
      c.title = tags[k] === undefined ? T("AI hasn't assigned yet") : hand.has(k) ? T("set by hand") : T("assigned by the AI – tap to correct");
      w.append(c);
    }
  }).catch(() => {});
  return w;
};

// API-Schlüssel (nur Admins, nur in der Seitenleiste): anlegen – der Schlüssel wird genau einmal angezeigt –, ansehen, löschen
AppleEssenCard.prototype._f_schluessel = async function () {
  const f = this._fenster(T("API keys"));
  f.append(this._el("div", "klein", T("For shortcuts, scripts or other programs. Send the key in the header: “X-Api-Key: …” ")
    + T("to http://<home-assistant>:<port>/api/… – “full” acts as the chosen person (plan, vote), “read only” may only query.")));
  const liste = this._el("div", "liste"); f.append(liste);
  const neu = this._el("div", "schluesselneu");
  f.append(this._el("h4", null, T("New key")), neu);
  const laden = async () => {
    const r = await this._api("schluessel");
    liste.replaceChildren();
    for (const k of r.schluessel) {
      const z = this._el("div", "zeile");
      const tx = this._el("div", "text");
      const wann = (t) => (t ? new Date(t * 1000).toLocaleDateString(essenLocale()) : "nie");
      tx.append(this._el("div", "vname", k.name), this._el("div", "meta",
        T`${k.recht === "voll" ? "voll, als " + this._vor(k.wer) : T("read only")} · created ${wann(k.erstellt)} · last used ${wann(k.zuletzt)}`));
      z.append(tx, this._knopf(T("Delete"), async () => {
        if (!confirm(T`Delete key “${k.name}”? Whatever uses it will lose access.`)) return;
        if (await this._tu(() => this._api("schluessel/weg", { id: k.id }), false)) laden().catch(() => {});
      }, "knopf klein rot"));
      liste.append(z);
    }
    if (!r.schluessel.length) liste.append(this._el("div", "klein", T("No keys yet.")));
  };
  const name = this._el("input", "eingabe"); name.placeholder = T("What for? e.g. “iPhone shortcut Alex”");
  let recht = "lesen";
  const art = this._segment([["lesen", T("Read only")], ["voll", T("Full")]], recht, (w) => { recht = w; });
  const als = this._segment(this._plan.waehler.map((w) => [w, this._vor(w)]), this._wer, () => {}); als.hidden = true;
  const aus = this._el("div");
  neu.append(name, art, als, this._knopf(T("Create key"), async () => {
    const r = await this._tu(() => this._api("schluessel", { name: name.value.trim(), recht, als: als.wert }), false);
    if (!r) return;
    const feld = this._el("input", "eingabe schluesselfeld"); feld.value = r.schluessel; feld.readOnly = true;
    const kopieren = this._knopf(T("Copy"), () => { feld.select(); try { document.execCommand("copy"); this._meldung(T("Key copied")); } catch (e) { /* markiert */ } }, "knopf");
    aus.replaceChildren(this._el("div", "hinweis", T("Copy it now – the key is shown only this once.")), feld, kopieren);
    name.value = ""; laden().catch(() => {});
  }, "knopf blau"), aus);
  laden().catch((e) => liste.replaceChildren(this._el("div", "hinweis", String(e.message || e))));
};

AppleEssenCard.css = `
:host { display:block; height:100%; position:relative;
  --ef-text: var(--primary-text-color, #f2f2f7);
  --ef-fein: var(--secondary-text-color, rgba(235,235,245,.62));
  --ef-akzent: var(--primary-color, #0A84FF);
  --ef-flaeche: rgba(120,120,128,.14); --ef-flaeche2: rgba(120,120,128,.24); --ef-linie: var(--divider-color, rgba(120,120,128,.3));
  --ef-heute: #FF9F0A; --ef-gut: #30D158;
  --ef-schrift: -apple-system, BlinkMacSystemFont, "SF Pro Text", Inter, "Segoe UI", Roboto, system-ui, sans-serif; }
.karte { box-sizing:border-box; height:100%; overflow:auto; scrollbar-width:thin; display:flex; flex-direction:column; gap:14px; padding:16px;
  border-radius: var(--ha-card-border-radius, 22px); background: var(--apple-glas-hg, var(--ha-card-background, var(--card-background-color, rgba(28,28,30,.72))));
  border:.5px solid var(--apple-glas-rand, var(--ef-linie)); box-shadow: var(--apple-glas-schatten, var(--ha-card-box-shadow, none));
  -webkit-backdrop-filter: blur(24px) saturate(180%); backdrop-filter: blur(24px) saturate(180%);
  color: var(--ef-text); font-family: var(--ef-schrift); font-size:15px; }
button { all:unset; box-sizing:border-box; cursor:pointer; -webkit-tap-highlight-color:transparent; }
button:disabled { cursor:default; }
[hidden] { display:none !important; }
button:focus-visible, .eingabe:focus-visible { outline:3px solid var(--ef-akzent); outline-offset:2px; }
.kopf { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:10px; padding:0 2px; }
.titel { font-size:22px; font-weight:750; letter-spacing:-.01em; }
.leiste { display:flex; flex-wrap:wrap; gap:6px; }
.knopf { padding:8px 14px; border-radius:999px; background: var(--ef-flaeche2); font-size:14px; font-weight:600; white-space:nowrap; transition: background .2s, transform .15s; }
.knopf:hover { background: rgba(120,120,128,.34); } .knopf:active { transform: scale(.97); }
.knopf.rund { padding:8px 11px; }
.knopf.blau { background: var(--ef-akzent); color:#fff; } .knopf.gelb { background: rgba(255,159,10,.28); }
.knopf.breit { display:block; text-align:center; margin-top:4px; }
.knopf:disabled { opacity:.5; }
.nurlesen { font-size:12.5px; color: var(--ef-fein); }
.banner { display:flex; flex-direction:column; gap:8px; padding:12px 14px; border-radius:16px; background: rgba(10,132,255,.14); box-shadow: inset 0 0 0 1px rgba(10,132,255,.35); font-size:14px; }
.reihe { display:flex; flex-wrap:wrap; align-items:center; gap:8px; } .reihe.unten { margin-top:12px; }
.hinweis { padding:9px 12px; border-radius:12px; background: rgba(255,159,10,.16); font-size:13.5px; }
.klein { font-size:12.5px; color: var(--ef-fein); }
/* Held: erster Tag groß mit Bild */
.tag { display:flex; flex-direction:column; gap:6px; }
.held { position:relative; display:flex; align-items:flex-end; min-height:190px; border-radius:20px; overflow:hidden;
  background: linear-gradient(135deg, #FFD60A, #FF9500); color:#fff; transition: transform .15s, box-shadow .2s; }
.held:active { transform: scale(.99); }
.held.frei { background: var(--ef-flaeche); color: var(--ef-text); min-height:110px; }
.held.aktiv { box-shadow: 0 0 0 3px var(--ef-akzent); }
.g-kompakt .held { min-height:140px; } .g-gross .held { min-height:250px; }
.heldbild { position:absolute; inset:0; display:grid; place-items:start center; padding-top:26px; }
.heldbild img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
.heldbild .platzhalter { font-size:56px; opacity:.6; }
.ueber { position:relative; width:100%; padding:44px 18px 16px; background: linear-gradient(180deg, transparent, rgba(0,0,0,.72)); }
.held.frei .ueber { background:none; padding:16px 18px; }
.heldtag { display:flex; align-items:baseline; gap:8px; font-size:13px; }
.heldtag b { color: var(--ef-heute); text-transform:uppercase; letter-spacing:.06em; font-size:12.5px; }
.held.frei .heldtag b { color: var(--ef-akzent); }
.heldtag span { opacity:.85; } .heldtag .zahl { margin-left:auto; }
.heldname { font-size:24px; font-weight:750; line-height:1.15; margin-top:4px; text-shadow: 0 1px 8px rgba(0,0,0,.35); }
.held.frei .heldname { font-size:18px; text-shadow:none; }
.heldmeta { font-size:13.5px; opacity:.9; margin-top:4px; }
.g-gross .heldname { font-size:30px; }
/* Wochentage */
.datum { display:flex; align-items:baseline; gap:8px; padding:0 4px; }
.datum b { font-size:15px; font-weight:700; text-transform:capitalize; } .datum span { font-size:13px; color: var(--ef-fein); }
.datum .zahl { margin-left:auto; font-size:12px; }
.datum.gross b { font-size:20px; } .datum.gross span { font-size:15px; }
.eintrag { display:grid; grid-template-columns:auto 1fr auto; align-items:center; gap:14px; padding:8px 14px 8px 8px; border-radius:16px; background: var(--ef-flaeche); transition: background .2s, transform .15s; }
.eintrag:hover { background: var(--ef-flaeche2); } .eintrag:active { transform: scale(.985); }
.eintrag.aktiv { box-shadow: inset 0 0 0 2px var(--ef-akzent); background: var(--ef-flaeche2); }
.eintrag.frei { grid-template-columns:1fr auto; padding:14px; }
.bild, .mini, .detailbild { position:relative; border-radius:12px; overflow:hidden; display:grid; place-items:center; background: linear-gradient(135deg, #FFD60A, #FF9500); flex:none; }
.bild { width:64px; height:64px; } .g-gross .bild { width:84px; height:64px; }
.mini { width:44px; height:44px; border-radius:10px; }
.detailbild { width:100%; aspect-ratio: 16/9; max-height:320px; border-radius:16px; }
.platzhalter { font-size:24px; opacity:.75; } .detailbild .platzhalter { font-size:48px; }
.bild img, .mini img, .detailbild img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
.name { font-weight:650; font-size:16px; line-height:1.25; } .g-gross .name { font-size:17px; }
.meta { font-size:12.5px; color: var(--ef-fein); margin-top:3px; }
.pfeil { font-size:20px; color: var(--ef-fein); }
.nix { font-size:14px; color: var(--ef-fein); font-style:italic; }
/* Zweispaltig (breit) */
.gitter { display:grid; grid-template-columns: minmax(300px, 1fr) minmax(360px, 1.15fr); gap:18px; align-items:start; }
.spalte { display:flex; flex-direction:column; gap:12px; min-width:0; }
.spalte.rechts { position:sticky; top:0; overflow:auto; overscroll-behavior:contain; scrollbar-width:thin; }
.detail { display:flex; flex-direction:column; gap:10px; padding:16px; border-radius:20px; background: var(--ef-flaeche); }
.detailname { font-size:24px; font-weight:750; line-height:1.2; }
.detail h4, .finhalt h4 { margin:8px 0 2px; font-size:14px; }
.detail ul { margin:0; padding-left:20px; line-height:1.55; }
.zutaten { display:flex; flex-direction:column; gap:6px; align-items:flex-start; }
/* Abstimmung */
.details { display:flex; flex-direction:column; gap:8px; padding:4px 0 6px 12px; border-left:2px solid var(--ef-linie); margin-left:8px; }
.details.eingebettet { padding:0; border:0; margin:0; }
.vorschlag { display:flex; flex-direction:column; gap:8px; padding:10px; border-radius:14px; background: var(--ef-flaeche); }
.detail .vorschlag { background: rgba(120,120,128,.12); }
.vorschlag.sieger { box-shadow: inset 0 0 0 1.5px rgba(48,209,88,.65); }
.vkopf, .zeile { display:flex; align-items:center; gap:10px; }
.vname { font-weight:600; font-size:15px; }
.stimmen { display:flex; flex-wrap:wrap; align-items:center; gap:6px; }
.stimme { padding:7px 13px; border-radius:999px; background: var(--ef-flaeche2); font-size:15px; min-width:28px; text-align:center; }
.stimme.an { background: var(--ef-akzent); color:#fff; }
.link { font-size:12.5px; color: var(--ef-fein); text-decoration:underline; }
.kopflinks { display:flex; align-items:center; gap:12px; flex-wrap:wrap; }
.umschalter { display:inline-flex; padding:3px; border-radius:999px; background: var(--ef-flaeche); }
.seg { padding:6px 14px; border-radius:999px; font-size:13.5px; font-weight:600; color: var(--ef-fein); }
.seg.an { background: var(--ef-flaeche2); color: var(--ef-text); }
.rezeptseite { display:flex; flex-direction:column; gap:14px; }
.eingabe.sortwahl { flex:0 0 auto; width:auto; }
.raster { display:grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); gap:12px; }
.g-gross .raster { grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); }
.kachel { display:flex; flex-direction:column; gap:8px; padding:8px; border-radius:18px; background: var(--ef-flaeche); }
.kachelknopf { display:flex; flex-direction:column; gap:4px; }
.kachelbild { position:relative; width:100%; aspect-ratio: 4/3; border-radius:12px; overflow:hidden; display:grid; place-items:center; background: linear-gradient(135deg, #FFD60A, #FF9500); }
.kachelbild img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
.kachelbild .platzhalter { font-size:36px; }
.kname { font-weight:650; font-size:15px; line-height:1.25; padding:2px 2px 0; }
.kachel .meta { padding:0 2px; }
.knopf.klein2 { padding:6px 10px; font-size:13px; text-align:center; }
a.knopf { color: inherit; text-decoration:none; display:inline-block; }
.nichts { grid-column: 1 / -1; display:flex; flex-direction:column; gap:8px; padding:14px; border-radius:16px; background: var(--ef-flaeche); }
.zeitleiste { display:flex; flex-wrap:wrap; align-items:center; gap:8px; }
.zeittext { font-weight:650; font-size:15px; min-width:120px; text-align:center; }
.vzeile { display:flex; align-items:center; gap:10px; padding:10px 12px; border-radius:14px; background-color: var(--ef-glas); background-image: var(--ef-sheen);
  border:.5px solid var(--ef-glasrand); box-shadow: var(--ef-glanz); }
.vzeile .text { flex:1; min-width:0; }
.vzeile.knapp { border-color: rgba(255,69,58,.55); }
.banner.bald { background-color: rgba(255,159,10,.14); border-color: rgba(255,159,10,.45); }
.chip.rot { background-color: rgba(255,69,58,.3); border-color: rgba(255,69,58,.55); }
.koch { position:fixed; inset:0; z-index:30; display:flex; flex-direction:column; gap:14px; padding:18px clamp(14px, 4vw, 48px) 22px;
  background: var(--ha-card-background, var(--card-background-color, rgba(28,28,30,.85)));
  -webkit-backdrop-filter: blur(40px) saturate(180%); backdrop-filter: blur(40px) saturate(180%); color: var(--ef-text); font-family: var(--ef-schrift); }
.kkopf { display:flex; align-items:center; gap:10px; } .ktitel { flex:1; font-size:18px; font-weight:700; }
.kfortschritt { display:flex; gap:5px; } .kfortschritt i { flex:1; height:5px; border-radius:3px; background: var(--ef-flaeche2); }
.kfortschritt i.fertig { background: var(--ef-gut); } .kfortschritt i.jetzt { background: var(--ef-akzent); }
.kmitte { flex:1; min-height:0; display:flex; gap:18px; overflow:auto; }
.kzutaten { flex:0 0 min(320px, 40%); margin:0; padding:14px 14px 14px 32px; border-radius:20px; line-height:1.7; font-size:17px;
  background-color: var(--ef-glas); border:.5px solid var(--ef-glasrand); box-shadow: var(--ef-glanz); overflow:auto; }
.sbild { flex-shrink:0; }
.kzutaten .sbild.links { margin:16px 0 0 -18px; width:calc(100% + 18px); }
.kzutaten .sbild.links img { width:100%; max-width:none; max-height:none; }
.kblatt { flex:1; min-height:0; overflow-y:auto; display:flex; flex-direction:column; justify-content:flex-start; align-items:flex-start; gap:20px; padding:10px clamp(0px, 3vw, 40px); }
/* mittig, solange es passt – bei langem Text oben anfangen und scrollen statt oben abschneiden (justify-content:center schneidet ab) */
.kblatt > :first-child { margin-top:auto; } .kblatt > :last-child { margin-bottom:auto; }
.koch, .kmitte, .kblatt, .kzutaten { overscroll-behavior:contain; }      /* Wischen am Ende nicht an die Seite dahinter weitergeben */
.ktext.lang { font-size: clamp(19px, 2.3vw, 28px); line-height:1.4; }
.knummer { font-size:15px; font-weight:700; letter-spacing:.06em; text-transform:uppercase; color: var(--ef-akzent); }
.ktext { font-size: clamp(22px, 3.4vw, 40px); line-height:1.35; font-weight:550; max-width: 30em; }
.ktimer { font-size:18px; padding:12px 20px; } .ktimer.alarm { background-color: rgba(255,69,58,.5); animation: puls 1s infinite; }
@keyframes puls { 50% { transform: scale(1.06); } }
.kunten { display:flex; gap:12px; } .kgross { flex:1; text-align:center; padding:18px; font-size:19px; }
.kgross:disabled { opacity:.35; }
@media (max-width: 700px) { .kmitte { flex-direction:column; } .kzutaten { flex:none; max-height:35vh; } }
/* Handy hochkant: Kopf umbrechen (Titel eigene Zeile), Zutaten/Bild kleiner, damit der Schritttext sichtbar bleibt */
@media (max-width: 600px) and (orientation: portrait) {
  .koch { gap:10px; padding:12px 14px calc(12px + env(safe-area-inset-bottom)); }
  .kkopf { flex-wrap:wrap; gap:8px; } .ktitel { flex:1 1 calc(100% - 52px); order:-2; font-size:19px; line-height:1.2; }
  .kkopf .zu { order:-1; } .kkopf .knopf { padding:8px 12px; font-size:14px; } .kkopf .pzahl { min-width:84px; }
  .kmitte { gap:12px; } .kzutaten { max-height:24vh; font-size:15px; line-height:1.5; padding:10px 10px 10px 28px; }
  .kblatt { justify-content:flex-start; gap:12px; padding:0 2px; }
  .ktext { font-size:21px; } .sbild img { max-height:24vh; } .sbild.rezeptfoto img { max-height:20vh; }
  .kgross { padding:14px; font-size:18px; }
}
/* Handy quer (gedreht oder per Knopf „Quer“): kompakter Kopf in einer Zeile, Zutaten links, Schritt rechts (scrollt für sich) */
@media (orientation: landscape) and (max-height: 520px) {
  .koch { gap:8px; padding:8px max(14px, env(safe-area-inset-right)) calc(8px + env(safe-area-inset-bottom)) max(14px, env(safe-area-inset-left)); }
  .kkopf { flex-wrap:nowrap; gap:8px; } .ktitel { order:0; flex:1 1 auto; font-size:16px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; min-width:0; }
  .kkopf .zu { order:0; } .kkopf .knopf { padding:6px 10px; font-size:13px; } .kkopf .pzahl { min-width:76px; font-size:14px; }
  .kmitte { flex-direction:row; gap:14px; overflow:hidden; }
  .kzutaten { flex:0 0 34%; max-height:none; font-size:15px; line-height:1.5; padding:8px 8px 8px 26px; }
  .kblatt { overflow:auto; justify-content:flex-start; gap:10px; padding:0 4px; }
  .ktext { font-size:20px; } .sbild img { max-height:38vh; } .sbild.rezeptfoto img { max-height:34vh; }
  .kgross { padding:10px; font-size:17px; }
}
/* Knopf „Quer“: nur auf Handys hochkant – dreht den ganzen Kochmodus um 90° (Bildschirmdrehung kann gesperrt bleiben) */
.kdreh { display:none; }
@media (max-width: 600px) and (orientation: portrait) {
  .kdreh { display:inline-block; }
  .koch.gedreht { inset:auto; top:0; left:0; width:100vh; width:100dvh; height:100vw; box-sizing:border-box;
    transform-origin: top left; transform: translateX(100vw) rotate(90deg);
    gap:8px; padding:8px 14px 10px; }
  .koch.gedreht .kkopf { flex-wrap:nowrap; gap:8px; }
  .koch.gedreht .ktitel { order:0; flex:1 1 auto; font-size:16px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; min-width:0; }
  .koch.gedreht .kkopf .zu { order:0; } .koch.gedreht .kkopf .knopf { padding:6px 10px; font-size:13px; }
  .koch.gedreht .kkopf .pzahl { min-width:76px; font-size:14px; }
  .koch.gedreht .kmitte { flex-direction:row; gap:14px; overflow:hidden; }
  .koch.gedreht .kzutaten { flex:0 0 34%; max-height:none; font-size:15px; line-height:1.5; padding:8px 8px 8px 26px; }
  .koch.gedreht .kblatt { overflow:auto; justify-content:flex-start; gap:10px; padding:0 4px; }
  .koch.gedreht .ktext { font-size:20px; } .koch.gedreht .sbild img { max-height:38vw; }
  .koch.gedreht .kgross { padding:10px; font-size:17px; }
}
.wahlzeile { display:flex; align-items:center; gap:10px; padding:5px 4px; border-radius:10px; cursor:pointer; }
.wahlzeile:hover { background: var(--ef-flaeche); }
.wahlzeile input { width:20px; height:20px; accent-color: var(--ef-akzent); flex:none; }
.wahltext { flex:1; }
.wahlzeile input:not(:checked) + .wahltext { opacity:.45; text-decoration: line-through; }
.handzeile { grid-template-columns:auto 1fr auto; padding:8px 14px 8px 8px; }
.leerbild { display:grid; place-items:center; font-size:20px; color: var(--ef-fein); background: var(--ef-flaeche2); }
.klein-raster { grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); }
.portionen { display:inline-flex; align-items:center; gap:8px; }
.pzahl { min-width:96px; text-align:center; font-weight:650; }
.zkopf { justify-content:space-between; margin-top:6px; } .zkopf h4 { margin:0; }
.notizen { display:flex; flex-direction:column; gap:8px; width:100%; max-width:42em; }
.notiz { padding:8px 12px; border-radius:12px; background-color: var(--ef-glas); border:.5px solid var(--ef-glasrand); }
.notiztext { white-space:pre-wrap; margin-top:2px; }
.kzkopf { font-size:13px; font-weight:700; letter-spacing:.05em; text-transform:uppercase; color: var(--ef-fein); margin-bottom:6px; }
li.zgruppe { list-style:none; margin:10px 0 2px -18px; font-weight:700; opacity:.85; }
li.zgruppe:first-child { margin-top:0; }
.kzutaten li.jetzt { color: var(--ef-akzent); font-weight:650; }
.kblatt .notizen { margin-top:6px; }
.lzlink { cursor:grab; }
.lzcode { font-family: ui-monospace, Consolas, monospace; font-size:11px; }
.kalender { display:grid; grid-template-columns: repeat(auto-fit, minmax(104px, 1fr)); gap:10px; }
.ktag { position:relative; display:flex; flex-direction:column; gap:6px; padding:8px; border-radius:18px;
  background-color: var(--ef-glas); background-image: var(--ef-sheen); border:.5px solid var(--ef-glasrand); box-shadow: var(--ef-glanz);
  transition: transform .15s, background-color .2s; min-width:0; }
.ktag:hover { background-color: var(--ef-glas2); } .ktag:active { transform: scale(.98); }
.ktag.heute { border-color: rgba(255,159,10,.6); box-shadow: var(--ef-glanz), 0 0 0 1.5px rgba(255,159,10,.55); }
.ktagkopf { display:flex; align-items:baseline; justify-content:space-between; gap:4px; padding:0 2px; }
.ktagkopf b { font-size:13px; text-transform:capitalize; } .ktagkopf span { font-size:12px; color: var(--ef-fein); }
.ktag.heute .ktagkopf b { color: var(--ef-heute); }
.kbild { position:relative; width:100%; aspect-ratio: 1/1; border-radius:12px; overflow:hidden; display:grid; place-items:center;
  background: linear-gradient(135deg, #FFD60A, #FF9500); }
.kbild img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
.kbild .platzhalter { font-size:26px; }
.kbild.leerbild { background: var(--ef-flaeche2); color: var(--ef-fein); font-size:22px; }
.ktag .kname { font-size:13px; font-weight:650; line-height:1.25; padding:0 2px; display:-webkit-box; -webkit-line-clamp:3; -webkit-box-orient:vertical; overflow:hidden; text-align:left; }
.ktag.frei .kname { color: var(--ef-fein); font-weight:500; font-style:italic; }
.kstatus { position:absolute; top:40px; right:14px; font-size:12px; padding:2px 6px; border-radius:999px; background: rgba(0,0,0,.45); color:#fff; }
.g-kalender { gap:12px; }
.bildplatz { display:flex; flex-direction:column; gap:8px; }
.bildfeld .reihe .eingabe { flex:1 1 260px; }
.g-tv { position:relative; padding: 2.2vw 2.6vw; gap: 1.6vw; border-radius: 0; background: radial-gradient(120% 120% at 0% 0%, #2a2a32, #0b0b10 70%); color:#f2f2f7; overflow:hidden; }
.tvkopf { display:flex; align-items:baseline; gap: 1.4vw; }
.tvtitel { font-size: 3vw; font-weight:800; letter-spacing:-.02em; }
.tvzeit { font-size: 1.6vw; color: rgba(235,235,245,.65); }
.tvwer { margin-left:auto; font-size: 1.3vw; padding:.4vw 1vw; border-radius:999px; background: rgba(10,132,255,.25); border:.5px solid rgba(10,132,255,.5); }
.tvkalender { grid-template-columns: repeat(auto-fit, minmax(10vw, 1fr)); gap: 1vw; }
.tvkalender .ktag { padding: .8vw; border-radius: 1.4vw; gap:.6vw; transition: transform .35s cubic-bezier(.2,.8,.2,1), box-shadow .35s; }
.tvkalender .ktagkopf b { font-size: 1.25vw; } .tvkalender .ktagkopf span { font-size: 1vw; }
.tvkalender .kname { font-size: 1.25vw; -webkit-line-clamp: 3; }
.tvkalender .kbild { border-radius: 1vw; }
.tvkalender .ktag.fokus { transform: scale(1.06); box-shadow: 0 0 0 .3vw var(--ef-akzent), 0 1.5vw 3vw rgba(0,0,0,.45); z-index:1; }
.tvstatus { font-size: 1vw; color: rgba(235,235,245,.7); padding: 0 .2vw; }
.tvrezept { position:absolute; left: 6vw; right: 6vw; bottom: 3vw; display:flex; gap: 2vw; padding: 1.6vw; border-radius: 2vw;
  background: rgba(28,28,30,.78); -webkit-backdrop-filter: blur(30px) saturate(180%); backdrop-filter: blur(30px) saturate(180%);
  border:.5px solid rgba(255,255,255,.18); box-shadow: inset 0 1px 0 rgba(255,255,255,.18), 0 2vw 5vw rgba(0,0,0,.55); animation: tvrein .35s ease-out; }
@keyframes tvrein { from { transform: translateY(2vw); opacity:0; } to { transform:none; opacity:1; } }
.tvbild { position:relative; flex: 0 0 34vw; aspect-ratio: 16/10; border-radius: 1.4vw; overflow:hidden; display:grid; place-items:center; background: linear-gradient(135deg,#FFD60A,#FF9500); }
.tvbild img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
.tvtext { flex:1; min-width:0; display:flex; flex-direction:column; gap:.6vw; }
.tvrtitel { font-size: 2.4vw; font-weight:800; line-height:1.15; }
.tvmeta { font-size: 1.2vw; color: rgba(235,235,245,.7); }
.tvtext ul { margin:0; padding-left: 1.4vw; columns: 2; column-gap: 2vw; font-size: 1.2vw; line-height: 1.5; }
.tvbanner .reihe { justify-content:space-between; }
textarea.eingabe.editor { min-height:8em; font-size:14px; line-height:1.5; }
textarea.eingabe.linkfeld { flex:1; min-height:0; resize:none; overflow-y:hidden; text-overflow:ellipsis; line-height:1.45; white-space:pre-wrap; word-break:break-all; }
textarea.eingabe.linkfeld.auf { min-height:9.5em; resize:vertical; overflow-y:auto; }
textarea.eingabe.linkfeld::placeholder { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.linkreihe { align-items:flex-start; }
.knopf.hilfe { font-weight:700; font-size:16px; }
.linkreihe .klapp { width:40px; height:40px; font-size:17px; line-height:1; flex:none; }
[draggable="true"] { cursor:grab; }
.zieht { opacity:.45; }
.ziel { box-shadow: inset 0 0 0 2px var(--ef-akzent), 0 0 0 3px rgba(10,132,255,.25) !important; }
.leer { margin:auto; color: var(--ef-fein); text-align:center; }
/* Fenster */
.ebene .hg { position:fixed; inset:0; z-index:10; background: rgba(0,0,0,.5); display:grid; place-items:center; padding:16px;
  overscroll-behavior:contain; }
.fenster { width:min(620px, 100%); max-height:90vh; display:flex; flex-direction:column; border-radius:22px; overflow:hidden;
  background: var(--card-background-color, #1c1c1e); color: var(--ef-text); box-shadow: 0 20px 60px rgba(0,0,0,.5); font-family: var(--ef-schrift); }
.fkopf { display:flex; align-items:center; justify-content:space-between; padding:14px 18px; border-bottom:.5px solid var(--ef-linie); font-size:17px; }
.zu { font-size:18px; color: var(--ef-fein); padding:2px 6px; }
.finhalt { overflow:auto; padding:16px 18px 20px; display:flex; flex-direction:column; gap:10px; font-size:14.5px;
  min-height:0; overscroll-behavior:contain; -webkit-overflow-scrolling:touch; }   /* iPad: scrollt im Fenster, nicht die Seite dahinter */
.finhalt > * { flex-shrink:0; }
.finhalt h3 { margin:0; }
.finhalt ul, .finhalt ol { margin:0; padding-left:20px; line-height:1.55; }
.eingabe { box-sizing:border-box; width:100%; flex:1; min-width:0; padding:10px 12px; border-radius:12px; border:1px solid var(--ef-linie);
  background: var(--ef-flaeche); color:inherit; font:inherit; }
textarea.eingabe { resize:vertical; flex:none; min-height:5.5em; }   /* sonst drückt die Spalte das Feld auf einen Strich zusammen */
select.eingabe option, select.eingabe optgroup { color:#1c1c1e; background-color:#fff; }   /* natives Ausklappmenü: immer lesbar */
.liste { display:flex; flex-direction:column; gap:6px; }
.zeile { padding:6px; border-radius:12px; } .zeile:hover { background: var(--ef-flaeche); }
.planzeile { display:grid; grid-template-columns: 130px 1fr; align-items:center; gap:8px; }
.pname { font-size:13px; font-weight:600; text-transform:capitalize; }
.abteilung { font-weight:700; font-size:12px; text-transform:uppercase; letter-spacing:.05em; color: var(--ef-fein); margin-top:6px; }
.posten { padding-left:8px; }
.chips { display:flex; flex-wrap:wrap; gap:6px; }
.chip { padding:6px 11px; border-radius:999px; background: var(--ef-flaeche2); font-size:13.5px; }
.chip.an { background: rgba(48,209,88,.3); }
.filterleiste { display:flex; gap:6px; overflow-x:auto; padding:2px 1px 4px; scrollbar-width:none; -webkit-overflow-scrolling:touch; flex:none; }
.filterleiste::-webkit-scrollbar { display:none; }
.filterchip { flex:none; white-space:nowrap; border:.5px solid var(--ef-glasrand, transparent); color:inherit; cursor:pointer; font:inherit; font-size:13.5px; }
.filterchip.an { background: rgba(10,132,255,.38); border-color: rgba(10,132,255,.7); }
.filterhinweis { min-height:1.2em; opacity:.75; }
.finhalt:has(> .einkaufunten) { padding-bottom:0; }
.einkaufunten { position:sticky; bottom:0; margin:6px -18px 0; padding:10px 18px 14px; z-index:2;
  background: rgba(28,28,30,.97); -webkit-backdrop-filter: blur(20px); backdrop-filter: blur(20px); border-top:.5px solid var(--ef-linie); }
@media (prefers-color-scheme: light) { .einkaufunten { background: rgba(255,255,255,.97); } }
.einkaufunten:empty { display:none; }
.wahltext { display:flex; flex-direction:column; flex:1; min-width:0; }
.wahlfuer { font-size:12px; opacity:.6; text-decoration:none; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.filtertags { display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin:4px 0 8px; }
.filterform { display:flex; flex-direction:column; gap:8px; }
.filterform .adminwahl { flex-wrap:nowrap; } .filterform .adminwahl .klein { flex:1; min-width:0; }
.filtertags:empty { display:none; }
.filterzeile { align-items:center; } .filterzeile .text { flex:1; min-width:0; }
.filterknoepfe { display:grid; grid-template-columns: repeat(4, 40px); gap:4px; flex:none; }
.filterknoepfe .knopf { padding:6px 0; text-align:center; }
.log { margin:0; max-height:220px; overflow:auto; font-size:12px; background: var(--ef-flaeche); padding:8px 10px; border-radius:10px; white-space:pre-wrap; }
.toast { position:fixed; left:50%; bottom:24px; transform:translateX(-50%); z-index:20; padding:10px 16px; font-family: var(--ef-schrift); border-radius:14px; background: rgba(40,40,42,.95); color:#fff; font-size:14px; box-shadow: 0 8px 30px rgba(0,0,0,.4); max-width:90vw; }
.toast.rot { background: rgba(160,30,30,.95); }
.fknoepfe { gap:8px; flex-wrap:nowrap; }
.fbalken { display:flex; flex-direction:column; gap:6px; margin:4px 0 6px; }
.fspur { height:8px; border-radius:999px; background: rgba(120,120,128,.24); overflow:hidden; }
.ffuell { height:100%; width:0; border-radius:inherit; background: linear-gradient(90deg, #0A84FF, #5E5CE6); transition: width .5s linear; }
.fbalken.gruen .ffuell { background: linear-gradient(90deg, #30D158, #34C759); }
.fbalken.rot .ffuell { background: linear-gradient(90deg, #FF453A, #FF375F); }
.ftext { font-size:13px; color: var(--ef-fein); }
.minipille { position:fixed; right:20px; bottom:20px; z-index:15; width:min(300px, calc(100vw - 40px)); box-sizing:border-box; padding:12px 14px;
  border-radius:18px; display:flex; flex-direction:column; gap:6px; background: rgba(40,40,42,.72); color: var(--ef-text, #fff);
  border:.5px solid rgba(255,255,255,.14); box-shadow: 0 10px 34px rgba(0,0,0,.45);
  -webkit-backdrop-filter: blur(30px) saturate(180%); backdrop-filter: blur(30px) saturate(180%); font-family: var(--ef-schrift); font-size:14px; cursor:pointer; }
.minipille .fbalken { margin:0; }
/* ---------- Liquid Glass (wie die anderen Apple-Karten): durchscheinend, Glasrand, Lichtkante.
   Echte Unschärfe nur auf großen Flächen (Karte, Heute-Blase, Fenster) – schont den Fernseher. */
:host { --ef-glas: var(--apple-glanz-top, rgba(255,255,255,.075)); --ef-glas2: color-mix(in srgb, var(--primary-text-color, #fff) 13%, transparent); --ef-glasrand: var(--apple-glas-rand, rgba(255,255,255,.14));
  --ef-glanz: inset 0 1px 0 rgba(255,255,255,.22), inset 0 -1px 0 rgba(0,0,0,.10);
  --ef-schatten: 0 1px 2px rgba(0,0,0,.18), 0 8px 24px rgba(0,0,0,.18);
  --ef-sheen: linear-gradient(180deg, rgba(255,255,255,.12) 0%, rgba(255,255,255,.03) 38%, rgba(255,255,255,0) 60%); }
.karte { -webkit-backdrop-filter: blur(24px) saturate(180%); backdrop-filter: blur(24px) saturate(180%);
  box-shadow: var(--apple-glas-schatten, var(--ha-card-box-shadow, var(--ef-schatten)), inset 0 1px 0 rgba(255,255,255,.10)); }
.eintrag, .detail, .kachel, .vorschlag, .banner, .hinweis, .nichts, .held.frei, .umschalter, .log {
  background-color: var(--ef-glas); background-image: var(--ef-sheen); border:.5px solid var(--ef-glasrand); box-shadow: var(--ef-glanz); }
.eintrag:hover, .kachel:hover { background-color: var(--ef-glas2); }
.eintrag.aktiv { background-color: var(--ef-glas2); box-shadow: var(--ef-glanz), 0 0 0 2px var(--ef-akzent); }
.detail .vorschlag { background-color: color-mix(in srgb, var(--primary-text-color, #fff) 6%, transparent); }
.vorschlag.sieger { box-shadow: var(--ef-glanz), inset 0 0 0 1.5px rgba(48,209,88,.65); }
.banner { background-color: rgba(10,132,255,.16); border-color: rgba(10,132,255,.42); }
.hinweis { background-color: rgba(255,159,10,.16); border-color: rgba(255,159,10,.38); }
.knopf, .stimme, .chip, .seg.an, .zu {
  background-color: var(--ef-glas2); background-image: var(--ef-sheen); border:.5px solid var(--ef-glasrand);
  box-shadow: var(--ef-glanz), 0 1px 3px rgba(0,0,0,.15); }
.knopf:hover, .stimme:hover, .chip:hover { background-color: color-mix(in srgb, var(--primary-text-color, #fff) 20%, transparent); }
.knopf.blau, .stimme.an { background-color: var(--ef-akzent); color:#fff; border-color: rgba(255,255,255,.35);
  background-image: linear-gradient(180deg, rgba(255,255,255,.28), rgba(255,255,255,0) 55%); box-shadow: var(--ef-glanz), 0 4px 14px rgba(10,132,255,.35); }
.knopf.gelb { background-color: rgba(255,159,10,.30); border-color: rgba(255,159,10,.5); }
.finhalt.wischen { align-items:center; gap:12px; overflow:hidden; }
.wzaehler { align-self:stretch; text-align:center; }
.wstapel { position:relative; width:min(360px, 100%); min-height:440px; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:8px; text-align:center; }
.wkarte { position:relative; width:100%; border-radius:24px; overflow:hidden; touch-action:none; user-select:none; cursor:grab;
  background: var(--ef-flaeche2, rgba(44,44,46,.9)); border:.5px solid var(--ef-glasrand, rgba(255,255,255,.14));
  box-shadow: 0 18px 40px rgba(0,0,0,.45); transition: transform .25s ease; }
.wkarte.zieht { transition:none; cursor:grabbing; }
.wkarte.fliegt { transition: transform .3s ease-in, opacity .3s; opacity:0; }
.wbild { position:relative; width:100%; aspect-ratio: 4 / 3; overflow:hidden; display:grid; place-items:center; background: linear-gradient(135deg, #FFD60A, #FF9500); pointer-events:none; }
.wbild img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
.wbild .platzhalter { font-size:64px; opacity:.7; }
.wtext { padding:14px 16px 16px; text-align:left; display:flex; flex-direction:column; gap:4px; }
.wtag { font-size:12.5px; font-weight:700; letter-spacing:.06em; text-transform:uppercase; color: var(--ef-heute); }
.wtitel { font-size:21px; font-weight:700; line-height:1.2; }
.wmarke { position:absolute; top:18px; font-size:54px; opacity:0; transition: opacity .12s; pointer-events:none; filter: drop-shadow(0 4px 10px rgba(0,0,0,.5)); }
.wmarke.ja { left:18px; } .wmarke.nein { right:18px; } .wmarke.top { left:50%; transform:translateX(-50%); }
.wknoepfe { display:flex; gap:18px; align-items:center; justify-content:center; flex-wrap:wrap; }
.wknopf { width:62px; height:62px; border-radius:50%; display:grid; place-items:center; font-size:27px; cursor:pointer;
  background: rgba(120,120,128,.22); border:.5px solid rgba(255,255,255,.18); box-shadow: 0 6px 18px rgba(0,0,0,.3); transition: transform .12s; }
.wknopf:active { transform: scale(.92); }
.wknopf.ja { background: rgba(48,209,88,.28); } .wknopf.nein { background: rgba(255,69,58,.26); } .wknopf.top { width:50px; height:50px; font-size:22px; background: rgba(255,214,10,.24); }
.whilfe { text-align:center; }
.wfertig { font-size:64px; }
.hg.oben { z-index:12; }
.sbild { margin: 6px 0 10px; border-radius:16px; overflow:hidden; max-width:100%; width:fit-content; background: var(--ef-flaeche2); }
.sbild img { display:block; max-width:100%; max-height:min(42vh, 420px); width:auto; height:auto; object-fit:contain; }
.sbild.rezeptfoto img { max-height:min(30vh, 300px); }
.sbild.klein { margin:6px 0 4px; border-radius:10px; }
.sbild.klein img { max-height:140px; }
.leer.zu { display:flex; flex-direction:column; align-items:center; gap:8px; text-align:center; }
.zusymbol { font-size:46px; }
.schluesselneu { display:flex; flex-direction:column; gap:10px; }
.schluesselfeld { font-family: ui-monospace, Menlo, Consolas, monospace; font-size:13px; }
.einstzeile { display:flex; align-items:center; justify-content:space-between; gap:12px; padding:6px 0; flex-wrap:wrap; }
.einsttext { flex:1 1 220px; min-width:200px; font-size:14px; }
.einstzeile .eingabe { flex:1 1 220px; }
.einstzeile .eingabe.zahl { flex:0 0 110px; }
.einstliste { min-height:3em !important; }
.schalter { width:46px; height:26px; accent-color: var(--ef-akzent); }
.sterne { display:inline-flex; gap:2px; }
.stern { font-size:22px; line-height:1; padding:2px 3px; color: var(--ef-fein); cursor:pointer; }
.stern.an { color:#FFD60A; }
.bewerten { align-items:center; gap:10px; margin-top:6px; }
.wk.sprachwahl { font-weight:700; font-size:12px; letter-spacing:.04em; min-width:34px; -webkit-appearance:none; appearance:none; text-align:center; text-align-last:center; cursor:pointer; color:inherit; font-family:inherit; }
.wk.sprachwahl option { color:#111; background:#fff; font-weight:500; text-align:left; }
.einstzeile.breit { flex-wrap:wrap; } .einstzeile.breit .einsttext { flex-basis:100%; }
.handyliste { display:flex; flex-direction:column; gap:6px; width:100%; }
.handyzeile { display:flex; align-items:center; justify-content:space-between; gap:10px; }
.handyzeile select, .auswahlfeld { max-width:60%; width:auto; }
.mealie { display:flex; flex-direction:column; gap:8px; }
.zutatliste { display:flex; flex-direction:column; gap:6px; margin:6px 0; }
.zutatzeile { display:flex; align-items:center; gap:6px; }
.zutatzeile .eingabe { flex:1; }
.zutatzeile .gweg { background:none; border:0; color:var(--ef-fein, #999); font-size:16px; cursor:pointer; padding:4px 8px; }
.editorhilfe { margin:-2px 0 6px; opacity:.8; }
.einstufung { gap:6px; flex-wrap:wrap; margin:6px 0; align-items:center; }
.menuezeile { font-size:12px; opacity:.75; margin-top:2px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.menue { margin:10px 0 6px; } .menue h4 { margin:0 0 6px; }
.menue .gang { display:flex; align-items:center; gap:8px; padding:6px 10px; margin:4px 0; border-radius:12px; background:var(--ef-flaeche, rgba(127,127,127,.12)); }
.menue .gname { flex:1; text-align:left; background:none; border:0; color:inherit; font:inherit; padding:0; cursor:pointer; }
.menue span.gname { cursor:default; }
.menue .gweg { background:none; border:0; color:var(--ef-fein, #999); font-size:15px; cursor:pointer; padding:2px 6px; }
.gangknoepfe { gap:6px; flex-wrap:wrap; margin-top:6px; }
.gangliste { display:flex; flex-direction:column; gap:6px; margin-top:10px; max-height:55vh; overflow:auto; }
.gangtreffer { display:flex; align-items:center; gap:10px; text-align:left; padding:6px; border-radius:12px; border:0; background:rgba(127,127,127,.10); color:inherit; font:inherit; cursor:pointer; }
.gangtreffer.passt { background:rgba(10,132,255,.14); }
.gangtreffer .mini { width:44px; height:44px; flex:none; }
.einstufung select.eingabe { width:auto; padding:4px 8px; }
.warnung { font-size:12.5px; color:#FF9F0A; margin-top:2px; }
li.allergie { color:#FF6961; font-weight:600; } li.magnicht { color: var(--ef-fein); }
li .marke { font-size:12px; font-weight:500; }
.doppelt { border:.5px solid var(--ef-linie); border-radius:14px; padding:8px 10px; margin-bottom:10px; display:flex; flex-direction:column; gap:4px; }
.knopf.klein { padding:4px 10px; font-size:12.5px; }
.knopf.fest.an { background-color: rgba(255,159,10,.30); border-color: rgba(255,159,10,.55); }
.adminwahl { align-items:center; gap:8px; }
.knopf.rot { background-color: rgba(255,69,58,.32); border-color: rgba(255,69,58,.55); color:#fff; }
.chip.an { background-color: rgba(48,209,88,.32); border-color: rgba(48,209,88,.55); }
.seg { border:.5px solid transparent; }
.zu { border-radius:999px; width:30px; height:30px; display:grid; place-items:center; padding:0; font-size:15px; }
.eingabe { background: rgba(255,255,255,.06); border:.5px solid var(--ef-glasrand); box-shadow: inset 0 1px 2px rgba(0,0,0,.15); }
/* Heute-Kachel: Text in einer schwebenden Glasblase über dem Bild */
.held { box-shadow: var(--ef-schatten); border:.5px solid var(--ef-glasrand); }
.held:not(.frei) .ueber { margin:10px; width:calc(100% - 20px); box-sizing:border-box; padding:12px 16px 14px; border-radius:18px;
  background: rgba(20,20,22,.32); background-image: var(--ef-sheen); border:.5px solid rgba(255,255,255,.22);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.28), 0 8px 24px rgba(0,0,0,.25);
  -webkit-backdrop-filter: blur(18px) saturate(180%); backdrop-filter: blur(18px) saturate(180%); }
.held.aktiv { box-shadow: var(--ef-schatten), 0 0 0 3px var(--ef-akzent); }
.held:not(.frei) .heldtag b { color:#FFD27A; text-shadow: 0 1px 6px rgba(0,0,0,.35); }
.bild, .mini, .detailbild, .kachelbild { box-shadow: inset 0 0 0 .5px rgba(255,255,255,.25); }
/* Fenster: Glas */
.ebene .hg { -webkit-backdrop-filter: blur(6px); backdrop-filter: blur(6px); background: rgba(0,0,0,.35); }
.fenster { background: var(--apple-glas-hg, var(--ha-card-background, var(--card-background-color, rgba(28,28,30,.72))));
  -webkit-backdrop-filter: blur(30px) saturate(180%); backdrop-filter: blur(30px) saturate(180%);
  border:.5px solid var(--ef-glasrand); box-shadow: inset 0 1px 0 rgba(255,255,255,.14), 0 24px 70px rgba(0,0,0,.45); border-radius:28px; }
.toast { -webkit-backdrop-filter: blur(20px) saturate(180%); backdrop-filter: blur(20px) saturate(180%); background: rgba(40,40,42,.72);
  border:.5px solid rgba(255,255,255,.18); box-shadow: inset 0 1px 0 rgba(255,255,255,.18), 0 10px 30px rgba(0,0,0,.35); border-radius:999px; }
.toast.rot { background: rgba(160,30,30,.78); }

/* ---------- Vorrat (neu): Überblick, Bald-Regal, Abteilungs-Regale mit Glaskacheln ---------- */
.vr { display:flex; flex-direction:column; gap:14px; }
.vr-kopf { display:grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap:12px; }
.vr-zahl { all:unset; box-sizing:border-box; cursor:pointer; padding:14px 16px; border-radius:20px; display:flex; flex-direction:column; gap:2px;
  background-color: var(--ef-glas); background-image: linear-gradient(160deg, color-mix(in srgb, var(--vf) 26%, transparent), transparent 70%), var(--ef-sheen);
  border:.5px solid var(--ef-glasrand); box-shadow: var(--ef-glanz), var(--ef-schatten); transition: transform .15s, box-shadow .2s; }
.vr-zahl b { font-size:34px; font-weight:800; line-height:1; color: var(--vf); letter-spacing:-.02em; }
.vr-zahl span { font-size:13px; color: var(--ef-fein); }
.vr-zahl:active { transform: scale(.97); }
.vr-zahl.an { box-shadow: var(--ef-glanz), 0 0 0 2px var(--vf), var(--ef-schatten); }
.vr-aktionen { display:grid; grid-template-columns: 2fr 1fr 1fr; gap:10px; }
.vr-scan, .vr-neben { all:unset; box-sizing:border-box; cursor:pointer; border-radius:18px; border:.5px solid var(--ef-glasrand); transition: transform .12s; }
.vr-scan:active, .vr-neben:active { transform: scale(.97); }
.vr-scan { display:flex; align-items:center; gap:12px; padding:12px 16px; color:#fff;
  background: linear-gradient(135deg, #0A84FF, #5E5CE6); background-image: linear-gradient(180deg, rgba(255,255,255,.28), rgba(255,255,255,0) 55%), linear-gradient(135deg, #0A84FF, #5E5CE6);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.45), 0 8px 22px rgba(10,132,255,.35); }
.vr-ic { font-size:26px; width:44px; height:44px; border-radius:14px; display:grid; place-items:center; background: rgba(255,255,255,.2); box-shadow: inset 0 1px 0 rgba(255,255,255,.4); }
.vr-tx { display:flex; flex-direction:column; min-width:0; } .vr-tx b { font-size:16px; } .vr-tx small { font-size:12px; opacity:.85; }
.vr-neben { display:grid; place-items:center; padding:12px; font-size:14px; font-weight:600; text-align:center;
  background-color: var(--ef-glas2); background-image: var(--ef-sheen); box-shadow: var(--ef-glanz); }
.vr-hinweis { display:flex; flex-direction:column; gap:8px; padding:14px 16px; border-radius:18px; background-color: rgba(255,159,10,.14); border:.5px solid rgba(255,159,10,.45); box-shadow: var(--ef-glanz); }
.vr-titel { font-size:17px; font-weight:700; margin:4px 2px -4px; }
.vr-bald { display:grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap:10px; }
.vr-baldk { all:unset; box-sizing:border-box; cursor:pointer; padding:12px; border-radius:18px; display:flex; flex-direction:column; gap:4px;
  background-color: var(--ef-glas); background-image: linear-gradient(180deg, color-mix(in srgb, var(--vf) 22%, transparent), transparent 75%), var(--ef-sheen);
  border:.5px solid color-mix(in srgb, var(--vf) 55%, transparent); box-shadow: var(--ef-glanz), var(--ef-schatten); }
.vr-baldk b { width:38px; height:38px; border-radius:50%; display:grid; place-items:center; font-size:18px; color:#fff; background: var(--vf);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.45), 0 4px 12px color-mix(in srgb, var(--vf) 45%, transparent); }
.vr-bn { font-size:14.5px; font-weight:650; line-height:1.2; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; }
.vr-baldk small { font-size:12px; color: var(--ef-fein); }
.vr-suche { width:100%; box-sizing:border-box; border-radius:14px; padding:11px 14px; }
.vr-regale { display:flex; flex-direction:column; gap:16px; }
.vr-regal { display:flex; flex-direction:column; gap:10px; }
.vr-rkopf { display:flex; align-items:center; gap:8px; } .vr-rkopf b { font-size:16px; } .vr-rkopf .klein { margin-left:auto; }
.vr-ric { width:30px; height:30px; border-radius:10px; display:grid; place-items:center; font-size:17px; background-color: var(--ef-glas2); box-shadow: var(--ef-glanz); }
.vr-raster { display:grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap:10px; }
.vr-k { position:relative; padding:12px 12px 10px; border-radius:18px; display:flex; flex-direction:column; gap:6px; overflow:hidden;
  background-color: var(--ef-glas); background-image: var(--ef-sheen); border:.5px solid var(--ef-glasrand); box-shadow: var(--ef-glanz), 0 1px 3px rgba(0,0,0,.12); }
.vr-k.knapp { border-color: rgba(255,69,58,.6); box-shadow: var(--ef-glanz), 0 0 0 1px rgba(255,69,58,.35); }
.vr-k.leer { opacity:.6; }
.vr-koben { display:flex; flex-direction:column; align-items:flex-start; gap:4px; padding-right:62px; min-height:22px; }
.vr-kname { font-size:14.5px; font-weight:650; line-height:1.25; min-width:0; max-width:100%; overflow-wrap:break-word; -webkit-hyphens:auto; hyphens:auto; }
.vr-marke { font-size:10.5px; font-weight:700; padding:2px 7px; border-radius:999px; background:#FF453A; color:#fff; white-space:nowrap; }
.vr-menge { font-size:20px; font-weight:750; letter-spacing:-.01em; } .vr-menge small { font-size:12px; font-weight:500; color: var(--ef-fein); }
.vr-halt { height:6px; border-radius:3px; background: color-mix(in srgb, var(--ef-text) 12%, transparent); overflow:hidden; }
.vr-halt i { display:block; height:100%; border-radius:3px; background: var(--vf); box-shadow: 0 0 10px color-mix(in srgb, var(--vf) 60%, transparent); transition: width .6s ease; }
.vr-kunten { display:flex; justify-content:space-between; gap:6px; flex-wrap:wrap; }
.vr-kn { position:absolute; top:8px; right:8px; display:flex; gap:6px; }
.vr-rund { all:unset; cursor:pointer; width:28px; height:28px; border-radius:50%; display:grid; place-items:center; font-size:17px; font-weight:700;
  background-color: var(--ef-glas2); border:.5px solid var(--ef-glasrand); box-shadow: var(--ef-glanz); transition: transform .12s; }
.vr-rund:active { transform: scale(.9); }
.vr-mind { font-size:13px; }
.vr-leer { display:flex; flex-direction:column; align-items:center; gap:8px; text-align:center; padding:34px 16px; border-radius:22px;
  background-color: var(--ef-glas); background-image: var(--ef-sheen); border:.5px solid var(--ef-glasrand); }
.vr-leerbild { font-size:54px; }
@media (max-width: 640px) { .vr-aktionen { grid-template-columns: 1fr 1fr; } .vr-scan { grid-column: 1 / -1; } .vr-zahl b { font-size:28px; } .vr-raster { grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); } }
@media (max-width: 520px) { .heldname { font-size:21px; } .planzeile { grid-template-columns: 1fr; } }
/* ====================== Neugestaltung 2.0 – Liquid Glass ====================== */
.karte { gap:16px; padding:20px; }
.kopf { padding:2px 2px 0; gap:14px; }
.kopflinks { display:flex; align-items:center; gap:14px; flex-wrap:wrap; }
.titel { font-size:30px; font-weight:800; letter-spacing:-.025em; }
.umschalter { padding:3px; border-radius:999px; background-color: color-mix(in srgb, var(--ef-text) 8%, transparent); background-image:none;
  border:.5px solid var(--ef-glasrand); box-shadow: inset 0 1px 2px rgba(0,0,0,.12); }
.seg { padding:7px 16px; font-size:14px; }
.seg.an { color: var(--ef-text); background-color: color-mix(in srgb, var(--ef-text) 16%, transparent); background-image: var(--ef-sheen);
  box-shadow: var(--ef-glanz), 0 2px 8px rgba(0,0,0,.18); }
.leiste { align-items:center; gap:8px; }
.werkzeug { display:inline-flex; align-items:center; gap:2px; padding:4px; border-radius:999px;
  background-color: var(--ef-glas); background-image: var(--ef-sheen); border:.5px solid var(--ef-glasrand); box-shadow: var(--ef-glanz), var(--ef-schatten); }
.wk { all:unset; cursor:pointer; padding:8px 14px; border-radius:999px; font-size:14px; font-weight:600; white-space:nowrap; transition: background .15s, transform .12s; }
.wk:hover { background-color: color-mix(in srgb, var(--ef-text) 12%, transparent); }
.wk:active { transform: scale(.95); }
.wk.rund { width:34px; height:34px; padding:0; display:grid; place-items:center; }
.leiste > .knopf { padding:10px 16px; }
.zeitleiste { padding:6px; border-radius:999px; width:fit-content; max-width:100%;
  background-color: var(--ef-glas); background-image: var(--ef-sheen); border:.5px solid var(--ef-glasrand); box-shadow: var(--ef-glanz); }
.zeittext { font-weight:700; padding:0 6px; }
/* Tage */
.spalte { gap:10px; }
.eintrag.neu { grid-template-columns: auto auto 1fr auto; gap:14px; padding:10px 16px 10px 10px; border-radius:22px;
  box-shadow: var(--ef-glanz), 0 2px 10px rgba(0,0,0,.12); }
.eintrag.neu.frei { grid-template-columns: auto 1fr auto; padding:10px 16px 10px 10px; }
.eintrag.neu .bild { width:76px; height:76px; border-radius:16px; }
.eintrag.neu .name { font-size:16.5px; font-weight:700; line-height:1.25; }
.eintrag.neu .text { display:flex; flex-direction:column; gap:7px; min-width:0; }
.eintrag.neu .nix { font-weight:650; color: var(--ef-fein); }
.eintrag.neu .pfeil { font-size:20px; color: var(--ef-fein); }
.eintrag.neu .pfeil.plus { width:34px; height:34px; border-radius:50%; display:grid; place-items:center; font-size:18px; color: var(--ef-akzent);
  background-color: color-mix(in srgb, var(--ef-akzent) 16%, transparent); }
.plakette { width:52px; height:58px; border-radius:16px; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:1px;
  background-color: color-mix(in srgb, var(--ef-text) 8%, transparent); border:.5px solid var(--ef-glasrand); box-shadow: var(--ef-glanz); }
.plakette span { font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:.04em; color: var(--ef-fein); }
.plakette b { font-size:22px; font-weight:800; line-height:1; letter-spacing:-.02em; }
.plakette.heute { background: linear-gradient(160deg, #FF9F0A, #FF375F); color:#fff; border-color: rgba(255,255,255,.35); box-shadow: inset 0 1px 0 rgba(255,255,255,.4), 0 4px 14px rgba(255,55,95,.35); }
.plakette.heute span { color: rgba(255,255,255,.9); }
.unten { display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
.statuschip, .zahlchip { font-size:12px; font-weight:700; padding:3px 9px; border-radius:999px; white-space:nowrap; border:.5px solid transparent; }
.statuschip.gruen { background: rgba(48,209,88,.20); color:#30D158; border-color: rgba(48,209,88,.35); }
.statuschip.blau { background: rgba(10,132,255,.20); color:#409CFF; border-color: rgba(10,132,255,.35); }
.statuschip.orange { background: rgba(255,159,10,.20); color:#FF9F0A; border-color: rgba(255,159,10,.35); }
.statuschip.lila { background: rgba(191,90,242,.20); color:#BF5AF2; border-color: rgba(191,90,242,.35); }
.statuschip.rot { background: rgba(255,69,58,.20); color:#FF453A; border-color: rgba(255,69,58,.35); }
.statuschip.grau, .zahlchip { background: color-mix(in srgb, var(--ef-text) 10%, transparent); color: var(--ef-fein); }
.avatare { display:inline-flex; }
.avatare i { font-style:normal; width:22px; height:22px; border-radius:50%; display:grid; place-items:center; font-size:11px; font-weight:800; color:#fff;
  margin-left:-6px; border:2px solid color-mix(in srgb, var(--ef-text) 25%, transparent); box-shadow: 0 1px 3px rgba(0,0,0,.25); position:relative; }
.avatare i:first-child { margin-left:0; }
.avatare i.stern::after { content:"⭐"; position:absolute; font-size:9px; right:-5px; top:-6px; }
/* Heute groß */
.held { border-radius:26px; min-height:240px; }
.held:not(.frei) .ueber { border-radius:20px; padding:14px 18px 16px; }
.held .unten { margin-top:8px; }
.held .statuschip.grau, .held .zahlchip { color: rgba(255,255,255,.85); background: rgba(255,255,255,.18); }
.held .statuschip:not(.grau) { background: rgba(0,0,0,.62); -webkit-backdrop-filter: blur(6px); backdrop-filter: blur(6px); }
.held .statuschip.gruen { color:#5BE584; } .held .statuschip.blau { color:#7AB8FF; } .held .statuschip.lila { color:#D69BFF; } .held .statuschip.orange { color:#FFC25C; } .held .statuschip.rot { color:#FF7A70; }
.fenster.breitfenster { width:min(880px, 96vw); max-width:96vw; }
.einstfenster .einstzeile { gap:12px; } .einstfenster .einstzeile > .einsttext { flex:1; min-width:0; }
.personwahl { display:flex; flex-wrap:wrap; gap:6px; justify-content:flex-end; max-width:60%; }
.personwahl .seg { min-height:34px; }
.einstnav { display:flex; flex-wrap:wrap; gap:6px; margin:2px 0 12px; }
.einstkat { border:0; border-radius:999px; padding:7px 13px; font:inherit; font-size:13.5px; font-weight:600; cursor:pointer;
  background: color-mix(in srgb, var(--ef-text) 8%, transparent); color: var(--ef-text); min-height:36px; }
.einstkat.an { background: var(--ef-akzent, #0A84FF); color:#fff; }
.einstgruppe { display:flex; flex-direction:column; gap:2px; }
.einststatus { min-height:18px; margin:6px 0; color: var(--ef-fein); }
.lzhilfe { margin:8px 0; } .lzhilfe summary { cursor:pointer; font-weight:600; margin-bottom:6px; }
.sprachbox { display:flex; flex-direction:column; gap:8px; } .einstmehr > summary { cursor:pointer; padding:4px 0; } .einstmehr[open] { display:flex; flex-direction:column; gap:8px; } .sprachbox .reihe { align-items:center; gap:8px; flex-wrap:wrap; }
.eingabe.kurz { width:170px; flex:none; }
.personwahl .seg { border:1px solid color-mix(in srgb, var(--ef-text) 22%, transparent); border-radius:999px; padding:5px 12px; }
.personwahl .seg.an { border-color: transparent; }
.uebzeile textarea.eingabe { min-height:0; padding:6px 10px; }
.einrichtinhalt { min-height:340px; }
@media (max-width: 600px) {
  .einstnav { flex-wrap:nowrap; overflow-x:auto; scrollbar-width:none; padding-bottom:4px; margin-left:-2px; }
  .einstnav::-webkit-scrollbar { display:none; }
  .einstkat { flex:none; }
  .einstfenster .einstzeile:has(.personwahl), .einstfenster .einstzeile:has(.handyliste) { flex-wrap:wrap; }
  .personwahl { max-width:100%; width:100%; justify-content:flex-start; }
  .einrichtinhalt { min-height:0; }
}
.uebliste { display:flex; flex-direction:column; gap:8px; margin:8px 0; max-height:55vh; overflow:auto; }
.uebzeile { display:flex; flex-direction:column; gap:3px; padding:8px; border-radius:12px; background: color-mix(in srgb, var(--ef-text) 5%, transparent); }
.uebzeile.hand { box-shadow: inset 3px 0 0 var(--ef-akzent, #0A84FF); }
.klein.rot { color:#FF6B60; } .klein.gruen { color:#30D158; }
.uebquelle { opacity:.75; }

.schrittpunkte { display:flex; flex-wrap:wrap; gap:6px; margin-bottom:12px; }
.schrittpunkte .punkt { font-size:12.5px; padding:4px 10px; border-radius:999px; background: color-mix(in srgb, var(--ef-text) 7%, transparent); opacity:.65; }
.schrittpunkte .punkt.an { background: var(--ef-akzent, #0A84FF); color:#fff; opacity:1; }
.schrittpunkte .punkt.fertig { opacity:.9; }
.einrichtinhalt p { margin:4px 0 10px; line-height:1.45; }
.einrichtknoepfe { justify-content:flex-end; gap:8px; }
.personenliste { display:flex; flex-direction:column; gap:6px; margin:6px 0; }
.personzeile { display:flex; align-items:center; gap:10px; padding:6px 10px; border-radius:12px; background: color-mix(in srgb, var(--ef-text) 5%, transparent); }
.personzeile .pname { flex:1; font-weight:600; }
.anbieterliste { display:flex; flex-direction:column; gap:8px; width:100%; }
.anbieter { display:flex; flex-direction:column; gap:6px; padding:10px; border-radius:14px; background: color-mix(in srgb, var(--ef-text) 6%, transparent); }
.anbieterkopf { display:flex; gap:6px; align-items:center; } .anbieterkopf select { flex:1; min-width:0; }
.anbieternr { width:24px; height:24px; border-radius:50%; display:grid; place-items:center; font-size:12px; font-weight:700;
  background: color-mix(in srgb, var(--ef-text) 12%, transparent); flex:none; }
.anbieterfelder { display:grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap:6px; }
.hakibox { display:flex; flex-direction:column; gap:4px; flex:1; min-width:0; max-width:60%; } .hakihinweis { opacity:.85; }
.hakibox .auswahlfeld { flex:none; width:100%; }
.anbieterplus { align-self:flex-start; width:auto; min-height:36px; }
.anbieterkopf .knopf { min-width:36px; min-height:36px; }
.einstzeile.breit { flex-wrap:wrap; } .einstzeile.breit > .anbieterliste { flex-basis:100%; }
.aktliste { display:flex; flex-direction:column; gap:10px; margin:6px 0 10px; }
.aktzeile { display:flex; flex-direction:column; gap:8px; padding:10px; border-radius:14px; background: color-mix(in srgb, var(--ef-text) 6%, transparent); }
.aktoben { display:flex; align-items:center; gap:6px; } .aktoben .aktname { flex:1; min-width:0; }
.aktemoji { width:52px; flex:none; text-align:center; font-size:18px; }
.aktunten { display:flex; flex-wrap:wrap; align-items:center; gap:6px 8px; }
.akthaeufig { width:auto; min-width:170px; }
.akttage { flex-wrap:wrap; gap:4px; } .akttage .seg { padding:4px 9px; min-height:32px; min-width:40px; }
.aktoben .knopf, .aktliste + .reihe .knopf { min-height:32px; min-width:32px; }
.zeitleiste .knopf.rund { min-width:32px; min-height:32px; }
.aktwahl { flex-wrap:wrap; gap:6px; margin:6px 0; }
.zutatliste + .knopf.klein { align-self:flex-start; width:auto; }
@media (max-width: 520px) { .knopf.klein { min-height:36px; padding:6px 12px; } .zeitleiste .knopf.rund { min-width:40px; min-height:40px; } }
.heldname { font-size:26px; letter-spacing:-.015em; }
.g-gross .heldname { font-size:32px; }
/* Detail rechts */
.detail { border-radius:26px; padding:16px; gap:12px; }
.detailbild { border-radius:20px; overflow:hidden; box-shadow: 0 10px 30px rgba(0,0,0,.28); }
.detailname { font-size:24px; font-weight:800; letter-spacing:-.015em; line-height:1.2; }
.zutaten ul { align-self:stretch; width:100%; box-sizing:border-box; margin:0; display:grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap:6px 14px; padding:0; list-style:none; }
.zutaten li.zgruppe { grid-column:1 / -1; background:none; padding:6px 2px 0; font-weight:700; }
.zutaten li { padding:7px 10px; border-radius:12px; background-color: color-mix(in srgb, var(--ef-text) 6%, transparent); font-size:14px; }
.vorschlag { border-radius:20px; }
.stimmen { gap:6px; }
.stimme { padding:7px 14px; border-radius:999px; font-weight:700; }
.knopf { border-radius:999px; }
.knopf.breit { border-radius:16px; padding:12px 16px; }
.hinweis, .banner { border-radius:18px; padding:12px 16px; }
@media (max-width: 520px) {
  .titel { font-size:24px; } .karte { padding:14px; }
  /* Handy: Datumsplakette bleibt sichtbar (vorher ausgeblendet – man sah nicht mehr, welcher Tag welcher ist), alles etwas kompakter */
  .eintrag.neu { grid-template-columns: auto auto 1fr auto; gap:10px; padding:8px 12px 8px 8px; }
  .eintrag.neu.frei { grid-template-columns: auto 1fr auto; }
  .eintrag.neu .plakette { width:42px; height:50px; border-radius:13px; }
  .eintrag.neu .plakette span { font-size:10px; } .eintrag.neu .plakette b { font-size:19px; }
  .eintrag.neu .bild { width:62px; height:62px; border-radius:14px; }
  .eintrag.neu .name { font-size:15.5px; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; }
  .eintrag.neu:not(.frei) { min-height:104px; box-sizing:border-box; align-items:center; }   /* alle Tage gleich hoch */
  .eintrag.neu .unten { gap:6px; }
  .eintrag.neu .statuschip, .eintrag.neu .zahlchip { font-size:11px; padding:2px 7px; }
  .eintrag.neu .avatare i { width:20px; height:20px; font-size:10px; }
  .eintrag.neu .unten .meta { flex-basis:100%; font-size:12px; }   /* „wartet auf …“ in eigener Zeile */
  .werkzeug { flex-wrap:wrap; border-radius:22px; }
  /* Handy (1.20.8): Leiste, Zeitraum und Umschalter volle Breite und gleich breit – nichts bricht mehr um */
  .kopf { align-self:stretch; } .kopf > .leiste, .kopf > .kopflinks { width:100%; }
  .kopflinks > .umschalter { display:flex; flex:1 1 100%; box-sizing:border-box; } .kopflinks > .umschalter .seg { flex:1; text-align:center; }
  .zeitleiste { width:100%; box-sizing:border-box; border-radius:22px; gap:6px; }
  .zeitleiste .zeittext { flex:1; min-width:0; }
  .zeitleiste .umschalter { flex-basis:100%; display:flex; box-sizing:border-box; }
  .zeitleiste .umschalter .seg { flex:1; padding:7px 4px; white-space:nowrap; text-align:center; }
}

/* ---------- Glasleiste oben (1.20.1): ein Werkstück mit Gruppen, Linien-Symbole, getönte Hauptaktionen ---------- */
.werkzeug { gap:0; padding:5px; }
.wkgruppe { display:flex; align-items:center; gap:2px; }
.wkgruppe + .wkgruppe { margin-left:6px; padding-left:6px; border-left:1px solid color-mix(in srgb, var(--ef-text) 14%, transparent); }
.wk { display:inline-flex; align-items:center; gap:7px; padding:8px 13px; font-size:14px; font-weight:600; color: var(--ef-text); }
.wk .ik { width:18px; height:18px; display:inline-grid; place-items:center; flex:none; }
.wk .ik svg { width:18px; height:18px; }
.wk.rund { width:36px; height:36px; padding:0; justify-content:center; }
.wk.rund .ik, .wk.rund .ik svg { width:19px; height:19px; }
.wk.blau, .wk.rot, .wk.lila, .wk.gruen, .wk.orange { --wf: var(--ef-akzent); }
.wk.rot { --wf:#FF453A; } .wk.lila { --wf:#BF5AF2; } .wk.gruen { --wf:#30D158; } .wk.orange { --wf:#FF9F0A; }
.wk.blau .ik, .wk.rot .ik, .wk.lila .ik, .wk.gruen .ik, .wk.orange .ik { color: var(--wf); }
.wk.blau, .wk.rot { background-color: color-mix(in srgb, var(--wf) 20%, transparent); box-shadow: inset 0 0 0 .5px color-mix(in srgb, var(--wf) 55%, transparent), inset 0 1px 0 rgba(255,255,255,.18); }
.wk.blau:hover, .wk.rot:hover { background-color: color-mix(in srgb, var(--wf) 30%, transparent); }
.leiste { justify-content:flex-end; }
@media (max-width: 520px) {   /* Handy: Glasleiste in einer Zeile über die volle Breite */
  .werkzeug { flex-wrap:nowrap; width:100%; max-width:100%; box-sizing:border-box; justify-content:space-between; overflow-x:auto; scrollbar-width:none; }
  .wk.rund { width:32px; height:32px; }
  .wkgruppe { flex:1; justify-content:space-around; }
  .wkgruppe + .wkgruppe { margin-left:3px; padding-left:3px; }
}

/* ---------- Rezepte (1.20.1): Bildkarten mit schwebenden Glas-Schildern ---------- */
.raster { grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap:14px; }
.kachel.neu { position:relative; padding:0; gap:0; border-radius:22px; overflow:hidden; box-shadow: var(--ef-glanz), var(--ef-schatten); }
.kachel.neu .kachelknopf { gap:4px; padding-bottom:12px; }
.kachel.neu .kachelbild { border-radius:0; aspect-ratio: 4 / 3; }
.kachel.neu .kname { padding:10px 12px 0; font-size:15px; font-weight:700; line-height:1.25; }
.kachel.neu .meta { padding:0 12px; }
.kstern, .kzeit { position:absolute; bottom:8px; z-index:1; font-size:12px; font-weight:700; padding:4px 9px; border-radius:999px; color:#fff;
  background: rgba(20,20,24,.38); border:.5px solid rgba(255,255,255,.3); -webkit-backdrop-filter: blur(12px) saturate(180%); backdrop-filter: blur(12px) saturate(180%); }
.kstern { left:8px; color:#FFD60A; } .kzeit { right:8px; }
.kplus { all:unset; cursor:pointer; position:absolute; top:8px; right:8px; z-index:2; width:34px; height:34px; border-radius:50%; display:grid; place-items:center; color:#fff;
  background: rgba(20,20,24,.38); border:.5px solid rgba(255,255,255,.35); box-shadow: inset 0 1px 0 rgba(255,255,255,.3), 0 4px 12px rgba(0,0,0,.25);
  -webkit-backdrop-filter: blur(12px) saturate(180%); backdrop-filter: blur(12px) saturate(180%); transition: transform .12s, background .15s; }
.kplus:hover { background: var(--ef-akzent); } .kplus:active { transform: scale(.9); }
.kplus .ik svg { width:18px; height:18px; }
.rezeptseite > .reihe .eingabe { border-radius:999px; padding:11px 16px; }
/* ---------- Fenster (1.20.1): Glas-Blatt mit großem Titel ---------- */
.ebene .hg { background: rgba(0,0,0,.22); -webkit-backdrop-filter: blur(4px); backdrop-filter: blur(4px); }
.fenster { border-radius:30px; border:.5px solid var(--ef-glasrand); box-shadow: var(--apple-glas-schatten, 0 30px 80px rgba(0,0,0,.45)), 0 30px 80px rgba(0,0,0,.35); }
.fkopf { padding:18px 20px 12px; border-bottom:0; font-size:21px; letter-spacing:-.01em; }
.fkopf b { font-weight:800; }
.fknoepfe .zu { width:32px; height:32px; border-radius:50%; font-size:14px; background-color: color-mix(in srgb, var(--ef-text) 12%, transparent); background-image:none; border:0; }
.finhalt { padding:6px 20px 22px; gap:12px; }
.liste { gap:8px; }
.zeile { padding:10px 12px; border-radius:16px; background-color: var(--ef-glas); background-image: var(--ef-sheen); border:.5px solid var(--ef-glasrand); box-shadow: var(--ef-glanz); }
.zeile:hover { background-color: var(--ef-glas2); }
.eingabe { border-radius:14px; padding:11px 14px; background: color-mix(in srgb, var(--ef-text) 6%, transparent); }
.eingabe:focus { outline:none; box-shadow: 0 0 0 3px color-mix(in srgb, var(--ef-akzent) 40%, transparent); border-color: var(--ef-akzent); }
.chip { border-radius:999px; padding:7px 13px; }
.toast { border-radius:999px; padding:12px 20px; border:.5px solid var(--ef-glasrand); box-shadow: 0 10px 30px rgba(0,0,0,.3); }

/* ---------- Fenster-Inhalte (1.20.3): Rezept, Einkauf, Auswahl ---------- */
.fenster:has(.bildplatz) { width:min(880px, 100%); }
.bildplatz .detailbild { border-radius:22px; aspect-ratio: 16 / 9; height:auto; box-shadow: 0 12px 34px rgba(0,0,0,.3); }
.finhalt h4 { margin:8px 2px 0; font-size:17px; font-weight:800; letter-spacing:-.01em; }
.zkopf { align-items:center; justify-content:space-between; }
.zkopf h4 { margin:0; }
.zkopf + ul { list-style:none; padding:0; margin:0; display:grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap:6px 10px; line-height:1.35; }
.zkopf + ul li { padding:8px 12px; border-radius:12px; background-color: color-mix(in srgb, var(--ef-text) 6%, transparent); }
.zkopf + ul li.zgruppe { grid-column: 1 / -1; background:none; padding:8px 2px 0; font-weight:700; }
.zkopf + ul li.allergie { background-color: rgba(255,69,58,.16); } .zkopf + ul li.magnicht { background-color: rgba(255,159,10,.14); }
.zkopf ~ ol { list-style:none; padding:0; margin:0; counter-reset: schritt; display:flex; flex-direction:column; gap:10px; line-height:1.5; }
.zkopf ~ ol > li { counter-increment: schritt; position:relative; padding:12px 14px 12px 54px; border-radius:18px;
  background-color: var(--ef-glas); background-image: var(--ef-sheen); border:.5px solid var(--ef-glasrand); box-shadow: var(--ef-glanz); }
.zkopf ~ ol > li::before { content: counter(schritt); position:absolute; left:12px; top:11px; width:30px; height:30px; border-radius:50%;
  display:grid; place-items:center; font-weight:800; font-size:14px; color:#fff; background: linear-gradient(160deg, #FF9F0A, #FF375F);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.4), 0 3px 10px rgba(255,55,95,.3); }
.zkopf ~ ol > li img { border-radius:12px; margin-top:8px; }
/* Häkchen-Zeilen (Einkauf, Auswahl) */
.wahlzeile { gap:12px; padding:10px 12px; border-radius:14px; background-color: var(--ef-glas); border:.5px solid var(--ef-glasrand); box-shadow: var(--ef-glanz); margin-bottom:6px; }
.wahlzeile:hover { background-color: var(--ef-glas2); }
.wahlzeile input { appearance:none; -webkit-appearance:none; width:24px; height:24px; border-radius:50%; margin:0; cursor:pointer;
  border:2px solid color-mix(in srgb, var(--ef-text) 35%, transparent); display:grid; place-items:center; transition: background .15s, border-color .15s; }
.wahlzeile input:checked { background: var(--ef-akzent); border-color: var(--ef-akzent); box-shadow: 0 2px 8px color-mix(in srgb, var(--ef-akzent) 45%, transparent); }
.wahlzeile input:checked::after { content:""; width:6px; height:11px; border:solid #fff; border-width:0 2.5px 2.5px 0; transform: translateY(-1px) rotate(45deg); }
.wahltext { font-weight:600; flex:1; min-width:0; }
.knopf.breit.blau { background: linear-gradient(180deg, rgba(255,255,255,.22), rgba(255,255,255,0) 55%), var(--ef-akzent); box-shadow: inset 0 1px 0 rgba(255,255,255,.4), 0 8px 22px color-mix(in srgb, var(--ef-akzent) 40%, transparent); }
.portionen { padding:3px; border-radius:999px; background-color: color-mix(in srgb, var(--ef-text) 8%, transparent); }
select { appearance:none; -webkit-appearance:none; font:inherit; font-size:14px; color: var(--ef-text); padding:9px 34px 9px 14px; border-radius:12px; cursor:pointer;
  border:.5px solid var(--ef-glasrand); background-color: color-mix(in srgb, var(--ef-text) 7%, transparent);
  background-image: linear-gradient(45deg, transparent 50%, currentColor 50%), linear-gradient(135deg, currentColor 50%, transparent 50%);
  background-position: right 16px center, right 11px center; background-size:5px 5px; background-repeat:no-repeat; }
select option { color:#1c1c1e; }
/* ---------- Kochmodus (1.20.3): Glas über bewegtem Licht ---------- */
.koch { background: var(--apple-glas-hg, var(--ha-card-background, rgba(28,28,30,.85))); -webkit-backdrop-filter: blur(50px) saturate(190%); backdrop-filter: blur(50px) saturate(190%); }
.kfortschritt i { height:6px; background: color-mix(in srgb, var(--ef-text) 12%, transparent); }
.kfortschritt i.fertig { background: linear-gradient(90deg, #30D158, #34C759); }
.kfortschritt i.jetzt { background: linear-gradient(90deg, #FF9F0A, #FF375F); box-shadow: 0 0 10px rgba(255,120,60,.5); }
.kzutaten { background-color: var(--ef-glas); background-image: var(--ef-sheen); border:.5px solid var(--ef-glasrand); box-shadow: var(--ef-glanz), var(--ef-schatten); }
.knummer { display:inline-block; padding:5px 12px; border-radius:999px; color:#fff; letter-spacing:.04em; font-size:13px;
  background: linear-gradient(160deg, #FF9F0A, #FF375F); box-shadow: inset 0 1px 0 rgba(255,255,255,.4), 0 4px 14px rgba(255,55,95,.3); }
.ktext { font-weight:600; letter-spacing:-.01em; }
.kblatt .knopf:not(.ktimer) { width:auto; }
.ktimer { padding:12px 20px; font-size:17px; background-color: rgba(255,159,10,.22); border-color: rgba(255,159,10,.5); }
.kgross { border-radius:20px; }
/* ---------- Gericht wählen, Abstimmen (1.20.4) ---------- */
.fenster:has(.wahlraster) { width:min(860px, 100%); }
.wahlraster { display:grid; grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)); gap:10px; }
.zeile.wahlk { all:unset; box-sizing:border-box; cursor:pointer; display:flex; flex-direction:column; gap:0; border-radius:18px; overflow:hidden;
  background-color: var(--ef-glas); background-image: var(--ef-sheen); border:.5px solid var(--ef-glasrand); box-shadow: var(--ef-glanz), 0 2px 8px rgba(0,0,0,.12);
  transition: transform .12s, box-shadow .15s; }
.zeile.wahlk:hover { box-shadow: var(--ef-glanz), 0 0 0 2px var(--ef-akzent); } .zeile.wahlk:active { transform: scale(.97); }
.zeile.wahlk .mini { width:100%; height:auto; aspect-ratio: 4 / 3; border-radius:0; }
.zeile.wahlk .vname { padding:9px 11px 11px; font-size:13.5px; font-weight:650; line-height:1.25; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; }
/* Schalter statt Kästchen (z. B. „Gleich festlegen“) */
.adminwahl { gap:10px; padding:10px 12px; border-radius:14px; background-color: var(--ef-glas); border:.5px solid var(--ef-glasrand); }
.adminwahl input, .einstzeile input[type=checkbox] { appearance:none; -webkit-appearance:none; width:44px; height:26px; border-radius:999px; margin:0; position:relative; cursor:pointer; flex:none;
  background: color-mix(in srgb, var(--ef-text) 22%, transparent); transition: background .2s; }
.adminwahl input::after, .einstzeile input[type=checkbox]::after { content:""; position:absolute; top:2px; left:2px; width:22px; height:22px; border-radius:50%; background:#fff;
  box-shadow: 0 2px 5px rgba(0,0,0,.3); transition: transform .2s cubic-bezier(.3,1.3,.5,1); }
.adminwahl input:checked, .einstzeile input[type=checkbox]:checked { background:#30D158; }
.adminwahl input:checked::after, .einstzeile input[type=checkbox]:checked::after { transform: translateX(18px); }
/* Wisch-Abstimmung */
.wkarte { background-color: var(--ef-glas); background-image: var(--ef-sheen); border:.5px solid var(--ef-glasrand); box-shadow: var(--ef-glanz), 0 20px 50px rgba(0,0,0,.35); border-radius:28px; }
.wbild { aspect-ratio: 4 / 3; }
.wknopf { -webkit-backdrop-filter: blur(16px) saturate(180%); backdrop-filter: blur(16px) saturate(180%); border:.5px solid var(--ef-glasrand);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.3), 0 8px 22px rgba(0,0,0,.25); }
.wknopf.ja { background: rgba(48,209,88,.30); } .wknopf.nein { background: rgba(255,69,58,.28); } .wknopf.top { background: rgba(255,214,10,.28); }
.knopf.breit.ki { color:#fff; border-color: rgba(255,255,255,.3); background: linear-gradient(180deg, rgba(255,255,255,.22), rgba(255,255,255,0) 55%), linear-gradient(135deg, #BF5AF2, #5E5CE6);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.4), 0 8px 22px rgba(140,80,240,.4); }
.avatare i.foto { background-size:cover !important; background-position:center !important; }
@media (max-width: 760px) { .wk span:not(.ik) { display:none; } .wk { padding:0; width:38px; height:38px; justify-content:center; } }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration:.01ms !important; animation-iteration-count:1 !important; transition-duration:.01ms !important; scroll-behavior:auto !important; }
}
`;

if (!customElements.get("fooodie-card")) customElements.define("fooodie-card", AppleEssenCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: "fooodie-card", name: "Fooodie", description: T("Fooodie: meal plan with voting, recipes, shopping list") });
