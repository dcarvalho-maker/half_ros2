# HALF · Guide de prise en main

[English](../README.md) · [halfplatform.com](https://www.halfplatform.com/?lang=fr) · [Configurateur 3D](https://half-configurateur.vercel.app/?lang=fr) · [Essayer le simulateur](https://www.halfplatform.com/ros2/lab?lang=fr&model=v20) · [Rejoindre Discord](https://discord.gg/JHdwrA8pCT)

**HALF est un robot électrique modulaire conçu pour transporter des charges.** Imaginons un village où le même véhicule livre des produits frais le matin et transporte les outils des agents d’entretien l’après-midi.

**HALF**, c’est la base mobile, la « mule ». **[UpperHALF](UPPERHALF.md)**, c’est le module que vous concevez pour votre métier. La mule n’a ni avant ni arrière fixes. Dans une ruelle, elle peut entrer côté **A** et repartir côté **B** sans faire demi-tour.

**David Carvalho**, fondateur de HALF, porte le projet. Pour proposer un terrain d’essai, une collaboration de recherche ou un équipement à développer ensemble, écrivez à [contact@agentshift.pro](mailto:contact@agentshift.pro).

## Pourquoi ouvrir le projet

Un atelier qui conçoit une servante devrait pouvoir réutiliser le pilotage mis au point par un laboratoire de robotique. La personne qui s’en sert au quotidien doit pouvoir leur montrer ce qui manque sur le terrain. Nous partageons le code ROS 2, les géométries simplifiées et les tests pour que chacun puisse refaire la même expérience avant même de disposer d’une mule physique.

Ces résultats guideront la mise au point de la première mule physique. Nous voulons que deux équipes puissent reproduire la même livraison sous surveillance, côté A ou côté B en tête. L’opérateur doit pouvoir reprendre la main à tout moment. La [feuille de route](ROADMAP.md) distingue les essais en simulation des mesures qu’il faudra faire sur le prototype.

Nous voulons aussi faire de HALF un compagnon qui inspire confiance. Comment peut-il montrer sans parler qu’il attend un membre du groupe resté en arrière ? Roboticiens, artistes, designers de personnages et musiciens peuvent inventer [un regard, une lumière ou quelques notes](COMPANION.md) qui donnent à chaque HALF sa personnalité. Essayez le même signal sans le son et demandez autour de vous ce que chacun a compris.

**Version 0.2.0 · Simulation uniquement.** Le code et les modèles simplifiés sont disponibles sous [licence Apache 2.0](../LICENSE). Les plans de fabrication et les fichiers propriétaires des fournisseurs restent hors du dépôt. Le kit ne pilote aucun matériel.

## Essayer HALF sans installation

Le [configurateur 3D](https://half-configurateur.vercel.app/?lang=fr) permet d’explorer les dimensions des trois modèles. Pour tester leur comportement, ouvrez l’un des liens ci-dessous. Le simulateur fonctionne directement dans le navigateur.

| Lancer la simulation | Première expérience |
| --- | --- |
| [4 roues](https://www.halfplatform.com/ros2/lab?lang=fr&model=v20) · `v20` | Choisissez **UpperHALF → Caisson froid → Départ côté B**. Observez les quatre cônes se verrouiller. La mule alimente le caisson qui lui renvoie sa température. Recommencez côté A. |
| [3 roues](https://www.halfplatform.com/ros2/lab?lang=fr&model=v33) · `v33` | En vue de dessus, maintenez **Courbe**. La roue côté B braque tandis que les deux roues côté A restent parallèles. |
| [4 bras](https://www.halfplatform.com/ros2/lab?lang=fr&model=v20b4) · `v20b4` | Choisissez la vue **Bras** et maintenez **Latéral**. Les bras pivotent pour permettre un déplacement de côté. |

Les [dix profils géométriques](MECHANICS.md#reference-profiles) partagent le même repère. Dans le dépôt, vous pouvez [faire varier la longueur des bras](MECHANICS.md#why-arm-length-matters) pour étudier l’amplitude du levage ou [ajouter une géométrie](MECHANICS.md#add-a-geometry).

## De Discord au dépôt GitHub

1. **Discutez d’un besoin sur [le Discord de HALF](https://discord.gg/JHdwrA8pCT).** Un croquis, un usage ou une question suffisent. Selon le sujet, rejoignez `#mecanique`, `#ros2-control`, `#pilotage`, `#upperhalf` ou `#compagnon`. Partagez vos résultats dans `#essais`.
2. **Gardez une trace sur GitHub.** [Consultez les sujets ouverts](https://github.com/dcarvalho-maker/half_ros2/issues) ou [créez une issue](https://github.com/dcarvalho-maker/half_ros2/issues/new) en français ou en anglais. Précisez le modèle, les étapes, le résultat attendu et ce que vous avez observé. Une personne absente de la discussion doit pouvoir refaire l’essai. Vous pouvez commencer directement sur GitHub.
3. **Partagez la solution.** Dans une [pull request](../CONTRIBUTING.md), reliez le test, le modèle ou la correction de documentation à l’issue. Publiez le lien GitHub dans le salon d’origine pour que chacun puisse essayer.

**Premier défi collectif.** L’[exemple d’approche d’un mur](../README.md#first-robot-behavior) fonctionne côté B. Peut-on reproduire l’approche côté A, s’arrêter avec le lidar à 2,2 m du mur et vérifier la réaction si les mesures cessent d’arriver ?

## Voir HALF bouger

Pour modifier les modèles et exécuter vos propres nœuds ROS 2, installez le kit localement. Sous Ubuntu 24.04, suivez les [instructions pour ROS 2 Jazzy](../README.md#first-drive-on-ubuntu-2404). Sur Mac Apple Silicon, installez [Pixi](https://pixi.prefix.dev/latest/installation/), clonez le dépôt et ouvrez le Terminal dans le dossier `half_ros2`.

```bash
pixi install --locked
pixi run build
pixi run sim web:=true
```

Ouvrir [la console](http://127.0.0.1:8848/). Maintenir **B**, relâcher, puis maintenir **A**. Ces lettres restent sur les mêmes extrémités. L’une ou l’autre prend la tête. Maintenir **Pivot** pour voir les roues s’aligner et le véhicule tourner. Le levage déplace le plateau. La molette rapproche le modèle. **Activer le son** puis **Retrouvailles** joue la réponse à un retour dans le groupe.

La liste permet d’examiner dix profils. Le profil actif porte la mention ROS. Pour en piloter un autre, arrêter avec Ctrl+C puis lancer par exemple `pixi run sim profile:=v33 web:=true`. Sur la V33, la paire de roues fixes et le monobras directeur imposent une trajectoire en courbe. Pour un module de fret, utiliser `pixi run sim upper:=cargo web:=true`.

Si l’exemple d’approche du mur affiche `Stale laser scan`, il n’a reçu aucune mesure valide dans l’axe de déplacement depuis plus de 350 ms. Dans le même domaine ROS, vérifier la fréquence du [lidar virtuel](CONTROL.md) avec `ros2 topic hz /scan` (sur Mac, `pixi run bash scripts/overlay.sh ros2 topic hz /scan`). Quand elle est stable autour de 10 Hz, replacer la mule au point de départ avant de relancer l’essai.

## Essayer la mission froid

Sur la mule par défaut, au point de départ, sélectionner **UpperHALF → Caisson froid → Départ côté B**. Le simulateur abaisse le plateau, en vérifie les quatre contacts et les quatre verrous, puis attend une réponse du module. Le froid démarre. À 6 °C simulés, la mule avance d’un mètre, marque une pause, revient et dépose le caisson. Le bilan distingue la distance parcourue, les Wh tirés des cartouches et la part consommée par le caisson. Essayer aussi le côté A.

Pour explorer les étapes à la main, choisir **Accoupler** puis **Cônes**. Les traits de la vue éclatée montrent les correspondances entre les pieds et la base. Les repères AG, AD, BG et BD associent chaque extrémité A ou B au côté gauche ou droit. La séparation graphique facilite la lecture et ne change aucune cote. Le banc de prise et dépose est réservé à la V20.

Le menu propose le froid, les casiers, la benne, la servante, les capteurs, la réserve auxiliaire et la recharge d’une seconde batterie virtuelle. Le plateau passif ne reçoit ni énergie ni données. **Tester une panne** permet de perdre un contact ou un verrou, de simuler une identité incompatible ou de couper les échanges. Après un défaut, sélectionner **Réarmer**. La mission reste interrompue.

## Comprendre l’énergie

Dans **Énergie**, comparer l’arrêt, le déplacement et le fonctionnement d’un module. Le modèle additionne les postes de consommation. Le nombre de cartouches actives se règle indépendamment du dessin des façades. Un lot contient une à huit cartouches de 1 ou 1,3 kWh, toutes du même type. À l’arrêt, **Échanger une** remplace une cartouche, à condition qu’une autre reste en service. Les consignes de charge et de pente sont des hypothèses d’essai.

Le modèle d’étude MIC emploie une réduction 20:1, un point de référence à 2 kW pendant 15 minutes et une pointe à 3 kW par moteur. La durée d’essai en pointe, le bus fictif de 50,4 V, les rendements et les températures sont paramétrables. Les valeurs devront être confrontées aux données constructeur. Les résultats d’autonomie ne constituent pas une promesse de distance.

## Associer les équipements électroniques

Dans **Système**, sélectionner le calculateur, le contrôleur, le BMS ou la motorisation. Le panneau précise le logiciel, la liaison envisagée et le sujet ROS 2. Simuler une perte de liaison. La reprise demande un retour valide puis un réarmement. La commande filaire simulée prend le dessus sur la radio, puis vient la commande locale et enfin la mission. Le simulateur ne se connecte à aucun matériel.

Un contributeur peut tester sa propre application avec la [balance de quai](../examples/scale.py). Elle dialogue avec la mule uniquement par les sujets `/upper/request` et `/upper/feedback`. Les documents techniques détaillent [l’échange](UPPERHALF.md), [les hypothèses de calcul](ENERGY.md) et [l’inventaire électronique](SYSTEMS.md).

## Examiner les bras

Sur la V20, cliquer sur **Bras**. Le plateau devient transparent. Déplacer **Levage** pour observer les bras et la compensation de l’orientation des porte-fusées. La distance entre les axes reste à 330,3 mm tandis que la portée horizontale varie. Le centre de roue est déporté de 174 mm au-delà de l’axe de direction.

Le curseur **Étude de longueur** calcule séparément une course possible à angles identiques. Avec 400 mm entre axes, la course géométrique passe de 200 à environ 242 mm. Le curseur laisse les commandes ROS inchangées. Le réglage de hauteur à l’arrêt repose sur un ancrage de lame mobile dans le concept mécanique. La déformation sous charge et les butées restent à caractériser. Voir la [cinématique](MECHANICS.md#why-arm-length-matters).

## Ce qu’un roboticien peut construire

| Domaine | Premier travail utile |
| --- | --- |
| [Mécanique](MECHANICS.md) | Comparer les cotes, vérifier la place des roues en braquage et publier les écarts mesurés. |
| [Contrôle](CONTROL.md) | Confronter les neuf consignes de la V20 aux retours d’un banc virtuel, puis étudier les informations nécessaires aux pilotes matériels. |
| [Pilotage](ROADMAP.md) | Partir de l’approche du mur, ajouter une cible simulée, interrompre le trajet puis obtenir une nouvelle autorisation. |
| [UpperHALF](UPPERHALF.md) | Décrire un module, ses appuis, sa masse, son énergie et ses données. Les valeurs inconnues restent explicites. |
| [Compagnon](COMPANION.md) | Relier la même intention exprimée dans plusieurs langues à une réaction sans paroles. Tester la compréhension du regard et des sons avec des personnes. |

**Limites actuelles.** Le déplacement reste cinématique sur un sol plat. La masse et la pente modifient la consommation estimée. Le lidar est virtuel et la position des roues est supposée parfaite. Les contacts et les verrous sont logiques. Le bouton Stop coupe une commande logicielle. Il ne garantit aucun arrêt physique. Aucun moteur réel ne doit être raccordé à ce démonstrateur.

Les premières contributions peuvent porter sur un test, une mesure ou un seul comportement. [Proposer une contribution](../CONTRIBUTING.md).
