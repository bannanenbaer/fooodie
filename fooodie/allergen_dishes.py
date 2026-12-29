# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Food made of several things, and the allergens it usually contains (“Spätzle”: gluten and eggs), in six languages.

allergens.py knows the names of the allergens themselves; a line “200 g Spätzle” names none of them. In doubt this list warns:
what is usual counts, not what a certain recipe or product leaves out. It ends with the common dishes and ready-made products –
no regional specialities, no brands besides Nutella.

DISHES: allergens -> words, folded (allergens.fold). A word counts anywhere in a word (“Käsespätzle”), one with “=” only on its
own (“=crepe”). NOT_THE_DISH: tools, spices and other things that only carry a dish's name.
More words: allergen_words.py.
"""
import allergen_words

DISHES = (
    # pasta and dumplings
    ("gluten eggs", "spatzle|knopfle|bandnudel|schupfnudel|tagliatell|fettuccin|pappardell|tagliolin|maultasch|gnocchi|lasagn|lasana|=bami|wan tan|noqui"
                    "|wantan|wonton|knodel|kloss|mie nudel|mienudel|eiernudel"),
    ("gluten eggs milk", "ravioli|tortellin|tortellon|cappellett|agnolott|semmelknodel|brezenknodel|serviettenknodel|brotknodel|speckknodel"
                         "|canederl|griessnock|griesskloss|nockerl|germknodel|dampfnudel|buchtel|quenelle|=cannelloni|canelones|gnocchi alla romana"
                         "|lasagn|lasana"),
    ("gluten", "gyoza|jiaozi|=dumpling|=dumplings|fruhlingsrolle|spring roll|rouleau de printemps|rouleaux de printemps|rollito de primavera"
               "|rollitos de primavera|involtini primavera|loempia|samosa|taboule|tabbouleh|falafel|burrito|=hot dog|=hot dogs|hotdog|=sandwich"
               "|=sandwiches|churro|=wafer|=wafers|mac and cheese|mac n cheese|fish and chips|=nem|=nems|petit beurre|petits beurre|bruschett|crostini"
               "|salmorejo|gazpacho|pepernoten|kruidnoten|ontbijtkoek|frikandel|kaassaus|polvoron|mantecado"),
    # minced meat, breading, frying
    ("gluten eggs", "frikadell|bulette|fleischpflanzerl|hackballchen|fleischballchen|hackbraten|kottbullar|kotbullar|meatball|meatloaf"
                    "|boulett|crab cake|fishcake|fish cake|cotoletta alla milanese|=arancini|=suppli|calamares a la romana|leche frita|ensaimada"
                    "|albondig|polpett|gehaktbal|wiener schnitzel|schnitzel wiener art|nugget|tempura|panade"
                    "|=paniert|panierte|panatura|impanat|empanad|rebozad|gepaneerd|paneerlaag|=breaded|=panee|=panees|=panure|=pastella"
                    "|kartoffelpuffer|reibekuchen|latke|potato pancake"),
    ("gluten eggs milk", "cordon bleu|kroket|croquet|crocchett|backteig|ausbackteig|=batter|=beslag|pate a frire|pate a beignet|pate a crepe"
                         "|moussaka|musaka|bitterballen"),
    ("gluten fish", "fischstabchen|fish finger|fish stick|batonnets de poisson|palitos de pescado|bastoncini di pesce|visstick|varitas de merluza|kibbeling"),
    # egg dishes and pancakes
    ("eggs", "omelet|biscuits a la cuillere|bread pudding|nasi goreng|insalata russa|ensaladilla|huzarensalade|tortilla francesa|tortilla espanola"
             "|tortilla de patata|tortilla de papa"),
    ("eggs milk", "=frittata|=frittate|ile flottante|iles flottantes|pudin|ranch dressing"),
    ("gluten eggs milk", "pfannkuchen|pfannekuchen|eierkuchen|palatschinke|fladle|=frittaten|schmarr|=crepe|=crepes|crepeteig|crespell|pancake|panqueque"
                         "|=tortita|=tortitas|pannenkoek|poffertje|flensje|waffel|waffle|wafel|gaufre|gofre|=cialda|=cialde|=blini|=blinis"
                         "|yorkshire pudding|arme ritter|french toast|pain perdu|torrija|clafouti|=souffle|=souffles|quiche|zwiebelkuchen|beignet"
                         "|bunuelo|oliebol|wentelteef|frittell|chouquette|cake sale"),
    # pastry, cakes, biscuits
    ("gluten milk", "blatterteig|puff pastry|pate feuilletee|hojaldre|pasta sfoglia|bladerdeeg|flammkuchen|croque monsieur|croque madame|=tosti"
                    "|=tostis|tompouce|pizza|quesadilla|streuselkuchen"
                    "|=streusel|=streuseln|apfelstrudel|shortbread|zimtschnecke|cinnamon roll|franzbrotchen|kaneelbroodje|keks|biscuit"
                    "|galleta|pie crust|tarte tatin|speculaas|speculoos|spekulatius"),
    ("gluten eggs milk", "murbeteig|ruhrteig|shortcrust|pate brisee|pate sablee|pasta frolla|masa quebrada|zanddeeg|brandteig|choux pastry|choux bun"
                         "|pate a choux|chou a la creme|choux a la creme|pasta choux|profiterol|windbeutel|=eclair|=eclairs|soesjes"
                         "|brioche|croissant|hefezopf|krapfen|donut|doughnut|berliner pfann|bomboloni|=muffin|=muffins|schokomuffin"
                         "|blaubeermuffin|cupcake|brownie|gugelhupf|kouglof|napfkuchen|ruhrkuchen|sandkuchen|marmorkuchen|schokokuchen"
                         "|schokoladenkuchen|apfelkuchen|zitronenkuchen|kasekuchen|cheesecake|sponge cake|pound cake|chocolate cake|carrot cake"
                         "|apple cake|birthday cake|apple pie|pumpkin pie|gateau au chocolat|quatre quarts|=madeleine|=madeleines|=savarin"
                         "|baba au rhum|=tarte|=tartes|tartelette|tarta de|bizcoch|torta di|torta al|crostata|=torte|=torten|sahnetorte|obsttorte"
                         "|kirschtorte|sachertorte|schokotorte|schokoladentorte|=taart|=taarten|appeltaart|kwarktaart|chocoladetaart|pandoro"
                         "|panettone|=scone|=scones|cookie|platzchen|koekje|biscott|gingerbread|zeppol|cannoli|magdalena|roscon de reyes|cruasan"
                         "|brazo de gitano|ciambell|=baba|=bigne|torta margherita"),
    ("gluten eggs", "biskuit|savoiard|ladyfinger|lady finger|=boudoir|=boudoirs|lange vingers|soletilla|pan di spagna|genoise|schokokuss"
                    "|schaumkuss"),
    ("gluten eggs milk", "tiramisu|=trifle|creme patissiere|crema pastelera|crema pasticcera|pasticciera|konditorcreme|banketbakkersroom"
                         "|pastry cream"),
    ("gluten eggs nuts", "lebkuchen|pfefferkuchen|cantucc|pain d epices|pan di zenzero|pan de jengibre|panforte|peperkoek"),
    ("gluten eggs milk nuts", "bienenstich|galette des rois|tarta de santiago|linzer torte|linzertorte|frankfurter kranz|nussecke|florentiner"
                              "|=financier|=financiers"),
    ("gluten eggs milk", "wiener boden"),
    ("gluten milk nuts", "stollen|kipferl|baklav|baklaw|spekulatius"),
    ("eggs nuts", "makrone|zimtstern|amarett|turron|torrone|nougat"),
    ("eggs milk nuts", "=macaron|=macarons"),
    ("gluten nuts", "=musli|=muslis|=muesli|knuspermusli|fruchtemusli|musliriegel|granola"),
    ("gluten", "cornflakes|printen|sossenkuchen|=pie|=pies"),
    ("sulphites", "stollen|panettone|zabaione|zabaglione|gazpacho"),
    # sauces and stock
    ("eggs mustard", "mayonnais|mayonais|mayones|maiones|=mayo|remoulad|aioli|alioli|tartar sauce|sauce tartare|tartarsosse|tartarsauce|salsa tartara"
                     "|tartaarsaus|coleslaw|fleischsalat|fritessaus|knoflooksaus|salsa rosa"),
    ("eggs milk", "hollandais|bearnais|carbonara"),
    ("gluten milk", "bechamel|besamel|besciamella|mornay|mehlschwitze|=roux|white sauce"),
    ("eggs milk fish mustard", "caesar|=cesar"),
    ("mustard sulphites", "vinaigrett|vinagreta"),
    ("mustard", "french dressing"),
    ("gluten soy sesame", "hoisin"),
    ("gluten soy fish", "ponzu"),
    ("gluten soy molluscs", "austernsauce|austernsosse|oyster sauce|sauce d huitre|sauce aux huitres|salsa de ostras|salsa di ostriche|oestersaus"),
    ("milk nuts", "pesto"),
    ("eggs fish", "vitello tonnato"),
    ("fish", "bagna cauda"),
    ("gluten fish molluscs", "fritto misto"),
    ("nuts", "romesco"),
    ("crustaceans", "kroepoek|krupuk|prawn cracker"),
    ("milk", "tzatziki|tsatsiki|zaziki|=raita"),
    ("milk", "kartoffelpuree|kartoffelbrei|kartoffelstampf|kartoffelstock|kartoffelmus|stampfkartoffel"
             "|kartoffel puree|kartoffel brei|kartoffel stampf|kartoffel mus|kartoffelpurree|puree aus kartoffel"
             "|mashed sweet potato|potato mash|potato puree|puree de pommes de terre|puree de pomme de terre"
             "|ecrase de pommes de terre|ecrase de pomme de terre|erdapfelpuree|aardappel puree"
             "|pure de patata|pure de papa|pure de boniato|pure di patat|puree di patat"
             "|purea di patat|aardappelpuree|stamppot"),
    ("sesame", "baba ganoush|baba ghanoush|baba ganous"),
    ("peanuts soy", "satay|=sate|satesauce|satesosse|satesaus|erdnusssauce|erdnusssosse|peanut sauce"),
    ("gluten celery", "=gravy|bratensauce|bratensosse|jus de roti"),
    ("celery", "=bruhe|gemusebruhe|huhnerbruhe|rinderbruhe|fleischbruhe|geflugelbruhe|kalbsbruhe|bruhwurfel|bruhpulver|suppenwurfel|instantbruhe"
               "|=bouillon|bouillonwurfel|bouillonpulver|bouillonblokje|gemusebouillon|groentebouillon|kippenbouillon|runderbouillon"
               "|stock cube|stock powder|vegetable stock|vegetable broth|chicken stock|chicken broth|beef stock|beef broth"
               "|caldo de verdura|caldo de pollo|caldo de carne|cubito de caldo|cubitos de caldo|pastilla de caldo|=brodo|dado vegetale"
               "|dado da brodo|bolognese|bolonesa|bolognaise|waldorf|fond de veau|fond de volaille|kalbsfond|rinderfond|gemusefond|geflugelfond"),
    ("nuts eggs", "waldorf"),
    # ready-made products and seasonings: what is often in them, not in every one – in doubt they warn
    ("milk soy", "schoko drops|schoko tropfen|schoko raspel|schoko chip|schoko streusel|schoko glasur|kuchen glasur|kakao glasur|schokostuck|"
                 "kuverture|=couverture|=couvertures|kuchenglasur|kakaoglasur|fettglasur|schokoglasur|schokodrops|schokotropfen|schokostreusel"
                 "|schokoraspel|schokochip|choco chip|choc chip|cobertura negra|cobertura blanca|cobertura para fundir|copertura fondente"
                 "|copertura al latte|copertura bianca"),
    ("celery", "putenfond|schweinefond|kaninchenfond|tomatenfond|eendenfond|varkensfond|paddenstoelenfond|fondo di vitello|fondo di manzo|"
               "fondo vegetale|pork stock|duck stock|hot stock|=broth|"
               "=fond|=fonds|bratenfond|wildfond|rindfleischfond|fleischfond|lammfond|fischfond|gansefond|entenfond|huhnerfond|hahnchenfond|pilzfond"
               "|krustentierfond|hummerfond|spargelfond|suppenfond|knochenfond|schmorfond|sossenfond|saucenfond|rehfond|hirschfond|ochsenfond|hasenfond"
               "|visfond|kalfsfond|kippenfond|groentefond|runderfond|gevogeltefond|lamsfond|wildbruhe|lammbruhe|pilzbruhe|knochenbruhe|fischbruhe"
               "|entenbruhe|gansebruhe|kraftbruhe|suppenbruhe|fleischbouillon|huhnerbouillon|rinderbouillon|kalbsbouillon|fischbouillon|visbouillon"
               "|kalfsbouillon|demi glace|demiglace|court bouillon|lamb stock|veal stock|fish stock|turkey stock|mushroom stock|bone broth|lamb broth"
               "|veal broth|fish broth|turkey broth|mushroom broth|meat stock|meat broth|fumet de poisson|fumet de pescado|fumetto di pesce"
               "|fondo de ave|fondo de carne|fondo de ternera|fondo de pollo|fondo de verdura|fondo de pescado|fondo oscuro|fondo bruno"
               "|caldo de pescado|caldo de ternera|caldo de ave|caldo vegetal"),
    ("gluten celery", "lammjus|entenjus|jagersaus|vleessaus|runderjus|"
                      "kalbssosse|kalbssauce|rehsosse|rehsauce|wildsosse|wildsauce|rindersosse|rindersauce|jagersosse|jagersauce|braune sosse"
                      "|braune sauce|dunkle sosse|dunkle sauce|sossenpulver|saucenpulver|bratenjus|kalbsjus|rinderjus|wildjus|sauce brune"
                      "|sauce espagnole|jus de viande|jus de veau|brown sauce|salsa de carne|salsa de asado|sugo d arrosto|salsa bruna|bruine saus"
                      "|vleesjus|braadjus"),
    ("celery mustard", "perrito caliente|perritos calientes|saucijs|saucijz|kasekrainer|=krainer|"
                       "wurst|=wiener|=wieners|=wienerle|frankfurter|krakauer|cabanossi|kabanos|mettende|=lyoner|leberkas|fleischkas|salami|=sucuk"
                       "|=sujuk|salsicc|chorizo|merguez|mortadel|landjager|pfefferbeisser|debreziner|cervela|=bierschinken|=knacker|=hot dog|=hot dogs"
                       "|hotdog|sausage|pepperoni|kielbasa|andouill|chipolata|=bangers|saucisse|saucisson|boudin|salchich|morcilla|longaniza|butifarra"
                       "|=fuet|sobrasada|salame|cotechino|zampone|nduja|soppressat|luganega|worst|frikandel"),
    ("celery mustard", "=curries|currysosse|currysauce|curryketchup|currysaus|kerriesaus|"
                       "=curry|=currys|currypulver|currygewurz|currymischung|=kerrie|kerriepoeder|currypoeder|currykruiden"),
    ("crustaceans celery mustard", "pates de curry|curry pastes|"
                                   "currypaste|curry paste|pate de curry|pasta de curry|pasta di curry|currypasta|curry pasta|kerriepasta"),
    ("peanuts nuts sesame", "=mole|molesosse|molesauce|molepaste"),
    ("gluten", "rost zwiebel|"
               "rostzwiebel|crispy onion|crispy fried onion|french fried onion|crispy shallot|oignons frits|oignons croustillants|cebolla crujiente"
               "|cebolla frita crujiente|cipolla croccante|cipolle croccanti|cipolle fritte|gebakken uitjes|gefrituurde uitjes|krokante uitjes"),
    ("gluten soy", "korean chile paste|korean red pepper paste|"
                   "gochujang|gochuchang|kochujang|ssamjang|koreanische chilipaste|korean chili paste|korean chilli paste|pate de piment coreenne"
                   "|pasta de chile coreana|pasta di peperoncino coreana|koreaanse chilipasta"),
    ("mustard", "sauces barbecue|salsas barbacoa|"
                "bbq sauce|bbq sosse|bbqsauce|bbqsosse|bbq saus|bbqsaus|barbecuesauce|barbecuesosse|barbecuesaus|barbecue sauce|barbecue sosse"
                "|barbecue saus|barbeque sauce|barbeque sosse|sauce barbecue|sauce bbq|salsa barbacoa|salsa de barbacoa|salsa barbecue|salsa bbq"
                "|grillsauce|grillsosse"),
    ("mustard", "cetrioli sottaceto|cetriolo sottaceto|"
                "gewurzgurk|cornichon|dillgurk|essiggurk|salzgurk|saure gurke|sauren gurke|saurer gurke|delikatessgurk|burgergurk|spreewaldgurk"
                "|spreewalder gurke|eingelegte gurke|gherkin|=pickle|=pickles|pickled cucumber|concombre marine|concombres marines|pepinillo"
                "|pepino encurtido|pepinos encurtidos|cetriolin|cetriolo sott aceto|cetrioli sott aceto|augurk"),
    # desserts and sweets
    ("eggs milk", "=flan|=flans|creme brulee|creme caramel|crema catalana|creme anglaise|vanillesauce|vanillesosse|natillas|mousse au chocolat"
                  "|chocolate mousse|chocolademousse|mousse de chocolate|mousse di cioccolato|mousse al cioccolato|schokomousse|=ice cream"
                  "|=ice creams|eiscreme|speiseeis|vanilleeis|schokoeis|schokoladeneis|glace a la vanille|glace vanille|=helado|=helados|=gelato"
                  "|roomijs|vanille ijs|vanilleijs|semifreddo|pavlova|bavarois|bayerische creme"),
    # (the names Fooodie itself writes instead of the brand, too: brands.PRODUCT, scan 2026-12-23 F7)
    ("milk soy", "schokolad|chocolat|chocolad|cioccolat|nutella|nuss nougat creme|hazelnut spread|crema de avellanas|pate a tartiner"
                 "|crema di nocciole|hazelnootpasta"),
    ("nuts", "nutella|nuss nougat creme|hazelnut spread|crema de avellanas|pate a tartiner|crema di nocciole|hazelnootpasta"),
    ("gluten milk", "griessbrei"),
    ("milk", "=vla|budino|hagelslag|kartoffelgratin|gratin dauphinois|tartiflette|toffee|karamellsauce|karamellsosse|raclette"),
    # fish and sea food made into something
    ("fish crustaceans eggs gluten soy", "surimi"),
    ("fish crustaceans molluscs", "bouillabaisse"),
    ("crustaceans molluscs", "paella"),
    ("fish soy", "sushi"),
    # 2026-12-24, gaps found in recipes and in reviews. The bare name of a dish counts as a whole word only: “Küchenmaschine” folds to
    # “kuchenmaschine”, “tarta” begins “tartar”
    ("gluten eggs milk", "=kuchen|=cake|=cakes|=gateau|=gateaux|=torta|=tarta|=tartas|=pastel|=pasteles|kuchenteig|kuchenboden|kuchenstuck"
                         "|obstkuchen|pflaumenkuchen|zwetschgenkuchen|kirschkuchen|nusskuchen|mohnkuchen|blechkuchen|hefekuchen|butterkuchen"
                         "|=borek|=boreks|=burek|=mit kuchen|=with cake|=with cakes"
                         "|=g cake|=g kuchen|=stuck kuchen|=slice of cake|=slices of cake|=gekauften kuchen"),
    ("gluten eggs", "=schnitzel|=schnitzels|backhendl|backhahnchen|backfisch|=breading"),
    ("gluten sesame", "=burger|=burgers|cheeseburger|hamburger|veggieburger"),
    ("gluten milk", "=doner|donerkebab|kouign amann|apple crumble|fruit crumble|crumble topping"),
    ("gluten", "donerfleisch|=durum|lahmacun|=pide|=1 pide|=2 pide|=pides|pidebrot|stuffing mix"),
    ("eggs mustard", "burgersauce|burgersosse|burger sauce|burger sosse|hamburgersaus|kartoffelsalat|potato salad|salade de pommes de terre"
                     "|ensalada de patata|insalata di patate|aardappelsalade"),
    ("mustard", "piccalilli|hot sauce|wasabi|krautsalat|=slaw|koolsalade"),
    ("sulphites", "krautsalat|coleslaw|=slaw|koolsalade|=cranberries|=cranberrys|dried cranberr|getrocknete cranberr|gedroogde cranberr|cranberry secchi"
                  "|horseradish|meerrettich|=kren|raifort|rabano picante|=rafano|mierikswortel"
                  "|backpflaume|dorrpflaume|=prunes|pruneaux|ciruela pasa|ciruelas pasas|prugne secche|uvas pasas|uva pasa"
                  "|=pasas|=g pasas|=de pasas|uvetta|uva passa"
                  "|rozijn|=krenten|korinthen|=currants|fruits secs|orejones|abricots secs|albicocche secche|gedroogde abriko|softaprikose"
                  "|getrocknete mango|dried mango|getrocknete feige|dried fig"),
    ("nuts peanuts sulphites", "studentenfutter|trail mix"),
    ("nuts sesame", "dukkah"),
    ("gluten nuts", "ajo blanco|ajoblanco"),
    ("milk nuts", "=korma"),
    ("milk", "aligot|labneh|=labne|ayran|=lassi|petit suisse|petits suisses|chantilly|butter chicken|tikka masala"),
    ("gluten eggs milk nuts", "cassata"),
    ("eggs", "advocaat"),
    ("soy", "=sprossen|sojasprossen|mungsprossen|mungobohnensprossen|bean sprout|beansprout|=tauge"),
    ("fish milk", "brandade"),
    ("fish", "ceviche|poke bowl|pokebowl|tarama|=roe|fischrogen|=rogen|skate wing|=rape cocido|=rape cortado|=rape pelado|=rape negro"
             "|=rape troceado|=rape a la|=rape asado"),
    ("fish crustaceans molluscs", "zarzuela"),
    ("fish crustaceans", "kimchi|laksa|tom yum|tom yam|tom kha"),
    ("crustaceans", "=bisque|=bisques"),
    ("crustaceans molluscs", "seafood|shellfish|schalentier|meeresfrucht|marisco|fruits de mer|frutti di mare|zeevrucht"),
    ("fish crustaceans eggs peanuts soy", "pad thai"),
    ("eggs peanuts", "gado gado"),
    ("peanuts", "=mafe"),
    # stock by its bare name. “caldo” is Italian for hot and “fondo” a bottom, “jus” is French for juice: there with a word beside them
    ("celery", "=stock|=stocks|=broths|=caldos|=l caldo|=ml caldo|=de caldo|=el caldo|=con caldo|=caldo de|=caldo casero|=caldo caliente|=caldo suave"
               "|=l fondo|=ml fondo|fondo di pesce|fondo di pollo|fondo de marisco|=fumet|=fumets"),
    ("gluten celery", "=die jus|=der jus|bratenjus|rotweinjus|portweinjus|schweinejus|huhnerjus|geflugeljus|rosmarinjus|krauterjus|kippenjus"),
    ("celery mustard", "=nurnberger|=thuringer|embutido|insaccat|charcuterie|vleeswaren|=aufschnitt|cold cuts|affettat|=fiambre|=fiambres"),
)

NOT_THE_DISH = {
    "tools with the name of a dish": (
        "spatzlepresse", "spatzlehobel", "spatzlebrett", "spatzlereibe", "spatzlesieb", "waffeleisen", "waffle iron", "waffle maker", "wafelijzer",
        "crepepfanne", "crepe pan", "pancake pan", "pfannkuchenwender", "lasagneform", "lasagne form", "lasagna pan", "muffinblech", "crepeplatte",
        "quicheform", "quiche form", "quiche dish", "muffin tin", "muffin tray", "muffin pan", "muffin cup", "muffin case", "muffin liner",
        "cupcake liner", "cupcake case", "keksausstecher", "platzchenausstecher", "cookie cutter", "cookie sheet", "biscuit cutter", "koekjesvorm",
        "moule a muffins", "moules a muffins", "moule a tarte", "moule a cake", "moule a brioche", "stampo per muffin", "molde para muffins", "muffinvorm",
        "pizzastein", "tortenplatte", "tortenring", "kartoffel stampfer", "potato masher",
        "pizza stone", "pizzablech", "pizzaschneider", "pizza cutter", "pizza pan", "pie dish", "pie tin", "pie plate", "pie pan",
        "brownieform", "brownie tin", "brownie pan", "donutform", "donutblech", "donut pan", "gugelhupfform", "waffelplatte",
        "pfannkuchenpfanne", "quiche tin", "flan tin", "flan dish", "flan ring", "souffle dish", "crepe maker", "pie weight", "cookie scoop",
        "cookie press", "cookie tray", "poele a crepes", "plat a tarte", "cercle a tarte", "stampo per crostata", "stampini per muffin",
        "padella per crepes", "molde para flan", "molde para bizcocho", "quichevorm", "pannenkoekenpan", "poffertjespan", "koekjessteker",
        "sushimatte", "sushimat", "paellapan", "paella pan", "paellapfanne", "paellera", "pizza oven", "pizzaofen", "pizzaschaufel", "pizzasteen",
        "pizza peel", "pizza wheel",
        "jedes stuck kuchen", "pro stuck kuchen",
        "cake pan", "cake tin", "cake ring", "cake stand", "cake rack", "cake board", "cake tester", "cake mould", "cake mold", "cake form",
        "cakevorm", "kuchen form", "sandwich bag", "ice cream scoop", "ice cream maker", "ice cream machine"),
    "spices and sauces for a dish": (
        "lebkuchengewurz", "spekulatiusgewurz", "pfefferkuchengewurz", "gingerbread spice", "pumpkin pie spice", "apple pie spice", "speculaaskruiden",
        "koekkruiden", "pizzagewurz", "pizzakruiden", "pizzasauce", "pizzasosse", "pizza sauce", "pizzatomaten", "waldorfsalz"),
    "rice for a dish, and waffles of rice or maize": (
        "sushireis", "sushi rice", "riz a sushi", "arroz para sushi", "riso per sushi", "sushirijst", "paellareis", "paella rice",
        "arroz para paella", "arroz de paella", "riz a paella", "sushi reis",
        "reiswaffel", "maiswaffel", "rijstwafel", "maiswafel"),
    "other meanings": (
        "wafer thin", "ciboulette", "semi tosti", "pudina", "nugget of", "pies de cerdo", "pie de cordero", "al pie", "trifle more", "chou roux",
        "choux roux", "cheveux roux", "recept printen", "papier gaufre"),
    "a cake of rice or soap, a colour, a slice of an apple": ("rice cake", "apfel schnitzel", "cake of soap", "cake of rice", "cake of yeast",
                                                         "pastel colour", "pastel color", "pastel de jabon"),
    "a boil, not a stock": (
        "a gros bouillon", "a petit bouillon", "a gros bouillons", "a petits bouillons", "au premier bouillon",
        "le premier bouillon", "aux premiers bouillons"),
    "icing sugar": ("sucre glace",),
}

# the same for one group only: a base for a pizza holds no cheese, a pasta sheet no milk, German Nougat no egg
_BABA: dict[str, tuple[str, ...]] = {"baba ganoush is an aubergine dip, no baba au rhum": ("baba ganoush", "baba ghanoush", "baba ganous")}
# a name that only looks like a sausage or a curry spice: a schnitzel, a cake, a sweet, the leaves of the curry tree
_NO_SAUSAGE: dict[str, tuple[str, ...]] = {
    "Viennese dishes, flour and coffee, a cake, a green sauce, sweets of chocolate and marjoram are no sausage; the worst": (
        "wiener schnitzel", "schnitzel wiener art", "wiener art", "wiener backhendl", "wiener griessler", "wiener kaffee",
        "wiener kalbsschnitzel", "wiener gulasch", "wiener apfelstrudel", "wiener boden", "frankfurter sosse",
        "frankfurter kranz", "nurnberger lebkuchen", "nurnberger elisenlebkuchen", "thuringer kloss",
        "thuringer klosse",
        "thuringer rostkuchen", "salame al cioccolato",
        "salame di cioccolato", "saucisson au chocolat", "salchichon de chocolate", "wurstkraut", "the worst", "at worst", "worst case"),
    "curry leaves are the leaves of a tree": (
        "curry leaf", "curry leaves", "curryblatt", "curryblatter", "feuille de curry", "feuilles de curry", "hoja de curry", "hojas de curry",
        "foglie di curry", "kerrieblad", "kerrieblaadjes")}
_MINCE: dict[str, tuple[str, ...]] = {"minced beef, no bun": (
    "hamburger meat", "burger meat", "hamburger hack", "burger hack", "ground hamburger")}
_TOFU: dict[str, tuple[str, ...]] = {"a cake of tofu is a block (soy all the same)": ("cake of tofu", "cakes of tofu", "cake of tempeh")}
_CAKE_FLOUR: dict[str, tuple[str, ...]] = {"flour for cakes is wheat only": ("cake flour",)}
NOT_IN: dict[str, dict[str, tuple[str, ...]]] = {
    "milk": {**_BABA, **_TOFU, **_CAKE_FLOUR, "dough, flour and sheets for a dish": (
        "pizzateig", "pizzaboden", "pizzamehl", "pizza dough", "pizza base", "pizza flour", "pate a pizza", "masa de pizza", "masa para pizza",
        "impasto per pizza", "pizzadeeg", "pizzabodem", "pizzastufe", "lasagneplatte", "lasagneblatter", "lasagne sheet", "lasagna sheet",
        "lasagnebladen", "lasagnenudel", "feuilles de lasagne", "placas de lasana", "cannelloni rohre", "cannelloni rohrchen", "cannellonirohre",
        "cannellonirohrchen"),
        "lard and cocoa butter": ("manteca de cerdo", "manteca de cacao"),
        "Dutch plant milk with less fat": (
            "halfvolle kokosmelk", "halfvolle sojamelk", "halfvolle havermelk",
            "halfvolle amandelmelk", "halfvolle rijstmelk"),
        "a masher, browned onions, a baking dish": (
            "*kartoffelstampfer*", "*karamellisier*", "plat a gratin", "plats a gratin", "gratin dish")},
    "celery": {**_NO_SAUSAGE, "a sauce of herbs, no sausage (it does hold mustard)": (
        "frankfurter grune sosse", "frankfurter gruner sosse", "frankfurter grunen sosse", "frankfurter grune sauce"),
               "a pot, and what is at hand": (
        "the stock pot", "a stock pot", "your stock pot", "large stock pot", "big stock pot", "heavy stock pot",
        "deep stock pot", "fill stock pot", "stock up on", "keep in stock", "some in stock", "have in stock", "always in stock",
        "out of stock", "rolling stock", "stock brokkoli"),
               "fondue and fondant are no stock": ("*fondue*", "*fondant*"),
               "French fond is a bottom or a pastry case, too (in a step: allergens.NOT_FOOD)": (
                   "fond d eau", "fond d huile", "fond de tarte", "fonds de tarte",
                   "fond de tartelette", "fonds de tartelette", "fond de pate", "fonds de pate", "fond de biscuit", "fond precuit",
                   "fond d artichaut", "fonds d artichaut"),
               "to like something (Dutch “fond of water” is stock or water)": (
                   "are fond of", "is fond of", "re fond of", "m fond of", "not fond of",
                   "very fond of", "especially fond of")},
    "mustard": {**_NO_SAUSAGE, "to pickle is a verb": ("pickle the", "to pickle", "pickle overnight")},
    "gluten": {**_BABA, **_MINCE, **_TOFU, "rice and glass noodles": ("rijstnoedel", "glasnoedel"),
               "a carton, a screw top, flakes of salt, bran of rice": (
                   "bricks de caldo", "bricks de leche", "bricks de nata", "bricks de tomate", "tapa de rosca",
                   "tapon de rosca", "sal en copos", "copos de sal", "copos de chile", "copos de coco", "rice bran")},
    "molluscs": {"shells of sweets and eggs": (
        "coques de macaron", "coques de macarons", "coques de meringue", "coques de meringues", "coques en chocolat",
        "coques de chocolat", "coquille d oeuf", "coquille de l oeuf", "coquille des oeufs")},
    "sesame": _MINCE,
    "sulphites": {"dry white beans, rice": ("dry white bean", "dry white beans", "dry white rice"),
                  "fresh currants are berries": (
                      "red currant", "black currant", "white currant", "redcurrant", "blackcurrant"),
                  "fresh cranberries are not dried": (
                      "fresh cranberries", "frozen cranberries", "frische cranberries", "frische cranberrys", "frischen cranberries")},
    "soy": {"sprouts of other plants": ("alfalfa sprossen", "kresse sprossen", "brokkoli sprossen", "radieschen sprossen")},
    "fish": {"the meat of a roe deer": ("roe deer", "roe venison"),
             "to fold and to grate": (
                 "plie la pate", "plie la feuille", "plie la serviette", "plie le papier",
                 "plie les bords", "plie le tout",
                 "raya la zanahoria",
                 "raya las zanahorias", "raya la cascara", "raya la piel", "raya el limon", "raya el queso",
                 "raya el calabacin", "raya el jengibre", "raya el tomate", "raya los tomates")},
    "crustaceans": {"a vegan curry paste has no shrimps": (
        "vegane currypaste", "vegane curry paste", "vegane thai curry paste", "vegane thai currypaste", "vegane rote currypaste", "vegane rote curry paste",
        "vegane grune currypaste", "vegane gelbe currypaste", "vegan curry paste", "vegan thai curry paste", "vegan red curry paste", "vegan green curry paste",
        "pate de curry vegane", "pate de curry vegan", "pasta de curry vegana", "pasta di curry vegana", "vegan currypasta", "vegan rode currypasta")},
    "eggs": {**_BABA, **_TOFU, **_CAKE_FLOUR, "German Nougat is nuts and cocoa": ("nuss nougat", "nussnougat"),
             "yellow peppers": tuple(f"{colour} et {n}" for colour in ("rouges", "verts")
                                     for n in ("1 jaune", "2 jaunes", "3 jaunes"))},
}


# the bare name of a dish, in the ingredients only: in a step it is what the recipe makes (“Kuchen auskühlen lassen”, “Form 4 burgers”)
LINES_ONLY = frozenset((
    "kuchen", "cake", "cakes", "gateau", "gateaux", "torta", "tarta", "tartas", "pastel", "pasteles", "schnitzel", "schnitzels", "burger", "burgers",
    "hamburger", "hot sauce", "pide", "pasas", "crumble"))


def _by_group():
    res: dict[str, tuple[set[str], set[str]]] = {}
    for allergens, words in (*DISHES, *allergen_words.WORDS):
        for key in allergens.split():
            words_, whole = res.setdefault(key, (set(), set()))
            for w in words.split("|"):
                (whole if w.startswith("=") else words_).add(w.lstrip("="))
    return res


BY_GROUP = _by_group()
