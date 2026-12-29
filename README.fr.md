<p align="center"><img src="images/logo.png" alt="Fooodie" width="420"></p>

<h1 align="center">Fooodie pour Home Assistant</h1>

<p align="center">
  Planifier ensemble les repas de la famille – importer des recettes, planifier la semaine, faire voter tout le monde,<br>
  cuisiner pas à pas et remplir la liste de courses, le tout dans Home Assistant.
</p>

<p align="center">
  <a href="https://www.bestpractices.dev/projects/17396"><img src="https://www.bestpractices.dev/projects/17396/badge" alt="OpenSSF Best Practices"></a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/bannanenbaer/fooodie"><img src="https://api.scorecard.dev/projects/github.com/bannanenbaer/fooodie/badge" alt="OpenSSF Scorecard"></a>
  <a href="https://api.reuse.software/info/github.com/bannanenbaer/fooodie"><img src="https://api.reuse.software/badge/github.com/bannanenbaer/fooodie" alt="REUSE status"></a>
  <a href="https://codecov.io/gh/bannanenbaer/fooodie"><img src="https://codecov.io/gh/bannanenbaer/fooodie/graph/badge.svg" alt="Codecov"></a>
</p>

<p align="center">

[English](README.md) · [Deutsch](README.de.md) · [Español](README.es.md) · **Français** · [Italiano](README.it.md) · [Nederlands](README.nl.md)

