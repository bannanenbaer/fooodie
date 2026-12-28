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
# gaps found on 2026-12-24
GAPS = {
    "milk eggs gluten": "Kuchen; 1 Kuchenboden; Pflaumenkuchen / 200 g cake / gâteau / tarta; pastel de chocolate / torta / Börek",
    "eggs gluten": "4 Schnitzel; Backhendl; Backfisch / breading",
    "sesame gluten": "Burger; Cheeseburger / 4 burgers",
    "milk gluten": "Döner / kouign-amann / apple crumble",
    "celery": (
        "500 ml Gemüsebrühe; Brühe; Hühnerbrühe; 1 Brühwürfel; Suppengrün; Bolognesesoße / vegetable stock; 1 stock cube; chicken broth / "
        "bouillon de légumes; 1 cube de bouillon / caldo de verduras; 1 pastilla de caldo / brodo vegetale; brodo di pollo; fond de veau / "
        "groentebouillon; 1 bouillonblokje; 200 ml stock; seafood stock / 1 l caldo; caldo casero; caldo de huesos; 200 ml fondo / fondo di pesce / fumet"),
    "celery gluten": "Rotweinjus / die Jus",
    "mustard celery": "Nürnberger; 6 Nürnberger Rostbratwürstchen; Thüringer; Aufschnitt / cold cuts / charcuterie / embutidos / insaccati / vleeswaren",
    "mustard": "Honey Hot Sauce; piccalilli; Wasabi",
    "mustard sulphites eggs": "coleslaw",
    "sulphites mustard": "Krautsalat",
    "sulphites": "getrocknete Cranberries; Meerrettich; Backpflaumen; Korinthen / horseradish; prunes; currants / pruneaux; raifort / uvas pasas; "
                 "orejones / uvetta / rozijnen; mierikswortel",
    "mustard eggs": "Kartoffelsalat; Burgersauce / potato salad / ensalada de patatas",
    "nuts peanuts sulphites": "Studentenfutter / trail mix",
    "nuts sesame": "Dukkah", "gluten nuts eggs milk": "cassata", "nuts gluten": "ajo blanco", "nuts milk": "korma",
    "milk": "Aligot; Labneh; Ayran; Lassi / butter chicken / crème chantilly; petits-suisses / budino; vla; hagelslag; Tzatziki; Zaziki; Raita; "
            "Karamellsoße; Raclette; Kartoffelgratin / toffee / gratin dauphinois; tartiflette / rijstepap met melk",
    "soy": "Sprossen; Mungsprossen / bean sprouts / taugé",
    "fish milk": "brandade", "fish crustaceans": "Kimchi; Laksa; Tom Yum", "crustaceans fish molluscs": "zarzuela de pescado",
    "crustaceans molluscs": "seafood; Meeresfrüchte; mariscos / shellfish / fruits de mer; frutti di mare / zeevruchten",
    "peanuts fish": "Pad Thai",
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
    "red currants; blackcurrants; rice cakes; roe deer; al fondo; Apfel-Schnitzel; Brokkoli-Sprossen / "
    "agua caliente / forno caldo / Vet de muffinvorm in.; koekkruiden")


