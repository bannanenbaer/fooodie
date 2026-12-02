"""Sätze für den HA-Sprachassistenten (Assist) – je Sprache, im Format der HA-Satz-Auslöser.

[optional]  (a|b) Auswahl  {day} Tag  {dish} Gericht  {ingredient} Zutat.
Mitgeliefert: en, de, es, fr, nl, it. Weitere Sprachen erzeugt die KI aus den englischen Sätzen (geprüft, siehe pruefe()).
TAGE: Wörter für heute/morgen/übermorgen/gestern/„nächste“ und die Wochentage (Montag zuerst) – zum Verstehen von {day}.
"""
import re

SENTENCES = {
    "en": {
        "meal": ["what's for (dinner|lunch|food) [today]", "what is for (dinner|lunch) [today]", "what are we (eating|having|cooking) [today]",
                  "what are we (eating|having|cooking) {day}", "what's for (dinner|lunch) {day}", "what is on the menu {day}"],
        "week": ["what's on the (meal plan|menu) [this week]", "read [me] the meal plan", "what are we eating this week"],
        "ingredients": ["what do I need for {dish}", "(ingredients|shopping list) for {dish}", "what ingredients do I need [today]"],
        "cook": ["let's cook {dish}", "cook {dish} with me", "start [the] cooking mode for {dish}", "start [the] cooking mode", "let's cook"],
        "next": ["next step", "step done", "go on with the recipe"],
        "back": ["previous step", "[one] step back"],
        "retry": ["repeat [the|this] step", "what was the [last] step", "which step [are we on]"],
        "end": ["(stop|end|exit) [the] cooking mode", "done cooking"],
        "shopping": ["(put|add) [the] ingredients for {day} (on|to) the shopping list", "shopping list for {day}"],
        "pantry": ["do we [still] have {ingredient}", "is there [still] {ingredient}", "how much {ingredient} do we have [left]"],
        "plan_days": ["(plan|put) {dish} (for|on) {day}", "we eat {dish} on {day}"],
        "swap": ["(swap|replace|change) [the] (meal|dinner|food) [for|on] {day}", "I want something else {day}", "something else for {day}"],
        "must": ["I really want {dish}"],
        "vote_for": ["I (vote|am) for {dish}", "vote for {dish}"],
        "vote_against": ["I (vote|am) against {dish}", "vote against {dish}"],
    },
    "de": {
        "meal": ["was gibt (es|'s) [heute] [zum|zu] (essen|mittag|mittagessen|abendessen)", "was gibt (es|'s) {day} [zum|zu] (essen|mittag|mittagessen|abendessen)",
                  "was (essen|kochen) wir [heute]", "was (essen|kochen) wir {day}", "was steht {day} auf dem [speise|essens]plan"],
        "week": ["was gibt (es|'s) diese woche [zu essen]", "(lies|lese) [mir] den (essensplan|speiseplan) vor", "wie sieht der (essensplan|speiseplan) aus"],
        "ingredients": ["was brauche ich (für|zum|zur) {dish}", "welche zutaten (brauche ich|braucht man|brauchen wir) [für|zum|zur] {dish}",
                    "(zutaten|zutatenliste) (für|von) {dish}", "welche zutaten brauche ich [heute]"],
        "cook": ["wir kochen {dish}", "lass uns {dish} kochen", "(koch|koche) mit mir {dish}", "(starte|start) [den] kochmodus für {dish}",
                   "(starte|start) [den] kochmodus", "lass uns kochen"],
        "next": ["nächster schritt", "[einen] schritt weiter", "weiter im rezept", "schritt fertig"],
        "back": ["(vorheriger|letzter) schritt", "[einen] schritt zurück"],
        "retry": ["(wiederhole|wiederhol) [den|diesen] schritt", "was war [noch] der [letzte] schritt", "welcher schritt [ist dran]"],
        "end": ["(kochmodus|kochen) (beenden|aus|ende)", "beende den kochmodus", "fertig gekocht"],
        "shopping": ["(setz|setze|schreib|schreibe|pack|packe) [die] zutaten [für] {day} auf die einkaufsliste", "einkaufsliste für {day}"],
        "pantry": ["haben wir [noch] {ingredient}", "ist [noch] {ingredient} da", "(wie viel|wieviel) {ingredient} haben wir [noch]"],
        "plan_days": ["(plane|plan|setz|setze) {dish} (für|auf|am) {day}", "wir essen {dish} am {day}"],
        "swap": ["(tausch|tausche|ersetz|ersetze) das essen [am|für|von] {day}", "(ich möchte|ich will|wir wollen|wir möchten) {day} (was|etwas) anderes [essen]"],
        "must": ["ich (will|möchte) unbedingt {dish}"],
        "vote_for": ["ich (bin|stimme) für {dish}", "(stimm|stimme) für {dish}"],
        "vote_against": ["ich (bin|stimme) gegen {dish}", "(stimm|stimme) gegen {dish}"],
    },
    "es": {
        "meal": ["qué (comemos|cenamos|hay de comer|hay para comer) [hoy]", "qué (comemos|cenamos|hay de comer|hay para comer) {day}", "qué hay en el menú {day}"],
        "week": ["qué (comemos|hay de comer) esta semana", "(lee|léeme) el (plan de comidas|menú)", "cómo es el (plan de comidas|menú) [de la semana]"],
        "ingredients": ["qué necesito para {dish}", "(ingredientes|lista de ingredientes) (para|de) {dish}", "qué ingredientes necesito [hoy]"],
        "cook": ["vamos a cocinar {dish}", "cocina conmigo {dish}", "(inicia|empieza) el modo cocina para {dish}", "(inicia|empieza) el modo cocina", "vamos a cocinar"],
        "next": ["siguiente paso", "paso hecho", "sigue con la receta"],
        "back": ["paso anterior", "[un] paso atrás"],
        "retry": ["repite [el|este] paso", "cuál era el [último] paso", "en qué paso estamos"],
        "end": ["(termina|sal del|para el) modo cocina", "ya terminé de cocinar"],
        "shopping": ["(pon|añade) los ingredientes de {day} en la lista de la compra", "lista de la compra para {day}"],
        "pantry": ["(tenemos|queda|quedan) [todavía] {ingredient}", "cuánto {ingredient} (tenemos|queda)"],
        "plan_days": ["(planifica|pon) {dish} (para el|el) {day}", "comemos {dish} el {day}"],
        "swap": ["(cambia|sustituye) la comida [de|del|para el] {day}", "quiero otra cosa {day}"],
        "must": ["quiero sí o sí {dish}", "me apetece mucho {dish}"],
        "vote_for": ["voto (por|a favor de) {dish}", "estoy a favor de {dish}"],
        "vote_against": ["voto en contra de {dish}", "estoy en contra de {dish}"],
    },
    "fr": {
        "meal": ["qu'est-ce qu'on mange [aujourd'hui|ce soir|ce midi]", "qu'est-ce qu'on mange {day}", "qu'y a-t-il (à manger|au menu) [aujourd'hui]",
                  "qu'y a-t-il (à manger|au menu) {day}", "on mange quoi [aujourd'hui]", "on mange quoi {day}"],
        "week": ["qu'est-ce qu'on mange cette semaine", "lis[-moi] le (menu|plan des repas)", "c'est quoi le menu de la semaine"],
        "ingredients": ["de quoi j'ai besoin pour {dish}", "(ingrédients|liste des ingrédients) (pour|de) {dish}", "quels ingrédients (me faut-il|il me faut) [aujourd'hui]"],
        "cook": ["on cuisine {dish}", "cuisine avec moi {dish}", "(lance|démarre) le mode cuisine pour {dish}", "(lance|démarre) le mode cuisine", "on cuisine"],
        "next": ["étape suivante", "étape terminée", "continue la recette"],
        "back": ["étape précédente", "une étape en arrière"],
        "retry": ["répète (l'étape|cette étape)", "c'était quoi la [dernière] étape", "on en est à quelle étape"],
        "end": ["(arrête|quitte|termine) le mode cuisine", "j'ai fini de cuisiner"],
        "shopping": ["(mets|ajoute) les ingrédients (de|pour) {day} (sur|à) la liste de courses", "liste de courses pour {day}"],
        "pantry": ["(est-ce qu'on a|on a) encore {ingredient}", "il reste {ingredient}", "combien de {ingredient} (on a|il reste)"],
        "plan_days": ["(planifie|mets) {dish} (pour|le) {day}", "on mange {dish} le {day}"],
        "swap": ["(change|remplace) le (repas|menu) [de|pour] {day}", "je veux autre chose {day}"],
        "must": ["je veux absolument {dish}"],
        "vote_for": ["je vote pour {dish}", "je suis pour {dish}"],
        "vote_against": ["je vote contre {dish}", "je suis contre {dish}"],
    },
    "nl": {
        "meal": ["wat eten we [vandaag|vanavond]", "wat eten we {day}", "wat (staat er|is er) {day} op het menu", "wat schaft de pot [vandaag]"],
        "week": ["wat eten we deze week", "lees [me] het (menu|weekmenu|maaltijdplan) voor", "hoe ziet het (weekmenu|maaltijdplan) eruit"],
        "ingredients": ["wat heb ik nodig voor {dish}", "(ingrediënten|boodschappen) voor {dish}", "welke ingrediënten heb ik [vandaag] nodig"],
        "cook": ["we koken {dish}", "laten we {dish} koken", "kook met me {dish}", "start [de] kookmodus voor {dish}", "start [de] kookmodus", "laten we koken"],
        "next": ["volgende stap", "stap klaar", "ga verder met het recept"],
        "back": ["vorige stap", "[een] stap terug"],
        "retry": ["herhaal [de|deze] stap", "wat was de [laatste] stap", "bij welke stap zijn we"],
        "end": ["(stop|beëindig|sluit) [de] kookmodus", "klaar met koken"],
        "shopping": ["(zet|schrijf) de ingrediënten voor {day} op de boodschappenlijst", "boodschappenlijst voor {day}"],
        "pantry": ["hebben we [nog] {ingredient}", "is er [nog] {ingredient}", "hoeveel {ingredient} hebben we [nog]"],
        "plan_days": ["(plan|zet) {dish} (voor|op) {day}", "we eten {dish} op {day}"],
        "swap": ["(ruil|vervang|wissel) het eten [van|voor|op] {day}", "ik wil {day} iets anders [eten]"],
        "must": ["ik wil echt {dish}"],
        "vote_for": ["ik (stem|ben) voor {dish}", "stem voor {dish}"],
        "vote_against": ["ik (stem|ben) tegen {dish}", "stem tegen {dish}"],
    },
    "it": {
        "meal": ["cosa (mangiamo|si mangia|c'è da mangiare) [oggi|stasera]", "cosa (mangiamo|si mangia|c'è da mangiare) {day}", "cosa c'è nel menù {day}"],
        "week": ["cosa mangiamo questa settimana", "leggi[mi] il (menù|piano dei pasti)", "com'è il menù della settimana"],
        "ingredients": ["cosa mi serve per {dish}", "(ingredienti|lista degli ingredienti) (per|di) {dish}", "quali ingredienti mi servono [oggi]"],
        "cook": ["cuciniamo {dish}", "cucina con me {dish}", "(avvia|inizia) la modalità cucina per {dish}", "(avvia|inizia) la modalità cucina", "cuciniamo"],
        "next": ["passo successivo", "passo fatto", "continua con la ricetta"],
        "back": ["passo precedente", "[un] passo indietro"],
        "retry": ["ripeti [il|questo] passo", "qual era il [ultimo] passo", "a che passo siamo"],
        "end": ["(chiudi|esci dalla|termina la) modalità cucina", "ho finito di cucinare"],
        "shopping": ["(metti|aggiungi) gli ingredienti (di|per) {day} nella lista della spesa", "lista della spesa per {day}"],
        "pantry": ["abbiamo ancora {ingredient}", "c'è ancora {ingredient}", "quanto {ingredient} (abbiamo|è rimasto)"],
        "plan_days": ["(pianifica|metti) {dish} (per|il) {day}", "mangiamo {dish} il {day}"],
        "swap": ["(cambia|sostituisci) il (pasto|menù) [di|per] {day}", "voglio qualcos'altro {day}"],
        "must": ["voglio assolutamente {dish}"],
        "vote_for": ["voto per {dish}", "sono a favore di {dish}"],
        "vote_against": ["voto contro {dish}", "sono contrario a {dish}"],
    },
}

