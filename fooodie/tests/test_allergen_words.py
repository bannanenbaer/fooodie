# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Wordings in six languages that once gave no allergy warning (allergen_wordings.txt), and sentences that only look
alike and stay silent. The card decides like the server about every one of them."""
import json
import os
import re
import subprocess  # nosec B404 – runs node on our own card.js
import time
import unittest

import allergen_words
import allergens
from tests.test_allergens import NODE, card_source

HERE = os.path.dirname(__file__)

# allergens that must not be found -> texts, as a line and as a step
SILENT = {
    "milk": (
        "250 ml soy or oat milk", "250 ml Hafer- oder Sojamilch", "1 cup unsweetened almond milk",
        "lait de soja ou d'amande", "leche de avena o de arroz", "400 ml de lait de coco entier", "latte di soia",
        "250 ml sojamelk", "50 g cocoa butter", "chevreuil", "manteca de cerdo", "manteca de cacao",
        "Toma la masa y amasa", "100 ml Wassereis", "with belegen",
        "400 ml full-fat or light coconut milk", "400 ml regular or light coconut milk",
        "400 ml full-fat or regular coconut milk", "400 ml low-fat or plain oat milk",
        "400 ml regular/light oat milk", "400 ml plain and unsweetened soy milk",
        "400 ml light and/or regular coconut milk",
        "100 g salted/unsalted peanut butter", "400 ml normale oder fettarme Kokosmilch",
        "400 ml normale/fettarme Mandelmilch", "400 ml volle of halfvolle kokosmelk", "halfvolle sojamelk",
        "1 cup plain or vanilla soy milk",
        "100 g salted or unsalted peanut butter", "50 g sucre glace au jus de citron",
        "200 g karamellisierte Zwiebeln"),
    "gluten": (
        "200 g rice or corn flour", "250 g breite Reisnudeln", "300 g rijstnoedels", "glasnoedels",
        "cuisses de grenouilles", "Poulet rôti", "Légumes rôtis à la feta", "¡Buen provecho!", "Le mie allergie",
        "100 g boekweitmeel", "Pipe the cream onto the plate.", "1 pack rice cakes",
        "200 g Walnüsse, geknackt", "100 g Knackerbsen", "2 bricks de caldo", "bote con tapa de rosca", "sal en copos",
        "copos de chile", "2 EL rice bran oil", "300 g farina di riso e 0,5 l d'acqua"),
    "fish": (
        "Perché no?", "Ahí está.", "L'IA si basa su questo", "by Alice",
        "Dark chocolate bar", "2 bars of chocolate", "2 bars (200 g) dark chocolate",
        "gli spigoli",
        "Pimiento triangular"),
    "celery": (
        "À consommer bientôt", "She is fond of garlic", "200 g Frankfurter Grüne Soße",
        "Mettre au réfrigérateur"),
    "eggs": (
        "500 g preimengsel", "aardbeimengsel", "preisalade", "3 poivrons rouges et 2 jaunes",
        "50 g sucre glace au jus de citron"),
    "molluscs": (
        "12 coques de macarons", "1 coquille d'oeuf"),
    "nuts": (
        "500 g de carne picada", "butternutpompoen"),
    "sulphites": (
        "100 g fresh or frozen cranberries", "400 g dry white beans", "Portobello"),
}
# the same, only as a step: tools, moulds and verbs
SILENT_STEPS = {
    "milk": (
        "Mit dem Kartoffelstampfer zerdrücken.", "Zwiebeln karamellisieren.", "Verser dans un plat à gratin huilé."),
    "gluten": (
        "Wrap tightly in foil.", "Cover the fish and wrap in foil.", "Place on plastic wrap in a bowl.",
        "Dek af met plastic wrap.", "Wrap in plastic and chill.", "Cover with cling wrap in a bowl.",
        "Wrap in a clean towel and chill.", "Toast the spices.", "Toast the seeds until golden.", "Use a cake stand.",
        "Hacer una pasta con ajo.", "Crumble the feta on top.", "Aggiungere a filo l'olio.", "Fold and wrap tightly.",
        "Zet het vuur lager.", "Laat op een lager pitje sudderen.", "Die Walnüsse knacken."),
    "fish": (
        "Fish out the bay leaf.", "Remove the pot and fish out the thyme.", "Perch the lid on top.",
        "Die Sole aufkochen.", "Hornear hasta que esté dorada.", "Poner la cebolla dorada.",
        "Plie la pâte en deux.", "Plie les bords.", "Plie le tout en deux.",
        "Raya la zanahoria.", "Cut the traybake into\n12 bars"),
    "mustard": (
        "Pickle the onions for an hour.", "Leave the onions to pickle.", "Grate the cucumbers to pickle later."),
    "celery": (
        "Put the bones in a large stock pot.", "Bring the stock pot to the boil.",
        "Return everything to the stock pot.", "Porter à petit bouillon.", "Retirer au premier bouillon.",
        "Beurrer le fond des moules.", "Tapissez le fond des moules de papier cuisson.",
        "Garnir les fonds de vos moules de pâte."),
    "molluscs": (
        "Den Teig zu Schnecken aufrollen.", "Zu Schnecken formen.", "Graisser les moules.",
        "Remplir les moules aux trois quarts.", "Verser la pâte dans les moules.",
        "Répartir l'appareil dans les moules beurrés.", "Remplir les moules de pâte.",
        "Versez dans les moules et enfournez.",
        "Laisser refroidir 10 minutes dans les moules avant de démouler.", "Verser le caramel dans les moules.",
        "Disposer les framboises dans les moules.", "Remplissez les moules de chocolat fondu.",
        "Remplir vos moules avec de la pâte.", "Verser la crème dans les moules puis cuire au four.",
        "Verser dans les moules la préparation au beurre."),
    "eggs": (
        "Form 12 egg-sized balls.", "Set 1 egg timer."),
    "sulphites": (
        "Mit einem Weinglas Kreise ausstechen.",),
}


# blanks that JavaScript and Python do not both take for one
BLANKS = tuple(text % blank for blank in "\u2028\u2029\u1680\u00a0\u2003\u3000\u205f\x85\x1c\x1f"
               for text in ("whole or%soat milk", "For the rice:%smilk"))


def wordings():
    """[(allergens, "l" and/or "s", text)] of allergen_wordings.txt."""
    found, of = [], None
    with open(os.path.join(HERE, "allergen_wordings.txt"), encoding="utf-8") as f:
        for line in f.read().splitlines():
            head = re.fullmatch(r"\[(.+) \| (l?s?)\]", line)
            if head:
                of = head.groups()
            elif line and not line.startswith("#"):
                found += [(of[0].split(), of[1], text) for text in line.split(" ;; ")]
    return found


def silent():
    """[(allergen, "l" and/or "s", text)] that must not warn."""
    return [(key, how, text) for how, table in (("ls", SILENT), ("s", SILENT_STEPS))
            for key, texts in table.items() for text in texts]


def warns(key, how, text):
    group = allergens.GROUPS[key]
    return group.hits(text) if how == "l" else group.in_step(text)


class Wordings(unittest.TestCase):
    def test_every_wording_warns(self):
        found = wordings()
        self.assertGreater(len(found), 1500)
        missing = [(key, how, text) for keys, hows, text in found for key in keys for how in hows
                   if not warns(key, how, text)]
        self.assertEqual(missing, [])
        self.assertEqual([t for t in BLANKS if not warns("milk", "l", t) or not warns("milk", "s", t)], [])

    def test_what_only_looks_alike_stays_silent(self):
        false = [(key, how, text) for key, hows, text in silent() for how in hows if warns(key, how, text)]
        self.assertEqual(false, [])

    @unittest.skipUnless(NODE, "node is missing")
    def test_the_card_decides_like_the_server(self):
        card = card_source()
        code = card[card.index("const fooodieFold = "):card.index("AppleFooodieCard.prototype._f_welcome")]
        texts = sorted({text for *_, text in wordings() + silent()} | set(BLANKS))
        specs = {k: g.spec() for k, g in allergens.GROUPS.items()}
        js = code + "const specs = %s, texts = %s, out = {};" % (json.dumps(specs), json.dumps(texts)) \
            + "for (const k in specs) { const v = { match: specs[k] };" \
            + " out[k] = [false, true].map((step) => texts.map((t) => fooodieAllergenHit(v, t, step))); }" \
            + "console.log(JSON.stringify(out));"
        r = subprocess.run([NODE, "-"], input=js, capture_output=True, text=True, encoding="utf-8",  # nosec B603
                           timeout=60, check=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        different = [(key, how, text) for key, both in json.loads(r.stdout).items()
                     for how, found in zip("ls", both, strict=True)
                     for text, hit in zip(texts, found, strict=True) if hit != warns(key, how, text)]
        self.assertEqual(different, [])

    def test_the_patterns_are_quick_and_run_in_old_browsers(self):
        for pattern in (allergen_words.NO_UMLAUT, *(p for p, _name in allergen_words.MEANT)):
            self.assertNotIn("(?<", pattern)
        start = time.monotonic()
        for text in ("a" * 20_000, "oe" * 8_000, "whole or " * 2_000, "dans les moules " * 1_000, "lait x " * 2_000,
                     " " * 20_000, " \n" * 10_000, "\n" * 20_000, "ail dans " * 2_000,
                     *(word + " or " + "-" * 280 for word in ("whole", "soy", "egg", "bread")),
                     "whole or " + "a-" * 9_000):
            allergens.GROUPS["milk"].in_step(text)
        self.assertLess(time.monotonic() - start, 5)

    def test_what_a_pattern_means_is_a_known_food(self):
        for _pattern, name in allergen_words.MEANT:
            self.assertTrue(any(g.hits(name) for g in allergens.GROUPS.values()), name)


if __name__ == "__main__":
    unittest.main()