# 2026-12-23, ready-made products and seasonings: the short word on its own and in the usual compounds must warn …
COMPOUNDS = {
    "milk soy": "Dunkle Kuvertüre; Schoko-Drops; Zartbitterkuvertüre; Kuchenglasur; Schokoglasur; Schokodrops; "
                "Schokostreusel / white couverture / couverture noire / "
                "cobertura negra / copertura fondente / 200 g pure couverture",
    "celery": "400 ml Fond; Putenfond; Fond angießen; Bratenfond; Wildfond; Lammfond; Geflügelfond; Kalbsfond; Rindfleischfond; Fischfond; Soßenfond; "
              "Knochenbrühe; "
              "Demi-glace / veal stock; fish stock; bone broth / fond brun; le fond de veau; fonds de volaille; au fond de veau; "
              "dans le fond de veau; un fond de veau; fumet de poisson / "
              "fondo de ave; caldo de pescado / fondo bruno; fumetto di pesce / visfond; kalfsfond; visbouillon",
    "gluten celery": "Reh- oder Kalbssoße; Wildsauce; Jägersoße; dunkle Soße; "
                     "Kalbsjus / brown sauce / sauce brune / salsa de carne / sugo d'arrosto / bruine saus",
    "celery mustard": "4 Bratwürste; Currysoße; Curryketchup; Käsekrainer; Leberwurst; Fleischwurst; Currywurst; Wurstsalat; Wiener; "
                      "4 Wiener Würstchen; Frankfurter; Krakauer; Mettenden; "
                      "Lyoner; Leberkäse; "
                      "Salami; Sucuk; Curry; 1 EL Currypulver; Purple Curry; Hot Dog / pork sausages; pepperoni; kielbasa; curry powder / "
                      "saucisses de Strasbourg; saucisson sec; merguez; andouillette; boudin noir; poudre de curry / salchichas; chorizo; morcilla; "
                      "curry en polvo / "
                      "salsiccia; salame Milano; mortadella; würstel; curry in polvere / rookworst; knakworstjes; frikandel; kerriepoeder",
    "crustaceans shellfish celery mustard": "Thai-Currypaste; rote Currypaste; "
                                            "1 EL Currypaste (gelb) / red curry paste / pâte de curry / pasta de curry / pasta di curry / "
                                            "rode currypasta",
    "peanuts nuts sesame": "Mole; Mole (mexikanisches Gewürz); Mole-Soße / mole poblano / pollo con mole",
    "gluten": "Röstzwiebeln; 2 EL Röstzwiebel / crispy fried onions / oignons frits / cebolla crujiente / cipolle fritte / gebakken uitjes",
    "gluten soy": "Gochujang; 100 g Gochujang-Paste / Korean chili paste",
    "mustard": "BBQ-Soße; BBQ Sauce; Barbecuesauce; Gewürzgurken; Gewürzgurkenscheiben; 6 Cornichons; Salz-Dillgurken; Essiggurken; "
               "saure Gurken / barbecue sauce; gherkins; "
               "1 dill pickle; pickles; 1 pickle; 1 dill pickle for garnish; 1 pickle for the burger / "
               "sauce barbecue; cornichons / salsa barbacoa; pepinillos / salsa barbecue; cetriolini / barbecuesaus; "
               "augurken",
}
# … and what only holds its letters must not
LOOK_ALIKES = {
    "peanuts nuts sesame": "Guacamole; 200 g Guacamole; Kamole; guacamole / molecular / molejas",
    "celery": "Fondue; Fonduefleisch; Rinderfondue; Gemüsefondue; Fleischfondue; Käsefondue; Fondant; Rollfondant; Tortenfondant; Überbrühen; "
              "Gurkenfond / is fond of garlic; "
              "chocolate fondant; stockpot / fond de tarte; fonds d'artichauts; "
              ""
              "fromage fondu / a fuego lento hasta el fondo / nel fondo della padella / bodem",
    "milk soy": "Zuckerguss; Zuckerglasur; Puderzuckerglasur; Zitronenglasur; Glasur / sugar icing; "
                "ham glaze / glaçage au sucre / glaseado de azúcar / glassa di zucchero / "
                "suikerglazuur",
    "celery mustard": "Nürnberger Lebkuchen; Thüringer Klöße; keep some in stock; "
                      "Wiener Schnitzel; Wiener Grießler; Frankfurter Kranz; Wurstkraut; würzt; Peperoni; Curryblätter; Salamander / curry leaves; "
                      "peperoncini / feuilles de curry / "
                      "hojas de curry / peperoni rossi / kerrieblaadjes; patate; boter / salame al cioccolato",
    "crustaceans shellfish": "3 EL rote vegane Thai-Curry -Paste; vegane Currypaste; Currypulver; Tomatenpaste / vegan curry paste; tomato paste",
    "gluten": "Zwiebeln; geröstete Zwiebeln; rote Zwiebel / fried rice; onions / oignons / cebolla dorada / cipolla rossa / uien",
    "mustard": "Salatgurke; Gurke; Einlegegurken; Barbecue; Grillfleisch / cucumber; Pickle the onions.; Leave to pickle for 20 minutes.; "
               "barbecue / concombre / pepino / cetriolo / komkommer",
}


def parts(text):
    return [p.strip() for p in text.replace(" / ", "; ").split(";")]