# heute, morgen, übermorgen, gestern, „nächste“, Montag … Sonntag (klein, ohne Akzente geht auch)
DAYS = {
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

INTENTS = list(SENTENCES["en"])
_SPACE = re.compile(r"\{(\w+)\}")
ALLOWED = {"day", "dish", "ingredient"}


def check_sentence(sentence, template=None):
    """Mängel eines Satzes im HA-Format (leer = gut): Klammern ausgeglichen, nur bekannte Platzhalter (wie in der Vorlage),
    zwei Platzhalter nie direkt hintereinander."""
    if not isinstance(sentence, str) or not sentence.strip() or len(sentence) > 200:
        return ["empty"]
    m = []
    for a, b in ("[]", "()", "{}"):
        depth = 0
        for ch in sentence:
            depth += (ch == a) - (ch == b)
            if depth < 0 or depth > 1:
                break
        if depth != 0:
            m.append("brackets")
    space = _SPACE.findall(sentence)
    if set(space) - ALLOWED or len(space) != len(set(space)):
        m.append("placeholder")
    if template is not None and set(space) != set(_SPACE.findall(template)):
        m.append("placeholder")
    if re.search(r"\}\s*\{", sentence):
        m.append("adjacent")
    return sorted(set(m))


def check_days(t):
    return (isinstance(t, list) and len(t) == 6 and all(isinstance(x, str) and x.strip() for x in t[:5])
            and isinstance(t[5], list) and len(t[5]) == 7 and all(isinstance(x, str) and x.strip() for x in t[5]))
