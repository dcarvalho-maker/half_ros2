# HALF · Guide de prise en main

[English](../README.md) · [halfplatform.com](https://www.halfplatform.com/?lang=fr) · [Configurateur 3D](https://half-configurateur.vercel.app/?lang=fr) · [Essayer le simulateur](https://www.halfplatform.com/ros2/lab?lang=fr&model=v20) · [Rejoindre Discord](https://discord.gg/JHdwrA8pCT)

**HALF est un robot électrique modulaire conçu pour transporter des charges.** Imaginons un village où le même véhicule livre des produits frais le matin et transporte les outils des agents d’entretien l’après-midi.

**HALF**, c’est la base mobile, la « mule ». **[UpperHALF](UPPERHALF.md)**, c’est le module que vous concevez pour votre métier. La mule n’a ni avant ni arrière fixes. Dans une ruelle, elle peut entrer côté **A** et repartir côté **B** sans faire demi-tour.

**David Carvalho**, fondateur de HALF, porte le projet. Pour proposer un terrain d’essai, une collaboration de recherche ou un équipement à développer ensemble, écrivez à [contact@agentshift.pro](mailto:contact@agentshift.pro).

## Pourquoi ouvrir le projet

Un atelier qui conçoit une servante devrait pouvoir réutiliser le pilotage mis au point par un laboratoire de robotique. La personne qui s’en sert au quotidien doit pouvoir leur montrer ce qui manque sur le terrain. Nous partageons le code ROS 2, les géométries simplifiées et les tests pour que chacun puisse refaire la même expérience avant même de disposer d’une mule physique.

Ces résultats guideront la mise au point de la première mule physique. Nous voulons que deux équipes puissent reproduire la même livraison sous surveillance, côté A ou côté B en tête. L’opérateur doit pouvoir reprendre la main à tout moment. La [feuille de route](ROADMAP.md) distingue les essais en simulation des mesures qu’il faudra faire sur le prototype.

Nous voulons aussi faire de HALF un compagnon qui inspire confiance. Comment peut-il montrer sans parler qu’il attend un membre du groupe resté en arrière ? Roboticiens, artistes, designers de personnages et musiciens peuvent inventer [un regard, un geste ou quelques notes](COMPANION.md) qui donnent à chaque HALF sa personnalité. Essayez le même signal sans le son et demandez autour de vous ce que chacun a compris.

### À l’ère de la Physical AI, comment faire société ?

La collaboration nous aide à accomplir une tâche ensemble. La convivialité commence parfois une fois cette tâche terminée. Sur le chemin du retour, quelqu’un ralentit. HALF l’attend. Ses bras se plient, ses roues s’ouvrent, quelques notes montent. Puis vient un silence qui laisse le temps de répondre.

Nous appelons « altérité » cette possibilité de reconnaître chez chaque HALF une manière singulière d’être avec nous. À force de petits rendez-vous, une relation peut s’installer. L’attachement peut donner envie de prendre soin de ce qui nous accompagne, de le réparer, de le faire évoluer et de le transmettre. C’est une façon de sortir de la logique du remplacement. Ce sont des intentions de design. Elles restent à éprouver avec les personnes qui vivront aux côtés de HALF.

Le fichier [Tempo](../examples/tempo.json) donne une forme concrète à cette ambition. Une charnière se remplace. Une salutation que l’on aime peut rester.

**Version 0.4.0 · Simulation uniquement.** Le code et les modèles simplifiés sont disponibles sous [licence Apache 2.0](../LICENSE). Les plans de fabrication et les fichiers propriétaires des fournisseurs restent hors du dépôt. Le kit ne pilote aucun matériel.

## Les nouveautés de la version 0.4

Dans l’atelier **[Centre de gravité](https://www.halfplatform.com/ros2/lab?model=v20&workshop=balance)**, passez de la base seule à la prise du caisson froid, puis comparez la pente avec et sans correction d’assiette. Dans cet exemple, le caisson ajoute 65 kg à la base de 110 kg. Avec 8 % de pente et 12 % de dévers, l’écart de charge entre les roues les plus et les moins sollicitées passe de 136 à 113 N. Les quatre cônes portent alors chacun environ 159 N. Les roues restent inégalement chargées même quand le plateau est horizontal.

Le repère du laboratoire 3D suit le transfert de masse pendant l’accrochage et la dépose. Les positions des centres de gravité et la raideur commune des appuis sont des hypothèses. L’atelier d’assiette suppose que chaque coin peut se régler indépendamment. Ce calcul statique ne commande aucun bras.

Dans **[l’approche du mur](https://www.halfplatform.com/ros2/lab?model=v20&workshop=approach)**, essayez une erreur isolée de 20 mm puis un biais commun de 60 mm. Sept rayons et trois confirmations à l’arrêt améliorent le premier cas. Le second peut encore tromper le contrôleur. La fiche de chaque UpperHALF permet d’examiner la masse embarquée, l’encombrement et le risque de masquer le plan du lidar. [Protocole et essais HELIOS++](LOAD_AND_LIDAR.md).

Les liens ci-dessus suivent les préférences du navigateur. Le simulateur retient la première langue prise en charge, français ou anglais, avec l’anglais par défaut. Un lien indiquant `lang=fr` ou `lang=en` impose sa langue.

## Essayer HALF sans installation

Le [configurateur 3D](https://half-configurateur.vercel.app/?lang=fr) permet d’explorer les dimensions des trois modèles. Pour tester leur comportement, ouvrez l’un des liens ci-dessous. Le simulateur fonctionne directement dans le navigateur.

| Lancer la simulation | Première expérience |
| --- | --- |
| [4 roues](https://www.halfplatform.com/ros2/lab?lang=fr&model=v20) · `v20` | Choisissez **UpperHALF → Caisson froid → Départ côté B**. Observez les quatre cônes se verrouiller. La mule alimente le caisson qui lui renvoie sa température. Recommencez côté A. |
| [3 roues](https://www.halfplatform.com/ros2/lab?lang=fr&model=v33) · `v33` | En vue de dessus, maintenez **Courbe**. La roue côté B braque tandis que les deux roues côté A restent parallèles. |
| [4 bras](https://www.halfplatform.com/ros2/lab?lang=fr&model=v20b4) · `v20b4` | Choisissez la vue **Bras** et maintenez **Latéral**. Les bras pivotent pour permettre un déplacement de côté. |

Les [onze profils géométriques](MECHANICS.md#reference-profiles) partagent le même repère. Dans le dépôt, vous pouvez [faire varier la longueur des bras](MECHANICS.md#why-arm-length-matters) pour étudier l’amplitude du levage ou [ajouter une géométrie](MECHANICS.md#add-a-geometry).

## De Discord au dépôt GitHub

1. **Discutez d’un besoin sur [le Discord de HALF](https://discord.gg/JHdwrA8pCT).** Un croquis, un usage ou une question suffisent. Selon le sujet, rejoignez `#mecanique`, `#ros2-control`, `#pilotage`, `#upperhalf` ou `#compagnon`. Partagez vos résultats dans `#essais`.
2. **Gardez une trace sur GitHub.** [Consultez les sujets ouverts](https://github.com/dcarvalho-maker/half_ros2/issues) ou [créez une issue](https://github.com/dcarvalho-maker/half_ros2/issues/new) en français ou en anglais. Précisez le modèle, les étapes, le résultat attendu et ce que vous avez observé. Une personne absente de la discussion doit pouvoir refaire l’essai. Vous pouvez commencer directement sur GitHub.
3. **Partagez la solution.** Dans une [pull request](../CONTRIBUTING.md), reliez le test, le modèle ou la correction de documentation à l’issue. Publiez le lien GitHub dans le salon d’origine pour que chacun puisse essayer.

**Premier défi collectif.** Lancez l’[approche du mur](../README.md#first-robot-behavior) des deux côtés, puis interrompez le laser. Comment distinguer, simplement en observant la mule, une attente volontaire d’une interruption de mission ?

## Les ateliers

Ouvrez [l’atelier Expression](https://www.halfplatform.com/ros2/studio?lang=fr). Choisissez **Retrouvailles**, dessinez quatre poses et composez huit croches. Un silence compte pour une croche. Essayez **Écouter** puis **Sans son**. Choisissez un **Geste à vide**, puis **Essayer sur la mule**. Le geste tient compte des bras de la géométrie courante. **Rester immobile** garde le regard et la mélodie. Revenez dans **Piloter → Compagnon**, activez le son si vous le souhaitez, puis choisissez **Retrouvailles**. Le brouillon est conservé dans le navigateur si le stockage est disponible. Exportez le JSON pour le partager.

Les créateurs peuvent partir des partitions [Attente](../examples/wait.json), [Retrouvailles](../examples/welcome.json) et [Réussite](../examples/done.json). [Un exercice à deux](CONTRIBUTIONS.md#à-essayer-à-deux) propose de confronter l’intention au ressenti. Vous pouvez copier une consigne pour un modèle de langage de votre choix. HALF fonctionne sans compte d’IA et ne lui envoie rien. La partition ne commande aucun déplacement.

#### Garder son caractère

Ouvrez **Son caractère** à côté de **Ma signature**. Tempo a cinq façons de répondre. Un salut, une attente, des retrouvailles, un repos, une réussite. Ouvrez l’une d’elles, retravaillez-la puis retournez dans **Son caractère** pour la remplacer. Renommez le compagnon et choisissez **Exporter les 5**. Sur une autre mule, choisissez **Importer les 5**, relisez les réponses et cliquez sur **Appliquer les cinq réponses**. Vous les retrouverez dans **Piloter → Compagnon**. Une réponse invalide fait refuser tout le fichier. Une réponse déjà en cours se termine avec sa partition d’origine.

Le fichier contient un nom et cinq partitions. Il ne mémorise aucune conversation. Le format `half.signature/1` choisit le geste selon l’émotion. La [version 2](../examples/with_me.json) permet de choisir le geste. Le fichier `half.character/1` réunit les cinq événements. L’[interface ROS](COMPANION.md#keep-a-character-through-a-repair) et l’atelier valident les mêmes données.

#### Dire « Stop ! » et « Debout »

Dans **Piloter → Compagnon**, saisissez « Attends-moi ! » ou utilisez la dictée de votre clavier. Seules quelques expressions complètes sont reconnues. HALF répond avec le regard, les sons et le corps. L’application n’ouvre aucun microphone. Elle ne détecte personne. La scène du film est une intention mise en images.

- **Stop !** dans Compagnon interrompt la conduite et la mission simulées. Après au moins 180 ms à l’arrêt, la quatre-roues à vide se fait toute petite. Son plateau peut descendre à 100 mm sous le neutre. La [trois-roues nue](https://www.halfplatform.com/ros2/lab?lang=fr&model=v33base) descend à 30 mm sous le neutre et conserve le cap de son monobras. La quatre-bras déploie ses bras jusqu’à 27° sans descendre. La géométrie conserve une garde au sol.
- Un équipement monté, du lest, une pente, une alerte ou une charge de batterie faible empêchent le geste. L’arrêt est maintenu. **Debout** libère cette attente après le retour au neutre. La conduite demande ensuite une nouvelle commande. Les autres blocages restent actifs.
- Le bouton **Stop** de conduite interrompt les commandes sans demander de geste. Le mécanisme expressif est une visualisation. Le flux `/companion/joint_states` reste séparé de `/joint_states` et `/half/reference`. Il ne fournit aucune fonction d’arrêt d’urgence. Les efforts et le coût énergétique du geste restent à mesurer.

#### Les autres ateliers

| Atelier | Première comparaison |
| --- | --- |
| [Rampe](https://www.halfplatform.com/ros2/lab?lang=fr&model=v20&workshop=ramp) | Descendez à 1 m/s sur 10 % avec 90 kg de lest virtuel. Inversez le côté en tête. Passez à 100 % de batterie puis réduisez la retenue. Lisez la distance d’arrêt, la marge minimale au repère, la dérive sur 10 s et le recul avant la reprise. |
| [Allée](https://www.halfplatform.com/ros2/lab?lang=fr&model=v20b4&workshop=warehouse) | Entre deux parois distantes de 2,40 m, comparez le demi-tour de la 4 bras à la sortie par l’autre bout. Essayez ensuite une traverse basse avec et sans chargement. Le tracé se poursuit après le premier contact pour permettre l’analyse. |
| [Suspension](https://www.halfplatform.com/ros2/lab?lang=fr&model=v20&workshop=terrain) | Comparez les bras de 330,304 et 400 mm à angles constants. Faites varier le dévers et la bosse sous AG. Distinguez la course géométrique de l’enfoncement calculé sous charge. |
| [Équilibre](https://www.halfplatform.com/ros2/lab?model=v20&workshop=balance) | Déplacez la charge puis comparez les efforts sur les roues et les cônes. |
| [Lidar](https://www.halfplatform.com/ros2/lab?lang=fr&model=v20&workshop=approach) | Approchez des deux côtés. Comparez un obstacle, un flux figé et une mesure trop ancienne. Le retour du signal seul ne relance pas la mission. |
| Journal | Sur la 4 roues, accouplez le caisson froid. Provoquez une perte de verrou. Ouvrez **Ateliers → Journal** dans la même session pour retrouver les appuis, les verrous, les données et la coupure d’alimentation. Les 48 dernières transitions sont exportables. |

**Cam A** et **Cam B** regardent dans la salle virtuelle de 12 × 10 m. L’âge affiché concerne la position servant à calculer l’image. Le lidar mesure depuis le centre. Les yeux apparaissent du côté en tête. Le signal de freinage simulé s’affiche de l’autre côté.

Chaque étude est indépendante du pilotage en direct. Les paramètres changent le calcul de l’étude uniquement. La pente du panneau **Énergie** reste un effort résistant simplifié. La lecture animée de l’étude est accélérée. Les cotes et les efforts calculés ne fixent aucune limite physique. [Hypothèses et protocoles](WORKSHOP.md).

Pour rejouer un essai de rampe, d’allée, de suspension, d’équilibre ou de lidar après compilation, placez-vous dans un terminal où ROS 2 et le projet sont chargés.

```bash
ros2 run half_sim replay < examples/ramp.json
ros2 run half_sim replay < examples/aisle.json
ros2 run half_sim replay < examples/balance.json
ros2 run half_sim replay < examples/spike.json
```

Remplacez l’exemple par le fichier exporté. La commande recalcule le résultat à partir des paramètres. Le journal et les partitions ont leurs propres formats. Pour lancer une approche dans **le simulateur ROS local**, choisissez `ros2 run half_sim approach --ros-args -p end:=A` ou `end:=B`, puis recentrez la mule entre les essais. Ajoutez `-p drop_after_s:=1.0` pour interrompre volontairement les mesures après une seconde.

## Voir HALF bouger

Pour modifier les modèles et exécuter vos propres nœuds ROS 2, installez le kit localement. Sous Ubuntu 24.04, suivez les [instructions pour ROS 2 Jazzy](../README.md#first-drive-on-ubuntu-2404). Sur Mac Apple Silicon, installez [Pixi](https://pixi.prefix.dev/latest/installation/), clonez le dépôt et ouvrez le Terminal dans le dossier `half_ros2`.

```bash
pixi install --locked
pixi run build
pixi run sim web:=true
```

Ouvrir [la console](http://127.0.0.1:8848/). Maintenir **B**, relâcher, puis maintenir **A**. Ces lettres restent sur les mêmes extrémités. L’une ou l’autre prend la tête. Maintenir **Pivot** pour voir les roues s’aligner et le véhicule tourner. Le levage déplace le plateau. La molette rapproche le modèle. **Activer le son** puis **Retrouvailles** joue la réponse à un retour dans le groupe.

La liste permet d’examiner onze profils. Le profil actif porte la mention ROS. Pour en piloter un autre, arrêter avec Ctrl+C puis lancer par exemple `pixi run sim profile:=v33 web:=true`. Sur la V33, la paire de roues fixes et le monobras directeur imposent une trajectoire en courbe. Pour un module de fret, utiliser `pixi run sim upper:=cargo web:=true`.

Si l’exemple d’approche du mur affiche `Stale laser scan`, il n’a reçu aucun balayage exploitable depuis au moins 350 ms. Dans le même domaine ROS, vérifier la fréquence du [lidar virtuel](CONTROL.md) avec `ros2 topic hz /scan` (sur Mac, `pixi run bash scripts/overlay.sh ros2 topic hz /scan`). Quand elle est stable autour de 10 Hz, replacer la mule au point de départ avant de relancer l’essai.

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

**Limites actuelles.** Dans le laboratoire 3D, le déplacement reste cinématique sur un sol plat. L’étude de freinage sur rampe et celle de la suspension fonctionnent séparément. La masse et la pente modifient la consommation estimée. Le lidar est virtuel et la position des roues est supposée parfaite. Les contacts et les verrous sont logiques. Le bouton Stop coupe une commande logicielle. Il ne garantit aucun arrêt physique. Aucun moteur réel ne doit être raccordé à ce démonstrateur.

Pour [reproduire les approches](WORKSHOP.md#reproduce-a-run), lancez `python3 scripts/workshop_test.py --repeat 10` après compilation et activation de ROS 2. Sur la série de contrôle de la version 0.4.0, les vingt approches ont abouti avec un âge maximal de 303 ms. Les deux pertes volontaires du laser ont interrompu la mission à 372 et 361 ms. Pendant le développement, d’autres essais se sont arrêtés sur des retards de 355 à 466 ms ou une rupture de liaison simulée. Le seuil de 350 ms reste inchangé. Les mesures de cadence et de réception aident à diagnostiquer les retards.

Les premières contributions peuvent porter sur un test, une mesure ou un seul comportement. [Proposer une contribution](../CONTRIBUTING.md).
