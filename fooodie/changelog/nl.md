# Wijzigingslogboek

[English](../CHANGELOG.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Italiano](it.md) · **Nederlands**

## Unreleased

### Voor het bijwerken
- **Is er niemand toegevoegd in Fooodie, terwijl er al recepten of andere gegevens in staan? Dan blijft het na de update vergrendeld** – voor iedereen, ook op dashboardkaarten en voor de spraakassistent – tot een beheerder van Home Assistant de personen heeft toegevoegd: open „Fooodie” in de zijbalk en tik op „Personen toevoegen”. **Er gaat niets verloren:** recepten, plan en allergieën zijn er nog.
- **Vink iedereen aan die plant en stemt.** Daarbij wordt „Alleen de vermelde personen” ingeschakeld, tenzij je dit eerder zelf hebt ingesteld: alle anderen zien dan „Geen toegang”. Wil je dat niet, zet het dan in dezelfde stap uit. Wie alleen mag kijken, voeg je toe onder Instellingen → Personen.
- Zijn er al personen toegevoegd of is Fooodie nieuw geïnstalleerd, dan verandert er voor jou niets.

### Instellingen
- **Een beschadigd instellingenbestand wordt niet meer vervangen door een leeg bestand.** Fooodie gaat verder met de laatste goede stand, en een beheerder kan die in de instellingen terughalen. Is er ook geen kopie, dan blijft Fooodie vergrendeld tot een beheerder de instellingen opnieuw instelt.

### Home Assistant-integratie
- **Als Fooodie start, wordt afgesloten of niet kon starten, staat dat er nu in jouw taal** in plaats van in het Engels.

### Maaltijdplan
- **Voorgerechten, bijgerechten en desserts horen bij hun dag.** Je kunt ze op elke dag verwijderen, ook bij restjes of uit eten, en ze gaan mee als een dag wordt verplaatst of geruild – met alles wat voor de boodschappen is genoteerd.
- **“Uit het plan halen” verwijdert echt alles van een dag** en noemt het eerst in de vraag.
- **Het stemvenster gaat niet meer vanzelf open.** Een kleine “Stemmen (3)” rechtsboven toont hoeveel gerechten op je stem wachten; een tik opent ze, en de melding ook. Afgewezen gerechten tellen niet meer mee. Ben je voor een gerecht op een dag, dan vraagt die dag alleen nog naar gerechten die later zijn voorgesteld. Het venster zegt nu ook wanneer een gerecht door een allergie niet voor iedereen geschikt is, wanneer allergieën op dat moment niet gecontroleerd kunnen worden of wanneer de ingrediënten niet volledig zijn gelezen.
- **Een stem telt alleen nog voor het gerecht dat je ziet.** Werd het nieuwste voorstel ingetrokken en een ander gedaan, dan kon een nog open pagina voor het nieuwe gerecht stemmen. Hetzelfde geldt voor allergieën en dingen die iemand niet lust, pakken in de voorraad, notities bij recepten, filters, activiteiten en toegangssleutels: een nog open pagina kan niet meer per ongeluk een nieuwer item verwijderen of wijzigen. Daarvoor maakt de eerste start na de update de betrokken lijsten in de database opnieuw aan; een kopie van ervoor blijft 30 dagen bewaard als `fooodie.db.before-rebuild` naast de database.

### Boodschappen
- **Diepvriesmaïs heeft een eigen regel op de boodschappenlijst** en wordt geen maïs uit blik meer. Heb je het in de voorraad, haal het daar dan van de maïs af en voeg het opnieuw toe: tot nu toe stond het er als maïs.
- **Diepvriesproducten heten op de boodschappenlijst ook zo:** ‘Diepvries spinazie’ wordt geen ‘Spinazie’ meer en staat bij de diepvriesproducten. Ook bij de winkel wordt nu het diepvriesproduct gezocht.
- **Meer regels met een keuze houden hun naam:** ‘300 g verse of bevroren frambozen’ staat als ‘Frambozen’ op de boodschappenlijst.
- **Sperziebonen hebben een eigen regel op de boodschappenlijst**, bij de groente, ook die uit Duitse, Engelse of Franse recepten. In Duitse recepten geldt hetzelfde voor elke soort bessen. Wat in de voorraad, bij de minimumvoorraad of onder ‘altijd in huis’ met de algemene naam bonen of bessen staat (‘beans’, ‘haricots’, ‘Bohnen’, ‘Beeren’), telt daar niet meer voor: voeg het daar opnieuw toe.
- **Meer ingrediëntregels worden gelezen zoals ze bedoeld zijn:** de grootte van een blik hoort niet meer bij de naam, ‘tonijn in olie’ is tonijn en ‘zout + peper’ zijn twee regels.
- **Diepvriesproducten en groente en fruit uit blik tellen na het winkelen 60 dagen als in huis**, ook als de verse maar tot zondag tellen.
- **In de voorraad staan diepvriesproducten nu bij de diepvries**, zoals ‘Diepvries spinazie’. Is er verse en diepgevroren spinazie, dan blijft alles bij de groente. Vraag je met je stem naar een ingrediënt, dan antwoordt Fooodie nu precies daarover als het er is, en niet over een ander product met hetzelfde woord in de naam.

## 0.9.3.7 – bronadressen van recepten worden nu gecontroleerd

