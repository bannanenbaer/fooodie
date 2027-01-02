# Änderungsprotokoll

[English](../CHANGELOG.md) · **Deutsch** · [Español](es.md) · [Français](fr.md) · [Italiano](it.md) · [Nederlands](nl.md)

## Unreleased

### Vor dem Update
- **Ist in Fooodie niemand eingetragen, obwohl schon Rezepte oder andere Daten da sind? Dann bleibt es nach dem Update gesperrt** – für alle, auch auf Dashboard-Karten und für den Sprachassistenten –, bis ein Home-Assistant-Admin die Personen eingetragen hat: „Fooodie“ in der Seitenleiste öffnen und auf „Personen eintragen“ tippen. **Es geht nichts verloren:** Rezepte, Plan und Allergien sind noch da.
- **Setze bei allen einen Haken, die planen und abstimmen.** Dabei wird „Nur die eingetragenen Personen“ eingeschaltet, falls du den Schalter nicht schon selbst gestellt hast: Alle anderen sehen dann „Kein Zugriff“. Möchtest du das nicht, schalte es im selben Schritt aus. Wer nur zusehen darf, wird unter Einstellungen → Personen eingetragen.
- Sind schon Personen eingetragen oder ist Fooodie neu installiert, ändert sich für dich nichts.

### Einstellungen
- **Eine beschädigte Einstellungsdatei wird nicht mehr durch eine leere ersetzt.** Fooodie arbeitet mit dem letzten guten Stand weiter, und ein Admin kann ihn in den Einstellungen zurückholen. Gibt es auch keine Kopie, bleibt Fooodie gesperrt, bis ein Admin die Einstellungen neu einrichtet.

### Home-Assistant-Integration
- **Wenn Fooodie startet, beendet wird oder nicht starten konnte, steht das jetzt in deiner Sprache da** statt auf Englisch.

### Essensplan
- **Vorspeise, Beilagen und Nachtisch gehören zum Tag.** Sie lassen sich an jedem Tag löschen, auch bei Resten oder auswärts essen, und gehen beim Verschieben und Tauschen mit – samt allem, was für den Einkauf vermerkt ist.
- **„Aus dem Plan nehmen“ entfernt wirklich alles an diesem Tag** und nennt es vorher in der Rückfrage.
- **Das Abstimmungsfenster öffnet sich nicht mehr von selbst.** Ein kleines „Abstimmen (3)“ oben rechts zeigt, wie viele Gerichte auf deine Stimme warten; ein Tipp öffnet sie, die Benachrichtigung ebenso. Abgelehnte Gerichte zählen nicht mehr. Bist du an einem Tag für ein Gericht, fragt dieser Tag dich nur noch zu später vorgeschlagenen Gerichten. Im Fenster steht jetzt auch, wenn ein Gericht wegen einer Allergie nicht für alle geeignet ist, wenn Allergien gerade nicht geprüft werden können oder wenn die Zutaten nicht vollständig gelesen wurden.
- **Eine Stimme zählt nur noch für das Gericht, das du siehst.** Wurde der neueste Vorschlag zurückgezogen und ein anderer gemacht, konnte eine noch offene Seite stattdessen für das neue Gericht stimmen. Dasselbe gilt für Allergien und Abneigungen, Packungen im Vorrat, Notizen an Rezepten, Filter, Aktivitäten und Zugangsschlüssel: Eine noch offene Seite kann nicht mehr aus Versehen einen neueren Eintrag löschen oder ändern. Dafür legt der erste Start nach dem Update die betroffenen Listen in der Datenbank neu an; eine Kopie von vorher bleibt 30 Tage als `fooodie.db.before-rebuild` neben der Datenbank liegen.

### Einkauf
- **TK-Mais hat einen eigenen Eintrag auf der Einkaufsliste** und wird nicht mehr zu Dosenmais. Hast du welchen im Vorrat, zieh ihn dort beim Mais ab und trage ihn neu ein: Bisher ist er als Mais gespeichert.
- **Tiefgekühltes heißt auf der Einkaufsliste auch so:** Aus „TK-Blattspinat“ wird nicht mehr „Blattspinat“, und es steht bei den Tiefkühl-Produkten. Auch beim Händler wird jetzt das Tiefkühlprodukt gesucht.
- **Mehr Zeilen mit einer Auswahl behalten ihren Namen:** „300 g frische oder TK-Himbeeren“ oder „gemahlene, geschälte Mandeln“ stehen nicht mehr nur als Menge ohne Namen auf der Einkaufsliste.
- **Grüne Bohnen und einzelne Beerensorten stehen mit ihrem eigenen Namen auf der Einkaufsliste:** Grüne Bohnen werden nicht mehr zu Dosenbohnen, und Erdbeeren und Himbeeren werden nicht mehr als „Beeren“ zusammengezählt. Was im Vorrat, beim Mindestbestand oder unter „immer im Haus“ als „Beeren“ oder „Bohnen“ steht, zählt dafür nicht mehr: Trag es dort neu ein.
- **Mehr Zutatenzeilen werden so gelesen, wie sie gemeint sind:** „1 große Dose Bohnen“ ist eine Dose, „Oliven in Öl“ sind Oliven, „Salz + Pfeffer“ sind zwei Einträge, eine Dose Tomaten steht bei den Konserven, und „Erbsen (TK)“ stehen bei den Tiefkühl-Produkten.
- **Tiefgekühltes sowie Obst und Gemüse aus der Dose gelten nach dem Einkauf 60 Tage als im Haus**, wie andere haltbare Sachen, auch wenn das Frische nur bis Sonntag zählt.
- **Im Vorrat steht Tiefgekühltes jetzt bei den Tiefkühl-Produkten**, zum Beispiel „TK-Spinat“. Ist frischer und gefrorener Spinat da, bleibt beides beim Gemüse. Fragst du per Sprache nach einer Zutat, antwortet Fooodie jetzt genau zu ihr: Auf „Öl“ kommt nicht mehr „Olivenöl“, wenn beides da ist.

## 0.9.3.7 – Quelladressen von Rezepten werden jetzt geprüft

