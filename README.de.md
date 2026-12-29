<p align="center"><img src="images/logo.png" alt="Fooodie" width="420"></p>

<h1 align="center">Fooodie für Home Assistant</h1>

<p align="center">
  Das Essen der Familie gemeinsam planen – Rezepte importieren, die Woche planen, alle abstimmen lassen,<br>
  Schritt für Schritt kochen und die Einkaufsliste füllen, alles in Home Assistant.
</p>

<p align="center">
  <a href="https://www.bestpractices.dev/projects/17396"><img src="https://www.bestpractices.dev/projects/17396/badge" alt="OpenSSF Best Practices"></a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/bannanenbaer/fooodie"><img src="https://api.scorecard.dev/projects/github.com/bannanenbaer/fooodie/badge" alt="OpenSSF Scorecard"></a>
  <a href="https://api.reuse.software/info/github.com/bannanenbaer/fooodie"><img src="https://api.reuse.software/badge/github.com/bannanenbaer/fooodie" alt="REUSE status"></a>
  <a href="https://codecov.io/gh/bannanenbaer/fooodie"><img src="https://codecov.io/gh/bannanenbaer/fooodie/graph/badge.svg" alt="Codecov"></a>
</p>

<p align="center">

[English](README.md) · **Deutsch** · [Español](README.es.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Nederlands](README.nl.md)