- **De bron van een recept wordt alleen een link als het een webadres is** (http:// of https://). Al het andere blijft behouden en wordt als tekst getoond.

## 0.9.3.6 – de kookmodus blijft open als de wifi wegvalt

### Kookmodus
- **Opgelost: de kookmodus sloot zichzelf als de verbinding even weg was.** Recept en stap blijven nu op het scherm, je kunt verder bladeren en lopende wekkers tellen door.
- **Na het herladen van de pagina** gaat het verder met hetzelfde recept, dezelfde stap en dezelfde wekkers, in dezelfde browser en tot 90 minuten na de laatste aanraking. Alleen een notitie die nog niet is opgeslagen gaat verloren.
- **Een lopende wekker stopt pas na een tweede tik.** Gaat hij af, dan is één tik genoeg; een herhalende wekker houdt dan zijn volgende tijden.
- **Getypte notities die nog niet zijn opgeslagen** blijven staan als je verder bladert.
- **Voor wandtablets:** de browsergebeurtenis `fooodie-cooking` vertelt een script wanneer de kookmodus opent en sluit (zie de documentatie).

### Allergieën
- **Meer gerechten en levensmiddelen worden herkend,** en het plan toont „niet voor iedereen geschikt” bovenaan de dag, ook bij voorgerechten, bijgerechten en desserts.
- **⚠ Fooodie kan toch een allergeen missen: lees altijd zelf de verpakking. Wij aanvaarden geen verantwoordelijkheid.**

### Boodschappen
- **De lijst sorteren verandert geen hoeveelheid meer.** Enkelvoud en meervoud worden opgeteld, en een regel met twee eenheden houdt ze allebei.

### Recepten, foto's en planning
- **Stapafbeeldingen volgen hun stap** als je stappen toevoegt, verwijdert of verplaatst. Is de netwerkmap niet bereikbaar, dan zegt Fooodie dat en verandert er niets.
- **Duidelijkere meldingen** als op een receptpagina ingrediënten of stappen ontbreken, of als een foto niet kan worden opgeslagen.
- **Wat het laatste bezoek op het scherm liet staan,** wordt met het actuele plan vergeleken voordat er iets verandert.
- **De tv-weergave** laadt ook zonder planningsronde, en de kalender toont zeven dagen gelijkmatig.

## 0.9.3.5 – de app start weer na de update

- **Opgelost: na de update naar 0.9.3.4 startte de app niet** al vanaf enkele tientallen recepten en probeerde het steeds opnieuw. De beveiliging van de app (AppArmor) weigerde de database een tijdelijk bestand dat ze nodig heeft om de recepten opnieuw op te bouwen.
- **Er zijn geen gegevens verloren gegaan.** De mislukte ombouw werd elke keer volledig teruggedraaid. Heb je er last van, werk dan gewoon bij naar 0.9.3.5: recepten, foto's, planning, stemmen en sterren zijn er nog. Start de app na de update niet vanzelf, druk dan op „Starten”. Verwijder de app niet.
- **Voortaan gecontroleerd vóór elke versie:** de update met een gevulde database en de echte beveiliging.
- Alles wat nieuw is sinds 0.9.3.3 staat onder 0.9.3.4.

## 0.9.3.4 – een boodschappenlijst die je wijzigingen respecteert, meer allergiewaarschuwingen, opgeruimde instellingen

### Voor de update
- **⚠ Maak eerst een back-up van de app.** De update bouwt de database om, en alleen met deze back-up kun je terug naar 0.9.3.3.
- **⚠ AppArmor 3.0 of nieuwer is vereist.** Home Assistant OS heeft het al; op een eigen Linux hebben Debian vanaf 12 en Ubuntu vanaf 22.04 het, en op oudere systemen start de app mogelijk niet.

### Het belangrijkste
- **De boodschappenlijst gaat zorgvuldiger met je wijzigingen om:** wat je afvinkt of hernoemt blijft in de regel behouden, ook terwijl ze wordt geschreven.
- **Veel meer allergiewaarschuwingen.** Fooodie kan toch iets missen: lees altijd zelf de verpakking.
- **Stemmen gaan niet meer ongemerkt verloren.**
- **De instellingen zijn opgeruimd.**
- **AI-afbeeldingen laten zien wat er echt in het gerecht zit.**

### Boodschappen
- **Afgevinkt betekent in huis:** Fooodie onthoudt houdbare dingen 60 dagen en verse tot zondag, en laat ze van de volgende lijst weg tot een gerecht ze heeft opgemaakt. Een tik op de boodschappenherinnering opent „Nog te kopen” met „Heb ik nog” bij elk ingrediënt.
- **Je wijzigingen blijven:** wat je afvinkt of hernoemt terwijl de lijst wordt geschreven, staat er in de regel niet nog een keer op, en eigen toevoegingen aan regels van Fooodie, zoals „Gember (bio)”, blijven. Mislukt het schrijven, dan staat er nooit minder op de lijst dan ervoor.
- **„Op”:** wat je onder het voorbeeld aantikt, komt nu echt op de lijst.
- **Nieuw, standaard uit – „Vers kort van tevoren”:** vlees, vis, brood, salade en dergelijke komen pas 1–4 dagen (naar keuze) voor het koken of voorbereiden op de lijst.
- **Nieuw, standaard uit – „Hele dag in huis”:** één knop zegt dat alles voor een dag er is.
- **Nauwkeuriger:** elk gerecht en elke gang kies je apart, en wat je zelf maakt, zoals „400 ml marinade”, blijft van de lijst als het recept er een eigen deel voor heeft („Voor de marinade”). „2 brood” wordt „2 broden”.

### Allergieën
- **Er wordt meer herkend, in alle zes talen:** vis-, pasta- en kaassoorten, gerechten, kant-en-klare producten en kruiden (zoals worst en kerriepoeder voor selderij en mosterd), en ingrediënten die alleen in een stap staan. Bij twijfel waarschuwt Fooodie, en als je allergieën niet te lezen zijn, plant de AI niets.
- **⚠ Fooodie kan toch een allergeen missen: lees altijd zelf de verpakking. Wij aanvaarden geen verantwoordelijkheid.**

### Recepten en afbeeldingen
- **Sterren in het recept:** je kunt direct in het geopende recept beoordelen en ziet het gemiddelde van alle beoordelingen.
- **AI-afbeeldingen:** de beeld-AI krijgt de hoofdingrediënten en het soort gerecht. Onder „🖼 Afbeelding wijzigen” vind je „✨ Nieuwe AI-afbeelding”, ook met een wens, en „🗑 Afbeelding verwijderen”.
- **Tekst plakken:** een tekst met een naam en duidelijke kopjes wordt helemaal zonder AI gelezen. Lukt het een AI niet, dan wordt de volgende ingestelde gevraagd.
- **Na de update haalt Fooodie de receptpagina's nog één keer op (alleen app):** bij geïmporteerde recepten zonder tussenkopjes („Voor de saus”) vult het die langzaam op de achtergrond aan; hoeveelheden, stappen en afbeeldingen blijven zoals ze zijn. Met „↩ Ingrediënten als eerder” in de recepteditor maak je het ongedaan.
- **⚠ Verwijderde tussenkopjes kunnen daarbij één keer terugkomen,** als je ze in een oudere versie met de hand had weggehaald.
- **⚠ Receptpagina's die alleen via IPv6 bereikbaar zijn,** kunnen niet meer worden geïmporteerd.
- **Receptenpagina en zoeken:** recepten zonder bron of met een importfout staan weer in de lijst. Eenvoudige wensen werken in het Duits en Engels („ohne Pilze”, „without mushrooms”).

### Plannen en koken
- **Stemmen:** kan een stem bij het vegen niet worden opgeslagen, dan blijft het gerecht staan en zie je de reden, in plaats van „Klaar – bedankt!”.
- **Op tijd voorbereiden:** in Duitse en Engelse recepten herkent Fooodie stappen die de dag ervoor of eerder beginnen, zoals marineren. Staat „Herinnering voor ontdooien en voorbereiden” aan, dan krijg je 's avonds bericht.
- **Wekkers:** de ⏱-knop zit nu in de kookmodus. Onbereikbare luidsprekers worden overgeslagen en genoemd.
- **Voorraad:** „Gekookt” boekt een gerecht maar één keer af, en ontbrekende pakken worden naar boven afgerond.

### Bediening
- **Instellingen:** zes onderdelen, één regel per instelling, zeldzame dingen achter „Meer instellingen”.
- **Sneller:** het laatste plan verschijnt meteen, het nieuwe vlak daarna. Op een telefoon springt de pagina bij het openen van een dag niet meer naar boven.
- **Toegankelijkheid:** dialogen werken met toetsenbord en schermlezer.

### Techniek en beveiliging
- **Beveiliging:** de bevindingen van twee beveiligingsscans in december 2026 zijn opgelost. Een opgeslagen AI-sleutel gaat nooit mee naar een andere aanbieder of server.
- **Afdrukken:** breekt het antwoord van de printer af, dan wordt de pagina niet dubbel verstuurd. Zonder ingestelde printer kan alleen een beheerder er een laten zoeken.
- **Stoppen:** de app sluit zichzelf af als Home Assistant hem stopt, en maakt een lopende wijziging zo mogelijk nog af.
- **Integratie (HACS):** een mislukte start wordt meteen gemeld en opnieuw geprobeerd. Pdf's worden gelezen met pypdf 7.4.2, dat een beveiligingslek dicht.

## 0.9.3.3 – kookwekkers die doorlopen en zich aankondigen, nieuwe functies standaard uit
- **Eigen wekkers:** de ⏱-knop in de balk zet eigen wekkers – één keer, „elke 30 minuten, 4 keer” of „dagelijks om 18:00, 3 dagen” – en wie een push krijgt als hij afgaat (alleen wie mag plannen; een kiosktablet nooit). Stapwekkers begrijpen nu ook minuten en uren in het Engels, Frans, Spaans, Italiaans en Nederlands, en „1 uur 30 minuten”.
- **Kookwekkers:** een stapwekker gaat nu af als een eierwekker, de schermrand knippert rood en de telefoon trilt tot je op de wekker tikt. Bij een bereik („10–12 minuten”) geldt de laagste waarde.
- **Wekkers lopen door:** Fooodie houdt ze zelf bij – de kookmodus sluiten, een ander apparaat, een herstart of crash houden ze niet meer tegen, en elke wekker gaat precies één keer af. Buiten de kookmodus toont een balk op de kaart de lopende wekkers; is er een klaar, dan wordt die rood en gaat af tot je tikt – op een geopende Fooodie-pagina. Een wekker die op één apparaat is gestopt, is ook op de andere weg. Reageert niemand, dan zwijgt hij na 12 uur.
- **Aankondiging (standaard uit):** onder Instellingen → Herinneringen kan een wekker die afgaat worden aangekondigd op speakers – elk met eigen volume, daarna terug zoals het was –, via een eigen script of als kritieke push die ook in stille modus klinkt.
- **Nieuwe functies staan bij een nieuwe installatie uit:** recepten zoeken op het web, herinneringen en AI-afbeeldingen. Een bestaande installatie houdt wat ze had. Zonder ingestelde AI zijn de AI-knoppen verborgen.
- **Stappen:** een stap die alleen naar de receptpagina verwijst („bekijk de video hierboven”) staat onder de stappen, niet als kookstap.
- **Geen merknamen:** „Backin” wordt bakpoeder, „REWE Beste Wahl Butter” boter – in het recept, de stappen en op de boodschappenlijst.
- **Kookmodus:** een „Tip:”-stap wordt een ⓘ om open te klappen bij de stap ervoor; groeten aan het eind schuiven onder de stappen.
- **Herinneringen:** restjes, uit eten en je eigen activiteiten melden niet meer „staat nog niet op de boodschappenlijst”.
- **Import van meerdere links:** elk recept wordt nu nagekeken zoals een losse link – „Recept 1 van 3” met Accepteren of Weggooien, het volgende pas na jouw beslissing. Een link die nog openstaat om na te kijken komt eerst; sluit je tussendoor, dan wachten de rest onder „Nakijken”. Het Home Assistant-script „Recepten importeren” neemt ze nog steeds direct over.
- Accepteren en Weggooien op hetzelfde moment (twee tikken of twee apparaten) kunnen een net geaccepteerd recept niet meer verwijderen.
- Meldingen: zonder ingestelde AI zegt Fooodie waar je er een kiest (in plaats van een leeg „AI niet bereikbaar –”); een foto of pdf met alleen de AI uit Home Assistant zegt dat afbeeldingen een eigen AI nodig hebben. Een lege stapnotitie in de kookmodus wordt gemeld; na een geslaagd „Toevoegen” van een allergie verdwijnt de oude foutmelding.
- Dashboardkaart: de knoppen in de balk (AI-plan, Ter stemming leggen, Tv beëindigen, Verpakking scannen) tonen het draaiende teken zolang ze bezig zijn, ook nadat de kaart opnieuw is getekend.

## 0.9.3.1 – correcties na het testen van 0.9.3
- Boodschappen bij winkels: een aantal stuks („2 bananen”) gaat niet meer als 2 verpakkingen naar het winkelmandje, maar als één artikel met „hoeveelheid controleren”; verpakkingswoorden zoals „2 flessen” of „1 bakje” worden in alle zes talen herkend. Instellingen → Boodschappen: het scriptveld linkt naar het maken van een script in Home Assistant, de eigen boodschappenlijst wordt niet meer als takenbestemming aangeboden, en winkels die alleen nog niet zijn ingesteld zien er niet meer uitgeschakeld uit.
- Dashboardkaart: je ziet nu meteen dat een knop is ingedrukt – een klein draaiend teken zolang hij bezig is; een instelling die met een tik verandert wordt kort bevestigd (bij het typen van tekst alleen de regel onder de velden); „Afdrukken …” blijft tot de printer antwoordt; niets nieuws voor het winkelmandje is een kort bericht in plaats van een leeg venster; een import zonder link, tekst of foto zegt wat er ontbreekt, en een te korte geplakte recepttekst zegt dat er minstens 150 tekens nodig zijn; dagen waarvoor de AI nog een recept zoekt worden elke 15 seconden opnieuw bekeken.
- Voor ontwikkelaars: twee tests die af en toe mislukten zijn nu betrouwbaar.

## 0.9.3 – boodschappen bij winkels, kookmodus met tussenstappen
- **Boodschappen bij winkels (Duitsland):** het venster „Boodschappenlijstje” kan de open regels van het boodschappenlijstje in Home Assistant in het winkelmandje bij Picnic zetten (officiële integratie), doorgeven aan een takenlijst zoals Bring! of aan een script dat een admin koos. Alleen het winkelmandje – Fooodie bestelt en betaalt nooit. Per regel toont het gevonden / niet gevonden / onduidelijk, markeert gewichten en volumes met „hoeveelheid controleren” en verstuurt geen regel dubbel (een script dat halverwege mislukt, kan regels achterlaten die opnieuw gaan – zie de README). Alleen mensen die mogen plannen kunnen versturen; instellen onder ⚙ Instellingen → Boodschappen. Knuspr, REWE en Flink staan grijs tot er een integratie met een winkelmandje-actie is. In de README staan de Picnic-handleiding, een voorbeeldscript en de opmerkingen over integraties van derden en privacy.
- **Kookmodus:** een stap die iets uit een eerdere stap gebruikt (marinade, saus, deeg …) toont „Marinade · uit stap 2”; een tik springt naar die stap. Hoeveelheden in de stapteksten volgen nu de porties – alleen waar na de hoeveelheid een ingrediënt uit de lijst volgt.
- Dashboardkaart: de balk past in een smalle dashboardkolom (compact naar de breedte van de kaart); „alleen bekijken” is vertaald.
- Integratie (HACS): het instellingenvenster toont de kaart van de geïnstalleerde release, geen oude uit de cache; de melding is duidelijker en lange keuzes worden niet meer afgekapt. De eigen code van de integratie is voor 100 % getest.

## 0.9.2.11 – kleine correcties aan de kaart
- Dashboardkaart: als de Ingress van Home Assistant de app even niet bereikt (502/503/504, bijv. tijdens een herstart), wacht de kaart 2 s en vraagt een opvraging nog één keer in plaats van een fout te tonen; wijzigingen worden nooit herhaald.
- API-sleutels: de helptekst noemt het interne adres `http://<hostname>:8098/api/…` voor aanroepen vanuit Home Assistant, omdat de directe poort standaard uit staat; „laatst gebruikt” toont een vertaald „nooit”.

## 0.9.2.10 – opmerkingen uit de reviews opgelost, sterkere versleuteling
- **Dashboardkaart met alleen de app:** de nieuwe `fooodie-loader.js`, eenmaal opgeslagen in `/config/www/` en toegevoegd als dashboardbron, laadt de kaart via Ingress uit de geïnstalleerde app – zonder integratie, zonder directe poort, zonder sleutel, en hij past altijd bij de app-versie (zie de README).
- **Dashboardkaart zonder apparaatsleutels:** de kaart praat nu via de Ingress van Home Assistant met Fooodie, als de aangemelde gebruiker – net als de zijbalk. Geen apparaatbevestiging, geen nieuwe apparaatsleutels, afbeeldingen laden direct. Waar Ingress niet beschikbaar is (kaartoptie `ingress: false`), gebruikt de kaart zoals voorheen haar REST-opdrachten.
- **Apparaatsleutels afgeschaft:** dashboardkaarten bevestigen hun apparaat niet meer. De app geeft geen apparaatsleutels meer uit en verwijdert bij het starten alle bestaande; de kaart wist de sleutel die ze had opgeslagen. Kaarten die Ingress niet kunnen gebruiken (kaartoptie `ingress: false`, of een geladen kaart die haar Ingress-sessie niet kan vernieuwen) hebben een API-sleutel in hun `rest_command` nodig, bijv. een sleutel „Alleen lezen” in `fooodie_get` (zie de README); de regels `X-Fooodie-Key` kunnen weg. Beveiliging: het adres van Home Assistant Core alleen bewijst niets meer – andere apps in het hostnetwerk delen het. Zonder API-sleutel leest een verzoek van daar alleen wat het thuisnetwerk leest (pagina, afbeeldingen, teksten), en de status voor aanroepers zonder sleutel laat de namen van de familie weg.
- Netwerkbescherming: 6to4-adressen (2002::/16) worden helemaal geweigerd – waar zo'n pakket uitkomt, bepaalt een relay; een lege query („…/r?”) wordt verstuurd zoals hij is; de eigen adressen van de machine komen eerst van zijn interfaces, zodat een hangend DNS-antwoord voor zijn naam het verversen niet meer tegenhoudt. Import: stapafbeeldingen worden alleen van de receptpagina zelf gelezen, niet van een pagina waarnaar die tijdens het scrollen doorging.
- Recepten: konden de notities direct na het opslaan van een wijziging niet worden gelezen, dan houdt de kaart die weergave niet meer vast – bij de volgende keer openen wordt het recept met notities opnieuw gelezen.
- Beveiliging, netwerkbescherming: IPv6-adressen die naar een IPv4-adres tunnelen (NAT64, 6to4, IPv4-compatibel) worden beoordeeld op het adres erin, site-local fec0::/10 wordt geweigerd, en de eigen adressen van de machine (IPv4 en elk IPv6-adres van de interfaces, elke 5 minuten opnieuw bepaald) tellen als intern – zolang er geen bekend is, alle. De gratis beeldendienst gaat door dezelfde controle, en de importbrowser heeft geen SharedWorker.
- Beveiliging, toegang: wie alleen mag bekijken vult de boodschappenlijst niet meer en boekt geen verpakkingen meer uit de voorraad (automatiseringen houden hun API-sleutels); de uploadgrens van 200 MB geldt alleen voor wie mag plannen; het vullen van de lijst wacht hoogstens 5 s op een lopende vulling; één termijn voor de eerste regel en de headers van een verzoek, hoogstens 200 open verbindingen; een onbekende sleutel wordt alleen afgeremd zolang er sleutels van vóór 0.9.2 bestaan, anders moet de kaart zich opnieuw bevestigen.
- Beveiliging, AI: de tekst van een geïmporteerd recept kan de antwoorden van de AI voor andere recepten niet meer sturen. Het indelen van recepten en de AI-filters sturen recepten als gegevens met een duidelijke melding en laten titels of ingrediënten weg die de AI aanspreken; alleen recepten van dezelfde website delen één verzoek. Ingrediëntregels voor de boodschappenlijst worden recept voor recept herschreven en alleen voor dat recept onthouden; een herschrijving die de hoeveelheid verandert (een aantal stuks, of de hoeveelheid na omrekenen van de eenheid) wordt niet bewaard.
- Instellingen: een naam in zowel „Mag plannen en stemmen” als „Mag alleen bekijken” wordt bij opslaan nu geweigerd (die hield stil het stemrecht) en bij de start in het logboek genoemd – zo'n opslag werkte voorheen. Zolang de gebruikerslijst van Home Assistant niet leesbaar is, mogen alleen de beheerders van de app instellingen wijzigen. Beveiliging: met de spraakassistent uit worden zijn verzoeken meteen beantwoord, zonder iets aan Home Assistant te vragen; met de voorraad uit bestaan zijn routes – ook het scannen van barcodes – niet (alleen het overzicht dat de kaart bij de start opvraagt blijft); de importlijst is voor beheerders, een losse import voor hen en voor wie hem startte; de serverheader noemt alleen de app; alleen de wijziging van een bekende persoon of een via spraak laadt de tv-planning opnieuw.
- **Integratie (HACS):** de integratie heeft nu een eigen repository, [bannanenbaer/fooodie-integration](https://github.com/bannanenbaer/fooodie-integration) – de Home Assistant-marketplace neemt geen repository op dat ook een app bevat. Ze wordt daar bij elke release automatisch gepubliceerd, met hetzelfde versienummer en de ondertekende `fooodie.zip`. Eerder via HACS uit `bannanenbaer/fooodie` geïnstalleerd? Verwijder in HACS die aangepaste repository (je gegevens in `/config/fooodie` blijven), voeg `bannanenbaer/fooodie-integration` toe en download Fooodie opnieuw. Voor de app verandert er niets.
- Allergieën: de veelvoorkomende allergieën volgen nu de 14 allergenen van de Europese verordening over voedselinformatie (plus de lijsten van de VS en Canada) en herkennen hun typische ingrediënten in alle zes talen – „schaal- en weekdieren” vindt ook garnalen en mosselen, „melk” ook boter en kaas, „gluten” ook spelt en couscous, samengestelde woorden inbegrepen. Bij twijfel waarschuwt Fooodie. Nieuwe keuzes: lupine en sulfieten. Een opmerking zegt duidelijk dat Fooodie allergenen kan missen en geen verantwoordelijkheid neemt; een wekelijkse controle meldt het als de officiële lijsten veranderen.
- Boodschappenlijst (Einkaufsliste-integratie): bij het hernoemen van een item komt eerst de nieuwe naam erbij – lukt dat niet, dan blijft het oude item staan in plaats van te verdwijnen. Items met een koppelteken zoals „Coca-Cola” worden weer afgevinkt.
- Printer: de gekozen printer blijft bewaard na een herstart van de app. Een adres met `ipps://` wordt nu met een duidelijke melding geweigerd in plaats van onversleuteld te printen – gebruik `ipp://` of alleen het adres.
- Importeren: vraag-en-antwoordsecties worden ook weggelaten in Franse, Spaanse, Italiaanse en Nederlandse recepten, en bij koppen zoals „Veelgestelde vragen over het recept”.
- Dashboardkaart: de begroeting die naar allergieën vraagt verschijnt ook als je alleen dingen hebt ingevuld die je niet lust, en bedekt nooit het swipe-stemmen, de kookmodus of een ander open venster. Als een `rest_command` de sleutelheader kwijt is (bijv. na terugkeer naar een oudere YAML), probeert de kaart het zoals vroeger opnieuw met de sleutel in plaats van een fout te tonen.
- Kookmodus op iPhone: de titel, de sluitknop en de knoppen onderaan liggen in de Home Assistant-app niet meer onder de statusbalk of de thuisbalk.
- Beveiliging, import: Fooodie volgt doorverwijzingen van een receptpagina nu zelf en controleert elke stap – voorheen volgde de browser elke stap na de eerste alleen, zodat een pagina de import naar het thuisnetwerk kon omleiden. Korte links werken nog steeds; scripts of gegevens van een pagina die doorverwijzen worden niet geladen.
- Beveiliging: een apparaatsleutel die 90 dagen niet is gebruikt, wordt via elke weg geweigerd, niet alleen door de kaart. Een apparaat dat zich opnieuw bevestigt, houdt zijn oude sleutel tot de nieuwe is opgeslagen.
- Home Assistant-integratie: één grote upload tegelijk per persoon, tot die volledig verwerkt is.
- Voor ontwikkelaars: releasebestanden worden vóór de SBOM's van de images toegevoegd, de imagecontrole stopt bij registerfouten in plaats van te gokken, een handmatige ondertekening moet vanaf de release-tag starten; CONTRIBUTING en SECURITY verduidelijkt.
- Allergieën en voorkeuren worden nu versleuteld met AES-256-GCM, dat elk systeem kan lezen, en gebonden aan de persoon van wie ze zijn. Bestaande items worden één keer omgezet, bij het eerste gebruik; de oude sleutel blijft bewaard als `preferences.key.old`. Items uit testversies van 0.9.2.9 (AES-256-GCM-SIV) worden omgezet waar het systeem ze kan lezen; op een systeem zonder GCM-SIV zijn ze onleesbaar en ontbreken ze in plannen (het logboek meldt het) – voer die allergieën en voorkeuren opnieuw in.
- API- en apparaatsleutels worden nu opgeslagen als Argon2id-hashes (64 MiB, willekeurige salt per sleutel; PBKDF2 met 600 000 iteraties waar het systeem geen Argon2id biedt) in plaats van PBKDF2 met 200 000. Bestaande sleutels blijven werken en worden omgezet zodra een gebruik dat toelaat. Eén uitzondering: sleutels moeten opnieuw worden aangemaakt als het pepperbestand zo beschadigd was dat het korter is dan 32 bytes (het wordt vervangen en bewaard als `key_pepper.short`). Kan de app het beschadigde pepperbestand niet vervangen, dan staat dat in het logboek: herstel dan eerst die opslag (`/data` in de app, in de integratie de map `fooodie` in de configuratiemap van Home Assistant, meestal `/config/fooodie`) en start opnieuw voordat je sleutels opnieuw aanmaakt.

## 0.9.2.8 – Home Assistant-thema in de zijbalk
- De Fooodie-pagina in de zijbalk neemt nu je Home Assistant-thema over: kleuren, accentkleur, lettertype, hoeken en schaduwen van kaarten. Een ander thema of licht/donker in Home Assistant werkt meteen, zonder herladen.
- Nieuwe instelling onder ❓ Help → Uiterlijk: ‘Thema van Home Assistant gebruiken’ (standaard) of ‘Eigen stijl van Fooodie’. Die wordt per persoon onthouden, net als de taal. De eigen stijl van Fooodie volgt licht/donker van het apparaat.

## 0.9.2.7 – opgeruimde code
- Voor ontwikkelaars: de lange uitleg over het maaltijdplan, het leren en de barcodescanner staat nu in docs/how-it-works.md in plaats van in de code; opmerkingen die alleen de code herhaalden zijn weg. In het gebruik verandert er niets.

## 0.9.2.6 – kleine fouten die de tests vonden
- Voorraad: „komt op de lijst” blijft gemarkeerd na het herladen van de pagina.
- 🖨 Afdrukken / 📄 PDF: een receptafbeelding die niet meer op de eerste pagina past, wordt nu op de volgende afgedrukt in plaats van weggelaten.
- Een ingrediënt met een absurd lang getal verstoort het omrekenen van de porties niet meer; de regel blijft zoals hij is.
- Een regel met alleen „#” in een geïmporteerde ingrediëntenlijst wordt geen lege tussenkop meer.
- Elke regel van de app is nu door tests gedekt.

## 0.9.2.5 – typecontrole
- Voor ontwikkelaars: de code wordt nu met mypy gecontroleerd in de CI en vóór elke commit (prek); een paar gevonden ongerijmdheden zijn verholpen. In het gebruik verandert er niets.

## 0.9.2.4 – duidelijkere foutafhandeling
- Werk op de achtergrond (imports, afbeeldingen, plannen, herinneringen, spraakassistent) schrijft nu elke onverwachte fout met details naar het logboek in plaats van hem stil te negeren, en blijft draaien.
- Foutmeldingen houden hun reden (bijv. „Mealie kon niet worden gelezen: 401 Unauthorized”, „Tv kon niet worden gestart: …”).
- In de Home Assistant-integratie worden fouten van Home Assistant-diensten als zodanig herkend: de AI-terugval, de keuzes in de instellingen en de Mealie-controle gaan door zoals in de app.

## 0.9.2.3 – geen FAQ in de stappen
- Geïmporteerde recepten nemen de vragen en antwoorden van een pagina niet meer als stappen over (‘Waarom heet het …?’, ‘Hoe lang blijft het goed?’). Eerder opgeslagen recepten houden hun stappen; verwijder zulke stappen met ✏️ Bewerken.

## 0.9.2.2 – afdrukken vanaf iPhone en iPad
- **🖨 Afdrukken in een recept werkt in de Home Assistant-app op iPhone en iPad:** Fooodie drukt het blad zelf af op de netwerkprinter – foto, ingrediënten voor de gekozen porties, stappen met hun foto's. Lange stappen worden gesplitst zoals in de kookmodus, en boven elke stap staat wat hij nodig heeft. In kleur en dubbelzijdig als de printer het kan.
- **Printerkeuze:** zonder ingestelde printer zoekt Fooodie in het thuisnetwerk – één gevonden wordt gebruikt en onthouden, meerdere: jij kiest, geen: een tip met de weg naar de instellingen. Je ziet altijd ‘✓ Afgedrukt’ of een duidelijke reden.
- **📄 Opslaan als PDF** in een recept: hetzelfde blad als bestand.
- De boodschappenlijst gebruikt dezelfde printerkeuze en drukt nooit een leeg blad af. Poort 9100 wordt alleen gebruikt als het adres hem noemt.

## 0.9.2.1 – nettere uploads
- **Geüploade en geïmporteerde recepten:** een ingrediënt dat de pagina of de scan over twee regels verdeelt, wordt weer één regel, en reclame na een gedachtestreepje verdwijnt uit de titel. Al opgeslagen recepten blijven zoals ze zijn.
- **Lange stappen** met het halve recept worden als meerdere kortere stappen getoond (recept, kookmodus, spraak); het opgeslagen recept blijft ongewijzigd.
- Het weekoverzicht toont „✨ AI-plan” niet meer dubbel naast een gerecht.

## 0.9.2 – veiligheid en afwerking
- **Belangrijk voor je eigen automatiseringen:** de boodschappenlijst vullen en barcodes scannen vereisen nu een API-sleutel (header `X-Api-Key`) – het Home Assistant-adres alleen bewijst niets meer. Maak onder ⚙ Instellingen → API-sleutels een sleutel met het nieuwe recht **„Alleen boodschappen”** en zie de README („Je eigen automatiseringen”). Dashboardkaarten en de zijbalk werken zoals voorheen.
- **Apparaatsleutels:** elke browser of app krijgt precies één sleutel met de naam van het apparaat („Apparaat: iPad (App)”); een geldige sleutel blijft; een in Fooodie verwijderde sleutel wordt bij de volgende bevestiging vervangen. Wordt de browseropslag gewist, dan krijgt het apparaat een nieuwe sleutel; de oude verloopt na 90 dagen zonder gebruik (of verwijder hem onder API-sleutels).
- **De kookmodus** houdt het scherm aan, ook als Home Assistant het dashboard herschikt (op de iPad ging het scherm uit).
- Kaarten krijgen geen fouten meer waardoor Home Assistant apparaatsleutels in zijn log schreef; sleutels kunnen in een header mee (README).
- Veel correcties uit een volledige test en een veiligheidscontrole: veiligere uploads, afbeeldingen, printer, zoekopdrachten en limieten; ingrediënten per stap negeren opmerkingen en kant-en-klare mengsels; duidelijkere weektips, instellingen in vier groepen, gelijke recepttegels.

## 0.9.1 – boodschappenlijstje zelf afdrukken
- **Netwerkprinter:** Fooodie drukt het boodschappenlijstje zelf af – zonder Home Assistant-script. In de installatie (🛒 Boodschappenlijst) zoekt „🔎 Printer zoeken” in het thuisnetwerk, of je typt het IP-adres van de printer; „Testpagina afdrukken” controleert het. Werkt met AirPrint/IPP-printers (PDF) en printers op poort 9100 (PostScript).
- De knop 🖨 Afdrukken gebruikt de printer als er een is ingesteld, anders zoals vroeger het printscript.

## 0.9.0.3 – foutoplossingen
- Een scan vinkt geen losse korte items meer af („Ei” past niet meer bij „Weizenmehl”).
- Een gescand artikel hernoemen in Einkaufsliste (HACS) vervangt het oude item in plaats van beide te laten staan.
- **Nieuw** toont weer de nieuwste versie (versies met vier delen zoals 0.9.0.2 werden overgeslagen).
- De instellingen tonen je takenlijsten ook als Home Assistant de vraag naar diensten niet beantwoordt.
- Ontbrekende vertalingen toegevoegd.

## 0.9.0.2 – kookmodus met je stem bedienen
- “Volgende stap”, “een stap terug”, “herhaal de stap” en “stop met koken” bedienen nu ook de geopende kookpagina, in de app en de HACS-integratie.

## 0.9.0.1 — Correctie van de releasebuild
- Technische correctie van de releasebuild; geen zichtbare wijzigingen in de app.

## 0.9.0 – ook als Home Assistant-integratie (HACS), nieuwe instellingen, allergie-welkom
- **Ook beschikbaar als integratie via HACS** – voor Home Assistant Container en Core, waar geen apps zijn. Hetzelfde paneel, dezelfde kaart en functies; de persoon komt uit de aanmelding bij Home Assistant. Een paar dingen kan alleen de app (importbrowser, tekstherkenning zonder AI, netwerkopslag, directe poort); de instellingen zeggen dat. Gebruik de app of de integratie, niet allebei (de integratie waarschuwt als de app op dezelfde Home Assistant draait).
- **Allergie-welkom:** de eerste keer dat iemand Fooodie opent, vraagt het één keer naar allergieën en intoleranties (veelvoorkomende met één tik). Per persoon onthouden, dus het komt niet terug op een ander apparaat; wie al allergieën heeft ingevuld, krijgt de vraag niet.
- **Instellingen zien er overal hetzelfde uit:** een venster met vaste grootte, label links en bediening rechts, keuzelijsten in Fooodie-stijl met ondersteuning voor toetsenbord en schermlezer, −/＋-knoppen voor getallen en tijden. De tv, „tv aanzetten met” en het printscript kies je met hun naam in Home Assistant. Op brede schermen zijn alle categorieën tegelijk te zien.
- **Wat is er nieuw:** na een update zien beheerders één keer wat er nieuw is, in hun taal. Opnieuw te openen via ⚙ Instellingen → Gereedschap → 📰 Wat is er nieuw. De README en dit logboek zijn beschikbaar in alle zes ingebouwde talen.
- Recepten importeren en het boodschappenvoorbeeld tonen hun voortgang weer in jouw taal.
- Geopende keuzelijsten (bijv. de receptindeling) gebruiken de kleuren van je Home Assistant-thema.
- Intern: de API zit nu in `api.py`, gedeeld door app en integratie; de online demo kan de instellingen openen; Pillow 13 ook in de integratietests. Het gedrag verandert niet.

## 0.8.2 – dashboardkaarten bevestigen hun apparaat zonder aanmeldtoken
- De dashboardkaart stuurt het Home Assistant-aanmeldtoken van de browser niet meer mee. Ze stuurt een eenmalige willekeurige waarde (192 bit, één minuut geldig, één keer bruikbaar) mee met haar `rest_command.fooodie_post`-aanroep; Home Assistant legt vast welke aangemelde persoon die serviceaanroep deed, en Fooodie leest dat uit het `call_service`-event via zijn eigen Supervisor-verbinding. Alleen directe aanroepen van een persoon tellen (geen automatiseringen of scripts, geen bovenliggende context). Zonder het event wordt de kaart niet bevestigd – er is geen terugvaloptie. Fooodie maakt helemaal geen verbinding meer met `homeassistant:8123`, dus er is geen verbinding met een niet-gecontroleerd certificaat meer.
- Tests: ongeveer 190 nieuwe tests voor de HTTP-endpoints (wie mag wat: bevestigd apparaat, API-sleutel, zijbalk, Home Assistant zelf), de achtergrondtaken, de importbrowser, de AI-aanbieders, PDF's/foto's lezen, de spraakassistent, vertalingen, planning, voorraad, filters, ingrediënten, gegevensmigratie, Mealie, herinneringen en de WebSocket-client voor Home Assistant. Testdekking 97,7 % van de regels en 93,5 % van de vertakkingen; de CI faalt onder 95 % / 85 %.
- Strengere linter: ruff controleert nu ook pycodestyle-waarschuwingen, bugbear, builtins, comprehensions en bandit-regels (beveiliging); alle bevindingen opgelost (uitzonderingen worden gekoppeld met `raise … from`, geen overschaduwde builtins, kortere regels). De paar bewuste uitzonderingen staan uitgelegd in `ruff.toml`. Het gedrag verandert niet.
- Reproduceerbare image-build: Ubuntu-pakketten uit een vaste archief-snapshot (amd64), tijdstempels uit `SOURCE_DATE_EPOCH`, geen buildsporen in de image. Een nieuwe workflow bouwt de image twee keer en controleert dat de digests gelijk zijn (docs/reproducible-build.md, met de beperkingen op aarch64). De app zelf verandert niet.

## 0.8.1 – beveiligingsupdates
- Pillow 13.0.0 (verhelpt alle bekende kwetsbaarheden in Pillow; 12.x blijft getroffen). Pillow 13 heeft Python 3.11 of nieuwer nodig, daarom wordt de app nu gebouwd op de Playwright-image voor Ubuntu 24.04 (Python 3.12) in plaats van 22.04 (Python 3.10). Playwright blijft op 1.65.3.

## 0.8.0 – alles in het Engels
- **Belangrijk: API-sleutels moeten opnieuw worden aangemaakt.** API- en apparaatsleutels worden nu opgeslagen als PBKDF2-hashes (200 000 iteraties, app-brede willekeurige pepper in `/data/key_pepper`) in plaats van SHA-256. Oude hashes zijn niet om te zetten: bestaande API-sleutels zijn gemarkeerd als „ongeldig sinds 0.8.0, maak opnieuw aan” (een beheerder maakt nieuwe aan via ⚙ Instellingen → Gereedschap → API-sleutels en verwijdert de oude items); dashboardkaarten krijgen via de aanmelding bij Home Assistant automatisch een nieuwe apparaatsleutel.
- Code, opmerkingen, bestandsnamen, databasetabellen en -kolommen, namen van instellingen, API-paden en JSON-velden zijn nu Engels (bijv. `essen.py` -> `server.py`, `karte.js` -> `card.js`, `rezepte` -> `recipes`, `waehler` -> `voters`, `/api/rezept/<id>` -> `/api/recipe/<id>`).
- Bestaande gegevens worden bij de eerste start overgezet: de database (er blijft een kopie als `/data/fooodie.db.before-0.8.0`; er wordt niets verwijderd), de instellingen (ook oude namen uit de Supervisor-opties), afbeeldingen, vertalingen, de versleutelingssleutel, de zinnen van de spraakassistent en de back-ups op de netwerkopslag. Dashboardkaarten houden hun configuratie (`groesse`, `tage` …) en apparaten blijven bevestigd.
- `rest_command`: de variabelen heten nu `path` en `data` (README). De oude namen `pfad` en `daten` blijven werken – de kaart en de spraakassistent sturen allebei mee.
- De automatisering van de spraakassistent wordt bij elke start opnieuw geschreven zolang de spraakassistent aan staat.
- Scripts en automatiseringen met de oude API-paden voor barcodes, de boodschappenlijst en de bulkimport blijven werken.
- Weekdagen worden opgeslagen als Mon … Sun.

## 0.7.0 – AI-aanbieders, eigen afbeeldingsserver, instellingen alleen in de app, beveiliging
- Spraakassistent (Instellingen → Taal → Spraakassistent): Fooodie maakt zelf de automatisering „Fooodie – voice assistant” aan in Home Assistant en antwoordt in de taal die je spreekt – Engels, Duits, Spaans, Frans, Nederlands en Italiaans ingebouwd; voor door AI vertaalde talen schrijft de AI de zinnen en dagwoorden (gecontroleerd voor gebruik). „Wat eten we vandaag/vrijdag?”, „Lees het maaltijdplan voor”, „Wat heb ik nodig voor lasagne?”, koken met je stem („start de kookmodus”, „volgende stap”, „stap terug”, „herhaal de stap”), „Zet de ingrediënten voor morgen op de boodschappenlijst”, „Hebben we nog rijst?”, „Plan lasagne voor zaterdag”, „Vrijdag wil ik iets anders”, „Ik stem voor/tegen …”. Een speaker telt als het huishouden (mag voorstellen, ruilen en de boodschappenlijst vullen, stemt nooit); stemmen alleen als Home Assistant de persoon kent. Fooodie leest de persoon uit de eigen run van de automatisering en beantwoordt alleen verzoeken die uit een echte run komen.
- Dashboardkaarten bevestigen het apparaat zelf met de aanmelding bij Home Assistant (Home Assistant vertelt Fooodie van wie de aanmelding is; die wordt niet opgeslagen, mislukte pogingen worden afgeremd) – niemand hoeft eerst de zijbalk te openen.
- 🌐 Een recept vertalen naar jouw taal (recepteditor; geïmporteerde of getoonde recepten in een andere taal bieden het aan). De AI vult titel, ingrediënten en stappen in; er wordt niets opgeslagen tot je op Opslaan tikt. Hoeveelheden en aantal regels moeten gelijk blijven.
- De taalknop toont de huidige taal en opent een lijst met alle talen.
- Instellingen staan alleen nog in Fooodie (⚙), niet meer dubbel in Home Assistant (Apps → Fooodie → Configuratie). Bij de eerste start worden alle eerdere waarden (ook sleutels) overgenomen.
- AI-aanbieders als lijst: Ollama, Google Gemini, Anthropic Claude, OpenAI en elke met OpenAI compatibele dienst (OpenRouter, LM Studio, LocalAI …), elk met adres/model/sleutel; de volgorde is de volgorde waarin ze gevraagd worden. Sleutels worden nooit meer getoond. De al in Home Assistant ingestelde AI staat erbij met een hint welke er gevonden zijn.
- AI-afbeeldingen: afbeeldings-AI in Home Assistant, een AI-aanbieder (OpenAI, Gemini), je eigen afbeeldingsserver (Automatic1111/Forge, Fooocus-API of compatibel met OpenAI) of de gratis dienst Pollinations.
- Stemmen, beoordelen en voorstellen vanaf een dashboardkaart alleen als bevestigde persoon (Fooodie één keer in de zijbalk openen bevestigt het apparaat). Vaste dagen kunnen alleen beheerders verschuiven. De importbrowser draait zonder rootrechten in een eigen proces. CORS alleen voor de eigen Home Assistant, groottegrenzen vóór het lezen, uploads na de import verwijderd, recepttitels van het web zonder links in meldingen, barcodebibliotheek met integriteitscontrole.
- Wijzigingen alleen als bevestigde persoon (zijbalk, API-sleutel of bevestigd apparaat) – een meegestuurde naam telt nergens meer. Zonder persoon mag Home Assistant alleen de boodschappenlijst vullen/sorteren en barcodes boeken (automatiseringen). Met „alleen geregistreerden” tonen dashboardkaarten op niet-bevestigde apparaten alleen het plan en de stemming. De zijbalk staat nu open voor alle gebruikers (de instellingen blijven bij de beheerders van Home Assistant), zodat iedereen zijn apparaat kan bevestigen. API-sleutels handelen alleen als de persoon die ze aanmaakt.
- Importeren en afbeeldingen: elke doorverwijzing wordt gecontroleerd en alleen het gecontroleerde adres wordt verbonden (niets in het thuisnetwerk, ook niet via een omgeleide naam), geen WebSockets in de importbrowser, afbeeldingen op verkleinde grootte gedecodeerd, PDF's begrensd en alle tijdelijke bestanden verwijderd. Op de directe poort alleen eigen servernamen en JSON van de eigen pagina.
- Grenzen tegen overbelasting: hoeveelheden, datums, lijstlengtes, gelijktijdige grote uploads, wachtende uploads; Mealie alleen op zijn eigen server.
- De vertaling loopt in kleinere porties en gebruikt eerst de AI in Home Assistant.
- Spaans, Frans, Nederlands en Italiaans zijn ingebouwd (sprachen/*.json, werken zonder AI; ze gaan vóór een AI-run, correcties in de vertaaleditor komen daar bovenop). De taalinstelling biedt ze direct aan.
- Elke vertaling wordt gecontroleerd (plaatshouders en emoji behouden, niets meer in het Engels, juist schrift, informele aanspreekvorm, regeleinden, lengte): een AI-run neemt alleen teksten die slagen en vraagt de rest nog eens; de vertaaleditor toont de hints met een filter en „✨ Gemarkeerde teksten opnieuw vertalen”. Hulpmiddel voor de ingebouwde talen: `werkzeuge/sprachen.py` (controleren, gaten vullen met een AI of met de hand), draait ook op GitHub bij elke push.
- Boodschappenlijst in het Spaans, Frans, Nederlands en Italiaans: ingrediënten, eenheden („2 cucharadas”, „3 gousses”, „1 blik”, „2 spicchi”) en meervouden worden begrepen en opgeteld; eenheden, verpakkingen en afdelingen worden in die taal geschreven (eerder kwamen ze er in het Engels uit). Regels in een andere taal herschrijft de AI naar de taal van de lijst.
- Herinneringstekst verbeterd: „1 dish” / „3 dishes” (er stond „dishen”).
- Overgebleven Duits verbeterd: weekdagnamen en „zweimal Fleisch” in planhints, „zuletzt” op receptkaarten; de filterchips wisselen meteen van taal.
- Vertalingen: spaties en regeleinden aan de randen blijven behouden (geen aan elkaar geplakte woorden meer), de AI gebruikt altijd de informele vorm en dezelfde kernbegrippen (één keer vertaald en aan elke portie meegegeven); „🔄 Alles opnieuw vertalen” houdt met de hand bewerkte teksten.
- AI in Home Assistant: een korte overbelasting of een limiet per minuut pauzeert haar één minuut (niet een uur); dringende taken wachten erop in plaats van terug te vallen op een traag lokaal model.
- Pagina's die blokkeren met HTTP 402 (bijv. Allrecipes) zeggen dat nu in plaats van „pagina niet gevonden”.

## 0.6.0 – inrichting, talen, internationale boodschappenlijst
- Eerste start: een begeleide inrichting voor beheerders van Home Assistant – personen (uit Home Assistant), AI (met test), boodschappenlijst (elke takenlijst), recepten (Mealie, bladwijzer), netwerkopslag, taal. Opnieuw te starten via Instellingen → Gereedschap.
- Instellingen in categorieën (Personen, Planning, Stemmen, Herinneringen, Boodschappen, AI, Importeren, Taal, Opslag & beveiliging, Gereedschap), meteen opgeslagen. Alleen beheerders van Home Assistant kunnen ze openen (gecontroleerd bij Home Assistant).
- Elke taal: de gekoppelde AI vertaalt Fooodie naar de taal van Home Assistant; een ingebouwde editor verbetert losse teksten (blijven behouden bij opnieuw vertalen). De EN/DE-knop loopt ook door vertaalde talen.
- De boodschappenlijst begrijpt Engels: eenheden (lb, oz, tbsp, tsp, cup, clove, can, tin, bunch …), meervouden, synoniemen (cilantro = coriander, beef mince = ground beef …), Engelse namen en afdelingen, „1 can chopped tomatoes (400 g each)”. Regels in andere talen herschrijft de AI één keer en daarna worden ze opgeteld.
- De bladwijzer is verhuisd van het importvenster naar Instellingen → Importeren en de inrichting.
- Een lege receptenlijst toont een welkom in plaats van „Niets gevonden”; zoeken op het web biedt Engelse receptensites aan in plaats van Duitse winkels.

## 0.5.0 – activiteiten, AI-afbeeldingen, nieuw logo
- Activiteiten: dagen zonder koken zoals „🍲 Restjes” en „🍽️ Uit eten” zijn ingebouwd. Te wijzigen en uit te breiden in de instellingen (naam, pictogram), met hoe vaak de AI ze mag plannen (nooit, ongeveer eens per maand, om de 2 weken, 1–3 keer per week) en toegestane weekdagen. Het AI-plan verdeelt ze, nooit twee achter elkaar; bij voorstellen zijn ze één tik weg. Bestaande recepten met de naam „Leftovers”/„Reste” worden overgenomen. Activiteiten komen nooit op de boodschappenlijst.
- ✨ AI-afbeelding met één klik voor recepten zonder foto: via een AI in Home Assistant die afbeeldingen kan maken of de gratis dienst Pollinations (krijgt alleen de naam van het gerecht en de hoofdingrediënten). Instellingen → Functies → AI-afbeeldingen.
- Nieuw logo en app-pictogram.
- Ontwerp: statuschips op de foto beter leesbaar, importlinkveld zonder afgekapte hint, pijlen met label, grotere aanraakvlakken op de telefoon.

## 0.4.0 – eenvoudigere instellingen
- Telefoons voor herinneringen: de telefoons met de Home Assistant-app worden opgesomd; kies gewoon voor elke telefoon een persoon.
- „Opslag uitbesteden” (eerder NAS): kies uit een lijst een netwerkopslag die in Home Assistant is ingesteld.
- AI-gedeelte: adres en model van Ollama (uit een lijst gekozen zodra Ollama antwoordt), sleutels van Gemini en Claude (nooit meer getoond) en „AI uit Home Assistant”: kies een in HA ingestelde AI (Google, OpenAI, Claude, Ollama …) – Fooodie gebruikt die via HA en ziet de sleutels nooit.
- Een recept schrijven: één veld per ingrediënt (Enter voegt het volgende toe, ✕ verwijdert, meerdere geplakte regels worden gesplitst); hints voor de stappen.
- Importeren van pagina's zonder receptgegevens: advertenties, veelgestelde vragen, winkelopmerkingen, links naar andere recepten en verhalen worden niet meer als stappen overgenomen.

## 0.3.1
- „Vandaag” in de grote kaart en het dagpaneel stond verticaal – verholpen, breed en op de telefoon.

## 0.3.0 – overstappen van Mealie
- Instellingen → „Overstappen van Mealie”: kopieert alle recepten (ingrediënten, stappen, porties, tijd, afbeelding, bron) in één keer. Met de Mealie-integratie in Home Assistant hoeft er niets ingevuld te worden; anders het adres van Mealie en een API-token (alleen voor deze run gebruikt, nooit opgeslagen). Opnieuw uitvoeren slaat al gekopieerde recepten over; Mealie blijft ongewijzigd.

## 0.2.0 – Fooodie
- De app heet nu **Fooodie** (slug `fooodie`, kaart `custom:fooodie-card`).
- EN/DE-knop in de werkbalk: wisselt meteen van taal, zonder opslaan of herladen; per persoon onthouden. De taaloptie in de instellingen geldt ook meteen.

## 0.1.2 – menu's
- Plan een heel menu per dag: „＋ Voorgerecht”, „＋ Bijgerecht”, „＋ Nagerecht” onder het gerecht – een recept (passende eerst) of vrije tekst („rijst”). Eén voorgerecht en één nagerecht per dag, bijgerechten zoveel je wilt; klein getoond in de weeklijst.
- De boodschappenlijst bevat de ingrediënten van de gangen; later toegevoegde gangen komen er de volgende keer alsnog op.
- Beheerknoppen verschijnen alleen in de zijbalk (beheeracties hebben een gecontroleerde persoon nodig).

## 0.1.1 – beveiligingsverbeteringen
- Beheeracties alleen met een gecontroleerde persoon (zijbalk via Ingress of een API-sleutel); een naam die de dashboardkaart meestuurt, is niet genoeg.
- Importbrowser: actuele Chromium (Playwright 1.65.2), geen toegang tot adressen in het lokale netwerk, geen inloggegevens in zijn omgeving. Afbeeldingen alleen van openbare http(s)-adressen, hoogstens 15 MB / 40 megapixel.
- Grenzen tegen denial of service: hoogstens 31 dagen per plan/AI-plan/stemming/boodschappenronde, groottegrenzen voor recepten, snellere stappenvergelijking, groottegrens voor verzoeken, hoogstens 3 boodschappenvoorbeelden tegelijk; vastgelopen imports worden na een herstart niet opnieuw geprobeerd.
- Typecontroles bij het opslaan van recepten, tijdelijke PDF-afbeeldingen verwijderd, interne bestandsmarkering in de recepttekst geweigerd.

## 0.1.0
- Eerste openbare versie: standaard Engels, Duits te kiezen (volgt de taal van de Home Assistant-gebruiker).
- Maaltijdplan met stemmen, AI-plan met afwisselingsregels, recepten importeren (link, tekst, foto/PDF, bladwijzer), kookmodus, boodschappenlijst, optionele voorraad met barcodescan, beoordelingen, versleutelde allergieën/voorkeuren, herinneringen.
