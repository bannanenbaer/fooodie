"""Sätze für den HA-Sprachassistenten (Assist) – je Sprache, im Format der HA-Satz-Auslöser.

[optional]  (a|b) Auswahl  {tag} Tag  {gericht} Gericht  {zutat} Zutat.
Mitgeliefert: en, de, es, fr, nl, it. Weitere Sprachen erzeugt die KI aus den englischen Sätzen (geprüft, siehe pruefe()).
TAGE: Wörter für heute/morgen/übermorgen/gestern/„nächste“ und die Wochentage (Montag zuerst) – zum Verstehen von {tag}.
"""
import re

SAETZE = {
    "en": {
        "essen": ["what's for (dinner|lunch|food) [today]", "what is for (dinner|lunch) [today]", "what are we (eating|having|cooking) [today]",
                  "what are we (eating|having|cooking) {tag}", "what's for (dinner|lunch) {tag}", "what is on the menu {tag}"],
        "woche": ["what's on the (meal plan|menu) [this week]", "read [me] the meal plan", "what are we eating this week"],
        "zutaten": ["what do I need for {gericht}", "(ingredients|shopping list) for {gericht}", "what ingredients do I need [today]"],
        "kochen": ["let's cook {gericht}", "cook {gericht} with me", "start [the] cooking mode for {gericht}", "start [the] cooking mode", "let's cook"],
        "weiter": ["next step", "step done", "go on with the recipe"],
        "zurueck": ["previous step", "[one] step back"],
        "nochmal": ["repeat [the|this] step", "what was the [last] step", "which step [are we on]"],
        "ende": ["(stop|end|exit) [the] cooking mode", "done cooking"],
        "einkauf": ["(put|add) [the] ingredients for {tag} (on|to) the shopping list", "shopping list for {tag}"],
        "vorrat": ["do we [still] have {zutat}", "is there [still] {zutat}", "how much {zutat} do we have [left]"],
        "planen": ["(plan|put) {gericht} (for|on) {tag}", "we eat {gericht} on {tag}"],
        "tauschen": ["(swap|replace|change) [the] (meal|dinner|food) [for|on] {tag}", "I want something else {tag}", "something else for {tag}"],
        "unbedingt": ["I really want {gericht}"],
        "dafuer": ["I (vote|am) for {gericht}", "vote for {gericht}"],
        "dagegen": ["I (vote|am) against {gericht}", "vote against {gericht}"],
    },
    "de": {
        "essen": ["was gibt (es|'s) [heute] [zum|zu] (essen|mittag|mittagessen|abendessen)", "was gibt (es|'s) {tag} [zum|zu] (essen|mittag|mittagessen|abendessen)",
                  "was (essen|kochen) wir [heute]", "was (essen|kochen) wir {tag}", "was steht {tag} auf dem [speise|essens]plan"],
        "woche": ["was gibt (es|'s) diese woche [zu essen]", "(lies|lese) [mir] den (essensplan|speiseplan) vor", "wie sieht der (essensplan|speiseplan) aus"],
        "zutaten": ["was brauche ich (für|zum|zur) {gericht}", "welche zutaten (brauche ich|braucht man|brauchen wir) [für|zum|zur] {gericht}",
                    "(zutaten|zutatenliste) (für|von) {gericht}", "welche zutaten brauche ich [heute]"],
        "kochen": ["wir kochen {gericht}", "lass uns {gericht} kochen", "(koch|koche) mit mir {gericht}", "(starte|start) [den] kochmodus für {gericht}",
                   "(starte|start) [den] kochmodus", "lass uns kochen"],
        "weiter": ["nächster schritt", "[einen] schritt weiter", "weiter im rezept", "schritt fertig"],
        "zurueck": ["(vorheriger|letzter) schritt", "[einen] schritt zurück"],
        "nochmal": ["(wiederhole|wiederhol) [den|diesen] schritt", "was war [noch] der [letzte] schritt", "welcher schritt [ist dran]"],
        "ende": ["(kochmodus|kochen) (beenden|aus|ende)", "beende den kochmodus", "fertig gekocht"],
        "einkauf": ["(setz|setze|schreib|schreibe|pack|packe) [die] zutaten [für] {tag} auf die einkaufsliste", "einkaufsliste für {tag}"],
        "vorrat": ["haben wir [noch] {zutat}", "ist [noch] {zutat} da", "(wie viel|wieviel) {zutat} haben wir [noch]"],
        "planen": ["(plane|plan|setz|setze) {gericht} (für|auf|am) {tag}", "wir essen {gericht} am {tag}"],
        "tauschen": ["(tausch|tausche|ersetz|ersetze) das essen [am|für|von] {tag}", "(ich möchte|ich will|wir wollen|wir möchten) {tag} (was|etwas) anderes [essen]"],
        "unbedingt": ["ich (will|möchte) unbedingt {gericht}"],
        "dafuer": ["ich (bin|stimme) für {gericht}", "(stimm|stimme) für {gericht}"],
        "dagegen": ["ich (bin|stimme) gegen {gericht}", "(stimm|stimme) gegen {gericht}"],
    },
    "es": {
        "essen": ["qué (comemos|cenamos|hay de comer|hay para comer) [hoy]", "qué (comemos|cenamos|hay de comer|hay para comer) {tag}", "qué hay en el menú {tag}"],
        "woche": ["qué (comemos|hay de comer) esta semana", "(lee|léeme) el (plan de comidas|menú)", "cómo es el (plan de comidas|menú) [de la semana]"],
        "zutaten": ["qué necesito para {gericht}", "(ingredientes|lista de ingredientes) (para|de) {gericht}", "qué ingredientes necesito [hoy]"],
        "kochen": ["vamos a cocinar {gericht}", "cocina conmigo {gericht}", "(inicia|empieza) el modo cocina para {gericht}", "(inicia|empieza) el modo cocina", "vamos a cocinar"],
        "weiter": ["siguiente paso", "paso hecho", "sigue con la receta"],
        "zurueck": ["paso anterior", "[un] paso atrás"],
        "nochmal": ["repite [el|este] paso", "cuál era el [último] paso", "en qué paso estamos"],
        "ende": ["(termina|sal del|para el) modo cocina", "ya terminé de cocinar"],
        "einkauf": ["(pon|añade) los ingredientes de {tag} en la lista de la compra", "lista de la compra para {tag}"],
        "vorrat": ["(tenemos|queda|quedan) [todavía] {zutat}", "cuánto {zutat} (tenemos|queda)"],
        "planen": ["(planifica|pon) {gericht} (para el|el) {tag}", "comemos {gericht} el {tag}"],
        "tauschen": ["(cambia|sustituye) la comida [de|del|para el] {tag}", "quiero otra cosa {tag}"],
        "unbedingt": ["quiero sí o sí {gericht}", "me apetece mucho {gericht}"],
        "dafuer": ["voto (por|a favor de) {gericht}", "estoy a favor de {gericht}"],
        "dagegen": ["voto en contra de {gericht}", "estoy en contra de {gericht}"],
    },
    "fr": {
        "essen": ["qu'est-ce qu'on mange [aujourd'hui|ce soir|ce midi]", "qu'est-ce qu'on mange {tag}", "qu'y a-t-il (à manger|au menu) [aujourd'hui]",
                  "qu'y a-t-il (à manger|au menu) {tag}", "on mange quoi [aujourd'hui]", "on mange quoi {tag}"],
        "woche": ["qu'est-ce qu'on mange cette semaine", "lis[-moi] le (menu|plan des repas)", "c'est quoi le menu de la semaine"],
        "zutaten": ["de quoi j'ai besoin pour {gericht}", "(ingrédients|liste des ingrédients) (pour|de) {gericht}", "quels ingrédients (me faut-il|il me faut) [aujourd'hui]"],
        "kochen": ["on cuisine {gericht}", "cuisine avec moi {gericht}", "(lance|démarre) le mode cuisine pour {gericht}", "(lance|démarre) le mode cuisine", "on cuisine"],
        "weiter": ["étape suivante", "étape terminée", "continue la recette"],
        "zurueck": ["étape précédente", "une étape en arrière"],
        "nochmal": ["répète (l'étape|cette étape)", "c'était quoi la [dernière] étape", "on en est à quelle étape"],
        "ende": ["(arrête|quitte|termine) le mode cuisine", "j'ai fini de cuisiner"],
        "einkauf": ["(mets|ajoute) les ingrédients (de|pour) {tag} (sur|à) la liste de courses", "liste de courses pour {tag}"],
        "vorrat": ["(est-ce qu'on a|on a) encore {zutat}", "il reste {zutat}", "combien de {zutat} (on a|il reste)"],
        "planen": ["(planifie|mets) {gericht} (pour|le) {tag}", "on mange {gericht} le {tag}"],
        "tauschen": ["(change|remplace) le (repas|menu) [de|pour] {tag}", "je veux autre chose {tag}"],
        "unbedingt": ["je veux absolument {gericht}"],
        "dafuer": ["je vote pour {gericht}", "je suis pour {gericht}"],
        "dagegen": ["je vote contre {gericht}", "je suis contre {gericht}"],
    },
    "nl": {
        "essen": ["wat eten we [vandaag|vanavond]", "wat eten we {tag}", "wat (staat er|is er) {tag} op het menu", "wat schaft de pot [vandaag]"],
        "woche": ["wat eten we deze week", "lees [me] het (menu|weekmenu|maaltijdplan) voor", "hoe ziet het (weekmenu|maaltijdplan) eruit"],
        "zutaten": ["wat heb ik nodig voor {gericht}", "(ingrediënten|boodschappen) voor {gericht}", "welke ingrediënten heb ik [vandaag] nodig"],
        "kochen": ["we koken {gericht}", "laten we {gericht} koken", "kook met me {gericht}", "start [de] kookmodus voor {gericht}", "start [de] kookmodus", "laten we koken"],
        "weiter": ["volgende stap", "stap klaar", "ga verder met het recept"],
        "zurueck": ["vorige stap", "[een] stap terug"],
        "nochmal": ["herhaal [de|deze] stap", "wat was de [laatste] stap", "bij welke stap zijn we"],
        "ende": ["(stop|beëindig|sluit) [de] kookmodus", "klaar met koken"],
        "einkauf": ["(zet|schrijf) de ingrediënten voor {tag} op de boodschappenlijst", "boodschappenlijst voor {tag}"],
        "vorrat": ["hebben we [nog] {zutat}", "is er [nog] {zutat}", "hoeveel {zutat} hebben we [nog]"],
        "planen": ["(plan|zet) {gericht} (voor|op) {tag}", "we eten {gericht} op {tag}"],
        "tauschen": ["(ruil|vervang|wissel) het eten [van|voor|op] {tag}", "ik wil {tag} iets anders [eten]"],
        "unbedingt": ["ik wil echt {gericht}"],
        "dafuer": ["ik (stem|ben) voor {gericht}", "stem voor {gericht}"],
        "dagegen": ["ik (stem|ben) tegen {gericht}", "stem tegen {gericht}"],
    },
    "it": {
        "essen": ["cosa (mangiamo|si mangia|c'è da mangiare) [oggi|stasera]", "cosa (mangiamo|si mangia|c'è da mangiare) {tag}", "cosa c'è nel menù {tag}"],
        "woche": ["cosa mangiamo questa settimana", "leggi[mi] il (menù|piano dei pasti)", "com'è il menù della settimana"],
        "zutaten": ["cosa mi serve per {gericht}", "(ingredienti|lista degli ingredienti) (per|di) {gericht}", "quali ingredienti mi servono [oggi]"],
        "kochen": ["cuciniamo {gericht}", "cucina con me {gericht}", "(avvia|inizia) la modalità cucina per {gericht}", "(avvia|inizia) la modalità cucina", "cuciniamo"],
        "weiter": ["passo successivo", "passo fatto", "continua con la ricetta"],
        "zurueck": ["passo precedente", "[un] passo indietro"],
        "nochmal": ["ripeti [il|questo] passo", "qual era il [ultimo] passo", "a che passo siamo"],
        "ende": ["(chiudi|esci dalla|termina la) modalità cucina", "ho finito di cucinare"],
        "einkauf": ["(metti|aggiungi) gli ingredienti (di|per) {tag} nella lista della spesa", "lista della spesa per {tag}"],
        "vorrat": ["abbiamo ancora {zutat}", "c'è ancora {zutat}", "quanto {zutat} (abbiamo|è rimasto)"],
        "planen": ["(pianifica|metti) {gericht} (per|il) {tag}", "mangiamo {gericht} il {tag}"],
        "tauschen": ["(cambia|sostituisci) il (pasto|menù) [di|per] {tag}", "voglio qualcos'altro {tag}"],
        "unbedingt": ["voglio assolutamente {gericht}"],
        "dafuer": ["voto per {gericht}", "sono a favore di {gericht}"],
        "dagegen": ["voto contro {gericht}", "sono contrario a {gericht}"],
    },
}

