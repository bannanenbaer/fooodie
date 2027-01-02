# Journal des modifications

[English](../CHANGELOG.md) · [Deutsch](de.md) · [Español](es.md) · **Français** · [Italiano](it.md) · [Nederlands](nl.md)

## Unreleased

### Avant la mise à jour
- **Personne n'est ajouté dans Fooodie alors qu'il contient déjà des recettes ou d'autres données ? Il reste alors verrouillé après la mise à jour** – pour tout le monde, aussi sur les cartes du tableau de bord et pour l'assistant vocal – jusqu'à ce qu'un administrateur de Home Assistant ait ajouté les personnes : ouvre « Fooodie » dans la barre latérale et appuie sur « Ajouter les personnes ». **Rien n'est perdu :** les recettes, le plan et les allergies sont toujours là.
- **Coche toutes les personnes qui planifient et votent.** Cela active « Seulement les personnes indiquées », sauf si tu l'as déjà réglé toi-même : les autres voient alors « Pas d'accès ». Si tu ne le veux pas, désactive-le dans la même étape. Les personnes qui peuvent seulement regarder s'ajoutent dans Réglages → Personnes.
- Si des personnes sont déjà ajoutées ou si Fooodie vient d'être installé, rien ne change pour toi.

### Réglages
- **Un fichier de réglages endommagé n'est plus remplacé par un fichier vide.** Fooodie continue avec le dernier bon état, et un administrateur peut le récupérer dans les réglages. S'il n'y a pas de copie non plus, Fooodie reste verrouillé jusqu'à ce qu'un administrateur configure de nouveau les réglages.

### Intégration Home Assistant
- **Quand Fooodie démarre, s’arrête ou n’a pas pu démarrer, il le dit dans ta langue** et non plus en anglais.

### Plan de repas
- **Entrées, accompagnements et desserts font partie de leur jour.** Ils peuvent être retirés n'importe quel jour, même avec des restes ou un repas à l'extérieur, et suivent quand un jour est déplacé ou échangé – avec tout ce qui est noté pour les courses.
- **« Retirer du plan » retire vraiment tout d'un jour** et le nomme d'abord dans la question.
- **La fenêtre de vote ne s'ouvre plus toute seule.** Un petit « Voter (3) » en haut à droite indique combien de plats attendent votre vote ; un appui les ouvre, la notification aussi. Les plats refusés ne comptent plus. Dès que vous êtes pour un plat d'un jour, ce jour ne vous interroge plus que sur les plats proposés ensuite. La fenêtre indique aussi si un plat ne convient pas à tout le monde à cause d'une allergie, si les allergies ne peuvent pas être vérifiées pour le moment ou si les ingrédients n'ont pas été lus entièrement.
- **Un vote ne compte plus que pour le plat affiché.** Si la dernière proposition était retirée et qu'une autre était faite, une page encore ouverte pouvait voter pour le nouveau plat. Il en va de même pour les allergies et les aliments non aimés, les paquets du garde-manger, les notes sur les recettes, les filtres, les activités et les clés d'accès : une page encore ouverte ne peut plus supprimer ou modifier par erreur une entrée plus récente. Pour cela, le premier démarrage après la mise à jour recrée les listes concernées dans la base de données ; une copie faite avant est gardée 30 jours sous `fooodie.db.before-rebuild` à côté de la base de données.

### Courses
- **Le maïs surgelé a sa propre entrée sur la liste de courses** et ne devient plus du maïs en boîte. Si tu en as dans le garde-manger, déduis-le du maïs et ajoute-le à nouveau : jusqu'ici, il était enregistré comme maïs.
- **Les produits surgelés sont indiqués comme tels sur la liste de courses :** « Épinards surgelés » ne devient plus « Épinards » et se trouve avec les surgelés. Chez le commerçant aussi, c’est désormais le produit surgelé qui est recherché.
- **Plus de lignes avec un choix gardent leur nom :** une ligne qui commence par deux possibilités, par exemple frais ou surgelé, n’apparaît plus sur la liste de courses sans le nom du produit.
- **Les haricots verts ont leur propre nom sur la liste de courses** et ne deviennent plus des haricots en boîte. Dans les recettes en allemand, il en va de même pour chaque sorte de baies. Ce qui est noté de façon générale comme haricots ou baies (« haricots », « Beeren ») dans le garde-manger, le stock minimum ou « toujours à la maison » ne compte plus pour eux : ajoute-le à nouveau.
- **Plus de lignes d'ingrédients sont lues comme elles sont pensées :** la taille d'une boîte ne fait plus partie du nom, « thon à l'huile » est du thon et « sel + poivre » donne deux entrées.
- **Les produits surgelés ainsi que les fruits et légumes en boîte comptent comme présents à la maison pendant 60 jours après les courses**, même si les produits frais ne comptent que jusqu'à dimanche.
- **Le garde-manger range maintenant les produits surgelés avec les surgelés**, par exemple « Épinards surgelés ». S'il y a des épinards frais et surgelés, les deux restent avec les légumes. Si tu demandes un ingrédient à la voix, Fooodie répond maintenant exactement pour celui-ci s'il y en a, et non pour un autre produit dont le nom contient le même mot.

## 0.9.3.7 – les adresses source des recettes sont maintenant vérifiées

