import {fr,t} from './locale.js'
import {liveReading} from './gravity.js'
// The ROS simulator is the sole source of module state and energy accounting.
const $ = id => document.getElementById(id)
const text = (id, value) => {
  const item=$(id)
  if (item.textContent!==String(value)) item.textContent=value
}
const fmt = (n, d=0) => Number(n).toFixed(d).replace('.',fr?',':'.')
const labels = {
  empty:t('À quai','At bay'),lowering:t('Descente','Lowering'),seating:t('Alignement','Seating'),locking:t('Verrouillage','Locking'),
  identifying:'Identification',lifting:t('Prise en charge','Lifting'),ready:t('Prêt','Ready'),running:t('En service','Running'),
  returning:t('Retour sur appuis','Returning'),isolating:t('Hors tension','Isolated'),unlocking:t('Déverrouillage','Unlocking'),
  separating:t('Séparation','Detaching'),fault:t('Interrompu','Interrupted'),unsupported:t('Aperçu','Preview'),
  idle:t('Au repos','Idle'),moving:t('En mouvement','Moving'),aligning:t('Braquage','Steering'),curvature_limited:t('Courbe limitée','Curve limited'),
  blocked:'Obstacle',transfer:t('Transfert','Transfer'),working:t('Équipement','Equipment'),infeasible:t('Hors limites','Out of range'),
  waiting:t('Connexion…','Connecting…'),halted:t('Arrêt imposé','Hold')
}
const actions = {cool:t('Activer le froid','Start cooling'),inventory:t('Faire l’inventaire','Count tools'),unload:t('Vider la benne','Tip the load'),
  deliver:t('Ouvrir un casier','Open locker'),survey:t('Lancer le relevé','Start sampling'),extend:t('Alimenter HALF','Supply HALF'),share:t('Transférer','Transfer energy'),carry:t('Transport passif','Carry only')}
