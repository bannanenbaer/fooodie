# Registro delle modifiche

[English](../CHANGELOG.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · **Italiano** · [Nederlands](nl.md)

## Unreleased

### Prima di aggiornare
- **In Fooodie non è stata aggiunta nessuna persona, ma ci sono già ricette o altri dati? Allora dopo l'aggiornamento resta bloccato** – per tutti, anche sulle schede della dashboard e per l'assistente vocale – finché un amministratore di Home Assistant non ha aggiunto le persone: apri «Fooodie» nella barra laterale e premi «Aggiungi le persone». **Non si perde nulla:** ricette, piano e allergie ci sono ancora.
- **Spunta tutti quelli che pianificano e votano.** Così si attiva «Solo le persone indicate», a meno che tu non l'abbia già impostato: tutti gli altri vedono «Nessun accesso». Se non lo vuoi, disattivalo nello stesso passaggio. Chi può solo guardare si aggiunge in Impostazioni → Persone.
- Se ci sono già persone aggiunte o Fooodie è appena installato, per te non cambia nulla.

### Impostazioni
- **Un file delle impostazioni danneggiato non viene più sostituito da uno vuoto.** Fooodie continua con l'ultimo stato valido e un amministratore può ripristinarlo nelle impostazioni. Se manca anche la copia, Fooodie resta bloccato finché un amministratore non configura di nuovo le impostazioni.

### Integrazione di Home Assistant
- **Quando Fooodie si avvia, si chiude o non è riuscito ad avviarsi, lo dice nella tua lingua** e non più in inglese.

### Piano dei pasti
- **Antipasti, contorni e dolci appartengono al loro giorno.** Si possono togliere in qualsiasi giorno, anche con gli avanzi o mangiando fuori, e seguono il giorno quando viene spostato o scambiato – con tutto ciò che è annotato per la spesa.
- **«Togli dal piano» toglie davvero tutto da un giorno** e prima lo elenca nella domanda.
- **La finestra di voto non si apre più da sola.** Un piccolo «Vota (3)» in alto a destra mostra quanti piatti aspettano il tuo voto; un tocco li apre, e anche la notifica. I piatti rifiutati non contano più. Se sei già a favore di un piatto di un giorno, quel giorno ti chiede di nuovo solo per i piatti proposti dopo. La finestra avvisa anche se un piatto non è adatto a tutti per un'allergia, se al momento le allergie non si possono controllare o se gli ingredienti non sono stati letti del tutto.
- **Un voto vale solo per il piatto che vedi.** Se l'ultima proposta veniva ritirata e ne veniva fatta un'altra, una pagina ancora aperta poteva votare per il nuovo piatto. Lo stesso vale per allergie e cibi non graditi, confezioni nella dispensa, note alle ricette, filtri, attività e chiavi di accesso: una pagina ancora aperta non può più eliminare o modificare per errore una voce più recente. Per questo il primo avvio dopo l'aggiornamento ricrea gli elenchi interessati nel database; una copia fatta prima resta per 30 giorni come `fooodie.db.before-rebuild` accanto al database.

### Spesa
- **Il mais surgelato ha una voce propria nella lista della spesa** e non diventa più mais in scatola. Se ne hai nella dispensa, toglilo dal mais e aggiungilo di nuovo: finora era salvato come mais.
- **I prodotti surgelati sono indicati come tali nella lista della spesa:** «Spinaci surgelati» non diventa più «Spinaci» e sta tra i surgelati. Anche nel negozio ora si cerca il prodotto surgelato.
- **Più righe con una scelta mantengono il loro nome:** una riga che inizia con due possibilità, per esempio fresco o surgelato, non compare più nella lista della spesa senza il nome del prodotto.
- **I fagiolini hanno una voce propria nella lista della spesa**, tra le verdure, anche quelli di ricette in tedesco, inglese o francese. Nelle ricette in tedesco lo stesso vale per ogni tipo di bacche. Ciò che nella dispensa, nella scorta minima o in «sempre in casa» ha il nome generico di fagioli o bacche («beans», «haricots», «Bohnen», «Beeren») non vale più per loro: inseriscilo lì di nuovo.
- **Più righe degli ingredienti vengono lette come sono intese:** la grandezza di una scatola non fa più parte del nome, «tonno sott'olio» è tonno e «sale + pepe» sono due voci.
- **I prodotti surgelati e la frutta e verdura in scatola contano come presenti in casa per 60 giorni dopo la spesa**, anche se quelli freschi contano solo fino a domenica.
- **La dispensa mostra ora i prodotti surgelati tra i surgelati**, per esempio «Spinaci surgelati». Se ci sono spinaci freschi e surgelati, restano entrambi con la verdura. Se chiedi a voce di un ingrediente, Fooodie ora risponde proprio su quello, se c'è, e non su un altro prodotto che ha la stessa parola nel nome.

## 0.9.3.7 – ora gli indirizzi di origine delle ricette vengono controllati

- **L'origine di una ricetta diventa un link solo se è un indirizzo web** (http:// o https://). Tutto il resto viene mantenuto e mostrato come testo.

## 0.9.3.6 – la modalità cucina resta aperta quando cade il Wi-Fi

### Modalità cucina
- **Corretto: la modalità cucina si chiudeva quando la connessione mancava per un momento.** Ora ricetta e passaggio restano sullo schermo, puoi continuare a sfogliare e i timer in corso proseguono.
- **Dopo aver ricaricato la pagina** riprende con la stessa ricetta, lo stesso passaggio e gli stessi timer, nello stesso browser e fino a 90 minuti dopo l'ultimo tocco. Si perde solo una nota non ancora salvata.
- **Un timer in corso termina solo con un secondo tocco.** Se sta suonando ne basta uno; un timer ripetuto mantiene i suoi prossimi orari.
- **Le note scritte e non ancora salvate** restano quando cambi passaggio.
- **Per i tablet a parete:** l'evento del browser `fooodie-cooking` comunica a uno script quando la modalità cucina si apre e si chiude (vedi la documentazione).

### Allergie
- **Vengono riconosciuti più piatti e alimenti,** e il piano mostra «non adatto a tutti» in cima al giorno, anche per antipasti, contorni e dessert.
- **⚠ Fooodie può comunque non riconoscere un allergene: leggi sempre tu stesso la confezione. Non ci assumiamo alcuna responsabilità.**

### Spesa
- **Ordinare la lista non cambia più nessuna quantità.** Singolare e plurale vengono sommati, e una voce con due unità le mantiene entrambe.

### Ricette, immagini e piano
- **Le immagini dei passaggi seguono il loro passaggio** quando aggiungi, togli o sposti passaggi. Se la condivisione di rete non è raggiungibile, Fooodie lo dice e non cambia nulla.
- **Messaggi più chiari** quando a una pagina di ricette mancano ingredienti o passaggi, o quando un'immagine non può essere salvata.
- **Ciò che l'ultima visita ha lasciato sullo schermo** viene confrontato con il piano attuale prima di cambiare qualcosa.
- **La vista TV** si carica anche senza un giro di pianificazione, e il calendario mostra sette giorni in modo uniforme.

## 0.9.3.5 – l'app si avvia di nuovo dopo l'aggiornamento

- **Corretto: dopo l'aggiornamento a 0.9.3.4 l'app non si avviava** già con qualche decina di ricette e si riavviava di continuo. La protezione dell'app (AppArmor) negava al database un file temporaneo che gli serve per ricostruire le ricette.
- **Nessun dato è andato perso.** La ricostruzione fallita è stata annullata completamente ogni volta. Se ti riguarda, aggiorna semplicemente a 0.9.3.5: ricette, immagini, piano, voti e stelle ci sono ancora. Se dopo l'aggiornamento l'app non si avvia da sola, premi «Avvia». Non disinstallare l'app.
- **D'ora in poi verificato prima di ogni versione:** l'aggiornamento con un database pieno e la protezione reale.
- Tutte le novità dalla 0.9.3.3 sono elencate sotto 0.9.3.4.

## 0.9.3.4 – una lista della spesa che rispetta le tue modifiche, più avvisi sulle allergie, impostazioni più ordinate

### Prima dell'aggiornamento
- **⚠ Fai prima un backup dell'app.** L'aggiornamento ristruttura il database, e solo con questo backup puoi tornare alla 0.9.3.3.
- **⚠ È necessario AppArmor 3.0 o più recente.** Home Assistant OS lo include; su un tuo Linux lo hanno Debian dalla 12 e Ubuntu dalla 22.04, e su sistemi più vecchi l'app potrebbe non avviarsi.

### Le cose più importanti
- **La lista della spesa tratta le tue modifiche con più cura:** ciò che spunti o rinomini di regola si conserva, anche mentre viene scritta.
- **Molti più avvisi sulle allergie.** Fooodie può comunque non accorgersi di qualcosa: leggi sempre tu stesso la confezione.
- **I voti non vanno più persi senza che si noti.**
- **Le impostazioni sono in ordine.**
- **Le immagini IA mostrano ciò che c'è davvero nel piatto.**

### Spesa
- **Spuntato vuol dire in casa:** Fooodie ricorda per 60 giorni ciò che si conserva a lungo e fino a domenica i prodotti freschi, e li lascia fuori dalla lista successiva finché un piatto non li ha consumati. Un tocco sul promemoria della spesa apre «Ancora da comprare» con «Ce l'ho ancora» per ogni ingrediente.
- **Le tue modifiche restano:** ciò che spunti o rinomini mentre la lista viene scritta di regola non compare una seconda volta, e le tue aggiunte alle voci di Fooodie, come «Zenzero (bio)», restano. Se la scrittura non riesce, sulla lista non c'è mai meno di prima.
- **«Finito»:** ciò che tocchi sotto l'anteprima ora va davvero sulla lista.
- **Nuovo, spento di default – «Prodotti freschi poco prima»:** carne, pesce, pane, insalata e simili vanno sulla lista solo 1–4 giorni (a scelta) prima di cucinare o preparare.
- **Nuovo, spento di default – «Giornata completa in casa»:** un pulsante dice che per un giorno c'è tutto.
- **Più precisa:** ogni piatto e ogni portata si sceglie da sé, e ciò che si prepara nella ricetta stessa, come «400 ml Marinade», resta fuori dalla lista se la ricetta, in tedesco o in inglese, ha una parte apposita («Für die Marinade»). «2 pane» diventa «2 pani».

### Allergie
- **Si riconosce di più, in tutte e sei le lingue:** tipi di pesce, pasta e formaggio, piatti, prodotti pronti e condimenti (per esempio salsicce e curry in polvere per sedano e senape), e ingredienti nominati solo in un passaggio. Nel dubbio Fooodie avvisa, e se le tue allergie non si possono leggere, l'IA non pianifica nulla.
- **⚠ Fooodie può comunque non riconoscere un allergene: leggi sempre tu stesso la confezione. Non ci assumiamo alcuna responsabilità.**

### Ricette e immagini
- **Stelle nella ricetta:** puoi valutare direttamente nella ricetta aperta e vedi la media di tutte le valutazioni.
- **Immagini IA:** l'IA per le immagini riceve gli ingredienti principali e il tipo di piatto. In «🖼 Cambia immagine» ci sono «✨ Nuova immagine IA», anche con un desiderio, e «🗑 Elimina immagine».
- **Incollare un testo:** un testo con un nome e titoli chiari viene letto senza alcuna IA. Se un'IA non ci riesce, si chiede alla successiva configurata.
- **Dopo l'aggiornamento Fooodie consulta ancora una volta le pagine delle ricette (solo app):** nelle ricette importate senza sottotitoli («Per la salsa») li aggiunge lentamente in background; quantità, passaggi e immagini non cambiano. Con «↩ Ingredienti come prima» nell'editor della ricetta lo annulli.
- **⚠ I sottotitoli eliminati possono così tornare una volta,** se li avevi tolti a mano in una versione precedente.
- **⚠ Le pagine di ricette raggiungibili solo via IPv6** non si possono più importare.
- **Pagina delle ricette e ricerca:** le ricette senza fonte o con un errore di importazione sono di nuovo elencate. I desideri semplici funzionano in tedesco e in inglese («ohne Pilze», «without mushrooms»).

### Pianificare e cucinare
- **Voti:** se un voto non si può salvare durante lo scorrimento, il piatto resta e vedi il motivo, invece di «Fatto – grazie!».
- **Preparare in tempo:** nelle ricette in tedesco e in inglese Fooodie riconosce i passaggi che iniziano il giorno prima o ancora prima, come marinare. Con «Promemoria per scongelare e preparare» acceso, ti avvisa la sera.
- **Timer:** il pulsante ⏱ ora è nella modalità cucina. Gli altoparlanti non raggiungibili vengono saltati e nominati.
- **Dispensa:** «Cucinato» scala un piatto una sola volta, e le confezioni mancanti si arrotondano per eccesso.

### Uso
- **Impostazioni:** sei aree, una riga per impostazione, le voci rare dietro «Altre impostazioni».
- **Più veloce:** l'ultimo piano appare subito, quello nuovo un attimo dopo. Sul telefono la pagina non torna più in cima quando apri un giorno.
- **Accessibilità:** le finestre funzionano con tastiera e lettore di schermo.

### Tecnica e sicurezza
- **Sicurezza:** i problemi trovati da due analisi di sicurezza di dicembre 2026 sono corretti. Una chiave IA salvata non viene mai inviata a un altro fornitore o server.
- **Stampa:** se la risposta della stampante si interrompe, la pagina non viene inviata due volte. Senza una stampante impostata, solo un amministratore può farla cercare.
- **Arresto:** l'app termina da sola quando Home Assistant la ferma e, se può, completa una modifica in corso.
- **Integrazione (HACS):** un avvio non riuscito viene segnalato subito e ritentato. I PDF vengono letti con pypdf 7.4.2, che chiude una falla di sicurezza.

## 0.9.3.3 – timer che continuano e si annunciano, nuove funzioni spente di default
- **Timer propri:** il pulsante ⏱ nella barra imposta timer propri – una volta, «ogni 30 minuti, 4 volte» o «ogni giorno alle 18:00, 3 giorni» – e chi riceve un push quando suona (solo chi può pianificare; mai un tablet kiosk). I timer dei passi capiscono ora minuti e ore in inglese, francese, spagnolo, italiano e olandese, e «1 ora 30 minuti».
- **Timer da cucina:** un timer di passo ora suona come un contaminuti, il bordo dello schermo pulsa di rosso e il telefono vibra finché non tocchi il timer. Per un intervallo («10–12 minuti») vale il valore più basso.
- **I timer continuano:** li tiene Fooodie – chiudere la modalità cucina, un altro dispositivo, un riavvio o un crash non li fermano più, e ognuno suona esattamente una volta. Fuori dalla modalità cucina una barra sulla scheda mostra quelli in corso; quando uno scade diventa rossa e suona finché non la tocchi – su una pagina di Fooodie aperta. Un timer fermato su un dispositivo sparisce anche sugli altri. Se nessuno risponde, tace dopo 12 ore.
- **Annuncio (spento di default):** in Impostazioni → Promemoria un timer che suona può essere annunciato sugli altoparlanti – ognuno al suo volume, ripristinato dopo –, con uno script proprio o come push critica che suona anche in modalità silenziosa.
- **Le nuove funzioni partono spente su una nuova installazione:** ricerca di ricette sul web, promemoria e immagini IA. Un'installazione esistente mantiene ciò che aveva. Senza IA configurata i pulsanti IA sono nascosti.
- **Passi:** un passo che rimanda solo alla pagina della ricetta («guarda il video sopra») compare sotto i passi, non come passo da cucinare.
- **Niente marche:** «Backin» diventa lievito per dolci, «REWE Beste Wahl Butter» burro – nella ricetta, nei suoi passi e nella lista della spesa.
- **Modalità cucina:** un passo «Consiglio:» diventa una ⓘ da aprire al passo precedente; i saluti finali vanno sotto i passi.
- **Promemoria:** avanzi, mangiare fuori e le tue attività non segnalano più «non ancora nella lista della spesa».
- **Importazione di più link:** ogni ricetta si controlla ora come un link singolo – «Ricetta 1 di 3» con Accetta o Scarta, la successiva solo dopo la tua decisione. Un link ancora aperto per il controllo viene per primo; se chiudi nel frattempo, le altre aspettano in «Controlla». Lo script di Home Assistant «Importa ricette» continua a salvarle direttamente.
- Accetta e Scarta nello stesso momento (due tocchi o due dispositivi) non possono più cancellare una ricetta appena accettata.
- Messaggi: senza nessuna IA configurata, Fooodie dice dove sceglierne una (invece di un «IA non raggiungibile –» vuoto); una foto o un PDF con solo l'IA di Home Assistant dice che le immagini richiedono un'IA propria. Una nota di passo vuota in modalità cucina viene segnalata; dopo un «Aggiungi» riuscito di un'allergia l'errore precedente scompare.
- Scheda della dashboard: i pulsanti della barra (Piano IA, Metti ai voti, Termina TV, Scansiona confezione) mostrano l'indicatore che gira mentre lavorano, anche dopo che la scheda è stata ridisegnata.

## 0.9.3.1 – correzioni dopo il test della 0.9.3
- Spesa nei negozi: un numero di pezzi («2 banane») non viene più inviato come 2 confezioni, ma come un articolo segnato «controlla la quantità»; parole di confezione come «2 bottiglie» o «1 vaschetta» sono riconosciute in tutte e sei le lingue. Impostazioni → Spesa: il campo dello script porta alla creazione di uno script in Home Assistant, la propria lista della spesa non viene più offerta come destinazione delle attività, e i negozi solo non ancora configurati non sembrano più disattivati.
- Scheda della dashboard: ora si vede subito che un pulsante è stato premuto – un piccolo indicatore che gira mentre lavora; un'impostazione cambiata con un tocco viene confermata brevemente (scrivendo testo cambia solo la riga sotto i campi); «Stampa …» resta finché la stampante risponde; niente di nuovo per il carrello è un breve messaggio invece di una finestra vuota; un'importazione senza link, testo o foto dice cosa manca, e un testo di ricetta incollato troppo corto dice che servono almeno 150 caratteri; i giorni per cui l'IA cerca ancora una ricetta vengono riguardati ogni 15 secondi.
- Per gli sviluppatori: due test che fallivano ogni tanto ora sono affidabili.

## 0.9.3 – acquistare nei negozi, modalità cucina con preparazioni
- **Acquistare nei negozi (Germania):** la finestra «Lista della spesa» può mettere le righe aperte della lista della spesa di Home Assistant nel carrello di Picnic (integrazione ufficiale), passarle a una lista di cose da fare come Bring! o a uno script scelto da un admin. Solo il carrello – Fooodie non ordina né paga mai. Per ogni riga mostra trovato / non trovato / incerto, segna pesi e volumi con «controlla la quantità» e non invia una riga due volte (uno script che fallisce a metà può lasciare righe che vengono inviate di nuovo – vedi il README). Possono inviare solo le persone che possono pianificare; si configura in ⚙ Impostazioni → Spesa. Knuspr, REWE e Flink appaiono in grigio finché non esiste un'integrazione con azione carrello. Nel README ci sono la guida Picnic, uno script di esempio e le note su integrazioni di terze parti e privacy.
- **Modalità cucina:** un passo che usa qualcosa preparato prima (marinata, salsa, impasto …) mostra «Marinata · dal passo 2»; un tocco porta a quel passo. Le quantità nei testi dei passi seguono ora le porzioni – solo dove alla quantità segue un ingrediente della lista.
- Scheda della dashboard: la barra entra in una colonna stretta (compatta secondo la larghezza della scheda); «solo visualizzazione» è tradotto.
- Integrazione (HACS): la finestra delle impostazioni mostra la scheda della versione installata, non una vecchia in cache; l'avviso è più chiaro e le scelte lunghe non vengono più tagliate. Il codice proprio dell'integrazione è testato al 100 %.

## 0.9.2.11 – piccole correzioni della scheda
- Scheda della dashboard: se l'Ingress di Home Assistant non raggiunge l'app per un momento (502/503/504, ad es. durante un riavvio), la scheda attende 2 s e ripete una lettura una volta invece di mostrare un errore; le modifiche non vengono mai ripetute.
- Chiavi API: il testo di aiuto indica l'indirizzo interno `http://<hostname>:8098/api/…` per le chiamate da Home Assistant, dato che la porta diretta è disattivata per impostazione predefinita; «ultimo uso» mostra un «mai» tradotto.

## 0.9.2.10 – segnalazioni delle revisioni corrette, crittografia più forte
- **Scheda della dashboard solo con l'app:** il nuovo `fooodie-loader.js`, salvato una volta in `/config/www/` e aggiunto come risorsa, carica la scheda dall'app installata tramite l'Ingress – senza integrazione, senza porta diretta, senza chiave, e corrisponde sempre alla versione dell'app (vedi il README).
- **Scheda della dashboard senza chiavi del dispositivo:** la scheda ora parla con Fooodie tramite l'Ingress di Home Assistant, come l'utente connesso – come la barra laterale. Nessuna conferma del dispositivo, nessuna nuova chiave, le immagini si caricano direttamente. Dove l'Ingress non è disponibile (opzione della scheda `ingress: false`), la scheda usa i suoi comandi REST come prima.
- **Chiavi del dispositivo eliminate:** le schede della dashboard non confermano più il proprio dispositivo. L'app non emette più chiavi del dispositivo e all'avvio elimina tutte quelle esistenti; la scheda cancella la chiave che aveva salvato. Le schede che non possono usare l'Ingress (opzione della scheda `ingress: false`, o una scheda già caricata che non può rinnovare la sua sessione Ingress) hanno bisogno di una chiave API nel loro `rest_command`, ad es. una chiave «Sola lettura» in `fooodie_get` (vedi il README); le righe `X-Fooodie-Key` si possono togliere. Sicurezza: l'indirizzo di Home Assistant Core da solo non prova più nulla – altre app nella rete dell'host lo condividono. Senza chiave API una richiesta da lì legge solo ciò che legge la rete di casa (pagina, immagini, testi), e lo stato per chi chiama senza chiave omette i nomi della famiglia.
- Protezione di rete: gli indirizzi 6to4 (2002::/16) vengono rifiutati del tutto – dove finisce un pacchetto così lo decide un relay; una query vuota («…/r?») viene inviata così com'è; gli indirizzi propri della macchina vengono presi prima dalle sue interfacce, così una risposta DNS bloccata per il suo nome non ne impedisce più l'aggiornamento. Importazione: le immagini dei passaggi vengono lette solo dalla pagina della ricetta stessa, non da una pagina a cui è passata durante lo scorrimento.
- Ricette: se le note non si sono potute leggere subito dopo aver salvato una modifica, la scheda non tiene più quella vista: alla prossima apertura la ricetta viene riletta con le sue note.
- Sicurezza, protezione di rete: gli indirizzi IPv6 che fanno tunnel verso un IPv4 (NAT64, 6to4, compatibili IPv4) sono giudicati dall'indirizzo interno, site-local fec0::/10 viene rifiutato e gli indirizzi propri della macchina (IPv4 e ogni IPv6 delle sue interfacce, riletti ogni 5 minuti) contano come interni – finché non se ne conosce nessuno, tutti. Il servizio di immagini gratuito passa per lo stesso controllo e il browser di importazione non ha SharedWorker.
- Sicurezza, accesso: chi può solo guardare non riempie più la lista della spesa né scarica confezioni dalla dispensa (le automazioni mantengono le chiavi API); il limite di 200 MB per i caricamenti vale solo per chi può pianificare; riempire la lista attende al massimo 5 s uno in corso; una scadenza per la prima riga e le intestazioni di una richiesta, al massimo 200 connessioni aperte; una chiave sconosciuta viene rallentata solo finché esistono chiavi precedenti alla 0.9.2, altrimenti la scheda deve confermarsi di nuovo.
- Sicurezza, IA: il testo di una ricetta importata non può più orientare le risposte dell'IA per altre ricette. La classificazione delle ricette e i filtri IA inviano le ricette come dati con un avviso chiaro e omettono titoli o ingredienti che si rivolgono all'IA; solo le ricette dello stesso sito condividono una richiesta. Le righe degli ingredienti per la lista della spesa vengono riscritte ricetta per ricetta e ricordate solo per quella ricetta; una riscrittura che cambia la quantità (un numero di pezzi, o la quantità dopo la conversione dell'unità) non viene tenuta.
- Impostazioni: un nome sia in «Può pianificare e votare» sia in «Può solo guardare» ora viene rifiutato al salvataggio (manteneva in silenzio il voto) e nominato nel registro all'avvio – prima quel salvataggio riusciva. Finché l'elenco utenti di Home Assistant non è leggibile, solo gli amministratori dell'app possono cambiare le impostazioni. Sicurezza: con l'assistente vocale spento, le sue richieste ricevono subito risposta, senza chiedere nulla a Home Assistant; con la dispensa spenta, i suoi percorsi – compresa la scansione dei codici a barre – non esistono (resta solo la panoramica che la scheda chiede all'avvio); l'elenco delle importazioni è per gli amministratori, una singola importazione per loro e per chi l'ha avviata; l'intestazione del server nomina solo l'app; solo la modifica di una persona nota o fatta a voce ricarica la vista di pianificazione TV.
- **Integrazione (HACS):** l'integrazione ora ha un suo repository, [bannanenbaer/fooodie-integration](https://github.com/bannanenbaer/fooodie-integration) – il marketplace di Home Assistant non accetta un repository che contiene anche un'app. Viene pubblicata lì automaticamente con ogni versione, con lo stesso numero e il `fooodie.zip` firmato. L'avevi installata tramite HACS da `bannanenbaer/fooodie`? In HACS rimuovi quel repository personalizzato (i tuoi dati in `/config/fooodie` restano), aggiungi `bannanenbaer/fooodie-integration` e scarica di nuovo Fooodie. Per l'app non cambia nulla.
- Allergie: le allergie comuni seguono ora i 14 allergeni del regolamento europeo sulle informazioni alimentari (più le liste di Stati Uniti e Canada) e riconoscono i loro ingredienti tipici in tutte e sei le lingue – «crostacei e molluschi» trova anche gamberi e cozze, «latte» anche burro e formaggio, «glutine» anche farro e couscous, parole composte incluse. Nel dubbio Fooodie avvisa. Nuove scelte: lupini e solfiti. Una nota dice chiaramente che Fooodie può non riconoscere degli allergeni e non si assume alcuna responsabilità; un controllo settimanale segnala se le liste ufficiali cambiano.
- Lista della spesa (integrazione Einkaufsliste): rinominando una voce viene aggiunto prima il nuovo nome; se non riesce, la voce vecchia resta invece di sparire. Le voci con trattino come «Coca-Cola» vengono di nuovo spuntate.
- Stampante: la stampante scelta resta dopo un riavvio dell'app. Un indirizzo con `ipps://` ora viene rifiutato con un messaggio chiaro invece di stampare senza crittografia: usa `ipp://` o solo l'indirizzo.
- Importazione: le sezioni di domande e risposte vengono omesse anche nelle ricette in francese, spagnolo, italiano e olandese, e con titoli come «FAQ sulla ricetta».
- Scheda della dashboard: il benvenuto che chiede le allergie compare anche se hai indicato solo cose che non ti piacciono, e non copre mai il voto a scorrimento, la modalità cucina o un'altra finestra aperta. Se un `rest_command` ha perso l'intestazione della chiave (ad es. tornando a un YAML vecchio), la scheda riprova con la chiave come prima invece di mostrare un errore.
- Modalità cucina su iPhone: il titolo, il pulsante di chiusura e i pulsanti in basso non finiscono più sotto la barra di stato o la barra Home nell'app di Home Assistant.
- Sicurezza, importazione: ora Fooodie segue da sé i reindirizzamenti di una pagina di ricetta e controlla ogni passo – prima il browser seguiva da solo ogni passo dopo il primo, quindi una pagina poteva deviare l'importazione nella rete domestica. I link brevi funzionano ancora; script o dati di una pagina che reindirizzano non vengono caricati.
- Sicurezza: una chiave di dispositivo non usata per 90 giorni viene rifiutata su ogni via, non solo dalla scheda. Un dispositivo che si conferma di nuovo mantiene la chiave vecchia finché quella nuova non è salvata.
- Integrazione di Home Assistant: un solo caricamento grande per persona alla volta, finché non è elaborato del tutto.
- Per sviluppatori: i file della versione vengono allegati prima degli SBOM delle immagini, il controllo dell'immagine si ferma in caso di errori del registro invece di indovinare, una firma manuale deve partire dal tag della versione; CONTRIBUTING e SECURITY precisati.
- Allergie e preferenze sono ora cifrate con AES-256-GCM, leggibile da ogni sistema, e legate alla persona a cui appartengono. Le voci esistenti vengono convertite una volta, al primo utilizzo; la vecchia chiave resta come `preferences.key.old`. Le voci delle versioni di prova di 0.9.2.9 (AES-256-GCM-SIV) vengono convertite dove il sistema può leggerle; su un sistema senza GCM-SIV non sono leggibili e mancano nei piani (il log lo segnala): inserisci di nuovo quelle allergie e preferenze.
- Le chiavi API e dei dispositivi sono ora salvate come hash Argon2id (64 MiB, sale casuale per chiave; PBKDF2 con 600 000 iterazioni dove il sistema non offre Argon2id) invece di PBKDF2 con 200 000. Le chiavi esistenti continuano a funzionare e vengono convertite appena un uso lo consente. Un’eccezione: le chiavi vanno ricreate se il file del pepe era danneggiato e ha meno di 32 byte (viene sostituito e conservato come `key_pepper.short`). Se l’app non riesce a sostituire il file del pepe danneggiato, lo indica nel log: in quel caso riparare quello spazio (`/data` nell’app, nell’integrazione la cartella `fooodie` della directory di configurazione di Home Assistant, di solito `/config/fooodie`) e riavviare prima di ricreare le chiavi.

## 0.9.2.8 – tema di Home Assistant nella barra laterale
- La pagina di Fooodie nella barra laterale ora adotta il tuo tema di Home Assistant: colori, colore d’accento, carattere, angoli e ombre delle schede. Cambiare tema o modalità chiara/scura in Home Assistant ha effetto subito, senza ricaricare.
- Nuova impostazione in ❓ Aiuto → Aspetto: «Usa il tema di Home Assistant» (predefinito) o «Quello di Fooodie». Viene ricordata per persona, come la lingua. L’aspetto di Fooodie segue la modalità chiara/scura del dispositivo.

## 0.9.2.7 – codice più ordinato
- Per gli sviluppatori: le lunghe spiegazioni del piano dei pasti, dell’apprendimento e dello scanner di codici a barre sono passate dal codice a docs/how-it-works.md; i commenti che ripetevano solo il codice sono stati rimossi. Nell’uso non cambia nulla.

## 0.9.2.6 – piccoli errori trovati dai test
- Dispensa: «va nella lista» resta segnato dopo aver ricaricato la pagina.
- 🖨 Stampa / 📄 PDF: un’immagine della ricetta che non entra più nella prima pagina ora viene stampata nella successiva invece di essere tralasciata.
- Un ingrediente con un numero assurdamente lungo non manda più in errore il ricalcolo delle porzioni; la riga resta com’è.
- Una riga con solo «#» in un elenco di ingredienti importato non diventa più un titolo vuoto.
- Ogni riga dell’app è ora coperta dai test.

## 0.9.2.5 – controllo dei tipi
- Per gli sviluppatori: il codice ora viene controllato con mypy nella CI e prima di ogni commit (prek); alcune incongruenze trovate sono state corrette. Nell’uso non cambia nulla.

## 0.9.2.4 – gestione degli errori più chiara
- Il lavoro in background (importazioni, immagini, piani, promemoria, assistente vocale) ora scrive ogni errore imprevisto con i dettagli nel log invece di scartarlo in silenzio, e continua a funzionare.
- I messaggi di errore mantengono il motivo (ad es. «Impossibile leggere Mealie: 401 Unauthorized», «Impossibile avviare la TV: …»).
- Nell’integrazione di Home Assistant gli errori dei servizi di Home Assistant vengono riconosciuti come tali: l’IA di riserva, le scelte delle impostazioni e il controllo di Mealie proseguono come nell’app.

## 0.9.2.3 – niente FAQ nei passaggi
- Le ricette importate non prendono più come passaggi le domande e risposte di una pagina («Perché si chiama …?», «Quanto si conserva?»). Le ricette già salvate mantengono i loro passaggi; rimuovili con ✏️ Modifica.

## 0.9.2.2 – stampare da iPhone e iPad
- **🖨 Stampa in una ricetta funziona nell'app di Home Assistant su iPhone e iPad:** Fooodie stampa da sé il foglio sulla stampante di rete – foto, ingredienti per le porzioni scelte, passaggi con le loro foto. I passaggi lunghi vengono divisi come nella modalità cucina e sopra ogni passaggio c'è ciò che serve. A colori e fronte-retro se la stampante può.
- **Scelta della stampante:** senza stampante impostata, Fooodie cerca nella rete domestica – una trovata viene usata e ricordata, più di una: scegli tu, nessuna: un avviso con la strada per le impostazioni. Vedi sempre «✓ Stampato» o un motivo chiaro.
- **📄 Salva come PDF** in una ricetta: lo stesso foglio come file.
- La lista della spesa usa la stessa scelta della stampante e non stampa mai un foglio vuoto. La porta 9100 si usa solo se l'indirizzo la indica.

## 0.9.2.1 – caricamenti più puliti
- **Ricette caricate e importate:** un ingrediente che la pagina o la scansione divide su due righe torna a essere una sola riga, e la pubblicità dopo un trattino sparisce dal titolo. Le ricette già salvate restano invariate.
- **I passaggi lunghi** che contengono mezza ricetta vengono mostrati come più passaggi brevi (ricetta, modalità cucina, voce); la ricetta salvata resta invariata.
- La vista settimanale non mostra più «✨ Piano IA» due volte accanto a un piatto.

## 0.9.2 – sicurezza e rifinitura
- **Importante per le tue automazioni:** riempire la lista della spesa e scansionare codici a barre richiedono ora una chiave API (intestazione `X-Api-Key`); l'indirizzo di Home Assistant da solo non basta più. Crea in ⚙ Impostazioni → Chiavi API una chiave con il nuovo permesso **«Solo spesa»** e leggi il README («Le tue automazioni»). Schede e barra laterale funzionano come prima.
- **Chiavi dei dispositivi:** ogni browser o app riceve esattamente una chiave con il nome del dispositivo («Dispositivo: iPad (App)»); una chiave valida resta; una chiave eliminata in Fooodie viene sostituita alla conferma successiva. Se la memoria del browser viene svuotata, il dispositivo riceve una nuova chiave; quella vecchia scade dopo 90 giorni senza uso (oppure eliminala in Chiavi API).
- **La modalità cucina** tiene acceso lo schermo anche quando Home Assistant riorganizza la dashboard (sull'iPad lo schermo si spegneva).
- Le schede non ricevono più errori che facevano scrivere le chiavi dei dispositivi nel log di Home Assistant; le chiavi possono viaggiare in un'intestazione (README).
- Molte correzioni da un test completo e da una verifica di sicurezza: caricamenti, immagini, stampante, ricerche e limiti più sicuri; gli ingredienti per passo ignorano note e impasti già pronti; avvisi settimanali più chiari, impostazioni in quattro gruppi, riquadri delle ricette uguali.

## 0.9.1 – stampa da solo la lista della spesa
- **Stampante di rete:** Fooodie stampa da solo la lista della spesa, senza script di Home Assistant. Nella configurazione (🛒 Lista della spesa) «🔎 Cerca stampante» cerca nella rete di casa, oppure inserisci l’indirizzo IP della stampante; «Stampa una pagina di prova» lo verifica. Funziona con stampanti AirPrint/IPP (PDF) e con stampanti sulla porta 9100 (PostScript).
- Il pulsante 🖨 Stampa usa la stampante se è impostata, altrimenti lo script di stampa come prima.

## 0.9.0.3 – correzioni
- La scansione di un prodotto non spunta più voci brevi non correlate («Ei» non corrisponde più a «Weizenmehl»).
- Rinominare un articolo scansionato in Einkaufsliste (HACS) sostituisce la voce vecchia invece di tenerle entrambe.
- **Novità** mostra di nuovo la versione più recente (le versioni a quattro cifre come 0.9.0.2 venivano saltate).
- Le impostazioni mostrano le tue liste di cose da fare anche se Home Assistant non risponde alla richiesta dei servizi.
- Aggiunte le traduzioni mancanti.

## 0.9.0.2 – modalità cucina controllata con la voce
- «Prossimo passaggio», «torna indietro», «ripeti il passaggio» e «termina la cucina» controllano ora anche la pagina di cucina aperta, nell’app e nell’integrazione HACS.

## 0.9.0.1 — Correzione della versione
- Correzione tecnica della compilazione della versione; nessuna modifica visibile nell’app.

## 0.9.0 – anche come integrazione di Home Assistant (HACS), nuove impostazioni, benvenuto allergie
- **Disponibile anche come integrazione tramite HACS** – per Home Assistant Container e Core, dove le app non ci sono. Stesso pannello, stessa scheda e stesse funzioni; la persona viene presa dall'accesso a Home Assistant. Alcune cose le fa solo l'app (browser di importazione, riconoscimento del testo senza IA, archivio di rete, porta diretta); le impostazioni lo indicano. Usa l'app oppure l'integrazione, non entrambe (l'integrazione avvisa se l'app gira sullo stesso Home Assistant).
- **Benvenuto allergie:** la prima volta che una persona apre Fooodie, chiede una volta allergie e intolleranze (quelle comuni con un tocco). Ricordato per persona, quindi non ricompare su un altro dispositivo; chi ha già inserito allergie non riceve la domanda.
- **Le impostazioni hanno lo stesso aspetto ovunque:** una finestra di dimensione fissa, etichetta a sinistra e controllo a destra, elenchi a discesa nello stile di Fooodie con supporto per tastiera e screen reader, pulsanti −/＋ per numeri e orari. La TV, «accendi la TV con» e lo script di stampa si scelgono con il loro nome in Home Assistant. Sugli schermi larghi tutte le categorie sono visibili insieme.
- **Novità:** dopo un aggiornamento, gli amministratori vedono una volta cosa c'è di nuovo, nella loro lingua. Si può riaprire in ⚙ Impostazioni → Strumenti → 📰 Novità. Il README e questo registro sono disponibili in tutte e sei le lingue integrate.
- L'importazione delle ricette e l'anteprima della spesa mostrano di nuovo il loro avanzamento nella tua lingua.
- Gli elenchi a discesa aperti (ad es. la classificazione delle ricette) usano i colori del tuo tema di Home Assistant.
- Interno: l'API è passata in `api.py`, condivisa da app e integrazione; la demo online può aprire le impostazioni; Pillow 13 anche nei test dell'integrazione. Nessun cambiamento di comportamento.

## 0.8.2 – le schede della dashboard confermano il dispositivo senza token di accesso
- La scheda della dashboard non invia più il token di accesso a Home Assistant del browser. Invia un valore casuale monouso (192 bit, valido un minuto, usato una sola volta) con la sua chiamata `rest_command.fooodie_post`; Home Assistant registra quale persona connessa ha fatto quella chiamata di servizio, e Fooodie lo legge dall'evento `call_service` tramite la propria connessione al Supervisor. Contano solo le chiamate dirette di una persona (niente automazioni o script, nessun contesto padre). Senza l'evento la scheda non viene confermata: non c'è alternativa. Fooodie non si collega più affatto a `homeassistant:8123`, quindi non c'è più alcuna connessione con un certificato non verificato.
- Test: circa 190 nuovi test per gli endpoint HTTP (chi può fare cosa: dispositivo confermato, chiave API, barra laterale, Home Assistant stesso), le attività in background, il browser di importazione, i fornitori di IA, la lettura di PDF/foto, l'assistente vocale, le traduzioni, la pianificazione, la dispensa, i filtri, gli ingredienti, la migrazione dei dati, Mealie, i promemoria e il client WebSocket di Home Assistant. Copertura dei test 97,7 % delle righe e 93,5 % dei rami; la CI fallisce sotto il 95 % / 85 %.
- Linter più severo: ruff ora controlla anche gli avvisi di pycodestyle, bugbear, builtins, comprehensions e le regole di bandit (sicurezza); tutte le segnalazioni corrette (eccezioni concatenate con `raise … from`, nessun builtin nascosto, righe più corte). Le poche eccezioni volute sono spiegate in `ruff.toml`. Nessun cambiamento di comportamento.
- Build riproducibile dell'immagine: pacchetti Ubuntu da un'istantanea fissa dell'archivio (amd64), marcature temporali da `SOURCE_DATE_EPOCH`, nessuna traccia della build nell'immagine. Un nuovo workflow costruisce l'immagine due volte e verifica che i digest siano uguali (docs/reproducible-build.md, con i limiti su aarch64). L'app in sé non cambia.

## 0.8.1 – aggiornamenti di sicurezza
- Pillow 13.0.0 (corregge tutte le vulnerabilità note di Pillow; la 12.x resta interessata). Pillow 13 richiede Python 3.11 o successivo, quindi l'app ora viene costruita sull'immagine Playwright per Ubuntu 24.04 (Python 3.12) invece di 22.04 (Python 3.10). Playwright resta alla 1.65.3.

## 0.8.0 – tutto in inglese
- **Importante: le chiavi API vanno ricreate.** Le chiavi API e dei dispositivi sono ora salvate come hash PBKDF2 (200 000 iterazioni, pepe casuale comune all'app in `/data/key_pepper`) invece di SHA-256. I vecchi hash non si possono convertire: le chiavi API esistenti sono segnate come «non valida dalla 0.8.0, ricreala» (un amministratore ne crea di nuove in ⚙ Impostazioni → Strumenti → Chiavi API ed elimina le vecchie voci); le schede della dashboard ricevono automaticamente una nuova chiave del dispositivo tramite l'accesso a Home Assistant.
- Codice, commenti, nomi dei file, tabelle e colonne del database, nomi delle impostazioni, percorsi dell'API e campi JSON sono ora in inglese (ad es. `essen.py` -> `server.py`, `karte.js` -> `card.js`, `rezepte` -> `recipes`, `waehler` -> `voters`, `/api/rezept/<id>` -> `/api/recipe/<id>`).
- I dati esistenti vengono trasferiti al primo avvio: il database (ne resta una copia come `/data/fooodie.db.before-0.8.0`; non viene eliminato nulla), le impostazioni (anche i vecchi nomi dalle opzioni del Supervisor), le immagini, le traduzioni, la chiave di cifratura, le frasi dell'assistente vocale e i backup sull'archivio di rete. Le schede della dashboard mantengono la loro configurazione (`groesse`, `tage` …) e i dispositivi restano confermati.
- `rest_command`: le variabili ora si chiamano `path` e `data` (README). I vecchi nomi `pfad` e `daten` continuano a funzionare: la scheda e l'assistente vocale inviano entrambi.
- L'automazione dell'assistente vocale viene riscritta a ogni avvio finché l'assistente vocale è attivo.
- Script e automazioni con i vecchi percorsi dell'API per codici a barre, lista della spesa e importazione multipla continuano a funzionare.
- I giorni della settimana vengono salvati come Mon … Sun.

## 0.7.0 – fornitori di IA, server di immagini proprio, impostazioni solo nell'app, sicurezza
- Assistente vocale (Impostazioni → Lingua → Assistente vocale): Fooodie crea da solo l'automazione «Fooodie – voice assistant» in Home Assistant e risponde nella lingua in cui parli – inglese, tedesco, spagnolo, francese, olandese e italiano integrati; per le lingue tradotte dall'IA, l'IA scrive le frasi e i nomi dei giorni (verificati prima dell'uso). «Cosa si mangia oggi/venerdì?», «Leggimi il piano dei pasti», «Cosa mi serve per le lasagne?», cucinare a voce («avvia la modalità cucina», «passo successivo», «passo indietro», «ripeti il passo»), «Aggiungi gli ingredienti di domani alla lista della spesa», «Abbiamo ancora riso?», «Pianifica lasagne per sabato», «Venerdì voglio qualcos'altro», «Voto a favore/contro …». Un altoparlante conta come la famiglia (può proporre, scambiare e riempire la lista della spesa, non vota mai); si vota solo quando Home Assistant conosce la persona. Fooodie legge la persona dall'esecuzione stessa dell'automazione e risponde solo alle richieste che vengono da un'esecuzione reale.
- Le schede della dashboard confermano il dispositivo da sole con l'accesso a Home Assistant (Home Assistant dice a Fooodie di chi è l'accesso; non viene salvato, i tentativi falliti vengono rallentati): nessuno deve prima aprire la barra laterale.
- 🌐 Tradurre una ricetta nella tua lingua (editor delle ricette; le ricette importate o mostrate in un'altra lingua lo propongono). L'IA compila titolo, ingredienti e passi; non viene salvato nulla finché non premi Salva. Quantità e numero di righe devono restare uguali.
- Il pulsante della lingua mostra la lingua attuale e apre un elenco di tutte le lingue.
- Le impostazioni sono solo in Fooodie (⚙), non più doppie in Home Assistant (App → Fooodie → Configurazione). Al primo avvio vengono ripresi tutti i valori precedenti (comprese le chiavi).
- Fornitori di IA come elenco: Ollama, Google Gemini, Anthropic Claude, OpenAI e qualsiasi servizio compatibile con OpenAI (OpenRouter, LM Studio, LocalAI …), ciascuno con indirizzo/modello/chiave; l'ordine è quello in cui vengono interpellati. Le chiavi non vengono più mostrate. L'IA già configurata in Home Assistant compare con un'indicazione di quelle trovate.
- Immagini con IA: IA per immagini in Home Assistant, un fornitore di IA (OpenAI, Gemini), il tuo server di immagini (Automatic1111/Forge, Fooocus-API o compatibile con OpenAI) o il servizio gratuito Pollinations.
- Votare, valutare e proporre da una scheda della dashboard solo come persona confermata (aprire una volta Fooodie nella barra laterale conferma il dispositivo). I giorni fissati possono essere spostati solo dagli amministratori. Il browser di importazione gira senza diritti di root in un proprio processo. CORS solo per il proprio Home Assistant, limiti di dimensione prima della lettura, caricamenti rimossi dopo l'importazione, titoli delle ricette dal web senza link nelle notifiche, libreria dei codici a barre con controllo di integrità.
- Modifiche solo come persona confermata (barra laterale, chiave API o dispositivo confermato): un nome inviato non conta più da nessuna parte. Senza persona, Home Assistant può solo riempire/ordinare la lista della spesa e registrare codici a barre (automazioni). Con «solo registrati», le schede della dashboard su dispositivi non confermati mostrano solo il piano e la votazione. La barra laterale è ora aperta a tutti gli utenti (le impostazioni restano agli amministratori di Home Assistant), così ognuno può confermare il proprio dispositivo. Le chiavi API agiscono solo come la persona che le crea.
- Importazione e immagini: ogni reindirizzamento viene controllato e si collega solo l'indirizzo controllato (niente nella rete di casa, nemmeno tramite un nome reindirizzato), niente WebSocket nel browser di importazione, immagini decodificate a dimensione ridotta, PDF limitati e tutti i file temporanei rimossi. Sulla porta diretta solo nomi di server propri e JSON dalla propria pagina.
- Limiti contro il sovraccarico: quantità, date, lunghezze degli elenchi, caricamenti grandi contemporanei, caricamenti in attesa; Mealie solo sul proprio server.
- La traduzione procede in lotti più piccoli e usa prima l'IA di Home Assistant.
- Spagnolo, francese, olandese e italiano sono integrati (sprachen/*.json, funzionano senza IA; hanno la precedenza su un'esecuzione dell'IA, le correzioni dell'editor delle traduzioni si applicano sopra). L'impostazione della lingua li propone direttamente.
- Ogni traduzione viene verificata (segnaposto ed emoji conservati, niente più in inglese, scrittura corretta, forma informale, a capo, lunghezza): un'esecuzione dell'IA accetta solo i testi che superano il controllo e richiede di nuovo il resto; l'editor delle traduzioni mostra le segnalazioni con un filtro e «✨ Ritraduci i testi segnalati». Strumento per le lingue integrate: `werkzeuge/sprachen.py` (controllare, colmare le lacune con un'IA o a mano), eseguito anche su GitHub a ogni push.
- Lista della spesa in spagnolo, francese, olandese e italiano: ingredienti, unità («2 cucharadas», «3 gousses», «1 blik», «2 spicchi») e plurali vengono capiti e sommati; unità, confezioni e reparti vengono scritti in quella lingua (prima uscivano in inglese). L'IA riscrive le righe in un'altra lingua nella lingua della lista.
- Testo del promemoria corretto: «1 dish» / «3 dishes» (c'era scritto «dishen»).
- Residui di tedesco corretti: nomi dei giorni e «zweimal Fleisch» nei suggerimenti del piano, «zuletzt» sulle schede delle ricette; i filtri cambiano lingua subito.
- Traduzioni: spazi e a capo ai bordi vengono conservati (niente più parole attaccate), l'IA usa sempre la forma informale e gli stessi termini chiave (tradotti una volta e passati a ogni lotto); «🔄 Ritraduci tutto» mantiene i testi modificati a mano.
- IA in Home Assistant: un breve sovraccarico o un limite al minuto la mette in pausa per un minuto (non un'ora); le attività urgenti la aspettano invece di ripiegare su un modello locale lento.
- Le pagine che bloccano con HTTP 402 (ad es. Allrecipes) ora lo dicono invece di «pagina non trovata».

## 0.6.0 – configurazione, lingue, lista della spesa internazionale
- Primo avvio: una configurazione guidata per gli amministratori di Home Assistant – persone (da Home Assistant), IA (con test), lista della spesa (qualsiasi lista di cose da fare), ricette (Mealie, segnalibro), archivio di rete, lingua. Si può ripetere in Impostazioni → Strumenti.
- Impostazioni in categorie (Persone, Pianificazione, Votazione, Promemoria, Spesa, IA, Importazione, Lingua, Archivio e sicurezza, Strumenti), salvate subito. Solo gli amministratori di Home Assistant possono aprirle (verificato con Home Assistant).
- Qualsiasi lingua: l'IA collegata traduce Fooodie nella lingua di Home Assistant; un editor integrato corregge singoli testi (conservati quando si ritraduce). Il pulsante EN/DE scorre anche tra le lingue tradotte.
- La lista della spesa capisce l'inglese: unità (lb, oz, tbsp, tsp, cup, clove, can, tin, bunch …), plurali, sinonimi (cilantro = coriander, beef mince = ground beef …), nomi e reparti inglesi, «1 can chopped tomatoes (400 g each)». Le righe in altre lingue vengono riscritte una volta dall'IA e poi sommate.
- Il segnalibro è passato dalla finestra di importazione a Impostazioni → Importazione e alla configurazione.
- Un elenco di ricette vuoto mostra un benvenuto invece di «Nessun risultato»; la ricerca web propone siti di ricette inglesi invece di negozi tedeschi.

## 0.5.0 – attività, immagini con IA, nuovo logo
- Attività: giorni senza cucinare come «🍲 Avanzi» e «🍽️ Mangiare fuori» sono integrati. Si possono modificare ed estendere nelle impostazioni (nome, icona), con la frequenza con cui l'IA può pianificarli (mai, circa una volta al mese, ogni 2 settimane, 1–3 volte a settimana) e i giorni consentiti. Il piano dell'IA li distribuisce, mai due di fila; quando si propone sono a un tocco. Le ricette esistenti chiamate «Leftovers»/«Reste» vengono riprese. Le attività non finiscono mai nella lista della spesa.
- ✨ Immagine con IA in un clic per le ricette senza foto: tramite un'IA capace di generare immagini in Home Assistant o il servizio gratuito Pollinations (riceve solo il nome del piatto e gli ingredienti principali). Impostazioni → Funzioni → Immagini con IA.
- Nuovo logo e nuova icona dell'app.
- Design: etichette di stato sulla foto più leggibili, campo del link di importazione senza indicazione tagliata, frecce con etichetta, aree di tocco più grandi sul telefono.

## 0.4.0 – impostazioni più semplici
- Telefoni per i promemoria: i telefoni con l'app di Home Assistant vengono elencati; basta scegliere una persona per ciascuno.
- «Sposta l'archivio» (prima NAS): scegli da un elenco un archivio di rete configurato in Home Assistant.
- Sezione IA: indirizzo e modello di Ollama (scelto da un elenco appena Ollama risponde), chiavi di Gemini e Claude (non più mostrate) e «IA da Home Assistant»: scegli un'IA configurata in HA (Google, OpenAI, Claude, Ollama …) – Fooodie la usa tramite HA e non vede mai le chiavi.
- Scrivere una ricetta: un campo per ingrediente (Invio aggiunge il successivo, ✕ lo toglie, incollare più righe le divide); suggerimenti per i passi.
- Importazione da pagine senza dati di ricetta: pubblicità, FAQ, note dei negozi, link ad altre ricette e racconti non vengono più presi come passi.

## 0.3.1
- «Oggi» nella scheda grande e nel pannello del giorno compariva in verticale – corretto, su schermo largo e sul telefono.

## 0.3.0 – passaggio da Mealie
- Impostazioni → «Passa da Mealie»: copia tutte le ricette (ingredienti, passi, porzioni, tempo, immagine, fonte) in un colpo solo. Con l'integrazione Mealie in Home Assistant non serve inserire nulla; altrimenti l'indirizzo di Mealie e un token API (usato solo per questa esecuzione, mai salvato). Ripeterla salta le ricette già copiate; Mealie resta invariato.

## 0.2.0 – Fooodie
- L'app ora si chiama **Fooodie** (slug `fooodie`, scheda `custom:fooodie-card`).
- Pulsante EN/DE nella barra degli strumenti: cambia subito la lingua, senza salvare né ricaricare; ricordato per persona. Anche l'opzione della lingua nelle impostazioni si applica subito.

## 0.1.2 – menu
- Pianifica un menu completo al giorno: «＋ Antipasto», «＋ Contorno», «＋ Dolce» sotto il piatto – una ricetta (prima quelle adatte) o testo libero («riso»). Un antipasto e un dolce al giorno, contorni a volontà; mostrati in piccolo nell'elenco della settimana.
- La lista della spesa comprende gli ingredienti delle portate; le portate aggiunte dopo finiscono comunque nella lista la volta successiva.
- I pulsanti di amministrazione compaiono solo nella barra laterale (le azioni di amministrazione richiedono una persona verificata).

## 0.1.1 – correzioni di sicurezza
- Azioni di amministrazione solo con una persona verificata (barra laterale tramite Ingress o una chiave API); un nome inviato dalla scheda della dashboard non basta.
- Browser di importazione: Chromium aggiornato (Playwright 1.65.2), nessun accesso agli indirizzi della rete locale, nessuna credenziale nel suo ambiente. Immagini solo da indirizzi http(s) pubblici, al massimo 15 MB / 40 megapixel.
- Limiti contro il denial of service: al massimo 31 giorni per piano/piano IA/votazione/spesa, limiti di dimensione delle ricette, abbinamento dei passi più veloce, limite di dimensione delle richieste, al massimo 3 anteprime della spesa alla volta; le importazioni bloccate non vengono riprovate dopo un riavvio.
- Controlli di tipo al salvataggio delle ricette, immagini temporanee dei PDF rimosse, marcatore di file interno nel testo della ricetta rifiutato.

## 0.1.0
- Prima versione pubblica: inglese predefinito, tedesco selezionabile (segue la lingua dell'utente di Home Assistant).
- Piano dei pasti con votazione, piano dell'IA con regole di varietà, importazione delle ricette (link, testo, foto/PDF, segnalibro), modalità cucina, lista della spesa, dispensa opzionale con scansione dei codici a barre, valutazioni, allergie/preferenze cifrate, promemoria.