- **La source d'une recette ne devient un lien que si c'est une adresse web** (http:// ou https://). Le reste est conservé et affiché comme du texte.

## 0.9.3.6 – le mode cuisine reste ouvert quand le Wi-Fi coupe

### Mode cuisine
- **Corrigé : le mode cuisine se fermait quand la connexion était perdue un instant.** La recette et l'étape restent maintenant à l'écran, tu peux continuer à passer d'une étape à l'autre et les minuteurs en cours continuent.
- **Après un rechargement de la page,** il reprend avec la même recette, la même étape et les mêmes minuteurs, dans le même navigateur et jusqu'à 90 minutes après le dernier toucher. Seule une note pas encore enregistrée est perdue.
- **Un minuteur en cours ne s'arrête qu'au deuxième appui.** S'il sonne, un seul suffit ; un minuteur répété garde alors ses prochaines heures.
- **Les notes saisies mais pas encore enregistrées** restent quand tu changes d'étape.
- **Pour les tablettes murales :** l'événement de navigateur `fooodie-cooking` indique à un script quand le mode cuisine s'ouvre et se ferme (voir la documentation).

### Allergies
- **Plus de plats et d'aliments sont reconnus,** et le plan affiche « ne convient pas à tout le monde » en haut du jour, aussi pour les entrées, accompagnements et desserts.
- **⚠ Fooodie peut malgré tout manquer un allergène : lis toujours toi-même l'emballage. Nous n'assumons aucune responsabilité.**

### Courses
- **Trier la liste ne change plus aucune quantité.** Singulier et pluriel sont additionnés, et une entrée en deux unités garde les deux.

### Recettes, images et plan
- **Les images d'étape suivent leur étape** quand tu ajoutes, supprimes ou déplaces des étapes. Si le partage réseau est inaccessible, Fooodie le dit et ne change rien.
- **Des messages plus clairs** quand il manque des ingrédients ou des étapes à une page de recette, ou quand une image ne peut pas être enregistrée.
- **Ce que la dernière visite a laissé à l'écran** est comparé au plan actuel avant toute modification.
- **La vue TV** se charge aussi sans tour de planification, et le calendrier affiche sept jours de façon régulière.

## 0.9.3.5 – l'application redémarre après la mise à jour

- **Corrigé : après la mise à jour vers 0.9.3.4, l'application ne démarrait plus** dès quelques dizaines de recettes et redémarrait sans cesse. La protection de l'application (AppArmor) refusait à la base de données un fichier temporaire dont elle a besoin pour reconstruire les recettes.
- **Aucune donnée n'a été perdue.** La reconstruction échouée a été entièrement annulée à chaque fois. Si tu es concerné, passe simplement à 0.9.3.5 : recettes, images, plan, votes et étoiles sont toujours là. Si l'application ne démarre pas d'elle-même après la mise à jour, appuie sur « Démarrer ». Ne désinstalle pas l'application.
- **Désormais vérifié avant chaque version :** la mise à jour avec une base de données remplie et la vraie protection.
- Toutes les nouveautés depuis 0.9.3.3 se trouvent sous 0.9.3.4.

## 0.9.3.4 – une liste de courses qui respecte tes changements, plus d'alertes d'allergie, des réglages mieux rangés

### Avant la mise à jour
- **⚠ Fais d'abord une sauvegarde de l'app.** La mise à jour restructure la base de données, et seule cette sauvegarde te permet de revenir à la 0.9.3.3.
- **⚠ AppArmor 3.0 ou plus récent est nécessaire.** Home Assistant OS l'inclut déjà ; sur ton propre Linux, Debian à partir de 12 et Ubuntu à partir de 22.04 l'ont, et sur des systèmes plus anciens l'app risque de ne pas démarrer.

### L'essentiel
- **La liste de courses traite tes changements avec plus de soin :** ce que tu coches ou renommes est en règle générale conservé, même pendant son écriture.
- **Beaucoup plus d'alertes d'allergie.** Fooodie peut malgré tout manquer quelque chose : lis toujours toi-même l'emballage.
- **Les votes ne se perdent plus sans que l'on s'en aperçoive.**
- **Les réglages sont rangés.**
- **Les images IA montrent ce qu'il y a vraiment dans le plat.**

### Courses
- **Coché veut dire à la maison :** Fooodie retient pendant 60 jours les produits qui se gardent longtemps et jusqu'à dimanche les produits frais, et les laisse hors de la liste suivante jusqu'à ce qu'un plat les ait utilisés. Toucher le rappel de courses ouvre « Encore à acheter » avec « J'en ai encore » pour chaque ingrédient.
- **Tes changements restent :** ce que tu coches ou renommes pendant l'écriture de la liste n'y figure en règle générale pas une deuxième fois, et tes propres ajouts aux entrées de Fooodie, comme « Gingembre (bio) », restent. Si l'écriture échoue, il n'y a jamais moins sur la liste qu'avant.
- **« Épuisé » :** ce que tu touches sous l'aperçu arrive maintenant vraiment sur la liste.
- **Nouveau, désactivé par défaut – « Produits frais peu avant » :** viande, poisson, pain, salade et autres n'arrivent sur la liste que 1 à 4 jours (au choix) avant la cuisson ou la préparation.
- **Nouveau, désactivé par défaut – « Journée complète à la maison » :** un bouton indique que tout est là pour un jour.
- **Plus précis :** chaque plat et chaque partie du menu se choisit séparément, et ce que tu fais toi-même, comme « 400 ml de marinade », reste hors de la liste si la recette a une partie à part pour cela (« Pour la marinade »). « 2 pains » reste « 2 pains ».

### Allergies
- **Davantage est reconnu, dans les six langues :** sortes de poissons, de pâtes et de fromages, plats, produits préparés et condiments (par exemple saucisse et poudre de curry pour le céleri et la moutarde), ainsi que les ingrédients nommés seulement dans une étape. Dans le doute, Fooodie avertit, et si tes allergies ne peuvent pas être lues, l'IA ne planifie rien.
- **⚠ Fooodie peut malgré tout manquer un allergène : lis toujours toi-même l'emballage. Nous n'assumons aucune responsabilité.**

### Recettes et images
- **Étoiles dans la recette :** tu peux noter directement dans la recette ouverte et tu vois la moyenne de toutes les notes.
- **Images IA :** l'IA d'images reçoit les ingrédients principaux et le type de plat. Sous « 🖼 Changer l'image » se trouvent « ✨ Nouvelle image IA », aussi avec un souhait, et « 🗑 Supprimer l’image ».
- **Coller un texte :** un texte avec un nom et des titres clairs est lu sans aucune IA. Si une IA échoue, la suivante que tu as configurée est interrogée.
- **Après la mise à jour, Fooodie consulte encore une fois les pages des recettes (app seulement) :** pour les recettes importées sans sous-titres (« Pour la sauce »), il les ajoute lentement en arrière-plan ; quantités, étapes et images ne changent pas. « ↩ Ingrédients comme avant » dans l'éditeur de recettes annule cela.
- **⚠ Des sous-titres supprimés peuvent alors revenir une fois,** si tu les avais retirés à la main dans une version plus ancienne.
- **⚠ Les pages de recettes accessibles seulement en IPv6** ne peuvent plus être importées.
- **Page des recettes et recherche :** les recettes sans source ou avec une erreur d'import sont de nouveau listées. Les souhaits simples fonctionnent en allemand et en anglais (« ohne Pilze », « without mushrooms »).

### Planifier et cuisiner
- **Votes :** si un vote ne peut pas être enregistré pendant le balayage, le plat reste et tu vois la raison, au lieu de « Terminé – merci ! ».
- **Préparer à temps :** dans les recettes en allemand et en anglais, Fooodie reconnaît les étapes qui commencent la veille ou plus tôt, comme faire mariner. Avec « Rappel pour décongeler et préparer » activé, il te prévient le soir.
- **Minuteurs :** le bouton ⏱ est maintenant dans le mode cuisine. Les enceintes injoignables sont laissées de côté et nommées.
- **Garde-manger :** « Cuisiné » ne déduit un plat qu'une fois, et les paquets manquants sont arrondis vers le haut.

### Utilisation
- **Réglages :** six domaines, une ligne par réglage, les réglages rares derrière « Plus de réglages ».
- **Plus rapide :** le dernier plan apparaît tout de suite, le nouveau juste après. Sur un téléphone, la page ne remonte plus quand tu ouvres un jour.
- **Accessibilité :** les dialogues fonctionnent au clavier et avec un lecteur d'écran.

### Technique et sécurité
- **Sécurité :** les points relevés par deux analyses de sécurité en décembre 2026 sont corrigés. Une clé d'IA enregistrée ne part jamais vers un autre fournisseur ou serveur.
- **Impression :** si la réponse de l'imprimante s'interrompt, la page n'est pas envoyée deux fois. Sans imprimante réglée, seul un administrateur peut en faire chercher une.
- **Arrêt :** l'app se termine d'elle-même quand Home Assistant l'arrête et achève si possible un changement en cours.
- **Intégration (HACS) :** un démarrage échoué est signalé aussitôt et retenté. Les PDF sont lus avec pypdf 7.4.2, qui corrige une faille de sécurité.

## 0.9.3.3 – minuteurs qui continuent et s'annoncent, nouvelles fonctions désactivées par défaut
- **Minuteurs personnels :** le bouton ⏱ de la barre crée des minuteurs à toi – une fois, « toutes les 30 minutes, 4 fois » ou « chaque jour à 18:00, 3 jours » – et qui reçoit un push quand il sonne (seulement qui peut planifier ; jamais une tablette kiosque). Les minuteurs d'étape comprennent maintenant minutes et heures en anglais, français, espagnol, italien et néerlandais, et « 1 heure 30 minutes ».
- **Minuteurs de cuisine :** un minuteur d'étape sonne maintenant comme un minuteur à œuf, le bord de l'écran clignote en rouge et le téléphone vibre jusqu'à ce que tu touches le minuteur. Pour une plage (« 10–12 minutes »), la valeur basse est prise.
- **Les minuteurs continuent :** Fooodie les garde – fermer le mode cuisine, un autre appareil, un redémarrage ou un plantage ne les arrêtent plus, et chacun sonne exactement une fois. Hors du mode cuisine, une barre sur la carte montre ceux qui tournent ; quand l'un arrive à terme, elle passe au rouge et sonne jusqu'à ce qu'on la touche – sur une page Fooodie ouverte. Un minuteur arrêté sur un appareil disparaît sur les autres. Si personne ne répond, il se tait au bout de 12 heures.
- **Annonce (désactivée par défaut) :** Réglages → Rappels peut annoncer un minuteur qui sonne sur des haut-parleurs – chacun à son volume, rétabli ensuite –, par un script à toi ou par un push critique qui sonne même en mode silencieux.
- **Les nouvelles fonctions sont désactivées sur une nouvelle installation :** recherche de recettes sur le web, rappels et images IA. Une installation existante garde ce qu'elle avait. Sans IA configurée, les boutons IA sont masqués.
- **Étapes :** une étape qui renvoie seulement à la page de la recette (« regarde la vidéo ci-dessus ») apparaît sous les étapes, pas comme étape de cuisine.
- **Sans marques :** « Backin » devient levure chimique, « REWE Beste Wahl Butter » beurre – dans la recette, ses étapes et la liste de courses.
- **Mode cuisine :** une étape « Astuce : » devient un ⓘ à déplier à l'étape précédente ; les salutations de la fin passent sous les étapes.
- **Rappels :** restes, restaurant et tes propres activités ne signalent plus « pas encore sur la liste de courses ».
- **Import de plusieurs liens :** chaque recette se vérifie désormais comme un lien seul – « Recette 1 sur 3 » avec Accepter ou Écarter, la suivante seulement après ta décision. Un lien encore ouvert pour vérification passe en premier ; si tu fermes entre-temps, les autres attendent sous « Vérifier ». Le script Home Assistant « Importer des recettes » les enregistre toujours directement.
- Accepter et Écarter au même moment (deux touchers ou deux appareils) ne peuvent plus supprimer une recette qui vient d'être acceptée.
- Messages : sans aucune IA configurée, Fooodie dit où en choisir une (au lieu d'un « IA injoignable – » vide) ; une photo ou un PDF avec seulement l'IA de Home Assistant indique que les images demandent une IA à toi. Une note d'étape vide en mode cuisine est signalée ; après un « Ajouter » réussi d'une allergie, l'ancienne erreur disparaît.
- Carte du tableau de bord : les boutons de la barre (Plan IA, Soumettre au vote, Terminer la TV, Scanner l’emballage) affichent l'indicateur tournant tant qu'ils travaillent, même après que la carte s'est redessinée.

## 0.9.3.1 – corrections après le test de la 0.9.3
- Achats chez les enseignes : un nombre de pièces (« 2 bananes ») n'est plus envoyé comme 2 paquets, mais comme un article marqué « vérifier la quantité » ; des mots d'emballage comme « 2 bouteilles » ou « 1 barquette » sont reconnus dans les six langues. Réglages → Courses : le champ du script renvoie à la création d'un script dans Home Assistant, la liste de courses elle-même n'est plus proposée comme destination de tâches, et les enseignes simplement pas encore configurées n'ont plus l'air désactivées.
- Carte du tableau de bord : on voit tout de suite qu'un bouton a été pressé – un petit indicateur tournant tant qu'il travaille ; un réglage changé d'un toucher est confirmé brièvement (en tapant du texte, seule la ligne sous les champs change) ; « Impression … » reste jusqu'à la réponse de l'imprimante ; rien de nouveau pour le panier donne un court message au lieu d'une fenêtre vide ; un import sans lien, texte ni photo dit ce qui manque, et un texte de recette collé trop court dit qu'il faut au moins 150 caractères ; les jours pour lesquels l'IA cherche encore une recette sont regardés à nouveau toutes les 15 secondes.
- Pour les développeurs : deux tests qui échouaient de temps en temps sont maintenant fiables.

## 0.9.3 – acheter chez les commerçants, mode cuisine avec préparations
- **Acheter chez les commerçants (Allemagne) :** la fenêtre « Liste de courses » peut mettre les lignes ouvertes de la liste de courses de Home Assistant dans le panier chez Picnic (intégration officielle), les donner à une liste de tâches comme Bring! ou à un script choisi par un admin. Le panier uniquement – Fooodie ne commande ni ne paie jamais. Pour chaque ligne, il indique trouvé / introuvable / incertain, marque poids et volumes par « vérifier la quantité » et n'envoie aucune ligne deux fois (un script qui échoue en cours de route peut laisser des lignes qui repartent – voir le README). Seules les personnes qui peuvent planifier peuvent envoyer ; à configurer sous ⚙ Réglages → Courses. Knuspr, REWE et Flink apparaissent grisés tant qu'il n'existe pas d'intégration avec une action panier. Le README contient le guide Picnic, un script d'exemple et les notes sur les intégrations tierces et la confidentialité.
- **Mode cuisine :** une étape qui utilise une préparation d'une étape précédente (marinade, sauce, pâte …) affiche « Marinade · de l'étape 2 » ; un appui mène à cette étape. Les quantités dans les textes des étapes suivent désormais les portions – seulement là où un ingrédient de la liste suit la quantité.
- Carte du tableau de bord : la barre tient dans une colonne étroite (compacte selon la largeur de la carte) ; « lecture seule » est traduit.
- Intégration (HACS) : la fenêtre des réglages affiche la carte de la version installée et non une ancienne en cache ; l'avis est plus clair et les longs choix ne sont plus coupés. Le code propre de l'intégration est testé à 100 %.

## 0.9.2.11 – petites corrections de la carte
- Carte du tableau de bord : si l'Ingress de Home Assistant n'atteint pas l'app un instant (502/503/504, p. ex. pendant un redémarrage), la carte attend 2 s et repose une lecture une fois au lieu d'afficher une erreur ; les modifications ne sont jamais répétées.
- Clés API : le texte d'aide indique l'adresse interne `http://<hostname>:8098/api/…` pour les appels depuis Home Assistant, le port direct étant désactivé par défaut ; « dernière utilisation » affiche un « jamais » traduit.

## 0.9.2.10 – remarques des revues corrigées, chiffrement renforcé
- **Carte du tableau de bord avec l'app seule :** le nouveau `fooodie-loader.js`, enregistré une fois dans `/config/www/` et ajouté comme ressource, charge la carte depuis l'app installée via l'Ingress – sans intégration, sans port direct, sans clé, et elle correspond toujours à la version de l'app (voir le README).
- **Carte du tableau de bord sans clés d'appareil :** la carte parle maintenant à Fooodie via l'Ingress de Home Assistant, en tant qu'utilisateur connecté – comme la barre latérale. Pas de confirmation de l'appareil, pas de nouvelles clés, les images se chargent directement. Là où l'Ingress n'est pas disponible (option de carte `ingress: false`), la carte utilise ses commandes REST comme avant.
- **Clés d'appareil supprimées :** les cartes du tableau de bord ne confirment plus leur appareil. L'app n'émet plus de clés d'appareil et supprime toutes celles qui existent au démarrage ; la carte efface la clé qu'elle avait enregistrée. Les cartes qui ne peuvent pas utiliser l'Ingress (option de carte `ingress: false`, ou une carte déjà chargée qui ne peut pas renouveler sa session Ingress) ont besoin d'une clé API dans leur `rest_command`, par ex. une clé « Lecture seule » dans `fooodie_get` (voir le README) ; les lignes `X-Fooodie-Key` peuvent être retirées. Sécurité : l'adresse de Home Assistant Core seule ne prouve plus rien – d'autres apps du réseau de l'hôte la partagent. Sans clé API, une requête venant de là ne lit que ce que lit le réseau domestique (page, images, textes), et le statut pour un appelant sans clé omet les noms de la famille.
- Protection réseau : les adresses 6to4 (2002::/16) sont refusées entièrement – c'est un relais qui décide où arrive un tel paquet ; une requête vide (« …/r? ») est envoyée telle quelle ; les adresses propres de la machine viennent d'abord de ses interfaces, si bien qu'une réponse DNS bloquée pour son nom n'empêche plus leur mise à jour. Import : les images des étapes ne sont lues que sur la page de la recette elle-même, pas sur une page vers laquelle elle est passée pendant le défilement.
- Recettes : si les notes n'ont pas pu être lues juste après l'enregistrement d'une modification, la carte ne garde plus cette vue – la recette est relue avec ses notes à la prochaine ouverture.
- Sécurité, protection réseau : les adresses IPv6 qui tunnellent vers une IPv4 (NAT64, 6to4, compatibles IPv4) sont jugées d'après l'adresse intérieure, site-local fec0::/10 est refusé, et les adresses propres de la machine (IPv4 et chaque IPv6 de ses interfaces, relues toutes les 5 minutes) comptent comme internes – tant qu'aucune n'est connue, toutes. Le service d'images gratuit passe par la même vérification, et le navigateur d'import n'a pas de SharedWorker.
- Sécurité, accès : qui peut seulement consulter ne remplit plus la liste de courses et ne retire plus de paquets du garde-manger (les automatisations gardent leurs clés API) ; la limite de 200 Mo pour les envois ne vaut que pour qui peut planifier ; remplir la liste attend au plus 5 s un remplissage en cours ; un délai pour la première ligne et les en-têtes d'une requête, au plus 200 connexions ouvertes ; une clé inconnue n'est freinée que tant qu'il existe des clés d'avant 0.9.2, sinon la carte doit se confirmer de nouveau.
- Sécurité, IA : le texte d'une recette importée ne peut plus orienter les réponses de l'IA pour d'autres recettes. Le classement des recettes et les filtres IA envoient les recettes comme données avec un avis clair et omettent les titres ou ingrédients qui s'adressent à l'IA ; seules les recettes du même site partagent une requête. Les lignes d'ingrédients pour la liste de courses sont réécrites recette par recette et mémorisées pour cette recette seulement ; une réécriture qui change la quantité (un nombre de pièces, ou la quantité après conversion de l'unité) n'est pas gardée.
- Réglages : un nom à la fois dans « Peut planifier et voter » et « Peut seulement consulter » est désormais refusé à l'enregistrement (il gardait en silence le droit de vote) et nommé dans le journal au démarrage – cet enregistrement fonctionnait avant. Tant que la liste des utilisateurs de Home Assistant n'est pas lisible, seuls les administrateurs de l'app peuvent modifier les réglages. Sécurité : assistant vocal désactivé, ses requêtes reçoivent une réponse immédiate, sans rien demander à Home Assistant ; garde-manger désactivé, ses routes – scan des codes-barres compris – n'existent pas (seul reste l'aperçu que la carte demande au démarrage) ; la liste des imports est réservée aux administrateurs, un import à eux et à la personne qui l'a lancé ; l'en-tête du serveur ne nomme que l'app ; seule la modification d'une personne connue, ou faite à la voix, recharge la vue de planification TV.
- **Intégration (HACS) :** l'intégration a maintenant son propre dépôt, [bannanenbaer/fooodie-integration](https://github.com/bannanenbaer/fooodie-integration) – le marketplace de Home Assistant n'accepte pas de dépôt qui contient aussi une app. Elle y est publiée automatiquement à chaque version, avec le même numéro et le `fooodie.zip` signé. Installée auparavant par HACS depuis `bannanenbaer/fooodie` ? Dans HACS, retire ce dépôt personnalisé (tes données dans `/config/fooodie` restent), ajoute `bannanenbaer/fooodie-integration` et télécharge Fooodie à nouveau. Rien ne change pour l'app.
- Allergies : les allergies courantes suivent maintenant les 14 allergènes du règlement européen sur l'information des consommateurs (plus les listes des États-Unis et du Canada) et reconnaissent leurs ingrédients typiques dans les six langues – « crustacés et mollusques » trouve aussi crevettes et moules, « lait » aussi beurre et fromage, « gluten » aussi épeautre et couscous, mots composés compris. En cas de doute, Fooodie avertit. Nouveaux choix : lupin et sulfites. Une note dit clairement que Fooodie peut manquer des allergènes et n'assume aucune responsabilité ; une vérification hebdomadaire signale tout changement des listes officielles.
- Liste de courses (intégration Einkaufsliste) : en renommant une entrée, le nouveau nom est ajouté d'abord ; si cela échoue, l'ancienne entrée reste au lieu de disparaître. Les entrées avec un trait d'union comme « Coca-Cola » sont de nouveau cochées.
- Imprimante : l'imprimante choisie est conservée après un redémarrage de l'app. Une adresse en `ipps://` est maintenant refusée avec un message clair au lieu d'imprimer sans chiffrement – utilise `ipp://` ou seulement l'adresse.
- Import : les sections questions-réponses sont aussi ignorées dans les recettes en français, espagnol, italien et néerlandais, et avec des titres comme « FAQ sur la recette ».
- Carte du tableau de bord : l'accueil qui demande tes allergies apparaît aussi si tu n'as indiqué que ce que tu n'aimes pas, et ne cache jamais le vote par balayage, le mode cuisine ou une autre fenêtre ouverte. Si un `rest_command` a perdu l'en-tête de la clé (p. ex. après retour à un ancien YAML), la carte réessaie avec la clé comme avant au lieu d'afficher une erreur.
- Mode cuisine sur iPhone : le titre, le bouton de fermeture et les boutons du bas ne passent plus sous la barre d'état ni sous la barre d'accueil dans l'app Home Assistant.
- Sécurité, import : Fooodie suit désormais lui-même les redirections d'une page de recette et vérifie chaque étape – avant, le navigateur suivait seul chaque étape après la première, une page pouvait donc détourner l'import vers le réseau domestique. Les liens courts fonctionnent toujours ; les scripts ou données d'une page qui redirigent ne sont pas chargés.
- Sécurité : une clé d'appareil inutilisée pendant 90 jours est refusée par tous les chemins, pas seulement par la carte. Un appareil qui se confirme de nouveau garde son ancienne clé jusqu'à ce que la nouvelle soit enregistrée.
- Intégration Home Assistant : un seul gros envoi à la fois par personne, jusqu'à ce qu'il soit entièrement traité.
- Pour les développeurs : les fichiers de la version sont joints avant les SBOM des images, la vérification de l'image s'arrête en cas d'erreur du registre au lieu de deviner, une signature manuelle doit partir de l'étiquette de la version ; CONTRIBUTING et SECURITY précisés.
- Les allergies et préférences sont désormais chiffrées avec AES-256-GCM, que tout système sait lire, et liées à la personne à qui elles appartiennent. Les entrées existantes sont converties une seule fois, à leur première utilisation ; l’ancienne clé est conservée sous `preferences.key.old`. Les entrées des versions de test de 0.9.2.9 (AES-256-GCM-SIV) sont converties là où le système sait les lire ; sur un système sans GCM-SIV, elles sont illisibles et absentes des plans (le journal le signale) – merci de saisir à nouveau ces allergies et préférences.
- Les clés API et d’appareil sont désormais stockées sous forme de hachages Argon2id (64 Mio, sel aléatoire par clé ; PBKDF2 avec 600 000 itérations là où le système n’offre pas Argon2id) au lieu de PBKDF2 avec 200 000. Les clés existantes continuent de fonctionner et sont converties dès qu’une utilisation le permet. Une exception : les clés doivent être recréées si le fichier de poivre était endommagé au point de faire moins de 32 octets (il est remplacé et conservé sous `key_pepper.short`). Si l’app ne peut pas remplacer le fichier de poivre endommagé, elle l’indique dans le journal : réparez alors ce stockage (`/data` dans l’app, dans l’intégration le dossier `fooodie` du répertoire de configuration de Home Assistant, en général `/config/fooodie`) et redémarrez avant de recréer les clés.

## 0.9.2.8 – thème Home Assistant dans la barre latérale
- La page Fooodie dans la barre latérale reprend maintenant ton thème Home Assistant : couleurs, couleur d’accent, police, coins et ombres des cartes. Si tu changes de thème ou passes en mode clair/sombre dans Home Assistant, c’est appliqué tout de suite, sans recharger.
- Nouveau réglage dans ❓ Aide → Apparence : « Utiliser le thème de Home Assistant » (par défaut) ou « Celle de Fooodie ». Il est mémorisé pour chaque personne, comme la langue. L’apparence propre à Fooodie suit le mode clair/sombre de ton appareil.

## 0.9.2.7 – code plus net
- Pour les développeurs : les longues explications du plan de repas, de l’apprentissage et du scanner de codes-barres sont passées du code à docs/how-it-works.md ; les commentaires qui ne faisaient que répéter le code ont disparu. Rien ne change à l’utilisation.

## 0.9.2.6 – petites erreurs trouvées par les tests
- Réserve : « va sur la liste » reste coché après le rechargement de la page.
- 🖨 Imprimer / 📄 PDF : une image de recette qui ne tient plus sur la première page est désormais imprimée sur la suivante au lieu d’être omise.
- Un ingrédient avec un nombre absurdement long ne perturbe plus le calcul des portions ; la ligne reste telle quelle.
- Une ligne contenant seulement « # » dans une liste d’ingrédients importée ne devient plus un titre vide.
- Chaque ligne de l’app est désormais couverte par des tests.

## 0.9.2.5 – vérification des types
- Pour les développeurs : le code est désormais vérifié avec mypy dans la CI et avant chaque commit (prek) ; quelques incohérences trouvées sont corrigées. Rien ne change à l’utilisation.

## 0.9.2.4 – gestion des erreurs plus claire
- Le travail en arrière-plan (imports, images, plans, rappels, assistant vocal) écrit désormais chaque erreur inattendue avec ses détails dans le journal au lieu de l’ignorer en silence, et continue de tourner.
- Les messages d’erreur gardent leur raison (p. ex. « Impossible de lire Mealie : 401 Unauthorized », « Impossible d’allumer la TV : … »).
- Dans l’intégration Home Assistant, les erreurs des services Home Assistant sont reconnues comme telles : l’IA de secours, les choix des réglages et la vérification de Mealie continuent comme dans l’app.

## 0.9.2.3 – pas de FAQ dans les étapes
- Les recettes importées ne prennent plus les questions-réponses d'une page pour des étapes (« Pourquoi s'appelle-t-il … ? », « Combien de temps se conserve-t-il ? »). Les recettes déjà enregistrées gardent leurs étapes ; supprime-les avec ✏️ Modifier.

## 0.9.2.2 – imprimer depuis l'iPhone et l'iPad
- **🖨 Imprimer dans une recette fonctionne dans l'app Home Assistant sur iPhone et iPad :** Fooodie imprime lui-même la feuille sur l'imprimante réseau – photo, ingrédients pour les portions choisies, étapes avec leurs photos. Les longues étapes sont découpées comme dans le mode cuisine, et au-dessus de chaque étape figure ce dont elle a besoin. En couleur et recto verso si l'imprimante le peut.
- **Choix de l'imprimante :** sans imprimante réglée, Fooodie cherche dans le réseau domestique – une trouvée est utilisée et gardée, plusieurs : tu choisis, aucune : un conseil avec le chemin vers les réglages. Tu vois toujours « ✓ Imprimé » ou une raison claire.
- **📄 Enregistrer en PDF** dans une recette : la même feuille en fichier.
- La liste de courses utilise le même choix d'imprimante et n'imprime jamais de feuille vide. Le port 9100 n'est utilisé que si l'adresse l'indique.

## 0.9.2.1 – imports plus propres
- **Recettes téléversées et importées :** un ingrédient que la page ou le scan coupe sur deux lignes redevient une seule ligne, et la publicité après un tiret disparaît du titre. Les recettes déjà enregistrées restent inchangées.
- **Les étapes longues** qui contiennent la moitié de la recette s'affichent en plusieurs étapes plus courtes (recette, mode cuisine, voix) ; la recette enregistrée reste inchangée.
- La vue de la semaine n'affiche plus « ✨ Plan IA » deux fois à côté d'un plat.

## 0.9.2 – sécurité et finitions
- **Important pour vos automatisations :** remplir la liste de courses et scanner des codes-barres demandent maintenant une clé API (en-tête `X-Api-Key`) – l'adresse de Home Assistant seule ne suffit plus. Créez sous ⚙ Réglages → Clés API une clé avec le nouveau droit **« Courses uniquement »** et voyez le README (« Vos propres automatisations »). Les cartes et la barre latérale fonctionnent comme avant.
- **Clés d'appareil :** chaque navigateur ou app reçoit exactement une clé au nom de l'appareil (« Appareil : iPad (App) ») ; une clé valide est conservée ; une clé supprimée dans Fooodie est remplacée à la confirmation suivante. Si le stockage du navigateur est vidé, l'appareil reçoit une nouvelle clé ; l'ancienne expire après 90 jours sans utilisation (ou supprime-la dans Clés API).
- **Le mode cuisine** garde l'écran allumé même quand Home Assistant réorganise le tableau de bord (l'écran de l'iPad s'éteignait).
- Les cartes ne reçoivent plus d'erreurs qui faisaient écrire les clés d'appareil dans le journal de Home Assistant ; les clés peuvent passer dans un en-tête (README).
- De nombreuses corrections issues d'un test complet et d'un audit de sécurité : envois, images, imprimante, recherches et limites plus sûrs ; les ingrédients par étape ignorent les notes et les appareils déjà préparés ; conseils de la semaine plus clairs, réglages en quatre groupes, vignettes de recettes égales.

## 0.9.1 – imprimer soi-même la liste de courses
- **Imprimante réseau :** Fooodie imprime lui-même la liste de courses, sans script Home Assistant. Dans la configuration (🛒 Liste de courses), « 🔎 Chercher l’imprimante » cherche dans le réseau domestique, ou tu saisis l’adresse IP de l’imprimante ; « Imprimer une page de test » le vérifie. Fonctionne avec les imprimantes AirPrint/IPP (PDF) et celles sur le port 9100 (PostScript).
- Le bouton 🖨 Imprimer utilise l’imprimante si elle est définie, sinon le script d’impression comme avant.

## 0.9.0.3 – corrections
- Scanner un produit ne coche plus d’entrées courtes sans rapport (« Ei » ne correspond plus à « Weizenmehl »).
- Renommer un article scanné dans Einkaufsliste (HACS) remplace l’ancienne entrée au lieu de garder les deux.
- **Nouveautés** affiche de nouveau la version la plus récente (les versions à quatre chiffres comme 0.9.0.2 étaient ignorées).
- Les réglages affichent toujours vos listes de tâches même si Home Assistant ne répond pas à la requête des services.
- Traductions manquantes ajoutées.

## 0.9.0.2 – mode cuisine contrôlé par la voix
- « Étape suivante », « revenir en arrière », « répéter l’étape » et « arrêter la cuisine » contrôlent aussi la page de cuisine ouverte, dans l’app et l’intégration HACS.

## 0.9.0.1 — Correction de la version
- Correction technique de la compilation de la version ; aucun changement visible dans l’application.

## 0.9.0 – aussi en intégration Home Assistant (HACS), nouveaux réglages, accueil allergies
- **Aussi disponible en intégration via HACS** – pour Home Assistant Container et Core, où les apps ne sont pas disponibles. Même panneau, même carte et mêmes fonctions ; la personne est prise de la connexion Home Assistant. Quelques fonctions n'existent que dans l'app (navigateur d'import, reconnaissance de texte sans IA, stockage réseau, port direct) ; les réglages le signalent. Utilise soit l'app, soit l'intégration, pas les deux (l'intégration avertit si l'app tourne sur le même Home Assistant).
- **Accueil allergies :** la première fois qu'une personne ouvre Fooodie, il demande une fois les allergies et intolérances (les plus courantes en un geste). Mémorisé par personne, donc pas de nouvelle question sur un autre appareil ; les personnes qui ont déjà saisi des allergies ne sont pas interrogées.
- **Les réglages ont partout le même aspect :** une fenêtre de taille fixe, le libellé à gauche et le contrôle à droite, des listes déroulantes au style de Fooodie avec prise en charge du clavier et des lecteurs d'écran, des boutons −/＋ pour les nombres et les heures. La TV, « allumer la TV avec » et le script d'impression se choisissent par leur nom dans Home Assistant. Sur les grands écrans, toutes les catégories sont visibles d'un coup.
- **Nouveautés :** après une mise à jour, les administrateurs voient une fois ce qui est nouveau, dans leur langue. À rouvrir sous ⚙ Réglages → Outils → 📰 Nouveautés. Le README et ce journal sont disponibles dans les six langues intégrées.
- L'import de recettes et l'aperçu des courses affichent de nouveau leur progression dans ta langue.
- Les listes déroulantes ouvertes (par ex. le classement des recettes) utilisent les couleurs de ton thème Home Assistant.
- Interne : l'API est passée dans `api.py`, partagée par l'app et l'intégration ; la démo en ligne peut ouvrir les réglages ; Pillow 13 aussi dans les tests de l'intégration. Aucun changement de comportement.

## 0.8.2 – les cartes du tableau de bord confirment leur appareil sans jeton de connexion
- La carte du tableau de bord n'envoie plus le jeton de connexion Home Assistant du navigateur. Elle envoie une valeur aléatoire à usage unique (192 bits, valable une minute, utilisée une fois) avec son appel `rest_command.fooodie_post` ; Home Assistant enregistre quelle personne connectée a fait cet appel de service, et Fooodie le lit dans l'événement `call_service` via sa propre connexion au Supervisor. Seuls comptent les appels directs d'une personne (pas d'automatisations ni de scripts, pas de contexte parent). Sans l'événement, la carte n'est pas confirmée : il n'y a pas de solution de repli. Fooodie ne se connecte plus du tout à `homeassistant:8123`, il n'y a donc plus de connexion avec un certificat non vérifié.
- Tests : environ 190 nouveaux tests pour les points d'accès HTTP (qui peut faire quoi : appareil confirmé, clé API, barre latérale, Home Assistant lui-même), les tâches de fond, le navigateur d'import, les fournisseurs d'IA, la lecture de PDF/photos, l'assistant vocal, les traductions, la planification, le garde-manger, les filtres, les ingrédients, la migration des données, Mealie, les rappels et le client WebSocket de Home Assistant. Couverture de test 97,7 % des lignes et 93,5 % des branches ; la CI échoue sous 95 % / 85 %.
- Linter plus strict : ruff vérifie désormais aussi les avertissements pycodestyle, bugbear, builtins, comprehensions et les règles bandit (sécurité) ; tous les points corrigés (exceptions chaînées avec `raise … from`, pas de builtins masqués, lignes plus courtes). Les rares exceptions voulues sont expliquées dans `ruff.toml`. Aucun changement de comportement.
- Construction reproductible de l'image : paquets Ubuntu issus d'un instantané d'archive fixe (amd64), horodatages tirés de `SOURCE_DATE_EPOCH`, aucune trace de construction dans l'image. Un nouveau workflow construit l'image deux fois et vérifie que les digests sont identiques (docs/reproducible-build.md, avec les limites sur aarch64). L'app elle-même ne change pas.

## 0.8.1 – mises à jour de sécurité
- Pillow 13.0.0 (corrige toutes les vulnérabilités connues de Pillow ; la 12.x reste concernée). Pillow 13 nécessite Python 3.11 ou plus récent, l'app est donc maintenant construite sur l'image Playwright pour Ubuntu 24.04 (Python 3.12) au lieu de 22.04 (Python 3.10). Playwright reste en 1.65.3.

## 0.8.0 – tout en anglais
- **Important : les clés API doivent être recréées.** Les clés API et d'appareil sont maintenant stockées sous forme de hachages PBKDF2 (200 000 itérations, poivre aléatoire commun à l'app dans `/data/key_pepper`) au lieu de SHA-256. Les anciens hachages ne peuvent pas être convertis : les clés API existantes sont marquées « non valide depuis 0.8.0, à recréer » (un administrateur en crée de nouvelles sous ⚙ Réglages → Outils → Clés API et supprime les anciennes entrées) ; les cartes du tableau de bord reçoivent automatiquement une nouvelle clé d'appareil via la connexion Home Assistant.
- Le code, les commentaires, les noms de fichiers, les tables et colonnes de la base de données, les noms des réglages, les chemins de l'API et les champs JSON sont maintenant en anglais (par ex. `essen.py` -> `server.py`, `karte.js` -> `card.js`, `rezepte` -> `recipes`, `waehler` -> `voters`, `/api/rezept/<id>` -> `/api/recipe/<id>`).
- Les données existantes sont reprises au premier démarrage : la base de données (une copie reste sous `/data/fooodie.db.before-0.8.0` ; rien n'est supprimé), les réglages (y compris les anciens noms des options du Supervisor), les images, les traductions, la clé de chiffrement, les phrases de l'assistant vocal et les sauvegardes sur le stockage réseau. Les cartes du tableau de bord gardent leur configuration (`groesse`, `tage` …) et les appareils restent confirmés.
- `rest_command` : les variables s'appellent maintenant `path` et `data` (README). Les anciens noms `pfad` et `daten` fonctionnent toujours – la carte et l'assistant vocal envoient les deux.
- L'automatisation de l'assistant vocal est réécrite à chaque démarrage tant que l'assistant vocal est activé.
- Les scripts et automatisations utilisant les anciens chemins de l'API pour les codes-barres, la liste de courses et l'import groupé fonctionnent toujours.
- Les jours de la semaine sont enregistrés sous la forme Mon … Sun.

## 0.7.0 – fournisseurs d'IA, serveur d'images propre, réglages uniquement dans l'app, sécurité
- Assistant vocal (Réglages → Langue → Assistant vocal) : Fooodie crée lui-même l'automatisation « Fooodie – voice assistant » dans Home Assistant et répond dans la langue que tu parles – anglais, allemand, espagnol, français, néerlandais et italien intégrés ; pour les langues traduites par IA, l'IA écrit les phrases et les mots des jours (vérifiés avant usage). « Qu'est-ce qu'on mange aujourd'hui/vendredi ? », « Lis-moi le planning des repas », « De quoi ai-je besoin pour les lasagnes ? », cuisiner à la voix (« lance le mode cuisine », « étape suivante », « étape précédente », « répète l'étape »), « Ajoute les ingrédients de demain à la liste de courses », « Est-ce qu'il reste du riz ? », « Prévois des lasagnes pour samedi », « Vendredi je veux autre chose », « Je vote pour/contre … ». Une enceinte compte comme le foyer (peut proposer, échanger et remplir la liste de courses, ne vote jamais) ; vote seulement quand Home Assistant connaît la personne. Fooodie lit la personne dans l'exécution même de l'automatisation et ne répond qu'aux demandes issues d'une vraie exécution.
- Les cartes du tableau de bord confirment elles-mêmes l'appareil avec la connexion Home Assistant (Home Assistant dit à Fooodie à qui appartient la connexion ; elle n'est pas stockée, les tentatives ratées sont ralenties) – personne n'a besoin d'ouvrir d'abord la barre latérale.
- 🌐 Traduire une recette dans ta langue (éditeur de recettes ; les recettes importées ou affichées dans une autre langue le proposent). L'IA remplit le titre, les ingrédients et les étapes ; rien n'est enregistré avant que tu appuies sur Enregistrer. Les quantités et le nombre de lignes doivent rester identiques.
- Le bouton de langue affiche la langue actuelle et ouvre une liste de toutes les langues.
- Les réglages sont uniquement dans Fooodie (⚙), plus en double dans Home Assistant (Apps → Fooodie → Configuration). Au premier démarrage, toutes les valeurs précédentes (y compris les clés) sont reprises.
- Fournisseurs d'IA sous forme de liste : Ollama, Google Gemini, Anthropic Claude, OpenAI et tout service compatible OpenAI (OpenRouter, LM Studio, LocalAI …), chacun avec adresse/modèle/clé ; l'ordre est celui dans lequel ils sont interrogés. Les clés ne sont plus jamais affichées. L'IA déjà configurée dans Home Assistant figure avec une indication de celles qui ont été trouvées.
- Images par IA : IA d'images dans Home Assistant, un fournisseur d'IA (OpenAI, Gemini), ton propre serveur d'images (Automatic1111/Forge, Fooocus-API ou compatible OpenAI) ou le service gratuit Pollinations.
- Voter, noter et proposer depuis une carte du tableau de bord uniquement en tant que personne confirmée (ouvrir une fois Fooodie dans la barre latérale confirme l'appareil). Seuls les administrateurs peuvent déplacer les jours fixés. Le navigateur d'import tourne sans droits root dans son propre processus. CORS uniquement pour le Home Assistant local, limites de taille avant lecture, fichiers envoyés supprimés après l'import, titres de recettes venant du web sans liens dans les notifications, bibliothèque de codes-barres avec contrôle d'intégrité.
- Modifications uniquement en tant que personne confirmée (barre latérale, clé API ou appareil confirmé) – un nom envoyé ne compte plus nulle part. Sans personne, Home Assistant peut seulement remplir/trier la liste de courses et enregistrer des codes-barres (automatisations). Avec « inscrits seulement », les cartes du tableau de bord sur des appareils non confirmés n'affichent que le planning et le vote. La barre latérale est maintenant ouverte à tous les utilisateurs (les réglages restent aux administrateurs de Home Assistant), pour que chacun puisse confirmer son appareil. Les clés API agissent uniquement au nom de la personne qui les crée.
- Import et images : chaque redirection est vérifiée et seule l'adresse vérifiée est contactée (rien dans le réseau domestique, même via un nom redirigé), pas de WebSockets dans le navigateur d'import, images décodées en taille réduite, PDF limités et tous les fichiers temporaires supprimés. Sur le port direct, uniquement les noms de serveur propres et du JSON de la page elle-même.
- Limites contre la surcharge : quantités, dates, longueurs de listes, gros envois simultanés, envois en attente ; Mealie uniquement sur son propre serveur.
- La traduction se fait par lots plus petits et utilise d'abord l'IA de Home Assistant.
- L'espagnol, le français, le néerlandais et l'italien sont intégrés (sprachen/*.json, fonctionnent sans IA ; ils l'emportent sur une passe d'IA, les corrections de l'éditeur de traduction s'appliquent par-dessus). Le réglage de langue les propose directement.
- Chaque traduction est vérifiée (marqueurs et emoji conservés, plus rien en anglais, bonne écriture, tutoiement, retours à la ligne, longueur) : une passe d'IA ne garde que les textes qui passent et redemande le reste ; l'éditeur de traduction affiche les remarques avec un filtre et « ✨ Retraduire les textes signalés ». Outil pour les langues intégrées : `werkzeuge/sprachen.py` (vérifier, combler les manques avec une IA ou à la main), exécuté aussi sur GitHub à chaque push.
- Liste de courses en espagnol, français, néerlandais et italien : les ingrédients, les unités (« 2 cucharadas », « 3 gousses », « 1 blik », « 2 spicchi ») et les pluriels sont compris et additionnés ; unités, emballages et rayons sont écrits dans cette langue (avant, ils sortaient en anglais). L'IA réécrit les lignes dans une autre langue dans la langue de la liste.
- Texte de rappel corrigé : « 1 dish » / « 3 dishes » (il était écrit « dishen »).
- Restes d'allemand corrigés : noms des jours et « zweimal Fleisch » dans les remarques du planning, « zuletzt » sur les cartes de recettes ; les filtres changent de langue immédiatement.
- Traductions : les espaces et retours à la ligne en bordure sont conservés (plus de mots collés), l'IA tutoie toujours et utilise les mêmes termes clés (traduits une fois et transmis à chaque lot) ; « 🔄 Tout retraduire » garde les textes modifiés à la main.
- IA dans Home Assistant : une brève surcharge ou une limite par minute la met en pause une minute (pas une heure) ; les tâches urgentes l'attendent au lieu de se rabattre sur un modèle local lent.
- Les pages qui bloquent avec HTTP 402 (par ex. Allrecipes) le disent maintenant au lieu de « page introuvable ».

## 0.6.0 – configuration, langues, liste de courses internationale
- Premier démarrage : une configuration guidée pour les administrateurs de Home Assistant – personnes (depuis Home Assistant), IA (avec test), liste de courses (n'importe quelle liste de tâches), recettes (Mealie, favori), stockage réseau, langue. Peut être relancée sous Réglages → Outils.
- Réglages par catégories (Personnes, Planification, Vote, Rappels, Courses, IA, Import, Langue, Stockage et sécurité, Outils), enregistrés immédiatement. Seuls les administrateurs de Home Assistant peuvent les ouvrir (vérifié auprès de Home Assistant).
- N'importe quelle langue : l'IA connectée traduit Fooodie dans la langue de Home Assistant ; un éditeur intégré corrige des textes isolés (conservés lors d'une nouvelle traduction). Le bouton EN/DE parcourt aussi les langues traduites.
- La liste de courses comprend l'anglais : unités (lb, oz, tbsp, tsp, cup, clove, can, tin, bunch …), pluriels, synonymes (cilantro = coriander, beef mince = ground beef …), noms et rayons anglais, « 1 can chopped tomatoes (400 g each) ». Les lignes dans d'autres langues sont réécrites une fois par l'IA puis additionnées.
- Le favori est passé de la fenêtre d'import à Réglages → Import et à la configuration.
- Une liste de recettes vide affiche un accueil au lieu de « Rien trouvé » ; la recherche web propose des sites de recettes anglais au lieu de boutiques allemandes.

## 0.5.0 – activités, images par IA, nouveau logo
- Activités : des jours sans cuisine comme « 🍲 Restes » et « 🍽️ Restaurant » sont intégrés. Modifiables et extensibles dans les réglages (nom, icône), avec la fréquence à laquelle l'IA peut les planifier (jamais, environ une fois par mois, toutes les 2 semaines, 1 à 3 fois par semaine) et les jours autorisés. Le plan d'IA les répartit, jamais deux à la suite ; pour proposer, elles sont à un geste. Les recettes existantes nommées « Leftovers »/« Reste » sont reprises. Les activités n'arrivent jamais sur la liste de courses.
- ✨ Image par IA en un clic pour les recettes sans photo : via une IA capable de générer des images dans Home Assistant ou le service gratuit Pollinations (ne reçoit que le nom du plat et les ingrédients principaux). Réglages → Fonctions → Images par IA.
- Nouveau logo et nouvelle icône de l'app.
- Design : pastilles d'état sur la photo plus lisibles, champ de lien d'import sans indication tronquée, flèches légendées, zones tactiles plus grandes sur téléphone.

## 0.4.0 – réglages plus simples
- Téléphones pour les rappels : les téléphones avec l'app Home Assistant sont listés ; il suffit de choisir une personne pour chacun.
- « Délester le stockage » (avant NAS) : choisis dans une liste un stockage réseau configuré dans Home Assistant.
- Section IA : adresse et modèle Ollama (choisi dans une liste dès qu'Ollama répond), clés Gemini et Claude (plus jamais affichées) et « IA de Home Assistant » : choisis une IA configurée dans HA (Google, OpenAI, Claude, Ollama …) – Fooodie l'utilise via HA et ne voit jamais les clés.
- Écrire une recette : un champ par ingrédient (Entrée ajoute le suivant, ✕ le retire, coller plusieurs lignes les sépare) ; des indications pour les étapes.
- Import depuis des pages sans données de recette : publicités, FAQ, mentions de boutique, liens vers d'autres recettes et récits ne sont plus pris pour des étapes.

## 0.3.1
- « Aujourd'hui » dans la grande carte et le panneau du jour s'affichait à la verticale – corrigé, sur grand écran comme sur téléphone.

## 0.3.0 – passer de Mealie
- Réglages → « Passer de Mealie » : copie toutes les recettes (ingrédients, étapes, portions, durée, image, source) d'un coup. Avec l'intégration Mealie dans Home Assistant, rien à saisir ; sinon l'adresse de Mealie et un jeton API (utilisé pour ce passage uniquement, jamais stocké). Relancer ignore les recettes déjà copiées ; Mealie reste inchangé.

## 0.2.0 – Fooodie
- L'app s'appelle maintenant **Fooodie** (slug `fooodie`, carte `custom:fooodie-card`).
- Bouton EN/DE dans la barre d'outils : change la langue immédiatement, sans enregistrer ni recharger ; mémorisé par personne. L'option de langue des réglages s'applique aussi immédiatement.

## 0.1.2 – menus
- Planifier un menu complet par jour : « ＋ Entrée », « ＋ Accompagnement », « ＋ Dessert » sous le plat – une recette (les plus adaptées d'abord) ou du texte libre (« riz »). Une entrée et un dessert par jour, autant d'accompagnements que voulu ; affichés en petit dans la liste de la semaine.
- La liste de courses inclut les ingrédients des plats ; les plats ajoutés plus tard arrivent quand même sur la liste la fois suivante.
- Les boutons d'administration n'apparaissent que dans la barre latérale (les actions d'administration exigent une personne vérifiée).

## 0.1.1 – corrections de sécurité
- Actions d'administration uniquement avec une personne vérifiée (barre latérale via Ingress, ou une clé API) ; un nom envoyé par la carte du tableau de bord ne suffit pas.
- Navigateur d'import : Chromium à jour (Playwright 1.65.2), pas d'accès aux adresses du réseau local, aucun identifiant dans son environnement. Images uniquement depuis des adresses http(s) publiques, au plus 15 Mo / 40 mégapixels.
- Limites contre le déni de service : au plus 31 jours par planning/plan d'IA/vote/courses, limites de taille des recettes, mise en correspondance des étapes plus rapide, limite de taille des requêtes, au plus 3 aperçus de courses à la fois ; les imports plantés ne sont pas relancés après un redémarrage.
- Contrôles de type à l'enregistrement des recettes, images PDF temporaires supprimées, marqueur de fichier interne dans le texte d'une recette refusé.

## 0.1.0
- Première version publique : anglais par défaut, allemand au choix (suit la langue de l'utilisateur Home Assistant).
- Planning des repas avec vote, plan d'IA avec règles de variété, import de recettes (lien, texte, photo/PDF, favori), mode cuisine, liste de courses, garde-manger optionnel avec scan de codes-barres, notes, allergies/préférences chiffrées, rappels.
