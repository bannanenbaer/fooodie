<p align="center"><img src="images/logo.png" alt="Fooodie" width="420"></p>

<h1 align="center">Fooodie voor Home Assistant</h1>

<p align="center">
  Plan samen de maaltijden van het gezin – recepten importeren, de week plannen, iedereen laten stemmen,<br>
  stap voor stap koken en de boodschappenlijst vullen, allemaal in Home Assistant.
</p>

<p align="center">
  <a href="https://www.bestpractices.dev/projects/17396"><img src="https://www.bestpractices.dev/projects/17396/badge" alt="OpenSSF Best Practices"></a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/bannanenbaer/fooodie"><img src="https://api.scorecard.dev/projects/github.com/bannanenbaer/fooodie/badge" alt="OpenSSF Scorecard"></a>
  <a href="https://api.reuse.software/info/github.com/bannanenbaer/fooodie"><img src="https://api.reuse.software/badge/github.com/bannanenbaer/fooodie" alt="REUSE status"></a>
  <a href="https://codecov.io/gh/bannanenbaer/fooodie"><img src="https://codecov.io/gh/bannanenbaer/fooodie/graph/badge.svg" alt="Codecov"></a>
</p>

<p align="center">

[English](README.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Français](README.fr.md) · [Italiano](README.it.md) · **Nederlands**