class Dishes(unittest.TestCase):
    def test_every_usual_allergen_of_a_dish_counts(self):
        def missing(table):
            return [(line, key, how) for keys, text in table.items() for line in parts(text) for key in keys.split()
                    for how, found in (("line", allergens.GROUPS[key].hits(line)), ("step", allergens.GROUPS[key].in_step("Dazu %s servieren." % line)))
                    if not found]
        self.assertEqual(missing(USUAL), [])
        # the bare name of a dish is in a step what the recipe makes: just these
        cakes = {(line, key, "step") for line in ("Kuchen", "gâteau", "tarta", "torta") for key in ("milk", "eggs", "gluten")}
        self.assertEqual(set(missing(GAPS)), cakes | {
            (line, key, "step") for line, keys in (("pastel de chocolate", "eggs gluten"), ("4 Schnitzel", "eggs gluten"), ("Burger", "sesame gluten"),
                                                   ("4 burgers", "sesame gluten"), ("Honey Hot Sauce", "mustard")) for key in keys.split()})

    def test_every_word_of_the_table_is_found(self):
        # none is hidden by an exclusion of its group, and each is folded
        for keys, words in allergen_dishes.DISHES:
            for word in words.replace("=", "").split("|"):
                self.assertEqual(allergens.fold(word), word)
                self.assertEqual([k for k in keys.split() if not allergens.GROUPS[k].hits(word)], [], word)

    def test_a_line_and_the_same_words_for_something_else(self):
        for line, key, want in (
                ("1 beef stock pot", "celery", True), ("Use the large stock pot", "celery", False), ("1 sponge cake of 500 g", "eggs", True),
                ("1 cake of yeast", "eggs", False), ("50 g prunes", "sulphites", True),
                ("50 g de prunes séchées", "sulphites", True), ("1 cake of tofu", "soy", True), ("1 cake of tofu", "milk", False),
                ("500 g Pide", "gluten", True),
                ("1 lb hamburger buns", "sesame", True), ("Fill stock pot with water", "celery", False), ("Pasas", "sulphites", True),
                ("250 g frische Cranberries", "sulphites", False), ("50 g Cranberries", "sulphites", True), ("500 g hamburger meat", "gluten", False),
                ("4 Hamburger", "sesame", True), ("7 rape", "fish", False), ("100 g de pasas", "sulphites", True), ("2 Pide", "gluten", True),
                ("1 Stock Brokkoli", "celery", False)):
            self.assertEqual(allergens.GROUPS[key].hits(line), want, line)

    def test_tools_and_spices_do_not_count(self):
        found = [(line, k) for line in parts(HARMLESS) for k, g in allergens.GROUPS.items() if g.in_step(line)]
        self.assertEqual(found, [])

    def test_products_and_seasonings_warn(self):
        missing = [(line, key, how) for keys, text in COMPOUNDS.items() for line in parts(text) for key in keys.split()
                   for how, found in (("line", allergens.GROUPS[key].hits(line)), ("step", allergens.GROUPS[key].in_step("Dazu %s servieren." % line)))
                   if not found]
        self.assertEqual(missing, [])

    def test_what_only_holds_the_letters_does_not_warn(self):
        found = [(line, key) for keys, text in LOOK_ALIKES.items() for line in parts(text) for key in keys.split()
                 if allergens.GROUPS[key].hits(line) or allergens.GROUPS[key].in_step(line)]
        self.assertEqual(found, [])

    def test_the_bottom_and_the_stock_in_a_step(self):
        # (review: an exclusion for the bottom of a mould must not hide the stock)
        celery = allergens.GROUPS["celery"]
        for step in ("Mettre au fond de veau les légumes.", "Verser au fond de veau", "Couvrir le fond de volaille et laisser cuire.",
                     "Garnir le fond de veau de carottes.", "Mouiller avec le fond brun.", "Mouiller avec le fond de volailles.",
                     "Ajouter le fond de poulet.", "Ajouter le fond chaud.", "Ajouter le fond.", "Verser un fond de dinde.", "Arroser de votre fond maison.",
                     "Couvrir le fond et laisser cuire.", "Les fonds de volaille maison.", "Déglacer au fond.",
                     "Beurrer le fond d'agneau réduit.", "Racler les fonds blancs au tamis.", "Racler le fond brun.", "Mouiller à fond corsé.",
                     "Beurrer le fond de veau réduit.", "Racler le fond de volaille au tamis.", "50 cl de fond de votre choix", "50 cl de fond de moules",
                     "50 cl de fond du boucher", "50 cl de fond d'un poulet rôti", "Ajouter le fond du poulet.",
                     "Ajouter les fonds de l'agneau rôti.", "Verser le fond de cette cuisson", "Napper le fond et les côtes de porc.",
                     "Den Fond des Bratens angießen.", "Den Fond angießen.", "Mit Fond ablöschen."):
            self.assertTrue(celery.in_step(step), step)
            self.assertTrue(celery.hits(step), step)
        for step in ("Chemiser le fond du moule de papier.", "Étaler au fond du moule.", "dans le fond du plat", "au fond d'une casserole",
                     "Déposer les pommes dans le fond du moule.", "dans le fond d'un moule à tarte",
                     "Verser le caramel au fond du moule.", "Mélanger à fond.", "Mettre un fond d'eau dans la casserole.", "Gratter le fond",
                     "Beurrez le fond et les bords", "Couvrir le fond.", "Garnir le fond et les bords de pâte.", "Racler les fonds",
                     "Tapissez les fonds des moules de papier cuisson.", "Verser au fond de chaque verre.", "au fond de l'assiette",
                     "au fond de votre plat", "Mettre au fond des verrines",
                     "le fond de la casserole", "Mettre au fond d'une petite poêle", "Une casserole à fond épais"):
            self.assertFalse(celery.in_step(step), step)
        self.assertTrue(allergens.GROUPS["milk"].in_step("Beurrez le fond et les bords"))
        for key, step, hit in (("sulphites", "Con 50 g pasas.", True), ("sulphites", "Lo pasas por el colador", False), ("gluten", "Servir con 2 pide", True),
                               ("gluten", "Jedes Stück Kuchen mit Sahne servieren.", False), ("gluten", "Mit einem Stück Kuchen servieren.", True),
                               ("milk", "Add 200 g cake flour", False), ("gluten", "Add 200 g cake flour", True)):
            self.assertEqual(bool(allergens.GROUPS[key].in_step(step)), hit, step)
        for step in ("Mouiller avec un fond de moules.", "Déposer la farce au fond de la moule.", "Mettre le beurre au fond d'une moule.",
                     "Déposer le beurre au fond de chaque moule.", "Filtrer les fonds des moules et les ajouter à la sauce."):
            self.assertTrue(allergens.GROUPS["molluscs"].in_step(step), step)
        self.assertFalse(allergens.GROUPS["molluscs"].in_step("Verser le caramel au fond du moule."))
        # an allergy in one's own words
        for step, stock in (("ajouter le fond de poulet", True), ("ajouter le fond chaud", True), ("racler le fond de veau", True),
                            ("beurrer le fond d agneau", True), ("beurrer le fond", False)):
            self.assertEqual(allergens.word_in_step("fond", step), stock, step)

    def test_wiener_is_a_sausage_unless_it_names_something_else(self):
        for line in ("Wiener", "Wiener Würstchen", "2 Paar Wiener", "4 Wiener (oder Mettwürste)", "Wiener in Scheiben", "Würstchen Wiener Art"):
            for key in ("mustard", "celery"):
                self.assertTrue(allergens.GROUPS[key].hits(line), (line, key))
                self.assertTrue(allergens.GROUPS[key].in_step("%s zugeben." % line), (line, key))
        for line, own in (("200 g Wiener Grießler", "gluten"), ("Wiener Schnitzel", "gluten eggs"), ("Wiener Boden", "gluten eggs milk")):
            for find in ("hits", "in_step"):
                found = [k for k, g in allergens.GROUPS.items() if getattr(g, find)(line)]
                self.assertEqual(found, own.split() if own != "gluten eggs milk" else ["gluten", "milk", "eggs"], (line, find))

    def test_a_look_alike_keeps_its_own_allergens(self):
        for line, key in (("Käsefondue", "milk"), ("Wiener Schnitzel", "gluten"), ("Wiener Schnitzel", "eggs"), ("Frankfurter Kranz", "nuts"),
                          ("salame al cioccolato", "milk"), ("Schokoladenglasur", "soy"), ("Käsefondue mit Bratenfond", "celery")):
            self.assertTrue(allergens.GROUPS[key].hits(line), (line, key))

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
