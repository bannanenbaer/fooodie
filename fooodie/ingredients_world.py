# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Ingredient catalog for more languages (Spanish, French, Dutch, Italian) – like zutaten_en.py.

Each entry copies shop section, pack size and piece weight from the German entry it mirrors. Words only match as whole words;
plural forms are listed explicitly. Units, pack words and shop sections are written in the language of the request.
"""

from typing import Any

# common format per entry: (German catalogue key, words – the first is the display, plural or None, extras)
ES: list[tuple[str, str, str | None, dict[str, Any]]] = [
    ("zwiebel", "cebolla|cebollas|chalota|chalotas|cebolla blanca|cebollas blancas", "cebollas", {}),
    ("rote zwiebel", "cebolla morada|cebollas moradas|cebolla roja|cebollas rojas", "cebollas moradas", {}),
    ("frühlingszwiebel", "cebolleta|cebolletas|cebollino tierno", "cebolletas", {}),
    ("knoblauch", "ajo|ajos|diente de ajo|dientes de ajo|cabeza de ajo", "ajo", {}),
    ("kartoffel", "patata|patatas|papa|papas|patata nueva|patatas nuevas|boniato|boniatos", "patatas", {}),
    ("karotte", "zanahoria|zanahorias", "zanahorias", {}),
    ("tomate", "tomate|tomates|tomate cherry|tomates cherry|tomate pera|tomates pera", "tomates", {}),
    ("paprika", "pimiento|pimientos|pimiento rojo|pimientos rojos|pimiento verde|pimientos verdes|pimiento amarillo|"
                "pimientos amarillos|morrón|morrones", "pimientos", {}),
    ("zucchini", "calabacín|calabacines", "calabacines", {}),
    ("aubergine", "berenjena|berenjenas", "berenjenas", {}),
    ("gurke", "pepino|pepinos", "pepinos", {}),
    ("lauch", "puerro|puerros", "puerros", {}),
    ("sellerie", "apio|rama de apio|ramas de apio", None, {}),
    ("brokkoli", "brócoli|brécol", None, {}),
    ("blumenkohl", "coliflor|coliflores", "coliflores", {}),
    ("weißkohl", "repollo|col|col lombarda|lombarda", "repollos", {}),
    ("champignons", "champiñón|champiñones|setas|seta|hongos", None, {}),
    ("gewürzgurken", "pepinillo|pepinillos", "pepinillos", {}),
    ("spinat", "espinaca|espinacas|espinacas frescas", None, {}),
    ("salat", "lechuga|lechugas|rúcula|canónigos|ensalada verde|brotes tiernos", "lechugas", {}),
    ("kürbis", "calabaza|calabazas", "calabazas", {}),
    ("ingwer", "jengibre|jengibre fresco", None, {}),
    ("chili", "guindilla|guindillas|chile|chiles|jalapeño|jalapeños|cayena", "guindillas", {}),
    ("zitrone", "limón|limones|zumo de limón|jugo de limón", "limones", {}),
    ("limette", "lima|limas|zumo de lima", "limas", {}),
    ("apfel", "manzana|manzanas", "manzanas", {}),
    ("banane", "plátano|plátanos|banana|bananas", "plátanos", {}),
    ("avocado", "aguacate|aguacates", "aguacates", {}),
    ("petersilie", "perejil|cilantro|albahaca|eneldo|menta|hierbabuena|cebollino|tomillo fresco|romero fresco|salvia",
     "bunch", {}),
    ("radieschen", "rábano|rábanos", "rábanos", {}),
    ("mais", "maíz|maíz dulce", None, {}),
    ("tk-mais", "maíz congelado|maíz dulce congelado", None, {}),
    ("brot", "pan|barra de pan|barras de pan|pan de molde|panecillo|panecillos|pan de hamburguesa|tortilla de trigo|"
             "tortillas de trigo|pan de pita|pan naan", "panes", {}),
    ("hotdogbrötchen", "pan de perrito caliente|panes de perrito caliente|pan de hot dog|panes de hot dog|pan para hot dog|"
     "panes para hot dog|pan para perrito caliente|panes para perrito caliente|"
     "pan de hotdog|panes de hotdog|pan para hotdog|panes para hotdog|pan para hot-dog|panes para hot-dog|"
     "pan de perritos calientes|panes de perritos calientes|pan para perritos calientes|panes para perritos calientes|"
     "pan para perritos|panes para perritos",
     "panes de perrito caliente", {}),
    ("semmelbrösel", "pan rallado|panko", None, {}),
    ("milch", "leche|leche entera|leche semidesnatada|leche desnatada", None, {}),
    ("sahne", "nata|nata para cocinar|nata líquida|nata para montar|crema de leche|crema agria|crème fraîche", None, {}),
    ("butter", "mantequilla|mantequilla sin sal", None, {}),
    ("joghurt", "yogur|yogures|yogur natural|yogur griego", None, {}),
    ("frischkäse", "queso crema|queso para untar|queso fresco batido", None, {}),
    ("yufkateig", "masa de hojaldre|hojaldre|pasta filo|masa quebrada|masa de pizza", None, {}),
    ("ei", "huevo|huevos|huevo grande|huevos grandes", "huevos", {}),
    ("käse", "queso|queso rallado|queso manchego|queso gouda|queso emmental|cheddar", None, {}),
    ("mozzarella", "mozzarella|bola de mozzarella", None, {}),
    ("parmesan", "parmesano|queso parmesano|grana padano|pecorino", None, {}),
    ("feta", "queso feta|feta", None, {}),
    ("schinken", "jamón|jamón serrano|jamón cocido|beicon|bacon|panceta|chorizo|salchichón|lacón", None, {}),
    ("tofu", "tofu", None, {}),
    ("hefe", "levadura|levadura fresca|levadura seca|levadura de panadería", None, {}),
    ("hackfleisch", "carne picada|carne picada de ternera|carne picada mixta|carne picada de cerdo", None, {}),
    ("hähnchenbrust", "pechuga de pollo|pechugas de pollo|filete de pollo|filetes de pollo", "pechugas de pollo", {}),
    ("hähnchen", "pollo|muslos de pollo|muslo de pollo|contramuslos de pollo|alitas de pollo|pavo|pechuga de pavo", None, {}),
    ("rind", "ternera|carne de ternera|filete de ternera|filetes de ternera|carne de res|carne para guisar|solomillo", None, {}),
    ("schwein", "cerdo|carne de cerdo|lomo de cerdo|costillas de cerdo|chuletas de cerdo|solomillo de cerdo|panceta de cerdo", None, {}),
    ("wurst", "salchicha|salchichas|longaniza|butifarra", "salchichas", {}),
    ("lamm", "cordero|pierna de cordero|chuletas de cordero|pato|magret de pato", None, {}),
    ("lachs", "salmón|lomo de salmón|pescado|pescado blanco|merluza|bacalao|atún|gambas|langostinos|trucha|dorada|lubina", None, {}),
    ("nudeln", "pasta|espaguetis|macarrones|tallarines|fideos|lasaña|láminas de lasaña|ñoquis|penne|fusilli|tagliatelle", None, {}),
    ("reis", "arroz|arroz basmati|arroz jazmín|arroz redondo|arroz bomba|arroz integral|arroz largo", None, {"tbsp": 12}),
    ("couscous", "cuscús|bulgur|quinoa|lentejas|lentejas rojas", None, {"tbsp": 11}),
    ("gehackte tomaten", "tomate triturado|tomate troceado|tomate en conserva|tomates pelados|tomate natural triturado|"
                         "tomate frito", None, {}),
    ("tomatenmark", "concentrado de tomate|tomate concentrado|pasta de tomate", None, {}),
    ("grüne bohnen", "judías verdes|judía verde", None, {"canned": "judías verdes en lata"}),
    ("dosenbohnen", "judías verdes en lata", None, {"shown": "judías verdes"}),
    ("getrocknete tomaten", "tomates secos|tomate seco", None, {}),
    ("kidneybohnen", "alubias rojas|judías rojas|frijoles|alubias|garbanzos|judías blancas|alubias blancas", None, {}),
    ("kokosmilch", "leche de coco", None, {}),
    ("brühe", "caldo|caldo de pollo|caldo de verduras|caldo de carne|pastilla de caldo|pastillas de caldo|cubito de caldo|"
              "cubitos de caldo", None, {}),
    ("sojasauce", "salsa de soja|salsa de pescado|salsa de ostras|salsa picante|kétchup|ketchup|mostaza|mayonesa", None, {}),
    ("essig", "vinagre|vinagre de vino|vinagre balsámico|vinagre de manzana|vinagre de jerez", None, {}),
    ("honig", "miel|sirope de arce|mermelada", None, {}),
    ("salz", "sal|sal fina|sal gorda|sal en escamas", "sal", {}),
    ("pfeffer", "pimienta|pimienta negra|pimienta molida|pimienta blanca", "pimienta", {}),
    ("zucker", "azúcar|azúcar moreno|azúcar glas|azúcar blanco", None, {}),
    ("mehl", "harina|harina de trigo|harina de fuerza|maicena|harina de maíz", None, {}),
    ("öl", "aceite|aceite de girasol|aceite vegetal|aceite de oliva suave", "aceite", {}),
    ("olivenöl", "aceite de oliva|aceite de oliva virgen extra|aove", None, {}),
    ("sesamöl", "aceite de sésamo", None, {}),
    ("backpulver", "levadura química|polvo de hornear|bicarbonato|bicarbonato sódico|impulsor", None, {}),
    ("paprikapulver", "pimentón|pimentón dulce|pimentón picante|pimentón de la vera|paprika", "pimentón", {}),
    ("lorbeer", "hoja de laurel|hojas de laurel|laurel", "hojas de laurel", {}),
    ("nelken", "clavo|clavos|clavo de olor|clavos de olor", "clavos", {}),
    ("pfefferkörner", "pimienta en grano|granos de pimienta", None, {}),
    ("muskat", "nuez moscada", None, {}),
    ("curry", "curry|curry en polvo|comino|comino molido|canela|canela molida|orégano|orégano seco|tomillo|tomillo seco|"
              "romero|romero seco|cúrcuma|garam masala|cilantro molido|ajo en polvo|cebolla en polvo|especias|hierbas provenzales|"
              "jengibre molido|pimienta de cayena|guindilla en copos", None, {}),
    ("schokolade", "chocolate|chocolate negro|cacao|cacao en polvo|nueces|almendras|avellanas|piñones|anacardos|cacahuetes|"
                   "pipas de calabaza|semillas de girasol|sésamo|pasas|arándanos secos", None, {}),
    ("cornflakes", "copos de avena|avena|muesli|cereales|copos de maíz", None, {}),
    ("wein", "vino|vino blanco|vino tinto|cerveza|agua|zumo|zumo de naranja|zumo de manzana", None, {}),
    ("erbsen", "guisantes|guisantes congelados|verduras congeladas|frutos rojos congelados|patatas fritas congeladas|"
               "palitos de pescado", None, {}),
    ("backpapier", "papel de horno|papel de aluminio|film transparente|papel de cocina", None, {}),
]

FR: list[tuple[str, str, str | None, dict[str, Any]]] = [
    ("zwiebel", "oignon|oignons|échalote|échalotes|oignon jaune|oignons jaunes|oignon blanc|oignons blancs", "oignons", {}),
    ("rote zwiebel", "oignon rouge|oignons rouges", "oignons rouges", {}),
    ("frühlingszwiebel", "oignon nouveau|oignons nouveaux|cébette|cébettes|ciboule|ciboules", "oignons nouveaux", {}),
    ("knoblauch", "ail|gousse d ail|gousses d ail|tête d ail", "ail", {}),
    ("kartoffel", "pomme de terre|pommes de terre|patate|patates|patate douce|patates douces|pommes de terre grenaille",
     "pommes de terre", {}),
    ("karotte", "carotte|carottes", "carottes", {}),
    ("tomate", "tomate|tomates|tomate cerise|tomates cerises|tomates grappes", "tomates", {}),
    ("paprika", "poivron|poivrons|poivron rouge|poivrons rouges|poivron vert|poivrons verts|poivron jaune|poivrons jaunes",
     "poivrons", {}),
    ("zucchini", "courgette|courgettes", "courgettes", {}),
    ("aubergine", "aubergine|aubergines", "aubergines", {}),
    ("gurke", "concombre|concombres", "concombres", {}),
    ("lauch", "poireau|poireaux", "poireaux", {}),
    ("sellerie", "céleri|branche de céleri|branches de céleri|céleri-rave", None, {}),
    ("brokkoli", "brocoli|brocolis", "brocolis", {}),
    ("blumenkohl", "chou-fleur|choux-fleurs", "choux-fleurs", {}),
    ("weißkohl", "chou|chou blanc|chou rouge|chou vert|chou frisé", "choux", {}),
    ("champignons", "champignon|champignons|champignons de paris|cèpes", None, {}),
    ("gewürzgurken", "cornichon|cornichons", "cornichons", {}),
    ("spinat", "épinards|pousses d épinards|épinard", None, {}),
    ("salat", "salade|laitue|roquette|mâche|mesclun|salade verte", "salades", {}),
    ("kürbis", "potiron|potirons|courge|courges|butternut|citrouille", "potirons", {}),
    ("ingwer", "gingembre|gingembre frais", None, {}),
    ("chili", "piment|piments|piment rouge|piment vert|jalapeño|jalapeños|piment d espelette", "piments", {}),
    ("zitrone", "citron|citrons|jus de citron", "citrons", {}),
    ("limette", "citron vert|citrons verts|jus de citron vert", "citrons verts", {}),
    ("apfel", "pomme|pommes", "pommes", {}),
    ("banane", "banane|bananes", "bananes", {}),
    ("avocado", "avocat|avocats", "avocats", {}),
    ("petersilie", "persil|coriandre|basilic|aneth|menthe|ciboulette|thym frais|romarin frais|sauge|estragon|persil plat",
     "bunch", {}),
    ("radieschen", "radis", "radis", {}),
    ("mais", "maïs|maïs doux", None, {}),
    ("tk-mais", "maïs surgelé|maïs doux surgelé", None, {}),
    ("brot", "pain|pains|baguette|baguettes|pain de mie|petit pain|petits pains|pains burger|tortilla|tortillas|wraps|pain pita|naan",
     "pains", {}),
    ("hotdogbrötchen", "pain à hot-dog|pains à hot-dog|pain à hot dog|pains à hot dog|pain hot-dog|pains hot-dog|pain hot dog|"
     "pains hot dog", "pains à hot-dog", {}),
    ("semmelbrösel", "chapelure|panko", None, {}),
    ("milch", "lait|lait entier|lait demi-écrémé|lait écrémé", None, {}),
    ("sahne", "crème|crème fraîche|crème liquide|crème entière|crème épaisse|crème fleurette|crème fraîche épaisse", None, {}),
    ("butter", "beurre|beurre doux|beurre demi-sel", None, {}),
    ("joghurt", "yaourt|yaourts|yaourt nature|yaourt grec|yogourt", None, {}),
    ("frischkäse", "fromage frais|fromage à tartiner|cream cheese|carré frais", None, {}),
    ("yufkateig", "pâte feuilletée|pâte brisée|pâte filo|feuilles de brick|pâte à pizza", None, {}),
    ("ei", "œuf|œufs|oeuf|oeufs|gros œuf|gros œufs", "œufs", {}),
    ("käse", "fromage|fromage râpé|emmental|gruyère|comté|cheddar", None, {}),
    ("mozzarella", "mozzarella|boule de mozzarella", None, {}),
    ("parmesan", "parmesan|parmigiano|grana padano|pecorino", None, {}),
    ("feta", "feta", None, {}),
    ("schinken", "jambon|lardons|bacon|pancetta|chorizo|jambon cru|jambon blanc|saucisson", None, {}),
    ("tofu", "tofu", None, {}),
    ("hefe", "levure de boulanger|levure fraîche|levure sèche", None, {}),
    ("hackfleisch", "viande hachée|bœuf haché|boeuf haché|steak haché|chair à saucisse|porc haché", None, {}),
    ("hähnchenbrust", "blanc de poulet|blancs de poulet|filet de poulet|filets de poulet|escalope de poulet|escalopes de poulet",
     "blancs de poulet", {}),
    ("hähnchen", "poulet|cuisses de poulet|cuisse de poulet|hauts de cuisse|pilons de poulet|dinde|escalope de dinde", None, {}),
    ("rind", "bœuf|boeuf|viande de bœuf|bourguignon|steak|steaks|entrecôte|rumsteck|paleron", None, {}),
    ("schwein", "porc|échine de porc|côtes de porc|côte de porc|filet mignon|poitrine de porc|rôti de porc", None, {}),
    ("wurst", "saucisse|saucisses|chipolatas|merguez|knacks", "saucisses", {}),
    ("lamm", "agneau|gigot d agneau|côtelettes d agneau|canard|magret de canard", None, {}),
    ("lachs", "saumon|pavé de saumon|pavés de saumon|poisson|poisson blanc|cabillaud|colin|thon|crevettes|truite|lieu", None, {}),
    ("nudeln", "pâtes|spaghetti|penne|tagliatelles|coquillettes|macaroni|lasagnes|feuilles de lasagne|gnocchis|nouilles|fusilli",
     None, {}),
    ("reis", "riz|riz basmati|riz thaï|riz rond|riz arborio|riz long|riz complet", None, {"tbsp": 12}),
    ("couscous", "semoule|couscous|boulgour|quinoa|lentilles|lentilles corail|lentilles vertes", None, {"tbsp": 11}),
    ("gehackte tomaten", "tomates concassées|tomates pelées|coulis de tomate|purée de tomates|tomates en conserve|passata", None, {}),
    ("tomatenmark", "concentré de tomate|double concentré de tomate", None, {}),
    ("grüne bohnen", "haricots verts", None, {"canned": "haricots verts en boîte"}),
    ("dosenbohnen", "haricots verts en boîte", None, {"shown": "haricots verts"}),
    ("getrocknete tomaten", "tomates séchées|tomate séchée", None, {}),
    ("kidneybohnen", "haricots rouges|haricots blancs|haricots noirs|pois chiches|flageolets|haricots", None, {}),
    ("kokosmilch", "lait de coco", None, {}),
    ("brühe", "bouillon|bouillon de volaille|bouillon de légumes|bouillon de bœuf|cube de bouillon|cubes de bouillon|fond de veau|"
              "bouillon cube", None, {}),
    ("sojasauce", "sauce soja|sauce poisson|sauce huître|sauce piquante|ketchup|moutarde|moutarde de dijon|mayonnaise", None, {}),
    ("essig", "vinaigre|vinaigre balsamique|vinaigre de vin|vinaigre de cidre|vinaigre blanc", None, {}),
    ("honig", "miel|sirop d érable|confiture", None, {}),
    ("salz", "sel|sel fin|gros sel|fleur de sel", "sel", {}),
    ("pfeffer", "poivre|poivre noir|poivre moulu|poivre blanc", "poivre", {}),
    ("zucker", "sucre|sucre en poudre|sucre roux|sucre glace|cassonade|sucre vanillé", None, {}),
    ("mehl", "farine|farine de blé|maïzena|fécule de maïs|fécule", None, {}),
    ("öl", "huile|huile de tournesol|huile végétale|huile neutre|huile de colza", "huile", {}),
    ("olivenöl", "huile d olive|huile d olive vierge extra", None, {}),
    ("sesamöl", "huile de sésame", None, {}),
    ("backpulver", "levure chimique|bicarbonate|bicarbonate de soude|poudre à lever", None, {}),
    ("paprikapulver", "paprika moulu|paprika fumé|paprika doux|paprika", "paprika", {}),
    ("lorbeer", "feuille de laurier|feuilles de laurier|laurier", "feuilles de laurier", {}),
    ("nelken", "clou de girofle|clous de girofle", "clous de girofle", {}),
    ("pfefferkörner", "poivre en grains|grains de poivre", None, {}),
    ("muskat", "noix de muscade|muscade", None, {}),
    ("curry", "curry|curry en poudre|cumin|cumin moulu|cannelle|origan|thym|thym séché|romarin|curcuma|garam masala|"
              "coriandre moulue|ail en poudre|herbes de provence|gingembre moulu|piment de cayenne|piment en poudre|épices|"
              "quatre-épices|ras el hanout", None, {}),
    ("schokolade", "chocolat|chocolat noir|chocolat pâtissier|cacao|cacao en poudre|noix|amandes|noisettes|pignons|noix de cajou|"
                   "cacahuètes|graines de courge|graines de tournesol|graines de sésame|raisins secs|cranberries", None, {}),
    ("cornflakes", "flocons d avoine|avoine|muesli|céréales|corn flakes", None, {}),
    ("wein", "vin|vin blanc|vin rouge|bière|eau|jus|jus d orange|jus de pomme", None, {}),
    ("erbsen", "petits pois|petits pois surgelés|légumes surgelés|fruits rouges surgelés|frites|bâtonnets de poisson", None, {}),
    ("backpapier", "papier sulfurisé|papier cuisson|papier aluminium|film alimentaire|essuie-tout", None, {}),
]

NL: list[tuple[str, str, str | None, dict[str, Any]]] = [
    ("zwiebel", "ui|uien|sjalot|sjalotten|gele ui|gele uien|witte ui|witte uien", "uien", {}),
    ("rote zwiebel", "rode ui|rode uien", "rode uien", {}),
    ("frühlingszwiebel", "lente-ui|lente-uien|bosui|bosuitjes|lenteui|lenteuitjes", "lente-uien", {}),
    ("knoblauch", "knoflook|teentje knoflook|teentjes knoflook|teen knoflook|tenen knoflook|knoflookteen|knoflookteentjes", "knoflook", {}),
    ("kartoffel", "aardappel|aardappelen|aardappels|krieltjes|zoete aardappel|zoete aardappelen|vastkokende aardappelen",
     "aardappelen", {}),
    ("karotte", "wortel|wortels|winterpeen|peen|worteltjes", "wortels", {}),
    ("tomate", "tomaat|tomaten|cherrytomaat|cherrytomaten|trostomaten|snoeptomaten", "tomaten", {}),
    ("paprika", "paprika|paprika's|paprikas|rode paprika|rode paprika's|groene paprika|gele paprika", "paprika's", {}),
    ("zucchini", "courgette|courgettes", "courgettes", {}),
    ("aubergine", "aubergine|aubergines", "aubergines", {}),
    ("gurke", "komkommer|komkommers", "komkommers", {}),
    ("lauch", "prei|preien", "preien", {}),
    ("sellerie", "selderij|bleekselderij|stengel bleekselderij|stengels bleekselderij|knolselderij", None, {}),
    ("brokkoli", "broccoli", None, {}),
    ("blumenkohl", "bloemkool|bloemkolen", "bloemkolen", {}),
    ("weißkohl", "kool|witte kool|rode kool|savooiekool|spitskool", "kolen", {}),
    ("champignons", "champignon|champignons|kastanjechampignons|paddenstoelen", None, {}),
    ("gewürzgurken", "augurk|augurken|augurkjes", "augurken", {}),
    ("spinat", "spinazie|babyspinazie|verse spinazie", None, {}),
    ("salat", "sla|ijsbergsla|rucola|veldsla|slamix|kropsla", "krop sla", {}),
    ("kürbis", "pompoen|pompoenen|flespompoen", "pompoenen", {}),
    ("ingwer", "gember|verse gember", None, {}),
    ("chili", "chilipeper|chilipepers|rode peper|rode pepers|groene peper|jalapeño|jalapeños|peper rood", "chilipepers", {}),
    ("zitrone", "citroen|citroenen|citroensap", "citroenen", {}),
    ("limette", "limoen|limoenen|limoensap", "limoenen", {}),
    ("apfel", "appel|appels", "appels", {}),
    ("banane", "banaan|bananen", "bananen", {}),
    ("avocado", "avocado|avocado's", "avocado's", {}),
    ("petersilie", "peterselie|koriander|basilicum|dille|munt|bieslook|verse tijm|verse rozemarijn|salie|dragon|platte peterselie",
     "bunch", {}),
    ("radieschen", "radijs|radijsjes", "bos radijsjes", {}),
    ("mais", "maïs|maïskorrels", None, {}),
    ("tk-mais", "diepvriesmaïs|diepvries maïs", None, {}),
    ("brot", "brood|broden|stokbrood|stokbroden|boterham|bolletje|bolletjes|hamburgerbroodjes|broodje|broodjes|wraps|tortilla's|pitabroodjes|naan",
     "broden", {}),
    ("hotdogbrötchen", "hotdogbroodje|hotdogbroodjes|hotdog-broodje|hotdog-broodjes|hotdog broodje|hotdog broodjes|"
     "hot dog broodje|hot dog broodjes", "hotdogbroodjes", {}),
    ("semmelbrösel", "paneermeel|panko", None, {}),
    ("milch", "melk|volle melk|halfvolle melk|magere melk", None, {}),
    ("sahne", "room|slagroom|kookroom|zure room|crème fraîche|creme fraiche", None, {}),
    ("butter", "boter|ongezouten boter|roomboter", None, {}),
    ("joghurt", "yoghurt|griekse yoghurt|volle yoghurt|magere yoghurt", None, {}),
    ("frischkäse", "roomkaas|smeerkaas|verse kaas", None, {}),
    ("yufkateig", "bladerdeeg|filodeeg|kruimeldeeg|pizzadeeg", None, {}),
    ("ei", "ei|eieren|groot ei|grote eieren", "eieren", {}),
    ("käse", "kaas|geraspte kaas|jonge kaas|belegen kaas|oude kaas|goudse kaas|cheddar", None, {}),
    ("mozzarella", "mozzarella|bolletje mozzarella", None, {}),
    ("parmesan", "parmezaanse kaas|parmezaan|parmigiano|grana padano|pecorino", None, {}),
    ("feta", "feta|fetakaas", None, {}),
    ("schinken", "ham|spek|spekjes|ontbijtspek|pancetta|chorizo|rauwe ham|gekookte ham|salami", None, {}),
    ("tofu", "tofu", None, {}),
    ("hefe", "gist|gedroogde gist|verse gist", None, {}),
    ("hackfleisch", "gehakt|rundergehakt|half-om-half gehakt|varkensgehakt|kipgehakt", None, {}),
    ("hähnchenbrust", "kipfilet|kipfilets|kippenborst|kippenborsten", "kipfilets", {}),
    ("hähnchen", "kip|kippendijen|kippendijfilet|kippenpoten|drumsticks|kalkoen|kalkoenfilet", None, {}),
    ("rind", "rundvlees|runderlappen|riblappen|biefstuk|biefstukken|sukadelappen|stoofvlees|entrecote", None, {}),
    ("schwein", "varkensvlees|varkenshaas|karbonade|karbonades|speklappen|procureur|varkensfilet", None, {}),
    ("wurst", "worst|worstjes|rookworst|braadworst|knakworst|knakworstjes", "worstjes", {}),
    ("lamm", "lamsvlees|lamsbout|lamskoteletten|eend|eendenborst", None, {}),
    ("lachs", "zalm|zalmfilet|zalmfilets|vis|witvis|kabeljauw|koolvis|tonijn|garnalen|forel|pangasius", None, {}),
    ("nudeln", "pasta|spaghetti|penne|macaroni|tagliatelle|lasagnebladen|gnocchi|noedels|mie|eiermie|fusilli", None, {}),
    ("reis", "rijst|basmatirijst|zilvervliesrijst|pandanrijst|risottorijst|witte rijst", None, {"tbsp": 12}),
    ("couscous", "couscous|bulgur|quinoa|linzen|rode linzen", None, {"tbsp": 11}),
    ("gehackte tomaten", "tomatenblokjes|gepelde tomaten|tomaten uit blik|passata|gezeefde tomaten|tomatenpassata", None, {}),
    ("tomatenmark", "tomatenpuree", None, {}),
    ("grüne bohnen", "sperziebonen|snijbonen", None, {"canned": "sperziebonen uit blik"}),
    ("dosenbohnen", "sperziebonen uit blik", None, {"shown": "sperziebonen"}),
    ("getrocknete tomaten", "zongedroogde tomaten|gedroogde tomaten|zongedroogde tomaat", None, {}),
    ("kidneybohnen", "kidneybonen|bruine bonen|witte bonen|zwarte bonen|kikkererwten|bonen", None, {}),
    ("kokosmilch", "kokosmelk", None, {}),
    ("brühe", "bouillon|kippenbouillon|groentebouillon|runderbouillon|bouillonblokje|bouillonblokjes|bouillontablet|fond", None, {}),
    ("sojasauce", "sojasaus|ketjap|vissaus|oestersaus|sambal|ketchup|mosterd|mayonaise|chilisaus", None, {}),
    ("essig", "azijn|balsamicoazijn|witte wijnazijn|appelazijn", None, {}),
    ("honig", "honing|ahornsiroop|jam", None, {}),
    ("salz", "zout|zeezout", "zout", {}),
    ("pfeffer", "peper|zwarte peper|gemalen peper|witte peper", "peper", {}),
    ("zucker", "suiker|kristalsuiker|basterdsuiker|poedersuiker|rietsuiker", None, {}),
    ("mehl", "bloem|tarwebloem|zelfrijzend bakmeel|maïzena|maizena|meel", None, {}),
    ("öl", "olie|zonnebloemolie|plantaardige olie|arachideolie|frituurolie", "olie", {}),
    ("olivenöl", "olijfolie|extra vierge olijfolie", None, {}),
    ("sesamöl", "sesamolie", None, {}),
    ("backpulver", "bakpoeder|baking soda|zuiveringszout", None, {}),
    ("paprikapulver", "paprikapoeder|gerookt paprikapoeder", "paprikapoeder", {}),
    ("lorbeer", "laurierblad|laurierblaadjes|laurier", "laurierblaadjes", {}),
    ("nelken", "kruidnagel|kruidnagels|kruidnagelen", "kruidnagels", {}),
    ("pfefferkörner", "peperkorrels|zwarte peperkorrels", None, {}),
    ("muskat", "nootmuskaat", None, {}),
    ("curry", "kerriepoeder|kerrie|komijn|komijnzaad|kaneel|oregano|gedroogde oregano|tijm|gedroogde tijm|rozemarijn|kurkuma|"
              "garam masala|korianderpoeder|knoflookpoeder|uienpoeder|italiaanse kruiden|gemberpoeder|cayennepeper|chilivlokken|"
              "kruiden|specerijen|ras el hanout", None, {}),
    ("schokolade", "chocolade|pure chocolade|cacao|cacaopoeder|noten|walnoten|amandelen|hazelnoten|pijnboompitten|cashewnoten|"
                   "pinda's|pompoenpitten|zonnebloempitten|sesamzaad|rozijnen|cranberry's", None, {}),
    ("cornflakes", "havermout|muesli|cornflakes|ontbijtgranen", None, {}),
    ("wein", "wijn|witte wijn|rode wijn|bier|water|sap|sinaasappelsap|appelsap", None, {}),
    ("erbsen", "erwten|doperwten|diepvriesgroenten|diepvriesfruit|patat|friet|vissticks", None, {}),
    ("backpapier", "bakpapier|aluminiumfolie|vershoudfolie|keukenpapier", None, {}),
]

IT: list[tuple[str, str, str | None, dict[str, Any]]] = [
    ("zwiebel", "cipolla|cipolle|scalogno|scalogni|cipolla bianca|cipolle bianche|cipolla dorata|cipolle dorate", "cipolle", {}),
    ("rote zwiebel", "cipolla rossa|cipolle rosse|cipolla di tropea|cipolle di tropea", "cipolle rosse", {}),
    ("frühlingszwiebel", "cipollotto|cipollotti|cipolla novella|cipolle novelle", "cipollotti", {}),
    ("knoblauch", "aglio|spicchio d aglio|spicchi d aglio|testa d aglio", "aglio", {}),
    ("kartoffel", "patata|patate|patate novelle|patata dolce|patate dolci", "patate", {}),
    ("karotte", "carota|carote", "carote", {}),
    ("tomate", "pomodoro|pomodori|pomodorino|pomodorini|pomodori ramati|pomodori ciliegini|datterini", "pomodori", {}),
    ("paprika", "peperone|peperoni|peperone rosso|peperoni rossi|peperone giallo|peperoni gialli|peperone verde|peperoni verdi",
     "peperoni", {}),
    ("zucchini", "zucchina|zucchine|zucchino|zucchini", "zucchine", {}),
    ("aubergine", "melanzana|melanzane", "melanzane", {}),
    ("gurke", "cetriolo|cetrioli", "cetrioli", {}),
    ("lauch", "porro|porri", "porri", {}),
    ("sellerie", "sedano|costa di sedano|coste di sedano|sedano rapa", None, {}),
    ("brokkoli", "broccolo|broccoli", "broccoli", {}),
    ("blumenkohl", "cavolfiore|cavolfiori", "cavolfiori", {}),
    ("weißkohl", "cavolo|cavolo cappuccio|cavolo rosso|verza|cavolo nero", "cavoli", {}),
    ("champignons", "fungo|funghi|champignon|funghi champignon|funghi porcini|porcini", None, {}),
    ("gewürzgurken", "cetriolino|cetriolini|cetriolini sott aceto", "cetriolini", {}),
    ("spinat", "spinaci|spinaci freschi|spinacini", None, {}),
    ("salat", "insalata|lattuga|rucola|valeriana|songino|insalata mista|iceberg", "cespi di insalata", {}),
    ("kürbis", "zucca|zucche", "zucche", {}),
    ("ingwer", "zenzero|zenzero fresco", None, {}),
    ("chili", "peperoncino|peperoncini|peperoncino fresco|jalapeño|jalapeños", "peperoncini", {}),
    ("zitrone", "limone|limoni|succo di limone", "limoni", {}),
    ("limette", "lime", "lime", {}),
    ("apfel", "mela|mele", "mele", {}),
    ("banane", "banana|banane", "banane", {}),
    ("avocado", "avocado", "avocado", {}),
    ("petersilie", "prezzemolo|coriandolo|basilico|aneto|menta|erba cipollina|timo fresco|rosmarino fresco|salvia|dragoncello",
     "bunch", {}),
    ("radieschen", "ravanello|ravanelli", "ravanelli", {}),
    ("mais", "mais|mais dolce", None, {}),
    ("tk-mais", "mais surgelato|mais dolce surgelato", None, {}),
    ("brot", "pane|pani|baguette|pancarré|pan carré|panino|panini|panini per hamburger|piadina|piadine|tortilla|tortillas|pane arabo|naan",
     "pani", {}),
    ("hotdogbrötchen", "panino per hot dog|panini per hot dog|pane per hot dog|panini hot dog", "panini per hot dog", {}),
    ("semmelbrösel", "pangrattato|pane grattugiato|panko", None, {}),
    ("milch", "latte|latte intero|latte parzialmente scremato|latte scremato", None, {}),
    ("sahne", "panna|panna fresca|panna da cucina|panna liquida|panna acida|crème fraîche", None, {}),
    ("butter", "burro|burro morbido", None, {}),
    ("joghurt", "yogurt|yogurt bianco|yogurt greco", None, {}),
    ("frischkäse", "formaggio spalmabile|formaggio fresco spalmabile|robiola|philadelphia", None, {}),
    ("yufkateig", "pasta sfoglia|pasta brisé|pasta fillo|pasta frolla|pasta per pizza|impasto per pizza", None, {}),
    ("ei", "uovo|uova|uovo grande|uova grandi", "uova", {}),
    ("käse", "formaggio|formaggio grattugiato|emmental|fontina|provola|scamorza|cheddar", None, {}),
    ("mozzarella", "mozzarella|mozzarelle|fior di latte|mozzarella di bufala|burrata", None, {}),
    ("parmesan", "parmigiano|parmigiano reggiano|grana padano|grana|pecorino|pecorino romano", None, {}),
    ("feta", "feta", None, {}),
    ("schinken", "prosciutto|prosciutto crudo|prosciutto cotto|pancetta|guanciale|speck|salame|chorizo|bacon", None, {}),
    ("tofu", "tofu", None, {}),
    ("hefe", "lievito di birra|lievito di birra secco|lievito fresco", None, {}),
    ("hackfleisch", "carne macinata|macinato|macinato di manzo|macinato misto|carne trita|salsiccia sbriciolata", None, {}),
    ("hähnchenbrust", "petto di pollo|petti di pollo|filetto di pollo|filetti di pollo|fesa di pollo", "petti di pollo", {}),
    ("hähnchen", "pollo|cosce di pollo|coscia di pollo|sovracosce di pollo|fusi di pollo|tacchino|fesa di tacchino", None, {}),
    ("rind", "manzo|carne di manzo|spezzatino|bistecca|bistecche|fettine di manzo|polpa di manzo|vitello|fesa di vitello", None, {}),
    ("schwein", "maiale|carne di maiale|lonza|braciole di maiale|costine di maiale|filetto di maiale|arista", None, {}),
    ("wurst", "salsiccia|salsicce|würstel|wurstel", "salsicce", {}),
    ("lamm", "agnello|cosciotto d agnello|costolette d agnello|anatra|petto d anatra", None, {}),
    ("lachs", "salmone|filetto di salmone|filetti di salmone|pesce|merluzzo|baccalà|tonno|gamberi|gamberetti|trota|orata|branzino|"
              "acciughe|alici", None, {}),
    ("nudeln", "pasta|spaghetti|penne|fusilli|rigatoni|tagliatelle|linguine|farfalle|maccheroni|lasagne|sfoglie per lasagne|"
               "gnocchi|tortellini|pasta all uovo|orecchiette|paccheri|tagliolini", None, {}),
    ("reis", "riso|riso basmati|riso carnaroli|riso arborio|riso venere|riso integrale|riso parboiled", None, {"tbsp": 12}),
    ("couscous", "cous cous|couscous|bulgur|quinoa|lenticchie|lenticchie rosse|farro|orzo perlato", None, {"tbsp": 11}),
    ("gehackte tomaten", "polpa di pomodoro|pomodori pelati|passata di pomodoro|passata|pelati|pomodori in scatola", None, {}),
    ("tomatenmark", "concentrato di pomodoro|doppio concentrato di pomodoro", None, {}),
    ("grüne bohnen", "fagiolini", None, {"canned": "fagiolini in scatola"}),
    ("dosenbohnen", "fagiolini in scatola", None, {"shown": "fagiolini"}),
    ("getrocknete tomaten", "pomodori secchi|pomodoro secco", None, {}),
    ("kidneybohnen", "fagioli|fagioli rossi|fagioli borlotti|fagioli cannellini|fagioli neri|ceci", None, {}),
    ("kokosmilch", "latte di cocco", None, {}),
    ("brühe", "brodo|brodo vegetale|brodo di pollo|brodo di carne|dado|dadi|dado da brodo|dado vegetale|granulare", None, {}),
    ("sojasauce", "salsa di soia|salsa di pesce|salsa piccante|ketchup|senape|maionese", None, {}),
    ("essig", "aceto|aceto balsamico|aceto di vino|aceto di mele|aceto di vino bianco", None, {}),
    ("honig", "miele|sciroppo d acero|marmellata|confettura", None, {}),
    ("salz", "sale|sale fino|sale grosso", "sale", {}),
    ("pfeffer", "pepe|pepe nero|pepe macinato|pepe bianco", "pepe", {}),
    ("zucker", "zucchero|zucchero di canna|zucchero a velo|zucchero semolato|zucchero vanigliato", None, {}),
    ("mehl", "farina|farina 00|farina 0|farina di grano tenero|maizena|amido di mais|fecola di patate|semola", None, {}),
    ("öl", "olio|olio di semi|olio di girasole|olio di semi di arachide|olio vegetale", "olio", {}),
    ("olivenöl", "olio d oliva|olio extravergine d oliva|olio extravergine|olio evo", None, {}),
    ("sesamöl", "olio di sesamo", None, {}),
    ("backpulver", "lievito per dolci|lievito chimico|bicarbonato|bicarbonato di sodio|lievito istantaneo", None, {}),
    ("paprikapulver", "paprika in polvere|paprika|paprika dolce|paprika affumicata", "paprika", {}),
    ("lorbeer", "foglia di alloro|foglie di alloro|alloro", "foglie di alloro", {}),
    ("nelken", "chiodo di garofano|chiodi di garofano", "chiodi di garofano", {}),
    ("pfefferkörner", "pepe in grani|grani di pepe", None, {}),
    ("muskat", "noce moscata", None, {}),
    ("curry", "curry|curry in polvere|cumino|cumino in polvere|cannella|origano|origano secco|timo|timo secco|rosmarino|curcuma|"
              "garam masala|coriandolo in polvere|aglio in polvere|erbe aromatiche|zenzero in polvere|pepe di cayenna|"
              "peperoncino in polvere|peperoncino in fiocchi|spezie|noce moscata in polvere", None, {}),
    ("schokolade", "cioccolato|cioccolato fondente|cacao|cacao amaro|noci|mandorle|nocciole|pinoli|anacardi|arachidi|"
                   "semi di zucca|semi di girasole|semi di sesamo|uvetta|uva passa|mirtilli rossi secchi", None, {}),
    ("cornflakes", "fiocchi d avena|avena|muesli|cereali|corn flakes", None, {}),
    ("wein", "vino|vino bianco|vino rosso|birra|acqua|succo|succo d arancia|succo di mela", None, {}),
    ("erbsen", "piselli|piselli surgelati|verdure surgelate|frutti di bosco surgelati|patatine fritte|bastoncini di pesce", None, {}),
    ("backpapier", "carta forno|carta da forno|carta stagnola|alluminio|pellicola trasparente|carta assorbente", None, {}),
]

# units (word forms) -> (internal unit, factor); apply to all languages
UNITS = [
    # Spanish
    (r"cucharadas?|cdas?\.?|cucharada sopera", "EL", 1), (r"cucharaditas?|cdtas?\.?|cditas?\.?", "TL", 1),
    (r"pizcas?", "Prise", 1), (r"tazas?|vasos?", "Tasse", 1), (r"latas?|botes?", "Dose", 1), (r"tarros?", "Glas", 1),
    (r"paquetes?|sobres?|bolsas?|envases?", "Packung", 1), (r"manojos?|ramilletes?", "Bund", 1), (r"dientes?", "Zehe", 1),
    (r"rodajas?|lonchas?|rebanadas?", "Scheibe", 1), (r"ramitas?", "Zweig", 1), (r"unidades?|piezas?|uds?\.?", "Stück", 1),
    (r"hojas?", "Blatt", 1), (r"chorritos?|chorros?", "Schuss", 1), (r"puñados?", "Handvoll", 1), (r"pastillas?|cubitos?", "Würfel", 1),
    # French
    (r"cuill(?:è|e)res? (?:à|a) soupe|c\.? ?(?:à|a) ?s(?:oupe)?\.?|cas", "EL", 1),
    (r"cuill(?:è|e)res? (?:à|a) caf(?:é|e)|c\.? ?(?:à|a) ?c(?:af(?:é|e))?\.?|cac", "TL", 1),
    (r"pinc(?:é|e)es?", "Prise", 1), (r"tasses?|verres?", "Tasse", 1), (r"bo(?:î|i)tes?", "Dose", 1), (r"bocaux|bocal|pots?", "Glas", 1),
    (r"sachets?|paquets?|briques?", "Packung", 1), (r"bottes?|bouquets?", "Bund", 1), (r"gousses?", "Zehe", 1),
    (r"tranches?", "Scheibe", 1), (r"brins?", "Zweig", 1), (r"pi(?:è|e)ces?", "Stück", 1), (r"feuilles?", "Blatt", 1),
    (r"poign(?:é|e)es?", "Handvoll", 1), (r"traits?", "Schuss", 1), (r"cubes?", "Würfel", 1),
    # Dutch
    (r"eetlepels?", "EL", 1), (r"theelepels?", "TL", 1), (r"snufjes?|mespuntje", "Prise", 1), (r"kopjes?|kopje", "Tasse", 1),
    (r"blikjes?|blikken|blik", "Dose", 1), (r"potjes?|potten", "Glas", 1), (r"pakjes?|pakken|pak|zakjes?|zak", "Packung", 1),
    (r"bosjes?|bossen|bos", "Bund", 1), (r"teentjes?|tenen|teen", "Zehe", 1), (r"plakjes?|plakken|sneetjes?|sneetje|sneden|snede", "Scheibe", 1),
    (r"takjes?", "Zweig", 1), (r"stuks?", "Stück", 1), (r"blaadjes?|bladeren", "Blatt", 1), (r"handjes?|handvol", "Handvoll", 1),
    (r"scheutjes?|scheut", "Schuss", 1), (r"blokjes?", "Würfel", 1),
    # Italian
    (r"cucchiai|cucchiaio", "EL", 1), (r"cucchiaini|cucchiaino", "TL", 1), (r"pizzichi|pizzico", "Prise", 1),
    (r"tazze|tazza|bicchieri|bicchiere", "Tasse", 1), (r"lattine|lattina|scatole|scatola|scatolette|scatoletta", "Dose", 1),
    (r"barattoli|barattolo|vasetti|vasetto", "Glas", 1), (r"confezioni|confezione|bustine|bustina|buste|busta|pacchi|pacco", "Packung", 1),
    (r"mazzetti|mazzetto|mazzi|mazzo", "Bund", 1), (r"spicchi|spicchio", "Zehe", 1), (r"fette|fetta|fettine|fettina", "Scheibe", 1),
    (r"rametti|rametto|rami|ramo", "Zweig", 1), (r"pezzi|pezzo", "Stück", 1), (r"foglie|foglia", "Blatt", 1),
    (r"manciate|manciata", "Handvoll", 1), (r"filo|goccio", "Schuss", 1), (r"dadi|dado", "Würfel", 1),
]

# descriptions that do not belong to the product
AWAY = (r"picad[oa]s?|cortad[oa]s?|frescos?|frescas?|grandes?|pequeñ[oa]s?|median[oa]s?|rallad[oa]s?|pelad[oa]s?|madur[oa]s?|"
       r"molid[oa]s?|en dados|en rodajas|en tiras|finamente|troceado|troceada|"
       r"hach(?:é|e)e?s?|(?:é|e)minc(?:é|e)e?s?|frais|fra(?:î|i)ches?|gros|grosses?|petite?s?|r(?:â|a)p(?:é|e)e?s?|pel(?:é|e)e?s?|"
       r"en d(?:é|e)s|en rondelles|finement|moulue?s?|"
       r"gesneden|fijngesneden|fijngehakte?|verse|grote|kleine|geraspte?|gepelde?|in blokjes|in plakjes|fijn|gemalen|"
       r"tritat[oaie]|fresc[oaie]|fresche|grand[ei]|piccol[oaie]|grattugiat[oaie]|sbucciat[oaie]|a dadini|a cubetti|a rondelle|"
       r"finemente|macinat[oaie]|maturi|matur[oa]|tagliat[oaie]")
WITHOUT_AMOUNT = (r"al gusto|a gusto|c/n|cantidad necesaria|para servir|para decorar|para fre(?:í|i)r|"
              r"selon (?:le |votre )?go(?:û|u)t|(?:à|a) volont(?:é|e)|pour servir|pour la d(?:é|e)coration|"
              r"naar smaak|om te serveren|ter garnering|om te bakken|"
              r"q\.?b|quanto basta|a piacere|per servire|per decorare|per friggere")
# prepositions and articles in front of the product (“200 g de harina”, “2 gousses d'ail”, “1 spicchio d'aglio”)
BEFORE = (r"^(?:de la|de las|de los|del|de|des|du|di|della|dello|delle|degli|dei|dell|un|una|unos|unas|une|uno|il|lo|la|le|les|"
       r"los|las|el|een|het)\s+|^(?:d|l|dell|all|un)['’]\s*")
AND = r"y|et|e|en"
OR = r" o | ou "

LANGUAGES: dict[str, list[tuple[str, str, str | None, dict[str, Any]]]] = {"es": ES, "fr": FR, "nl": NL, "it": IT}
NAMES = {"es": "Spanish", "fr": "French", "nl": "Dutch", "it": "Italian"}

# words for writing the shopping lines: German -> (singular, plural)
WORDS = {
    "es": {"Dose": ("lata", "latas"), "Packung": ("paquete", "paquetes"), "Becher": ("tarrina", "tarrinas"), "Glas": ("tarro", "tarros"),
           "Stück": ("unidad", "unidades"), "Zehe": ("diente", "dientes"), "Bund": ("manojo", "manojos"), "EL": ("cda.", "cdas."),
           "TL": ("cdta.", "cdtas."), "Prise": ("pizca", "pizcas"), "Msp": ("pizca", "pizcas"), "Tasse": ("taza", "tazas"),
           "Cup": ("taza", "tazas"), "Scheibe": ("loncha", "lonchas"), "Zweig": ("ramita", "ramitas"), "Stange": ("rama", "ramas"),
           "Knolle": ("cabeza", "cabezas"), "Handvoll": ("puñado", "puñados"), "Schuss": ("chorrito", "chorritos"),
           "Würfel": ("pastilla", "pastillas"), "Blatt": ("hoja", "hojas"), "Stiel": ("tallo", "tallos"), "Kugel": ("bola", "bolas"),
           "Tropfen": ("gota", "gotas"), "Rolle": ("rollo", "rollos"), "Liter": ("l", "l")},
    "fr": {"Dose": ("boîte", "boîtes"), "Packung": ("paquet", "paquets"), "Becher": ("pot", "pots"), "Glas": ("bocal", "bocaux"),
           "Stück": ("pièce", "pièces"), "Zehe": ("gousse", "gousses"), "Bund": ("botte", "bottes"), "EL": ("c. à s.", "c. à s."),
           "TL": ("c. à c.", "c. à c."), "Prise": ("pincée", "pincées"), "Msp": ("pincée", "pincées"), "Tasse": ("tasse", "tasses"),
           "Cup": ("tasse", "tasses"), "Scheibe": ("tranche", "tranches"), "Zweig": ("brin", "brins"), "Stange": ("branche", "branches"),
           "Knolle": ("tête", "têtes"), "Handvoll": ("poignée", "poignées"), "Schuss": ("trait", "traits"),
           "Würfel": ("cube", "cubes"), "Blatt": ("feuille", "feuilles"), "Stiel": ("tige", "tiges"), "Kugel": ("boule", "boules"),
           "Tropfen": ("goutte", "gouttes"), "Rolle": ("rouleau", "rouleaux"), "Liter": ("l", "l")},
    "nl": {"Dose": ("blik", "blikken"), "Packung": ("pak", "pakken"), "Becher": ("bakje", "bakjes"), "Glas": ("pot", "potten"),
           "Stück": ("stuk", "stuks"), "Zehe": ("teentje", "teentjes"), "Bund": ("bos", "bossen"), "EL": ("el", "el"),
           "TL": ("tl", "tl"), "Prise": ("snufje", "snufjes"), "Msp": ("mespuntje", "mespuntjes"), "Tasse": ("kopje", "kopjes"),
           "Cup": ("kopje", "kopjes"), "Scheibe": ("plakje", "plakjes"), "Zweig": ("takje", "takjes"), "Stange": ("stengel", "stengels"),
           "Knolle": ("knol", "knollen"), "Handvoll": ("handje", "handjes"), "Schuss": ("scheutje", "scheutjes"),
           "Würfel": ("blokje", "blokjes"), "Blatt": ("blaadje", "blaadjes"), "Stiel": ("steeltje", "steeltjes"),
           "Kugel": ("bol", "bollen"), "Tropfen": ("druppel", "druppels"), "Rolle": ("rol", "rollen"), "Liter": ("l", "l")},
    "it": {"Dose": ("lattina", "lattine"), "Packung": ("confezione", "confezioni"), "Becher": ("vasetto", "vasetti"),
           "Glas": ("barattolo", "barattoli"), "Stück": ("pezzo", "pezzi"), "Zehe": ("spicchio", "spicchi"), "Bund": ("mazzetto", "mazzetti"),
           "EL": ("cucchiaio", "cucchiai"), "TL": ("cucchiaino", "cucchiaini"), "Prise": ("pizzico", "pizzichi"),
           "Msp": ("pizzico", "pizzichi"), "Tasse": ("tazza", "tazze"), "Cup": ("tazza", "tazze"), "Scheibe": ("fetta", "fette"),
           "Zweig": ("rametto", "rametti"), "Stange": ("costa", "coste"), "Knolle": ("testa", "teste"), "Handvoll": ("manciata", "manciate"),
           "Schuss": ("goccio", "gocci"), "Würfel": ("dado", "dadi"), "Blatt": ("foglia", "foglie"), "Stiel": ("gambo", "gambi"),
           "Kugel": ("palla", "palle"), "Tropfen": ("goccia", "gocce"), "Rolle": ("rotolo", "rotoli"), "Liter": ("l", "l")},
}

SECTIONS = {
    "es": {"Obst & Gemüse": "Fruta y verdura", "Brot & Backwaren": "Pan y bollería", "Kühlregal": "Refrigerados y lácteos",
           "Fleisch & Fisch": "Carne y pescado", "Nudeln, Reis & Konserven": "Pasta, arroz y conservas",
           "Backen & Gewürze": "Repostería y especias", "Getränke": "Bebidas", "Tiefkühl": "Congelados",
           "Drogerie & Haushalt": "Droguería y hogar", "Sonstiges": "Otros"},
    "fr": {"Obst & Gemüse": "Fruits et légumes", "Brot & Backwaren": "Pain et viennoiseries", "Kühlregal": "Frais et crèmerie",
           "Fleisch & Fisch": "Viande et poisson", "Nudeln, Reis & Konserven": "Pâtes, riz et conserves",
           "Backen & Gewürze": "Pâtisserie et épices", "Getränke": "Boissons", "Tiefkühl": "Surgelés",
           "Drogerie & Haushalt": "Droguerie et maison", "Sonstiges": "Autres"},
    "nl": {"Obst & Gemüse": "Groente en fruit", "Brot & Backwaren": "Brood en banket", "Kühlregal": "Koeling en zuivel",
           "Fleisch & Fisch": "Vlees en vis", "Nudeln, Reis & Konserven": "Pasta, rijst en conserven",
           "Backen & Gewürze": "Bakken en kruiden", "Getränke": "Dranken", "Tiefkühl": "Diepvries",
           "Drogerie & Haushalt": "Drogisterij en huishouden", "Sonstiges": "Overig"},
    "it": {"Obst & Gemüse": "Frutta e verdura", "Brot & Backwaren": "Pane e prodotti da forno", "Kühlregal": "Banco frigo e latticini",
           "Fleisch & Fisch": "Carne e pesce", "Nudeln, Reis & Konserven": "Pasta, riso e conserve",
           "Backen & Gewürze": "Dolci e spezie", "Getränke": "Bevande", "Tiefkühl": "Surgelati",
           "Drogerie & Haushalt": "Casa e igiene", "Sonstiges": "Altro"},
}

PER = {"es": "(de %d %s)", "fr": "(de %d %s)", "nl": "(à %d %s)", "it": "(da %d %s)"}
# paprika spice: the word “paprika” is the spice in Spanish/French/Italian, the pod in Dutch
PAPRIKA_SPICE = {"es": "pimentón", "fr": "paprika moulu", "it": "paprika in polvere"}
# rolls whose word begins like the bread: form in the text -> (name, plural)
ROLLS = {"broodje": ("broodje", None), "broodjes": ("broodje", "broodjes"), "panino": ("panino", None), "panini": ("panino", "panini")}
ROLL_NAMES = {name for name, _plural in ROLLS.values()}
SYNONYMS = {
    "es": {"papa": "patata", "papas": "patatas", "banana": "plátano", "bananas": "plátanos", "brécol": "brócoli", "chile": "guindilla",
           "chiles": "guindillas", "jugo de limón": "zumo de limón", "bacon": "beicon", "ketchup": "kétchup", "crema de leche": "nata",
           "pastilla de caldo": "pastillas de caldo", "cubito de caldo": "pastillas de caldo", "cubitos de caldo": "pastillas de caldo"},
    "fr": {"oeuf": "œuf", "oeufs": "œufs", "boeuf": "bœuf", "boeuf haché": "bœuf haché", "yogourt": "yaourt", "patate": "pomme de terre",
           "patates": "pommes de terre", "cube de bouillon": "cubes de bouillon", "bouillon cube": "cubes de bouillon"},
    "nl": {"eieren": "ei", "eier": "ei", "grote eieren": "ei", "groot ei": "ei", "paprikas": "paprika's", "lenteui": "lente-ui",
           "lenteuitjes": "lente-ui", "bosuitjes": "lente-ui", "peen": "wortel",
           "aardappels": "aardappelen", "maizena": "maïzena", "creme fraiche": "crème fraîche", "bouillonblokje": "bouillonblokjes",
           "bouillontablet": "bouillonblokjes"},
    "it": {"zucchino": "zucchina", "zucchini": "zucchine", "pan carré": "pancarré", "wurstel": "würstel", "pelati": "pomodori pelati",
           "passata": "passata di pomodoro", "dado da brodo": "dado", "olio evo": "olio extravergine d oliva",
           "olio extravergine": "olio extravergine d oliva"},
}


def plural(code, word):
    """Plural for shopping lines without a plural from the recipe (rough rules, the entries mostly have their own)."""
    w = (word or "").rstrip()
    if not w:
        return w
    if " " in w:                 # “muslo de pollo” -> “muslos de pollo” (Romance: first word), “rode ui” -> “rode uien”
        parts = w.split(" ")
        if code == "nl":
            return " ".join(parts[:-1] + [plural(code, parts[-1])])
        return " ".join([plural(code, parts[0])] + parts[1:])
    lw = w.lower()
    if code == "es":
        return w if lw.endswith("s") else w[:-1] + "ces" if lw.endswith("z") else w + ("s" if lw[-1] in "aeiouáéó" else "es")
    if code == "fr":
        return w if lw.endswith(("s", "x", "z")) else w + "x" if lw.endswith(("eau", "eu")) else w + "s"
    if code == "it":
        if lw[-1] in "àèéìòùi" or lw[-1] not in "aeo":
            return w
        if lw.endswith(("ca", "ga")):
            return w[:-1] + "he"
        return w[:-1] + ("e" if lw.endswith("a") else "i")
    if code == "nl":
        return w if lw.endswith(("s", "en")) else w + "'s" if lw[-1] in "aiouy" else w + "s" if lw.endswith(("el", "er", "em", "je")) else w + "en"
    return w


def connector(code, name):
    """“de”/“di” between amount and product: “2 latas de tomate”, “1 botte d’aneth”, “2 confezioni di panna”."""
    n = (name or "").strip().lower()
    if code == "es":
        return "de "
    if code == "fr":
        said = n[:1] in "aeiouyhéèêâîôœ" and not n.startswith(("haricot", "hareng", "homard"))
        return "d’" if said else "de "
    if code == "it":
        return "d’" if n[:1] in "aeiou" else "di "
    return ""