**[▶ Probeer de live demo](https://bannanenbaer.github.io/fooodie/?lang=nl)** – draait in je browser met een verzonnen gezin, er wordt niets opgeslagen.

AI-functies zijn optioneel – ook volledig lokaal met Ollama (AI-afbeeldingen dan met een eigen afbeeldingsserver, of uitgeschakeld; [AI](#ai-optioneel)).

</p>

<table align="center">
  <tr><th>Home Assistant OS / Supervised</th><th>Home Assistant Container / Core</th></tr>
  <tr><td align="center"><b>App</b> (aanbevolen)</td><td align="center"><b>Integratie</b> via HACS</td></tr>
  <tr>
    <td align="center"><a href="https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fbannanenbaer%2Ffooodie"><img src="https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg" alt="De repository van de Fooodie-app aan Home Assistant toevoegen"></a></td>
    <td align="center"><a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=bannanenbaer&amp;repository=fooodie-integration&amp;category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Fooodie openen in HACS"></a></td>
  </tr>
</table>

<p align="center">Twijfel je? Zie <a href="#app-of-integratie">App of integratie?</a></p>

**Talen:** Engels, Duits, Spaans, Frans, Nederlands en Italiaans zijn ingebouwd. Voor elke andere taal vertaalt de AI die je
koppelt de hele app naar de taal die in Home Assistant is ingesteld (Instellingen → Taal) – elke tekst kun je daarna in een
ingebouwde editor verbeteren.

**Inhoud:** [Functies](#functies) · [App of integratie?](#app-of-integratie) · [Installeren als app](#installeren-als-app) ·
[Installeren via HACS](#installeren-via-hacs-integratie) · [Overstappen van Mealie](#overstappen-van-mealie) ·
[Opties](#opties-selectie) · [Beveiliging](#beveiliging) · [Ontwikkeling](#ontwikkeling) · [Licentie](#licentie)

## Functies
<p align="center"><img src="images/screenshots/demo.gif" alt="Fooodie-demo: het weekplan, stemmen door te vegen, daarna de kookmodus" width="800"></p>

| Weekplan | Stemmen | Kookmodus | Boodschappenlijst |
|---|---|---|---|
| [<img src="images/screenshots/plan-phone.png" alt="Weekplan op een telefoon" width="190">](images/screenshots/plan-desktop.png) | [<img src="images/screenshots/vote-phone.png" alt="Stemmen door te vegen op een telefoon" width="190">](images/screenshots/vote-desktop.png) | [<img src="images/screenshots/cooking-phone.png" alt="Kookmodus op een telefoon" width="190">](images/screenshots/cooking-desktop.png) | [<img src="images/screenshots/shopping-phone.png" alt="Boodschappenlijst op een telefoon" width="190">](images/screenshots/shopping-desktop.png) |

<sub>Telefoonafbeeldingen – tik erop voor de desktopweergave. Gemaakt met [`tools/screenshots.py`](tools/screenshots.py) uit de [online demo](https://bannanenbaer.github.io/fooodie/) (verzonnen gezin en recepten, getekende afbeeldingen).</sub>

- **Recepten** – importeren via een link (schema.org-receptgegevens, ook afbeeldingen van de stappen), uit geplakte tekst,
  uit foto's of PDF's (tekstherkenning plus optioneel AI), via een bladwijzer voor sites die downloads blokkeren, of zelf
  schrijven.
- **Maaltijdplan met stemmen** – stel gerechten per dag voor, iedereen stemt (👍 / 👎 / ⭐), de meerderheid beslist;
  beheerders kunnen een dag vastleggen. Stemmen door te vegen vanuit een melding op de telefoon.
- **AI-plan** – vult vrije dagen met afwisselingsregels: alleen hoofdgerechten, door de week eenvoudig en goedkoop, geen
  vlees of hetzelfde bijgerecht twee keer achter elkaar, hetzelfde soort gerecht (burger, soep, curry …) hoogstens één keer
  per week, hetzelfde recept hoogstens om de 4 weken. Allergieën worden nooit ingepland, gerechten die niet in de smaak
  vallen minder vaak. Past er niets, dan kan het op het web het best beoordeelde recept zoeken en importeren.
- **Menu's** – voorgerecht, bijgerechten en nagerecht bij het gerecht van elke dag (recept of vrije tekst), opgenomen in de
  boodschappenlijst.
- **Kookmodus** – stap voor stap met de ingrediënten van elke stap, timers, porties omrekenen, liggende weergave.
  Een webpagina kan op een vergrendelde telefoon niet afgaan: laat timers daarvoor op een luidspreker omroepen
  of als pushmelding naar je telefoon sturen (instellingen, „Herinneringen & timers”).
- **Boodschappenlijst** – telt de ingrediënten van de gekozen gerechten op en vult een takenlijst in Home Assistant
  (ingebouwde boodschappenlijst, Bring!, Todoist …), gesorteerd op afdeling in de supermarkt. Begrijpt eenheden en namen in
  het Engels, Duits, Spaans, Frans, Nederlands en Italiaans („2 uien” + „1 ui”, „1 lb ground beef” + „500 g gehakt”,
  „2 cucharadas”, „3 gousses d'ail”); regels in een andere taal dan de lijst herschrijft de AI één keer, daarna worden ook
  die opgeteld.
- **Boodschappen bij winkels** (Duitsland) – zet het boodschappenlijstje in het winkelmandje bij Picnic, op een takenlijst of in je eigen script – alleen het winkelmandje, nooit een bestelling; zie [hieronder](#boodschappen-bij-winkels-duitsland).
- **Activiteiten** – dagen zonder koken (restjes, uit eten …) met een eigen frequentie en eigen weekdagen.
- **AI-afbeeldingen** – één klik schildert een foto voor recepten zonder afbeelding (afbeeldings-AI in Home Assistant, een
  AI-aanbieder zoals OpenAI of Gemini, je eigen afbeeldingsserver – Automatic1111/Forge, Fooocus of compatibel met OpenAI –
  of een gratis dienst). Bevalt een afbeelding niet? Vraag een nieuwe met een wens (“met meer noedels”); de oude blijft tot
  je de nieuwe neemt. Is er een tekst-AI ingesteld, dan krijgt die de titel, ingrediënten en stappen van het recept en je
  wens, en beschrijft het gerecht. De gekozen beeldservice krijgt die beschrijving, of anders de titel, hoofdingrediënten en
  je wens. Telefoonnummers en mailadressen worden weggelaten voor zover Fooodie ze herkent.
- **Voorraad** (optioneel) – barcodes scannen (Open Food Facts), houdbaarheidsdatums, minimumvoorraad.
- **Beoordelingen, allergieën en voorkeuren** – voorkeuren worden versleuteld opgeslagen en alleen aan de eigenaar getoond. Recept, kookmodus, tv en het geprinte recept markeren zonder namen wat iemand in het gezin niet mag eten; de spraakassistent zegt het ook. Veelvoorkomende allergenen (de 14 EU-allergenen, in alle zes talen) herkennen ook hun typische ingrediënten, bijv. „schaal- en weekdieren” → garnalen, mosselen.
  > **Let op:** Fooodie herkent allergenen alleen aan de woorden in de ingrediëntenlijst en de stappen en kan er een paar missen – bijv. in kant-en-klare producten, onder ongebruikelijke namen, bij typefouten of als sporen. Controleer de ingrediënten en de verpakking altijd zelf. Wij aanvaarden geen enkele verantwoordelijkheid.
- **Herinneringen** via de Home Assistant-app (stemmen, ontdooien, ontbrekende boodschappen).
- **Spraakassistent** – „Wat eten we vandaag?”, stap voor stap koken met je stem, boodschappenlijst, plannen en stemmen via
  Home Assistant Assist, in elke taal die Fooodie spreekt.
- **Talen** – Engels, Duits, Spaans, Frans, Nederlands en Italiaans ingebouwd, elke andere taal vertaald door de AI;
  recepten kun je op verzoek laten vertalen.

## App of integratie?
| | App (add-on) | Integratie (HACS) |
| --- | --- | --- |
| Home Assistant OS / Supervised | ✅ | ✅ |
| Home Assistant Container / Core | – (geen apps) | ✅ |
| Maaltijdplan, stemmen, AI-plan, kookmodus, boodschappenlijst, voorraad, herinneringen, spraakassistent, vertalingen | ✅ | ✅ |
| Zijbalkpaneel en dashboardkaart | ✅ (dashboardkaart via de Ingress van Home Assistant; `rest_command` als terugvaloptie) | ✅ (ingebouwd, niets in te stellen) |
| Wie is wie | de aanmelding bij Home Assistant via Ingress (zijbalk en dashboardkaarten); een API-sleutel in de `rest_command` bij de terugvaloptie | de aanmelding bij Home Assistant van elk verzoek |
| Importeren van webpagina's | importbrowser (Chromium) – ook pagina's die hun recept met JavaScript opbouwen | de pagina zoals geleverd (schema.org-receptgegevens); anders de bladwijzer of „Tekst plakken” |
| Foto's en PDF's | tekstherkenning (Tesseract, poppler) plus AI | alleen AI (PDF-tekst wordt zonder AI gelezen) |
| Afbeeldingen op een netwerkopslag (NAS), databaseback-up naar de NAS | ✅ | – (afbeeldingen in `/config/fooodie`, onderdeel van de HA-back-up) |
| Directe poort met API-sleutels | ✅ (optioneel) | – (langlevend toegangstoken op `/api/fooodie/…`) |
| Draait | in een eigen container | in het proces van Home Assistant |

**Welke kiezen?** Home Assistant OS of Supervised: de **app** – die kan alles en draait gescheiden van Home Assistant. Home
Assistant Container of Core: de **integratie**. Gebruik op dezelfde Home Assistant **maar één van de twee** – elk heeft een
eigen database, dus plannen, herinneringen en de boodschappenlijst zouden dubbel afgehandeld worden. De integratie
waarschuwt als ze de app ziet draaien (bij het toevoegen en als reparatie onder Instellingen → Systeem → Reparaties). Voor
een overstap is er nog geen automatische gegevensoverdracht: recepten komen mee via hun links (bulkimport) of Mealie.

## Installeren als app
[![De Fooodie-repository aan je Home Assistant toevoegen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fbannanenbaer%2Ffooodie)

1. Klik op de knop hierboven, of in Home Assistant: **Instellingen → Apps → App-winkel → ⋮ → Repository's**, voeg
   `https://github.com/bannanenbaer/fooodie` toe.
2. Installeer en start **Fooodie** en open het daarna in de zijbalk.
3. Een beheerder van Home Assistant krijgt een korte **inrichting**: wie plant en stemt (personen uit Home Assistant),
   welke AI gebruikt wordt, welke takenlijst de boodschappenlijst is, recepten uit Mealie en de bladwijzer, netwerkopslag
   voor afbeeldingen en de taal. Alles is later te wijzigen onder ⚙ Instellingen, en de inrichting kun je opnieuw starten
   via Instellingen → Gereedschap.

### AI (optioneel)
Kies er een in de inrichting of onder Instellingen → AI:
- **Een AI die al in Home Assistant is ingesteld** (integraties van Google, OpenAI, Anthropic, Ollama …) – het eenvoudigst;
  Fooodie ziet de sleutel nooit.
- **AI-aanbieders** als lijst, gevraagd in de volgorde die je instelt: **Ollama** (lokaal: adres, bijv.
  `http://ollama.local:11434`, en model), **Google Gemini**, **Anthropic Claude**, **OpenAI** en elke **met OpenAI
  compatibele** dienst (OpenRouter, LM Studio, LocalAI …). Sleutels worden in de app opgeslagen en nooit meer getoond.

Zonder AI werkt alles behalve: recepten lezen uit tekst/foto's, het voorstel van het AI-plan, AI-afbeeldingen, de app of
een recept vertalen, spraakzinnen voor door AI vertaalde talen en het begrijpen van regels op de boodschappenlijst in andere
talen.

### Dashboardkaart en spraakassistent
**De kaart laden (alleen app, eenmalig):** de integratie brengt de kaart zelf mee; sla bij de app
[`fooodie-loader.js`](https://raw.githubusercontent.com/bannanenbaer/fooodie/main/fooodie/fooodie-loader.js) op als `/config/www/fooodie-loader.js` (bestaat `/config/www` nog niet, maak de map aan en herstart Home Assistant één keer) en voeg `/local/fooodie-loader.js` toe onder
**Instellingen → Dashboards → ⋮ → Bronnen** als *JavaScript-module*. De lader opent een Ingress-sessie voor de
aangemelde gebruiker en laadt de kaart uit de geïnstalleerde app – die past altijd bij de app-versie en hoeft nooit te
worden bijgewerkt. Voorwaarde: het Fooodie-item in de zijbalk is zichtbaar voor de gebruiker (niet „Alleen beheerders”).

De dashboardkaart (`type: custom:fooodie-card`) praat met Fooodie via de Ingress van Home Assistant van de app, als de
aangemelde Home Assistant-gebruiker – zonder apparaatsleutel, verder niets in te stellen (de kaart vindt het paneel van de
Fooodie-app zelf; voor gebruikers die geen beheerder zijn, mag het niet verborgen zijn met „Alleen beheerders”). De
spraakassistent, en kaarten waar Ingress niet beschikbaar is, gebruiken twee REST-commando's. Voeg ze
toe aan `configuration.yaml` (of een pakket) en herstart Home Assistant één keer. De hostnaam staat onder
**Instellingen → Apps → Fooodie** („Hostnaam”, bijv. `a1b2c3d4-fooodie`):

```yaml
rest_command:
  fooodie_get:
    url: "http://a1b2c3d4-fooodie:8098/api/{{ path }}"
    method: get
    #headers:                                 # alleen voor kaarten zonder Ingress – zie hieronder
    #  X-Api-Key: !secret fooodie_read_key
    timeout: 20
  fooodie_post:
    url: "http://a1b2c3d4-fooodie:8098/api/{{ path }}"
    method: post
    content_type: "application/json; charset=utf-8"
    payload: "{{ (data | default({})) | to_json }}"
    timeout: 60
```

De uitgecommentarieerde regels `headers` (haal de `#` weg) zijn alleen nodig voor kaarten die Ingress niet kunnen gebruiken (kaartoptie `ingress: false`, of een geladen kaart die haar Ingress-sessie niet kan vernieuwen): maak onder ⚙ Instellingen → API-sleutels een sleutel met het recht
**„Alleen lezen”** en zet hem in `secrets.yaml` als `fooodie_read_key` en laad daarna de REST-commando's opnieuw (Ontwikkelhulpmiddelen → YAML) of herstart Home Assistant. Zulke kaarten tonen dan het plan en de recepten;
stemmen en plannen gaan via de zijbalk of een kaart die Ingress gebruikt. Een kaart met de optie `direct` praat zelf met
de directe poort van de app en krijgt daar alleen wat het thuisnetwerk krijgt. Hij toont geen plan meer: haal `direct` (of het oudere `direkt`) weg – de kaart gebruikt dan Ingress, of met `ingress: false` de REST-commando's met de sleutel hierboven. De regels `X-Fooodie-Key` van oudere
configuraties droegen apparaatsleutels en kunnen weg.

Tot versie 0.7.0 heetten deze variabelen `pfad` en `daten`. De kaart en de spraakassistent sturen beide namen mee, dus een
oudere configuratie blijft werken – maar stap over op `path` en `data` als je er toch mee bezig bent.

Zet daarna **Instellingen → Taal → Spraakassistent** aan. Fooodie maakt zelf de automatisering „Fooodie – voice assistant”
aan (zinnen in al zijn talen); uitzetten verwijdert haar weer.

**Je eigen automatiseringen** (boodschappenlijst vullen, barcode scannen) hebben sinds 0.9.2 een API-sleutel nodig: het
HA-adres alleen bewijst niets, andere apps in het hostnetwerk delen het. Maak onder ⚙ Instellingen → API-sleutels een
sleutel met het recht **„Alleen boodschappen”** (hij mag de boodschappenlijst vullen en barcodes scannen, verder niets
wijzigen), zet hem in `secrets.yaml` als `fooodie_api_key` en geef je automatiseringen een eigen REST-commando (niet
`fooodie_post`, dat de kaarten en de spraakassistent zonder sleutel gebruiken):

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

De sleutel hoort alleen in de header `X-Api-Key` – nooit in het adres (`?key=…`) of in `data`.

> **Wie zo'n sleutel kan gebruiken:** elke gebruiker van Home Assistant kan een `rest_command` met elk pad en alle
> gegevens aanroepen, ook wie in Fooodie alleen mag kijken of er niet in staat. Een sleutel daarin geeft iedereen de
> rechten ervan. Zet dus nooit een sleutel **„Volledig”** in een `rest_command`. Met **„Alleen boodschappen”** kunnen ze
> de lijst vullen en barcodes scannen, en de antwoorden tonen hun de geplande gerechten met hun dagen, welke
> ingrediënten daarvan in huis zijn en de namen van de personen in Fooodie. Wil je minder toestaan, schrijf dan het
> adres voluit (`…/api/shopping/fill`) in plaats van `{{ path }}`: dan zien ze de namen niet meer, maar de gerechten en
> die ingrediënten nog wel. Barcodes scannen heeft dan een eigen REST-commando nodig met `…/api/shopping/barcode`. Een
> sleutel **„Alleen lezen”** in `fooodie_get` toont hun het plan, de recepten en de voorraad van het gezin, ook als
> „Alleen de vermelde personen” aan staat: laat hem weg als je die instelling gebruikt.

### Apparaatsleutels (afgeschaft)
Tot 0.9.2.8 bevestigden dashboardkaarten hun apparaat en kregen ze een apparaatsleutel („Apparaat: iPad (App)” onder ⚙
Instellingen → API-sleutels). Sinds 0.9.2.10 praten de kaarten via Ingress met Fooodie, als de aangemelde Home
Assistant-gebruiker, dus apparaatsleutels zijn niet meer nodig: er worden geen nieuwe uitgegeven, de app verwijdert bij
het starten alle bestaande en de kaart wist de opgeslagen sleutel in de browser. Kaarten die Ingress niet kunnen
gebruiken, hebben in plaats daarvan een API-sleutel in de `rest_command` nodig (zie hierboven). Verwijder sleutels van
het type „Alleen boodschappen”, „Volledig” of „Alleen lezen” alleen als je weet dat geen automatisering of kaart ze nog
gebruikt.

## Installeren via HACS (integratie)
Voor **Home Assistant Container of Core** (daar zijn geen apps) – of als je liever een integratie hebt – is Fooodie ook
beschikbaar als aangepaste integratie via [HACS](https://hacs.xyz). Lees eerst [App of integratie?](#app-of-integratie).

[![De Fooodie-repository openen in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=bannanenbaer&repository=fooodie-integration&category=integration)

1. Installeer HACS als je dat nog niet hebt gedaan ([instructies](https://hacs.xyz/docs/use/)).
2. Klik op de knop hierboven (die opent Fooodie direct in de HACS van je Home Assistant en voegt het toe als aangepaste
   repository) – of in HACS: **⋮ → Aangepaste repository's**, voeg `https://github.com/bannanenbaer/fooodie-integration` toe met het
   type **Integratie**. HACS installeert de `fooodie.zip` van de nieuwste release van haar eigen repository
   [`fooodie-integration`](https://github.com/bannanenbaer/fooodie-integration), waar ze met elke Fooodie-release
   automatisch wordt gepubliceerd.
3. Download **Fooodie** in HACS en **herstart Home Assistant**.
4. **Instellingen → Apparaten & diensten → Integratie toevoegen → Fooodie** en bevestig.
   [![De Fooodie-integratie toevoegen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=fooodie)
5. Open **Fooodie** in de zijbalk. Een beheerder van Home Assistant krijgt dezelfde begeleide inrichting als in de app.
6. De dashboardkaart is er meteen: voeg een kaart van het type **Fooodie** toe (`type: custom:fooodie-card`) – geen bron en
   geen `rest_command` nodig.

**Eerder geïnstalleerd vanuit `bannanenbaer/fooodie`?** Verwijder in HACS die aangepaste repository (je gegevens in
`/config/fooodie` blijven), voeg `https://github.com/bannanenbaer/fooodie-integration` toe en download Fooodie opnieuw.
De integratie heeft een eigen repository omdat de Home Assistant-marketplace geen repository's aanneemt die ook een app
bevatten.

De gegevens staan in `/config/fooodie` (database, afbeeldingen, instellingen, talen) en zitten in elke back-up van Home
Assistant. Scripts en automatiseringen bereiken de API op `/api/fooodie/…` met een [langlevend
toegangstoken](https://www.home-assistant.io/docs/authentication/#your-account-profile) van de persoon voor wie ze handelen
(dezelfde paden als `/api/…` van de app).

**Prestaties:** de integratie draait *in* het proces van Home Assistant. Ze blokkeert nooit de event-loop van Home
Assistant – elke database-, afbeeldings-, PDF- en netwerktaak draait in de executor of in een eigen kleine worker-pool
(3 threads), achtergrondtaken draaien op timers, grote uploads zijn begrensd (64 MB) en afbeeldingen worden vanaf de schijf
gestreamd. De start blijft kort: de databasemigraties draaien na de inrichting op de achtergrond. Gemeten met de tests (zie
de pull request die de integratie toevoegde): inrichting ≈ 0,2 s, typische API-antwoorden 5–15 ms. Toch gebruiken
AI-verzoeken, imports en vertalingen processor en geheugen van de machine waarop Home Assistant draait – voelt Home
Assistant traag aan, of zie je „Detected blocking call” of andere fouten van `custom_components.fooodie` in het logboek,
[open dan een issue](https://github.com/bannanenbaer/fooodie/issues) met de logregels (Instellingen → Systeem → Logboeken)
en je versie van Home Assistant.

## Boodschappen bij winkels (Duitsland)
In Duitsland kan Fooodie de regels van je boodschappenlijstje in het **winkelmandje** van een onlinewinkel zetten. Zodra een
winkel aanstaat en klaar is, toont het venster **„Boodschappenlijstje”** bovenaan (stap 1) de knop **„🛒 In het winkelmandje
bij: Picnic”**. Die verstuurt de open regels die nu op het boodschappenlijstje in Home Assistant staan. Daarna toont Fooodie
per regel: ✓ in het winkelmandje (bij een takenlijst of een script: doorgegeven), ✗ de winkel vond niets, ? geen antwoord op
tijd – misschien in het winkelmandje, controleer het, … deze keer niet verstuurd (de 2 minuten van het versturen waren om). Bij meer dan 100 regels wordt de rest onder het resultaat geteld. Druk in beide gevallen op „Rest versturen”. Regels met ✗ worden eerst opnieuw geprobeerd. Is een heel blok niet gevonden, sluit dan het resultaat, pas die regels aan op het boodschappenlijstje in Home Assistant – anders formuleren, of voorlopig afvinken en weer toevoegen zodra de rest verstuurd is (een afgevinkte regel is niet meer open) – en open „Boodschappenlijstje” opnieuw. Regels met een gewicht, een volume of meerdere stuks („3 eieren”) gaan één keer in het winkelmandje en krijgen **„hoeveelheid controleren”** (niet bij een takenlijst): de winkel kiest het product en de verpakking. Alleen verpakkingen („2 blikken tomaten”, „casinobrood 3x”) worden geteld. **Controleer het winkelmandje altijd in de app van de winkel voordat je bestelt.**

Fooodie onthoudt wat het verstuurde en verstuurt niets dubbel: de knop toont hoeveel regels al verstuurd zijn, niet gevonden
regels worden bij de volgende keer opnieuw geprobeerd en „?”-regels tellen als verstuurd. „Alles opnieuw versturen” vraagt eerst en begint dan opnieuw (bij meer dan 100 regels daarna zoals gewoonlijk „Rest versturen”). Regels worden herkend aan hun tekst: een regel die vóór de volgende keer is afgevinkt en weer toegevoegd, telt als al verstuurd – gebruik daarvoor „Alles opnieuw versturen”.

- **Alleen het winkelmandje.** Fooodie bestelt nooit, betaalt nooit en boekt geen bezorgmoment. Het roept alleen
  Home Assistant-acties aan: de winkelmandje-actie van de winkelintegratie, `todo.add_item` op een gekozen lijst of een
  script dat een admin koos.
- **Wie mag versturen:** mensen die mogen plannen. Niet: API-sleutels van automatiseringen, mensen die alleen mogen kijken,
  de spraakassistent of anonieme aanroepen.
- **Instellen** (admins): ⚙ Instellingen → Boodschappen → „Boodschappenlijst in het winkelmandje zetten bij”. Er kunnen
  meerdere winkels aanstaan; elke winkel krijgt een eigen knop. Kies voor een takenlijst of een eigen script dat ook daaronder (een andere lijst dan het boodschappenlijstje zelf): „Takenlijst voor „Boodschappen bij winkels” (bijv. Bring!)” of „Eigen script voor „Boodschappen bij winkels”
  (krijgt de artikellijst)”. Alleen aangeboden als het land van Home Assistant Duitsland is.

| Winkel | Hoe | Stand |
|---|---|---|
| Picnic | officiële Home Assistant-integratie [Picnic](https://www.home-assistant.io/integrations/picnic/) | beschikbaar – zolang die niet is geïnstalleerd, tonen de instellingen de link „Picnic – installeren ↗” naar de instelling in Home Assistant |
| Knuspr, REWE, Flink | – | grijs: nog geen officiële integratie met een winkelmandje-actie; wordt vanzelf aangeboden zodra een integratie met die naam en een winkelmandje-actie is geïnstalleerd |
| Een takenlijst (bijv. Bring!) | `todo.add_item` | beschikbaar – de regels gaan ongewijzigd naar de lijst |
| Eigen koppeling | een Home Assistant-script | beschikbaar – zie hieronder |

**Picnic in drie stappen:** 1. Tik in de instellingen op „Picnic – installeren ↗” (of Home Assistant → Instellingen →
Apparaten & diensten → Integratie toevoegen → Picnic) en meld je aan **in Home Assistant** – Fooodie ziet je Picnic-gegevens
nooit. 2. Zet Picnic in Fooodie aan onder ⚙ Instellingen → Boodschappen. 3. Als het boodschappenlijstje gevuld is, open
„Boodschappenlijstje” opnieuw: de knop bovenaan zet de regels die er nu op staan in het Picnic-winkelmandje. Controleer het
winkelmandje in de Picnic-app en bestel daar.

**Eigen koppeling (script):** een admin kiest het script; Fooodie roept precies dat opgeslagen script aan – nooit een script
dat de browser noemt – en geeft de regels mee als `items`, elk met `text` (de regel), `what` (waarnaar gezocht wordt),
`amount` (hoeveel) en `check` (hoeveelheid controleren). Het script bepaalt wat het aanroept en hoort binnen ongeveer
30 seconden klaar te zijn; mislukt het, dan tonen al zijn regels ✗ en gaan ze bij de volgende keer opnieuw – wat het script al had toegevoegd, kan dan twee keer in het winkelmandje staan. Een voorbeeld met een voorbeeldactie:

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

Fooodie bewaart geen API-sleutels en geen inloggegevens van winkels. Een winkel met een **officiële** klant-API-sleutel kan
later worden toegevoegd – alleen een officiële sleutel, alleen met rechten voor het winkelmandje, ingevoerd door een admin,
bewaard zoals Fooodies andere geheimen en nooit naar de browser gestuurd. Zolang geen winkel dat aanbiedt, is er geen veld voor.

> **Let op:** de winkelintegraties zijn van derden; Fooodie geeft geen garantie dat ze werken of blijven werken. Onofficiële
> integraties (bijv. aangepaste integraties uit HACS) gebruiken interfaces die de winkel niet heeft gepubliceerd en kunnen in
> strijd zijn met de gebruiksvoorwaarden – gebruik op eigen risico. **Privacy:** de regels van je boodschappenlijstje gaan via
> de integratie naar de winkel – of, bij een takenlijst zoals Bring!, naar die dienst. Picnic, Knuspr, REWE, Flink en Bring!
> zijn merken van hun eigenaren; Fooodie is niet aan hen gelieerd en wordt niet door hen ondersteund.

## Overstappen van Mealie
Instellingen (⚙ in de zijbalk) → **Importeren** → **Overstappen van Mealie** (ook aangeboden in de inrichting) → „Recepten
uit Mealie kopiëren”. Is de Mealie-integratie in Home Assistant ingesteld, dan is dat alles. Anders vul je het adres van
Mealie en een API-token in (Mealie → profiel → API-tokens); het token wordt één keer gebruikt en niet opgeslagen. Recepten
komen mee met ingrediënten, stappen, porties, tijd, afbeelding en bronlink; opnieuw uitvoeren slaat over wat er al is.
Mealie zelf wordt niet gewijzigd.

## Opties (selectie)
| Optie | Betekenis |
|---|---|
| `language` | `auto` (taal van de HA-gebruiker, anders Engels), `en`, `de`, `es`, `fr`, `nl`, `it` – of elke door AI vertaalde taal |
| `voters`, `admins`, `read_only` | wie mag plannen/stemmen, wie beheerder is, wie alleen mag kijken (weergavenamen in HA) |
| `shopping_list` | takenentiteit die de app vult (standaard `todo.shopping_list`, leeg = uit) |
| `print_script` | optioneel script dat de boodschappenlijst afdrukt |
| `notify` | telefoons voor herinneringen: `Naam=mobile_app_xyz`, één per regel |
| `home_network_write` | wijzigingen uit het thuisnetwerk zonder HA alleen met een API-sleutel (standaard) |
| `voice_assistant` | `on` maakt de Home Assistant-automatisering voor Assist aan, `off` verwijdert haar |
| `ai_providers` | AI-aanbieders in de volgorde waarin ze gevraagd worden (ingesteld onder ⚙ Instellingen → AI) |

De instellingen worden in de app gewijzigd (⚙ Instellingen); de namen hierboven zijn de sleutels in haar
instellingenbestand en de API. Instellingen, database en bestanden van versie 0.7.0 (met Duitse namen) worden bij de eerste
start van 0.8.0 automatisch overgezet; een kopie van de oude database blijft bewaard als `/data/fooodie.db.before-0.8.0`.

## Beveiliging
- Alleen **beheerders van Home Assistant** kunnen de instellingen van Fooodie openen en wijzigen (bij Home Assistant
  gecontroleerd voor de aangemelde gebruiker). Kan Home Assistant dat niet zeggen, dan geldt de eigen `admins`-lijst van de app.
- Beheeracties (een dag vastleggen, een dag leegmaken, voor iedereen goedkeuren, verwijderen) hebben een gecontroleerde
  persoon nodig: de zijbalk (Ingress) of een API-sleutel.
- Dashboardkaarten sturen geen aanmelding en geen eigen sleutel mee: via Ingress vertelt de Supervisor Fooodie welke
  Home Assistant-gebruiker is aangemeld, net als in de zijbalk. Zonder Ingress lezen ze met de API-sleutel van hun
  `rest_command`.
- De spraakassistent beantwoordt alleen verzoeken uit een echte run van zijn eigen automatisering (Fooodie zoekt de run op
  in Home Assistant) en gebruikt de rechten van de persoon die sprak; spraaksatellieten tellen als het huishouden en stemmen nooit.
- Home Assistant slaat serviceaanroepen (`call_service`) op in zijn database. Aanmeldtokens en sleutels komen daar nooit
  in voor (kaarten sturen er geen; de API-sleutel van een `rest_command` blijft in `secrets.yaml`), maar de gegevens van
  de aanroepen wel. Voeg deze Recorder-uitzondering toe om ze uit de database en de back-ups te houden:

  ```yaml
  recorder:
    exclude:
      event_types:
        - call_service
  ```
- De importbrowser voor recepten kan geen adressen in het lokale netwerk bereiken en krijgt geen inloggegevens.
- De zijbalk gebruikt Home Assistant Ingress; de aangemelde HA-gebruiker komt van de Supervisor.
- De directe poort staat standaard uit. Zet je hem aan, dan is voor schrijven een API-sleutel nodig (aangemaakt in de
  instellingen van de app).
- Familiegegevens lezen via de directe poort vereist een API-sleutel.
- De boodschappenlijst vullen en barcodes scannen vereisen een API-sleutel of een bekende persoon (zijbalk, kaart via
  Ingress), ook vanuit Home Assistant zelf.
- Te veel onbekende sleutels vanaf één adres krijgen tien minuten lang 429. Apparaatsleutels van eerdere versies worden
  bij het starten van de app verwijderd.
- API-sleutels worden alleen als hashes opgeslagen, met een app-brede pepper (`key_pepper` in `/data`; in de
  integratie in de map `fooodie` van de configuratiemap van Home Assistant, meestal `/config/fooodie`). Elk verzoek wordt
  gecontroleerd met een HMAC-SHA256 van sleutel en pepper; daarnaast heeft elke sleutel een Argon2id-hash (64 MiB,
  willekeurige salt per sleutel), of PBKDF2-SHA256 met 600 000 iteraties waar het systeem geen Argon2id biedt.
  PBKDF2-hashes van oudere versies (200 000 iteraties) blijven geldig en worden vervangen zodra een gebruik dat toelaat.
  Uitzondering: een beschadigd pepperbestand (korter dan 32 bytes) wordt vervangen en bewaard als `key_pepper.short`;
  sleutels die daarmee zijn gemaakt, moeten opnieuw worden aangemaakt. Meldt de app dat de pepper niet kon worden
  opgeslagen, herstel dan eerst die opslag en herstart, en maak daarna de sleutels opnieuw aan. Sinds 0.8.0 zijn met 0.7.0
  aangemaakte API-sleutels ongeldig en moeten ze opnieuw worden aangemaakt.
- Allergieën en voorkeuren zijn versleuteld met AES-256-GCM, dat elk systeem kan lezen, en gebonden aan de persoon; de
  sleutel blijft in de `/data` van de app (in de integratie in de map `fooodie` van de configuratiemap van Home Assistant).
  Testversies van 0.9.2.9 sloegen ze op met AES-256-GCM-SIV; zulke items worden omgezet zodra de voorkeuren voor het eerst
  worden gelezen op een systeem met GCM-SIV (OpenSSL 3.2 of nieuwer) – een systeem zonder kan ze niet lezen:
  plannen houden er geen rekening mee (het logboek meldt het) en ze moeten opnieuw worden ingevoerd.
  Is de opslag van de sleutel nog niet klaar, dan wacht de omzetting en wordt ze opnieuw geprobeerd (het logboek meldt het);
  voordat je zulke gegevens naar een systeem zonder GCM-SIV verhuist, start je de app (de integratie: Home Assistant) opnieuw na de laatste keer dat de
  gegevens zijn teruggezet en open je de allergieën één keer: het logboek moet dan „GCM-SIV preferences entries converted to
  AES-256-GCM: N, not readable: 0” melden (elke N, ook 0) en geen „wait”-regel.
  Wordt de database zonder zijn sleutel (`preferences.key2`) teruggezet, dan wordt niets nieuws opgeslagen tot de
  bijbehorende sleutel terug is of die items in de zijbalk zijn verwijderd, waar ze als „niet leesbaar” staan (het logboek meldt het) – een nieuwe sleutel zou een van
  beide groepen onleesbaar maken.
- De app draait onder een eigen AppArmor-profiel ([`fooodie/apparmor.txt`](fooodie/apparmor.txt)), dat alleen toestaat wat
  ze nodig heeft; daarom geeft Home Assistant haar een 8 in plaats van een 7.

## Ontwikkeling
Actief onderhouden – fouten worden opgelost, nieuwe functies volgen op feedback. Ideeën zijn welkom in de [Discussions](https://github.com/bannanenbaer/fooodie/discussions/categories/ideas).

HTTP-server uit de standaardbibliotheek van Python ([`server.py`](fooodie/server.py)), SQLite ([`db.py`](fooodie/db.py)),
één enkele webcomponent ([`card.js`](fooodie/card.js)) voor zijbalk en dashboard.
```bash
cd fooodie
python -m unittest discover -s tests -t .
```
De tests draaien in Duitse modus (`FOOODIE_LANGUAGE=de`) en controleren de Duitse teksten.

### Integratie
De Home Assistant-integratie ([`custom_components/fooodie`](custom_components/fooodie)) is een dunne adapter rond dezelfde
kern: [`api.py`](fooodie/api.py) beantwoordt de API voor beide, [`runtime.py`](fooodie/runtime.py) bepaalt waar
instellingen en achtergrondwerk naartoe gaan. [`tools/integration_build.py`](tools/integration_build.py) bundelt de kern in
de integratie (gegenereerd, niet in git) en maakt het releasepakket voor HACS; de tests ervan gebruiken
pytest-homeassistant (Python 3.14):
```bash
pip install --require-hashes --no-deps -r tools/requirements-integration.txt
python tools/integration_build.py
python -m pytest --cov --cov-config=tests/coverage.ini
```
App en integratie hebben altijd dezelfde versie (`config.yaml` en `manifest.json`, gecontroleerd door
`integration_build.py --check`).

De Home Assistant-marketplace neemt geen repository op dat ook een app bevat, dus de integratie wordt gepubliceerd in een
eigen repository: [`bannanenbaer/fooodie-integration`](https://github.com/bannanenbaer/fooodie-integration). Dat wordt
gegenereerd en daar nooit bewerkt: na elke ondertekende release zet
[`integration-publish.yml`](.github/workflows/integration-publish.yml) de uitvoer van
`python tools/integration_build.py --repo DIR` (de gebouwde integratie, [`integration-repo/`](integration-repo) met README,
`hacs.json` en controles, de licentie) daar neer, tagt dezelfde versie en voegt de ondertekende `fooodie.zip` toe.
Wijzigingen aan de integratie horen daarom altijd in deze repository.

### Vertalingen
De code bevat de Engelse teksten; Duits staat in [`de.json`](fooodie/de.json) (server) en `FOOODIE_DE` (kaart). Code,
opmerkingen en gegevensnamen zijn Engels; Duits blijft alleen waar het gegevens zijn – de Duitse receptenwoordenschat
(ingrediëntencatalogus, indelingspatronen, spraakzinnen). [`migrate.py`](fooodie/migrate.py) zet gegevens die door 0.7.0
geschreven zijn (Duitse namen van tabellen, kolommen, instellingen en bestanden) om naar de huidige namen.

De ingebouwde talen staan in `fooodie/languages/<code>.json`. Als je een Engelse tekst toevoegt of wijzigt, houd ze dan
volledig:
```bash
python tools/languages.py check                  # missing, extra and suspicious texts (exit code 1 on errors)
python tools/languages.py backfill --ai claude   # translate missing texts with an AI (key from ANTHROPIC_API_KEY;
                                                 # also openai, gemini, ollama), check and add them
python tools/languages.py pending                # or: export missing texts to tools/pending/ to translate by hand,
python tools/languages.py apply                  #     then check and add them
python tools/languages.py new pt --ai claude     # add a new built-in language
```
Elke vertaling wordt gecontroleerd: plaatshouders en emoji behouden, niets meer in het Engels, het juiste schrift, de
informele aanspreekvorm, regeleinden, lengte. Dezelfde controle draait in de app na een AI-vertaling (Instellingen → Taal →
Vertaling bewerken) en op GitHub bij elke push ([`.github/workflows/check.yml`](.github/workflows/check.yml)).

Deze README en het wijzigingslogboek zijn beschikbaar in alle ingebouwde talen: `README.<code>.md` en
`fooodie/changelog/<code>.md` (Engels: `README.md` en `fooodie/CHANGELOG.md`, dat Home Assistant toont). Een test
controleert dat elke taal dezelfde versies in het logboek heeft.

### Talen van de boodschappenlijst
De boodschappenlijst begrijpt ingrediënten, eenheden en meervouden in het Duits, Engels, Spaans, Frans, Nederlands en
Italiaans ([`ingredients.py`](fooodie/ingredients.py), [`ingredients_en.py`](fooodie/ingredients_en.py),
[`ingredients_world.py`](fooodie/ingredients_world.py)) en schrijft eenheden, verpakkingen en afdelingen in die taal.
Regels in andere talen herschrijft de AI één keer naar de taal van de lijst. Optellen werkt het best met metrische eenheden.

### Online demo
[`.github/workflows/pages.yml`](.github/workflows/pages.yml) publiceert bij elke push naar `main` een demo op GitHub Pages.
Die draait de ongewijzigde [`panel.html`](fooodie/panel.html) en [`card.js`](fooodie/card.js) met een nagebootste laag
([`demo/mock.js`](demo/mock.js)) die de API in de browser beantwoordt – geen Home Assistant, geen netwerk, er wordt niets
opgeslagen. Het verzonnen gezin en de recepten staan in [`demo/recipes.json`](demo/recipes.json); de afbeeldingen worden
getekend door [`tools/demo.py`](tools/demo.py), dat ook één keer de echte app op een tijdelijke database draait om
receptdetails, filters, voorraad en boodschappenlijst te berekenen. Lokaal bouwen en bekijken:
```bash
python tools/demo.py build _site
python -m http.server -d _site 8000     # then open http://localhost:8000 (?lang=de for German)
```

### Kant-en-klare images
[`.github/workflows/images.yml`](.github/workflows/images.yml) bouwt de image voor amd64 en aarch64 bij elke push naar
`main` die `fooodie/` raakt, en publiceert haar als `ghcr.io/bannanenbaer/{arch}-fooodie:<version>` (pull requests bouwen
alleen). [`config.yaml`](fooodie/config.yaml) wijst Home Assistant ernaar (`image:`), dus installeren en bijwerken is een
download in plaats van een build op het apparaat. Een gepubliceerde versie wordt nooit overschreven: verhoog voor een nieuwe
image `version` in [`config.yaml`](fooodie/config.yaml) en merge die verhoging pas als de code klaar is. Vlak na zo'n merge
kan de update mislukken gedurende de paar minuten dat de build duurt. Om een lokale kopie onder `/addons` te testen,
verwijder je daar de regel `image:`; dan bouwt Home Assistant vanuit het Dockerfile. De images zijn ondertekend met Cosign
(zonder sleutel, GitHub OIDC). De beveiligingsbeoordeling van Home Assistant telt dat vandaag niet mee.

## Licentie
Copyright (c) 2026 bannanenbaer (https://github.com/bannanenbaer/fooodie)

Vanaf de eerstvolgende release na 0.8.0 is Fooodie vrije software onder de
[GNU Affero General Public License v3.0 of later](LICENSE) (AGPL-3.0-or-later). Wie Fooodie of een gewijzigde versie
verspreidt, of een gewijzigde versie als dienst via een netwerk aanbiedt, moet de volledige broncode onder dezelfde licentie
beschikbaar stellen.

Versies tot en met 0.8.0 (en hun gepubliceerde images) blijven onder de PolyForm Noncommercial License 1.0.0.

<sub>Deze vertaling is ter informatie; de Engelse [README](README.md) en de tekst van de [licentie](LICENSE) zijn bindend.</sub>
