<p align="center"><img src="images/logo.png" alt="Fooodie" width="420"></p>

<h1 align="center">Fooodie per Home Assistant</h1>

<p align="center">
  Pianificate insieme i pasti della famiglia – importare ricette, pianificare la settimana, far votare tutti,<br>
  cucinare passo dopo passo e riempire la lista della spesa, tutto dentro Home Assistant.
</p>

<p align="center">
  <a href="https://www.bestpractices.dev/projects/17396"><img src="https://www.bestpractices.dev/projects/17396/badge" alt="OpenSSF Best Practices"></a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/bannanenbaer/fooodie"><img src="https://api.scorecard.dev/projects/github.com/bannanenbaer/fooodie/badge" alt="OpenSSF Scorecard"></a>
  <a href="https://api.reuse.software/info/github.com/bannanenbaer/fooodie"><img src="https://api.reuse.software/badge/github.com/bannanenbaer/fooodie" alt="REUSE status"></a>
  <a href="https://codecov.io/gh/bannanenbaer/fooodie"><img src="https://codecov.io/gh/bannanenbaer/fooodie/graph/badge.svg" alt="Codecov"></a>
</p>

<p align="center">

[English](README.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Français](README.fr.md) · **Italiano** · [Nederlands](README.nl.md)

**[▶ Prova la demo dal vivo](https://bannanenbaer.github.io/fooodie/?lang=it)** – gira nel tuo browser con una famiglia inventata, non viene salvato nulla.

Le funzioni di IA sono opzionali – anche completamente in locale con Ollama (le immagini IA allora con un proprio server di immagini, o disattivate; [IA](#ia-opzionale)).

</p>

<table align="center">
  <tr><th>Home Assistant OS / Supervised</th><th>Home Assistant Container / Core</th></tr>
  <tr><td align="center"><b>App</b> (consigliata)</td><td align="center"><b>Integrazione</b> tramite HACS</td></tr>
  <tr>
    <td align="center"><a href="https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fbannanenbaer%2Ffooodie"><img src="https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg" alt="Aggiungi il repository dell'app Fooodie a Home Assistant"></a></td>
    <td align="center"><a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=bannanenbaer&amp;repository=fooodie-integration&amp;category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Apri Fooodie in HACS"></a></td>
  </tr>
</table>

<p align="center">Non sai quale scegliere? Vedi <a href="#app-o-integrazione">App o integrazione?</a></p>

**Lingue:** inglese, tedesco, spagnolo, francese, olandese e italiano sono integrati. Per qualsiasi altra lingua, l'IA che
colleghi traduce tutta l'app nella lingua impostata in Home Assistant (Impostazioni → Lingua); ogni testo può poi essere
corretto in un editor integrato.

**Indice:** [Funzioni](#funzioni) · [App o integrazione?](#app-o-integrazione) · [Installazione come app](#installazione-come-app) ·
[Installazione con HACS](#installazione-con-hacs-integrazione) · [Passaggio da Mealie](#passaggio-da-mealie) ·
[Opzioni](#opzioni-selezione) · [Note sulla sicurezza](#note-sulla-sicurezza) · [Sviluppo](#sviluppo) · [Licenza](#licenza)

## Funzioni
<p align="center"><img src="images/screenshots/demo.gif" alt="Demo di Fooodie: il piano settimanale, il voto scorrendo, poi la modalità cucina" width="800"></p>

| Piano settimanale | Votazione | Modalità cucina | Lista della spesa |
|---|---|---|---|
| [<img src="images/screenshots/plan-phone.png" alt="Piano settimanale su un telefono" width="190">](images/screenshots/plan-desktop.png) | [<img src="images/screenshots/vote-phone.png" alt="Voto scorrendo su un telefono" width="190">](images/screenshots/vote-desktop.png) | [<img src="images/screenshots/cooking-phone.png" alt="Modalità cucina su un telefono" width="190">](images/screenshots/cooking-desktop.png) | [<img src="images/screenshots/shopping-phone.png" alt="Lista della spesa su un telefono" width="190">](images/screenshots/shopping-desktop.png) |

<sub>Immagini del telefono – toccane una per la vista desktop. Create con [`tools/screenshots.py`](tools/screenshots.py) dalla [demo online](https://bannanenbaer.github.io/fooodie/) (famiglia e ricette inventate, immagini disegnate).</sub>

- **Ricette** – importare da un link (dati di ricetta schema.org, anche le immagini dei passi), da testo incollato, da foto o
  PDF (riconoscimento del testo più IA opzionale), con un segnalibro per i siti che bloccano i download, oppure scriverle tu.
- **Piano dei pasti con votazione** – proponi piatti per ogni giorno, tutti votano (👍 / 👎 / ⭐), decide la maggioranza;
  gli amministratori possono fissare un giorno. Voto scorrendo da una notifica sul telefono.
- **Piano dell'IA** – riempie i giorni liberi con regole di varietà: solo piatti principali, semplice ed economico nei giorni
  feriali, niente carne né lo stesso contorno due volte di fila, lo stesso tipo di piatto (hamburger, zuppa, curry …) al
  massimo una volta a settimana, la stessa ricetta al massimo ogni 4 settimane. Le allergie non vengono mai pianificate, i
  piatti poco amati meno spesso. Se non va bene niente, può cercare sul web la ricetta più votata e importarla.
- **Menu** – antipasto, contorni e dolce per il piatto di ogni giorno (ricetta o testo libero), inclusi nella lista della spesa.
- **Modalità cucina** – passo dopo passo con gli ingredienti di ogni passo, timer, adattamento delle porzioni, modalità orizzontale.
  Una pagina web non può suonare su un telefono bloccato: per questo fai annunciare i timer su un altoparlante
  o falli inviare al telefono come notifica push (impostazioni, «Promemoria e timer»).
- **Lista della spesa** – somma gli ingredienti dei piatti scelti e riempie una lista di cose da fare di Home Assistant
  (lista della spesa integrata, Bring!, Todoist …), ordinata per reparti del supermercato. Capisce unità e nomi in inglese,
  tedesco, spagnolo, francese, olandese e italiano («2 cipolle» + «1 cipolla», «1 lb ground beef» + «500 g di carne
  macinata», «2 cucharadas», «3 gousses d'ail»); le righe in una lingua diversa da quella della lista vengono riscritte una
  volta dall'IA e poi sommate anch'esse.
- **Acquistare nei negozi** (Germania) – mette la lista della spesa nel carrello di Picnic, in una lista di cose da fare o nel tuo script: solo il carrello, mai un ordine; vedi [sotto](#acquistare-nei-negozi-germania).
- **Attività** – giorni senza cucinare (avanzi, mangiare fuori …) con frequenza e giorni della settimana propri.
- **Immagini con IA** – un clic dipinge una foto per le ricette che non ne hanno (IA per immagini in Home Assistant, un
  fornitore di IA come OpenAI o Gemini, il tuo server di immagini – Automatic1111/Forge, Fooocus o compatibile con OpenAI –
  o un servizio gratuito). Un'immagine non ti piace? Chiedine una nuova con un desiderio («con più pasta»); la vecchia resta
  finché non prendi la nuova. Se è configurata un'IA di testo, riceve titolo, ingredienti e passaggi della ricetta e
  il tuo desiderio, e descrive il piatto. Il servizio di immagini scelto riceve questa descrizione o, se manca, titolo,
  ingredienti principali e il tuo desiderio. Numeri di telefono e indirizzi e-mail vengono omessi se Fooodie li riconosce.
- **Dispensa** (opzionale) – scansione dei codici a barre (Open Food Facts), date di scadenza, scorta minima.
- **Valutazioni, allergie e preferenze** – le preferenze sono salvate cifrate e mostrate solo a chi le ha inserite. Ricetta, modalità cucina, TV e ricetta stampata segnalano, senza nomi, ciò che qualcuno in famiglia non può mangiare; lo dice anche l'assistente vocale. Gli allergeni comuni (i 14 allergeni UE, in tutte e sei le lingue) riconoscono anche i loro ingredienti tipici, ad es. «crostacei e molluschi» → gamberi, cozze.
  > **Nota:** Fooodie riconosce gli allergeni solo dalle parole dell'elenco degli ingredienti e dei passaggi e può non vederne alcuni – ad es. nei prodotti pronti, con nomi insoliti, con errori di battitura o come tracce. Controlla sempre tu stesso ingredienti e confezione. Non ci assumiamo alcuna responsabilità.
- **Promemoria** tramite l'app di Home Assistant (votare, scongelare, alimenti mancanti).
- **Assistente vocale** – «Cosa si mangia oggi?», cucinare passo dopo passo a voce, lista della spesa, pianificare e votare
  con Home Assistant Assist, in tutte le lingue che parla Fooodie.
- **Lingue** – inglese, tedesco, spagnolo, francese, olandese e italiano integrati, ogni altra lingua tradotta dall'IA; le
  ricette si possono tradurre su richiesta.

## App o integrazione?
| | App (componente aggiuntivo) | Integrazione (HACS) |
| --- | --- | --- |
| Home Assistant OS / Supervised | ✅ | ✅ |
| Home Assistant Container / Core | – (niente app) | ✅ |
| Piano dei pasti, votazione, piano dell'IA, modalità cucina, lista della spesa, dispensa, promemoria, assistente vocale, traduzioni | ✅ | ✅ |
| Pannello laterale e scheda della dashboard | ✅ (scheda della dashboard tramite l'Ingress di Home Assistant; `rest_command` come alternativa) | ✅ (integrata, niente da configurare) |
| Chi è chi | l'accesso a Home Assistant tramite Ingress (barra laterale e schede della dashboard); una chiave API nel `rest_command` nell'alternativa | l'accesso a Home Assistant di ogni richiesta |
| Importazione da pagine web | browser di importazione (Chromium) – anche pagine che costruiscono la ricetta con JavaScript | la pagina così come arriva (dati di ricetta schema.org); altrimenti il segnalibro o «Incolla testo» |
| Foto e PDF | riconoscimento del testo (Tesseract, poppler) più IA | solo IA (il testo dei PDF viene letto senza IA) |
| Immagini su un archivio di rete (NAS), backup del database sul NAS | ✅ | – (immagini in `/config/fooodie`, parte del backup di HA) |
| Porta diretta con chiavi API | ✅ (opzionale) | – (token di accesso a lunga durata su `/api/fooodie/…`) |
| Gira | in un proprio container | dentro il processo di Home Assistant |

**Quale scegliere?** Home Assistant OS o Supervised: l'**app** – sa fare tutto e resta separata da Home Assistant. Home
Assistant Container o Core: l'**integrazione**. Usa **solo una delle due** sullo stesso Home Assistant – ognuna ha il suo
database, quindi piani, promemoria e lista della spesa verrebbero gestiti due volte. L'integrazione avvisa quando trova
l'app in funzione (quando la aggiungi e come riparazione in Impostazioni → Sistema → Riparazioni). Per passare dall'una
all'altra non c'è ancora un trasferimento automatico dei dati: le ricette arrivano tramite i loro link (importazione
multipla) o da Mealie.

## Installazione come app
[![Aggiungi il repository di Fooodie al tuo Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fbannanenbaer%2Ffooodie)

1. Clicca il pulsante qui sopra, oppure in Home Assistant: **Impostazioni → App → Negozio delle app → ⋮ → Repository**,
   aggiungi `https://github.com/bannanenbaer/fooodie`.
2. Installa e avvia **Fooodie**, poi aprilo nella barra laterale.
3. Un amministratore di Home Assistant riceve una breve **configurazione**: chi pianifica e vota (persone di Home
   Assistant), quale IA usare, quale lista di cose da fare è la lista della spesa, le ricette da Mealie e il segnalibro,
   l'archivio di rete per le immagini e la lingua. Tutto si può cambiare dopo in ⚙ Impostazioni, e la configurazione si può
   ripetere da Impostazioni → Strumenti.

### IA (opzionale)
Scegline una nella configurazione o in Impostazioni → IA:
- **Un'IA già configurata in Home Assistant** (integrazioni Google, OpenAI, Anthropic, Ollama …) – la cosa più semplice;
  Fooodie non vede mai la chiave.
- **Fornitori di IA** come elenco, interpellati nell'ordine che imposti: **Ollama** (locale: indirizzo, ad es.
  `http://ollama.local:11434`, e modello), **Google Gemini**, **Anthropic Claude**, **OpenAI** e qualsiasi servizio
  **compatibile con OpenAI** (OpenRouter, LM Studio, LocalAI …). Le chiavi sono salvate nell'app e non vengono più mostrate.

Senza IA funziona tutto tranne: leggere ricette da testo/foto, la proposta del piano dell'IA, le immagini con IA, tradurre
l'app o una ricetta, le frasi vocali per le lingue tradotte dall'IA e la comprensione delle righe della lista della spesa in
altre lingue.

### Scheda della dashboard e assistente vocale
**Caricare la scheda (solo app, una volta):** l'integrazione porta la scheda da sé; con l'app, salva
[`fooodie-loader.js`](https://raw.githubusercontent.com/bannanenbaer/fooodie/main/fooodie/fooodie-loader.js) come `/config/www/fooodie-loader.js` (se `/config/www` non esiste ancora, creala e riavvia Home Assistant una volta) e aggiungi `/local/fooodie-loader.js` in **Impostazioni →
Plance → ⋮ → Risorse** come *modulo JavaScript*. Il caricatore apre una sessione Ingress per l'utente connesso e carica la
scheda dall'app installata: corrisponde sempre alla versione dell'app e non ha mai bisogno di aggiornamenti. Richiede che la voce di Fooodie nella barra laterale sia visibile per l'utente (non «Solo amministratori»).

La scheda della dashboard (`type: custom:fooodie-card`) parla con Fooodie tramite l'Ingress di Home Assistant dell'app,
come l'utente di Home Assistant connesso – senza chiave del dispositivo, nient'altro da configurare (la scheda trova da sola
il pannello dell'app Fooodie; per gli utenti che non sono amministratori non deve essere nascosto con «Solo
amministratori»). L'assistente vocale, e le schede dove l'Ingress non è disponibile, usano due comandi REST.
Aggiungili a `configuration.yaml` (o a un pacchetto) e riavvia Home Assistant una volta. Il nome host è indicato in
**Impostazioni → App → Fooodie** («Nome host», ad es. `a1b2c3d4-fooodie`):

```yaml
rest_command:
  fooodie_get:
    url: "http://a1b2c3d4-fooodie:8098/api/{{ path }}"
    method: get
    #headers:                                 # solo per schede senza Ingress – vedi sotto
    #  X-Api-Key: !secret fooodie_read_key
    timeout: 20
  fooodie_post:
    url: "http://a1b2c3d4-fooodie:8098/api/{{ path }}"
    method: post
    content_type: "application/json; charset=utf-8"
    payload: "{{ (data | default({})) | to_json }}"
    timeout: 60
```

Le righe `headers` commentate (togli il `#`) servono solo per le schede che non possono usare l'Ingress (opzione della scheda `ingress: false`, o una scheda già caricata che non può rinnovare la sua sessione Ingress): crea in ⚙ Impostazioni → Chiavi API una chiave con il permesso **«Sola
lettura»** e mettila in `secrets.yaml` come `fooodie_read_key`, poi ricarica i comandi REST (Strumenti per sviluppatori → YAML) o riavvia Home Assistant. Queste schede mostrano allora il piano e le ricette;
votare e pianificare passano dalla barra laterale o da una scheda che usa l'Ingress. Una scheda con l'opzione `direct`
parla da sola con la porta diretta dell'app e lì riceve solo ciò che riceve la rete di casa. Non mostra più il piano: togli `direct` (o il vecchio `direkt`) – la scheda usa allora l'Ingress, o con `ingress: false` i comandi REST con la chiave sopra. Le righe `X-Fooodie-Key`
delle configurazioni più vecchie portavano chiavi del dispositivo e si possono togliere.

Fino alla versione 0.7.0 queste variabili si chiamavano `pfad` e `daten`. La scheda e l'assistente vocale inviano entrambi
i nomi, quindi una configurazione più vecchia continua a funzionare – ma passa a `path` e `data` quando la modifichi.

Poi attiva **Impostazioni → Lingua → Assistente vocale**. Fooodie crea da solo l'automazione «Fooodie – voice assistant»
(frasi in tutte le sue lingue); disattivarlo la rimuove di nuovo.

**Le tue automazioni** (riempire la lista della spesa, scansionare un codice a barre) richiedono una chiave API dalla
0.9.2: l'indirizzo di HA da solo non prova nulla, altre app della rete dell'host lo condividono. Crea in ⚙ Impostazioni
→ Chiavi API una chiave con il permesso **«Solo spesa»** (può riempire la lista della spesa e scansionare codici a
barre, senza cambiare altro), mettila in `secrets.yaml` come `fooodie_api_key` e dai alle tue automazioni un comando
REST proprio (non `fooodie_post`, che le schede e l'assistente vocale usano senza chiave):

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

La chiave va solo nell'intestazione `X-Api-Key`, mai nell'indirizzo (`?key=…`) né in `data`.

> **Chi può usare una chiave del genere:** ogni utente di Home Assistant può chiamare un `rest_command` con qualsiasi
> percorso e dati, anche chi in Fooodie può solo guardare o non è elencato. Una chiave al suo interno dà a tutti i suoi
> diritti. Quindi non mettere mai una chiave **«Completo»** in un `rest_command`. Con **«Solo spesa»** possono riempire
> la lista e scansionare codici a barre, e le risposte mostrano loro i piatti previsti con i loro giorni, quali dei loro
> ingredienti sono in casa e i nomi delle persone in Fooodie. Per permettere meno, scrivi l'indirizzo per intero
> (`…/api/shopping/fill`) invece di `{{ path }}`: così non vedono più i nomi, ma ancora i piatti e quegli ingredienti.
> Per scansionare codici a barre serve allora un comando REST a parte con `…/api/shopping/barcode`. Una chiave **«Sola
> lettura»** in `fooodie_get` mostra loro il piano, le ricette e la dispensa della famiglia, anche con «Solo le persone
> indicate» attivo: non metterla se usi questa impostazione.

### Chiavi del dispositivo (eliminate)
Fino alla 0.9.2.8 le schede della dashboard confermavano il proprio dispositivo e ricevevano una chiave del dispositivo
(«Dispositivo: iPad (App)» in ⚙ Impostazioni → Chiavi API). Dalla 0.9.2.10 le schede parlano con Fooodie tramite
l'Ingress, come l'utente di Home Assistant connesso, quindi le chiavi del dispositivo non servono più: non ne vengono
emesse di nuove, l'app elimina all'avvio tutte quelle esistenti e la scheda cancella la chiave salvata nel browser. Le
schede che non possono usare l'Ingress hanno invece bisogno di una chiave API nel `rest_command` (vedi sopra). Elimina
chiavi di tipo «Solo spesa», «Completa» o «Sola lettura» solo se sai che nessuna automazione né scheda le usa più.

## Installazione con HACS (integrazione)
Per **Home Assistant Container o Core** (lì non ci sono app) – o se preferisci un'integrazione – Fooodie è disponibile anche
come integrazione personalizzata tramite [HACS](https://hacs.xyz). Leggi prima [App o integrazione?](#app-o-integrazione).

[![Apri il repository di Fooodie in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=bannanenbaer&repository=fooodie-integration&category=integration)

1. Installa HACS se non l'hai ancora fatto ([istruzioni](https://hacs.xyz/docs/use/)).
2. Clicca il pulsante qui sopra (apre Fooodie direttamente nell'HACS del tuo Home Assistant e lo aggiunge come repository
   personalizzato) – oppure in HACS: **⋮ → Repository personalizzati**, aggiungi `https://github.com/bannanenbaer/fooodie-integration`
   con il tipo **Integrazione**. HACS installa il `fooodie.zip` dell'ultima versione pubblicata del suo repository
   [`fooodie-integration`](https://github.com/bannanenbaer/fooodie-integration), dove viene pubblicata automaticamente con
   ogni versione di Fooodie.
3. Scarica **Fooodie** in HACS e **riavvia Home Assistant**.
4. **Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Fooodie** e conferma.
   [![Aggiungi l'integrazione Fooodie](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=fooodie)
5. Apri **Fooodie** nella barra laterale. Un amministratore di Home Assistant riceve la stessa configurazione guidata dell'app.
6. La scheda della dashboard è subito disponibile: aggiungi una scheda di tipo **Fooodie** (`type: custom:fooodie-card`) –
   non servono né risorse né `rest_command`.

**L'avevi installata da `bannanenbaer/fooodie`?** In HACS rimuovi quel repository personalizzato (i tuoi dati in
`/config/fooodie` restano), aggiungi `https://github.com/bannanenbaer/fooodie-integration` e scarica di nuovo Fooodie.
L'integrazione ha un repository proprio perché il marketplace di Home Assistant non accetta repository che contengono
anche un'app.

I dati si trovano in `/config/fooodie` (database, immagini, impostazioni, lingue) e fanno parte di ogni backup di Home
Assistant. Script e automazioni raggiungono l'API su `/api/fooodie/…` con un [token di accesso a lunga
durata](https://www.home-assistant.io/docs/authentication/#your-account-profile) della persona per cui agiscono (gli stessi
percorsi di `/api/…` dell'app).

**Prestazioni:** l'integrazione gira *dentro* il processo di Home Assistant. Non blocca mai il ciclo degli eventi di Home
Assistant – ogni attività di database, immagini, PDF e rete gira nell'executor o in un proprio piccolo pool di worker
(3 thread), le attività in background girano con timer, i caricamenti grandi sono limitati (64 MB) e le immagini vengono
trasmesse dal disco. L'avvio resta breve: le migrazioni del database girano in background dopo la configurazione. Misurato
con i test (vedi la pull request che ha aggiunto l'integrazione): configurazione ≈ 0,2 s, risposte tipiche dell'API
5–15 ms. Tuttavia, le richieste all'IA, le importazioni e le traduzioni usano CPU e memoria della macchina su cui gira Home
Assistant – se Home Assistant ti sembra lento, o vedi nel registro «Detected blocking call» o altri errori di
`custom_components.fooodie`, [apri una segnalazione](https://github.com/bannanenbaer/fooodie/issues) con le righe del
registro (Impostazioni → Sistema → Registri) e la tua versione di Home Assistant.

## Acquistare nei negozi (Germania)
In Germania, Fooodie può mettere le righe della tua lista della spesa nel **carrello** di un negozio online. Appena un negozio
è attivato e pronto, la finestra **«Lista della spesa»** mostra in alto (passaggio 1) il pulsante **«🛒 Nel carrello di:
Picnic»**. Invia le righe aperte che si trovano ora nella lista della spesa di Home Assistant. Poi Fooodie mostra per ogni
riga: ✓ nel carrello (per una lista di cose da fare o uno script: consegnata), ✗ il negozio non ha trovato nulla, ? nessuna
risposta in tempo – forse nel carrello, controlla, … non inviata questa volta (i 2 minuti dell'invio erano finiti). Con più di 100 righe, il resto viene contato sotto il risultato. In entrambi i casi premi «Invia il resto». Le righe con ✗ vengono ritentate per prime. Se un intero blocco non è stato trovato, chiudi il risultato, modifica quelle righe nella lista della spesa di Home Assistant – riformulale, oppure spuntale per ora e aggiungile di nuovo quando il resto è stato inviato (una riga spuntata non è più aperta) – e riapri «Lista della spesa». Le righe con un peso, un volume o più pezzi («3 uova») vanno una volta nel carrello e hanno **«controlla la quantità»** (non su una lista di cose da fare): il negozio sceglie il prodotto e la confezione. Si contano solo le confezioni («2 lattine di pomodori», «pancarré 3x»). **Controlla sempre il carrello nell'app del negozio prima di ordinare.**

Fooodie ricorda cosa ha inviato e non invia nulla due volte: il pulsante mostra quante righe sono già state inviate, le righe
non trovate vengono ritentate alla pressione successiva e le righe «?» contano come inviate. «Invia tutto di nuovo» chiede prima conferma e poi ricomincia da capo (con più di 100 righe, poi «Invia il resto» come al solito). Le righe sono riconosciute dal testo: una riga spuntata e aggiunta di nuovo prima della pressione successiva conta come già inviata – per essa usa «Invia tutto di nuovo».

- **Solo il carrello.** Fooodie non ordina, non paga e non prenota mai una fascia di consegna. Chiama solo azioni di Home
  Assistant: l'azione carrello dell'integrazione del negozio, `todo.add_item` su una lista scelta o uno script scelto da un admin.
- **Chi può inviare:** le persone che possono pianificare. Non le chiavi API delle automazioni, le persone in sola lettura,
  l'assistente vocale né le chiamate anonime.
- **Configurare** (admin): ⚙ Impostazioni → Spesa → «Mettere la lista della spesa nel carrello di». Si possono attivare più
  negozi; ognuno ha il suo pulsante. Per una lista di cose da fare o uno script personale, sceglilo anche sotto (una lista diversa dalla lista della spesa stessa): «Lista di
  cose da fare per «Acquistare nei negozi» (ad es. Bring!)» oppure «Script personale per «Acquistare nei negozi» (riceve
  l'elenco degli articoli)». Offerto solo se il paese di Home Assistant è la Germania.

| Negozio | Come | Stato |
|---|---|---|
| Picnic | integrazione ufficiale di Home Assistant [Picnic](https://www.home-assistant.io/integrations/picnic/) | disponibile: finché non è installata, le impostazioni mostrano il link «Picnic – installa ↗» alla configurazione di Home Assistant |
| Knuspr, REWE, Flink | – | in grigio: ancora nessuna integrazione ufficiale con azione carrello; offerti da soli appena è installata un'integrazione con quel nome e un'azione carrello |
| Una lista di cose da fare (ad es. Bring!) | `todo.add_item` | disponibile: le righe vanno nella lista così come sono |
| Collegamento proprio | uno script di Home Assistant | disponibile: vedi sotto |

**Picnic in tre passi:** 1. Nelle impostazioni tocca «Picnic – installa ↗» (oppure Home Assistant → Impostazioni →
Dispositivi e servizi → Aggiungi integrazione → Picnic) e accedi **in Home Assistant**: Fooodie non vede mai i tuoi dati di
accesso a Picnic. 2. In Fooodie attiva Picnic in ⚙ Impostazioni → Spesa. 3. Quando la lista della spesa è piena, riapri
«Lista della spesa»: il pulsante in alto mette nel carrello Picnic le righe che vi si trovano ora. Controlla il carrello
nell'app Picnic e ordina lì.

**Collegamento proprio (script):** un admin sceglie lo script; Fooodie chiama esattamente quello script salvato (mai uno
indicato dal browser) e gli passa le righe in `items`, ognuna con `text` (la riga), `what` (cosa cercare), `amount` (quanti)
e `check` (quantità da controllare). Lo script decide cosa chiamare e dovrebbe finire in circa 30 secondi; se fallisce, tutte
le sue righe mostrano ✗ e vengono inviate di nuovo alla pressione successiva: ciò che lo script aveva già aggiunto può finire due volte nel carrello. Un esempio con un'azione segnaposto:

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

Fooodie non salva chiavi API né dati di accesso dei negozi. In futuro potrebbe aggiungersi un negozio con una chiave API
cliente **ufficiale**: solo una chiave ufficiale, con soli permessi sul carrello, inserita da un admin, salvata come gli altri
segreti di Fooodie e mai inviata al browser. Finché nessun negozio lo offre, questo campo non esiste.

> **Nota bene:** le integrazioni dei negozi sono di terze parti; Fooodie non garantisce che funzionino né che continuino a
> funzionare. Le integrazioni non ufficiali (ad es. integrazioni personalizzate da HACS) usano interfacce che il negozio non ha
> pubblicato e possono violare le sue condizioni d'uso: usale a tuo rischio. **Privacy:** le righe della tua lista della spesa
> passano dall'integrazione al negozio – o, con una lista di cose da fare come Bring!, a quel servizio. Picnic, Knuspr, REWE,
> Flink e Bring! sono marchi dei rispettivi titolari; Fooodie non è affiliato a loro né da loro approvato.

## Passaggio da Mealie
Impostazioni (⚙ nella barra laterale) → **Importazione** → **Passa da Mealie** (proposto anche nella configurazione) →
«Copia le ricette da Mealie». Se l'integrazione Mealie è configurata in Home Assistant, è tutto. Altrimenti inserisci
l'indirizzo di Mealie e un token API (Mealie → profilo → token API); il token viene usato una volta e non viene salvato. Le
ricette arrivano con ingredienti, passi, porzioni, tempo, immagine e link alla fonte; ripetere salta ciò che c'è già. Mealie
stesso non viene modificato.

## Opzioni (selezione)
| Opzione | Significato |
|---|---|
| `language` | `auto` (lingua dell'utente HA, altrimenti inglese), `en`, `de`, `es`, `fr`, `nl`, `it` – o qualsiasi lingua tradotta dall'IA |
| `voters`, `admins`, `read_only` | chi può pianificare/votare, chi è amministratore, chi può solo guardare (nomi visualizzati in HA) |
| `shopping_list` | entità di cose da fare che l'app riempie (predefinita `todo.shopping_list`, vuoto = disattivato) |
| `print_script` | script opzionale che stampa la lista della spesa |
| `notify` | telefoni per i promemoria: `Nome=mobile_app_xyz`, uno per riga |
| `home_network_write` | modifiche dalla rete di casa senza HA solo con una chiave API (predefinito) |
| `voice_assistant` | `on` crea l'automazione di Home Assistant per Assist, `off` la rimuove |
| `ai_providers` | fornitori di IA nell'ordine in cui vengono interpellati (configurati in ⚙ Impostazioni → IA) |

Le impostazioni si cambiano nell'app (⚙ Impostazioni); i nomi qui sopra sono le chiavi del suo file di impostazioni e
dell'API. Impostazioni, database e file della versione 0.7.0 (che usava nomi tedeschi) vengono trasferiti automaticamente al
primo avvio della 0.8.0; una copia del vecchio database resta come `/data/fooodie.db.before-0.8.0`.

## Note sulla sicurezza
- Solo gli **amministratori di Home Assistant** possono aprire e modificare le impostazioni di Fooodie (verificato con Home
  Assistant per l'utente connesso). Se Home Assistant non può dirlo, vale l'elenco `admins` dell'app.
- Le azioni di amministrazione (fissare un giorno, svuotare un giorno, approvare per tutti, eliminare) richiedono una persona
  verificata: la barra laterale (Ingress) o una chiave API.
- Le schede della dashboard non inviano né un accesso né una chiave propria: tramite l'Ingress il Supervisor dice a
  Fooodie quale utente di Home Assistant è connesso, come nella barra laterale. Senza Ingress leggono con la chiave API
  del loro `rest_command`.
- L'assistente vocale risponde solo a richieste provenienti da un'esecuzione reale della propria automazione (Fooodie
  verifica l'esecuzione in Home Assistant) e usa i diritti della persona che ha parlato; i satelliti vocali contano come la
  famiglia e non votano mai.
- Home Assistant registra le chiamate di servizio (`call_service`) nel suo database. I token di accesso e le chiavi non
  vi compaiono mai (le schede non ne inviano; la chiave API di un `rest_command` resta in `secrets.yaml`), ma i dati
  delle chiamate sì. Per tenerli fuori dal database e dai backup, aggiungi questa esclusione Recorder:

  ```yaml
  recorder:
    exclude:
      event_types:
        - call_service
  ```
- Il browser di importazione delle ricette non può raggiungere indirizzi della rete locale e non riceve credenziali.
- La barra laterale usa Home Assistant Ingress; l'utente HA connesso viene preso dal Supervisor.
- La porta diretta è disattivata per impostazione predefinita. Se la attivi, scrivere richiede una chiave API (creata nelle
  impostazioni dell'app).
- Leggere i dati della famiglia dalla porta diretta richiede una chiave API.
- Riempire la lista della spesa e scansionare codici a barre richiedono una chiave API o una persona nota (barra
  laterale, scheda tramite Ingress), anche da Home Assistant stesso.
- Troppe chiavi sconosciute da un indirizzo ricevono 429 per dieci minuti. Le chiavi del dispositivo delle versioni
  precedenti vengono rimosse all'avvio dell'app.
- Le chiavi API sono salvate solo come hash con un pepe comune all'app (`key_pepper` in `/data`;
  nell'integrazione nella cartella `fooodie` della directory di configurazione di Home Assistant, di solito
  `/config/fooodie`). Ogni richiesta è verificata con un HMAC-SHA256 della chiave e del pepe; inoltre ogni chiave ha un hash
  Argon2id (64 MiB, sale casuale per chiave), o PBKDF2-SHA256 con 600 000 iterazioni dove il sistema non offre Argon2id.
  Gli hash PBKDF2 delle versioni precedenti (200 000 iterazioni) restano validi e vengono sostituiti appena un utilizzo lo
  consente. Eccezione: un file del pepe danneggiato (meno di 32 byte) viene sostituito e conservato come
  `key_pepper.short`; le chiavi create con esso vanno ricreate. Se l'app segnala che il pepe non è stato salvato, ripara
  prima quella memoria e riavvia, poi ricrea le chiavi. Dalla 0.8.0 le chiavi API create con la 0.7.0 non sono valide e
  vanno ricreate.
- Allergie e preferenze sono cifrate con AES-256-GCM, leggibile da ogni sistema, e legate alla persona; la chiave resta
  nella `/data` dell'app (nell'integrazione nella cartella `fooodie` della directory di configurazione di Home Assistant).
  Le versioni di prova di 0.9.2.9 le salvavano con AES-256-GCM-SIV; queste voci vengono convertite alla prima lettura delle
  preferenze su un sistema con GCM-SIV (OpenSSL 3.2 o successivo) – un sistema senza non può leggerle:
  i piani non ne tengono conto (il log lo segnala) e vanno inserite di nuovo.
  Se l'archiviazione della chiave non è ancora pronta, la conversione attende e viene ritentata (il log lo segnala);
  prima di spostare questi dati su un sistema senza GCM-SIV, riavvia l'app (l'integrazione: Home Assistant) dopo l'ultimo ripristino dei dati e apri una
  volta le allergie: il log deve allora riportare «GCM-SIV preferences entries converted to AES-256-GCM: N, not readable: 0» (qualsiasi N,
  anche 0) e nessuna riga «wait».
  Se il database viene ripristinato senza la sua chiave (`preferences.key2`), non viene salvato nulla di nuovo finché la
  chiave corrispondente non è ripristinata o quelle voci non sono rimosse nella barra laterale, dove compaiono come «non leggibile» (il log lo segnala): una nuova chiave
  renderebbe illeggibile uno dei due gruppi.
- L'app gira con un proprio profilo AppArmor ([`fooodie/apparmor.txt`](fooodie/apparmor.txt)), che consente solo ciò che
  le serve; per questo Home Assistant le dà 8 invece di 7.

## Sviluppo
Mantenuto attivamente – i bug vengono corretti, le nuove funzioni seguono i riscontri. Le idee sono benvenute nelle [Discussions](https://github.com/bannanenbaer/fooodie/discussions/categories/ideas).

Server HTTP della libreria standard di Python ([`server.py`](fooodie/server.py)), SQLite ([`db.py`](fooodie/db.py)), un
unico componente web ([`card.js`](fooodie/card.js)) per barra laterale e dashboard.
```bash
cd fooodie
python -m unittest discover -s tests -t .
```
I test girano in modalità tedesca (`FOOODIE_LANGUAGE=de`) e controllano i testi tedeschi.

### Integrazione
L'integrazione di Home Assistant ([`custom_components/fooodie`](custom_components/fooodie)) è un sottile adattatore attorno
allo stesso nucleo: [`api.py`](fooodie/api.py) risponde all'API per entrambe, [`runtime.py`](fooodie/runtime.py) decide
dove vanno le impostazioni e il lavoro in background. [`tools/integration_build.py`](tools/integration_build.py) inserisce
il nucleo nell'integrazione (generato, non in git) e crea il pacchetto della versione per HACS; i suoi test usano
pytest-homeassistant (Python 3.14):
```bash
pip install --require-hashes --no-deps -r tools/requirements-integration.txt
python tools/integration_build.py
python -m pytest --cov --cov-config=tests/coverage.ini
```
App e integrazione hanno sempre la stessa versione (`config.yaml` e `manifest.json`, verificato da
`integration_build.py --check`).

Il marketplace di Home Assistant non accetta un repository che contiene anche un'app, quindi l'integrazione viene pubblicata
nel suo repository [`bannanenbaer/fooodie-integration`](https://github.com/bannanenbaer/fooodie-integration). Viene generato
e non si modifica mai lì: dopo ogni release firmata, [`integration-publish.yml`](.github/workflows/integration-publish.yml)
vi copia l'output di `python tools/integration_build.py --repo DIR` (l'integrazione costruita,
[`integration-repo/`](integration-repo) con README, `hacs.json` e controlli, la licenza), crea lo stesso tag di versione e
allega il `fooodie.zip` firmato. Le modifiche all'integrazione vanno quindi sempre in questo repository.

### Traduzioni
Il codice contiene i testi inglesi; il tedesco si trova in [`de.json`](fooodie/de.json) (server) e `FOOODIE_DE` (scheda).
Codice, commenti e nomi dei dati sono in inglese; il tedesco resta solo dove si tratta di dati – il vocabolario tedesco
delle ricette (catalogo degli ingredienti, schemi di classificazione, frasi vocali). [`migrate.py`](fooodie/migrate.py)
trasferisce i dati scritti dalla 0.7.0 (nomi tedeschi di tabelle, colonne, impostazioni e file) ai nomi attuali.

Le lingue integrate si trovano in `fooodie/languages/<code>.json`. Quando aggiungi o modifichi un testo inglese, mantienile
complete:
```bash
python tools/languages.py check                  # missing, extra and suspicious texts (exit code 1 on errors)
python tools/languages.py backfill --ai claude   # translate missing texts with an AI (key from ANTHROPIC_API_KEY;
                                                 # also openai, gemini, ollama), check and add them
python tools/languages.py pending                # or: export missing texts to tools/pending/ to translate by hand,
python tools/languages.py apply                  #     then check and add them
python tools/languages.py new pt --ai claude     # add a new built-in language
```
Ogni traduzione viene verificata: segnaposto ed emoji conservati, niente più in inglese, la scrittura giusta, la forma
informale, gli a capo, la lunghezza. La stessa verifica gira nell'app dopo una traduzione con IA (Impostazioni → Lingua →
Modifica traduzione) e su GitHub a ogni push ([`.github/workflows/check.yml`](.github/workflows/check.yml)).

Questo README e il registro delle modifiche sono disponibili in tutte le lingue integrate: `README.<code>.md` e
`fooodie/changelog/<code>.md` (inglese: `README.md` e `fooodie/CHANGELOG.md`, che mostra Home Assistant). Un test verifica
che ogni lingua abbia le stesse versioni nel registro.

### Lingue della lista della spesa
La lista della spesa capisce ingredienti, unità e plurali in tedesco, inglese, spagnolo, francese, olandese e italiano
([`ingredients.py`](fooodie/ingredients.py), [`ingredients_en.py`](fooodie/ingredients_en.py),
[`ingredients_world.py`](fooodie/ingredients_world.py)) e scrive unità, confezioni e reparti in quella lingua. L'IA
riscrive una volta le righe in altre lingue nella lingua della lista. La somma funziona meglio con le unità metriche.

### Demo online
[`.github/workflows/pages.yml`](.github/workflows/pages.yml) pubblica una demo su GitHub Pages a ogni push su `main`. Esegue
[`panel.html`](fooodie/panel.html) e [`card.js`](fooodie/card.js) senza modifiche con uno strato simulato
([`demo/mock.js`](demo/mock.js)) che risponde all'API nel browser – niente Home Assistant, niente rete, non viene salvato
nulla. La famiglia e le ricette inventate sono in [`demo/recipes.json`](demo/recipes.json); le immagini le disegna
[`tools/demo.py`](tools/demo.py), che esegue anche una volta la vera app su un database temporaneo per calcolare i dettagli
delle ricette, i filtri, la dispensa e la lista della spesa. Costruirla e guardarla in locale:
```bash
python tools/demo.py build _site
python -m http.server -d _site 8000     # then open http://localhost:8000 (?lang=de for German)
```

### Immagini già pronte
[`.github/workflows/images.yml`](.github/workflows/images.yml) costruisce l'immagine per amd64 e aarch64 a ogni push su
`main` che tocca `fooodie/` e la pubblica come `ghcr.io/bannanenbaer/{arch}-fooodie:<version>` (le pull request la
costruiscono soltanto). [`config.yaml`](fooodie/config.yaml) indica a Home Assistant di usarla (`image:`), quindi installare
e aggiornare è un download invece di una build sul dispositivo. Una versione pubblicata non viene mai sovrascritta: per una
nuova immagine aumenta `version` in [`config.yaml`](fooodie/config.yaml) e unisci quella modifica solo quando il codice è
finito. Subito dopo un'unione del genere, l'aggiornamento può fallire per i pochi minuti che dura la build. Per provare una
copia locale in `/addons`, togli lì la riga `image:`, così Home Assistant costruisce dal Dockerfile. Le immagini sono
firmate con Cosign (senza chiave, GitHub OIDC). La valutazione di sicurezza di Home Assistant oggi non ne tiene conto.

## Licenza
Copyright (c) 2026 bannanenbaer (https://github.com/bannanenbaer/fooodie)

A partire dalla versione successiva alla 0.8.0, Fooodie è software libero sotto la
[GNU Affero General Public License v3.0 o successiva](LICENSE) (AGPL-3.0-or-later). Chi distribuisce Fooodie o una versione
modificata, oppure offre una versione modificata come servizio in rete, deve rendere disponibile il codice sorgente completo
sotto la stessa licenza.

Le versioni fino alla 0.8.0 compresa (e le loro immagini pubblicate) restano sotto la PolyForm Noncommercial License 1.0.0.

<sub>Questa traduzione ha scopo informativo; fanno fede il [README](README.md) in inglese e il testo della [licenza](LICENSE).</sub>
