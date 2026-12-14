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

**Limites actuelles.** Le modèle calcule les mouvements sur un sol plat. Le lidar est virtuel, la charge est graphique et la position des roues est supposée parfaite. Le bouton Stop coupe une commande logicielle. Il ne garantit aucun arrêt physique. Aucun moteur réel ne doit être raccordé à ce démonstrateur.

Les premières contributions peuvent porter sur un test, une mesure ou un seul comportement. [Proposer une contribution](../CONTRIBUTING.md).