const errors = {
  invalid:t('Paramètres à vérifier.','Check the parameters.'), mixed_packs:t('Échange refusé. Choisir la même capacité.','Swap refused. Use matching capacities.'),
  last_pack:t('Il faut au moins deux cartouches pour en échanger une en service.','At least two packs are required for a hot swap.'),
  stand_first:t('Choisissez Debout dans Piloter avant de reprendre.','Choose Stand up under Drive before resuming.'), stop_first:t('Arrêter le mouvement avant cette opération.','Stop moving before this operation.'), busy:t('Transfert en cours.','Transfer in progress.'),
  not_ready:t('Attendre que le module soit prêt.','Wait until the module is ready.'),undock_first:t('Déposer le module avant de changer de lot.','Detach the module before changing banks.'),
  align:t('Recentrer la mule à la station.','Reset the mule at the bay.'),port_overload:t('Puissance demandée hors budget.','Power request exceeds budget.'),
  heartbeat:t('Le module ne répond plus. Alimentation coupée.','Module no longer responding. Power isolated.'), identity:t('Identité du module incompatible.','Module identity mismatch.'),
  interrupted:t('Transfert interrompu. Contrôler les appuis avant de reprendre.','Transfer interrupted. Check seats before resuming.'),
  reserve:t('Réserve atteinte. Échanger une cartouche puis réarmer.','Reserve reached. Swap one pack and reset.'),
  temperature:t('Limite thermique simulée. Laisser refroidir puis réarmer.','Simulated thermal limit. Let it cool and reset.'),
  peak:t('Puissance de pointe dépassée. Réduire la charge ou la pente.','Peak power exceeded. Reduce load or grade.'),
  peak_time:t('Durée d’essai en pointe dépassée.','Peak duration exceeded.'),reference_time:t('Durée de référence atteinte.','Reference duration reached.'),
  waiting:t('En attente d’un retour valide.','Waiting for valid feedback.'),halted:t('Arrêt imposé par ROS 2.','Hold requested by ROS 2.'),
  recover_first:t('Réarmer après le défaut.','Reset the fault first.'),peer_full:t('La batterie destinataire est pleine.','Receiving battery full.'),
  aux_empty:t('La batterie auxiliaire est vide.','Auxiliary battery empty.'),invalid_feedback:t('Réponse du module invalide.','Invalid module feedback.'),
  occupied:t('Un module est déjà présent.','Module already present.'),unknown_module:t('Équipement inconnu.','Unknown device.'),
  low_charge:t('Charge insuffisante pour la mission froid.','Charge too low for a cold run.'), manual:t('Reprise manuelle.','Manual takeover.'),
  timeout:t('Délai de la mission dépassé.','Mission timed out.'),blocked:t('Déplacement bloqué.','Motion blocked.'),
  passive:t('Le plateau est passif.','Passive tray.'),unsupported:t('Essai réservé à la mule V20.','Available on V20 only.')
}
const feet=['ag','ad','bg','bd']
const sourceName={idle:t('Au repos','Idle'),halt:t('Arrêt','Stop'),wired:t('Filaire','Wired'),radio:'Radio',mission:'Mission',local:t('Commande locale','Local control')}
const fixed=(id,value)=>{const a=$(id);if(!a.matches(':focus')) a.value=value}
function create(tag, owner, label){
  const el=document.createElement(tag)
  if(label!==undefined) el.textContent=label
  owner.append(el)
  return el
}
function reading(u,p){
  const r=u.reading
  if(u.result==='done'&&u.phase==='ready'){
    return ({unload:t('Benne vidée','Load tipped'),deliver:t('Casier refermé','Locker closed'),inventory:t('12 outils recensés','12 tools counted'),share:t('Transfert terminé','Transfer complete'),extend:t('Réserve épuisée','Reserve depleted')})[u.capability] || t('Terminé','Done')
  }
  if(u.capability==='extend')return fmt(p.aux_wh,2)+t(' Wh disponibles',' Wh available')
  if(u.capability==='share')return fmt(p.peer_wh,3)+t(' Wh reçus',' Wh received')
  if(r.cold_c!=null)return fmt(r.cold_c,1)+t(' °C · cible 4 °C',' °C · target 4 °C')
  if(r.tilt_deg!=null)return t('Inclinaison ','Tilt ')+fmt(r.tilt_deg)+'°'
  if(r.door_open!=null)return r.door_open?t('Casier ouvert','Locker open'):t('Casier fermé','Locker closed')
  if(r.tools!=null)return r.tools+t(' / 12 outils',' / 12 tools')
  if(r.samples!=null)return r.samples+t(' relevés · ',' samples · ')+fmt(r.range_m,2)+' m'
  if(u.phase==='running'&&Object.keys(r).length)return Object.entries(r).map(([k,v])=>k+' '+v).join(' · ')
  if(u.phase==='running')return t('En attente du retour…','Waiting for feedback…')
  if(u.phase==='ready')return t('Commande disponible','Ready for commands')
  return u.phase==='fault'?t('Service suspendu','Service interrupted'):t('En attente de connexion','Waiting for connection')
}

