// Local console only. Translate visible copy, never IDs, topics, commands or user scores.
import {preferredLanguage} from './language.js'
export const language=preferredLanguage(location.search,navigator.languages,navigator.language)
export const fr=language==='fr'
export const t=(f,e)=>fr?f:e
document.documentElement.lang=language

const english={
  'Assiette et appuis ↗':'Balance and loads ↗',
  'HALF · ROS 2 · Laboratoire':'HALF · ROS 2 · Lab',
  'Laboratoire de mobilité':'Mobility lab','Connexion…':'Connecting…','Ateliers ↗':'Workshops ↗',
  'Dessus':'Top','Profil':'Side','Roue':'Wheel','Bras':'Arms','Caméra A':'Camera A','Caméra B':'Camera B',
  'Géométrie':'Geometry','Géométrie des bras':'Arm geometry','Étude de longueur':'Arm length',
  'Revenir à la cote du modèle':'Reset to model length','Suspension sous charge ↗':'Loaded suspension ↗',
  'Bras au neutre et positions limites autour de son articulation':'Arm at neutral and at the limits of its travel',
  'À angles constants, hors collisions. Cette étude ne modifie pas les commandes ROS.':'Fixed angles, no collisions. This study leaves ROS commands unchanged.',
  'Aperçu statique':'Static preview','Pour piloter ce modèle, relancer la simulation avec ce profil.':'Relaunch the simulation with this profile to drive the model.',
  'Retour au direct':'Back to live view','Laboratoire':'Lab','Piloter':'Drive','Énergie':'Energy','Système':'Systems',
  'Remplacer à 100 %':'Swap at 100%','Réarmer':'Reset fault','Pilotage':'Drive controls',
  '↶ Courbe':'↶ Curve','Courbe ↷':'Curve ↷','↖ Crabe':'↖ Crab','Crabe ↗':'Crab ↗','⟲ Pivot':'⟲ Spin','Pivot ⟳':'Spin ⟳',
  'Maintenir pour rouler. Relâcher pour arrêter.':'Hold to move. Release to stop.',
  'Freinage en pente ↗':'Slope braking ↗','Allée ↗':'Aisle ↗','Levage · conduite':'Deck lift',
  'Recentrer au départ':'Reset to origin','Compagnon':'Companion','Activer le son':'Enable sound',
  'Salut':'Hello','Doute':'Unsure','Attente':'Waiting','Retrouvailles':'Reunion','Repos':'Rest',
  'Réussite':'Success','Stop !':'Stop!','Debout':'Stand up','Dire':'Say','Attends-moi !':'Wait for me!',
  'Dire à HALF par écrit ou avec la dictée du clavier':'Talk to HALF by typing or using keyboard dictation',
  'Saisissez ou dictez au clavier « Bonjour », « Attends-moi », « Stop ! » ou « Debout ». La mule à vide réagit à plat, une fois immobile.':'Type or dictate “Hello”, “Wait for me”, “Stop!” or “Stand up”. The empty mule changes posture when stopped on level ground.',
  'Créer un regard, une mélodie et un geste ↗':'Design a gaze, melody and gesture ↗','Journal UpperHALF ↗':'UpperHALF log ↗',
  'Équipement':'Equipment','Le banc à quatre cônes utilise la mule 4 roues. Relancez la simulation avec le profil v20 pour accoupler un module.':'The four-cone bay uses the four-wheel mule. Relaunch with profile v20 to connect a module.',
  'Accoupler':'Connect','Déposer':'Detach','Cônes':'Cones','Recentrer à la station':'Reset to bay',
  'Mission froid':'Cold run','Prise du caisson, refroidissement, aller-retour sur 1 m et dépose.':'Pick up the cold box, cool it, travel one metre and return to drop it off.',
  'Départ côté A':'Start from A','Départ côté B':'Start from B','Contacts et verrous':'Contacts and locks',
  'Retour individuel des quatre cônes':'Feedback from each of the four cones','Panne du module':'Module fault',
  'Données':'Data','Alimentation':'Power','Scénario':'Scenario','Interrompre':'Interrupt','Tester une panne':'Test a fault',
  'Simuler':'Simulate','Énergie restante':'Stored energy','Prélèvement net':'Net draw','Motorisation':'Powertrain',
  'Arbre':'Shaft','tr/min':'rpm','Cartouches et échange':'Packs and swaps','Nombre':'Count','Capacité':'Capacity',
  '1,3 kWh':'1.3 kWh','Charge %':'Charge %','Configurer le lot':'Configure bank','Échanger une':'Swap one',
  'Charge et pente':'Load and slope','Ajout en kg':'Added mass in kg','Pente en %':'Grade in %','Appliquer':'Apply',
  'Résistance en montée dans les deux sens. Valeurs d’essai, hors dimensionnement.':'Uphill resistance in both directions. Illustrative values only.',
  'Tester les limites':'Test limits','Mise en réserve':'Reserve','Surchauffe':'Overheat',
  'Essai de perte du lidar ↗':'LiDAR loss trial ↗','Chaîne de commande':'Control chain',
  'Les liaisons et le contrôleur sont virtuels. Sélectionnez un composant pour voir son rôle et son protocole.':'Links and controller are virtual. Select a component for its role and protocol.',
  'Simuler une perte de liaison':'Simulate link loss','Autres équipements et interfaces':'Other devices and interfaces',
  'Simulation uniquement · Les puissances et températures sont des estimations. Glisser pour tourner, molette pour zoomer.':'Simulation only · Power and temperature are estimates. Drag to orbit and scroll to zoom.',
  'Attentif':'Attentive','Prêt':'Ready','Compris':'Got it','Je peux':'I can','Je ne peux pas':'I cannot',
  'Pas compris':'Please clarify','Je vais à gauche':'Turning left','Je vais à droite':'Turning right',
  'Complice':'Hello','Relié':'Connected','J’apprends':'Learning','Joie':'Joy','Je galère':'Struggling',
  'Bloqué':'Blocked','Fatigué':'Tired','Recharge':'Charging','Arrêt d’urgence':'Emergency stop','Hors service':'Out of service'
}
export const translate=label=>fr||!Object.hasOwn(english,label)?label:english[label]
if(!fr){
  document.title=translate(document.title)
  const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT)
  for(let node=walker.nextNode();node;node=walker.nextNode()){
    const original=node.data.trim()
    if(original)node.data=node.data.replace(original,translate(original))
  }
  for(const attr of ['aria-label','placeholder']){
    document.querySelectorAll('['+attr+']').forEach(el=>el.setAttribute(attr,translate(el.getAttribute(attr))))
  }
}

