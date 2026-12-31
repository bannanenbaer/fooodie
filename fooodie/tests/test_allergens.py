# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Allergen groups: a common allergy also matches its typical ingredient words in every language – on the server
(plan, fits_not) and in the card (highlighting), with the same groups; fail-safe; based on EU Annex II."""
import importlib.util
import json
import os
import re
import shutil
import subprocess  # nosec B404 – runs node on our own card.js
import tempfile
import unittest
from unittest import mock

import allergens
import db as db
import preferences
from tests import test_allergen_dishes

HERE = os.path.dirname(__file__)
CARD = os.path.join(HERE, "..", "card.js")
NODE = shutil.which("node")
CRYPTO = importlib.util.find_spec("cryptography") is not None
A, B = "Alex Example", "Sam Example"

# real ingredient lines that must be marked, per group, in all six languages
HITS = {
    "nuts": [
        "200 g gemahlene Haselnüsse", "50 g butternuts", "Haselnusskrokant", "Walnusskerne", "50 g Mandelstifte", "Pistazienkerne",
        "Cashewkerne", "Marzipanrohmasse", "Nougatcreme", "Kokosraspeln", "Pinienkerne", "Maronen", "Paranüsse",
        "1 cup chopped walnuts", "almond flour", "pecan halves", "macadamia nuts", "pistachios", "basil pesto",
        "coconut milk", "pine nuts", "roasted chestnuts", "shea butter", "mixed nuts",
        "poudre d'amandes", "noisettes grillées", "noix de cajou", "pistaches", "noix de pécan", "pâte de praliné",
        "almendras laminadas", "avellanas", "nueces picadas", "anacardos", "pistachos", "piñones",
        "mandorle tritate", "nocciole", "noci", "anacardi", "pistacchi", "pinoli", "pesto alla genovese",
        "hazelnoten", "walnoten", "amandelen", "cashewnoten", "pistachenoten", "pijnboompitten", "kokosrasp",
        "Erdnüsse", "100 g peanuts", "Erdnussbutter", "cacahuètes", "maní tostado", "arachidi", "pindakaas",
        "satay sauce", "1 cocoanut"],      # fail-safe: peanuts also warn a nut allergy
    "peanuts": [
        "Erdnüsse", "Erdnussbutter", "Erdnussöl", "peanut butter", "roasted peanuts", "cacahuètes",
        "huile d'arachide", "cacahuetes", "maní tostado", "arachidi", "noccioline", "pindakaas", "pinda's",
        "aardnoten", "satay sauce"],
    "gluten": [
        "250 g Weizenmehl", "Mehl Type 405", "Dinkelmehl", "Roggenmehl", "Haferflocken", "Gerstengraupen",
        "Grünkern", "Couscous", "Bulgur", "Hartweizengrieß", "Semmelbrösel", "Paniermehl", "Weißbrot", "Brötchen",
        "Spätzle", "Nudeln", "1 Flasche Bier", "Sojasauce", "Seitan", "Pizzateig", "Blätterteig", "Zwieback",
        "Semmelknödel",
        "all-purpose flour", "breadcrumbs", "rolled oats", "pearl barley", "rye bread", "spelt flour", "semolina",
        "spaghetti", "egg noodles", "puff pastry", "1 bottle beer", "soy sauce", "pizza dough", "croutons",
        "farine de blé", "chapelure", "pain de mie", "semoule de blé", "pâtes", "orge perlé", "flocons d'avoine",
        "bière brune", "sauce soja",
        "harina de trigo", "pan rallado", "cebada", "centeno", "avena", "fideos", "cuscús", "cerveza",
        "salsa de soja", "masa de hojaldre",
        "farina 00", "pangrattato", "pane raffermo", "orzo perlato", "segale", "farro", "semola di grano duro",
        "pasta sfoglia", "birra", "salsa di soia", "grissini",
        "tarwebloem", "bloem", "paneermeel", "havermout", "gerst", "roggebrood", "volkoren pasta", "bier",
        "sojasaus", "bladerdeeg", "beschuit", "triticale", "Kamut", "Emmer", "Einkorn"],
    "milk": [
        "goat milk", "coconut milkshake", "Kokosmilchpulver",
        "coconut + milk", "coconut, milk", "Kokosmilch; Milch", "Hafermilch/Milch", "Kokosmilch (oder Milch)",
        "200 ml Sahne", "Schlagsahne", "50 g Butter", "Butterschmalz", "Buttermilch", "Vollmilch", "Milchpulver",
        "Parmesan", "geriebener Käse", "Frischkäse", "Mozzarella", "Magerquark", "Sahnejoghurt", "Naturjoghurt",
        "Schmand", "Crème fraîche", "saure Sahne", "Kondensmilch", "Ghee", "Molke", "Laktose",
        "whole milk", "heavy cream", "unsalted butter", "cheddar cheese", "cream cheese", "greek yogurt",
        "sour cream", "buttermilk", "whey protein",
        "lait entier", "crème fraîche épaisse", "beurre doux", "fromage râpé", "yaourt nature", "gruyère râpé",
        "béchamel",
        "leche entera", "nata para montar", "mantequilla", "queso rallado", "yogur natural", "requesón",
        "latte intero", "panna da cucina", "burro", "parmigiano reggiano", "ricotta", "mascarpone", "besciamella",
        "formaggio grattugiato",
        "volle melk", "slagroom", "roomboter", "geraspte kaas", "Goudse kaas", "kwark", "yoghurt", "karnemelk",
        "zure room"],
    "eggs": [
        "100 g Vollei", "Flüssigei", "2 EL Trockenei", "Eipulver", "6 Wachteleier", "1 Freilandei",
        "2 Eier", "1 Ei", "Eigelb", "3 Eiweiß", "Eiklar", "Eierlikör", "Eiernudeln", "Mayonnaise", "Rührei",
        "Spiegelei", "Baiser",
        "2 large eggs", "egg yolks", "egg whites", "meringue", "egg noodles", "hollandaise sauce", "custard",
        "3 œufs", "jaunes d'œufs", "blanc d'oeuf", "mayonnaise maison",
        "2 huevos", "yemas", "claras", "mayonesa", "alioli",
        "3 uova", "tuorli", "albume", "maionese", "pasta all'uovo",
        "2 eieren", "1 ei", "eidooiers", "eiwit", "mayonaise"],
    "fish": [
        "Lachsfilet", "Räucherlachs", "Thunfisch aus der Dose", "Kabeljaufilet", "Sardellenfilets", "Fischsauce",
        "Forelle", "Matjes", "Seelachs", "Zander", "Makrele", "Worcestershiresauce",
        "salmon fillets", "canned tuna", "anchovies", "cod", "fish sauce", "smoked mackerel",
        "Worcestershire sauce",
        "filet de saumon", "thon", "anchois", "cabillaud", "sauce de poisson",
        "salmón", "atún", "anchoas", "bacalao", "merluza",
        "salmone", "tonno", "acciughe", "alici", "merluzzo", "baccalà",
        "zalm", "tonijn", "ansjovis", "kabeljauw", "vissaus", "haring", "makreel"],
    "crustaceans": [
        "Garnelen", "Riesengarnelen", "Krabben", "Nordseekrabben", "Hummer", "Languste", "Flusskrebse", "Scampi",
        "shrimp", "king prawns", "crab meat", "lobster tails", "crayfish",
        "crevettes", "crabe", "homard", "langoustines", "écrevisses",
        "gambas", "langostinos", "cangrejo", "bogavante", "camarones",
        "gamberi", "gamberetti", "granchio", "aragosta", "astice",
        "garnalen", "gamba's", "krab", "kreeft"],
    "molluscs": [
        "Miesmuscheln", "Venusmuscheln", "Austern", "Jakobsmuscheln", "Tintenfisch", "Calamari", "Oktopus",
        "Weinbergschnecken",
        "mussels", "clams", "oysters", "scallops", "squid rings", "octopus", "snails",
        "moules", "huîtres", "noix de Saint-Jacques", "calamars", "poulpe", "escargots", "seiche",
        "mejillones", "almejas", "ostras", "vieiras", "calamares", "pulpo", "sepia",
        "cozze", "vongole", "ostriche", "capesante", "polpo", "seppie",
        "mosselen", "oesters", "sint-jakobsschelpen", "inktvis", "slakken"],
    "soy": [
        "Sojasauce", "Sojasoße", "Tofu", "Sojamilch", "Edamame", "Miso", "Tempeh",
        "soy sauce", "soybeans", "tamari", "miso paste", "sauce soja", "tofu soyeux", "salsa de soja",
        "salsa di soia", "sojasaus", "ketjap manis"],
    "celery": [
        "Staudensellerie", "Knollensellerie", "Selleriesalz", "Suppengrün", "celery stalks", "celery salt",
        "celeriac", "céleri-rave", "céleri branche", "apio", "sedano", "selderij", "bleekselderij",
        "knolselderij"],
    "mustard": [
        "Senf", "Dijon-Senf", "Senfkörner", "Senfsaat", "mustard seeds", "Dijon mustard", "moutarde à l'ancienne",
        "mostaza", "senape", "mostarda", "mosterd", "grove mosterd"],
    "sesame": [
        "Sesamöl", "Sesamsaat", "Tahin", "Tahini", "Hummus", "sesame seeds", "graines de sésame",
        "semillas de sésamo", "semi di sesamo", "sesamzaad", "gomasio", "za'atar"],
    "lupin": ["Lupinenmehl", "lupin flour", "farine de lupin", "harina de altramuz", "altramuces", "lupini",
              "lupinemeel"],
    "sulphites": [
        "Weißwein", "Rotwein", "dry white wine", "vin blanc", "vino tinto", "vino bianco", "witte wijn", "Balsamico",
        "Weißweinessig", "vinaigre de vin", "Rosinen", "raisins", "getrocknete Aprikosen", "Sherry", "Prosecco",
        "Sekt", "Apfelessig", "Schwefeldioxid"],
}
HITS["shellfish"] = HITS["crustaceans"] + HITS["molluscs"]

# look-alikes that must not be marked (each is a documented exclusion or a plain other word)
MISSES = {
    "nuts": ["1 Prise Muskatnuss", "nutmeg", "noix de muscade", "nuez moscada", "noce moscata", "nootmuskaat",
             "butternut squash", "1 Butternutkürbis", "Butternut-Kürbis", "beurre noisette", "noix de Saint-Jacques", "water chestnuts", "Hefeknoten",
             "cocoa powder"],
    "peanuts": ["Haselnüsse", "Romanesco"],
    "gluten": ["Buchweizenmehl", "Reismehl", "Maismehl", "Kartoffelmehl", "Butterschmalz", "Gruyère", "Pastasauce",
               "Reisnudeln", "Glasnudeln", "bloemkool", "Himbeeren", "Erdbeeren", "ginger ale", "goat cheese",
               "cornflour", "rice vermicelli"],
    "milk": ["Butternut squash", "Erdnussbutter", "Kokosmilch", "Hafermilch", "Mandelmilch", "coconut milk",
             "oat milk", "lait de coco", "leche de coco", "latte di cocco", "kokosmelk", "cocoa butter", "pindakaas",
             "laitue", "Champignons (mushrooms)", "Crema di Balsamico", "cream of tartar", "Kopfsalat",
             "auf 2 Bleche", "Backblechen"],
    "eggs": ["200 g Reis", "1 Aubergine (eggplant)", "Parmigiano Reggiano", "bœuf bourguignon", "Eierschwammerl",
             "Weißwein", "Veggie-Burger", "Eierfrucht"],
    "fish": ["Tintenfischringe", "Riesentintenfisch", "shellfish stock", "Lachsschinken", "milkshake", "avocado", "Marathon", "codorniz"],
    "crustaceans": ["Miesmuscheln", "1 Lachsfilet"],
    "molluscs": ["Muschelnudeln", "200 g Austernpilze", "scalloped potatoes", "Zimtschnecken", "oesterzwammen",
                 "Garnelen"],
    "shellfish": ["Muschelnudeln", "200 g Austernpilze", "scalloped potatoes", "Zimtschnecken", "1 Lachsfilet"],
    "soy": ["Tamarindenpaste", "tamarind"],
    "celery": ["Petersilie"],
    "mustard": ["Kresse"],
    "sesame": ["Kichererbsen"],
    "lupin": ["Linsen"],
    "sulphites": ["Schweinefilet", "Schweinebauch", "Wildschwein", "Wildschweinbraten"],
}

# German and Dutch compound words that must never be missed
COMPOUNDS = [
    ("nuts", "Haselnusskrokant"), ("gluten", "Weizenmehl"), ("milk", "Sahnejoghurt"), ("peanuts", "Erdnussbutter"),
    ("mustard", "Senfkörner"), ("nuts", "Walnussöl"), ("nuts", "Mandelmus"), ("gluten", "Dinkelvollkornmehl"),
    ("gluten", "Roggenvollkornbrot"), ("milk", "Vollmilchschokolade"), ("eggs", "Eierteigwaren"),
    ("fish", "Thunfischsteak"), ("crustaceans", "Garnelenspieße"), ("molluscs", "Miesmuschelsud"),
    ("sesame", "Sesamkrokant"), ("celery", "Selleriesalz"), ("soy", "Sojaschnetzel"), ("lupin", "Lupinenprotein"),
    ("sulphites", "Weinessig"), ("nuts", "hazelnootpasta"), ("gluten", "tarwebloem"), ("peanuts", "pindakaas"),
    ("milk", "slagroom"), ("crustaceans", "garnalenkroket"), ("molluscs", "mosselsaus"), ("sesame", "sesamzaadjes"),
    ("mustard", "mosterdsaus"), ("shellfish", "Garnelenspieße"), ("shellfish", "Miesmuschelsud"),
]

# EU Regulation 1169/2011 Annex II: the official term of each entry (from EUR-Lex, 2026-12-10) -> group
ANNEX_GROUPS = ["gluten", "crustaceans", "eggs", "fish", "peanuts", "soy", "milk", "nuts", "celery", "mustard",
                "sesame", "sulphites", "lupin", "molluscs"]
ANNEX_TERMS = {
    "de": ["Glutenhaltiges Getreide", "Krebstiere", "Eier", "Fische", "Erdnüsse", "Sojabohnen", "Milch",
           "Schalenfrüchte", "Sellerie", "Senf", "Sesamsamen", "Schwefeldioxid und Sulphite", "Lupinen", "Weichtiere"],
    "en": ["Cereals containing gluten", "Crustaceans", "Eggs", "Fish", "Peanuts", "Soybeans", "Milk", "Nuts", "Celery",
           "Mustard", "Sesame seeds", "Sulphur dioxide and sulphites", "Lupin", "Molluscs"],
    "fr": ["Céréales contenant du gluten", "Crustacés", "Œufs", "Poissons", "Arachides", "Soja", "Lait",
           "Fruits à coque", "Céleri", "Moutarde", "Graines de sésame", "Anhydride sulfureux et sulfites", "Lupin",
           "Mollusques"],
    "es": ["Cereales que contengan gluten", "Crustáceos", "Huevos", "Pescado", "Cacahuetes", "Soja", "Leche",
           "Frutos de cáscara", "Apio", "Mostaza", "Granos de sésamo", "Dióxido de azufre y sulfitos", "Altramuces",
           "Moluscos"],
    "it": ["Cereali contenenti glutine", "Crostacei", "Uova", "Pesce", "Arachidi", "Soia", "Latte", "Frutta a guscio",
           "Sedano", "Senape", "Semi di sesamo", "Anidride solforosa e solfiti", "Lupini", "Molluschi"],
    "nl": ["Glutenbevattende granen", "Schaaldieren", "Eieren", "Vis", "Aardnoten", "Soja", "Melk", "Noten",
           "Selderij", "Mosterd", "Sesamzaad", "Zwaveldioxide en sulfieten", "Lupine", "Weekdieren"],
}


def card_source():
    with open(CARD, encoding="utf-8") as f:
        return f.read()


def chip_labels():
    """{key: [chip label per language]} – from card.js (English, German) and languages/*.json."""
    card = card_source()
    keys = json.loads(re.search(r"const FOOODIE_ALLERGENS = (\[.*?\]);", card).group(1))
    de = json.loads(re.search(r'Object\.assign\(FOOODIE_DE, (\{[^\n]*"shellfish"[^\n]*\})\);', card).group(1))
    de.update(json.loads(re.search(r'Object\.assign\(FOOODIE_DE, (\{"lupin"[^\n]*\})\);', card).group(1)))
    res = {k: [k, de[k]] for k in keys}
    folder = os.path.join(HERE, "..", "languages")
    for name in sorted(os.listdir(folder)):
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            lang = json.load(f)
        for k in keys:
            res[k].append(lang[k])
    return res


def covers(g, key):
    """g matches at least everything of the group `key`."""
    want = allergens.GROUPS[key]
    return set(want.words) <= set(g.words) and set(want.whole) - want.names <= set(g.whole)


class Groups(unittest.TestCase):
    def test_typical_ingredients_in_every_language_are_marked(self):
        for key, lines in HITS.items():
            g = allergens.GROUPS[key]
            for line in lines:
                self.assertTrue(g.hits(line), (key, line))

    def test_look_alikes_are_not_marked(self):
        for key, lines in MISSES.items():
            g = allergens.GROUPS[key]
            for line in lines:
                self.assertFalse(g.hits(line), (key, line))

    def test_compound_words_are_never_missed(self):
        for key, word in COMPOUNDS:
            self.assertTrue(allergens.GROUPS[key].hits(word), (key, word))

    def test_no_lookbehind_for_old_safari(self):
        """Safari before 16.4 cannot compile (?<= …): the card builds its matcher from these patterns at runtime."""
        for g in allergens.GROUPS.values():
            self.assertNotIn("(?<", g._skip.pattern if g._skip else "", g.key)
        with open(CARD, encoding="utf-8") as f:
            self.assertNotIn("(?<", f.read())

    def test_every_exclusion_has_a_reason_and_is_harmless(self):
        for g in allergens.GROUPS.values():
            for reason, words in g.reasons.items():
                self.assertGreater(len(reason), 10, g.key)
                self.assertTrue(words, (g.key, reason))
                for w in words:
                    self.assertFalse(g.hits(w), (g.key, w))
        self.assertEqual(allergens.GROUPS["lupin"].skip, [])          # no exclusions at all is fine

    def test_every_chip_label_in_every_language_has_its_group(self):
        labels = chip_labels()
        self.assertEqual(len(labels), 13)
        for key, names in labels.items():
            self.assertEqual(len(names), 6)                                 # en, de, es, fr, it, nl
            for n in names:
                self.assertIs(allergens.group(n), allergens.GROUPS[key], n)
                self.assertIs(allergens.group(" %s " % n.upper()), allergens.GROUPS[key], n)

    def test_the_shellfish_chip_means_crustaceans_and_molluscs(self):
        g = allergens.GROUPS["shellfish"]
        self.assertTrue(covers(g, "crustaceans") and covers(g, "molluscs"))
        for old in ("crustacés", "crostacei", "schaaldieren"):          # earlier chip labels stay as wide as now
            self.assertIs(allergens.group(old), g)

    def test_every_annex_ii_term_in_every_language_finds_its_group(self):
        for lang, terms in ANNEX_TERMS.items():
            for term, key in zip(terms, ANNEX_GROUPS, strict=True):
                g = allergens.group(term)
                self.assertIsNotNone(g, (lang, term))
                self.assertTrue(covers(g, key), (lang, term, g.key))
        for term, key in (("Lupine", "lupin"), ("Sulfite", "sulphites"), ("Weichtiere", "molluscs"),
                          ("Krebstiere", "crustaceans"), ("mollusques", "molluscs")):
            self.assertIs(allergens.group(term), allergens.GROUPS[key], term)

    def test_the_snapshot_of_annex_ii_matches_the_groups(self):
        with open(os.path.join(HERE, "..", "allergens_sources.json"), encoding="utf-8") as f:
            snap = json.load(f)
        self.assertEqual(sorted(snap["eu"]["annex_ii"]), sorted(ANNEX_TERMS))
        for lang, entries in snap["eu"]["annex_ii"].items():
            self.assertEqual(len(entries), 14, lang)
            for text, key, term in zip(entries, ANNEX_GROUPS, ANNEX_TERMS[lang], strict=True):
                self.assertTrue(allergens.GROUPS[key].hits(text), (lang, key))
                self.assertTrue(allergens.fold(text).startswith(allergens.fold(term)), (lang, term, text[:40]))

    def test_free_text_has_no_group(self):
        self.assertIsNone(allergens.group("Kiwi"))
        self.assertIsNone(allergens.group("Haselnüsse"))                  # a single nut stays a single nut

    def test_fold(self):
        self.assertEqual(allergens.fold("  Crème-Fraîche, Œufs & Grüße! "), "creme fraiche oeufs grusse")
        self.assertEqual(allergens.fold(None), "")

    def test_names_are_whole_words_only(self):
        self.assertFalse(allergens.GROUPS["eggs"].hits("Reis"))
        self.assertTrue(allergens.GROUPS["eggs"].hits("1 Ei"))


STEP_HITS = [("gluten", "Con el pan tostado"), ("gluten", "rebanadas y un pan"), ("gluten", "Serve with bread."), ("eggs", "2 Eier unterrühren."),
             ("nuts", "Mit Walnüssen bestreuen."), ("milk", "Butter the tin."), ("molluscs", "Ajouter les moules."), ("fish", "Fischfilet braten."),
             ("sulphites", "Mit Wein ablöschen."), ("milk", "Mit Sahne cremig rühren.")]
STEP_TOOLS = ["Heat the oil in a large pan.", "Zwiebeln halbieren, probieren.", "Mit dem Teigschaber in den Eierbecher geben.",
              "Use a nutcracker and a pastry brush.",
              "Walnussgroße Kugeln formen, butterweich garen.", "Verser dans un moule.", "Lorbeer herausfischen; fish out the bay leaf.", "Verwarm de pan.",
              "Hasta que la cebolla esté dorada.", "Râpe le zeste.", "Regrouper les légumes dans une cocotte.",
              "Cut into egg-sized pieces with a butter knife.", "Until creamy and nutty, in a wine glass."]


# kinds the lists did not know (found on 2026-12-23): fish by its name, pasta by its shape, regional cheese
MORE = {
    "fish": ("Heilbuttfilet", "Scholle", "Rotbarsch", "Wolfsbarsch", "Seezunge", "Steinbutt", "Karpfen", "1 Aal", "Hecht", "Saibling", "Seeteufel", "Wels",
             "halibut", "plaice", "2 sole fillets", "sea bass", "sea bream", "smoked eel", "carp", "pike", "whiting", "snapper",
             "filet de flétan", "lotte", "églefin", "colin", "loup de mer", "raie", "lieu noir", "lenguado", "dorada", "boquerones", "rape en salsa",
             "anguila",
             "orata", "sogliola", "spigola", "nasello", "schol", "zeetong", "paling", "heilbot", "zeebaars", "koolvis", "schelvis", "wijting"),
    "crustaceans": ("cigalas",), "molluscs": ("calmars", "pétoncles", "coquilles"), "celery": ("1 Bund Suppengemüse",),
    "mustard": ("Remoulade",), "sesame": ("semillas de ajonjolí",), "nuts": ("frangipane", "crema gianduja", "turrón"),
    "gluten": ("500 g Penne", "Fusilli", "Maultaschen", "Farfalle", "Rigatoni", "linguine", "orecchiette", "Cannelloni", "macarrones", "6 Wraps",
               "4 Tortillas", "Pitabrot", "2 pitas", "naan", "Löffelbiskuits", "Yufkateig"),
    "milk": ("250 g Topfen", "paneer", "comté", "cuajada", "taleggio", "stracchino", "Edamer", "200 g Edam", "50 g édam",
             "Tilsiter", "Obazda", "Philadelphia", "grana", "lemon curd"),
    "eggs": ("Remoulade", "Biskuitboden")}
MORE["fish"] += ("1 rape de 1 kg", "2 kg rape")
MORE["fish"] += ("600 g rape", "300 gr rape", "5 rape", "4 rape", "2 rapes", "1/2 rape", "Zanderfilet", "Welsfilet", "Flunder", "Rotzunge", "Skrei",
                   "daurade", "merlan", "sandre",
                 "rouget", "limande", "corvina", "rodaballo", "besugo", "platessa", "triglia", "coda di rospo", "mullet", "zeeduivel", "snoekbaars")
MORE["gluten"] += ("1 Wrap", "Proteinwraps", "Vollkornwraps", "Pitataschen", "Burgerbuns", "Vollkornpenne", "Vollkorntoast", "Pappardelle",
                   "Tagliolini", "Spirelli",
                   "Tortiglioni", "Paccheri", "bagel", "piadina", "panino", "panini", "panecillos")
MORE["milk"] += ("Schafstopfen", "Qualitätstopfen", "Reblochon", "Fontina", "Asiago", "Scamorza", "Stilton", "Leerdammer", "Greyerzer",
                 "Bauerntopfen", "Paneerwürfel")
NOT_MORE = {"fish": ("1 citron râpé", "8 piques à brochettes", "300 g di rape", "1 cebolla dorada", "légumes à regrouper",
                     "cime di rape", "rape rosse", "rape oil", "pomodori secchi al sole", "carne dorada",
                     "gruyère râpé", "cipolla dorata", "Lauch", "gebrochene Nüsse"),
            "milk": ("bean curd", "100 g paneermeel", "1 Blumentopf", "fest stopfen"), "celery": ("50 g Tapioca",), "gluten": ("Reis", "pepperoni",
            "un filo d'olio"),
             "crustaceans": ("Zigarren",)}


class MoreKinds(unittest.TestCase):
    def test_more_kinds(self):
        for key, lines in MORE.items():
            for line in lines:
                self.assertTrue(allergens.GROUPS[key].hits(line), (key, line))
        for key, lines in NOT_MORE.items():
            for line in lines:
                self.assertFalse(allergens.GROUPS[key].hits(line), (key, line))


# everyday words that only contain the letters of an allergen (found with real recipes, 2026-12-23), and next to them real food that
# an exclusion must never take: “Weihnachtsteig” (steig), “Senfeier” (Feier), “Brothälften” (broth), “Graflachs” (Flachs)
LETTERS_ONLY = {
    "milk": ("10 Basilikumblätter;Lorbeerblätter;Die Blätter abzupfen;auf die Arbeitsplatte geben;Herdplatte;"
        "auf einer Platte anrichten;auf Platten;glatte "
        "Petersilie;zu einem glatten Teig;glatter Teig;Flatten the dough;slightly flattened;Serve on a platter;the latter;im Rahmen;1 tsp cream of "
        "tartar;butterflied chicken;Butterfly the prawns;buttercup squash;Bleche;cocoa butter"),
    "nuts": ("ein Genuss;Genüsse;genussvoll;kitchen shears;1 cocomero;zucchero marrone;olive snocciolate;"
        "olive denocciolate;togliere il nocciolo;azúcar "
        "marrón;Cocotte;Champignons;Knoten;nutmeg;Muskatnuss"),
    "gluten": ("geraspelter Käse;geraspelte Möhren;500 ml chicken broth;broths;Bone broth;Hitze steigern;"
        "Temperatur steigt;der Dampf aufsteigen;feinkörniges "
        "Salz;feinkörnig;Schlemmertopf;Schmalz;scorzonera;escorzonera;con sforzo;veal sweetbreads;pimienta en grano;"
        "panier vapeur;zonnebloemolie;impastare;Buchweizen;"
        "1 Zwiebel, halbiert;2 halbierte Tomaten;Tomaten halbieren;mit halbierten Trauben;1 kg mehligkochende Kartoffeln;mehlig kochende Kartoffeln"),
    "eggs": ("di nuovo;nuova;leggermente;leggero;correggere di sale;galleggiano;schegge di cioccolato;scheggia;maneggiare;"
        "proteggere;zweierlei Paprika;Dreierlei vom "
        "Kohl;zur Feier;Feiertage;veggies;veggie;Parmigiano Reggiano;boeuf"),
    "fish": ("a sharing platter;gathering;4 calici;aceitunas verdes;aceituna;opportunamente;fortuna;Flachs;Flachssamen;Leinsamen"),
    "molluscs": ("clamp the lid;clamped;semoule"),
    "soy": ("soyez patient;permiso;compromiso"),
    "mustard": ("Ochsenfleisch;Ochsenfilet;Ochsenfond;Hasenfilet;Linsenfrikadellen;Erbsenflocken;Eisenform;Dosenfisch;"
        "Dosenfrüchte;Riesenfladen;Soßenfond;essenfertig;Gusseisenform"),
    "sulphites": ("kitchen twine;Tie with twine;zwijn;everzwijn;bovino;carne di bovino;ovino;acetosa;verdwijnen;tot de klontjes "
        "verdwijnen;Insekten;Schweinefleisch;Weinsteinbackpulver;Weinstein"),
    "celery": ("tapioca"),
}
REAL = {
    "milk": ("Honiglatte;Matchalatte;Latte macchiato;latte;250 ml latte intero;Blätterteig;Käseplatte;Rahm;Rahmsoße;"
        "Rahmspinat;Butterflocken;leche;Rahmfladen;Matte "
        "Latte;cream;Butterblätter mit Milch;Topfen"),
    "nuts": ("Orangenusskuchen;Feigenussbrot;olio di nocciolo;Cocomeringue;Nuss;Haselnussgenuss;Walnüsse;Genussnüsse;"
        "nocciole;nocciola tritata;crema di nocciole;coco râpé;cocco;shea butter;marron "
        "glacé;marrons;Kokosblätter;leche de coco;castagne"),
    "gluten": ("For the pan de mie;Raspelteig;Kokosraspelteig;Raspeltoast;Portuguese sweetbread;grano;Brot;Brothälften;Brotscheiben;Fladenbrot;spelt "
        "flour;Dinkel;Weihnachtsteig;Geburtstagsteig;Mürbeteig;Blätterteig;Einkorn;Emmer;Emmermehl;orzo;pasta;bread;Plattenbrot;Teig;malt;Malzbier"),
    "eggs": ("Chinesische Tee-Eier;6 Tee Eier;1 uovo nuovo;Senfeier;Eier;Spiegeleier;Ostereier;eggs;egg;Ei;1 Tee, Ei;"
        "Hühnerei;Rührei;zwei Eier;drei Eier;Scotch egg;eggnog;Biskuit;uova;Solei;Weicheier"),
    "fish": ("tuna;Graflachs;Räucherlachs;Lachs;Hering;Heringe;haring;atún;trota;Salmon;Thunfisch"),
    "molluscs": ("clams;clam chowder;clam;Muscheln;moules"),
    "soy": ("soy sauce;Soja;miso;Misopaste"),
    "mustard": ("Avocadosenf;Selleriesenfsauce;Eisenfsoße;Matchasenf;Senf;Delikatesssenf;Delikatessenf;Senfeier;"
        "Senfkörner;Ochsen mit Senf;Soßensenf;Dijon;Linsensenf;Senffrüchte;Feigensenf;Hasenfilet in Senf"),
    "sulphites": ("wine;Rotwein;Weinessig;vino;vino rosso;aceto;wijn;rode wijn;Schweinebraten in Rotwein;Sekt;Weißwein"),
    "celery": ("Suppengemüse;apio"),
}


class LettersOnly(unittest.TestCase):
    def test_everyday_words_do_not_warn_and_food_does(self):
        for words, want in ((LETTERS_ONLY, False), (REAL, True)):
            for key, text in words.items():
                for word in text.split(";"):
                    group = allergens.GROUPS[key]
                    self.assertEqual((group.hits(word), group.in_step(word)), (want, want), (key, word))


# phrases of the method in six languages: harmless (review of 2026-12-23), and the same words as food
PHRASES = [
    "Grease a 9 in. pan.", "Line a 13x9-in. pan.",
    "Versare l'olio a filo.", "Versare l’olio a filo.", "Aggiungere l'olio a filo, mescolando.", "Versare a filo lo sciroppo.",
    "Die Gurken in die Sole legen.", "Die Oliven 2 Stunden in der Sole lassen.",
    "In kleinen Töpfen anrichten.", "Fest stopfen.", "Zu Schnecken aufrollen.", "Das Fleisch in der Pfanne schwenken.", "Bring to room temperature.",
    "Toast the spices in a dry pan.", "Heat the oil in a large pan over medium heat.", "Cook the chili con carne in a pan.", "Line a sieve with cheesecloth.",
    "Perch the lid on top.", "Fermer la cocotte-minute.", "Ajouter une noix de saindoux.", "Verser dans des moules à muffins.", "Remplir le moule.",
    "Un mélange crémeux.", "Enfiler sur des brochettes.", "Ajouter le zeste râpé.", "Añadir una nuez de manteca de cerdo.", "Hacer una pasta con el ajo.",
    "Condire con un filo d'olio.", "Aggiungere una noce di strutto.", "Balletjes ter grootte van een walnoot.",
    "Verhit de olie in de pan.", "Démouler le gâteau.", "Graisser les moules.", "Répartir dans 6 moules.", "Aus den Töpfen nehmen.",
    "Hasta que las verduras estén bien doradas.", "Laat de pan afkoelen.", "Put the pan back.", "Champignons braten.", "Im Kreis rühren.",
    "In den Töpfen garen.", "In drei TO\u0308PFEN.", "Shake pan gently.", "Return pan to heat.", "Line a sheet pan.", "A 9-inch pan.",
    "Legare con filo da cucina.",
    "Leave some room at the top.", "Mouler la préparation.", "Déposer dans des petits moules.", "Mit dem Nudelholz ausrollen, auf Backpapier legen.",
    "Wrap in foil.",
    "Remove the plastic wrap.", "Wrap the potatoes in foil.", "Wrap up and chill.", "Make room for the lid.", "Swirl pan once.", "Wrap it tightly.",
    "Cover with plastic wrap.", "Toast lightly.", "Toast gently until golden.", "Toast lightly in a dry pan.", "Rasp met een kaasrasp.",
    "Den Kuchen auskühlen lassen.", "Den gebackenen Kuchen stürzen.", "Let the cake cool.", "Turn the burgers.", "Die Schnitzel klopfen.",
    "Laisser refroidir le gâteau.", "Dejar enfriar la tarta.", "Laat de taart afkoelen.", "Line a cake tin.", "Kuchen aus dem Ofen nehmen.",
    "Den noch warmen Kuchen bestreichen.", "Form 4 burgers.", "Zu 4 Burger formen und grillen.", "Schnitzel klopfen und salzen.", "Let cake cool completely.",
    "Decorare la superficie della torta.", "Pour the hot sauce over the potatoes.", "Lo pasas por el colador.", "Si la salsa pide más agua, añadir.",
    "Keep some in stock.", "Then toast gently for 2 minutes.", "Mit der Küchenmaschine rühren.",
    "Use a stock pot.", "Nelken in ein Tee-Ei geben."]
FOOD = [
    ("fish", "Cocer 500 gr. rape."), ("gluten", "Put the dough in. Pan de molde."),
    ("gluten", "Lay a filo sheet on the tray."), ("gluten", "Make a filo parcel."), ("gluten", "Stendere la pasta filo."),
    ("fish", "Fry the sole in butter."), ("fish", "Faire dorer la sole."), ("fish", "Coat the fish slices in flour."),
    ("gluten", "Serve with toast for dipping."), ("gluten", "A slice of toast lightly buttered."), ("nuts", "Bestrooi met kokosrasp."),
    ("gluten", "Mit Kuchen servieren."), ("milk", "Serve with cake."), ("gluten", "Put the patty in the burger bun."), ("nuts", "Cut the almond cake."),
    ("gluten", "Cheese on toast lightly salted."), ("celery", "Add the stock."), ("celery", "Añadir 1 l caldo."),
    ("milk", "Kaasrasp erover strooien."), ("milk", "Garneer met de kaasrasp en bak 20 minuten."), ("milk", "Mix met de kaasrasp."),
    ("nuts", "Rasp de amandelen met een kaasrasp."), ("nuts", "Cortar la tarta de Santiago."), ("milk", "Desmoldar la tarta de limón."),
    ("eggs", "Voeg de taart toe."), ("eggs", "Leg de taart bodem in de vorm."), ("milk", "Die Kuchen-Glasur schmelzen."),
    ("celery", "Add 1 chicken stock pot and 500 ml water."), ("celery", "Stir in stock cube."), ("celery", "Cook the rice in stock."),
    ("gluten", "Serve the eggs on toast gently in a bowl."), ("milk", "Den Teig in Topfen wenden."), ("milk", "Marillen in Topfen einschlagen."),
    ("gluten", "Verser la semoule."), ("gluten", "Fill each wrap."),
    ("gluten", "Place the wrap in a hot pan."), ("gluten", "Heat each wrap in a dry pan."), ("gluten", "Roll the wrap tightly."),
    ("gluten", "Put the wrap in foil."), ("gluten", "Roll up the warm wrap tightly."),
    ("gluten", "Heat one large wrap in a dry pan."), ("gluten", "Roll your filled wrap up."), ("gluten", "Roll another wrap up."),
    ("gluten", "Fold the wrap the long way."),

    ("fish", "Bak de tong in de pan."), ("fish", "Añadir el rape en trozos."), ("fish", "Colocar la dorada en la bandeja."), ("fish", "Grill the grouper."),
    ("gluten", "Die Wraps füllen und aufrollen."), ("gluten", "Fill the wraps."), ("gluten", "Remojar pan duro en leche."), ("gluten", "Rallar pan duro."),
    ("gluten", "Tagliare il pan di Spagna a dischi."), ("gluten", "3 fette di pan carré."), ("gluten", "Toast bread in the pan."),
    ("milk", "Den Topfen glatt rühren."), ("milk", "Die Topfenmasse füllen."), ("gluten", "Toast in Würfel schneiden."),
    ("gluten", "Cut the toast in half."), ("gluten", "Butter the bun."), ("fish", "Take the fish out of the pan."), ("fish", "Limpiar un rape."),
    ("milk", "Ajouter une noix de beurre."), ("nuts", "Ajouter la noix de coco."), ("nuts", "Une noix de coco râpée."),
    ("molluscs", "Ouvrir chaque moule."), ("molluscs", "Des moules à la crème.")]


class Steps(unittest.TestCase):
    """Running text of the method: an allergen there counts, a tool with a food's name does not – the card decides alike."""
    def test_phrases_of_the_method(self):
        for text in PHRASES:
            self.assertEqual([k for k, g in allergens.GROUPS.items() if g.in_step(text)], [], text)
        for key, text in FOOD:
            self.assertTrue(allergens.GROUPS[key].in_step(text), (key, text))

    def test_own_words(self):
        for stem, text, found in (("tomat", "kirschtomaten halbieren", True), ("schwe", "in butter schwenken", False),
                                  ("schwe", "schweinefilet braten", True), ("mais", "den babymais dazu", True),
                                  ("kiwi", "mango kiwi", True), ("reis", "im kreis ruhren", False),
                                  ("reis", "zerreissen", False), ("reis", "den reis garen", True),
                                  ("reis", "reissalat", True), ("prei", "mit preiselbeeren", True),
                                  ("rueb", "darueber", False), ("rube", "darubergeben", False),
                                  ("lamm", "bei kleiner flamme", False), ("reis", "drei preise", False),
                                  ("ei", "drei", False), ("rum", "rum dazu", True)):
            self.assertEqual(allergens.word_in_step(stem, text), found, (stem, text))

    OWN = (("Tomate", "Die Kirschtomaten halbieren", True), ("Erbsen", "Kichererbsen abgießen", True), ("Bohne", "Kidneybohnen abgießen", True),
           ("Pilze", "Steinpilze braten", True), ("Beeren", "Himbeeren dazu", True), ("Apfel", "Bratäpfel", True), ("Honig", "Waldhonig", True),
           ("E-120", "Mit E-120 färben", True), ("E120", "Mit E 120, E-120 färben", True), ("Süß-kartoffel", "Süßkartoffeln schälen", True),
           ("Süßkartoffel", "Süß-Kartoffeln schälen", True), ("Reis", "Reispapier einweichen", True), ("Süßholz", "Süßholz mitkochen", True),
           ("Citroen", "Voeg de citroenrasp toe", True), ("Tomate", "Im Topf garen", False), ("Rübe", "darübergeben", False),
           ("Wrap", "Put the wrap in foil.", True), ("Wrap", "Heat the warm wrap in a pan.", True), ("Wrap", "Wrap in foil.", False),
           ("Wrap", "Lettuce wrap. It is ready.", True), ("Toast", "Cheese on toast, the rest later.", True), ("Toast", "Toast the spices.", False),
           ("Toast", "Serve with toast. The soup keeps.", True), ("Rote Zwiebel", "Rote, Zwiebeln", True),
           ("Topfen", "In den Töpfen garen.", False), ("Topfen", "In den To\u0308pfen garen.", False), ("Topfen", "Alles in den Topf geben.", False),
           ("Topfen", "Im Kochtopf erhitzen.", False), ("Topfen", "Topfen unterheben.", True), ("Topfen", "Topfenknödel formen.", True),
           ("Topfen", "Den Bauerntopfen abtropfen.", True), ("Topfen", "Fest stopfen.", False),
           ("Topfen", "Die Gans ausstopfen.", False), ("Topfen", "Mit Topfen vollstopfen.", True), ("Topfen", "Schafstopfen zugeben.", True),
           ("Eintopf", "Mit Eintöpfen servieren", True), ("Eintopf", "Den Eintopf wärmen", True))

    SENTENCES = ("Serve with toast. The soup keeps for two days.", "Serve with toast! It keeps.", "Cheese on toast, the rest later.",
                 "Servir avec du “toast.” The rest later.", "Serve with toast – the soup keeps.", "Serve with toast - the soup keeps.")

    def test_a_new_sentence_does_not_belong_to_the_word_before(self):
        for step in self.SENTENCES:
            self.assertTrue(allergens.GROUPS["gluten"].in_step(step), step)
        for step in ("Ajouter les noix de St. Jacques.", "Ajouter les noix de Saint-Jacques."):
            self.assertFalse(allergens.GROUPS["nuts"].in_step(step), step)

    def test_own_words_as_entered(self):
        for value, step, found in self.OWN:
            who = preferences.hits({"ingredients": [], "steps": [step]}, [("A", "allergy", preferences._matcher(value))])
            self.assertEqual(bool(who["allergy"]), found, (value, step))

    def test_food_counts_tools_do_not(self):
        for key, text in STEP_HITS:
            self.assertTrue(allergens.GROUPS[key].in_step(text), text)
        for text in STEP_TOOLS:
            self.assertEqual([k for k, g in allergens.GROUPS.items() if g.in_step(text)], [], text)
        self.assertTrue(allergens.GROUPS["gluten"].hits("pan"))                  # an ingredient line stays strict

    @unittest.skipUnless(NODE, "node is missing")
    def test_the_card_decides_alike(self):
        card = card_source()
        code = card[card.index("const fooodieFold = "):card.index("AppleFooodieCard.prototype._f_welcome")]
        method = card[card.index("  _stepAllergy(step) {"):card.index("  _myHits(ingredient) {")]
        texts = [t for _k, t in STEP_HITS + FOOD] + STEP_TOOLS + PHRASES + [w for d in (LETTERS_ONLY, REAL) for t in d.values() for w in t.split(";")] \
            + [w for t in (*test_allergen_dishes.USUAL.values(), *test_allergen_dishes.GAPS.values(),
                          test_allergen_dishes.HARMLESS) for w in test_allergen_dishes.parts(t)] \
            + list(self.SENTENCES) + ["Ajouter les noix de St. Jacques.", "Beurrer un moule.", "Beurrez le moule à cake.", "Beurrer les moules."]
        js = code + "class C {" + method + "}\nconst c = new C(), out = {};" \
            + "const specs = %s, texts = %s;" % (json.dumps({k: g.spec() for k, g in allergens.GROUPS.items()}), json.dumps(texts)) \
            + "for (const k in specs) { c._vl = [{ kind: 'allergy', value: k, match: specs[k] }]; out[k] = texts.map((t) => c._stepAllergy(t)); }" \
            + "c._vl = [{ kind: 'dislike', value: 'Kiwis' }]; const no = c._stepAllergy('Kiwi');" \
            + "c._vl = [{ kind: 'allergy', value: 'Kiwis', tools: %s }];" % json.dumps(allergens.NOT_FOOD) \
            + "const kiwi = c._stepAllergy('Mango/Kiwi scha\u0308len'), rice = c._stepAllergy('Reis');" \
            + "const own = %s.map(([value, step]) => {" % json.dumps(self.OWN) \
            + " c._vl = [{ kind: 'allergy', value, tools: c._vl[0].tools }]; return c._stepAllergy(step); });" \
            + "console.log(JSON.stringify([out, no, kiwi, rice, own]));"
        r = subprocess.run([NODE, "-"], input=js, capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)  # nosec B603
        self.assertEqual(r.returncode, 0, r.stderr)
        out, no, kiwi, rice, own = json.loads(r.stdout)
        self.assertEqual(own, [found for _value, _step, found in self.OWN])
        self.assertEqual(out, {k: [g.in_step(t) for t in texts] for k, g in allergens.GROUPS.items()})
        self.assertEqual((no, kiwi, rice), (False, True, False))


    def test_a_bean_is_no_cheese(self):
        self.assertFalse(allergens.GROUPS["milk"].hits("200 g Edamame"))
        for group in ("gluten", "eggs"):
            self.assertTrue(allergens.GROUPS[group].hits("500 g de ñoquis"))

    @unittest.skipUnless(NODE, "node is missing")
    def test_all_steps_share_one_read_of_the_preferences(self):
        card = card_source()
        methods = card[card.index("  async _myPreferences(fresh) {"):card.index("  _unreadableLines(kind, again) {")]
        helper = card[card.index("function _withDeadline("):card.index("function _ingressState(")]
        self.assertIn("ms = 15000", helper)
        js = "const T = (t) => t;" + helper.replace("ms = 15000", "ms = 200") + "class C {" + methods + """}
(async () => {
  const c = new C(), waiting = []; let reads = 0; const out = [];
  c._c = { direct: "x" }; c._api = () => { reads++; return new Promise((ok, no) => waiting.push([ok, no])); };
  const later = () => new Promise((r) => setTimeout(r, 0));
  let all = Promise.all([1, 2, 3].map(() => c._myPreferences()));
  waiting[0][1](new Error("offline")); out.push(await all, reads);                      // failed: all go on, nothing is kept
  all = Promise.all([1, 2, 3].map(() => c._myPreferences()));
  waiting[1][0]({ owned: ["a"] }); out.push(await all, reads);                          // … and the next to ask reads again
  out.push(await c._myPreferences(), reads);
  const old = c._myPreferences(true), fresh = c._myPreferences(true);
  waiting[2][0]({ owned: ["old"] }); await later(); waiting[3][0]({ owned: ["new"] });
  out.push(await old, await fresh);                                                     // the newer read wins
  const late = c._myPreferences(true); c._prefs({ owned: ["saved"] });
  waiting[4][0]({ owned: ["before"] }); out.push(await late);                           // and so does a change saved meanwhile
  const broken = c._myPreferences(true), after = c._myPreferences(true);
  waiting[5][1](new Error("offline")); await later(); waiting[6][0]({ owned: ["b"] });
  out.push(await broken, await after);
  const kept = c._myPreferences(true); waiting[7][1](new Error("offline")); out.push(await kept);      // the list already here stays
  const n = new C(); let asked = 0; n._c = c._c;
  n._api = () => (asked++ ? Promise.resolve({ owned: ["late"] }) : new Promise(() => {}));
  out.push(await n._myPreferences(), await n._myPreferences());                         // never answered: given up, asked again
  console.log(JSON.stringify(out));
})();"""
        r = subprocess.run([NODE, "-"], input=js, capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)  # nosec B603
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), [[[], [], []], 1, [["a"], ["a"], ["a"]], 2, ["a"], 2, ["new"], ["new"], ["saved"], ["b"], ["b"], ["b"],
                                                [], ["late"]])

    @unittest.skipUnless(NODE, "node is missing")
    def test_the_text_below_the_steps_is_marked_too(self):
        """“Info: …” is taken out of the last step for display; the plan reads the step as it is stored, so the mark must not be missing."""
        card = card_source()
        code = card[card.index("const fooodieFold = "):card.index("AppleFooodieCard.prototype._f_welcome")]
        methods = card[card.index("  _stepMark(node, texts, family) {"):card.index("  _myHits(ingredient) {")] \
            + card[card.index("  _allergyMark(mine) {"):card.index("  _zMark(li, z, family) {")]
        self.assertIn('lines.push([li, [step, ...(shown.tips[i] || [])], "steps", i]);', card)
        self.assertIn('this._stepMark(info, [x], this._allergyAt(r, "info", j));', card)
        texts = ["Info: Mit gehackten Erdnüssen bestreuen schmeckt es noch besser.", "Info: Eine britische Erfindung."]
        js = "const T = (t) => t;" + code + "class C {" + methods + "}\nconst c = new C();" \
            + "c._myPreferences = async () => { c._vl = [{ kind: 'allergy', value: 'peanuts', match: %s }]; };" % json.dumps(
                allergens.GROUPS["peanuts"].spec()) \
            + "c._el = (tag, cls, text) => ({ className: cls, textContent: text });" \
            + "const mark = async (t) => { const n = []; n.append = (x) => n.push(x.textContent);" \
            + " n.querySelector = () => null; n.querySelectorAll = () => [];" \
            + " await c._stepMark(n, t); return n; };" \
            + "(async () => console.log(JSON.stringify([await mark([%s]), await mark([%s])])))();" % tuple(map(json.dumps, texts))
        r = subprocess.run([NODE, "-"], input=js, capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)  # nosec B603
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), [[" ⚠\u00a0your allergy"], []])


class Disclaimer(unittest.TestCase):
    NOTE = "Fooodie only recognises allergens by the words in the ingredient list and the steps."

    def test_shown_in_the_welcome_the_preferences_and_the_recipe(self):
        card = card_source()
        self.assertIn('const FOOODIE_ALLERGY_NOTE = "%s' % self.NOTE, card)
        for start, end in (("prototype._f_welcome = ", "\n};"), ("prototype._f_preferences = ", "\n};"),
                           ("const fill = (f) => {", "target.append(zkopf, notices, ul, note,")):
            i = card.index(start)
            self.assertIn("T(FOOODIE_ALLERGY_NOTE)", card[i:card.index(end, i) + len(end)], start)

    def test_translated_and_in_the_docs(self):
        note = re.search(r'const FOOODIE_ALLERGY_NOTE = ("[^"]*");', card_source()).group(1)
        self.assertIn(note + ': "Fooodie erkennt Allergene', card_source())          # German (FOOODIE_DE)
        for code in ("es", "fr", "it", "nl"):
            with open(os.path.join(HERE, "..", "languages", code + ".json"), encoding="utf-8") as f:
                self.assertIn(note[1:-1], json.load(f))
        with open(os.path.join(HERE, "..", "languages", "fr.json"), encoding="utf-8") as f:
            self.assertIn("Vérifie toujours toi-même", json.load(f)[note[1:-1]])
        root = os.path.join(HERE, "..", "..")
        for name, words in (("fooodie/DOCS.md", self.NOTE), ("README.md", self.NOTE),
                            ("README.de.md", "Wir übernehmen keine Verantwortung."),
                            ("README.es.md", "No asumimos ninguna responsabilidad."),
                            ("README.fr.md", "Nous déclinons toute responsabilité."),
                            ("README.it.md", "Non ci assumiamo alcuna responsabilità."),
                            ("README.nl.md", "Wij aanvaarden geen enkele verantwoordelijkheid.")):
            path = os.path.join(root, name)
            if os.path.exists(path):                                         # the app image has no READMEs
                with open(path, encoding="utf-8") as f:
                    self.assertIn(words, " ".join(f.read().replace("> ", " ").split()), name)


@unittest.skipUnless(CRYPTO, "cryptography missing")
class ServerMatching(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.k = mock.patch.object(preferences, "KEY", os.path.join(tempfile.mkdtemp(), "v.key"))
        self.k.start()

    def tearDown(self):
        self.k.stop()

    def test_group_in_any_language_matches_all_its_words(self):
        for value in ("Schalentiere", "shellfish", "crustacés et mollusques", "crostacei e molluschi",
                      "schaal- en weekdieren", "marisco"):
            db.run("DELETE FROM preferences")
            preferences.enter(A, "allergy", value)
            for line in ("200 g Garnelen", "shrimp", "Muscheln", "crevettes", "gambas", "calamari"):
                self.assertEqual(preferences.hits({"ingredients": [line]})["allergy"], {A}, (value, line))
            self.assertEqual(preferences.hits({"ingredients": ["Muschelnudeln", "1 Zwiebel"]})["allergy"], set())

    def test_nuts_do_not_hide_nutmeg_but_warn_on_coconut(self):
        preferences.enter(A, "allergy", "Nüsse")
        self.assertEqual(preferences.hits({"ingredients": ["1 Prise Muskatnuss"]})["allergy"], set())
        self.assertEqual(preferences.hits({"ingredients": ["400 ml Kokosmilch"]})["allergy"], {A})
        self.assertEqual(preferences.hits({"ingredients": ["100 g Mandeln"]})["allergy"], {A})

    def test_nuts_also_warn_on_peanuts(self):
        """The plan leaves a peanut recipe out for a nut allergy (fail-safe), in every language of the chip."""
        for value in ("nuts", "Nüsse", "noix", "frutta a guscio"):
            preferences.enter(A, "allergy", value)
            for line in ("100 g peanuts", "2 EL Erdnussbutter", "pindakaas"):
                self.assertEqual(preferences.hits({"ingredients": [line]})["allergy"], {A}, (value, line))
            db.run("DELETE FROM preferences")

    def test_an_allergen_named_only_in_a_step_counts(self):
        preferences.enter(A, "allergy", "peanuts")
        preferences.enter(B, "allergy", "Kiwis")
        preferences.enter(B, "dislike", "Koriander")
        def who(*steps):
            return preferences.hits({"ingredients": ["200 g Reis"], "steps": list(steps)})
        self.assertEqual(who("50 g Erdnüsse zerstoßen und darüberstreuen."), {"allergy": {A}, "dislike": set()})
        self.assertEqual(who("Eine Kiwi in Scheiben schneiden, Koriander dazu."), {"allergy": {B}, "dislike": set()})
        self.assertEqual(who("Reis kochen.", "Servieren."), {"allergy": set(), "dislike": set()})

    def test_free_text_keeps_the_stem_match(self):
        preferences.enter(A, "allergy", "Kiwis")
        preferences.enter(B, "dislike", "Koriander")
        t = preferences.hits({"ingredients": ["2 Kiwi", "frischer Koriander"]})
        self.assertEqual(t, {"allergy": {A}, "dislike": {B}})
        self.assertEqual(preferences.hits({"ingredients": ["Garnelen"]}), {"allergy": set(), "dislike": set()})

    def test_dislike_of_a_group_also_counts(self):
        preferences.enter(B, "dislike", "fish")
        self.assertEqual(preferences.hits({"ingredients": ["200 g Lachs"]})["dislike"], {B})

    def test_owned_carries_the_words_for_the_card(self):
        preferences.enter(A, "allergy", "Eier")
        preferences.enter(A, "dislike", "Rosinen")
        own = preferences.owned(A)
        self.assertEqual(own[0]["match"], allergens.GROUPS["eggs"].spec())
        self.assertNotIn("match", own[1])
        self.assertIs(preferences.planning_entries()[0][2], allergens.GROUPS["eggs"])


CARD_RUN = r"""
globalThis.window = globalThis; globalThis.HTMLElement = class {}; globalThis.customElements = { get() { return true; }, define() {} };
eval(require("fs").readFileSync(process.argv[2], "utf8") + "\n;globalThis.Card = AppleFooodieCard;");
const data = JSON.parse(require("fs").readFileSync(process.argv[3], "utf8"));
const out = [];
for (const [owned, lines] of data) {
  const c = Object.assign(Object.create(Card.prototype), { _vl: owned });
  out.push(lines.map((z) => c._myHits(z)));
}
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE and CRYPTO, "node or cryptography missing")
class CardMatching(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.k = mock.patch.object(preferences, "KEY", os.path.join(tempfile.mkdtemp(), "v.key"))
        self.k.start()

    def tearDown(self):
        self.k.stop()

    def card(self, data):
        d = tempfile.mkdtemp()
        script, inp = os.path.join(d, "run.js"), os.path.join(d, "data.json")
        with open(script, "w", encoding="utf-8") as f:
            f.write(CARD_RUN)
        with open(inp, "w", encoding="utf-8") as f:
            json.dump(data, f)
        try:
            out = subprocess.run([NODE, script, CARD, inp], capture_output=True, text=True, encoding="utf-8",
                                 timeout=60, check=False)  # nosec B603
        finally:
            shutil.rmtree(d)
        if out.returncode:
            raise AssertionError(out.stderr)
        return json.loads(out.stdout)

    def test_card_highlights_exactly_what_the_server_leaves_out(self):
        data, expected, labels = [], [], chip_labels()
        for key in labels:
            db.run("DELETE FROM preferences")
            preferences.enter(A, "allergy", labels[key][1])                  # the German chip
            preferences.enter(A, "dislike", "Rosinen")                       # free text next to it
            lines = HITS[key] + MISSES[key] + ["100 g Rosinen"]
            data.append([preferences.owned(A), lines])
            expected.append([("allergy" if allergens.GROUPS[key].hits(z) else "dislike" if "Rosinen" in z else None)
                             for z in lines])
        got = self.card(data)
        self.assertEqual(got, expected)
        for key, row in zip(labels, got, strict=True):
            n = len(HITS[key])
            self.assertEqual(row[:n], ["allergy"] * n, key)

    def test_card_and_server_agree_on_every_line(self):
        db.run("DELETE FROM preferences")
        for key in ("nuts", "gluten", "milk", "eggs", "shellfish", "sulphites"):
            preferences.enter(A, "allergy", key)
        lines = sorted({z for v in (*HITS.values(), *MISSES.values()) for z in v})
        server = [("allergy" if preferences.hits({"ingredients": [z]})["allergy"] else None) for z in lines]
        card = self.card([[preferences.owned(A), lines]])[0]
        self.assertEqual([z for z, c, s in zip(lines, card, server, strict=True) if c != s], [])


if __name__ == "__main__":
    unittest.main()
