# HALF · Guide de prise en main

La mule transporte un module de travail appelé **UpperHALF**. Le même socle peut porter un plateau, un sac, une servante ou des capteurs. Un partenaire peut développer son module sans réécrire le pilotage. Notre premier objectif est un trajet reproductible sous surveillance, avec possibilité de reprendre la main.

## Voir HALF bouger

Sur Mac Apple Silicon, installer [Pixi](https://pixi.prefix.dev/latest/installation/), puis ouvrir le Terminal dans le dossier du dépôt. Sous Ubuntu 24.04, suivre [l'installation ROS 2 Jazzy](../README.md#first-drive-on-ubuntu-2404).

```bash
pixi install --locked
pixi run build
pixi run sim web:=true
```

Ouvrir [la console](http://127.0.0.1:8848/). Maintenir **B**, relâcher, puis maintenir **A**. Ces lettres restent sur les mêmes extrémités. L’une ou l’autre prend la tête. Maintenir **Pivot** pour voir les roues s’aligner et le véhicule tourner. Le levage déplace le plateau. La molette rapproche le modèle. **Activer le son** puis **Retrouvailles** joue la réponse à un retour dans le groupe.

La liste permet d’examiner dix profils. Le profil actif porte la mention ROS. Pour en piloter un autre, arrêter avec Ctrl+C puis lancer par exemple `pixi run sim profile:=v33 web:=true`. Sur la V33, la paire de roues fixes et le monobras directeur imposent une trajectoire en courbe. Pour un module de fret, utiliser `pixi run sim upper:=cargo web:=true`.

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