export function laboratory({current,equipment,devices,input,release,inspect}){
  let state, selected='computer', page='pilot', lastResult=0, noticeUntil=0, setup=false
  const send=(op, options={})=>{
    release()
    return input('lab',{op,...options}).then(r=>{
      if(!r.ok)notify(t('Commande refusée par la console.','Console refused command.'))
    }).catch(()=>notify(t('Communication interrompue.','Communication interrupted.')))
  }
  const notify=msg=>{
    $('notice').hidden=!msg
    text('notice',msg)
    noticeUntil=performance.now()+5000
  }
  for(const item of Object.values(equipment)){
    $('module').add(new Option(item.task==='carry'?t('Plateau passif','Passive tray'):item.title,item.id))
  }
  $('module').value='cold'
  for(let n=1;n<=8;n++)$('quantity').add(new Option(n,n))
  const footViews=feet.map(k=>{
    const foot=create('div',$('feet'))
    create('span',foot,k.toUpperCase())
    create('small',foot,t('Libre','Free'))
    return foot
  })
  const faults={heartbeat:t('Perte de données','Data loss'),identity:t('Mauvaise identité','Wrong identity'),overload:t('Surcharge','Overload')}
  for(const k of feet){
    faults['contact_'+k]='Contact '+k.toUpperCase()
    faults['lock_'+k]=t('Verrou ','Lock ')+k.toUpperCase()
  }
  for(const [k,v] of Object.entries(faults))$('upperFault').add(new Option(v,k))
  for(const device of devices){
    const button=create('button',$(device.mode==='heartbeat'||device.id==='upper'?'links':'optional'),device.name)
    button.dataset.device=device.id
    const indicator=create('span',button)
    indicator.id='indicator-'+device.id
    button.onclick=()=>{
      selected=device.id
      if(state)systems(state)
      if(button.parentElement.id==='optional')$('device').scrollIntoView({block:'nearest'})
    }
  }
  const detail=[t('Logiciel','Software'),t('Liaison envisagée','Proposed link'),t('Interface ROS 2','ROS 2 interface')].map(label=>{
    create('dt',$('detailList'),label)
    return create('dd',$('detailList'))
  })
  const flowRows=[
    ['traction_w','Traction','#78e3c9'],['steering_w',t('Direction','Steering'),'#a5d6ef'],
    ['lifting_w',t('Levage','Lift'),'#ccb5f2'],['base_w',t('Électronique','Electronics'),'#b6c8c8'],
    ['upper_w','UpperHALF','#f6bf68'],['assist_w',t('Apport externe','External supply'),'#8bdaa0']
  ].map(([key,title,color])=>{
    const row=create('div',$('flows'),title)
    const bar=create('i',row)
    bar.style.setProperty('--accent',color)
    const value=create('span',row)
    return {key,row,bar,value}
  })
  function select(next){
    release()
    page=next
    for(const button of document.querySelectorAll('button[data-page]')){
      const on=button.dataset.page===page
      button.setAttribute('aria-pressed',String(on))
      $(button.dataset.page).hidden=!on
    }
    $('shortcuts').hidden=page==='pilot'
    if(page!=='upper'&&$('cones').getAttribute('aria-pressed')==='true')inspect(false)
    if(state)update(state)
  }
  for(const b of document.querySelectorAll('button[data-page]'))b.onclick=()=>select(b.dataset.page)
  $('module').onchange=()=>{if(state)update(state)}
  $('cones').onclick=()=>inspect($('cones').getAttribute('aria-pressed')!=='true')
  $('dock').onclick=()=>send('dock',{id:$('module').value})
  $('undock').onclick=()=>send('undock')
  $('home').onclick=()=>{release();input('reset')}
  $('start').onclick=()=>send('start')
  $('tripA').onclick=()=>send('cycle',{end:'a'})
  $('tripB').onclick=()=>send('cycle',{end:'b'})
  $('end').onclick=()=>send('stop')
  $('recover').onclick=()=>send('recover')
  $('swapNow').onclick=()=>state.power.count>1?
    send('swap',{wh:state.power.family_wh,soc:1}):
    send('bank',{wh:state.power.family_wh,soc:1,count:1})
  $('injectUpper').onclick=()=>send('fault',{kind:$('upperFault').value})
  $('outage').onclick=()=>send('fault',{kind:'link_'+selected})
  $('low').onclick=()=>send('fault',{kind:'reserve'})
  $('heat').onclick=()=>send('fault',{kind:'temperature'})
  for(const b of [$('abort'),$('stop')])b.onclick=()=>{release();input('drive',0,0,0);send('stop')}
  const valid=ids=>ids.every(id=>$(id).value!==''&&$(id).reportValidity())
  $('conditions').onclick=()=>valid(['grade','payload'])&&send('conditions',{payload_kg:+$('payload').value,grade_pct:+$('grade').value})
  for(const op of ['bank','swap']) $(op).onclick=()=>valid(['percent'])&&send(op,{
    ...(op==='bank'?{count:+$('quantity').value}:{}),wh:+$('family').value,soc:+$('percent').value/100
  })

  function upper({upper:u,io,power:p}){
    const live=current==='v20'
    $('bay').hidden=!live
    $('otherProfile').hidden=live
    text('phase',labels[u.phase])
    if(!live)return
    if(u.id)$('module').value=u.id
    const item=equipment[$('module').value]
    text('cgReadout',liveReading(u,fr)+t(' · Hypothèse à plat',' · Level-ground estimate'))
    const passive=item.task==='carry'
    text('moduleInfo',passive?t('Plateau sans échange de données ni alimentation.','Passive tray without data or power.'):
      item.id+' · '+(item.mass!=null?fmt(item.mass)+' kg · ':'')+fmt(item.watts)+t(' W en activité',' W active'))
    const empty=u.phase==='empty', ready=u.phase==='ready', running=u.phase==='running'
    const trip=u.cycle||{phase:'idle'}, cycle=!!trip.active
    const fault=u.fault||p.fault||io.link_fault
    const busy=!ready&&!running&&!empty
    $('module').disabled=!empty||cycle
    $('dock').disabled=!empty||!u.aligned||!!fault
    $('undock').disabled=!ready||!u.aligned||!!fault||cycle
    $('start').disabled=!u.startable||cycle
    $('end').disabled=!(running||busy&&!fault||cycle)
    $('home').hidden=u.aligned||u.blocked||cycle
    $('injectUpper').disabled=empty||!!fault
    $('scenario').hidden=passive||empty
    $('manualTask').hidden=cycle
    $('tour').hidden=item.id!=='cold'||(!empty&&!cycle)
    $('tourActions').hidden=cycle
    $('tripA').disabled=$('tripB').disabled=!empty||!u.aligned||!!fault||p.low
    text('tourPhase',({idle:'',pickup:t('Prise','Pickup'),cooling:t('Refroidissement','Cooling'),outbound:t('Aller','Outbound'),pause:t('Arrêt','Stop'),inbound:t('Retour','Return'),dropoff:t('Dépose','Drop-off'),done:t('Terminée','Complete'),cancelled:t('Interrompue','Interrupted')})[trip.phase])
    text('tourInfo',trip.phase==='idle'?t('Accoupler, refroidir, parcourir 1 m et revenir déposer le caisson.','Pick up, cool, drive one metre and return to drop off the box.'):
      t('Côté ','End ')+trip.end.toUpperCase()+' · '+fmt(trip.distance_m,2)+' m · '+fmt(trip.spent_wh,3)+t(' Wh dont ',' Wh including ')+fmt(trip.upper_wh,3)+t(' Wh pour le caisson.',' Wh for cooling.'))
    $('upperFault').querySelectorAll('option').forEach(el=>{
      el.disabled=passive&&['identity','overload','heartbeat'].includes(el.value)
    })
    if(passive&&$('upperFault').selectedOptions[0]?.disabled)$('upperFault').value='contact_ag'
    text('instructions',fault?t('Reprise manuelle requise.','Manual recovery required.'):cycle?t('Mission simulée en cours. Stop interrompt le cycle.','Simulation running. Stop interrupts the cycle.'):!u.aligned?t('Dépose à la station uniquement. Revenir au point de départ.','Return to the bay before detaching.'):
      empty?t('À l’arrêt, accoupler le module pour vérifier ses quatre appuis.','Connect the stationary module to check all four seats.'):
      running?t('Interrompre le scénario avant de déposer le module.','Interrupt the task before detaching the module.'):
      ready?t('Les quatre appuis sont verrouillés. ','All four seats are locked. ')+(passive?t('Transport possible.','Ready to carry.'):t('Le module a répondu.','Module responded.')):
      t('Transfert en cours. Les déplacements sont suspendus.','Transfer in progress. Motion suspended.'))
    text('locks',u.locks.filter((locked,i)=>locked&&u.contacts[i]).length+' / 4 valides')
    footViews.forEach((f,i)=>{
      const bad=u.fault.endsWith('_'+feet[i])
      const state=bad?'fault':u.locks[i]?'ok':u.contacts[i]?'seated':'free'
      f.className=state
      f.lastChild.textContent=({fault:t('Défaut','Fault'),ok:t('Verrouillé','Locked'),seated:'Contact',free:t('Libre','Free')})[state]
    })
    text('data',u.data?t('Reçu · ','Received · ')+Math.round(1000*u.feedback_age_s)+' ms':t('Hors ligne','Offline'))
    text('supply',u.powered?fmt(u.draw_w)+' W':t('Coupée','Isolated'))
    text('start',actions[item.task]||t('Démarrer','Start'))
    text('jobStatus',running?t('En cours','Running'):ready&&u.result==='done'?t('Terminé','Done'):ready&&u.result==='cancelled'?t('Arrêté','Stopped'):'')
    text('reading',reading(u,p))
  }

  function energy(p,u){
    text('soc',fmt(p.soc*100,1)+' %')
    if($('cells').childElementCount!==p.count){
      $('cells').replaceChildren()
      for(let i=0;i<p.count;i++)create('i',$('cells'))
    }
    $('cells').classList.toggle('low',p.low)
    $('cells').style.setProperty('--soc',fmt(100*p.soc)+'%')
    text('capacity',fmt(p.remaining_wh,1)+' / '+fmt(p.capacity_wh)+' Wh')
    text('battery',p.count+' × '+fmt(p.family_wh/1000,1)+' kWh')
    for(const {key,row,bar,value} of flowRows){
      row.hidden=key==='assist_w'&&!p[key]
      bar.style.setProperty('--value',(100*p[key]/Math.max(p.requested_w,1))+'%')
      value.textContent=(key==='assist_w'?'−':'')+fmt(p[key])+' W'
    }
    text('draw',fmt(p.pack_w)+' W')
    text('work',fmt(p.spent_wh,3)+t(' Wh tirés · ',' Wh drawn · ')+fmt(p.upper_wh,3)+t(' Wh pour le module. ',' Wh for the module. ')+
      (p.range_km==null?'':t('À cette allure constante, estimation de ','Estimated range at this speed is ')+fmt(p.range_km)+' km.'))
    text('gear',p.motors.length+t(' × MIC · réduction ',' × MIC · reduction ')+fmt(p.reduction)+'∶1')
    if($('motors').childElementCount!==p.motors.length){
      $('motors').replaceChildren()
      for(const m of p.motors){
        const row=create('tr',$('motors'))
        for(let i=0;i<5;i++)create('td',row)
      }
    }
    p.motors.forEach((m,i)=>{
      const cells=$('motors').children[i].children
      const values=[m.wheel.toUpperCase(),fmt(m.rpm),fmt(m.shaft_nm,2),fmt(m.shaft_w),fmt(m.temperature_c,1)]
      values.forEach((v,j)=>cells[j].textContent=v)
    })
    text('rated',fmt(p.reference_w)+t(' W de référence · ',' W reference · ')+fmt(p.peak_w)+t(' W en pointe par moteur. ',' W peak per motor. ')+
      fmt(p.mass_kg)+t(' kg simulés · montée ',' kg simulated · uphill ')+fmt(p.grade_pct,1)+' %.')
    text('bankHelp',fmt(p.virtual_bus_v,1)+t(' V fictifs · ',' V simulated · ')+fmt(p.current_a,2)+' A. '+p.swaps+t(' échange(s). ',' swaps. ')+
      (u.id?t('Déposer le module pour changer de lot.','Detach before changing banks.'):t('Lot homogène, 1 à 8 cartouches.','One to eight matched packs.')))
    $('bank').disabled=!!u.id&&u.phase!=='fault'
    $('swap').disabled=p.count<2
  }

  function systems({io,upper:u}){
    text('source',sourceName[io.source])
    for(const d of devices){
      const lost=io.stale.includes(d.id)||io.link_fault==='link_'+d.id
      const info={hardware:t('Hors ROS','Outside ROS'),planned:t('À définir','Planned'),input:t('Entrée ROS','ROS input'),simulation:t('Simulé','Simulated'),
        equipment:u.fault?t('Défaut','Fault'):u.data?t('Données actives','Data active'):u.mounted?t('Passif','Passive'):t('En attente','Waiting'),
        heartbeat:io.stale.includes(d.id)?t('Perte','Lost'):lost?t('À réarmer','Reset needed'):io.muted===d.id?t('Coupure…','Link down…'):t('Actif','Active')}
      const indicator=$('indicator-'+d.id)
      indicator.textContent=info[d.mode]
      indicator.classList.toggle('danger',lost||!!(d.id==='upper'&&u.fault))
      indicator.parentElement.setAttribute('aria-pressed',String(d.id===selected))
      if(d.id===selected){
        text('deviceName',d.name)
        text('deviceRole',d.role)
        const values=[d.software,d.transport,d.topic||t('Aucune liaison ouverte','No active link')]
        detail.forEach((dd,i)=>dd.textContent=values[i])
        $('outage').hidden=d.mode!=='heartbeat'
        $('outage').disabled=!!(io.muted||io.link_fault||u.fault)
      }
    }
  }

  function update(s){
    state=s
    const {upper:u,power:p,io,result}=s
    if(!u||!p||!io)return
    if(!setup){
      lastResult=result?.seq||0
      fixed('quantity',p.count);fixed('family',p.family_wh);fixed('percent',Math.round(p.soc*100))
      fixed('payload',p.payload_kg);fixed('grade',p.grade_pct)
      setup=true
    }
    const fault=io.link_fault||p.fault||u.fault
    const disable=!!(fault||u.blocked||s.cue?.body?.held||!io.started||s.status==='halted')
    for(const b of document.querySelectorAll('[data-cmd]'))b.disabled=disable||b.dataset.available==='false'
    $('lift').disabled=disable||!!u.cycle?.active||$('lift').min===$('lift').max
    $('reset').disabled=disable||!!u.cycle?.active
    if(disable)release()
    text('state',s.cue?.body?.held?t('Arrêt maintenu','Held'):labels[s.status]||s.status||'')
    if(!$('lift').matches(':active')&&document.activeElement!==$('lift'))$('lift').value=Math.round((s.joints?.deck_lift||0)*1000)
    const newIncident=!!fault&&$('incident').hidden
    $('incident').hidden=!fault
    if(fault){
      const link=devices.find(d=>'link_'+d.id===fault)
      text('cause',link?t('Liaison interrompue · ','Link interrupted · ')+link.name+'. '+(io.stale.length?t('En attente.','Waiting.'):t('Retour reçu. Réarmer pour reprendre.','Feedback received. Reset to resume.')):
        errors[fault]||(faults[fault]?t('Défaut · ','Fault · ')+faults[fault]:fault))
      $('swapNow').hidden=fault!=='reserve'
      text('swapNow',p.count===1?t('Nouveau lot','New bank'):t('Échanger à 100 %','Swap at 100%'))
      $('recover').disabled=!!io.stale.length||(fault==='reserve'&&p.soc<=p.reserve_soc+1e-8)
      if(newIncident)$('incident').scrollIntoView({block:'nearest'})
    }
    if(result&&lastResult!==result.seq){
      lastResult=result.seq
      notify(result.error?(errors[result.error]||t('Commande refusée.','Command refused.')):
        ({conditions:t('Charge et pente appliquées.','Load and slope applied.'),bank:t('Lot configuré.','Bank configured.'),swap:t('Cartouche remplacée.','Pack replaced.')})[result.op]||'')
    }
    if(performance.now()>noticeUntil)$('notice').hidden=true
    text('briefWh',fmt(p.soc*100,1)+' %')
    text('briefW',fmt(p.pack_w)+' W')
    text('briefTask',fault?t('Défaut','Fault'):p.low?t('Charge basse','Low charge'):s.cue?.body?.held?t('Arrêt maintenu','Held'):u.cycle?.active?t('Mission froid','Cold run'):u.id?labels[u.phase]:sourceName[io.source])
    $('liveBar').classList.toggle('alert',!!fault||p.low)
    const name=u.id==='cargo'?t('Plateau passif','Passive tray'):equipment[u.id]?.title||''
    text('spec',$('spec').dataset.base.replace(t('base nue','bare base'),u.mounted?t('module fixé','module mounted'):t('base nue','bare base')))
    text('trayTitle',[name?name+' · '+labels[u.phase]:'',$('cones').getAttribute('aria-pressed')==='true'?t('Vue éclatée','Exploded view'):''].filter(Boolean).join(' · '))
    if(page==='upper')upper(s)
    if(page==='energy')energy(p,u)
    if(page==='system')systems(s)
  }
  return {update,select}
}