const equipmentEN={cold:'Cold box',locker:'Parcel lockers',bin:'Tipper',tools:'Tool cart',
  survey:'Sensor rack',reserve:'Auxiliary battery',relay:'Energy relay',cargo:'Passive tray'}
const systemsEN={
  computer:['Jetson Orin','Decisions and missions','Linux · ROS 2 Jazzy / rclpy','UART or USB to MCU'],
  mcu:['STM32 controller','Command arbitration','Firmware to be defined · Python model','UART or USB · logical link'],
  bms:['Batteries and BMS','State of charge','HALF energy model','CAN or UART · private protocol'],
  drives:['Motor controllers','Traction and steering','HALF kinematics · power model','CAN · dictionary to be confirmed'],
  upper:['UpperHALF cones','Identity, state and power','half.sim/1 emulator','Low voltage and data to be defined'],
  laser:['Virtual LiDAR','Distance to walls','Room simulator','Local ROS 2 interface'],
  wired:['Wired control','Local override','Simulated Twist input','USB or Ethernet to MCU'],
  radio:['Radio control','Manual override','Simulated Twist input','2.4 GHz to MCU'],
  cutoff:['Physical stop','Independent circuit','Outside software','Wiring outside simulation'],
  camera:['Cameras and IMU','Perception and tracking','Drivers to be selected','Sensor bus to be defined'],
  fleet:['Fleet gateway','Supervision and missions','MQTT gateway under study','Wi-Fi or 4G · optional LoRa']
}
export function localise({equipment,devices,...other}){
  if(!fr){
    for(const item of Object.values(equipment)){
      if(Object.hasOwn(equipmentEN,item.id))item.title=equipmentEN[item.id]
    }
    for(const item of devices){
      if(Object.hasOwn(systemsEN,item.id))
        [item.name,item.role,item.software,item.transport]=systemsEN[item.id]
    }
  }
  return {equipment,devices,...other}
}
