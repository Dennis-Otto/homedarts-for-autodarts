---
description: "De zéro au tableau des scores sur une tablette à côté de votre cible Autodarts en une heure environ : Home Assistant, l'intégration et le tableau de bord."
---

# De zéro au tableau des scores

[← Documentation](README.md) · [English](getting-started.md)

Vous jouez sur une cible Autodarts et n'avez jamais utilisé Home Assistant ? Ce guide vous mène de zéro jusqu'au tableau des scores sur une tablette à côté de votre cible. Home Assistant et l'intégration sont gratuits. Comptez environ une heure ; l'essentiel de ce temps passe dans l'installation de Home Assistant lui-même.

<img src="images/en/scoreboard-lobby.png" alt="Écran de nouvelle partie sur une tablette en paysage : les jeux par groupe avec 501 choisi, Alex et Sam avec leur photo, Sam qui part de 301, trois manches pour gagner un set, double out et le bouton de démarrage" width="760">

**Sur cette page :** [Ce qu'il vous faut](#ce-quil-vous-faut) · [1. Installer Home Assistant](#1-installer-home-assistant) · [2. Ouvrir le Marketplace](#2-ouvrir-le-marketplace) · [3. Installer l'intégration](#3-installer-lintégration) · [4. Ajouter votre cible](#4-ajouter-votre-cible) · [5. Créer le tableau de bord](#5-créer-le-tableau-de-bord) · [6. Placer le tableau des scores à côté de la cible](#6-placer-le-tableau-des-scores-à-côté-de-la-cible) · [7. Jouer votre première partie](#7-jouer-votre-première-partie) · [Et ensuite](#et-ensuite) · [Si quelque chose ne marche pas](#si-quelque-chose-ne-marche-pas)

## Ce qu'il vous faut

- **Votre cible Autodarts,** installée et en état de marche. [Appareils pris en charge](index.fr.md#appareils-pris-en-charge) liste les installations testées. Pas encore de caméras ? Les [questions fréquentes](faq.fr.md) expliquent comment saisir les fléchettes à la main sur la cible elle-même. Pas d'Autodarts ? [Jouez sans Autodarts](without-autodarts.md) sur n'importe quelle cible, en saisissant vos fléchettes sur un pavé numérique.
- **Un appareil pour Home Assistant** qui reste allumé, sur le même réseau que la cible : un Raspberry Pi 4 ou 5, un mini PC ou une machine virtuelle sur un ordinateur toujours allumé. Home Assistant vend aussi des appareils prêts à l'emploi. Prenez un appareil dédié : le PC de la cible a besoin de sa puissance pour la détection.
- **Un écran pour le tableau des scores,** si vous en voulez un : une tablette, une télévision avec un navigateur ou un vieux téléphone, avec [un navigateur récent](scoreboard.md#browsers).

## 1. Installer Home Assistant

Suivez le [guide d'installation](https://www.home-assistant.io/installation/) officiel pour votre appareil ; il montre chaque étape en images. Sur un Raspberry Pi, choisissez **Home Assistant OS** ([guide pour le Raspberry Pi](https://www.home-assistant.io/installation/raspberrypi)).

À la fin, ouvrez Home Assistant dans un navigateur, en général à l'adresse `http://homeassistant.local:8123`, et créez votre compte. Le [guide de première configuration](https://www.home-assistant.io/getting-started/onboarding/) explique les questions.

## 2. Ouvrir le Marketplace

Le Marketplace est la boutique des intégrations et des cartes de la communauté, comme celle-ci, et il est fourni avec Home Assistant. Ouvrez **Paramètres → Marketplace** et lisez son avertissement : tout ce qu'il propose vient de la communauté, pas du projet Home Assistant. Acceptez-le une fois, et le Marketplace peut installer. Vous n'avez pas besoin de compte GitHub pour cela.

## 3. Installer l'intégration

[![Ouvrez votre Home Assistant et affichez ce dépôt dans le Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Dennis-Otto&repository=homedarts-for-autodarts&category=integration)

1. Sélectionnez le bouton ci-dessus et confirmez l'adresse de votre Home Assistant. Le Marketplace ouvre cette intégration. Sans le bouton : ouvrez **Paramètres → Marketplace**, recherchez **HomeDarts** et ouvrez-la.
2. Sélectionnez **Installer**, puis de nouveau **Installer** dans la fenêtre.
3. Si Home Assistant demande un redémarrage, redémarrez-le : **Paramètres → Système**, le bouton d'alimentation en haut à droite, **Redémarrer Home Assistant**.

## 4. Ajouter votre cible

[![Ouvrez votre Home Assistant et commencez à configurer HomeDarts for Autodarts.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=homedarts)

Avec Board Manager 2, Home Assistant trouve en général la cible tout seul : **Paramètres → Appareils et services** affiche **Autodarts Board** avec son adresse sous *Découvertes*. Sélectionnez **Ajouter** et confirmez **Cible Autodarts détectée**. L'animation montre le chemin d'ici jusqu'au tableau des scores, en moins d'une minute.

<img src="images/en/setup.webp" alt="Animation : la configuration en cinq étapes légendées, en anglais, sur l'écran d'un téléphone. 1 : Home Assistant affiche la cible trouvée sous Découvertes. 2 : ajouter et confirmer dans la fenêtre Cible Autodarts détectée ; la cible est configurée et sa page d'appareil s'ouvre. 3 : paramètres, tableaux de bord, ajouter un tableau de bord. 4 : la recherche trouve HomeDarts, le titre HomeDarts, créer. 5 : le nouveau tableau de bord s'ouvre sur la vue en direct, puis sur le tableau des scores, qui compte trois triples 20 jusqu'à 180" width="100%">

Sinon, sélectionnez le bouton ci-dessus, puis choisissez **Rechercher des cibles sur ce réseau**, ou **Saisir l'adresse de la cible** avec l'adresse IP du PC de la cible. HomeDarts lui-même n'a besoin d'aucun compte Autodarts.

<img src="images/en/setup-menu.png" alt="Le menu de configuration de HomeDarts : rechercher des cibles sur ce réseau, saisir l'adresse d'une cible, une cible via Bluetooth ou une cible sans Autodarts" width="580">

Le [guide d'installation](installation.fr.md#ajouter-votre-cible) explique chacune de ces façons en détail. Sans Autodarts, choisissez **Cible sans Autodarts** et donnez un nom à la cible ; [Play without Autodarts](without-autodarts.md) montre la suite.

## 5. Créer le tableau de bord

[![Ouvrez votre Home Assistant et affichez vos tableaux de bord.](https://my.home-assistant.io/badges/lovelace_dashboards.svg)](https://my.home-assistant.io/redirect/lovelace_dashboards/)

Le bouton ouvre **Paramètres → Tableaux de bord**. Sélectionnez-y **Ajouter un tableau de bord** puis, tout en bas, **HomeDarts**, donnez-lui un titre et sélectionnez **Créer** ; vous le trouvez ensuite dans la barre latérale. C'est un tableau de bord complet pour votre cible, avec des vues pour la partie en direct, le tableau des scores, l'entraînement, les joueurs et la cible. Il se met à jour tout seul quand vous ajoutez une cible ou qu'une version suivante apporte de nouvelles vues.

<img src="images/en/dashboard-strategy.png" alt="La vue d'entraînement du tableau de bord automatique" width="760">

## 6. Placer le tableau des scores à côté de la cible

1. Sur la tablette, ouvrez Home Assistant dans le navigateur ou dans l'[application Home Assistant](https://companion.home-assistant.io/) et connectez-vous. Un utilisateur à part, sans droits d'administrateur, empêche l'écran de modifier vos paramètres.
2. Ouvrez le tableau de bord HomeDarts et sa vue *Tableau des scores*.
3. Touchez **Menu → Plein écran** en haut à droite du tableau des scores : il remplit l'écran et le garde allumé. Là où le navigateur ne peut pas le garder allumé, comme Safari à une adresse en `http://`, désactivez la mise en veille de la tablette ; voir [plein écran](scoreboard.md#full-screen).
4. Touchez **Menu → Annonceur** si l'écran doit annoncer les points et les gagnants. D'ici là, il reste muet.

Le [guide du tableau des scores](scoreboard.md#set-up-the-screen) donne les détails et les options.

## 7. Jouer votre première partie

Touchez **Nouvelle partie** dans la vue *En direct* ou sur le tableau des scores. Choisissez 501, ajoutez-vous, ajoutez le **bot** avec **+ Bot** si vous jouez seul, puis touchez **Démarrer 501**. Lancez vos fléchettes : le tableau des scores compte, affiche votre combinaison de finish et passe la main après chaque volée.

Si la cible lit mal une fléchette, touchez-la dans la volée et corrigez-la. Le [guide des jeux](games.md#start-a-game) présente chaque jeu et les autres façons d'en lancer un.

## Et ensuite

- **Lumière et son :** les [blueprints](automations.md#blueprints) font clignoter vos lampes à chaque 180, annoncent les scores ou prennent une photo de temps fort. Ils sont livrés avec l'intégration et vous attendent sur la page des blueprints de Home Assistant.
- **Vos progrès :** les records personnels, une carte de chaleur de vos fléchettes, les tendances et les succès sont dans le [guide des statistiques](statistics.md).
- **Des amis à la maison :** les équipes, les handicaps et les tournois jusqu'à 32 joueurs sont dans le [guide des jeux](games.md).

## Si quelque chose ne marche pas

- Le [guide de dépannage](troubleshooting.md) explique chaque message de la configuration et chaque avis de réparation.
- Posez votre question dans les [GitHub Discussions](https://github.com/Dennis-Otto/homedarts-for-autodarts/discussions/categories/q-a). Les questions y reçoivent leur réponse, et chaque réponse aide aussi le joueur suivant. Les questions en anglais ou en allemand reçoivent la réponse la plus rapide.
- Si votre installation ne figure pas dans la liste des [appareils pris en charge](index.fr.md#appareils-pris-en-charge), un [rapport de compatibilité](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new?template=board_compatibility.yml) nous aide, que cela fonctionne ou non.
