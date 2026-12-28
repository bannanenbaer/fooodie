# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""More words for the allergens, found on 2026-12-28 by going through recipes in six languages: other spellings,
plurals, kinds of cheese, fish and pasta, and products by their everyday name. In doubt they warn.

WORDS: allergens -> words, written as in allergen_dishes.DISHES (they are read together).
MEANT: what a text means without saying it in one word, e.g. “whole or oat milk” is cow's milk, too. A pattern and the
food that is looked at as well. The patterns go to the card as they are, so they keep to what Python and old browsers
read alike (no lookbehind), and see a text in lower case without accents (allergens._letters).
"""

WORDS = (
    ("celery",
     "=1 dado|=2 dadi|=anade caldo|=anadir caldo|avecrem|bouillonpoeder|=bouillons|bouillontablet|bouquet garni"
     "|bruhpaste|caldo concentrado|caldo dashi|=consome|=consomme|=consommes|dadi vegetali|dado di carne"
     "|dado granulare|dado vegetale|delikatessbruhe|gemusesuppe|glace de viande|groentenbouillon|jugo de carne"
     "|juliana de verduras|jus de boeuf|jus de viande|jus de volaille|kipbouillon|kippebouillon|klare suppe"
     "|kruidenbouillon|kruidenmix voor soep|=kub|legumes a pot au feu|legumes du pot|macedoine|=mas caldo|mirepoix"
     "|=old bay|onion soup mix|oxo cube|paddenstoelenbouillon|para caldo|pastilla caldo|=potee|puchero|=ragu"
     "|rindsbouillon|rindsbruhe|rindsfond|rindsuppe|=sedani|soepkruiden|soffritto|=sofrito|sopa de sobre"
     "|sopa de verduras|sopa juliana|soupe en sachet|suppenbund|suppenwurze|=taza caldo|=tazas caldo|vaso caldo"
     "|=verter caldo|vleesblokje|vleesbouillon|wurzelwerk"),
    ("celery gluten",
     "juspoeder"),
    ("celery gluten milk",
     "cream of mushroom soup"),
    ("celery gluten soy",
     # (and what Fooodie writes instead of the brand: brands.PRODUCT)
     "assaisonnement liquide|condimento liquido|flussigwurze|liquid seasoning|=maggi|maggiblokje|sazonador liquido"
     "|vloeibare smaakmaker"),
    ("celery mustard",
     "=brats|chistorra|crepinette|=diot|=diots|=frankfurt|=frankfurts|gehaktkruiden|=kalbsbrat|=knacks|=mett"
     "|ras el hanout|=salume|=salumi|txistorra"),
    ("crustaceans",
     "araignee de mer|=astici|belacan|bouquets roses|buey de mar|canocchi|carabinero|centoll|crawfish|etrille"
     "|=galeras|granseola|jaiba|krevette|mazzancoll|nasi goreng kruidenpasta|nasipasta|=necora|=necoras|percebe"
     "|quisquilla|salsa americana|sambal badjak|sambal terasi|sambal trassi|sauce americaine|sauce nantua|=scampo"
     "|schaal en schelpdier|tourteau|=trasi|=trassi|txangurro"),
    ("crustaceans fish gluten molluscs",
     "fideua"),
    ("crustaceans fish molluscs",
     "arroz a banda|caldereta|misto mare|misto scoglio|suquet"),
    ("eggs",
     "=1 chiara|=1 jaune|=2 chiare|=2 jaunes|=3 chiare|=3 jaunes|=4 chiare|=4 jaunes|=5 jaunes|=6 jaunes|=8 jaunes"
     "|ajoaceite|=albumi|avec jaune|badigeonner de jaune|beat the whites|beat whites|bioei|blancs en neige"
     "|blancs fermes|blancs montes|crema chantilly|crema inglese|crema quemada|creme renversee|dacquoise|=des jaunes"
     "|dooier|=dorure|=dotter|=eimassa|=eimasse|=eimelange|=eimengsel|=eimischung|=eipoeder|=eisalade|eistruif|=eitje"
     "|=eitjes|frittatin|huevina|kippenei|kwartelei|=les blancs des|=les jaunes|marshmallow fluff|meringh|ovett"
     "|ovoproduct|=ponche|=revuelto de|roerei|=rouille|royal icing|sabayon|salade nicoise|sauce mousseline|scharrelei"
     "|schuimpje|shakshuka|tocino de cielo|tortilla de patata|tortilla espanola|tortilla francesa|whisk the whites"),
    ("eggs fish gluten soy",
     "bastoncini di granchio|batonnet de crabe|batonnets de crabe|crab stick|krabstick|palitos de cangrejo"),
    ("eggs gluten",
     "apanad|arancine|arancini|backerbse|battered|chicken tender|eierkoek|eiernoedel|=empana|=empanar"
     "|escalope milanaise|escalopes milanaises|fresh pasta|frische pasta|garganelli|gnocchetti|impanar|=klops|=klopse"
     "|langue de chat|langues de chat|milanesa|=panare|=panee|paneer de|paneer het|=panees|=paner|=panez|pasta fresca"
     "|pates fraiches|poisson pane|poissons panes|quarkkeulchen|=reboza|rebozar|rosquilla|salame al cioccolato"
     "|san jacobo|scotch egg|sponge finger|trifle sponge|verse pasta|wiener kalbsschnitzel"),
    ("eggs gluten milk",
     "alfajor|appeltaart|bitterbal|blondie|bouchee a la reine|bouchees a la reine|=brisee|=budin|cakebodem|=cakeje"
     "|=cakejes|=canele|=caneles|cannele|cappellacci|challah|choutaart|colomba pasquale|=cornetti|entaart|far breton"
     "|=friand|=friands|=frolla|frollin|gnocco fritto|gougere|krentenbol|kwarktaart|=medialuna|=medialunas|milhoja"
     "|mille feuille|millefeuille|murbteig|paris brest|plumcake|=pouding|raviole|roomtaart|=roscon|roze koek|=sable"
     "|=sables|=sobao|=sobaos|=sufle|taartbodem|=taartje|=taartjes|tartaleta|tortelli|tortenboden|=vlaai|zimtschnecke"),
    ("eggs gluten milk nuts",
     "bakewell|gevulde koek"),
    ("eggs milk",
     "bolletje ijs|bolletjes ijs|boule de glace|boules de glace|budini|eggnog|erdbeer eis|erdbeereis|=flanes"
     "|=glace a l|=glace au|=glace aux|=kugel eis|=kugeln eis|lemon curd|milcheis|nuss eis|nusseis|schepijs"
     "|schoko eis|schokoladen eis|softeis|softijs|vanille eis|vanillevla|zitronen eis|zitroneneis"),
    ("eggs milk mustard",
     "=grune sauce|=grune sosse"),
    ("eggs mustard",
     "ailloli|=allioli|chilimayo|cocktailsaus|ensaladilla|filet americain|frietsaus|gribiche|kewpie|knoblauchmayo"
     "|krautermayo|limettenmayo|mahonesa|majon|mayonas|miracle whip|ravigot|salsa de hamburguesa|sandwichspread"
     "|sauce andalouse|=sauce burger|sauce samourai|srirachamayo|steak tartare|tartare de boeuf|tartare sauce"
     "|thousand island|truffelmayo|whiskysaus"),
    ("eggs nuts",
     "ricciarelli"),
    ("fish",
     "=1 alice|abadejo|ahi tuna|=aiglefin|albacore|alice sott|anchoiade|=angulas|arctic char|aringh|bacaladilla"
     "|bacaladito|=bagre|=bar entier|=barbue|barramundi|bar de ligne|=bars entiers|=bars vides|basa fillet"
     "|basafilet|bokking|bonite|botervis"
     "|bourride|branzin|=breme|=cardine|carrelet|caviale|=cazon|=cefalo|=cernia|chanquete|colinot|=congre|=congres"
     "|congrio|=dentice|dos de bar|dos de lieu|=egli|eglifilet|emperador|eperlan|=espadon|esturgeon|farcir le bar"
     "|farcir les bars|felchen|filet de julienne|filet de lieu|filet de perche|filet du bar|filets de julienne"
     "|filets de lieu|filets de perche|filets du bar|filetti di alice|=g ahi|=g basa|gallinella|=germon|goberge"
     "|=gramos rape|gravadlax|gravlax|=griet|=grondin|=grondins|=gulas|hechtklosschen|=heek|heekfilet|=hoki"
     "|huachinango|=huevas|john dory|=jurel|=jureles|=karper|katsuobushi|kaviaar|lekkerbek|=leng|lengfilet|=lompe"
     "|=lompo|=lottes|=loup|=lox|marmitako|meerval|=melva|=mero|merou|mojama|mojarra|=morue|=mulet|=mulets|nasell"
     "|nuoc nam|=omble|=pageot|palingfilet|palombo|palometa|=panga|pangafilet|=pargo|pave de bar|paves de bar"
     "|pejerrey|=perca|perche du|=perches|perrins|=persico|pescait|pescatrice|=pesci|pesciolin|pijota|pilchard"
     "|pissaladier|pladijs|platess|platija|=plie|pollack|=raies|=rape y|rascasse|=raya|=renke|=renken|ricciola"
     "|=robalo|rode mul|rode poon|roggevleugel|=rombo|roodbaars|rotbarbe|=roussette|=roussettes|saint pierre"
     "|salade nicoise|salsa inglesa|=sar|=sarde|sauce anglaise|schillerlocke|schlemmerfilet|scholfilet|scorfano"
     "|sebaste|sgombr|=silure|=skate|skreifilet|sliptong|sogliol|=spada|spigola|spigole|=sprot|sprotje|steinbeisser"
     "|=steur"
     "|steurfilet|stokvis|=stor|storfilet|storione|tapenade|tarbot|thonine|tobiko|tongrolletje|tonnat|tranci di spada"
     "|=trote|unagi|ventresca|victoriabaars|visblok|visbouillon|viscurry|visfond|visgehakt|viskoek|vismix|vitel tonne"
     "|vivaneau|whitebait|witvis|worchester|worstershire|=zeevis|zeewolf|zonnevis|zwaardvis"),
    ("gluten",
     "anelletti|angel hair|=bao|bapao|=barquillos|barra rustica|bastogne|=bigoli|bisquick|=bles|bocadillo|=bolillos"
     "|bolleria|=bollo|=bollos|boterham|boulghour|boulgur|=bran|bread roll|bretzel|=brezen|=brezn|=bricks|=brise"
     "|=bulgar|bulghur|burghul|buttertoast|cabellin|cabello de angel|cabellos de angel|calamarata|calzone|canape"
     "|capellini|=caracolas|casarecce|caserecce|cavatappi|cavatelli|=cereales|=cereali|chapata|chapati|cheveux d ange"
     "|chitarra|coca de verduras|=colines|=copos|corn flakes|cous cous|crescent roll|=crostoni|=crozets|crumpet"
     "|crusca|crusty roll|=de mie|dinner roll|ditalini|=e 00|=ebly|egg roll|eiermie|einbrenn|=elbows|=engrain"
     "|espagueti|=espirales|fajita|farfalline|=farina 00|fettucce|feuille de brick|feuilles de brick|fill the rolls"
     "|=fillo|filoblatt|=filone|filovel|fond precuit|fonds precuits|fougasse|fregola|fresell|=friselle|=froment"
     "|g di bavette|g di pipe|=g mie|garganelli|gemout|=gofio|=gort|=gressins|guinness|hamburgerbol"
     "|hamburguesa con queso|hamburguesas con queso|hoagie roll|hogaza|hoja de brick|hojas de brick|hornli"
     "|ice cream cone|jumbo shells|kaiser roll|=knacke|knackebrod|knackebrot|koekkruimel|korn flocken|kornflocken"
     "|kracker|kritharaki"
     "|bottle of lager|lager beer|the lager|=can lager|=cl lager|=l lager|=ml lager|=langos|laugengeback"
     "|laugenstange|lavash|=lazos|=le bavette|lekkerbek|=levain|lievito madre|lo mein"
     "|low sodium soy|mafaldine|malloreddus|=manti|mariakaak|masa brisa|masa madre|=matza|matzah|matzo|mezze maniche"
     "|=miche|mie nest|mie nudel|mienest|=miso|=mollete|=molletes|=mollica|=mout|moutextract|=nans|noedel|=nouille"
     "|=nouilles|=o 00|oblaten|=oblea|=obleas|on the toast|ontbijtgranen|=orges|pagnotta|=pajaritas|pancarre|pancito"
     "|panecito|=pani|panzanella|paratha|parelgort|pastela|pastilla marocaine|=pastina|pastis breton|pelmeni|=pennes"
     "|pennoni|phyllo|picatoste|=pici|pierogi|=pils|pilsener|pilsner|=pinsa|pipe rigate|=pistolet|=pistolets"
     "|pizzoccheri|porridge|potsticker|pumpernickel|=queque|rebanadas de molde|rebanadas de pan|reduced sodium soy"
     "|reginette|rice krispies|risoni|=rosca|=roscas|roti canai|roti prata|=roti s|rotini|rotivel|rotolo di brise"
     "|salsa inglesa|saltine|=salvado|salzstange|sandwichtoast|sauce anglaise|schiacciata|schrippe|scialatielli"
     "|=sedani|self raising|self rising|semolino|sfiha|=singer la|=singez|sneetjes bruin|sneetjes casino"
     "|sneetjes volkoren|sneetjes wit|=soba|soepstengel|=soes|=soesje|=soesjes|=somen|spagetti|spread the toast"
     "|=stelline|=stout|strozzapreti|=stuffing|tallarin|=taralli|tarallini|=tartine|=tartines|=teleras|tigelle"
     "|=tipo 0|=tipo 00|toast the rolls|=toastie|=toasties|=toastjes|toastscheibe|tonnarelli|tostar las rebanadas"
     "|=tostas|tramezzin|trenette|=trofie|vlammetjes|=wecken|weckerl|wokmie|worcester|worstershire|yakisoba"
     "|yufkablatt|=ziti|zoete soja"),
    ("gluten milk",
     "bastognekoek|=crumble|=digestive|=digestives|feuillete|flapjack|galette bretonne|galettes bretonnes|galletita"
     "|kaasstengel|koniginpastete|milhoja|mille feuille|millefeuille|palet breton|palets bretons|pie shell|tart shell"
     "|tartaleta|tarteboden|tartlet shell|vol au vent"),
    ("gluten milk soy",
     "=oreo|=oreos"),
    ("gluten molluscs soy",
     "oester saus|oestersaus"),
    ("gluten nuts",
     "beerenmusli|cruesli|muslimischung|nussmusli|schokomusli"),
    ("gluten soy",
     "austern sauce|austern sosse|dark soy|light soy|oyster flavored sauce|oyster flavoured sauce|salsa de soya"
     "|salsa di soja|salsa soia|salsa soja|sauce au soja|sauce de soja|sauce soya|=shoyu|=sillao|soja sauce|soja saus"
     "|soja sosse|soysauce"),
    ("milk",
     "aardappelpuree|alfredo|arequipe|babybel|=bailey s|=baileys|beaufort|becher schlag|blauwschimmel|bleu d auvergne"
     "|=bleu de|bocconcini|=bol ijs|=bollen ijs|boursin|=brebis|briesaus|brocciu|=brousse|burrat|cabecou|cabrales"
     "|=cacio|caciocavallo|caciotta|cajeta|cambozola|cancoillotte|=cantal|=caprini|=caprino|carambar|caramel sauce"
     "|caramelle mou|=caramels|caramelsaus|castelmagno|chaource|=chevre|=chevres|=colby|cotija|=cottage|creamy mash"
     "|creamy puree|creamy sauce|creamy topping|cremiges puree|crescenza|=crottin|=crottins|=de bleu|del casar"
     "|di sfoglia|=di toma|double gloucester|emmenthal|epoisses|faisselle|fetablok|fetawurfel|formaggella"
     "|fourme d ambert|fromage abondance|=fudge|=g d abondance|=g swiss|geraspte belegen|=ghi|=goudse|=gratin"
     "|groviera|gruviera|half and half|=halfvolle|halvarin|hangop|havarti|idiazabal|jong belegen|jongbelegen|karamell"
     "|karamelsaus|kartoffelpuree|kartoffelstampf|=kiri|koffieroom|lacteo|laguiole|latticello|livarot|maasdam|=mahon"
     "|manjar blanco|=manteca|margarin|maroilles|mashed potato|mimolette|mon chou|monchou|montasio|monterey jack"
     "|morbier|mozarel|mozzarell|muenster|=munster|muzzarel|ossau iraty|oude amsterdam|pasta sfoglia|pelardon"
     "|pepper jack|pistou|pont l eveque|primo sale|provola|pure de papa|pure de patata|pure di patate|puree de patate"
     "|puree de pommes|quartirolo|quesillo|quesito|red leicester|reggiano|robiola|rocamadour|=roncal|roommengsel"
     "|roomsaus|roomsoep|saint marcellin|saint moret|saint nectaire|=salers|salted caramel|sauce au bleu|sbrinz"
     "|scamorz|=siero|=slices swiss|sottilett|squacquerone|stracciatella|swiss slices|tete de moine|tetilla"
     "|=toma fresca|toma piemontese|=tomme|vache qui rit|vacherin|valtellina|wensleydale|yahourt|yogourt|ziegenrolle"
     "|zuivel"),
    ("milk nuts soy",
     "chocopasta"),
    ("milk soy",
     "=choc|dark choc|ganache|milk choc|nocilla|=schoko|schokosauce|schokososse|white choc"),
    ("molluscs",
     "alikruik|amande de mer|amandes de mer|=arselle|austern sauce|austern sosse|berberecho|bucarde|cannolicch"
     "|cappesant|chirla|=chocos|cholga|chopit|=choros|clovisse|=cockles|=conch|=coques|=coquille|=coquinas"
     "|couteaux de mer|encornet|fasolari|jacobsschelp|=jibia|kokkel|=lapas|=locos|=lumaca|=machas|misto mare"
     "|moscardin|=navajas|ormeau|=ostiones|oyster flavored sauce|oyster flavoured sauce|periwinkle|pieuvre|polipett"
     "|=polipi|=polipo|=polpi|=pota|=praire|=praires|pulpit|puntillita|=rabas|=rejos|=supion|=supions|=telline"
     "|=tellines|totanett|=totani|venusschelp|=vernis|volandeira|=winkles|=wulken|zamburina"),
    ("mustard",
     "=achard|=achards|banderilla|branston|=cari|=colombo|einmachgewurz|encurtido|garam masala|giardiniera|=gurkchen"
     "|gurkengewurz|=madras|piccalilly|pickling spice|=relish|saure gurkchen|=savora|vadouvan"),
    ("nuts",
     "amandine|=aveline|=avelines|banketspijs|bitterkoekje|=caju|calisson|carquinyoli|cerneaux|cobnut|congolais"
     "|=crocant|dacquoise|dominostein|ferrero|filbert|fruits a ecale|fruits secs|frutta secca|geraspte klapper"
     "|gherigli|gianduia|gianduiott|=granillo|=guirlache|klapperrasp|=maranones|marsepein|melange etudiant|=mendiant"
     "|=mendiants|nocilla|=noga|orgeat|orzata|pacane|pan de cadiz|panellet|picada catalana|picada de almendra|pignoli"
     "|pinenut|pinolata|pinolo|=rocher|salame al cioccolato|=santen|seroendeng|serundeng|=spijs|studentenhaver|touron"),
    ("nuts peanuts",
     "=cacahue|=manises"),
    ("peanuts",
     "apennoot|borrelnoot|cacahouet|katjang|monkey nut|olienoot|seroendeng|serundeng|studentenhaver"),
    ("peanuts soy",
     "kipsate|=sateh|satestok|varkenssate"),
    ("sesame",
     "bollo de hamburguesa|bollos de hamburguesa|=buns|burger buns|burgerbrotchen|burgerbun|everything bagel|=falafel"
     "|hamburgerbroodje|hoemoes|hommos|hoummos|hoummous|hoummus|houmos|humous|pain a burger|pain a hamburger"
     "|pain burger|pains a burger|pains a hamburger|pains buns|pains burger|pan de hamburguesa|pan para hamburguesa"
     "|panes de hamburguesa|=simit|tehina|zahtar|=zatar"),
    ("soy",
     "bean curd|beancurd|black bean sauce|chili bean paste|chilli bean paste|doenjang|doubanjiang|douchi"
     "|fermented black bean|feves germees|haricot mungo|haricots mungo|lecithin|liquid aminos|mungobohne"
     "|proteines vegetales texturees|schwarze bohnen sauce|tahoe|=tempe|textured vegetable protein|tofou|=tvp"
     "|veganes hack|vegetarisch gehakt|vegetarisches hack|=yuba"),
    ("sulphites",
     "abricots seches|albaricoques secos|albarino|apfelringe|arandanos secos|balsamique|banyuls|bicchiere di bianco"
     "|=bourgogne|candied peel|canneberges sechees|chardonnay|chianti|choucroute|chucrut|ciruelas secas|=cranberry s"
     "|=crauti|cremant|=cren|damascos secos|=datiles|=datteri|denocciolate secche|deshidratad|dried apple|dried cherr"
     "|dried pear|dry white|fichi secchi|figues sechees|figues seches|fruits confits|frutta disidratata"
     "|frutta essiccata|gedroogd fruit|gedroogde dadel|gedroogde pruim|gedroogde vijg|getrocknete pflaume"
     "|getrocknete tomate|giardiniera|glace cherr|=glas port|glas weissem|glas weisser|glass of port|=glass of white"
     "|higos secos|=jerez|krentenbol|lambrusco|=las pasas|=madere|mangue sechee|=manzanilla|=martini|=mirin"
     "|mixed peel|=ml port|=modena|moscatel|mosto cotto|=muscat|noilly|=oporto|orangeat|passito|pedro ximenez|=pineau"
     "|pinot|pomodori essiccati|=porto|pruimedant|riesling|=rioja|=rode port|rossi essiccati|rossi secchi|ruby port"
     "|=sangria|sauerkraut|sauvignon|=sidra|=sidro|spumante|studentenhaver|sun dried tomato|sundried tomato"
     "|tawny port|=the port|trockener weisser|trockenpflaume|tutti frutti|txakoli|uva secca|vermout|=vermut"
     "|=witte port|=xeres|zibibbo|zitronat|zuurkool"),
)

# a word written without umlauts (“Kaese”, “Haselnuesse”): it is looked at with ä, ö, ü as well. Not the short ones
# (Spanish “buen”) and not the two Dutch words that are an exclusion as they are
NO_UMLAUT = r"\b(?=[a-z0-9]{5})(?!boekweit|butternut)[a-z0-9]*[aou]e[a-z]+"

# a word for the ordinary kind, before “or” (“whole or oat milk”) or behind it (“lait de soja ou de vache”)
_PLAIN = (r"(?:whole|regular|normal[a-z]*|plain|skim(?:med)?|semi[ -]skimmed|full[ -]fat|low[ -]fat"
          r"|dairy|cow(?:['’]?s)?|kuh|fettarme|haltbare")
_OR = r"(?:[ -]+(?:or|oder|ou|o|of|und|and)\s+|\s*/\s*)(?:[a-z'’]+[ -]+){0,3}?[a-z]*"
# both the same plant product, however joined: “light or full-fat coconut milk”, “light/plain soy milk”. Only two of a
# kind: “regular or unsweetened almond milk” may well be cow's milk or almond milk
_FAT = (r"(?:light|regular|normal(?:e[nrs]?)?|plain|(?:full|low|reduced)(?:[ -]fat)?|fettarme|haltbare|(?:half)?volle"
        r"|magere)")
_TASTE = r"(?:plain|vanilla|(?:un)?salted|(?:un)?sweetened|(?:un)?gesusste|(?:on)?gezoete)"
_JOINED = r"(?:\s+(?:and\s*/\s*or|and|or|und|oder|en|of)\s+|\s*/\s*)"
_SAME_PLANT = (r"\b(?!(?:" + _FAT + _JOINED + _FAT + "|" + _TASTE + _JOINED + _TASTE + ")"
               r"\s+(?:(?:coconut|soya?|oat|almond|rice|cashew|peanut|cocoa)\b"
               r"|(?:kokos(?:nuss|noot)?|soja|hafer|haver|a?mandel|reis|rijst|cashew)[ -]?(?:milch|melk|drink)\b))")
_BEHIND = r"\b[^.,;:!?()\n]{0,40}?(?:\s(?:ou|o|of|e|et|y)\s+|\s*/\s*)(?:de\s+|di\s+|d['’])?"
_FOOD_BEFORE_WRAP = (r"\b(?:an?|the|each|every|your|roll|fold|place|lay|put|warm|heat|serve|fry|on|de|een|elke|iedere)"
                     r"(?:\s+(?!(?:plastic|cling|saran|foil|film|paper|and|then|or|to|wrap)\b)[a-z]+){0,2}\s+wrap\b")
_BAKED = r"(?:pate|appareil|preparation|melange|chocolat|caramel|mousse|ganache|biscuit|compote)\b"
_CLAUSE = r"[^.;:!?\n]"                    # … of a French step
_IN_THE_MOULES = (r"(?:(?!\b" + _BAKED + r")" + _CLAUSE + r"){0,300}?\bdans\s+(?:les|vos)\s+moules\b"
                  r"(?!\s+(?:beurre|graisse|chemise|farine|individuel|a\s|en\s|aux\s))")
MEANT = (
    (_SAME_PLANT + _PLAIN + ")" + _OR + r"(?:milk|milch|melk)\b", "Kuhmilch"),
    (_SAME_PLANT + r"(?:(?:half)?volle|magere)(?:\s+of\s+|\s*/\s*)[a-z]*melk\b", "Kuhmilch"),
    (_SAME_PLANT + _PLAIN + r"|double|single|sour|heavy|whipping|salted|unsalted)" + _OR
     + r"(?:cream|sahne|butter|boter|room)\b", "Butter"),
    (r"\b(?:lait|leche|latte|[a-z]*melk|creme|crema|mantequilla|beurre|burro)" + _BEHIND
     + r"(?:vache|vaca|brebis|chevre|cabra|oveja|mucca|capra|vaccino|entier|entera|intero|demi|ecreme"
       r"|(?:semi)?desnatada|evaporada|condensada|fraiche"
       r"|normale?|volle|halfvolle|magere|koe[a-z]*)\b", "Kuhmilch"),
    (r"\b" + _PLAIN + r"|all[ -]purpose|self[ -]raising|bread|wholemeal|glattes|helles)" + _OR
     + r"(?:flour|mehl|meel)\b", "Vollkornmehl"),
    (r"\b(?:farine|harina|farina|[a-z]*meel|[a-z]*bloem)" + _BEHIND
     + r"(?:normale?|comun|ordinaire|t ?[0-9]{2,3}|complete|integrale?|volkoren|00|0(?![.,]?[0-9]))\b", "Vollkornmehl"),
    (r"\b(?:egg|eier|mie|asia|ramen|udon|wheat)" + _OR + r"(?:noodles?|nudeln?|noedels?)\b", "Eiernudeln"),
    (r"\bgriechische[a-z]* reisnudel|\breisnudeln?\s*\((?:kritharaki|risoni|orzo)", "Nudeln"),
    (r"\b(?:soy|soja)" + _OR + r"(?:sauce|sosse|saus)\b", "Sojasauce"),
    (_FOOD_BEFORE_WRAP, "Wraps"),
    (r"\b(?:on|with|of|buttered)\s+toast\b", "Toast"),
    (r"\b(?:the|a|each|your)\s+fish\s+out\b", "Fisch"),
    (r"\b(?:the|a|each|your|dill|[0-9]+)\s+pickles?\b|\bto\s+pickles\b"
     r"|\bto\s+pickle\s+(?:spears|slices|chips)\b", "Cornichon"),
    (r"\b(?:add|dissolve|(?:stir|crumble|whisk)\s+in)\s+(?:the|a|your)\s+stock\s*pots?\b", "Bouillon"),
    (r"\b(?:dried|getrocknete[a-z]*|gedroogde)(?:\s*(?:or|oder|of|/)\s*[a-z]+)?\s+"
     r"(?:black\s*|red\s*)?(?:currant|cranberr|johannisbeer)", "Rosinen"),
    (r"(?:butter|sauce|sosse|brot|baguette)\s+zu\s+(?:den\s+)?schnecken\b", "Schnecken"),
    (r"\bbutterschwenk", "Butter"),
    (r"\b(?:salar|sazonar|limpiar|lavar)\s+bien\s+(?:la\s+|las\s+)?doradas?\b", "Dorade"),
    (r"\((?:or|oder)\s+(?:cow|kuh)|\bor\s+cow['’]?s\b", "Kuhmilch"),
    (r"\b[0-9]+\s*(?:eier|eggs?|ei)\b(?![ -]+(?:sized?|timers?)\b)", "Eier"),
    (r"(?:^|\n)[ \t]*[0-9]+\s+"
     r"(?:tostadas?|roti|(?:(?:harde|zachte|witte|bruine)\s+)?bolletjes)[ \t]*(?:$|[\n,(])", "Brot"),
    (r"\b(?:la|fogli[oa]?\s+di|pasta)\s+filo\b", "Yufkateig"),
    (r"\bsoy\s*\((?:or|and)\b", "Sojasauce"),
    # nothing but “bar” or “2 bars (500 g)”: with more words it is one of chocolate
    (r"^[ \t]*(?:[0-9]+\s+bars?|bar)[ \t]{0,3}(?:\([^()\n]{0,30}\))?$"
     r"|\bbars?\b[^.;:!?\n]{0,30}\bvides?\b", "Wolfsbarsch"),
    (r"(?:^|\n)[ \t]*rape[ \t]*(?:$|[\n:(])|\b(?:colas?|lomos?|filetes?|incorporar)\s+(?:de\s+)?rape\b", "Seeteufel"),
    (r"\bthe\s+perch\b", "Barsch"),
    (r"\bmoules\s+(?:crues|fraiches|decortiquees)\b", "Miesmuscheln"),
    (r"(?:^|[\n,;(])[ \t]*caldo[ \t]*(?:$|[\n,;(])"
     r"|\b(?:hervir|calentar|colar|verter)\s+(?:(?:el|este|nuestro)\s+)?caldo\b", "Bouillon"),
    (r"\b(?:hidrat|remoj|anad|agreg|incorpor|escurr)[a-z]*\s+(?:las\s+)?pasas\b", "Rosinen"),
    (r"\b(?:abrikozen|pruimen|vijgen|dadels|appels?|mango)\b[^\n]{0,20}\bgedroogd", "Rosinen"),
    # “moules” are mussels or moulds: dough and sweets go into a mould, garlic, wine and a stuffing on mussels
    (r"\bremplac[a-z]+\s+(?:les|des|vos)\s+moules?\b", "Miesmuscheln"),
    (r"\brempli[a-z]*\s+(?:les|des|vos)\s+moules\s+(?:de\s|d['’]|avec\s)"
     r"(?!\s*(?:de\s+)?(?:la\s+|l['’]|cette\s+|votre\s+)?" + _BAKED + r")", "Miesmuscheln"),
    (r"\b(?:beurr|graiss)[a-z]+\s+(?:les|des|vos)\s+moules\s+"
     r"(?:farcies|marinieres|cuites|ouvertes|gratinees|et\s+les\s+gratiner)\b", "Miesmuscheln"),
    (r"(?:^|[.;:!?\n])(?=" + _CLAUSE + r"{0,300}\b(?:farce|ail|persil|vin|echalotes?|oignons?|curry"
     r"|moules\s+et\s+melange[rz])\b)" + _IN_THE_MOULES, "Miesmuscheln"),
    # (these go with both: what follows tells, “dans les moules la préparation au beurre”)
    (r"(?:^|[.;:!?\n])(?=" + _CLAUSE + r"{0,300}\b(?:beurre|legumes|pain|eau|sable)\b)" + _IN_THE_MOULES
     + r"(?!\s+(?:la\s+|le\s+|l['’]|cette\s+|votre\s+)?" + _BAKED + r")", "Miesmuscheln"),
)