- **Die Quelle eines Rezepts wird nur dann ein Link, wenn sie eine Webadresse ist** (http:// oder https://). Alles andere bleibt als reiner Text erhalten und wird so angezeigt.

## 0.9.3.6 – der Kochmodus bleibt offen, wenn das WLAN abbricht

### Kochmodus
- **Behoben: Der Kochmodus schloss sich, wenn die Verbindung kurz weg war.** Rezept und Schritt bleiben jetzt auf dem Bildschirm, du kannst weiterblättern, und laufende Timer zählen weiter.
- **Nach dem Neuladen der Seite** geht es mit demselben Rezept, Schritt und Timer-Stand weiter – im selben Browser, bis zu 90 Minuten nach der letzten Berührung. Nur eine noch nicht gespeicherte Notiz geht verloren.
- **Ein laufender Timer endet erst mit einem zweiten Tipp.** Klingelt er, genügt ein Tipp; ein wiederholender Timer behält dabei seine nächsten Zeiten.
- **Getippte, noch nicht gespeicherte Notizen** bleiben beim Weiterblättern stehen.
- **Für Wand-Tablets:** Das Browser-Ereignis `fooodie-cooking` sagt einem Skript, wann der Kochmodus auf- und zugeht (siehe Dokumentation).

### Allergien
- **Mehr Gerichte und Lebensmittel werden erkannt,** und der Plan zeigt „passt nicht für alle“ oben am Tag, auch bei Vorspeisen, Beilagen und Nachtisch.
- **⚠ Fooodie kann trotzdem ein Allergen übersehen: Lies immer selbst die Packung. Wir übernehmen keine Verantwortung.**

### Einkauf
- **Das Sortieren der Liste ändert keine Menge mehr.** Einzahl und Mehrzahl werden zusammengezählt, und ein Eintrag mit zwei Einheiten behält beide.

### Rezepte, Bilder und Plan
- **Schrittbilder bleiben bei ihrem Schritt,** wenn du Schritte hinzufügst, entfernst oder verschiebst. Ist die Netzwerkfreigabe nicht erreichbar, sagt Fooodie das und ändert nichts.
- **Klarere Meldungen,** wenn auf einer Rezeptseite Zutaten oder Schritte fehlen oder ein Bild nicht gespeichert werden kann.
- **Was vom letzten Besuch noch auf dem Bildschirm steht,** wird mit dem frischen Plan verglichen, bevor etwas geändert wird.
- **Die TV-Ansicht** lädt auch ohne Planungsrunde, und der Kalender zeigt sieben Tage gleichmäßig.

## 0.9.3.5 – die App startet nach dem Update wieder

- **Behoben: Nach dem Update auf 0.9.3.4 startete die App nicht**, schon ab einigen Dutzend Rezepten, und versuchte es immer wieder. Der Schutz der App (AppArmor) verweigerte der Datenbank eine Hilfsdatei, die sie für den Umbau der Rezepte braucht.
- **Es gingen keine Daten verloren.** Der gescheiterte Umbau wurde jedes Mal vollständig zurückgenommen. Bist du betroffen, aktualisiere einfach auf 0.9.3.5: Rezepte, Bilder, Plan, Stimmen und Sterne sind noch da. Startet die App nach dem Update nicht von selbst, drücke auf „Starten“. Bitte die App nicht deinstallieren.
- **Ab jetzt vor jeder neuen Version geprüft:** das Update mit gefüllter Datenbank und echtem Schutz.
- Alles Neue seit 0.9.3.3 steht unter 0.9.3.4.

## 0.9.3.4 – eine Einkaufsliste, die deine Änderungen respektiert, mehr Allergie-Warnungen, aufgeräumte Einstellungen

### Vor dem Update
- **⚠ Zuerst ein Backup der App machen.** Die Datenbank wird beim Update umgebaut, und nur mit diesem Backup kommst du zu 0.9.3.3 zurück.
- **⚠ AppArmor 3.0 oder neuer ist Voraussetzung.** Home Assistant OS bringt es mit; auf einem eigenen Linux haben es Debian ab 12 und Ubuntu ab 22.04, auf älteren Systemen startet die App möglicherweise nicht.

### Das Wichtigste
- **Die Einkaufsliste geht sorgsamer mit deinen Änderungen um:** Abgehaktes und Umbenanntes bleibt in aller Regel erhalten, auch während sie gerade geschrieben wird.
- **Viel mehr Allergie-Warnungen.** Fooodie kann trotzdem etwas übersehen: Lies immer selbst die Packung.
- **Stimmen gehen nicht mehr unbemerkt verloren.**
- **Die Einstellungen sind aufgeräumt.**
- **KI-Bilder zeigen, was wirklich im Gericht ist.**

### Einkaufen
- **Abgehakt heißt zuhause:** Haltbares merkt sich Fooodie 60 Tage, Frisches bis Sonntag, und lässt es auf der nächsten Liste weg, bis ein Gericht es verbraucht hat. Ein Tipp auf die Einkaufs-Erinnerung öffnet „Noch einzukaufen“ mit „Habe ich noch“ bei jeder Zutat.
- **Deine Änderungen bleiben:** Was du beim Schreiben der Liste abhakst oder umbenennst, steht in aller Regel nicht noch einmal da, und eigene Zusätze an Einträgen von Fooodie, etwa „Ingwer (Bio)“, bleiben. Scheitert das Schreiben, steht nie weniger auf der Liste als vorher.
- **„Ist alle“:** Was du unter der Vorschau antippst, kommt jetzt wirklich auf die Liste.
- **Neu, standardmäßig aus – „Frisches kurz vorher“:** Fleisch, Fisch, Brot, Salat und Ähnliches kommen erst 1–4 Tage (wählbar) vor dem Kochen oder Vorbereiten auf die Liste.
- **Neu, standardmäßig aus – „Tag komplett zuhause“:** Ein Knopf sagt, dass für einen Tag alles da ist.
- **Genauer:** Jedes Gericht und jeder Gang wird einzeln gewählt, und selbst Gemachtes wie „400 ml Marinade“ bleibt von der Liste, wenn das Rezept dafür einen eigenen Teil hat („Für die Marinade“). Aus „2 Brot“ wird „2 Brote“.

### Allergien
- **Mehr erkannt, in allen sechs Sprachen:** Fisch-, Nudel- und Käsesorten, Gerichte, Fertigprodukte und Gewürze (etwa Wurst und Currypulver für Sellerie und Senf) sowie Zutaten, die nur in einem Schritt stehen. Im Zweifel warnt Fooodie, und wenn sich deine Allergien nicht lesen lassen, plant die KI nichts.
- **⚠ Fooodie kann trotzdem ein Allergen übersehen: Lies immer selbst die Packung. Wir übernehmen keine Verantwortung.**

### Rezepte und Bilder
- **Sterne im Rezept:** Du kannst direkt im geöffneten Rezept bewerten und siehst den Durchschnitt aller Bewertungen.
- **KI-Bilder:** Die Bild-KI erfährt die Hauptzutaten und die Art des Gerichts. Unter „🖼 Bild ändern“ gibt es „✨ Neues KI-Bild“, auch mit einem Wunsch, und „🗑 Bild löschen“.
- **Text einfügen:** Ein Text mit Namen und klaren Überschriften wird ganz ohne KI gelesen. Versagt eine KI, wird die nächste eingerichtete gefragt.
- **Fooodie ruft nach dem Update Rezeptseiten noch einmal ab (nur App):** Bei importierten Rezepten ohne Zwischenüberschriften („Für die Soße“) ergänzt es diese langsam im Hintergrund, Mengen, Schritte und Bilder bleiben unberührt. Mit „↩ Zutaten wie vorher“ im Rezept-Editor nimmst du es zurück.
- **⚠ Gelöschte Zwischenüberschriften können dabei einmal wiederkommen,** wenn du sie in einer älteren Version von Hand entfernt hast.
- **⚠ Rezeptseiten, die nur über IPv6 erreichbar sind,** lassen sich nicht mehr importieren.
- **Rezepte-Seite und Suche:** Rezepte ohne Quelle oder mit Importfehler stehen wieder in der Liste. Einfache Wünsche wie „ohne Pilze“ klappen auf Deutsch und Englisch.

### Planen und Kochen
- **Stimmen:** Lässt sich eine Stimme beim Wischen nicht speichern, bleibt das Gericht stehen und du siehst den Grund, statt „Fertig – danke!“.
- **Rechtzeitig vorbereiten:** In deutschen und englischen Rezepten erkennt Fooodie Schritte, die am Vortag oder früher beginnen, etwa Marinieren. Ist „Erinnerung zum Auftauen und Vorbereiten“ eingeschaltet, sagt sie abends Bescheid.
- **Timer:** Der ⏱-Knopf ist jetzt im Kochmodus. Nicht erreichbare Lautsprecher werden ausgelassen und genannt.
- **Vorrat:** „Gekocht“ zieht ein Gericht nur einmal ab, und fehlende Packungen werden aufgerundet.

### Bedienung
- **Einstellungen:** sechs Bereiche, eine Zeile pro Einstellung, Seltenes hinter „Weitere Einstellungen“.
- **Schneller:** Der letzte Plan erscheint sofort, der neue gleich danach. Am Handy springt die Seite beim Öffnen eines Tages nicht mehr nach oben.
- **Barrierefreiheit:** Dialoge funktionieren mit Tastatur und Screenreader.

### Technik und Sicherheit
- **Sicherheit:** Die Funde aus zwei Sicherheitsscans im Dezember 2026 sind behoben. Ein gespeicherter KI-Schlüssel geht nie an einen anderen Anbieter oder Server mit.
- **Drucken:** Bricht die Antwort des Druckers ab, wird die Seite nicht doppelt geschickt. Ohne eingestellten Drucker kann nur ein Administrator danach suchen lassen.
- **Stoppen:** Die App beendet sich selbst, wenn Home Assistant sie stoppt, und schließt eine laufende Änderung möglichst noch ab.
- **Integration (HACS):** Ein gescheiterter Start wird sofort gemeldet und wiederholt. PDFs werden mit pypdf 7.4.2 gelesen, das eine Sicherheitslücke schließt.

## 0.9.3.3 – Kochtimer, die weiterlaufen und sich ansagen, neue Funktionen standardmäßig aus
- **Eigene Timer:** Der ⏱-Knopf in der Leiste stellt eigene Timer – einmal, „alle 30 Minuten, 4-mal“ oder „täglich um 18:00, 3 Tage“ – und wer per Push erinnert wird (nur wer planen darf; ein Kiosk-Tablet nie). Schritt-Timer verstehen jetzt auch Minuten und Stunden auf Englisch, Französisch, Spanisch, Italienisch und Niederländisch sowie „1 Stunde 30 Minuten“.
- **Kochtimer:** Ein Schritt-Timer klingelt jetzt wie eine Eieruhr, der Bildschirmrand pulsiert rot und das Handy vibriert, bis du auf den Timer tippst. Bei einer Zeitspanne („10–12 Minuten“) gilt der untere Wert.
- **Timer laufen weiter:** Fooodie selbst hält sie – Kochmodus schließen, ein anderes Gerät, ein Neustart oder Absturz halten sie nicht mehr an, und jeder klingelt genau einmal. Außerhalb des Kochmodus zeigt eine Leiste auf der Karte die laufenden Timer; ist einer fällig, wird sie rot und klingelt, bis man tippt – auf einer geöffneten Fooodie-Seite. Ein auf einem Gerät beendeter Timer ist auch auf den anderen weg. Antwortet niemand, verstummt er nach 12 Stunden.
- **Ansage (standardmäßig aus):** Unter Einstellungen → Erinnerungen kann ein klingelnder Timer auf Lautsprechern angesagt werden – jeder mit eigener Lautstärke, danach wieder wie vorher –, über ein eigenes Skript oder als kritische Push, die auch im Lautlos-Modus klingt.
- **Neue Funktionen sind bei einer Neuinstallation aus:** Websuche nach Rezepten, Erinnerungen und KI-Bilder. Eine bestehende Installation behält ihren Stand. Ohne eingerichtete KI sind die KI-Knöpfe ausgeblendet.
- **Schritte:** Ein Schritt, der nur auf die Rezeptseite verweist („Schau dir das Video oben an“), steht unter den Schritten statt als Kochschritt.
- **Keine Markennamen:** Aus „Backin“ wird Backpulver, aus „REWE Beste Wahl Butter“ Butter – im Rezept, in seinen Schritten und auf der Einkaufsliste.
- **Kochmodus:** Ein „Tipp:“-Schritt wird zu einem ⓘ zum Aufklappen am Schritt davor; Grüße am Ende rutschen unter die Schritte.
- **Erinnerungen:** Reste, Essen gehen und eigene Aktivitäten melden nicht mehr „steht noch nicht auf der Einkaufsliste“.
- **Import mehrerer Links:** Jedes Rezept wird jetzt wie bei einem einzelnen Link durchgesehen – „Rezept 1 von 3“ mit Übernehmen oder Verwerfen, das nächste erst nach deiner Entscheidung. Ein Link, der noch zum Durchsehen offen ist, kommt zuerst; zwischendurch geschlossen, warten die übrigen unter „Zum Durchsehen“. Das Home-Assistant-Skript „Rezepte importieren“ übernimmt weiterhin direkt.
- Übernehmen und Verwerfen im selben Moment (zwei Tipps oder zwei Geräte) können kein gerade übernommenes Rezept mehr löschen.
- Meldungen: Ohne eingerichtete KI sagt Fooodie, wo man eine auswählt (statt eines leeren „KI nicht erreichbar –“); ein Foto oder PDF mit nur der KI aus Home Assistant sagt, dass Bilder eine eigene KI brauchen. Eine leere Schritt-Notiz im Kochmodus wird gemeldet; nach einem erfolgreichen „Hinzufügen“ einer Allergie verschwindet die alte Fehlermeldung.
- Dashboard-Karte: Die Knöpfe der Leiste (KI-Plan, Zur Abstimmung, Fernseher beenden, Packung scannen) zeigen den Kreisel, solange sie arbeiten – auch nachdem die Karte neu gezeichnet wurde.

## 0.9.3.1 – Korrekturen nach dem Test von 0.9.3
- Einkaufen bei Händlern: Eine Stückzahl („2 Bananen“) geht nicht mehr als 2 Packungen in den Warenkorb, sondern als ein Artikel mit „Menge prüfen“; Packungswörter wie „2 Flaschen“ oder „1 Schale“ werden in allen sechs Sprachen erkannt. Einstellungen → Einkauf: das Skript-Feld verlinkt zum Anlegen eines Skripts in Home Assistant, die eigene Einkaufsliste wird nicht mehr als To-do-Ziel angeboten, und Händler, die nur noch nicht eingerichtet sind, sehen nicht mehr ausgeschaltet aus.
- Dashboard-Karte: Man sieht jetzt sofort, dass ein Knopf gedrückt wurde – ein kleiner Kreisel, solange er arbeitet; eine per Tipp geänderte Einstellung wird kurz bestätigt (beim Tippen von Text nur die Zeile unter den Feldern); „Wird gedruckt …“ bleibt, bis der Drucker antwortet; nichts Neues für den Warenkorb ist eine kurze Meldung statt eines leeren Fensters; ein Import ohne Link, Text oder Foto sagt, was fehlt, und ein zu kurzer eingefügter Rezepttext sagt, dass er mindestens 150 Zeichen braucht; Tage, für die die KI noch ein Rezept sucht, werden alle 15 Sekunden neu angesehen.
- Für Entwickler: Zwei Tests, die ab und zu fehlschlugen, laufen jetzt zuverlässig.

## 0.9.3 – Einkaufen bei Händlern, Kochmodus mit Zwischenschritten
- **Einkaufen bei Händlern (Deutschland):** Das Fenster „Einkaufsliste“ kann die offenen Zeilen der Einkaufsliste in Home Assistant in den Warenkorb bei Picnic legen (offizielle Integration), an eine To-do-Liste wie Bring! geben oder an ein Skript, das ein Admin gewählt hat. Nur der Warenkorb – Fooodie bestellt und bezahlt nie. Je Zeile zeigt es gefunden / nicht gefunden / unklar, markiert Gewicht und Menge mit „Menge prüfen“ und sendet keine Zeile doppelt (ein Skript, das mittendrin fehlschlägt, kann Zeilen hinterlassen, die erneut gehen – siehe README). Senden dürfen nur Personen, die planen dürfen; einrichten unter ⚙ Einstellungen → Einkauf. Knuspr, REWE und Flink erscheinen ausgegraut, bis es eine Integration mit Warenkorb-Aktion gibt. Im README stehen die Picnic-Anleitung, ein Beispiel-Skript und die Hinweise zu Drittanbieter-Integrationen und Datenschutz.
- **Kochmodus:** Ein Schritt, der etwas aus einem früheren Schritt verwendet (Marinade, Soße, Teig …), zeigt „Marinade · aus Schritt 2“; ein Tipp springt zu diesem Schritt. Mengen in den Schritt-Texten folgen jetzt den Portionen („200 g Mehl“ wird bei doppelter Menge zu „400 g“) – nur wo auf die Menge eine Zutat aus der Liste folgt.
- Dashboard-Karte: Die Leiste passt in eine schmale Dashboard-Spalte (kompakt nach der Breite der Karte); „nur ansehen“ ist übersetzt.
- Integration (HACS): Der Einstellungsdialog zeigt die Karte des installierten Release statt einer alten aus dem Cache; der Hinweis ist klarer, lange Auswahlen werden nicht mehr abgeschnitten. Der eigene Code der Integration ist zu 100 % getestet.

## 0.9.2.11 – Kleine Korrekturen an der Karte
- Dashboard-Karte: Erreicht Home Assistants Ingress die App kurz nicht (502/503/504, z. B. während sie neu startet), wartet die Karte 2 s und fragt eine Abfrage noch einmal, statt einen Fehler zu zeigen; Änderungen werden nie wiederholt.
- API-Schlüssel: Der Hilfetext nennt die interne Adresse `http://<hostname>:8098/api/…` für Aufrufe aus Home Assistant, da der direkte Port standardmäßig aus ist; „zuletzt benutzt“ zeigt ein übersetztes „nie“.

## 0.9.2.10 – Hinweise aus den Reviews behoben, stärkere Verschlüsselung
- **Dashboard-Karte nur mit der App:** Der neue `fooodie-loader.js`, einmal in `/config/www/` gespeichert und als Dashboard-Ressource eingetragen, lädt die Karte über Ingress aus der installierten App – ohne Integration, ohne direkten Port, ohne Schlüssel, und sie passt immer zur App-Version (siehe README).
- **Dashboard-Karte ohne Geräteschlüssel:** Die Karte spricht jetzt über den Ingress von Home Assistant mit Fooodie, als angemeldeter Home-Assistant-Benutzer – wie die Seitenleiste. Keine Gerätebestätigung, keine neuen Geräteschlüssel, Bilder laden direkt. Wo Ingress nicht geht (Kartenoption `ingress: false`), nutzt die Karte wie bisher ihre REST-Befehle.
- **Geräteschlüssel abgeschafft:** Dashboard-Karten bestätigen ihr Gerät nicht mehr. Die App gibt keine Geräteschlüssel mehr aus und löscht beim Start alle vorhandenen; die Karte löscht ihren gespeicherten Schlüssel. Karten, die Ingress nicht nutzen können (Kartenoption `ingress: false` oder eine geladene Karte, die ihre Ingress-Sitzung nicht erneuern kann), brauchen einen API-Schlüssel in ihrem `rest_command`, z. B. einen Schlüssel „Nur lesen“ in `fooodie_get` (siehe README); die `X-Fooodie-Key`-Zeilen können weg. Sicherheit: Die Adresse von Home Assistant Core allein beweist nichts mehr – andere Apps im Host-Netz teilen sie. Ohne API-Schlüssel liest eine Anfrage von dort nur, was das Heimnetz liest (Seite, Bilder, Texte), und der Status für Aufrufer ohne Schlüssel lässt die Namen der Familie weg.
- Netzwerkschutz: 6to4-Adressen (2002::/16) werden ganz abgelehnt – wo so ein Paket landet, entscheidet ein Relay; eine leere Abfrage („…/r?“) wird so gesendet, wie sie ist; die eigenen Adressen des Rechners kommen zuerst von seinen Schnittstellen, sodass eine hängende DNS-Antwort für seinen Namen ihre Auffrischung nicht mehr aufhält. Import: Schrittbilder werden nur von der Rezeptseite selbst gelesen, nicht von einer Seite, zu der sie beim Scrollen weitergegangen ist.
- Rezepte: Konnten die Notizen direkt nach dem Speichern einer Änderung nicht gelesen werden, behält die Karte diese Ansicht nicht mehr – beim nächsten Öffnen wird das Rezept mit seinen Notizen neu gelesen.
- Sicherheit, Netzwerkschutz: IPv6-Adressen, die zu einer IPv4-Adresse tunneln (NAT64, 6to4, IPv4-kompatibel), werden nach der Adresse darin beurteilt, site-local fec0::/10 wird abgelehnt, und die eigenen Adressen des Rechners (IPv4 und jede IPv6-Adresse seiner Schnittstellen, alle 5 Minuten neu ermittelt) zählen als intern – solange keine bekannt ist, jede. Der freie Bilddienst läuft durch dieselbe Prüfung, und der Import-Browser hat keinen SharedWorker.
- Sicherheit, Zugriff: Wer nur ansehen darf, füllt die Einkaufsliste nicht mehr und bucht keine Packungen mehr aus dem Vorrat aus (Automationen behalten ihre API-Schlüssel); die 200-MB-Grenze für Uploads gilt nur für Personen, die planen dürfen; das Füllen der Einkaufsliste wartet höchstens 5 s auf ein laufendes; eine Frist für erste Zeile und Kopfzeilen einer Anfrage, höchstens 200 offene Verbindungen; ein unbekannter Schlüssel wird nur gebremst, solange es noch Schlüssel von vor 0.9.2 gibt, sonst soll sich die Karte neu bestätigen.
- Sicherheit, KI: Der Text eines importierten Rezepts kann die Antworten der KI für andere Rezepte nicht mehr lenken. Das Einordnen der Rezepte und die KI-Filter schicken Rezepte als Daten mit klarem Hinweis und lassen Titel oder Zutaten weg, die die KI ansprechen; nur Rezepte derselben Website teilen sich eine Anfrage. Zutatenzeilen für die Einkaufsliste werden Rezept für Rezept umgeschrieben und nur für dieses Rezept gemerkt; eine Umschreibung, die die Menge ändert (eine Stückzahl oder nach Umrechnen der Einheit die Menge), wird nicht übernommen.
- Einstellungen: Ein Name in „Darf planen und abstimmen“ und zugleich in „Darf nur ansehen“ wird beim Speichern jetzt abgelehnt (er behielt sonst still das Stimmrecht) und beim Start im Protokoll genannt – so ein Speichern ging bisher. Solange die Benutzerliste von Home Assistant nicht lesbar ist, dürfen nur die Admins der App Einstellungen ändern. Sicherheit: Mit ausgeschaltetem Sprachassistenten werden seine Anfragen sofort beantwortet, ohne bei Home Assistant etwas nachzufragen; mit ausgeschaltetem Vorrat gibt es seine Wege – auch das Barcode-Scannen – nicht (nur die Übersicht, nach der die Karte beim Start fragt, bleibt); die Importliste ist für Admins, ein einzelner Import für sie und die Person, die ihn gestartet hat; der Server-Header nennt nur die App; nur die Änderung einer bekannten Person oder eine per Sprache lädt die TV-Planungsansicht neu.
- **Integration (HACS):** Die Integration hat jetzt ein eigenes Repository, [bannanenbaer/fooodie-integration](https://github.com/bannanenbaer/fooodie-integration) – der Home-Assistant-Marketplace nimmt kein Repository, das auch eine App enthält. Sie wird dort mit jedem Release automatisch veröffentlicht, mit derselben Version und dem signierten `fooodie.zip`. Bisher über HACS aus `bannanenbaer/fooodie` installiert? In HACS dieses benutzerdefinierte Repository entfernen (deine Daten in `/config/fooodie` bleiben), `bannanenbaer/fooodie-integration` hinzufügen und Fooodie neu herunterladen. Für die App ändert sich nichts.
- Allergien: Die häufigen Allergien folgen jetzt den 14 Allergenen der EU-Lebensmittelinformationsverordnung (dazu die Listen der USA und Kanadas) und erkennen ihre typischen Zutaten in allen sechs Sprachen – „Schalentiere“ findet auch Garnelen und Muscheln, „Milch“ auch Butter und Käse, „Gluten“ auch Dinkel und Couscous, zusammengesetzte Wörter wie „Haselnusskrokant“ eingeschlossen. Im Zweifel warnt Fooodie. Neue Auswahl: Lupinen und Sulfite. Ein Hinweis sagt klar, dass Fooodie Allergene übersehen kann und keine Verantwortung übernimmt; eine wöchentliche Prüfung meldet, wenn sich die amtlichen Listen ändern.
- Einkaufsliste (Einkaufsliste-Integration): Beim Umbenennen eines Eintrags kommt zuerst der neue Name dazu – klappt das nicht, bleibt der alte Eintrag stehen, statt zu verschwinden. Einträge mit Bindestrich wie „Coca-Cola“ werden wieder abgehakt.
- Drucker: Der gewählte Drucker bleibt nach einem Neustart der App erhalten. Eine Adresse mit `ipps://` wird jetzt mit einer klaren Meldung abgelehnt, statt unverschlüsselt zu drucken – nimm `ipp://` oder nur die Adresse.
- Import: Fragen-und-Antworten-Abschnitte werden auch in französischen, spanischen, italienischen und niederländischen Rezepten weggelassen, ebenso mit Überschriften wie „FAQ zum Rezept“.
- Dashboard-Karte: Die Begrüßung, die nach Allergien fragt, erscheint auch, wenn du nur Abneigungen eingetragen hast, und verdeckt nie das Wisch-Voting, den Kochmodus oder ein anderes offenes Fenster. Hat ein `rest_command` den Schlüssel-Header verloren (z. B. nach Rückkehr zu einem älteren YAML), versucht es die Karte wie früher mit dem Schlüssel, statt einen Fehler zu zeigen.
- Kochmodus auf dem iPhone: Titel, Schließen-Knopf und die Knöpfe unten liegen in der Home-Assistant-App nicht mehr unter der Statusleiste oder dem Home-Balken.
- Sicherheit, Import: Weiterleitungen einer Rezeptseite verfolgt Fooodie jetzt selbst und prüft jeden Schritt – bisher folgte der Browser ab dem zweiten Schritt allein, so konnte eine Seite den Import ins Heimnetz umlenken. Kurzlinks funktionieren weiter; Skripte oder Daten einer Seite, die weiterleiten, werden nicht geladen.
- Sicherheit: Ein Geräteschlüssel, der 90 Tage nicht benutzt wurde, wird auf jedem Weg abgelehnt, nicht nur von der Karte. Ein Gerät, das sich neu bestätigt, behält seinen alten Schlüssel, bis der neue gespeichert ist.
- Home-Assistant-Integration: pro Person ein großer Upload gleichzeitig, bis er fertig verarbeitet ist.
- Für Entwickler: Release-Dateien werden vor den Image-SBOMs angehängt, die Image-Prüfung bricht bei Registry-Fehlern ab, statt zu raten, ein manueller Signierlauf muss vom Release-Tag aus starten; CONTRIBUTING und SECURITY präzisiert.
- Allergien und Vorlieben werden jetzt mit AES-256-GCM verschlüsselt, das jedes System lesen kann, und an die Person gebunden, der sie gehören. Bestehende Einträge werden einmal umgestellt, wenn sie zum ersten Mal gebraucht werden; der alte Schlüssel bleibt als `preferences.key.old` erhalten. Einträge aus Testversionen von 0.9.2.9 (AES-256-GCM-SIV) werden umgestellt, wo das System sie lesen kann; auf einem System ohne GCM-SIV sind sie nicht lesbar und fehlen in Plänen (das Protokoll meldet es) – bitte diese Allergien und Vorlieben neu eintragen.
- API- und Geräteschlüssel werden jetzt als Argon2id-Hashes (64 MiB, eigenes Salz pro Schlüssel; PBKDF2 mit 600 000 Durchläufen, wo das System kein Argon2id kann) statt PBKDF2 mit 200 000 gespeichert. Bestehende Schlüssel funktionieren weiter und werden umgestellt, sobald eine Nutzung das zulässt. Eine Ausnahme: Schlüssel müssen neu angelegt werden, wenn die Pepper-Datei so beschädigt war, dass sie kürzer als 32 Bytes ist (sie wird ersetzt und als `key_pepper.short` aufbewahrt). Kann die App die beschädigte Pepper-Datei nicht ersetzen, steht das im Protokoll: dann erst diesen Speicher reparieren (`/data` in der App, in der Integration der Ordner `fooodie` im Konfigurationsverzeichnis von Home Assistant, meist `/config/fooodie`) und neu starten, danach die Schlüssel neu anlegen.

## 0.9.2.8 – Home-Assistant-Theme in der Seitenleiste
- Die Fooodie-Seite in der Seitenleiste übernimmt jetzt dein Home-Assistant-Theme: Farben, Akzentfarbe, Schrift, Kartenecken und Schatten. Ein Wechsel des Themes oder von Hell/Dunkel in Home Assistant wirkt sofort, ohne Neuladen.
- Neue Einstellung unter ❓ Hilfe → Design: „HA-Theme übernehmen“ (Standard) oder „Fooodie-eigenes“. Sie wird pro Person gemerkt, wie die Sprache. Das Fooodie-eigene Design folgt Hell/Dunkel des Geräts.

## 0.9.2.7 – aufgeräumter Code
- Für Entwickler: Die langen Erklärungen zu Essensplan, Lernen und Barcode-Scanner stehen jetzt in docs/how-it-works.md statt im Code; Kommentare, die nur den Code wiederholten, sind weg. In der Nutzung ändert sich nichts.

## 0.9.2.6 – kleine Fehler, die die Tests gefunden haben
- Vorrat: „kommt auf die Liste“ bleibt nach dem Neuladen der Seite markiert.
- 🖨 Drucken / 📄 PDF: Ein Rezeptbild, das nicht mehr auf die erste Seite passt, kommt jetzt auf die nächste, statt wegzufallen.
- Eine Zutat mit einer absurd langen Zahl bringt das Umrechnen der Portionen nicht mehr durcheinander; die Zeile bleibt, wie sie ist.
- Eine Zeile nur mit „#“ in einer importierten Zutatenliste wird keine leere Zwischenüberschrift mehr.
- Jede Zeile der App ist jetzt durch Tests abgedeckt.

## 0.9.2.5 – Typprüfung
- Für Entwickler: Der Code wird jetzt in der CI und vor jedem Commit (prek) mit mypy geprüft; ein paar dabei gefundene Ungereimtheiten sind behoben. In der Nutzung ändert sich nichts.

## 0.9.2.4 – klarere Fehlerbehandlung
- Arbeit im Hintergrund (Importe, Bilder, Pläne, Erinnerungen, Sprachassistent) schreibt jeden unerwarteten Fehler jetzt mit Details ins Log, statt ihn still zu verwerfen, und läuft weiter.
- Fehlermeldungen behalten ihren Grund (z. B. „Mealie ließ sich nicht lesen: 401 Unauthorized“, „Fernseher ließ sich nicht starten: …“).
- In der Home-Assistant-Integration werden Fehler von Home-Assistant-Diensten als solche erkannt: Der KI-Ersatz, die Auswahllisten der Einstellungen und die Mealie-Prüfung machen weiter wie in der App.

## 0.9.2.3 – keine FAQ in den Schritten
- Importierte Rezepte übernehmen Fragen und Antworten einer Seite nicht mehr als Schritte („Warum heißt … so?“, „Wie lange ist … haltbar?“ – Dr. Oetker packt seine FAQ in die Rezeptdaten). Schon gespeicherte Rezepte behalten ihre Schritte; solche Schritte mit ✏️ Bearbeiten entfernen.

## 0.9.2.2 – Drucken vom iPhone und iPad
- **🖨 Drucken im Rezept funktioniert in der Home-Assistant-App auf iPhone und iPad:** Fooodie druckt das Blatt selbst auf dem Netzwerkdrucker – Bild, Zutaten in der gewählten Portion, Schritte mit ihren Bildern. Lange Schritte werden wie im Kochmodus geteilt, und über jedem Schritt steht, was er braucht. In Farbe und beidseitig, wenn der Drucker es kann.
- **Druckerwahl:** Ist kein Drucker eingetragen, sucht Fooodie im Heimnetz – einer gefunden: wird genommen und gemerkt, mehrere: du wählst (wird auch gemerkt), keiner: ein Hinweis mit dem Weg zu den Einstellungen. Du siehst immer „✓ Gedruckt“ oder einen verständlichen Grund (Drucker aus, Format nicht unterstützt …). Drucker ohne PDF bekommen AirPrint-/IPP-Everywhere-Bilder.
- **📄 Als PDF speichern** im Rezept: dasselbe Blatt als Datei (teilen oder herunterladen).
- Die Einkaufsliste nutzt dieselbe Druckerwahl und druckt nie ein leeres Blatt. Port 9100 wird nur genutzt, wenn die Adresse ihn nennt („192.168.1.20:9100“).

## 0.9.2.1 – sauberere Uploads
- **Hochgeladene und importierte Rezepte:** Eine Zutat, die die Seite oder der Scan auf zwei Zeilen verteilt („3 EL rote“ + „vegane Thai-Curry -Paste“), wird wieder eine Zeile, und Werbung nach einem Gedankenstrich verschwindet aus dem Titel („… – dein neues Lieblingsrezept“). Schon gespeicherte Rezepte bleiben, wie sie sind.
- **Lange Schritte**, die das halbe Rezept enthalten, werden als mehrere kürzere Schritte gezeigt (Rezept, Kochmodus, Sprache); das gespeicherte Rezept bleibt unverändert.
- Die Wochenansicht zeigt „✨ KI-Plan“ neben einem Gericht nicht mehr doppelt.

## 0.9.2 – Sicherheit und Feinschliff
- **Wichtig für eigene Automationen:** Einkaufsliste füllen und Strichcodes scannen brauchen jetzt einen API-Schlüssel (Header `X-Api-Key`) – die Home-Assistant-Adresse allein beweist nichts mehr. Lege unter ⚙ Einstellungen → API-Schlüssel einen Schlüssel mit dem neuen Recht **„Nur Einkauf“** an, siehe README („Eigene Automationen“). Dashboard-Karten und Seitenleiste funktionieren wie bisher.
- **Geräteschlüssel:** Jeder Browser und jede App bekommt genau einen Schlüssel mit dem Namen des Geräts („Gerät: iPad (App)“); ein gültiger Schlüssel bleibt, ein in Fooodie gelöschter wird bei der nächsten Bestätigung ersetzt. Wird der Browser-Speicher geleert, bekommt das Gerät einen neuen Schlüssel; der alte verfällt nach 90 Tagen ohne Nutzung (oder lösche ihn unter API-Schlüssel).
- **Kochmodus** lässt den Bildschirm an, auch wenn Home Assistant das Dashboard neu anordnet (am iPad ging das Display aus).
- Karten bekommen keine Fehler mehr, bei denen Home Assistant Geräteschlüssel ins Log schreibt; Schlüssel können im Header reisen (README).
- Viele Korrekturen aus einem Komplett-Test und einer Sicherheitsprüfung: sicherere Uploads, Bilder, Drucker, Suchen und Grenzen; Schritt-Zutaten übergehen Hinweise und fertige Massen; klarere Wochenhinweise, Einstellungen in vier Gruppen, gleich große Rezeptkacheln.

## 0.9.1 – Einkaufsliste selbst drucken
- **Netzwerkdrucker:** Fooodie druckt die Einkaufsliste selbst – ohne Home-Assistant-Skript. In der Einrichtung (🛒 Einkaufsliste) sucht „🔎 Drucker suchen“ im Heimnetz, oder du gibst die IP-Adresse des Druckers ein; „Testseite drucken“ prüft es. Klappt mit AirPrint-/IPP-Druckern (PDF) und Druckern an Port 9100 (PostScript).
- Der Knopf 🖨 Drucken nutzt den Drucker, wenn einer eingestellt ist, sonst wie bisher das Druckskript.

## 0.9.0.3 – Fehlerbehebungen
- Ein Scan hakt keine fremden kurzen Einträge mehr ab („Ei“ passt nicht mehr zu „Weizenmehl“).
- Wird ein gescannter Artikel auf der Einkaufsliste (HACS) umbenannt, ersetzt er den alten Eintrag, statt beide stehen zu lassen.
- **Neuigkeiten** zeigt wieder die neueste Version (vierstellige Versionen wie 0.9.0.2 wurden übersprungen).
- Die Einstellungen zeigen deine To-do-Listen auch dann, wenn Home Assistant die Dienst-Abfrage nicht beantwortet.
- Fehlende Übersetzungen ergänzt.

## 0.9.0.2 – Kochmodus per Sprache steuern
- „Nächster Schritt“, „einen Schritt zurück“, „Schritt wiederholen“ und „Kochen beenden“ steuern jetzt auch die offene Kochseite – in der App und HACS-Integration.

## 0.9.0.1 — Korrektur des Release-Builds
- Technische Korrektur des Release-Builds; keine sichtbaren Änderungen an der App.

## 0.9.0 – auch als Home-Assistant-Integration (HACS), neue Einstellungen, Allergie-Begrüßung
- **Auch als Integration über HACS** – für Home Assistant Container und Core, wo es keine Apps gibt. Gleiche Oberfläche, Karte und Funktionen; die Person kommt aus der Home-Assistant-Anmeldung. Ein paar Dinge kann nur die App (Import-Browser, Texterkennung ohne KI, Netzwerkspeicher, direkter Port); die Einstellungen sagen das. Entweder die App oder die Integration nutzen, nicht beides (die Integration warnt, wenn die App auf demselben Home Assistant läuft).
- **Allergie-Begrüßung:** Wenn eine Person Fooodie zum ersten Mal öffnet, fragt es einmal nach Allergien und Unverträglichkeiten (häufige mit einem Tipp). Pro Person gemerkt, kommt also auf einem anderen Gerät nicht wieder; wer schon Allergien eingetragen hat, wird nicht gefragt.
- **Einstellungen sehen überall gleich aus:** ein Fenster mit fester Größe, Beschriftung links und Eingabe rechts, Auswahllisten im Fooodie-Stil mit Tastatur- und Screenreader-Unterstützung, −/＋ für Zahlen und Uhrzeiten. Fernseher, „Fernseher einschalten mit“ und das Druck-Skript wählst du mit ihrem Namen aus Home Assistant aus. Auf breiten Bildschirmen sind alle Kategorien auf einmal zu sehen.
- **Was ist neu:** Nach einem Update sehen Admins einmal, was neu ist – in ihrer Sprache. Wieder öffnen unter ⚙ Einstellungen → Werkzeuge → 📰 Was ist neu. README und dieses Änderungsprotokoll gibt es in allen sechs eingebauten Sprachen.
- Rezept-Import und Einkaufsvorschau zeigen ihren Fortschritt wieder in deiner Sprache.
- Geöffnete Auswahllisten (z. B. die Rezept-Einordnung) nutzen die Farben deines Home-Assistant-Designs.
- Intern: Die API liegt jetzt in `api.py`, gemeinsam für App und Integration; die Online-Demo kann die Einstellungen öffnen; Pillow 13 auch in den Integrationstests. Am Verhalten ändert sich nichts.

## 0.8.2 – Dashboard-Karten bestätigen ihr Gerät ohne Anmelde-Token
- Die Dashboard-Karte schickt das Home-Assistant-Anmelde-Token des Browsers nicht mehr. Sie schickt mit ihrem `rest_command.fooodie_post`-Aufruf einen einmaligen Zufallswert (192 Bit, eine Minute gültig, nur einmal verwendbar); Home Assistant hält fest, welche angemeldete Person diesen Dienstaufruf gemacht hat, und Fooodie liest das über seine eigene Supervisor-Verbindung aus dem `call_service`-Ereignis. Es zählen nur direkte Aufrufe einer Person (keine Automationen oder Skripte, kein übergeordneter Kontext). Ohne das Ereignis wird die Karte nicht bestätigt – es gibt keinen Ausweichweg. Fooodie verbindet sich gar nicht mehr mit `homeassistant:8123`, es gibt also keine Verbindung mit ungeprüftem Zertifikat mehr.
- Tests: etwa 190 neue Tests für die HTTP-Endpunkte (wer was darf: bestätigtes Gerät, API-Schlüssel, Seitenleiste, Home Assistant selbst), die Hintergrundaufgaben, den Import-Browser, die KI-Anbieter, PDF-/Foto-Lesen, den Sprachassistenten, Übersetzungen, Planung, Vorrat, Filter, Zutaten, Datenumzug, Mealie, Erinnerungen und den WebSocket-Client für Home Assistant. Testabdeckung 97,7 % der Zeilen und 93,5 % der Zweige; CI schlägt unter 95 % / 85 % fehl.
- Strengerer Linter: ruff prüft jetzt auch pycodestyle-Warnungen, bugbear, builtins, comprehensions und bandit-Regeln (Sicherheit); alle Funde behoben (Ausnahmen werden mit `raise … from` verkettet, keine überdeckten Builtins, kürzere Zeilen). Die wenigen bewussten Ausnahmen sind in `ruff.toml` begründet. Am Verhalten ändert sich nichts.
- Reproduzierbarer Image-Bau: Ubuntu-Pakete aus einem festen Archiv-Schnappschuss (amd64), Zeitstempel aus `SOURCE_DATE_EPOCH`, keine Bauspuren im Image. Ein neuer Workflow baut das Image zweimal und prüft, dass die Digests gleich sind (docs/reproducible-build.md, mit den Grenzen auf aarch64). Die App selbst ändert sich nicht.

## 0.8.1 – Sicherheitsupdates
- Pillow 13.0.0 (behebt alle bekannten Pillow-Schwachstellen; 12.x bleibt betroffen). Pillow 13 braucht Python 3.11 oder neuer, daher baut die App jetzt auf dem Playwright-Image für Ubuntu 24.04 (Python 3.12) statt 22.04 (Python 3.10). Playwright bleibt bei 1.65.3.

## 0.8.0 – alles auf Englisch
- **Wichtig: API-Schlüssel müssen neu angelegt werden.** API- und Geräteschlüssel werden jetzt als PBKDF2-Hashes gespeichert (200 000 Durchläufe, app-weiter zufälliger Pepper in `/data/key_pepper`) statt SHA-256. Alte Hashes lassen sich nicht umwandeln: Vorhandene API-Schlüssel sind als „seit 0.8.0 ungültig, bitte neu anlegen“ markiert (ein Admin legt unter ⚙ Einstellungen → Werkzeuge → API-Schlüssel neue an und löscht die alten Einträge); Dashboard-Karten bekommen über die Home-Assistant-Anmeldung automatisch einen neuen Geräteschlüssel.
- Code, Kommentare, Dateinamen, Datenbanktabellen und -spalten, Namen der Einstellungen, API-Pfade und JSON-Felder sind jetzt englisch (z. B. `essen.py` -> `server.py`, `karte.js` -> `card.js`, `rezepte` -> `recipes`, `waehler` -> `voters`, `/api/rezept/<id>` -> `/api/recipe/<id>`).
- Vorhandene Daten werden beim ersten Start übernommen: die Datenbank (eine Kopie bleibt als `/data/fooodie.db.before-0.8.0`; nichts wird gelöscht), die Einstellungen (auch alte Namen aus den Supervisor-Optionen), Bilder, Übersetzungen, der Verschlüsselungsschlüssel, die Sätze des Sprachassistenten und die Sicherungen auf dem Netzwerkspeicher. Dashboard-Karten behalten ihre Konfiguration (`groesse`, `tage` …), und Geräte bleiben bestätigt.
- `rest_command`: Die Variablen heißen jetzt `path` und `data` (README). Die alten Namen `pfad` und `daten` funktionieren weiter – Karte und Sprachassistent schicken beide.
- Die Automation des Sprachassistenten wird bei jedem Start neu geschrieben, solange der Sprachassistent an ist.
- Skripte und Automationen mit den alten API-Pfaden für Barcodes, die Einkaufsliste und den Sammelimport funktionieren weiter.
- Wochentage werden als Mon … Sun gespeichert.

## 0.7.0 – KI-Anbieter, eigener Bildserver, Einstellungen nur in der App, Sicherheit
- Sprachassistent (Einstellungen → Sprache → Sprachassistent): Fooodie legt die Automation „Fooodie – voice assistant“ in Home Assistant selbst an und antwortet in der Sprache, in der du sprichst – Englisch, Deutsch, Spanisch, Französisch, Niederländisch und Italienisch eingebaut; für KI-übersetzte Sprachen schreibt die KI die Sätze und Tageswörter (vor der Nutzung geprüft). „Was gibt's heute/am Freitag zu essen?“, „Lies mir den Essensplan vor“, „Was brauche ich für Lasagne?“, Kochen per Sprache („Kochmodus starten“, „nächster Schritt“, „Schritt zurück“, „Schritt wiederholen“), „Setz die Zutaten für morgen auf die Einkaufsliste“, „Haben wir noch Reis?“, „Plane Lasagne für Samstag“, „Am Freitag möchte ich was anderes“, „Ich stimme für/gegen …“. Ein Lautsprecher zählt als Haushalt (darf vorschlagen, tauschen und die Einkaufsliste füllen, stimmt nie ab); abstimmen nur, wenn Home Assistant die Person kennt. Fooodie liest die Person aus dem eigenen Lauf der Automation und beantwortet nur Anfragen aus einem echten Lauf.
- Dashboard-Karten bestätigen das Gerät selbst mit der Home-Assistant-Anmeldung (Home Assistant sagt Fooodie, wessen Anmeldung das ist; sie wird nicht gespeichert, Fehlversuche werden gebremst) – niemand muss vorher die Seitenleiste öffnen.
- 🌐 Rezept in deine Sprache übersetzen (Rezept-Editor; importierte oder angezeigte Rezepte in einer anderen Sprache bieten es an). Die KI füllt Titel, Zutaten und Schritte aus; gespeichert wird erst, wenn du auf Speichern tippst. Mengen und Zeilenzahl müssen gleich bleiben.
- Der Sprach-Knopf zeigt die aktuelle Sprache und öffnet eine Liste aller Sprachen.
- Einstellungen gibt es nur noch in Fooodie (⚙), nicht mehr doppelt in Home Assistant (Apps → Fooodie → Konfiguration). Beim ersten Start werden alle bisherigen Werte (auch Schlüssel) übernommen.
- KI-Anbieter als Liste: Ollama, Google Gemini, Anthropic Claude, OpenAI und jeder OpenAI-kompatible Dienst (OpenRouter, LM Studio, LocalAI …), jeweils mit Adresse/Modell/Schlüssel; die Reihenfolge ist die Reihenfolge der Anfragen. Schlüssel werden nie wieder angezeigt. Die in Home Assistant eingerichtete KI steht mit einem Hinweis dabei, welche gefunden wurden.
- KI-Bilder: Bild-KI in Home Assistant, ein KI-Anbieter (OpenAI, Gemini), dein eigener Bildserver (Automatic1111/Forge, Fooocus-API oder OpenAI-kompatibel) oder der kostenlose Dienst Pollinations.
- Abstimmen, Bewerten und Vorschlagen von einer Dashboard-Karte nur als bestätigte Person (einmal Fooodie in der Seitenleiste öffnen bestätigt das Gerät). Feste Tage können nur Admins verschieben. Der Import-Browser läuft ohne Root-Rechte in einem eigenen Prozess. CORS nur für das eigene Home Assistant, Größenbegrenzungen vor dem Lesen, Uploads nach dem Import entfernt, Rezepttitel aus dem Netz ohne Links in Benachrichtigungen, Barcode-Bibliothek mit Integritätsprüfung.
- Änderungen nur als bestätigte Person (Seitenleiste, API-Schlüssel oder bestätigtes Gerät) – ein mitgeschickter Name zählt nirgends mehr. Ohne Person darf Home Assistant nur die Einkaufsliste füllen/sortieren und Barcodes buchen (Automationen). Mit „nur registrierte“ zeigen Dashboard-Karten auf unbestätigten Geräten nur Plan und Abstimmung. Die Seitenleiste ist jetzt für alle Benutzer offen (die Einstellungen bleiben bei den Home-Assistant-Administratoren), damit jeder sein Gerät bestätigen kann. API-Schlüssel handeln nur als die Person, die sie anlegt.
- Import und Bilder: Jede Weiterleitung wird geprüft und nur die geprüfte Adresse verbunden (nichts im Heimnetz, auch nicht über einen umgebogenen Namen), keine WebSockets im Import-Browser, Bilder in reduzierter Größe dekodiert, PDFs begrenzt und alle temporären Dateien entfernt. Auf dem direkten Port nur eigene Servernamen und JSON von der eigenen Seite.
- Grenzen gegen Überlastung: Mengen, Daten, Listenlängen, gleichzeitige große Uploads, wartende Uploads; Mealie nur auf seinem eigenen Server.
- Die Übersetzung läuft in kleineren Paketen und nutzt zuerst die KI in Home Assistant.
- Spanisch, Französisch, Niederländisch und Italienisch sind eingebaut (sprachen/*.json, gehen ohne KI; sie gehen vor einem KI-Lauf, Korrekturen im Übersetzungs-Editor kommen obendrauf). Die Spracheinstellung bietet sie direkt an.
- Jede Übersetzung wird geprüft (Platzhalter und Emoji erhalten, nichts mehr auf Englisch, richtige Schrift, Du-Form, Zeilenumbrüche, Länge): Ein KI-Lauf nimmt nur Texte, die bestehen, und fragt für den Rest noch einmal; der Übersetzungs-Editor zeigt die Hinweise mit einem Filter und „✨ Markierte Texte neu übersetzen“. Werkzeug für die eingebauten Sprachen: `werkzeuge/sprachen.py` (prüfen, Lücken mit einer KI oder von Hand füllen), läuft auch auf GitHub bei jedem Push.
- Einkaufsliste auf Spanisch, Französisch, Niederländisch und Italienisch: Zutaten, Einheiten („2 cucharadas“, „3 gousses“, „1 blik“, „2 spicchi“) und Mehrzahlformen werden verstanden und zusammengerechnet; Einheiten, Packungen und Abteilungen werden in dieser Sprache geschrieben (vorher kamen sie auf Englisch heraus). Zeilen in einer anderen Sprache schreibt die KI in die Sprache der Liste um.
- Erinnerungstext korrigiert: „1 dish“ / „3 dishes“ (dort stand „dishen“).
- Übrig gebliebenes Deutsch korrigiert: Wochentage und „zweimal Fleisch“ in Plan-Hinweisen, „zuletzt“ auf Rezeptkarten; die Filter-Chips wechseln die Sprache sofort.
- Übersetzungen: Leerzeichen und Zeilenumbrüche an den Rändern bleiben erhalten (keine zusammengeklebten Wörter mehr), die KI nutzt immer die Du-Form und dieselben Kernbegriffe (einmal übersetzt und jedem Paket mitgegeben); „🔄 Alles neu übersetzen“ behält von Hand bearbeitete Texte.
- KI in Home Assistant: Eine kurze Überlastung oder ein Minutenlimit pausiert sie für eine Minute (nicht eine Stunde); dringende Aufgaben warten auf sie, statt auf ein langsames lokales Modell auszuweichen.
- Seiten, die mit HTTP 402 sperren (z. B. Allrecipes), sagen das jetzt statt „Seite nicht gefunden“.

## 0.6.0 – Einrichtung, Sprachen, internationale Einkaufsliste
- Erster Start: eine geführte Einrichtung für Home-Assistant-Administratoren – Personen (aus Home Assistant), KI (mit Test), Einkaufsliste (jede To-do-Liste), Rezepte (Mealie, Lesezeichen), Netzwerkspeicher, Sprache. Lässt sich unter Einstellungen → Werkzeuge erneut starten.
- Einstellungen in Kategorien (Personen, Planung, Abstimmung, Erinnerungen, Einkauf, KI, Import, Sprache, Speicher & Sicherheit, Werkzeuge), sofort gespeichert. Nur Home-Assistant-Administratoren können sie öffnen (mit Home Assistant geprüft).
- Jede Sprache: Die angebundene KI übersetzt Fooodie in die Sprache von Home Assistant; ein eingebauter Editor korrigiert einzelne Texte (bleibt beim erneuten Übersetzen erhalten). Der EN/DE-Knopf schaltet auch durch übersetzte Sprachen.
- Die Einkaufsliste versteht Englisch: Einheiten (lb, oz, tbsp, tsp, cup, clove, can, tin, bunch …), Mehrzahl, Synonyme (cilantro = coriander, beef mince = ground beef …), englische Namen und Abteilungen, „1 can chopped tomatoes (400 g each)“. Zeilen in anderen Sprachen schreibt die KI einmal um, danach werden sie zusammengerechnet.
- Das Lesezeichen ist vom Import-Fenster nach Einstellungen → Import und in die Einrichtung umgezogen.
- Eine leere Rezeptliste zeigt eine Begrüßung statt „Nichts gefunden“; die Websuche bietet englische Rezeptseiten statt deutscher Shops an.

## 0.5.0 – Aktivitäten, KI-Bilder, neues Logo
- Aktivitäten: Tage ohne Kochen wie „🍲 Reste“ und „🍽️ Essen gehen“ sind eingebaut. In den Einstellungen änderbar und erweiterbar (Name, Symbol), mit wie oft die KI sie planen darf (nie, etwa einmal im Monat, alle 2 Wochen, 1–3-mal pro Woche) und erlaubten Wochentagen. Der KI-Plan verteilt sie, nie zwei hintereinander; beim Vorschlagen sind sie einen Tipp entfernt. Vorhandene Rezepte namens „Leftovers“/„Reste“ werden übernommen. Aktivitäten landen nie auf der Einkaufsliste.
- ✨ KI-Bild mit einem Klick für Rezepte ohne Foto: über eine bildfähige KI in Home Assistant oder den kostenlosen Dienst Pollinations (bekommt nur den Namen des Gerichts und die Hauptzutaten). Einstellungen → Funktionen → KI-Bilder.
- Neues Logo und App-Symbol.
- Design: Status-Chips auf dem Foto besser lesbar, Import-Linkfeld ohne abgeschnittenen Hinweis, beschriftete Pfeile, größere Tippflächen auf dem Handy.

## 0.4.0 – Einfachere Einstellungen
- Handys für Erinnerungen: Die Handys mit der Home-Assistant-App werden aufgelistet; einfach für jedes eine Person wählen.
- „Speicher auslagern“ (vorher NAS): einen in Home Assistant eingerichteten Netzwerkspeicher aus einer Liste wählen.
- KI-Bereich: Ollama-Adresse und -Modell (aus einer Liste gewählt, sobald Ollama antwortet), Gemini- und Claude-Schlüssel (werden nie wieder angezeigt) und „KI aus Home Assistant“: eine in HA eingerichtete KI wählen (Google, OpenAI, Claude, Ollama …) – Fooodie nutzt sie über HA und sieht die Schlüssel nie.
- Rezept schreiben: ein Feld pro Zutat (Enter fügt die nächste hinzu, ✕ entfernt, mehrere eingefügte Zeilen werden aufgeteilt); Hinweise für die Schritte.
- Import von Seiten ohne Rezeptdaten: Werbung, FAQ, Shop-Hinweise, Links zu anderen Rezepten und Geschichten werden nicht mehr als Schritte übernommen.

## 0.3.1
- „Heute“ in der großen Karte und im Tagesbereich stand senkrecht als „H e“ – behoben, breit und auf dem Handy.

## 0.3.0 – Umstieg von Mealie
- Einstellungen → „Umstieg von Mealie“: kopiert alle Rezepte (Zutaten, Schritte, Portionen, Zeit, Bild, Quelle) in einem Rutsch. Mit der Mealie-Integration in Home Assistant muss nichts eingegeben werden; sonst die Mealie-Adresse und ein API-Token (nur für diesen Lauf genutzt, nie gespeichert). Ein erneuter Lauf überspringt schon kopierte Rezepte; Mealie bleibt unverändert.

## 0.2.0 – Fooodie
- Die App heißt jetzt **Fooodie** (Slug `fooodie`, Karte `custom:fooodie-card`).
- EN/DE-Knopf in der Werkzeugleiste: wechselt die Sprache sofort, ohne Speichern oder Neuladen; pro Person gemerkt. Die Spracheinstellung gilt ebenfalls sofort.

## 0.1.2 – Menüs
- Ein ganzes Menü pro Tag planen: „＋ Vorspeise“, „＋ Beilage“, „＋ Nachtisch“ unter dem Gericht – ein Rezept (passende zuerst) oder freier Text („Reis“). Eine Vorspeise und ein Nachtisch pro Tag, beliebig viele Beilagen; klein in der Wochenliste angezeigt.
- Die Einkaufsliste enthält die Zutaten der Gänge; später hinzugefügte Gänge kommen beim nächsten Mal noch auf die Liste.
- Admin-Knöpfe erscheinen nur in der Seitenleiste (Admin-Aktionen brauchen eine geprüfte Person).

## 0.1.1 – Sicherheitskorrekturen
- Admin-Aktionen nur mit geprüfter Person (Seitenleiste über Ingress oder ein API-Schlüssel); ein von der Dashboard-Karte geschickter Name reicht nicht.
- Import-Browser: aktuelles Chromium (Playwright 1.65.2), kein Zugriff auf Adressen im Heimnetz, keine Zugangsdaten in seiner Umgebung. Bilder nur von öffentlichen http(s)-Adressen, höchstens 15 MB / 40 Megapixel.
- Grenzen gegen Überlastung: höchstens 31 Tage pro Plan/KI-Plan/Abstimmung/Einkaufslauf, Größengrenzen für Rezepte, schnellerer Schrittabgleich, Größengrenze für Anfragen, höchstens 3 Einkaufsvorschauen gleichzeitig; abgestürzte Importe werden nach einem Neustart nicht wiederholt.
- Typprüfungen beim Speichern von Rezepten, temporäre PDF-Bilder entfernt, interne Dateimarke im Rezepttext abgelehnt.

## 0.1.0
- Erste öffentliche Version: standardmäßig Englisch, Deutsch wählbar (folgt der Sprache des Home-Assistant-Benutzers).
- Essensplan mit Abstimmung, KI-Plan mit Abwechslungsregeln, Rezept-Import (Link, Text, Foto/PDF, Lesezeichen), Kochmodus, Einkaufsliste, optionaler Vorrat mit Barcode-Scan, Bewertungen, verschlüsselte Allergien/Vorlieben, Erinnerungen.