**[▶ Live-Demo ausprobieren](https://bannanenbaer.github.io/fooodie/?lang=de)** – läuft im Browser mit einer ausgedachten Familie, nichts wird gespeichert.

KI-Funktionen sind optional – auch komplett lokal mit Ollama möglich (KI-Bilder dann mit eigenem Bildserver oder ausgeschaltet; [KI](#ki-optional)).

</p>

<table align="center">
  <tr><th>Home Assistant OS / Supervised</th><th>Home Assistant Container / Core</th></tr>
  <tr><td align="center"><b>App</b> (empfohlen)</td><td align="center"><b>Integration</b> über HACS</td></tr>
  <tr>
    <td align="center"><a href="https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fbannanenbaer%2Ffooodie"><img src="https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg" alt="Das Fooodie-App-Repository zu Home Assistant hinzufügen"></a></td>
    <td align="center"><a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=bannanenbaer&amp;repository=fooodie-integration&amp;category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Fooodie in HACS öffnen"></a></td>
  </tr>
</table>

<p align="center">Unsicher, was du brauchst? Siehe <a href="#app-oder-integration">App oder Integration?</a></p>

**Sprachen:** Englisch, Deutsch, Spanisch, Französisch, Niederländisch und Italienisch sind eingebaut. Für jede andere
Sprache übersetzt die angebundene KI die ganze App in die in Home Assistant eingestellte Sprache (Einstellungen → Sprache) –
jeden Text kannst du danach in einem eingebauten Editor korrigieren.

**Inhalt:** [Funktionen](#funktionen) · [App oder Integration?](#app-oder-integration) · [Installation als App](#installation-als-app) ·
[Installation mit HACS](#installation-mit-hacs-integration) · [Umstieg von Mealie](#umstieg-von-mealie) ·
[Optionen](#optionen-auswahl) · [Sicherheitshinweise](#sicherheitshinweise) · [Entwicklung](#entwicklung) · [Lizenz](#lizenz)

## Funktionen
<p align="center"><img src="images/screenshots/demo.gif" alt="Fooodie-Demo: der Wochenplan, Abstimmen per Wischen, dann der Kochmodus" width="800"></p>

| Wochenplan | Abstimmen | Kochmodus | Einkaufsliste |
|---|---|---|---|
| [<img src="images/screenshots/plan-phone.png" alt="Wochenplan auf dem Handy" width="190">](images/screenshots/plan-desktop.png) | [<img src="images/screenshots/vote-phone.png" alt="Abstimmen per Wischen auf dem Handy" width="190">](images/screenshots/vote-desktop.png) | [<img src="images/screenshots/cooking-phone.png" alt="Kochmodus auf dem Handy" width="190">](images/screenshots/cooking-desktop.png) | [<img src="images/screenshots/shopping-phone.png" alt="Einkaufsliste auf dem Handy" width="190">](images/screenshots/shopping-desktop.png) |

<sub>Handybilder – antippen für die Desktop-Ansicht. Erstellt mit [`tools/screenshots.py`](tools/screenshots.py) aus der [Online-Demo](https://bannanenbaer.github.io/fooodie/) (ausgedachte Familie und Rezepte, gezeichnete Bilder).</sub>

- **Rezepte** – Import über einen Link (schema.org-Rezeptdaten, auch Schrittbilder), aus eingefügtem Text, aus Fotos oder PDFs
  (Texterkennung plus optional KI), über ein Lesezeichen für Seiten, die Abrufe sperren, oder selbst geschrieben.
- **Essensplan mit Abstimmung** – Gerichte pro Tag vorschlagen, alle stimmen ab (👍 / 👎 / ⭐), die Mehrheit entscheidet;
  Admins können einen Tag festlegen. Abstimmen per Wischen aus einer Handy-Benachrichtigung.
- **KI-Plan** – füllt freie Tage nach Abwechslungsregeln: nur Hauptgerichte, unter der Woche einfach und günstig, kein
  Fleisch oder dieselbe Beilage zweimal hintereinander, dieselbe Art Gericht (Burger, Suppe, Curry …) höchstens einmal pro
  Woche, dasselbe Rezept höchstens alle 4 Wochen. Allergien werden nie eingeplant, ungeliebte Gerichte seltener. Passt nichts,
  kann sie im Netz nach dem bestbewerteten Rezept suchen und es importieren.
- **Menüs** – Vorspeise, Beilagen und Nachtisch zum Gericht jedes Tages (Rezept oder freier Text), mit auf der Einkaufsliste.
- **Kochmodus** – Schritt für Schritt mit den Zutaten jedes Schritts, Timern, Umrechnen der Portionen, Querformat.
  Auf einem gesperrten Handy kann eine Webseite nicht klingeln: Dafür Timer auf einem Lautsprecher ansagen oder als
  Push-Nachricht aufs Handy schicken lassen (Einstellungen, „Erinnerungen & Timer“).
- **Einkaufsliste** – rechnet die Zutaten der gewählten Gerichte zusammen und füllt eine To-do-Liste in Home Assistant
  (eingebaute Einkaufsliste, Bring!, Todoist …), sortiert nach Abteilungen im Supermarkt. Versteht Einheiten und Namen auf
  Englisch, Deutsch, Spanisch, Französisch, Niederländisch und Italienisch („2 Zwiebeln“ + „1 Zwiebel“, „1 lb ground beef“ +
  „500 g Hackfleisch“, „2 cucharadas“, „3 gousses d'ail“); Zeilen in einer anderen Sprache als die Liste schreibt die KI einmal
  um, danach werden auch sie zusammengerechnet.
- **Einkaufen bei Händlern** (Deutschland) – legt die Einkaufsliste in den Warenkorb bei Picnic, auf eine To-do-Liste oder in ein eigenes Skript – nur der Warenkorb, nie eine Bestellung; siehe [unten](#einkaufen-bei-händlern-deutschland).
- **Aktivitäten** – Tage ohne Kochen (Reste, Essen gehen …) mit eigener Häufigkeit und eigenen Wochentagen.
- **KI-Bilder** – ein Klick malt ein Foto für Rezepte ohne Bild (Bild-KI in Home Assistant, ein KI-Anbieter wie OpenAI oder
  Gemini, dein eigener Bildserver – Automatic1111/Forge, Fooocus oder OpenAI-kompatibel – oder ein kostenloser Dienst).
  Gefällt ein Bild nicht? Ein neues mit Wunsch („mit mehr Nudeln“) malen lassen; das alte bleibt, bis du das neue nimmst.
  Ist eine Text-KI eingerichtet, bekommt sie Titel, Zutaten und Schritte des Rezepts und deinen Wunsch und beschreibt das
  Gericht. Der gewählte Bilddienst bekommt diese Beschreibung, ohne sie Titel, Hauptzutaten und deinen Wunsch. Telefonnummern
  und Mailadressen werden weggelassen, soweit Fooodie sie erkennt.
- **Vorrat** (optional) – Barcodes scannen (Open Food Facts), Haltbarkeitsdaten, Mindestbestand.
- **Bewertungen, Allergien & Vorlieben** – Vorlieben werden verschlüsselt gespeichert und nur der eigenen Person gezeigt. Rezept, Kochmodus, TV und Ausdruck markieren ohne Namen, was jemand aus der Familie nicht essen darf; der Sprachassistent sagt es auch. Häufige Allergene (die 14 EU-Allergene, in allen sechs Sprachen) treffen auch ihre typischen Zutaten, z. B. „Schalentiere“ → Garnelen, Muscheln.
  > **Hinweis:** Fooodie erkennt Allergene nur an den Wörtern der Zutatenliste und der Schritte und kann welche übersehen – z. B. in Fertigprodukten, unter ungewöhnlichen Namen, bei Tippfehlern oder als Spuren. Prüfe Zutaten und Verpackung immer selbst. Wir übernehmen keine Verantwortung.
- **Erinnerungen** über die Home-Assistant-App (abstimmen, auftauen, fehlende Lebensmittel).
- **Sprachassistent** – „Was gibt's heute zu essen?“, Schritt für Schritt per Sprache kochen, Einkaufsliste, Planen und
  Abstimmen über Home Assistant Assist, in jeder Sprache, die Fooodie spricht.
- **Sprachen** – Englisch, Deutsch, Spanisch, Französisch, Niederländisch und Italienisch eingebaut, jede andere Sprache von
  der KI übersetzt; Rezepte lassen sich auf Wunsch übersetzen.

## App oder Integration?
| | App (Add-on) | Integration (HACS) |
| --- | --- | --- |
| Home Assistant OS / Supervised | ✅ | ✅ |
| Home Assistant Container / Core | – (keine Apps) | ✅ |
| Essensplan, Abstimmung, KI-Plan, Kochmodus, Einkaufsliste, Vorrat, Erinnerungen, Sprachassistent, Übersetzungen | ✅ | ✅ |
| Seitenleiste und Dashboard-Karte | ✅ (Dashboard-Karte über den Ingress von Home Assistant; `rest_command` als Rückfall) | ✅ (eingebaut, nichts einzurichten) |
| Wer ist wer | die Home-Assistant-Anmeldung über Ingress (Seitenleiste und Dashboard-Karten); ein API-Schlüssel im `rest_command` beim Rückfall | die Home-Assistant-Anmeldung jeder Anfrage |
| Import von Webseiten | Import-Browser (Chromium) – auch Seiten, die ihr Rezept mit JavaScript aufbauen | Seite wie ausgeliefert (schema.org-Rezeptdaten); sonst das Lesezeichen oder „Text einfügen“ |
| Fotos und PDFs | Texterkennung (Tesseract, poppler) plus KI | nur KI (PDF-Text wird ohne KI gelesen) |
| Bilder auf einem Netzwerkspeicher (NAS), Datenbanksicherung auf das NAS | ✅ | – (Bilder in `/config/fooodie`, Teil der HA-Sicherung) |
| Direkter Port mit API-Schlüsseln | ✅ (optional) | – (langlebiges Zugriffstoken auf `/api/fooodie/…`) |
| Läuft | in einem eigenen Container | im Prozess von Home Assistant |

**Was nehmen?** Home Assistant OS oder Supervised: die **App** – sie kann alles und läuft getrennt von Home Assistant.
Home Assistant Container oder Core: die **Integration**. Nutze auf demselben Home Assistant **nur eine von beiden** – jede
hat ihre eigene Datenbank, Pläne, Erinnerungen und die Einkaufsliste würden also doppelt bearbeitet. Die Integration warnt,
wenn sie die App laufen sieht (beim Hinzufügen und als Reparatur unter Einstellungen → System → Reparaturen). Für einen
Wechsel gibt es noch keine automatische Datenübernahme: Rezepte kommen über ihre Links (Sammelimport) oder Mealie mit.

## Installation als App
[![Das Fooodie-Repository zu deinem Home Assistant hinzufügen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fbannanenbaer%2Ffooodie)

1. Auf den Knopf oben klicken oder in Home Assistant: **Einstellungen → Apps → App-Store → ⋮ → Repositories**,
   `https://github.com/bannanenbaer/fooodie` hinzufügen.
2. **Fooodie** installieren und starten, dann in der Seitenleiste öffnen.
3. Ein Home-Assistant-Administrator bekommt eine kurze **Einrichtung**: wer plant und abstimmt (Personen aus Home
   Assistant), welche KI genutzt wird, welche To-do-Liste die Einkaufsliste ist, Rezepte aus Mealie und das Lesezeichen,
   Netzwerkspeicher für Bilder und die Sprache. Alles lässt sich später unter ⚙ Einstellungen ändern, und die Einrichtung
   lässt sich unter Einstellungen → Werkzeuge erneut starten.

### KI (optional)
In der Einrichtung oder unter Einstellungen → KI auswählen:
- **Eine schon in Home Assistant eingerichtete KI** (Integrationen für Google, OpenAI, Anthropic, Ollama …) – am einfachsten;
  Fooodie sieht den Schlüssel nie.
- **KI-Anbieter** als Liste, gefragt in der eingestellten Reihenfolge: **Ollama** (lokal: Adresse, z. B.
  `http://ollama.local:11434`, und Modell), **Google Gemini**, **Anthropic Claude**, **OpenAI** und jeder
  **OpenAI-kompatible** Dienst (OpenRouter, LM Studio, LocalAI …). Schlüssel werden in der App gespeichert und nie wieder
  angezeigt.

Ohne KI funktioniert alles außer: Rezepte aus Text/Fotos lesen, der KI-Planvorschlag, KI-Bilder, die App oder ein Rezept
übersetzen, Sprachsätze für KI-übersetzte Sprachen und das Verstehen von Einkaufslisten-Zeilen in anderen Sprachen.

### Dashboard-Karte und Sprachassistent
**Karte einbinden (nur App, einmalig):** Die Integration bringt die Karte selbst mit; bei der App
[`fooodie-loader.js`](https://raw.githubusercontent.com/bannanenbaer/fooodie/main/fooodie/fooodie-loader.js) als `/config/www/fooodie-loader.js` (gibt es `/config/www` noch nicht, den Ordner anlegen und Home Assistant einmal neu starten) speichern und `/local/fooodie-loader.js` unter
**Einstellungen → Dashboards → ⋮ → Ressourcen** als *JavaScript-Modul* eintragen. Der Lader öffnet eine Ingress-Sitzung
für den angemeldeten Benutzer und lädt die Karte aus der installierten App – sie passt immer zur App-Version, die Datei
braucht nie ein Update. Voraussetzung: Der Fooodie-Eintrag in der Seitenleiste ist für den Benutzer sichtbar (nicht „Nur
Administratoren“).

Die Dashboard-Karte (`type: custom:fooodie-card`) spricht über den Ingress von Home Assistant mit der App, als angemeldeter
Home-Assistant-Benutzer – ohne Geräteschlüssel, ohne weitere Einrichtung (die Karte findet das Fooodie-Panel selbst; für Benutzer ohne
Admin-Rechte darf es nicht auf „Nur Administratoren“ stehen). Der Sprachassistent und Karten, bei denen Ingress nicht geht,
sprechen über zwei REST-Befehle mit Fooodie. Trage
sie in die `configuration.yaml` (oder ein Paket) ein und starte Home Assistant einmal neu. Den Hostnamen findest du unter
**Einstellungen → Apps → Fooodie** („Hostname“, z. B. `a1b2c3d4-fooodie`):

```yaml
rest_command:
  fooodie_get:
    url: "http://a1b2c3d4-fooodie:8098/api/{{ path }}"
    method: get
    #headers:                                 # nur für Karten ohne Ingress – siehe unten
    #  X-Api-Key: !secret fooodie_read_key
    timeout: 20
  fooodie_post:
    url: "http://a1b2c3d4-fooodie:8098/api/{{ path }}"
    method: post
    content_type: "application/json; charset=utf-8"
    payload: "{{ (data | default({})) | to_json }}"
    timeout: 60
```

Die auskommentierten `headers`-Zeilen (das `#` entfernen) braucht es nur für Karten, die Ingress nicht nutzen können (Kartenoption `ingress: false` oder eine geladene Karte, die ihre Ingress-Sitzung nicht erneuern kann): Lege unter ⚙ Einstellungen → API-Schlüssel einen Schlüssel mit dem Recht
**„Nur lesen“** an und trage ihn in `secrets.yaml` als `fooodie_read_key` ein; danach die REST-Befehle neu laden (Entwicklerwerkzeuge → YAML → REST-Befehle) oder Home Assistant neu starten. Solche Karten zeigen dann Plan und Rezepte;
Abstimmen und Planen gehen über die Seitenleiste oder eine Karte mit Ingress. Eine Karte mit der Option `direct` spricht
selbst mit dem direkten Port der App und bekommt dort nur, was das Heimnetz bekommt. Sie zeigt keinen Plan mehr: `direct` (oder das ältere `direkt`) entfernen – dann nutzt die Karte Ingress, oder mit `ingress: false` die REST-Befehle mit dem Schlüssel oben. Die `X-Fooodie-Key`-Zeilen älterer
Konfigurationen trugen Geräteschlüssel und können weg.

Bis Version 0.7.0 hießen diese Variablen `pfad` und `daten`. Karte und Sprachassistent schicken beide Namen, eine ältere
Konfiguration funktioniert also weiter – bitte stell sie aber auf `path` und `data` um, wenn du sie ohnehin anfasst.

Danach **Einstellungen → Sprache → Sprachassistent** einschalten. Fooodie legt die Automation „Fooodie – voice assistant“
selbst an (Sätze in all seinen Sprachen); ausschalten entfernt sie wieder.

**Eigene Automationen** (Einkaufsliste füllen, Barcode scannen) brauchen seit 0.9.2 einen API-Schlüssel – die HA-Adresse
allein beweist nichts, andere Apps im Host-Netz teilen sie. Lege unter ⚙ Einstellungen → API-Schlüssel einen Schlüssel
mit dem Recht **„Nur Einkauf“** an (er darf die Einkaufsliste füllen und Strichcodes scannen, sonst nichts ändern),
trage ihn in `secrets.yaml` als `fooodie_api_key` ein und gib deinen Automationen einen eigenen REST-Befehl (nicht
`fooodie_post`, den die Karten und der Sprachassistent ohne Schlüssel nutzen):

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

Der Schlüssel gehört nur in den Header `X-Api-Key` – nie in die Adresse (`?key=…`) oder in `data`.

> **Wer so einen Schlüssel nutzen kann:** Jeder Benutzer von Home Assistant kann einen `rest_command` mit beliebigem
> Pfad und beliebigen Daten aufrufen, auch wer in Fooodie nur ansehen darf oder dort nicht eingetragen ist. Ein
> Schlüssel darin gibt allen seine Rechte. Trage deshalb nie einen Schlüssel **„Voll“** in einen `rest_command` ein. Mit
> **„Nur Einkauf“** können sie die Liste füllen und Strichcodes scannen, und die Antworten zeigen ihnen die geplanten
> Gerichte mit ihren Tagen, welche Zutaten davon im Haus sind, und die Namen der Personen in Fooodie. Wer weniger
> erlauben will, schreibt die Adresse aus (`…/api/shopping/fill`) statt `{{ path }}`: Dann sehen sie die Namen nicht
> mehr, die Gerichte und diese Zutaten aber weiterhin. Das Scannen von Strichcodes braucht dann einen eigenen
> REST-Befehl mit `…/api/shopping/barcode`. Ein Schlüssel **„Nur lesen“** in `fooodie_get` zeigt ihnen Plan, Rezepte und
> Vorrat der Familie, auch wenn „Nur die eingetragenen Personen“ an ist: Lass ihn weg, wenn du diese Einstellung nutzt.

### Geräteschlüssel (abgeschafft)
Bis 0.9.2.8 haben Dashboard-Karten ihr Gerät bestätigt und einen Geräteschlüssel bekommen („Gerät: iPad (App)“ unter
⚙ Einstellungen → API-Schlüssel). Seit 0.9.2.10 sprechen die Karten über Ingress mit Fooodie, als angemeldeter
Home-Assistant-Benutzer – Geräteschlüssel braucht es nicht mehr: Es werden keine neuen ausgegeben, die App löscht beim Start
alle vorhandenen, und die Karte löscht ihren gespeicherten Schlüssel im Browser. Karten, die Ingress nicht nutzen können,
brauchen stattdessen einen API-Schlüssel im `rest_command` (siehe oben). Schlüssel der Art „Nur Einkauf“, „Voll“ oder
„Nur lesen“ nur löschen, wenn du weißt, dass keine Automation und keine Karte sie mehr nutzt.

## Installation mit HACS (Integration)
Für **Home Assistant Container oder Core** (dort gibt es keine Apps) – oder wenn du lieber eine Integration möchtest – gibt
es Fooodie auch als benutzerdefinierte Integration über [HACS](https://hacs.xyz). Lies zuerst
[App oder Integration?](#app-oder-integration).

[![Das Fooodie-Repository in HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=bannanenbaer&repository=fooodie-integration&category=integration)

1. HACS installieren, falls noch nicht geschehen ([Anleitung](https://hacs.xyz/docs/use/)).
2. Auf den Knopf oben klicken (er öffnet Fooodie direkt im HACS deines Home Assistant und fügt es als benutzerdefiniertes
   Repository hinzu) – oder in HACS: **⋮ → Benutzerdefinierte Repositories**, `https://github.com/bannanenbaer/fooodie-integration` mit
   dem Typ **Integration** hinzufügen. HACS installiert die `fooodie.zip` des neuesten Releases aus ihrem eigenen Repository
   [`fooodie-integration`](https://github.com/bannanenbaer/fooodie-integration) – dort wird sie mit jedem Fooodie-Release
   automatisch veröffentlicht.
3. **Fooodie** in HACS herunterladen und **Home Assistant neu starten**.
4. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Fooodie** und bestätigen.
   [![Die Fooodie-Integration hinzufügen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=fooodie)
5. **Fooodie** in der Seitenleiste öffnen. Ein Home-Assistant-Administrator bekommt dieselbe geführte Einrichtung wie in der App.
6. Die Dashboard-Karte ist sofort da: eine Karte vom Typ **Fooodie** (`type: custom:fooodie-card`) hinzufügen – keine
   Ressource und kein `rest_command` nötig.

**Bisher aus `bannanenbaer/fooodie` installiert?** In HACS dieses benutzerdefinierte Repository entfernen (deine Daten in
`/config/fooodie` bleiben), `https://github.com/bannanenbaer/fooodie-integration` hinzufügen und Fooodie neu herunterladen.
Die Integration hat ein eigenes Repository, weil der Home-Assistant-Marketplace keine Repositories mit einer App annimmt.

Die Daten liegen in `/config/fooodie` (Datenbank, Bilder, Einstellungen, Sprachen) und sind Teil jeder Home-Assistant-Sicherung.
Skripte und Automationen erreichen die API unter `/api/fooodie/…` mit einem [langlebigen
Zugriffstoken](https://www.home-assistant.io/docs/authentication/#your-account-profile) der Person, für die sie handeln
(dieselben Pfade wie `/api/…` der App).

**Leistung:** Die Integration läuft *im* Prozess von Home Assistant. Sie blockiert nie die Ereignisschleife von Home
Assistant – jede Datenbank-, Bild-, PDF- und Netzwerkaufgabe läuft im Executor oder in einem eigenen kleinen Worker-Pool
(3 Threads), Hintergrundaufgaben laufen über Timer, große Uploads sind begrenzt (64 MB) und Bilder werden von der Platte
gestreamt. Der Start bleibt kurz: Die Datenbank-Migrationen laufen nach der Einrichtung im Hintergrund. Gemessen mit den
Tests (siehe den Pull-Request, der die Integration hinzugefügt hat): Einrichtung ≈ 0,2 s, typische API-Antworten 5–15 ms.
Trotzdem brauchen KI-Anfragen, Importe und Übersetzungen Rechenzeit und Speicher des Rechners, auf dem Home Assistant läuft –
wenn sich Home Assistant langsam anfühlt oder du im Log „Detected blocking call“ oder andere Fehler von
`custom_components.fooodie` siehst, [eröffne bitte ein Issue](https://github.com/bannanenbaer/fooodie/issues) mit den
Log-Zeilen (Einstellungen → System → Protokolle) und deiner Home-Assistant-Version.

## Einkaufen bei Händlern (Deutschland)
In Deutschland kann Fooodie die Zeilen deiner Einkaufsliste in den **Warenkorb** eines Online-Händlers legen. Sobald ein
Händler eingeschaltet und bereit ist, zeigt das Fenster **„Einkaufsliste“** oben (Schritt 1) den Knopf **„🛒 In den
Warenkorb bei: Picnic“**. Er sendet die offenen Zeilen, die gerade auf der Einkaufsliste in Home Assistant stehen. Danach
zeigt Fooodie je Zeile: ✓ im Warenkorb (bei einer To-do-Liste oder einem Skript: übergeben), ✗ der Händler hat nichts
gefunden, ? keine Antwort rechtzeitig – vielleicht im Warenkorb, bitte prüfen, … diesmal nicht gesendet (die 2 Minuten des Drückens waren um). Bei mehr als 100 Zeilen wird der Rest unter dem Ergebnis gezählt. In beiden Fällen „Rest senden“ drücken. Mit ✗ markierte Zeilen werden zuerst erneut versucht. Wurde ein ganzer Block nicht gefunden, das Ergebnis schließen, diese Zeilen auf der Einkaufsliste in Home Assistant ändern – anders formulieren oder vorerst abhaken und wieder hinzufügen, sobald der Rest gesendet ist (eine abgehakte Zeile ist nicht mehr offen) – und „Einkaufsliste“ erneut öffnen. Zeilen mit Gewicht, Volumen oder mehreren Stück („3 Eier“) kommen einmal in den Warenkorb und bekommen **„Menge prüfen“** (nicht bei einer To-do-Liste): Der Händler wählt Produkt und Packungsgröße. Gezählt werden nur Packungen („2 Dosen Tomaten“, „Toastbrot 3x“). **Prüfe den Warenkorb immer in der App des Händlers, bevor du
bestellst.**

Fooodie merkt sich, was es gesendet hat, und sendet nichts doppelt: Der Knopf zeigt, wie viele Zeilen schon gesendet
wurden; nicht gefundene Zeilen werden beim nächsten Drücken erneut versucht, „?“-Zeilen zählen als gesendet. „Alle noch einmal senden“ fragt erst nach und fängt dann von vorn an (bei mehr als 100 Zeilen danach wie gewohnt „Rest senden“). Zeilen werden an ihrem Text erkannt: Eine Zeile, die vor dem nächsten Drücken abgehakt und wieder hinzugefügt wurde, gilt als schon gesendet – dafür „Alle noch einmal senden“ nutzen.

- **Nur der Warenkorb.** Fooodie bestellt nie, bezahlt nie und bucht kein Lieferfenster. Es ruft nur Home-Assistant-Aktionen
  auf: die Warenkorb-Aktion der Händler-Integration, `todo.add_item` auf einer gewählten Liste oder ein vom Admin gewähltes Skript.
- **Wer senden darf:** Personen, die planen dürfen. Nicht: API-Schlüssel von Automationen, Nur-Lesen-Personen, der
  Sprachassistent oder anonyme Aufrufe.
- **Einrichten** (Admins): ⚙ Einstellungen → Einkauf → „Einkaufsliste in den Warenkorb legen bei“. Mehrere Händler können
  eingeschaltet sein; jeder bekommt einen eigenen Knopf. Für eine To-do-Liste oder ein eigenes Skript wählst du es darunter aus (eine andere Liste als die Einkaufsliste selbst): „To-do-Liste für „Einkaufen bei Händlern“ (z. B. Bring!)“ bzw. „Eigenes Skript für „Einkaufen bei Händlern“ (bekommt
  die Artikelliste)“. Nur angeboten, wenn Home Assistant auf Deutschland eingestellt ist.

| Händler | Wie | Stand |
|---|---|---|
| Picnic | offizielle Home-Assistant-Integration [Picnic](https://www.home-assistant.io/integrations/picnic/) | verfügbar – solange sie nicht installiert ist, zeigen die Einstellungen den Link „Picnic – installieren ↗“ zur Einrichtung in Home Assistant |
| Knuspr, REWE, Flink | – | ausgegraut: noch keine offizielle Integration mit Warenkorb-Aktion; wird von selbst angeboten, sobald eine Integration mit diesem Namen und einer Warenkorb-Aktion installiert ist |
| Eine To-do-Liste (z. B. Bring!) | `todo.add_item` | verfügbar – die Zeilen kommen unverändert auf die Liste |
| Eigene Anbindung | ein Home-Assistant-Skript | verfügbar – siehe unten |

**Picnic in drei Schritten:** 1. In den Einstellungen auf „Picnic – installieren ↗“ tippen (oder Home Assistant →
Einstellungen → Geräte & Dienste → Integration hinzufügen → Picnic) und **in Home Assistant** anmelden – Fooodie sieht deine
Picnic-Zugangsdaten nie. 2. In Fooodie unter ⚙ Einstellungen → Einkauf Picnic einschalten. 3. Wenn die Einkaufsliste gefüllt
ist, „Einkaufsliste“ noch einmal öffnen: Der Knopf oben legt die Zeilen, die jetzt darauf stehen, in den Picnic-Warenkorb.
Den Warenkorb in der Picnic-App prüfen und dort bestellen.

**Eigene Anbindung (Skript):** Ein Admin wählt das Skript; Fooodie ruft genau dieses gespeicherte Skript auf – nie eines,
das der Browser nennt – und übergibt die Zeilen als `items`, jede mit `text` (die Zeile), `what` (wonach gesucht wird),
`amount` (wie viele) und `check` (Menge prüfen). Was das Skript aufruft, entscheidet es selbst; es sollte in etwa
30 Sekunden fertig sein. Schlägt es fehl, zeigen alle seine Zeilen ✗ und gehen beim nächsten Drücken noch einmal – was das Skript schon hinzugefügt hatte, liegt dann womöglich doppelt im Warenkorb. Ein Beispiel mit einer Platzhalter-Aktion:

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

Fooodie speichert keine API-Schlüssel und keine Zugangsdaten von Händlern. Ein Händler mit **offiziellem**
Kunden-API-Schlüssel könnte später dazukommen – nur ein offizieller Schlüssel, nur mit Warenkorb-Rechten, von einem Admin
eingetragen, gespeichert wie Fooodies andere Geheimnisse und nie an den Browser gesendet. Solange kein Händler das anbietet,
gibt es dafür kein Feld.

> **Bitte beachten:** Die Händler-Integrationen stammen von Drittanbietern; Fooodie übernimmt keine Gewähr, dass sie
> funktionieren oder weiter funktionieren. Inoffizielle Integrationen (z. B. benutzerdefinierte Integrationen aus HACS) nutzen
> Schnittstellen, die der Händler nicht veröffentlicht hat, und können gegen seine Nutzungsbedingungen verstoßen – Nutzung auf
> eigenes Risiko. **Datenschutz:** Die Zeilen deiner Einkaufsliste gehen über die Integration an den Händler – bei einer
> To-do-Liste wie Bring! an diesen Dienst. Picnic, Knuspr, REWE, Flink und Bring! sind Marken ihrer Inhaber; Fooodie steht in
> keiner Verbindung zu ihnen und wird von ihnen nicht unterstützt.

## Umstieg von Mealie
Einstellungen (⚙ in der Seitenleiste) → **Import** → **Umstieg von Mealie** (auch in der Einrichtung angeboten) → „Rezepte
aus Mealie kopieren“. Ist die Mealie-Integration in Home Assistant eingerichtet, war's das. Sonst die Mealie-Adresse und
ein API-Token eingeben (Mealie → Profil → API-Tokens); das Token wird einmal genutzt und nicht gespeichert. Rezepte kommen
mit Zutaten, Schritten, Portionen, Zeit, Bild und Quell-Link herüber; ein erneuter Lauf überspringt, was schon da ist.
Mealie selbst wird nicht verändert.

## Optionen (Auswahl)
| Option | Bedeutung |
|---|---|
| `language` | `auto` (Sprache des HA-Benutzers, sonst Englisch), `en`, `de`, `es`, `fr`, `nl`, `it` – oder jede KI-übersetzte Sprache |
| `voters`, `admins`, `read_only` | wer planen/abstimmen darf, wer Admin ist, wer nur ansehen darf (Anzeigenamen in HA) |
| `shopping_list` | To-do-Entität, die die App füllt (Standard `todo.shopping_list`, leer = aus) |
| `print_script` | optionales Skript, das die Einkaufsliste druckt |
| `notify` | Handys für Erinnerungen: `Name=mobile_app_xyz`, eins pro Zeile |
| `home_network_write` | Änderungen aus dem Heimnetz ohne HA nur mit API-Schlüssel (Standard) |
| `voice_assistant` | `on` legt die Home-Assistant-Automation für Assist an, `off` entfernt sie |
| `ai_providers` | KI-Anbieter in der Reihenfolge, in der sie gefragt werden (eingerichtet unter ⚙ Einstellungen → KI) |

Die Einstellungen werden in der App geändert (⚙ Einstellungen); die Namen oben sind die Schlüssel in ihrer
Einstellungsdatei und der API. Einstellungen, Datenbank und Dateien von Version 0.7.0 (mit deutschen Namen) werden beim
ersten Start von 0.8.0 automatisch übernommen; eine Kopie der alten Datenbank bleibt als `/data/fooodie.db.before-0.8.0`.

## Sicherheitshinweise
- Nur **Home-Assistant-Administratoren** können die Einstellungen von Fooodie öffnen und ändern (für den angemeldeten
  Benutzer bei Home Assistant geprüft). Kann Home Assistant das nicht sagen, gilt die eigene `admins`-Liste der App.
- Admin-Aktionen (Tag festlegen, Tag leeren, für alle freigeben, löschen) brauchen eine geprüfte Person: die Seitenleiste
  (Ingress) oder einen API-Schlüssel.
- Dashboard-Karten schicken keine Anmeldung und keinen eigenen Schlüssel: Über Ingress sagt der Supervisor Fooodie, welcher
  Home-Assistant-Benutzer angemeldet ist, wie in der Seitenleiste. Ohne Ingress lesen sie mit dem API-Schlüssel ihres
  `rest_command`.
- Der Sprachassistent beantwortet nur Anfragen aus einem echten Lauf seiner eigenen Automation (Fooodie schlägt den Lauf in
  Home Assistant nach) und nutzt die Rechte der Person, die gesprochen hat; Sprachsatelliten zählen als Haushalt und stimmen
  nie ab.
- Home Assistant speichert Dienstaufrufe (`call_service`) in seiner Datenbank. Anmelde-Tokens und Schlüssel tauchen dort nie
  auf (Karten schicken keine; der API-Schlüssel eines `rest_command` bleibt in `secrets.yaml`), wohl aber die Daten der
  Aufrufe. Um sie aus Datenbank und Sicherungen herauszuhalten:

  ```yaml
  recorder:
    exclude:
      event_types:
        - call_service
  ```
- Der Import-Browser für Rezepte erreicht keine Adressen im Heimnetz und bekommt keine Zugangsdaten.
- Die Seitenleiste nutzt Home Assistant Ingress; der angemeldete HA-Benutzer kommt vom Supervisor.
- Der direkte Port ist standardmäßig aus. Wenn du ihn einschaltest, braucht Schreiben einen API-Schlüssel (in den
  App-Einstellungen angelegt) und Lesen der Familiendaten einen API-Schlüssel.
- Einkaufsliste füllen und Barcodes scannen brauchen einen API-Schlüssel oder eine bekannte Person (Seitenleiste, Karte über
  Ingress), auch aus Home Assistant.
- Zu viele unbekannte Schlüssel von einer Adresse werden zehn Minuten lang mit 429 beantwortet. Geräteschlüssel früherer
  Versionen werden beim Start der App gelöscht.
- API-Schlüssel werden nur als Hashes mit einem app-weiten Pepper gespeichert (`key_pepper` in `/data`; in der
  Integration im Ordner `fooodie` des Home-Assistant-Konfigurationsverzeichnisses, meist `/config/fooodie`). Eine Anfrage
  wird mit einem HMAC-SHA256 aus Schlüssel und Pepper geprüft; zusätzlich hat jeder Schlüssel einen Argon2id-Hash (64 MiB,
  eigenes Salz pro Schlüssel), oder PBKDF2-SHA256 mit 600 000 Durchläufen, wo das System kein Argon2id kann.
  PBKDF2-Hashes älterer Versionen (200 000 Durchläufe) bleiben gültig und werden ersetzt, sobald eine Nutzung sie umstellen
  kann. Ausnahme: Eine beschädigte Pepper-Datei (kürzer als 32 Bytes) wird ersetzt und als `key_pepper.short` aufbewahrt;
  damit erstellte Schlüssel müssen neu angelegt werden. Meldet die App, dass der Pepper nicht gespeichert werden konnte,
  erst diesen Speicher reparieren und neu starten, dann die Schlüssel neu anlegen. Seit 0.8.0 sind mit 0.7.0 angelegte
  API-Schlüssel ungültig und müssen neu angelegt werden.
- Allergien und Vorlieben sind mit AES-256-GCM verschlüsselt, das jedes System lesen kann, und an die Person gebunden; der
  Schlüssel bleibt im `/data` der App (in der Integration im Ordner `fooodie` des Home-Assistant-Konfigurationsverzeichnisses).
  Testversionen von 0.9.2.9 haben sie mit AES-256-GCM-SIV gespeichert; solche Einträge werden beim ersten Lesen der Vorlieben auf
  einem System mit GCM-SIV (OpenSSL 3.2 oder neuer) umgestellt – ein System ohne kann sie nicht lesen:
  Pläne berücksichtigen sie nicht (das Protokoll meldet es), und sie müssen neu eingetragen werden.
  Ist der Speicher des Schlüssels noch nicht bereit, wartet die Umstellung und wird erneut versucht (das Protokoll meldet es);
  vor dem Umzug auf ein System ohne GCM-SIV die App (Integration: Home Assistant) nach dem letzten Zurückspielen der Daten neu starten und die Allergien
  einmal öffnen: Das Protokoll muss dann „GCM-SIV preferences entries converted to AES-256-GCM: N, not readable: 0“ melden (jedes N, auch 0)
  und keine „wait“-Zeile.
  Wird die Datenbank ohne ihren Schlüssel (`preferences.key2`) zurückgespielt, wird nichts Neues gespeichert, bis der
  passende Schlüssel zurück ist oder diese Einträge in der Seitenleiste entfernt sind, wo sie als „nicht lesbar“ erscheinen (das Protokoll meldet es) – ein neuer Schlüssel würde
  eine der beiden Gruppen unlesbar machen.
- Die App läuft unter einem eigenen AppArmor-Profil ([`fooodie/apparmor.txt`](fooodie/apparmor.txt)), das nur erlaubt, was
  sie braucht; Home Assistant bewertet sie deshalb mit 8 statt 7.

## Entwicklung
Aktiv gepflegt – Fehler werden behoben, neue Funktionen nach Rückmeldung. Ideen gern in den [Discussions](https://github.com/bannanenbaer/fooodie/discussions/categories/ideas).

HTTP-Server aus der Python-Standardbibliothek ([`server.py`](fooodie/server.py)), SQLite ([`db.py`](fooodie/db.py)), eine
einzige Web-Komponente ([`card.js`](fooodie/card.js)) für Seitenleiste und Dashboard.
```bash
cd fooodie
python -m unittest discover -s tests -t .
```
Die Tests laufen im deutschen Modus (`FOOODIE_LANGUAGE=de`) und prüfen die deutschen Texte.

### Integration
Die Home-Assistant-Integration ([`custom_components/fooodie`](custom_components/fooodie)) ist ein dünner Adapter um denselben
Kern: [`api.py`](fooodie/api.py) beantwortet die API für beide, [`runtime.py`](fooodie/runtime.py) entscheidet, wohin
Einstellungen und Hintergrundarbeit gehen. [`tools/integration_build.py`](tools/integration_build.py) packt den Kern in die
Integration (erzeugt, nicht in git) und baut das HACS-Release-Paket; ihre Tests nutzen
pytest-homeassistant (Python 3.14):
```bash
pip install --require-hashes --no-deps -r tools/requirements-integration.txt
python tools/integration_build.py
python -m pytest --cov --cov-config=tests/coverage.ini
```
App und Integration haben immer dieselbe Version (`config.yaml` und `manifest.json`, geprüft von
`integration_build.py --check`).

Der Home-Assistant-Marketplace nimmt kein Repository, das auch eine App enthält. Deshalb wird die Integration in ein eigenes
Repository veröffentlicht: [`bannanenbaer/fooodie-integration`](https://github.com/bannanenbaer/fooodie-integration). Es wird
erzeugt und dort nie bearbeitet: Nach jedem signierten Release legt
[`integration-publish.yml`](.github/workflows/integration-publish.yml) die Ausgabe von
`python tools/integration_build.py --repo DIR` (die gebaute Integration, [`integration-repo/`](integration-repo) mit README,
`hacs.json` und Prüfungen, die Lizenz) dort ab, setzt dieselbe Version als Tag und hängt das signierte `fooodie.zip` an.
Änderungen an der Integration gehören deshalb immer in dieses Repository.

### Übersetzungen
Der Code enthält englische Texte; Deutsch liegt in [`de.json`](fooodie/de.json) (Server) und `FOOODIE_DE` (Karte). Code,
Kommentare und Datennamen sind englisch; Deutsch bleibt nur, wo es Daten sind – der deutsche Rezeptwortschatz
(Zutatenkatalog, Einordnungsmuster, Sprachsätze). [`migrate.py`](fooodie/migrate.py) überführt Daten von 0.7.0 (deutsche
Tabellen-, Spalten-, Einstellungs- und Dateinamen) in die aktuellen Namen.

Die eingebauten Sprachen liegen in `fooodie/languages/<code>.json`. Wenn du einen englischen Text hinzufügst oder änderst,
halte sie vollständig:
```bash
python tools/languages.py check                  # missing, extra and suspicious texts (exit code 1 on errors)
python tools/languages.py backfill --ai claude   # translate missing texts with an AI (key from ANTHROPIC_API_KEY;
                                                 # also openai, gemini, ollama), check and add them
python tools/languages.py pending                # or: export missing texts to tools/pending/ to translate by hand,
python tools/languages.py apply                  #     then check and add them
python tools/languages.py new pt --ai claude     # add a new built-in language
```
Jede Übersetzung wird geprüft: Platzhalter und Emoji erhalten, nichts mehr auf Englisch, die richtige Schrift, Du-Form,
Zeilenumbrüche, Länge. Dieselbe Prüfung läuft in der App nach einer KI-Übersetzung (Einstellungen → Sprache → Übersetzung
bearbeiten) und auf GitHub bei jedem Push ([`.github/workflows/check.yml`](.github/workflows/check.yml)).

Diese README und das Änderungsprotokoll gibt es in allen eingebauten Sprachen: `README.<code>.md` und
`fooodie/changelog/<code>.md` (Englisch: `README.md` und `fooodie/CHANGELOG.md`, das Home Assistant anzeigt). Ein Test prüft,
dass jede Sprache dieselben Versionen im Änderungsprotokoll hat.

### Sprachen der Einkaufsliste
Die Einkaufsliste versteht Zutaten, Einheiten und Mehrzahl auf Deutsch, Englisch, Spanisch, Französisch, Niederländisch und
Italienisch ([`ingredients.py`](fooodie/ingredients.py), [`ingredients_en.py`](fooodie/ingredients_en.py),
[`ingredients_world.py`](fooodie/ingredients_world.py)) und schreibt Einheiten, Packungen und Abteilungen in dieser Sprache.
Zeilen in anderen Sprachen schreibt die KI einmal in die Sprache der Liste um. Das Zusammenrechnen klappt am besten mit
metrischen Einheiten.

### Online-Demo
[`.github/workflows/pages.yml`](.github/workflows/pages.yml) veröffentlicht bei jedem Push auf `main` eine Demo auf GitHub
Pages. Sie nutzt die unveränderten [`panel.html`](fooodie/panel.html) und [`card.js`](fooodie/card.js) mit einer
Nachbildung ([`demo/mock.js`](demo/mock.js)), die die API im Browser beantwortet – kein Home Assistant, kein Netz, nichts
wird gespeichert. Die ausgedachte Familie und die Rezepte stehen in [`demo/recipes.json`](demo/recipes.json); die Bilder
zeichnet [`tools/demo.py`](tools/demo.py), das außerdem einmal die echte App auf einer temporären Datenbank laufen lässt,
um Rezeptdetails, Filter, Vorrat und Einkaufsliste zu berechnen. Lokal bauen und ansehen:
```bash
python tools/demo.py build _site
python -m http.server -d _site 8000     # then open http://localhost:8000 (?lang=de for German)
```

### Fertig gebaute Images
[`.github/workflows/images.yml`](.github/workflows/images.yml) baut das Image für amd64 und aarch64 bei jedem Push auf
`main`, der `fooodie/` berührt, und veröffentlicht es als `ghcr.io/bannanenbaer/{arch}-fooodie:<version>` (Pull-Requests
bauen nur). [`config.yaml`](fooodie/config.yaml) verweist Home Assistant darauf (`image:`), Installieren und Aktualisieren
ist also ein Download statt eines Baus auf dem Gerät. Eine veröffentlichte Version wird nie überschrieben: Für ein neues
Image `version` in [`config.yaml`](fooodie/config.yaml) erhöhen und die Erhöhung erst mergen, wenn der Code fertig ist.
Direkt nach so einem Merge kann das Update für die paar Minuten, die der Bau dauert, fehlschlagen. Um eine lokale Kopie
unter `/addons` zu testen, dort die Zeile `image:` entfernen, dann baut Home Assistant aus dem Dockerfile.
Die Images sind mit Cosign signiert (schlüssellos, GitHub OIDC). Die Sicherheitsbewertung von Home Assistant zählt das
heute nicht.

## Lizenz
Copyright (c) 2026 bannanenbaer (https://github.com/bannanenbaer/fooodie)

Ab dem nächsten Release nach 0.8.0 ist Fooodie freie Software unter der
[GNU Affero General Public License v3.0 oder neuer](LICENSE) (AGPL-3.0-or-later). Wer Fooodie oder eine geänderte Fassung
weitergibt oder eine geänderte Fassung als Dienst über ein Netzwerk anbietet, muss den vollständigen Quellcode unter
derselben Lizenz zugänglich machen.

Versionen bis einschließlich 0.8.0 (und ihre veröffentlichten Images) bleiben unter der PolyForm Noncommercial License 1.0.0.

<sub>Diese Übersetzung dient der Information; maßgeblich sind die englische [README](README.md) und der Text der [Lizenz](LICENSE).</sub>