**[▶ Essayer la démo en ligne](https://bannanenbaer.github.io/fooodie/?lang=fr)** – tourne dans ton navigateur avec une famille inventée, rien n'est enregistré.

Les fonctions d'IA sont optionnelles – aussi entièrement en local avec Ollama (les images IA alors avec ton propre serveur d'images, ou désactivées ; [IA](#ia-optionnel)).

</p>

<table align="center">
  <tr><th>Home Assistant OS / Supervised</th><th>Home Assistant Container / Core</th></tr>
  <tr><td align="center"><b>App</b> (recommandée)</td><td align="center"><b>Intégration</b> via HACS</td></tr>
  <tr>
    <td align="center"><a href="https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fbannanenbaer%2Ffooodie"><img src="https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg" alt="Ajouter le dépôt de l'app Fooodie à Home Assistant"></a></td>
    <td align="center"><a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=bannanenbaer&amp;repository=fooodie-integration&amp;category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Ouvrir Fooodie dans HACS"></a></td>
  </tr>
</table>

<p align="center">Tu hésites ? Voir <a href="#app-ou-intégration">App ou intégration</a></p>

**Langues :** l'anglais, l'allemand, l'espagnol, le français, le néerlandais et l'italien sont intégrés. Pour toute autre
langue, l'IA que tu connectes traduit toute l'app dans la langue réglée dans Home Assistant (Réglages → Langue) ; chaque
texte peut ensuite être corrigé dans un éditeur intégré.

**Sommaire :** [Fonctionnalités](#fonctionnalités) · [App ou intégration](#app-ou-intégration) · [Installation de l'app](#installation-de-lapp) ·
[Installation via HACS](#installation-via-hacs-intégration) · [Passer de Mealie](#passer-de-mealie) ·
[Options](#options-sélection) · [Sécurité](#sécurité) · [Développement](#développement) · [Licence](#licence)

## Fonctionnalités
<p align="center"><img src="images/screenshots/demo.gif" alt="Démo de Fooodie : le planning de la semaine, le vote en glissant, puis le mode cuisine" width="800"></p>

| Planning de la semaine | Vote | Mode cuisine | Liste de courses |
|---|---|---|---|
| [<img src="images/screenshots/plan-phone.png" alt="Planning de la semaine sur un téléphone" width="190">](images/screenshots/plan-desktop.png) | [<img src="images/screenshots/vote-phone.png" alt="Vote en glissant sur un téléphone" width="190">](images/screenshots/vote-desktop.png) | [<img src="images/screenshots/cooking-phone.png" alt="Mode cuisine sur un téléphone" width="190">](images/screenshots/cooking-desktop.png) | [<img src="images/screenshots/shopping-phone.png" alt="Liste de courses sur un téléphone" width="190">](images/screenshots/shopping-desktop.png) |

<sub>Images de téléphone – touche-en une pour la vue ordinateur. Réalisées avec [`tools/screenshots.py`](tools/screenshots.py) à partir de la [démo en ligne](https://bannanenbaer.github.io/fooodie/) (famille et recettes inventées, images dessinées).</sub>

- **Recettes** – importer depuis un lien (données de recette schema.org, y compris les images des étapes), depuis un texte
  collé, depuis des photos ou des PDF (reconnaissance de texte plus IA en option), avec un favori pour les sites qui bloquent
  les téléchargements, ou les écrire toi-même.
- **Planning des repas avec vote** – propose des plats pour chaque jour, tout le monde vote (👍 / 👎 / ⭐), la majorité
  décide ; les administrateurs peuvent fixer un jour. Vote en glissant depuis une notification sur le téléphone.
- **Plan d'IA** – remplit les jours libres selon des règles de variété : uniquement des plats principaux, simple et bon
  marché en semaine, pas de viande ni le même accompagnement deux fois de suite, le même type de plat (burger, soupe, curry …)
  au plus une fois par semaine, la même recette au plus toutes les 4 semaines. Les allergies ne sont jamais planifiées, les
  plats peu aimés moins souvent. Si rien ne convient, elle peut chercher sur le web la recette la mieux notée et l'importer.
- **Menus** – entrée, accompagnements et dessert pour le plat de chaque jour (recette ou texte libre), inclus dans la liste de courses.
- **Mode cuisine** – pas à pas avec les ingrédients de chaque étape, minuteurs, ajustement des portions, mode paysage.
  Une page web ne peut pas sonner sur un téléphone verrouillé : pour cela, fais annoncer les minuteurs sur une enceinte ou
  envoyer sur ton téléphone comme notification push (réglages, « Rappels et minuteurs »).
- **Liste de courses** – additionne les ingrédients des plats choisis et remplit une liste de tâches de Home Assistant (liste
  de courses intégrée, Bring!, Todoist …), triée par rayons du supermarché. Comprend les unités et les noms en anglais,
  allemand, espagnol, français, néerlandais et italien (« 2 oignons » + « 1 oignon », « 1 lb ground beef » + « 500 g de bœuf
  haché », « 2 cucharadas », « 3 gousses d'ail ») ; les lignes dans une autre langue que celle de la liste sont réécrites une
  fois par l'IA puis additionnées elles aussi.
- **Acheter chez les commerçants** (Allemagne) – met la liste de courses dans le panier chez Picnic, sur une liste de tâches ou dans ton propre script : le panier uniquement, jamais une commande ; voir [plus bas](#acheter-chez-les-commerçants-allemagne).
- **Activités** – des jours sans cuisine (restes, restaurant …) avec leur propre fréquence et leurs propres jours.
- **Images par IA** – un clic peint une photo pour les recettes qui n'en ont pas (IA d'images dans Home Assistant, un
  fournisseur d'IA comme OpenAI ou Gemini, ton propre serveur d'images – Automatic1111/Forge, Fooocus ou compatible OpenAI –
  ou un service gratuit). Une image ne te plaît pas ? Demandes-en une nouvelle avec un souhait (« avec plus de nouilles ») ;
  l'ancienne reste jusqu'à ce que tu prennes la nouvelle. Si une IA de texte est configurée, elle reçoit
  le titre, les ingrédients et les étapes de la recette ainsi que ton souhait, et décrit le plat. Le service d'images choisi
  reçoit cette description ou, à défaut, le titre, les ingrédients principaux et ton souhait. Les numéros de téléphone et les
  adresses e-mail sont omis dans la mesure où Fooodie les reconnaît.
- **Garde-manger** (optionnel) – scanner des codes-barres (Open Food Facts), dates de péremption, stock minimum.
- **Notes, allergies et préférences** – les préférences sont stockées chiffrées et montrées uniquement à leur propriétaire. La recette, le mode cuisine, la TV et la recette imprimée signalent, sans noms, ce que quelqu'un de la famille ne doit pas manger ; l'assistant vocal le dit aussi. Les allergènes courants (les 14 allergènes de l'UE, dans les six langues) détectent aussi leurs ingrédients typiques, par ex. « crustacés et mollusques » → crevettes, moules.
  > **Remarque :** Fooodie ne reconnaît les allergènes qu'aux mots de la liste des ingrédients et des étapes et peut en manquer – par ex. dans les produits tout prêts, sous des noms inhabituels, en cas de fautes de frappe ou sous forme de traces. Vérifie toujours toi-même les ingrédients et l'emballage. Nous déclinons toute responsabilité.
- **Rappels** via l'app compagnon de Home Assistant (voter, décongeler, courses manquantes).
- **Assistant vocal** – « Qu'est-ce qu'on mange aujourd'hui ? », cuisiner pas à pas à la voix, liste de courses, planifier
  et voter avec Home Assistant Assist, dans toutes les langues que parle Fooodie.
- **Langues** – anglais, allemand, espagnol, français, néerlandais et italien intégrés, toute autre langue traduite par
  l'IA ; les recettes peuvent être traduites à la demande.

## App ou intégration
| | App (module complémentaire) | Intégration (HACS) |
| --- | --- | --- |
| Home Assistant OS / Supervised | ✅ | ✅ |
| Home Assistant Container / Core | – (pas d'apps) | ✅ |
| Planning des repas, vote, plan d'IA, mode cuisine, liste de courses, garde-manger, rappels, assistant vocal, traductions | ✅ | ✅ |
| Panneau latéral et carte du tableau de bord | ✅ (carte du tableau de bord via l'Ingress de Home Assistant ; `rest_command` en solution de repli) | ✅ (intégrée, rien à configurer) |
| Qui est qui | la connexion Home Assistant via Ingress (barre latérale et cartes du tableau de bord) ; une clé API dans le `rest_command` en solution de repli | la connexion Home Assistant de chaque requête |
| Import depuis des pages web | navigateur d'import (Chromium) – y compris les pages qui construisent leur recette en JavaScript | la page telle que livrée (données de recette schema.org) ; sinon le favori ou « Coller du texte » |
| Photos et PDF | reconnaissance de texte (Tesseract, poppler) plus IA | IA uniquement (le texte des PDF est lu sans IA) |
| Images sur un stockage réseau (NAS), sauvegarde de la base de données sur le NAS | ✅ | – (images dans `/config/fooodie`, incluses dans la sauvegarde de HA) |
| Port direct avec clés API | ✅ (optionnel) | – (jeton d'accès longue durée sur `/api/fooodie/…`) |
| Tourne | dans son propre conteneur | dans le processus de Home Assistant |

**Laquelle choisir ?** Home Assistant OS ou Supervised : l'**app** – elle sait tout faire et reste séparée de Home
Assistant. Home Assistant Container ou Core : l'**intégration**. N'utilise **qu'une des deux** sur le même Home Assistant –
chacune a sa propre base de données, les plannings, les rappels et la liste de courses seraient donc traités deux fois.
L'intégration avertit quand elle voit l'app en marche (à l'ajout et comme réparation sous Réglages → Système →
Réparations). Pour changer, il n'y a pas encore de transfert automatique des données : les recettes suivent via leurs liens
(import groupé) ou Mealie.

## Installation de l'app
[![Ajouter le dépôt Fooodie à ton Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fbannanenbaer%2Ffooodie)

1. Clique sur le bouton ci-dessus, ou dans Home Assistant : **Réglages → Apps → Boutique d'apps → ⋮ → Dépôts**, ajoute
   `https://github.com/bannanenbaer/fooodie`.
2. Installe et démarre **Fooodie**, puis ouvre-le dans la barre latérale.
3. Un administrateur de Home Assistant reçoit une courte **configuration** : qui planifie et vote (personnes de Home
   Assistant), quelle IA utiliser, quelle liste de tâches sert de liste de courses, les recettes de Mealie et le favori, un
   stockage réseau pour les images et la langue. Tout peut être modifié plus tard sous ⚙ Réglages, et la configuration peut
   être relancée depuis Réglages → Outils.

### IA (optionnel)
Choisis-en une dans la configuration ou sous Réglages → IA :
- **Une IA déjà configurée dans Home Assistant** (intégrations Google, OpenAI, Anthropic, Ollama …) – le plus simple ;
  Fooodie ne voit jamais la clé.
- **Des fournisseurs d'IA** sous forme de liste, interrogés dans l'ordre que tu choisis : **Ollama** (local : adresse, par
  ex. `http://ollama.local:11434`, et modèle), **Google Gemini**, **Anthropic Claude**, **OpenAI** et tout service
  **compatible OpenAI** (OpenRouter, LM Studio, LocalAI …). Les clés sont stockées dans l'app et ne sont plus jamais affichées.

Sans IA, tout fonctionne sauf : lire des recettes depuis du texte/des photos, la proposition du plan d'IA, les images par IA,
traduire l'app ou une recette, les phrases vocales pour les langues traduites par IA et la compréhension des lignes de la
liste de courses dans d'autres langues.

### Carte du tableau de bord et assistant vocal
**Charger la carte (app seule, une fois) :** l'intégration apporte la carte elle-même ; avec l'app, enregistre
[`fooodie-loader.js`](https://raw.githubusercontent.com/bannanenbaer/fooodie/main/fooodie/fooodie-loader.js) sous `/config/www/fooodie-loader.js` (si `/config/www` n'existe pas encore, crée-le et redémarre Home Assistant une fois) et ajoute `/local/fooodie-loader.js` dans **Paramètres →
Tableaux de bord → ⋮ → Ressources** comme *module JavaScript*. Le chargeur ouvre une session Ingress pour l'utilisateur
connecté et charge la carte depuis l'app installée : elle correspond toujours à la version de l'app et n'a jamais besoin
de mise à jour. Il faut que l'entrée Fooodie de la barre latérale soit visible pour l'utilisateur (pas « Administrateurs
uniquement »).

La carte du tableau de bord (`type: custom:fooodie-card`) parle à Fooodie via l'Ingress de Home Assistant de l'app, en
tant qu'utilisateur Home Assistant connecté – sans clé d'appareil, rien d'autre à configurer (la carte trouve elle-même le
panneau de l'app Fooodie ; pour les utilisateurs qui ne sont pas administrateurs, il ne doit pas être masqué par «
Administrateurs uniquement »). L'assistant vocal, et les cartes où l'Ingress n'est pas disponible, utilisent deux
commandes REST.
Ajoute-les à `configuration.yaml` (ou à un paquet) et redémarre Home Assistant une fois. Le nom d'hôte est affiché sous
**Réglages → Apps → Fooodie** (« Nom d'hôte », par ex. `a1b2c3d4-fooodie`) :

```yaml
rest_command:
  fooodie_get:
    url: "http://a1b2c3d4-fooodie:8098/api/{{ path }}"
    method: get
    #headers:                                 # seulement pour les cartes sans Ingress – voir plus bas
    #  X-Api-Key: !secret fooodie_read_key
    timeout: 20
  fooodie_post:
    url: "http://a1b2c3d4-fooodie:8098/api/{{ path }}"
    method: post
    content_type: "application/json; charset=utf-8"
    payload: "{{ (data | default({})) | to_json }}"
    timeout: 60
```

Les lignes `headers` en commentaire (enlève le `#`) ne servent qu'aux cartes qui ne peuvent pas utiliser l'Ingress (option de carte `ingress: false`, ou une carte déjà chargée qui ne peut pas renouveler sa session Ingress) : crée sous ⚙ Réglages → Clés API une clé avec le droit **« Lecture seule
»** et mets-la dans `secrets.yaml` sous `fooodie_read_key`, puis recharge les commandes REST (Outils de développement → YAML) ou redémarre Home Assistant. Ces cartes affichent alors le plan et les recettes ; voter
et planifier passent par la barre latérale ou par une carte qui utilise l'Ingress. Une carte avec l'option `direct`
parle elle-même au port direct de l'app et n'y reçoit que ce que reçoit le réseau domestique. Elle n'affiche plus le plan : retire `direct` (ou l'ancien `direkt`) – la carte utilise alors l'Ingress, ou avec `ingress: false` les commandes REST avec la clé ci-dessus. Les lignes `X-Fooodie-Key`
des anciennes configurations transportaient des clés d'appareil et peuvent être retirées.

Jusqu'à la version 0.7.0, ces variables s'appelaient `pfad` et `daten`. La carte et l'assistant vocal envoient les deux
noms, une ancienne configuration continue donc de fonctionner – mais passe à `path` et `data` quand tu y touches.

Active ensuite **Réglages → Langue → Assistant vocal**. Fooodie crée lui-même l'automatisation « Fooodie – voice assistant »
(phrases dans toutes ses langues) ; la désactiver la supprime.

**Vos propres automatisations** (remplir la liste de courses, scanner un code-barres) ont besoin d'une clé API depuis
0.9.2 : l'adresse de HA seule ne prouve rien, d'autres apps du réseau de l'hôte la partagent. Créez sous ⚙ Réglages →
Clés API une clé avec le droit **« Courses uniquement »** (elle peut remplir la liste de courses et scanner des
codes-barres, sans rien changer d'autre), mettez-la dans `secrets.yaml` sous `fooodie_api_key` et donnez à vos
automatisations leur propre commande REST (pas `fooodie_post`, que les cartes et l'assistant vocal utilisent sans clé) :

```yaml
rest_command:
  fooodie_automation:
    url: "http://a1b2c3d4-fooodie:8098/api/{{ path }}"
    method: post
    headers:
      X-Api-Key: !secret fooodie_api_key
    content_type: "application/json; charset=utf-8"
    payload: "{{ (data | default({})) | to_json }}"
    timeout: 60
```

La clé va uniquement dans l'en-tête `X-Api-Key` – jamais dans l'adresse (`?key=…`) ni dans `data`.

> **Qui peut utiliser une telle clé :** tout utilisateur de Home Assistant peut appeler un `rest_command` avec n'importe
> quel chemin et n'importe quelles données, même s'il peut seulement consulter dans Fooodie ou n'y est pas inscrit. Une
> clé placée dedans donne ses droits à tous. Ne mets donc jamais une clé **« Complet »** dans un `rest_command`. Avec
> **« Courses uniquement »**, ils peuvent remplir la liste et scanner des codes-barres, et les réponses leur montrent
> les plats prévus avec leurs jours, lesquels de leurs ingrédients sont à la maison et les noms des personnes dans
> Fooodie. Pour permettre moins, écris l'adresse en entier (`…/api/shopping/fill`) au lieu de `{{ path }}` : ils ne
> voient alors plus les noms, mais toujours les plats et ces ingrédients. Scanner des codes-barres demande alors une
> commande REST à part avec `…/api/shopping/barcode`. Une clé **« Lecture seule »** dans `fooodie_get` leur montre le
> plan, les recettes et les réserves de la famille, même si « Seulement les personnes indiquées » est activé : ne la
> mets pas si tu utilises ce réglage.

### Clés d'appareil (supprimées)
Jusqu'à 0.9.2.8, les cartes du tableau de bord confirmaient leur appareil et recevaient une clé d'appareil (« Appareil :
iPad (App) » sous ⚙ Réglages → Clés API). Depuis 0.9.2.10, les cartes parlent à Fooodie via l'Ingress, en tant
qu'utilisateur Home Assistant connecté ; les clés d'appareil ne sont donc plus nécessaires : aucune nouvelle n'est
émise, l'app supprime toutes celles qui existent au démarrage et la carte efface la clé enregistrée dans le navigateur.
Les cartes qui ne peuvent pas utiliser l'Ingress ont besoin à la place d'une clé API dans le `rest_command` (voir plus
haut). Ne supprimez des clés de type « Courses uniquement », « Complète » ou « Lecture seule » que si vous savez
qu'aucune automatisation ni carte ne les utilise.

## Installation via HACS (intégration)
Pour **Home Assistant Container ou Core** (pas d'apps là-bas) – ou si tu préfères une intégration – Fooodie existe aussi en
intégration personnalisée via [HACS](https://hacs.xyz). Lis d'abord [App ou intégration](#app-ou-intégration).

[![Ouvrir le dépôt Fooodie dans HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=bannanenbaer&repository=fooodie-integration&category=integration)

1. Installe HACS si ce n'est pas encore fait ([instructions](https://hacs.xyz/docs/use/)).
2. Clique sur le bouton ci-dessus (il ouvre Fooodie directement dans le HACS de ton Home Assistant et l'ajoute comme dépôt
   personnalisé) – ou dans HACS : **⋮ → Dépôts personnalisés**, ajoute `https://github.com/bannanenbaer/fooodie-integration` avec le type
   **Intégration**. HACS installe le `fooodie.zip` de la dernière version publiée de son propre dépôt
   [`fooodie-integration`](https://github.com/bannanenbaer/fooodie-integration), où elle est publiée automatiquement à
   chaque version de Fooodie.
3. Télécharge **Fooodie** dans HACS et **redémarre Home Assistant**.
4. **Réglages → Appareils et services → Ajouter une intégration → Fooodie** et confirme.
   [![Ajouter l'intégration Fooodie](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=fooodie)
5. Ouvre **Fooodie** dans la barre latérale. Un administrateur de Home Assistant reçoit la même configuration guidée que dans l'app.
6. La carte du tableau de bord est là tout de suite : ajoute une carte de type **Fooodie** (`type: custom:fooodie-card`) –
   ni ressource ni `rest_command` nécessaires.

**Tu l'as installée avant depuis `bannanenbaer/fooodie` ?** Dans HACS, supprime ce dépôt personnalisé (tes données dans
`/config/fooodie` restent), ajoute `https://github.com/bannanenbaer/fooodie-integration` et télécharge Fooodie à nouveau.
L'intégration a son propre dépôt car le marketplace de Home Assistant n'accepte pas de dépôt qui contient aussi une app.

Les données sont dans `/config/fooodie` (base de données, images, réglages, langues) et font partie de chaque sauvegarde de
Home Assistant. Les scripts et automatisations atteignent l'API sous `/api/fooodie/…` avec un [jeton d'accès longue
durée](https://www.home-assistant.io/docs/authentication/#your-account-profile) de la personne au nom de laquelle ils
agissent (les mêmes chemins que `/api/…` de l'app).

**Performances :** l'intégration tourne *dans* le processus de Home Assistant. Elle ne bloque jamais la boucle d'événements
de Home Assistant – chaque tâche de base de données, d'image, de PDF et de réseau s'exécute dans l'executor ou dans un petit
groupe de travailleurs dédié (3 threads), les tâches de fond tournent sur des minuteurs, les gros envois sont limités
(64 Mo) et les images sont diffusées depuis le disque. Le démarrage reste court : les migrations de la base de données
s'exécutent en arrière-plan après la configuration. Mesuré avec les tests (voir la pull request qui a ajouté l'intégration) :
configuration ≈ 0,2 s, réponses typiques de l'API 5–15 ms. Malgré tout, les requêtes à l'IA, les imports et les traductions
utilisent le processeur et la mémoire de la machine où tourne Home Assistant – si Home Assistant semble lent, ou si tu vois
« Detected blocking call » ou d'autres erreurs de `custom_components.fooodie` dans le journal, [ouvre un
ticket](https://github.com/bannanenbaer/fooodie/issues) avec les lignes du journal (Réglages → Système → Journaux) et ta
version de Home Assistant.

## Acheter chez les commerçants (Allemagne)
En Allemagne, Fooodie peut mettre les lignes de ta liste de courses dans le **panier** d'un commerçant en ligne. Dès qu'un
commerçant est activé et prêt, la fenêtre **« Liste de courses »** affiche en haut (étape 1) le bouton **« 🛒 Dans le panier
chez : Picnic »**. Il envoie les lignes ouvertes qui sont en ce moment sur la liste de courses de Home Assistant. Ensuite,
Fooodie indique pour chaque ligne : ✓ dans le panier (pour une liste de tâches ou un script : transmise), ✗ le commerçant n'a
rien trouvé, ? pas de réponse à temps – peut-être dans le panier, à vérifier, … pas envoyée cette fois (les 2 minutes de l'envoi étaient écoulées). Au-delà de 100 lignes, le reste est compté sous le résultat. Dans les deux cas, appuie sur « Envoyer le reste ». Les lignes marquées ✗ sont réessayées en premier. Si tout un bloc est introuvable, ferme le résultat, modifie ces lignes sur la liste de courses de Home Assistant – reformule-les, ou coche-les pour l'instant et rajoute-les une fois le reste envoyé (une ligne cochée n'est plus ouverte) – puis rouvre « Liste de courses ». Les lignes avec un poids, un volume ou plusieurs pièces (« 3 œufs ») vont une fois dans le panier et portent **« vérifier la quantité »** (pas sur une liste de tâches) : le commerçant choisit le produit et la taille du paquet. Seuls les paquets (« 2 boîtes de tomates », « pain de mie 3x ») sont comptés. **Vérifie toujours le panier dans l'app du
commerçant avant de commander.**

Fooodie retient ce qu'il a envoyé et n'envoie rien deux fois : le bouton indique combien de lignes ont déjà été envoyées, les
lignes introuvables sont réessayées à la pression suivante et les lignes « ? » comptent comme envoyées. « Tout renvoyer » demande d'abord confirmation puis recommence depuis le début (au-delà de 100 lignes, ensuite « Envoyer le reste » comme d'habitude). Les lignes sont reconnues par leur texte : une ligne cochée puis rajoutée avant la pression suivante compte comme déjà envoyée – utilise alors « Tout renvoyer ».

- **Le panier uniquement.** Fooodie ne commande jamais, ne paie jamais et ne réserve aucun créneau de livraison. Il n'appelle
  que des actions Home Assistant : l'action panier de l'intégration du commerçant, `todo.add_item` sur une liste choisie ou un
  script choisi par un admin.
- **Qui peut envoyer :** les personnes qui peuvent planifier. Pas les clés API des automatisations, les personnes en lecture
  seule, l'assistant vocal ni les appels anonymes.
- **Configurer** (admins) : ⚙ Réglages → Courses → « Mettre la liste de courses dans le panier chez ». Plusieurs commerçants
  peuvent être activés ; chacun a son bouton. Pour une liste de tâches ou un script personnel, choisis-le aussi en dessous (une autre liste que la liste de courses elle-même) :
  « Liste de tâches pour « Acheter chez les commerçants » (p. ex. Bring!) » ou « Script personnel pour « Acheter chez les
  commerçants » (reçoit la liste des articles) ». Proposé seulement si le pays de Home Assistant est l'Allemagne.

| Commerçant | Comment | État |
|---|---|---|
| Picnic | intégration officielle Home Assistant [Picnic](https://www.home-assistant.io/integrations/picnic/) | disponible : tant qu'elle n'est pas installée, les réglages affichent le lien « Picnic – installer ↗ » vers la configuration de Home Assistant |
| Knuspr, REWE, Flink | – | grisés : pas encore d'intégration officielle avec une action panier ; proposés d'eux-mêmes dès qu'une intégration de ce nom avec une action panier est installée |
| Une liste de tâches (p. ex. Bring!) | `todo.add_item` | disponible : les lignes vont telles quelles sur la liste |
| Connexion personnelle | un script Home Assistant | disponible : voir ci-dessous |

**Picnic en trois étapes :** 1. Dans les réglages, touche « Picnic – installer ↗ » (ou Home Assistant → Paramètres →
Appareils et services → Ajouter une intégration → Picnic) et connecte-toi **dans Home Assistant** : Fooodie ne voit jamais
tes identifiants Picnic. 2. Dans Fooodie, active Picnic sous ⚙ Réglages → Courses. 3. Une fois la liste de courses remplie,
rouvre « Liste de courses » : le bouton en haut met dans le panier Picnic les lignes qui s'y trouvent maintenant. Vérifie le
panier dans l'app Picnic et commande là-bas.

**Connexion personnelle (script) :** un admin choisit le script ; Fooodie appelle exactement ce script enregistré (jamais un
script indiqué par le navigateur) et lui passe les lignes dans `items`, chacune avec `text` (la ligne), `what` (ce qu'il faut
chercher), `amount` (combien) et `check` (quantité à vérifier). Le script décide quoi appeler et devrait se terminer en
30 secondes environ ; s'il échoue, toutes ses lignes affichent ✗ et repartent à la pression suivante – ce que le script avait déjà ajouté peut alors se retrouver deux fois dans le panier. Un exemple avec une action fictive :

```yaml
# Fooodie calls this script with the variable `items` (see above),
# one entry per line of the shopping list: {text, what, amount, check}
alias: Fooodie – into my shop's cart
fields:
  items:
    description: Lines of the shopping list from Fooodie
mode: single
sequence:
  - repeat:
      for_each: "{{ items }}"
      sequence:
        - action: example_shop.add_to_cart      # the cart action of your shop's integration
          data:
            product: "{{ repeat.item.what }}"
            quantity: "{{ repeat.item.amount }}"
```

Fooodie n'enregistre ni clé API ni identifiants de commerçant. Un commerçant proposant une clé API client **officielle**
pourrait s'ajouter plus tard : uniquement une clé officielle, avec des droits limités au panier, saisie par un admin,
enregistrée comme les autres secrets de Fooodie et jamais envoyée au navigateur. Tant qu'aucun commerçant ne le propose, ce
champ n'existe pas.

> **À noter :** les intégrations des commerçants sont faites par des tiers ; Fooodie ne garantit pas qu'elles fonctionnent ni
> qu'elles continueront à fonctionner. Les intégrations non officielles (p. ex. des intégrations personnalisées de HACS)
> utilisent des interfaces que le commerçant n'a pas publiées et peuvent enfreindre ses conditions d'utilisation : à utiliser à
> tes propres risques. **Confidentialité :** les lignes de ta liste de courses passent par l'intégration jusqu'au commerçant
> – ou, avec une liste de tâches comme Bring!, jusqu'à ce service. Picnic, Knuspr, REWE, Flink et Bring! sont des marques de
> leurs titulaires ; Fooodie n'est ni affilié à eux ni soutenu par eux.

## Passer de Mealie
Réglages (⚙ dans la barre latérale) → **Import** → **Passer de Mealie** (aussi proposé dans la configuration) → « Copier les
recettes de Mealie ». Si l'intégration Mealie est configurée dans Home Assistant, c'est tout. Sinon, saisis l'adresse de
Mealie et un jeton API (Mealie → profil → jetons API) ; le jeton est utilisé une fois et n'est pas stocké. Les recettes
arrivent avec ingrédients, étapes, portions, durée, image et lien source ; relancer ignore ce qui est déjà là. Mealie
lui-même n'est pas modifié.

## Options (sélection)
| Option | Signification |
|---|---|
| `language` | `auto` (langue de l'utilisateur HA, sinon anglais), `en`, `de`, `es`, `fr`, `nl`, `it` – ou toute langue traduite par IA |
| `voters`, `admins`, `read_only` | qui peut planifier/voter, qui est administrateur, qui peut seulement consulter (noms affichés dans HA) |
| `shopping_list` | entité de tâches que l'app remplit (par défaut `todo.shopping_list`, vide = désactivé) |
| `print_script` | script optionnel qui imprime la liste de courses |
| `notify` | téléphones pour les rappels : `Nom=mobile_app_xyz`, un par ligne |
| `home_network_write` | modifications depuis le réseau domestique sans HA uniquement avec une clé API (par défaut) |
| `voice_assistant` | `on` crée l'automatisation Home Assistant pour Assist, `off` la supprime |
| `ai_providers` | fournisseurs d'IA dans l'ordre où ils sont interrogés (configurés sous ⚙ Réglages → IA) |

Les réglages se modifient dans l'app (⚙ Réglages) ; les noms ci-dessus sont les clés de son fichier de réglages et de
l'API. Les réglages, la base de données et les fichiers de la version 0.7.0 (qui utilisait des noms allemands) sont repris
automatiquement au premier démarrage de 0.8.0 ; une copie de l'ancienne base de données est conservée sous
`/data/fooodie.db.before-0.8.0`.

## Sécurité
- Seuls les **administrateurs de Home Assistant** peuvent ouvrir et modifier les réglages de Fooodie (vérifié auprès de Home
  Assistant pour l'utilisateur connecté). Si Home Assistant ne peut pas le dire, la liste `admins` de l'app s'applique.
- Les actions d'administration (fixer un jour, vider un jour, valider pour tous, supprimer) exigent une personne vérifiée :
  la barre latérale (Ingress) ou une clé API.
- Les cartes du tableau de bord n'envoient ni connexion ni clé propre : via l'Ingress, le Supervisor indique à Fooodie
  quel utilisateur Home Assistant est connecté, comme dans la barre latérale. Sans Ingress, elles lisent avec la clé API
  de leur `rest_command`.
- L'assistant vocal ne répond qu'aux demandes issues d'une vraie exécution de sa propre automatisation (Fooodie vérifie
  l'exécution dans Home Assistant) et utilise les droits de la personne qui a parlé ; les satellites vocaux comptent comme le
  foyer et ne votent jamais.
- Home Assistant enregistre les appels de service (`call_service`) dans sa base de données. Les jetons de connexion et
  les clés n'y apparaissent jamais (les cartes n'en envoient pas ; la clé API d'un `rest_command` reste dans
  `secrets.yaml`), mais les données des appels, si. Pour les garder hors de la base de données et des sauvegardes,
  ajoute cette exclusion Recorder :

  ```yaml
  recorder:
    exclude:
      event_types:
        - call_service
  ```
- Le navigateur d'import des recettes ne peut pas atteindre les adresses du réseau local et ne reçoit aucun identifiant.
- La barre latérale utilise Home Assistant Ingress ; l'utilisateur HA connecté est fourni par le Supervisor.
- Le port direct est désactivé par défaut. Si tu l'actives, écrire nécessite une clé API (créée dans les réglages de l'app).
- Lire les données de la famille via le port direct nécessite une clé API.
- Remplir la liste de courses et scanner des codes-barres nécessitent une clé API ou une personne connue (barre
  latérale, carte via l'Ingress), même depuis Home Assistant lui-même.
- Trop de clés inconnues depuis une adresse reçoivent une réponse 429 pendant dix minutes. Les clés d'appareil des
  versions antérieures sont supprimées au démarrage de l'app.
- Les clés API sont stockées uniquement sous forme de hachages avec un poivre commun à l'app (`key_pepper`
  dans `/data` ; dans l'intégration, dans le dossier `fooodie` du répertoire de configuration de Home Assistant, en général
  `/config/fooodie`). Chaque requête est vérifiée par un HMAC-SHA256 de la clé et du poivre ; chaque clé a en plus un
  hachage Argon2id (64 Mio, sel aléatoire par clé), ou PBKDF2-SHA256 avec 600 000 itérations là où le système n'offre pas
  Argon2id. Les hachages PBKDF2 des versions antérieures (200 000 itérations) restent valides et sont remplacés dès qu'une
  utilisation le permet. Exception : un fichier de poivre endommagé (moins de 32 octets) est remplacé et conservé sous
  `key_pepper.short` ; les clés créées avec lui doivent être recréées. Si l'app signale que le poivre n'a pas pu être
  enregistré, réparez d'abord ce stockage et redémarrez, puis recréez les clés. Depuis 0.8.0, les clés API créées avec
  0.7.0 ne sont plus valides et doivent être recréées.
- Les allergies et préférences sont chiffrées avec AES-256-GCM, que tout système sait lire, et liées à la personne ; la clé
  reste dans le `/data` de l'app (dans l'intégration, dans le dossier `fooodie` du répertoire de configuration de Home
  Assistant). Les versions de test de 0.9.2.9 les enregistraient avec AES-256-GCM-SIV ; ces entrées sont converties à la
  première lecture des préférences sur un système avec GCM-SIV (OpenSSL 3.2 ou plus récent) – un système sans ne peut pas les lire :
  les plans n'en tiennent pas compte (le journal le signale) et il faut les saisir à nouveau.
  Si le stockage de la clé n'est pas encore prêt, la conversion attend et est retentée (le journal le signale) ;
  avant de déplacer ces données vers un système sans GCM-SIV, redémarre l'app (l'intégration : Home Assistant) après la dernière restauration des données et
  ouvre une fois les allergies : le journal doit alors indiquer « GCM-SIV preferences entries converted to AES-256-GCM: N, not readable: 0 »
  (n'importe quel N, même 0) et aucune ligne « wait ».
  Si la base de données est restaurée sans sa clé (`preferences.key2`), rien de nouveau n'est enregistré jusqu'à ce que
  soit la clé correspondante soit remise, soit ces entrées soient supprimées dans la barre latérale, où elles apparaissent
  comme « illisible » (le journal le signale) – une nouvelle clé rendrait l'un des deux groupes illisible.
- L'app tourne sous son propre profil AppArmor ([`fooodie/apparmor.txt`](fooodie/apparmor.txt)), qui n'autorise que ce dont
  elle a besoin ; Home Assistant lui donne donc 8 au lieu de 7.

## Développement
Activement maintenu – les bugs sont corrigés, les nouvelles fonctions suivent les retours. Les idées sont bienvenues dans les [Discussions](https://github.com/bannanenbaer/fooodie/discussions/categories/ideas).

Serveur HTTP de la bibliothèque standard de Python ([`server.py`](fooodie/server.py)), SQLite ([`db.py`](fooodie/db.py)),
un seul composant web ([`card.js`](fooodie/card.js)) pour la barre latérale et le tableau de bord.
```bash
cd fooodie
python -m unittest discover -s tests -t .
```
Les tests tournent en mode allemand (`FOOODIE_LANGUAGE=de`) et vérifient les textes allemands.

### Intégration
L'intégration Home Assistant ([`custom_components/fooodie`](custom_components/fooodie)) est un fin adaptateur autour du même
cœur : [`api.py`](fooodie/api.py) répond à l'API pour les deux, [`runtime.py`](fooodie/runtime.py) décide où vont les
réglages et le travail de fond. [`tools/integration_build.py`](tools/integration_build.py) intègre le cœur dans
l'intégration (généré, pas dans git) et crée le paquet de version pour HACS ; ses tests utilisent
pytest-homeassistant (Python 3.14) :
```bash
pip install --require-hashes --no-deps -r tools/requirements-integration.txt
python tools/integration_build.py
python -m pytest --cov --cov-config=tests/coverage.ini
```
L'app et l'intégration ont toujours la même version (`config.yaml` et `manifest.json`, vérifié par
`integration_build.py --check`).

Le marketplace de Home Assistant n'accepte pas de dépôt qui contient aussi une app : l'intégration est donc publiée dans son
propre dépôt [`bannanenbaer/fooodie-integration`](https://github.com/bannanenbaer/fooodie-integration). Il est généré et
jamais modifié là-bas : après chaque release signée, [`integration-publish.yml`](.github/workflows/integration-publish.yml) y
dépose la sortie de `python tools/integration_build.py --repo DIR` (l'intégration construite,
[`integration-repo/`](integration-repo) avec son README, `hacs.json` et ses vérifications, la licence), pose le même tag de
version et joint le `fooodie.zip` signé. Les modifications de l'intégration se font donc toujours dans ce dépôt-ci.

### Traductions
Le code contient les textes anglais ; l'allemand se trouve dans [`de.json`](fooodie/de.json) (serveur) et `FOOODIE_DE`
(carte). Le code, les commentaires et les noms de données sont en anglais ; l'allemand ne reste que là où ce sont des
données – le vocabulaire allemand des recettes (catalogue d'ingrédients, motifs de classement, phrases vocales).
[`migrate.py`](fooodie/migrate.py) transfère les données écrites par 0.7.0 (noms allemands de tables, colonnes, réglages et
fichiers) vers les noms actuels.

Les langues intégrées se trouvent dans `fooodie/languages/<code>.json`. Quand tu ajoutes ou modifies un texte anglais,
garde-les complètes :
```bash
python tools/languages.py check                  # missing, extra and suspicious texts (exit code 1 on errors)
python tools/languages.py backfill --ai claude   # translate missing texts with an AI (key from ANTHROPIC_API_KEY;
                                                 # also openai, gemini, ollama), check and add them
python tools/languages.py pending                # or: export missing texts to tools/pending/ to translate by hand,
python tools/languages.py apply                  #     then check and add them
python tools/languages.py new pt --ai claude     # add a new built-in language
```
Chaque traduction est vérifiée : marqueurs et emoji conservés, plus rien en anglais, la bonne écriture, le tutoiement, les
retours à la ligne, la longueur. La même vérification tourne dans l'app après une traduction par IA (Réglages → Langue →
Modifier la traduction) et sur GitHub à chaque push ([`.github/workflows/check.yml`](.github/workflows/check.yml)).

Ce README et le journal des modifications existent dans toutes les langues intégrées : `README.<code>.md` et
`fooodie/changelog/<code>.md` (anglais : `README.md` et `fooodie/CHANGELOG.md`, qu'affiche Home Assistant). Un test vérifie
que chaque langue a les mêmes versions dans le journal.

### Langues de la liste de courses
La liste de courses comprend les ingrédients, unités et pluriels en allemand, anglais, espagnol, français, néerlandais et
italien ([`ingredients.py`](fooodie/ingredients.py), [`ingredients_en.py`](fooodie/ingredients_en.py),
[`ingredients_world.py`](fooodie/ingredients_world.py)) et écrit les unités, emballages et rayons dans cette langue. L'IA
réécrit une fois les lignes dans d'autres langues dans la langue de la liste. L'addition fonctionne au mieux avec des unités
métriques.

### Démo en ligne
[`.github/workflows/pages.yml`](.github/workflows/pages.yml) publie une démo sur GitHub Pages à chaque push sur `main`. Elle
exécute [`panel.html`](fooodie/panel.html) et [`card.js`](fooodie/card.js) inchangés avec une couche simulée
([`demo/mock.js`](demo/mock.js)) qui répond à l'API dans le navigateur – pas de Home Assistant, pas de réseau, rien n'est
enregistré. La famille et les recettes inventées sont dans [`demo/recipes.json`](demo/recipes.json) ; les images sont
dessinées par [`tools/demo.py`](tools/demo.py), qui exécute aussi une fois la vraie app sur une base de données temporaire
pour calculer les détails des recettes, les filtres, le garde-manger et la liste de courses. Construire et regarder en local :
```bash
python tools/demo.py build _site
python -m http.server -d _site 8000     # then open http://localhost:8000 (?lang=de for German)
```

### Images prêtes à l'emploi
[`.github/workflows/images.yml`](.github/workflows/images.yml) construit l'image pour amd64 et aarch64 à chaque push sur
`main` qui touche `fooodie/` et la publie sous `ghcr.io/bannanenbaer/{arch}-fooodie:<version>` (les pull requests ne font
que la construire). [`config.yaml`](fooodie/config.yaml) indique à Home Assistant de l'utiliser (`image:`), installer et
mettre à jour revient donc à télécharger au lieu de construire sur l'appareil. Une version publiée n'est jamais écrasée :
pour une nouvelle image, augmente `version` dans [`config.yaml`](fooodie/config.yaml) et ne fusionne ce changement que
quand le code est terminé. Juste après une telle fusion, la mise à jour peut échouer pendant les quelques minutes que dure
la construction. Pour tester une copie locale sous `/addons`, supprime-y la ligne `image:`, Home Assistant construit alors à
partir du Dockerfile. Les images sont signées avec Cosign (sans clé, GitHub OIDC). La note de sécurité de Home Assistant
n'en tient pas compte aujourd'hui.

## Licence
Copyright (c) 2026 bannanenbaer (https://github.com/bannanenbaer/fooodie)

À partir de la version suivant la 0.8.0, Fooodie est un logiciel libre sous la
[GNU Affero General Public License v3.0 ou ultérieure](LICENSE) (AGPL-3.0-or-later). Quiconque distribue Fooodie ou une
version modifiée, ou propose une version modifiée comme service sur un réseau, doit rendre disponible le code source
complet sous la même licence.

Les versions jusqu'à la 0.8.0 incluse (et leurs images publiées) restent sous la PolyForm Noncommercial License 1.0.0.

<sub>Cette traduction est fournie à titre d'information ; le [README](README.md) anglais et le texte de la [licence](LICENSE) font foi.</sub>
