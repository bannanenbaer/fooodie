# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""English part of the ingredient catalog.

Each English entry copies shop section, pack size, piece weight etc. from the German entry it mirrors, but has its own
English key and plural, so an English recipe gives English shopping-list lines (“2 onions”, “1 can chopped tomatoes”).
English words only match as whole words (no compound-word matching: “pineapple” is not “apple”).
"""
import re
from typing import Any

# (German catalog key, English words – first one is the key, plural for display or None, extra attributes)
ENTRIES: list[tuple[str, str, str | None, dict[str, Any]]] = [
    ("zwiebel", "onion|onions|shallot|shallots|brown onion|brown onions|yellow onion|yellow onions|white onion|white onions", "onions", {}),
    ("rote zwiebel", "red onion|red onions", "red onions", {}),
    ("frühlingszwiebel", "spring onion|spring onions|green onion|green onions|scallion|scallions", "spring onions", {}),
    ("knoblauch", "garlic|garlic clove|garlic cloves|cloves garlic|clove garlic|clove of garlic|cloves of garlic", "garlic", {}),
    ("kartoffel", "potato|potatoes|baby potatoes|sweet potato|sweet potatoes", "potatoes", {}),
    ("karotte", "carrot|carrots", "carrots", {}),
    ("tomate", "tomato|tomatoes|cherry tomato|cherry tomatoes|vine tomatoes", "tomatoes", {}),
    ("paprika", "bell pepper|bell peppers|red pepper|red peppers|green pepper|green peppers|yellow pepper|yellow peppers|"
                "capsicum|capsicums|sweet pepper|sweet peppers", "bell peppers", {}),
    ("zucchini", "zucchini|courgette|courgettes", "zucchini", {}),
    ("aubergine", "eggplant|eggplants|aubergine|aubergines", "eggplants", {}),
    ("gurke", "cucumber|cucumbers", "cucumbers", {}),
    ("lauch", "leek|leeks", "leeks", {}),
    ("sellerie", "celery|celery stalk|celery stalks|celery stick|celery sticks|celeriac", None, {}),
    ("brokkoli", "broccoli", "broccoli", {}),
    ("blumenkohl", "cauliflower", "cauliflower", {}),
    ("weißkohl", "cabbage|white cabbage|red cabbage|savoy cabbage", "cabbages", {}),
    ("champignons", "mushroom|mushrooms|button mushrooms|chestnut mushrooms", None, {}),
    ("gewürzgurken", "pickle|pickles|gherkin|gherkins", "pickles", {}),
    ("spinat", "spinach|baby spinach", None, {}),
    ("salat", "lettuce|iceberg lettuce|rocket|arugula|salad leaves|mixed salad", "lettuce", {}),
    ("kürbis", "pumpkin|pumpkins|butternut squash|squash", "pumpkins", {}),
    ("ingwer", "ginger|fresh ginger|root ginger", None, {}),
    ("chili", "chilli|chillies|chili pepper|chili peppers|chile|chiles|jalapeno|jalapenos|jalapeño|jalapeños|red chilli|green chilli",
     "chillies", {}),
    ("zitrone", "lemon|lemons|lemon juice", "lemons", {}),
    ("limette", "lime|limes|lime juice", "limes", {}),
    ("apfel", "apple|apples", "apples", {}),
    ("banane", "banana|bananas", "bananas", {}),
    ("avocado", "avocado|avocados", "avocados", {}),
    ("petersilie", "parsley|chives|basil|fresh basil|dill|coriander|cilantro|mint|fresh thyme|fresh rosemary|sage|tarragon|"
                   "flat-leaf parsley|flat leaf parsley", "bunch", {}),
    ("radieschen", "radish|radishes", "bunch radishes", {}),
    ("mais", "sweetcorn|sweet corn|corn kernels|corn", None, {}),
    ("brot", "bread|loaf|loaves|bread rolls|bread roll|baguette|toast|burger buns|burger bun|buns|tortilla|tortillas|wraps|pitta|pita|naan",
     "loaves", {}),
    ("hotdogbrötchen", "hot dog bun|hot dog buns|hotdog bun|hotdog buns|hot-dog bun|hot-dog buns|hot dog roll|hot dog rolls",
     "hot dog buns", {}),
    ("semmelbrösel", "breadcrumbs|panko|panko breadcrumbs", None, {}),
    ("milch", "milk|whole milk|semi-skimmed milk|skimmed milk", None, {}),
    ("sahne", "cream|double cream|heavy cream|whipping cream|single cream|sour cream|crème fraîche|creme fraiche", None, {}),
    ("butter", "butter|unsalted butter|salted butter", None, {}),
    ("joghurt", "yogurt|yoghurt|greek yogurt|greek yoghurt|natural yogurt|plain yogurt", None, {}),
    ("frischkäse", "cream cheese|soft cheese", None, {}),
    ("yufkateig", "puff pastry|filo pastry|phyllo|filo|shortcrust pastry|pizza dough", None, {}),
    ("ei", "egg|eggs|large egg|large eggs", "eggs", {}),
    ("käse", "cheese|cheddar|grated cheese|gouda|emmental", None, {}),
    ("mozzarella", "mozzarella|mozzarella ball|buffalo mozzarella", None, {}),
    ("parmesan", "parmesan|parmigiano reggiano|grana padano|pecorino", None, {}),
    ("feta", "feta|feta cheese", None, {}),
    ("schinken", "ham|bacon|pancetta|prosciutto|chorizo|salami|bacon rashers|streaky bacon|lardons", None, {}),
    ("ravioli", "ravioli|tortellini", None, {}),
    ("dosenbohnen", "canned green beans|tinned green beans", None, {"shown": "green beans"}),
    ("dosenravioli", "canned ravioli|tinned ravioli", None, {}),
    ("tofu", "tofu|firm tofu", None, {}),
    ("hefe", "yeast|dried yeast|instant yeast", None, {}),
    ("hackfleisch", "ground beef|beef mince|minced beef|mince|ground pork|pork mince|minced meat|ground meat|lamb mince", None, {}),
    ("hähnchenbrust", "chicken breast|chicken breasts|chicken breast fillets|chicken fillet|chicken fillets", "chicken breasts", {}),
    ("hähnchen", "chicken|whole chicken|chicken thigh|chicken thighs|chicken drumsticks|chicken legs|"
                 "turkey|turkey breast|turkey steak|turkey steaks", None, {}),
    ("rind", "beef|stewing beef|braising steak|steak|steaks|sirloin|rump steak|beef brisket", None, {}),
    ("schwein", "pork|pork shoulder|pork chops|pork chop|pork belly|pork tenderloin|pork loin|"
                "pork steak|pork steaks", None, {}),
    ("wurst", "sausage|sausages|hot dogs|frankfurters", "sausages", {}),
    ("lamm", "lamb|lamb shoulder|leg of lamb|lamb chops|lamb steak|lamb steaks|duck|duck breast", None, {}),
    ("lachs", "salmon|salmon fillet|salmon fillets|fish|white fish|cod|haddock|tuna|prawns|shrimp|trout|"
              "tuna steak|tuna steaks|salmon steak|salmon steaks|swordfish steak|swordfish steaks", None, {}),
    ("nudeln", "pasta|spaghetti|penne|fusilli|tagliatelle|linguine|lasagne sheets|macaroni|gnocchi|noodles|egg noodles|"
               "rice noodles|rigatoni|farfalle", None, {}),
    ("reis", "rice|basmati rice|jasmine rice|risotto rice|arborio rice|long grain rice|brown rice", None, {"tbsp": 12}),
    ("couscous", "couscous|bulgur|quinoa|lentils|red lentils|green lentils", None, {"tbsp": 11}),
    ("gehackte tomaten", "chopped tomatoes|chopped tomato|crushed tomato|diced tomato|canned tomato|tinned tomato|canned tomatoes|tinned "
                         "tomatoes|crushed tomatoes|diced tomatoes|passata|"
                         "tomato passata|plum tomatoes", None, {}),
    ("getrocknete tomaten", "sun-dried tomatoes|sundried tomatoes|sun dried tomatoes|dried tomatoes|"
                            "sun-dried tomato", None, {}),
    ("tomatenmark", "tomato paste|tomato purée|tomato puree", None, {}),
    ("kidneybohnen", "kidney beans|beans|black beans|cannellini beans|chickpeas|butter beans|pinto beans", None, {}),
    ("grüne bohnen", "green beans|string beans|runner beans|french beans", None, {"canned": "canned green beans"}),
    ("kokosmilch", "coconut milk", None, {}),
    ("brühe", "stock|broth|chicken stock|beef stock|vegetable stock|stock cube|stock cubes|bouillon|bouillon cube|bouillon cubes|"
              "beef bouillon cube|beef bouillon cubes|chicken bouillon cube|chicken bouillon cubes|beef stock cube|beef stock cubes|"
              "chicken stock cube|chicken stock cubes|vegetable stock cube|vegetable stock cubes", None, {}),
    ("sojasauce", "soy sauce|fish sauce|oyster sauce|hoisin sauce|hot sauce|sriracha|sweet chilli sauce|ketchup|mustard|dijon "
                  "mustard|mayonnaise|mayo|worcestershire sauce", None, {}),
    ("essig", "vinegar|balsamic vinegar|white wine vinegar|red wine vinegar|cider vinegar|apple cider vinegar", None, {}),
    ("honig", "honey|maple syrup|jam", None, {}),
    ("salz", "salt|sea salt|kosher salt", "salt", {}),
    ("pfeffer", "pepper|black pepper|ground black pepper|freshly ground black pepper|white pepper", "pepper", {}),
    ("zucker", "sugar|caster sugar|brown sugar|icing sugar|powdered sugar|granulated sugar", None, {}),
    ("mehl", "flour|plain flour|all-purpose flour|self-raising flour|cornflour|cornstarch|corn starch", None, {}),
    ("öl", "oil|vegetable oil|sunflower oil|rapeseed oil|canola oil|cooking oil", "oil", {}),
    ("olivenöl", "olive oil|extra virgin olive oil|extra-virgin olive oil", None, {}),
    ("sesamöl", "sesame oil", None, {}),
    ("backpulver", "baking powder|baking soda|bicarbonate of soda", None, {}),
    ("paprikapulver", "ground paprika|smoked paprika|sweet paprika|hot paprika|paprika powder", "paprika", {}),
    ("lorbeer", "bay leaf|bay leaves", "bay leaves", {}),
    ("nelken", "cloves|ground cloves|whole cloves", "cloves", {}),
    ("pfefferkörner", "peppercorns|black peppercorns", "peppercorns", {}),
    ("muskat", "nutmeg|ground nutmeg", "nutmeg", {}),
    ("curry", "curry powder|cumin|ground cumin|cumin seeds|cinnamon|ground cinnamon|oregano|dried oregano|thyme|dried thyme|"
              "rosemary|dried rosemary|chilli flakes|chili flakes|cayenne pepper|cayenne|turmeric|ground turmeric|garam masala|"
              "ground coriander|garlic powder|onion powder|italian seasoning|mixed herbs|dried basil|ground ginger|spices", None, {}),
    ("schokolade", "chocolate|dark chocolate|cocoa|cocoa powder|nuts|almonds|walnuts|hazelnuts|pine nuts|cashews|peanuts|"
                   "pumpkin seeds|sunflower seeds|sesame seeds|raisins|cranberries", None, {}),
    ("cornflakes", "oats|rolled oats|porridge oats|muesli|cornflakes", None, {}),
    ("wein", "wine|white wine|red wine|beer|water|juice|orange juice|apple juice", None, {}),
    ("erbsen", "peas|frozen peas|frozen vegetables|frozen berries|chips|fries|fish fingers", None, {}),
    ("tk-mais", "frozen corn|frozen sweetcorn|frozen sweet corn|frozen corn kernels", None, {}),
    ("backpapier", "baking paper|parchment paper|foil|aluminium foil|cling film|kitchen roll|paper towels", None, {}),
]

# same product, different words -> one line on the shopping list
SYNONYMS = {"cilantro": "coriander", "courgette": "zucchini", "courgettes": "zucchini", "aubergine": "eggplant",
            "scallion": "spring onion", "green onion": "spring onion", "capsicum": "bell pepper", "sweet pepper": "bell pepper",
            "parmigiano reggiano": "parmesan", "beef mince": "ground beef", "minced beef": "ground beef", "mince": "ground beef",
            "pork mince": "ground pork", "chicken fillet": "chicken breast", "chicken breast fillets": "chicken breast",
            "tomato purée": "tomato paste", "tomato puree": "tomato paste", "garbanzo beans": "chickpeas", "arugula": "rocket",
            "cornstarch": "cornflour", "corn starch": "cornflour", "powdered sugar": "icing sugar", "heavy cream": "double cream",
            "baking soda": "bicarbonate of soda", "yoghurt": "yogurt", "greek yoghurt": "greek yogurt", "chili": "chilli",
            "chile": "chilli", "chili flakes": "chilli flakes", "tinned tomatoes": "chopped tomatoes", "canned tomatoes": "chopped tomatoes",
            "diced tomatoes": "chopped tomatoes", "crushed tomatoes": "chopped tomatoes", "brown onion": "onion",
            "yellow onion": "onion", "white onion": "onion", "plum tomatoes": "chopped tomatoes",
            "chopped tomato": "chopped tomatoes", "crushed tomato": "chopped tomatoes", "diced tomato": "chopped tomatoes",
            "canned tomato": "chopped tomatoes", "tinned tomato": "chopped tomatoes", "bouillon cube": "stock cube",
            "bouillon cubes": "stock cube", "beef bouillon cube": "stock cube", "beef bouillon cubes": "stock cube",
            "chicken bouillon cube": "stock cube", "chicken bouillon cubes": "stock cube", "beef stock cube": "stock cube",
            "beef stock cubes": "stock cube", "chicken stock cube": "stock cube", "chicken stock cubes": "stock cube",
            "vegetable stock cube": "stock cube", "vegetable stock cubes": "stock cube", "stock cubes": "stock cube",
            "loaf": "bread", "loaves": "bread"}

# a loaf of something else is no bread (“1 meat loaf”, “2 nut loaves”)
OTHER_LOAF = re.compile(r"\b(?:meat|ham|beef|pork|veal|lamb|turkey|chicken|liver|fish|salmon|tuna|spam|pâté|pate|nut|lentil|bean|chickpea|vegetable|veggie|"
                        r"vegan|vegetarian|tofu|cheese|mushroom)[ -]loa(?:f|ves)\b", re.I)


def plural(word):
    """English plural for shopping-list lines without one from the recipe (“2 stock cube” -> “2 stock cubes”)."""
    w = word.rstrip()
    if not w or w.lower().endswith("s"):
        return w
    if w.lower().endswith("loaf"):
        return w[:-1] + "ves"
    if w[-1:].lower() == "y" and w[-2:-1].lower() not in "aeiou":
        return w[:-1] + "ies"
    if w.lower().endswith(("x", "ch", "sh")) or w.lower().endswith(("tomato", "potato")):
        return w + "es"
    return w + "s"

# shop sections (internal German names stay the keys in the database)
SECTIONS = {"Obst & Gemüse": "Fruit & vegetables", "Brot & Backwaren": "Bread & bakery", "Kühlregal": "Chilled & dairy",
               "Fleisch & Fisch": "Meat & fish", "Nudeln, Reis & Konserven": "Pasta, rice & cans",
               "Backen & Gewürze": "Baking & spices", "Getränke": "Drinks", "Tiefkühl": "Frozen",
               "Drogerie & Haushalt": "Household", "Sonstiges": "Other"}

# words used when writing shopping-list lines: German -> (English singular, English plural)
WORDS = {"Dose": ("can", "cans"), "Packung": ("pack", "packs"), "Becher": ("tub", "tubs"), "Glas": ("jar", "jars"),
           "Stück": ("piece", "pieces"), "Zehe": ("clove", "cloves"), "Bund": ("bunch", "bunches"), "EL": ("tbsp", "tbsp"),
           "TL": ("tsp", "tsp"), "Prise": ("pinch", "pinches"), "Msp": ("pinch", "pinches"), "Tasse": ("cup", "cups"),
           "Cup": ("cup", "cups"), "Scheibe": ("slice", "slices"), "Zweig": ("sprig", "sprigs"), "Stange": ("stick", "sticks"),
           "Knolle": ("bulb", "bulbs"), "Handvoll": ("handful", "handfuls"), "Schuss": ("dash", "dashes"),
           "Würfel": ("cube", "cubes"), "Blatt": ("leaf", "leaves"), "Stiel": ("stalk", "stalks"), "Kugel": ("ball", "balls"),
           "Tropfen": ("drop", "drops"), "Rolle": ("roll", "rolls"), "Liter": ("l", "l")}

# English units -> (internal unit, factor)
UNITS = [
    (r"lbs?|pounds?", "g", 453.6), (r"oz|ounces?", "g", 28.35), (r"fl\.? ?oz", "ml", 29.57),
    (r"pints?", "ml", 473), (r"quarts?", "ml", 946), (r"gallons?", "ml", 3785),
    (r"tbsps?|tbs|tablespoons?", "EL", 1), (r"tsps?|teaspoons?", "TL", 1), (r"cups?", "Cup", 1),
    (r"pinch(?:es)?", "Prise", 1), (r"dash(?:es)?|splash(?:es)?", "Schuss", 1), (r"cans?|tins?", "Dose", 1),
    (r"jars?", "Glas", 1), (r"tubs?|pots?|cartons?", "Becher", 1), (r"packs?|packets?|packages?|bags?|sachets?", "Packung", 1),
    (r"bunch(?:es)?", "Bund", 1), (r"cloves?", "Zehe", 1), (r"slices?", "Scheibe", 1), (r"sprigs?", "Zweig", 1),
    (r"stalks?|sticks?", "Stange", 1), (r"heads?", "Stück", 1), (r"handfuls?", "Handvoll", 1),
    (r"leaves|leaf", "Blatt", 1), (r"drops?", "Tropfen", 1), (r"pieces?|pcs?", "Stück", 1), (r"cubes?", "Würfel", 1),
    (r"balls?", "Kugel", 1), (r"rolls?", "Rolle", 1),
]

# descriptions that are not part of the product name
AWAY = (r"finely|roughly|coarsely|thinly|freshly|chopped|diced|sliced|minced|crushed|grated|shredded|peeled|deseeded|halved|"
       r"quartered|trimmed|drained|rinsed|softened|melted|beaten|large|small|medium|medium-sized|big|fresh|ripe|"
       r"boneless|skinless|skin-on|organic|cooked|uncooked|dried|optional|about|approx\.?|heaped|level|good-quality|good quality")
WITHOUT_AMOUNT = r"to taste|to serve|for serving|for garnish|to garnish|as needed|for frying|a little|a pinch of|some"