# heute, morgen, übermorgen, gestern, „nächste“, Montag … Sonntag (klein, ohne Akzente geht auch)
TAGE = {
    "en": ["today", "tomorrow", "day after tomorrow", "yesterday", "next",
           ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]],
    "de": ["heute", "morgen", "übermorgen", "gestern", "nächst",
           ["montag", "dienstag", "mittwoch", "donnerstag", "freitag", "samstag", "sonntag"]],
    "es": ["hoy", "mañana", "pasado mañana", "ayer", "próxim",
           ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]],
    "fr": ["aujourd'hui", "demain", "après-demain", "hier", "prochain",
           ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]],
    "nl": ["vandaag", "morgen", "overmorgen", "gisteren", "volgend",
           ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"]],
    "it": ["oggi", "domani", "dopodomani", "ieri", "prossim",
           ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]],
}

ABSICHTEN = list(SAETZE["en"])
_PLATZ = re.compile(r"\{(\w+)\}")
ERLAUBT = {"tag", "gericht", "zutat"}


def pruefe_satz(satz, vorlage=None):
    """Mängel eines Satzes im HA-Format (leer = gut): Klammern ausgeglichen, nur bekannte Platzhalter (wie in der Vorlage),
    zwei Platzhalter nie direkt hintereinander."""
    if not isinstance(satz, str) or not satz.strip() or len(satz) > 200:
        return ["leer"]
    m = []
    for a, b in ("[]", "()", "{}"):
        tiefe = 0
        for ch in satz:
            tiefe += (ch == a) - (ch == b)
            if tiefe < 0 or tiefe > 1:
                break
        if tiefe != 0:
            m.append("klammern")
    platz = _PLATZ.findall(satz)
    if set(platz) - ERLAUBT or len(platz) != len(set(platz)):
        m.append("platzhalter")
    if vorlage is not None and set(platz) != set(_PLATZ.findall(vorlage)):
        m.append("platzhalter")
    if re.search(r"\}\s*\{", satz):
        m.append("nebeneinander")
    return sorted(set(m))


def pruefe_tage(t):
    return (isinstance(t, list) and len(t) == 6 and all(isinstance(x, str) and x.strip() for x in t[:5])
            and isinstance(t[5], list) and len(t[5]) == 7 and all(isinstance(x, str) and x.strip() for x in t[5]))
