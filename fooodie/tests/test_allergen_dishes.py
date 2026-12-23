# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Food made of several things: a line or a step that names only the dish counts for every allergen it usually contains. The
words are written as in recipes, in six languages, apart from the table itself (allergen_dishes.py)."""
import unittest

import allergen_dishes
import allergens
import picture_order
import recipe_text

# usual allergens -> lines of recipes (German / English / French / Spanish / Italian / Dutch)
USUAL = {
    "gluten eggs": (
        "250 g Spätzle; Käsespätzle; Knöpfle; Bandnudeln; Schupfnudeln; Maultaschen; Kartoffelknödel; 4 Klöße; Hackklößchen; Bouletten; Löffelbiskuits; "
        "Frikadellen; Hackbällchen; Wiener Schnitzel; Panade; paniertes Schnitzel; Kartoffelpuffer; Reibekuchen; Schokoküsse / "
        "meatballs; meatloaf; chicken nuggets; breaded fish; ladyfingers; prawn tempura; wontons; lasagne sheets ; crab cakes / "
        "tagliatelles; boulettes de bœuf; escalope panée; génoise; boudoirs / "
        "albóndigas; empanadas; pollo rebozado; lasaña; soletillas; calamares a la romana; ensaimada / "
        "tagliatelle; pappardelle; fettuccine; gnocchi; polpette; savoiardi; pan di Spagna; pastella; cotoletta alla milanese; arancini; supplì / "
        "gehaktballen; lange vingers; gepaneerde schnitzel; bami"),
    "gluten eggs milk": (
        "Semmelknödel; Serviettenknödel; Pfannkuchen; Eierkuchen; Flädle; Flädlesuppe; Palatschinken; Kaiserschmarrn; Waffeln; Tiramisu; "
        "Zitronen-Tiramisu; Mürbeteig; Brandteig; Hefezopf; Krapfen; Windbeutel; Apfelkuchen; Käsekuchen; Gugelhupf; Schwarzwälder Kirschtorte; "
        "Plätzchen; Kroketten; Backteig; Cordon bleu; Zwiebelkuchen; Dampfnudeln; Rührteig; Frittaten; Lasagne / "
        "pancakes; waffles; Yorkshire puddings; French toast; cheesecake; brownies; 12 muffins; cupcakes; doughnuts; scones; cookies; apple pie; "
        "choux pastry; batter; trifle; shortcrust pastry; pastry cream; lasagna / "
        "crêpes; gaufres; quiche lorraine; clafoutis; pain perdu; soufflé; brioche; croissants; tarte aux pommes; pâte brisée; pâte à choux; "
        "profiteroles; éclairs; madeleines; crème pâtissière; croquettes; quenelles; beignets; chouquettes; cake salé; lasagnes / "
        "tortitas; panqueques; gofres; torrijas; buñuelos; bizcocho; tarta de queso; croquetas; crema pastelera; magdalenas; roscón de reyes; cruasán; "
        "brazo de gitano; canelones / "
        "ravioli; tortellini; cannelloni di crespelle; canederli; crostata; panettone; biscotti; pasta frolla; crocchette; crema pasticcera; "
        "torta di mele; torta margherita; ciambella; babà; bignè; frittelle; cannelloni; gnocchi alla romana / "
        "pannenkoeken; poffertjes; wafels; kroketten; appeltaart; koekjes; beslag; zanddeeg; banketbakkersroom; oliebollen; "
        "wentelteefjes; bitterballen"),
    "gluten milk": (
        "Blätterteig; Flammkuchen; Pizza; Streuselkuchen; Butterkekse; Zimtschnecken; Mehlschwitze; Béchamelsoße; Grießbrei / "
        "puff pastry; shortbread; biscuits; pie crust; cinnamon rolls; quesadillas; white sauce / pâte feuilletée; sauce béchamel; roux; tarte tatin; "
        "croque-monsieur / "
        "hojaldre; galletas; bechamel / pasta sfoglia; besciamella / bladerdeeg; speculaas; tosti; tompouce"),
    "eggs milk": (
        "Sauce hollandaise; Sauce Béarnaise; Vanillesoße; Vanilleeis; Schokoladeneis; Mousse au Chocolat; Bayerische Creme / custard; ice cream; "
        "ranch dressing; "
        "chocolate mousse / crème brûlée; crème caramel; glace à la vanille; crème anglaise; île flottante / pudin; flan; natillas; helado; crema catalana / "
        "gelato; semifreddo; spaghetti alla carbonara; frittata; mousse di cioccolato / roomijs; chocolademousse"),
    "gluten eggs nuts": "Lebkuchen; Pfefferkuchen; Cantuccini / pain d'épices / panforte / peperkoek",
    "gluten eggs milk nuts": "Bienenstich; Linzer Torte; Nussecken / financiers; galette des rois / tarta de Santiago",
    "gluten milk nuts": "Christstollen; Vanillekipferl; Baklava; Spekulatius",
    "eggs nuts": "Kokosmakronen; Zimtsterne / macarons / turrón / amaretti; torrone",
    "gluten nuts": "200 g Müsli; Knuspermüsli / granola; muesli",
    "gluten": "Frühlingsrollen; Falafel / gyoza; hot dogs; spring rolls; samosas / taboulé / churros / involtini primavera / loempia's; cornflakes; "
              "mac and cheese; fish and chips; nems; petits-beurre; "
              "polvorones; mantecados; salmorejo; bruschetta; crostini; pepernoten; kruidnoten; ontbijtkoek; frikandel; kaassaus",
    "gluten fish": "Fischstäbchen / fish fingers / bâtonnets de poisson / palitos de pescado / bastoncini di pesce / vissticks; "
                   "kibbeling / varitas de merluza",
    "eggs mustard": "Mayonnaise; Remoulade; 2 EL Mayo / mayonnaise; tartar sauce; coleslaw / aïoli; sauce tartare / mayonesa; "
                    "alioli / maionese / Fleischsalat; fritessaus; knoflooksaus; salsa rosa",
    "eggs milk fish mustard": "Caesar-Dressing; Caesar salad / salade César",
    "mustard sulphites": "Vinaigrette / vinaigrette / vinagreta",
    "gluten soy": "Sojasoße; Teriyakisoße; Hoisinsoße; Ponzu / soy sauce; oyster sauce / sauce soja / salsa de soja / salsa di soia / sojasaus",
    "molluscs gluten soy": "Austernsauce / oyster sauce / sauce d'huître / salsa de ostras / salsa di ostriche / oestersaus",
    "gluten soy sesame": "Hoisinsoße",
    "milk nuts": "Pesto; Nutella; Nuss-Nougat-Creme / pesto rosso",
    "milk": "Tzatziki; Zaziki; Raita; Karamellsoße; Raclette; Kartoffelgratin / toffee / gratin dauphinois; tartiflette / budino / vla; hagelslag; "
            "rijstepap met melk",
    "milk soy": "Zartbitterschokolade; Schokolade / dark chocolate / chocolat noir / chocolate / cioccolato fondente / pure chocolade; Nutella",
    "peanuts soy": "Satésoße; Erdnusssoße / satay sauce / satésaus",
    "gluten celery": "Bratensoße / gravy",
    "celery": (
        "500 ml Gemüsebrühe; Brühe; Hühnerbrühe; 1 Brühwürfel; Suppengrün; Bolognesesoße / vegetable stock; 1 stock cube; chicken broth / "
        "bouillon de légumes; 1 cube de bouillon / caldo de verduras; 1 pastilla de caldo / brodo vegetale; brodo di pollo; fond de veau / "
        "groentebouillon; 1 bouillonblokje"),
    "celery nuts eggs": "Waldorfsalat",
    "fish crustaceans eggs gluten soy": "Surimi",
    "fish crustaceans molluscs shellfish": "Bouillabaisse",
    "fish soy": "Sushi",
    "eggs": "bread pudding / biscuits à la cuillère / tortilla francesa; ensaladilla rusa / insalata russa / huzarensalade; nasi goreng",
    "eggs fish": "vitello tonnato",
    "fish": "bagna cauda",
    "gluten fish molluscs": "fritto misto",
    "nuts": "salsa romesco",
    "crustaceans": "kroepoek; Krupuk; prawn crackers",
    "gluten sulphites": "gazpacho",
    "sesame": "Baba Ganoush; Hummus; Tahini",
}
# only the name of a dish in it: tools, spices, cooking words
HARMLESS = (
    "Mit der Spätzlepresse ins Wasser drücken.; Das Waffeleisen fetten.; In eine Quicheform geben.; Die Muffinform fetten.; Küchenmaschine; "
    "Küchengerät; Fleisch überbrühen.; Mit Wasser aufbrühen.; 1 TL Lebkuchengewürz; Pizzagewürz; Backform; Tortenplatte; Schloss; Klosterwasser / "
    "Line a muffin tin.; Use a cookie cutter.; Grease a pie dish.; an ice cream scoop; tart apples; pumpkin pie spice / "
    "Porter à petit bouillon.; Laisser bouillonner.; Verser dans un moule à cake.; Prendre un moule à tarte.; "
    "choux rouges; éclaircir; chou roux; papier gaufré; riz à sushi / "
    "Reiswaffeln; 200 g Sushireis; Paellareis; Muffinbleche; Crêpeplatte; rijstwafels / wafer-thin slices; 1 botte de ciboulette; "
    "Ciseler la ciboulette.; semi tosti; pudina leaves; Sushi-Reis; "
    "a nugget of ginger; a trifle more / pies de cerdo; arroz para paella / riso per sushi / Recept printen.; "
    "agua caliente / forno caldo / Vet de muffinvorm in.; koekkruiden")


def parts(text):
    return [p.strip() for p in text.replace(" / ", "; ").split(";")]


class Dishes(unittest.TestCase):
    def test_every_usual_allergen_of_a_dish_counts(self):
        missing = [(line, key, how) for keys, text in USUAL.items() for line in parts(text) for key in keys.split()
                   for how, found in (("line", allergens.GROUPS[key].hits(line)), ("step", allergens.GROUPS[key].in_step("Dazu %s servieren." % line)))
                   if not found]
        self.assertEqual(missing, [])

    def test_every_word_of_the_table_is_found(self):
        # none is hidden by an exclusion of its group, and each is folded
        for keys, words in allergen_dishes.DISHES:
            for word in words.replace("=", "").split("|"):
                self.assertEqual(allergens.fold(word), word)
                self.assertEqual([k for k in keys.split() if not allergens.GROUPS[k].hits(word)], [], word)

    def test_tools_and_spices_do_not_count(self):
        found = [(line, k) for line in parts(HARMLESS) for k, g in allergens.GROUPS.items() if g.in_step(line)]
        self.assertEqual(found, [])

    def test_words_next_to_a_dish(self):
        for text, key in (("Press the sandwich together.", "gluten"), ("Cut the sandwich the long way.", "gluten"), ("200 g de boulgour", "gluten"),
                          ("Sauter dans le beurre les moules.", "molluscs"), ("Sauter dans le beurre les moules.", "milk")):
            self.assertTrue(allergens.GROUPS[key].in_step(text), (text, key))
        self.assertEqual([k for k, g in allergens.GROUPS.items() if g.hits("Baba Ganoush")], ["sesame"])

    def test_only_one_allergen_less(self):
        for line, key, other in (("Pizzateig", "milk", "gluten"), ("12 Lasagneplatten", "milk", "eggs"), ("Nuss-Nougat-Creme", "eggs", "nuts")):
            self.assertEqual((allergens.GROUPS[key].hits(line), allergens.GROUPS[other].hits(line)), (False, True), line)

    def test_the_butter_for_the_mould_counts(self):
        for step in ("Beurrer un moule.", "Beurrez le moule à cake.", "Beurrer les moules.", "Beurrer un moule à tarte."):
            self.assertEqual([k for k, g in allergens.GROUPS.items() if g.in_step(step)], ["milk"], step)

    def test_a_dish_is_no_missing_ingredient(self):
        # a pasted recipe is still read without any AI when a step only names the dish (review)
        for steps, listed in ((["Die Bolognese 30 Minuten köcheln."], ["500 g Tomaten"]), (["Die Pizza belegen."], ["500 g Mehl"]),
                              (["Klöße formen und braten."], ["500 g Hackfleisch"])):
            self.assertFalse(recipe_text._unlisted(steps, listed), steps)
        self.assertTrue(recipe_text._unlisted(["50 g Erdnüsse zerstoßen."], ["500 g Tomaten"]))

    def test_the_picture_check_asks_for_the_fish_itself(self):
        fish = [any(picture_order._animals({"title": "Bowl", "ingredients": [line]})) for line in ("200 g Sushireis", "100 ml Caesar-Dressing", "200 g Lachs")]
        self.assertEqual(fish, [False, False, True])

    def test_the_recipes_that_showed_the_gap(self):
        # 2026-12-23: only the side dish in the last step names the eggs
        for step in ("Währenddessen Beilagen wie Spätzle, Knödel oder Brot zubereiten.", "Dazu passen z. B. Bandnudeln, Spätzle, Reis."):
            self.assertEqual([k for k in ("gluten", "eggs") if allergens.GROUPS[k].in_step(step)], ["gluten", "eggs"])
