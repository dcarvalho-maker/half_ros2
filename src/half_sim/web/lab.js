// The ROS simulator is the sole source of module state and energy accounting.
const $ = id => document.getElementById(id)
const text = (id, value) => {
  const item=$(id)
  if (item.textContent!==String(value)) item.textContent=value
}
const fmt = (n, d=0) => Number(n).toFixed(d).replace('.',',')
const labels = {
  empty:'À quai',lowering:'Descente',seating:'Alignement',locking:'Verrouillage',
  identifying:'Identification',lifting:'Prise en charge',ready:'Prêt',running:'En service',
  returning:'Retour sur appuis',isolating:'Hors tension',unlocking:'Déverrouillage',
  separating:'Séparation',fault:'Interrompu',unsupported:'Aperçu',
  idle:'Au repos',moving:'En mouvement',aligning:'Braquage',curvature_limited:'Courbe limitée',
  blocked:'Obstacle',transfer:'Transfert',working:'Équipement',infeasible:'Hors limites',
  waiting:'Connexion…',halted:'Arrêt imposé'
}
const actions = {cool:'Activer le froid',inventory:'Faire l’inventaire',unload:'Vider la benne',
  deliver:'Ouvrir un casier',survey:'Lancer le relevé',extend:'Alimenter HALF',share:'Transférer',carry:'Transport passif'}
const errors = {
  invalid:'Paramètres à vérifier.', mixed_packs:'Échange refusé. Choisir la même capacité.',
  last_pack:'Il faut au moins deux cartouches pour en échanger une en service.',
  stand_first:'Choisissez Debout dans Piloter avant de reprendre.', stop_first:'Arrêter le mouvement avant cette opération.', busy:'Transfert en cours.',
  not_ready:'Attendre que le module soit prêt.',undock_first:'Déposer le module avant de changer de lot.',
  align:'Recentrer la mule à la station.',port_overload:'Puissance demandée hors budget.',
  heartbeat:'Le module ne répond plus. Alimentation coupée.', identity:'Identité du module incompatible.',
  interrupted:'Transfert interrompu. Contrôler les appuis avant de reprendre.',
  reserve:'Réserve atteinte. Échanger une cartouche puis réarmer.',
  temperature:'Limite thermique simulée. Laisser refroidir puis réarmer.',
  peak:'Puissance de pointe dépassée. Réduire la charge ou la pente.',
  peak_time:'Durée d’essai en pointe dépassée.',reference_time:'Durée de référence atteinte.',
  waiting:'En attente d’un retour valide.',halted:'Arrêt imposé par ROS 2.',
  recover_first:'Réarmer après le défaut.',peer_full:'La batterie destinataire est pleine.',
  aux_empty:'La batterie auxiliaire est vide.',invalid_feedback:'Réponse du module invalide.',
  occupied:'Un module est déjà présent.',unknown_module:'Équipement inconnu.',
  low_charge:'Charge insuffisante pour la mission froid.', manual:'Reprise manuelle.',
  timeout:'Délai de la mission dépassé.',blocked:'Déplacement bloqué.',
  passive:'Le plateau est passif.',unsupported:'Essai réservé à la mule V20.'
}
const feet=['ag','ad','bg','bd']
const sourceName={idle:'Au repos',halt:'Arrêt',wired:'Filaire',radio:'Radio',mission:'Mission',local:'Commande locale'}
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
    return ({unload:'Benne vidée',deliver:'Casier refermé',inventory:'12 outils recensés',share:'Transfert terminé',extend:'Réserve épuisée'})[u.capability] || 'Terminé'
  }
  if(u.capability==='extend')return fmt(p.aux_wh,2)+' Wh disponibles'
  if(u.capability==='share')return fmt(p.peer_wh,3)+' Wh reçus'
  if(r.cold_c!=null)return fmt(r.cold_c,1)+' °C · cible 4 °C'
  if(r.tilt_deg!=null)return 'Inclinaison '+fmt(r.tilt_deg)+'°'
  if(r.door_open!=null)return r.door_open?'Casier ouvert':'Casier fermé'
  if(r.tools!=null)return r.tools+' / 12 outils'
  if(r.samples!=null)return r.samples+' relevés · '+fmt(r.range_m,2)+' m'
  if(u.phase==='running'&&Object.keys(r).length)return Object.entries(r).map(([k,v])=>k+' '+v).join(' · ')
  if(u.phase==='running')return 'En attente du retour…'
  if(u.phase==='ready')return 'Commande disponible'
  return u.phase==='fault'?'Service suspendu':'En attente de connexion'
}

export function laboratory({current,equipment,devices,input,release,inspect}){
  let state, selected='computer', page='pilot', lastResult=0, noticeUntil=0, setup=false
  const send=(op, options={})=>{
    release()
    return input('lab',{op,...options}).then(r=>{
      if(!r.ok)notify('Commande refusée par la console.')
    }).catch(()=>notify('Communication interrompue.'))
  }
  const notify=msg=>{
    $('notice').hidden=!msg
    text('notice',msg)
    noticeUntil=performance.now()+5000
  }
  for(const item of Object.values(equipment)){
    $('module').add(new Option(item.task==='carry'?'Plateau passif':item.title,item.id))
  }
  $('module').value='cold'
  for(let n=1;n<=8;n++)$('quantity').add(new Option(n,n))
  const footViews=feet.map(k=>{
    const foot=create('div',$('feet'))
    create('span',foot,k.toUpperCase())
    create('small',foot,'Libre')
    return foot
  })
  const faults={heartbeat:'Perte de données',identity:'Mauvaise identité',overload:'Surcharge'}
  for(const k of feet){
    faults['contact_'+k]='Contact '+k.toUpperCase()
    faults['lock_'+k]='Verrou '+k.toUpperCase()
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
  const detail=['Logiciel','Liaison envisagée','Interface ROS 2'].map(label=>{
    create('dt',$('detailList'),label)
    return create('dd',$('detailList'))
  })
  const flowRows=[
    ['traction_w','Traction','#78e3c9'],['steering_w','Direction','#a5d6ef'],
    ['lifting_w','Levage','#ccb5f2'],['base_w','Électronique','#b6c8c8'],
    ['upper_w','UpperHALF','#f6bf68'],['assist_w','Apport externe','#8bdaa0']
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
    const passive=item.task==='carry'
    text('moduleInfo',passive?'Plateau sans échange de données ni alimentation.':
      item.id+' · '+(item.mass!=null?fmt(item.mass)+' kg · ':'')+fmt(item.watts)+' W en activité')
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
    text('tourPhase',({idle:'',pickup:'Prise',cooling:'Refroidissement',outbound:'Aller',pause:'Arrêt',inbound:'Retour',dropoff:'Dépose',done:'Terminée',cancelled:'Interrompue'})[trip.phase])
    text('tourInfo',trip.phase==='idle'?'Accoupler, refroidir, parcourir 1 m et revenir déposer le caisson.':
      'Côté '+trip.end.toUpperCase()+' · '+fmt(trip.distance_m,2)+' m · '+fmt(trip.spent_wh,3)+' Wh dont '+fmt(trip.upper_wh,3)+' Wh pour le caisson.')
    $('upperFault').querySelectorAll('option').forEach(el=>{
      el.disabled=passive&&['identity','overload','heartbeat'].includes(el.value)
    })
    if(passive&&$('upperFault').selectedOptions[0]?.disabled)$('upperFault').value='contact_ag'
    text('instructions',fault?'Reprise manuelle requise.':cycle?'Mission simulée en cours. Stop interrompt le cycle.':!u.aligned?'Dépose à la station uniquement. Revenir au point de départ.':
      empty?'À l’arrêt, accoupler le module pour vérifier ses quatre appuis.':
      running?'Interrompre le scénario avant de déposer le module.':
      ready?'Les quatre appuis sont verrouillés. '+(passive?'Transport possible.':'Le module a répondu.'):
      'Transfert en cours. Les déplacements sont suspendus.')
    text('locks',u.locks.filter((locked,i)=>locked&&u.contacts[i]).length+' / 4 valides')
    footViews.forEach((f,i)=>{
      const bad=u.fault.endsWith('_'+feet[i])
      const state=bad?'fault':u.locks[i]?'ok':u.contacts[i]?'seated':'free'
      f.className=state
      f.lastChild.textContent=({fault:'Défaut',ok:'Verrouillé',seated:'Contact',free:'Libre'})[state]
    })
    text('data',u.data?'Reçu · '+Math.round(1000*u.feedback_age_s)+' ms':'Hors ligne')
    text('supply',u.powered?fmt(u.draw_w)+' W':'Coupée')
    text('start',actions[item.task]||'Démarrer')
    text('jobStatus',running?'En cours':ready&&u.result==='done'?'Terminé':ready&&u.result==='cancelled'?'Arrêté':'')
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
    text('work',fmt(p.spent_wh,3)+' Wh tirés · '+fmt(p.upper_wh,3)+' Wh pour le module. '+
      (p.range_km==null?'':'À cette allure constante, estimation de '+fmt(p.range_km)+' km.'))
    text('gear',p.motors.length+' × MIC · réduction '+fmt(p.reduction)+'∶1')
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
    text('rated',fmt(p.reference_w)+' W de référence · '+fmt(p.peak_w)+' W en pointe par moteur. '+
      fmt(p.mass_kg)+' kg simulés · montée '+fmt(p.grade_pct,1)+' %.')
    text('bankHelp',fmt(p.virtual_bus_v,1)+' V fictifs · '+fmt(p.current_a,2)+' A. '+p.swaps+' échange(s). '+
      (u.id?'Déposer le module pour changer de lot.':'Lot homogène, 1 à 8 cartouches.'))
    $('bank').disabled=!!u.id&&u.phase!=='fault'
    $('swap').disabled=p.count<2
  }

  function systems({io,upper:u}){
    text('source',sourceName[io.source])
    for(const d of devices){
      const lost=io.stale.includes(d.id)||io.link_fault==='link_'+d.id
      const info={hardware:'Hors ROS',planned:'À définir',input:'Entrée ROS',simulation:'Simulé',
        equipment:u.fault?'Défaut':u.data?'Données actives':u.mounted?'Passif':'En attente',
        heartbeat:io.stale.includes(d.id)?'Perte':lost?'À réarmer':io.muted===d.id?'Coupure…':'Actif'}
      const indicator=$('indicator-'+d.id)
      indicator.textContent=info[d.mode]
      indicator.classList.toggle('danger',lost||!!(d.id==='upper'&&u.fault))
      indicator.parentElement.setAttribute('aria-pressed',String(d.id===selected))
      if(d.id===selected){
        text('deviceName',d.name)
        text('deviceRole',d.role)
        const values=[d.software,d.transport,d.topic||'Aucune liaison ouverte']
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
    text('state',s.cue?.body?.held?'Arrêt maintenu':labels[s.status]||s.status||'')
    if(!$('lift').matches(':active')&&document.activeElement!==$('lift'))$('lift').value=Math.round((s.joints?.deck_lift||0)*1000)
    const newIncident=!!fault&&$('incident').hidden
    $('incident').hidden=!fault
    if(fault){
      const link=devices.find(d=>'link_'+d.id===fault)
      text('cause',link?'Liaison interrompue · '+link.name+'. '+(io.stale.length?'En attente.':'Retour reçu. Réarmer pour reprendre.'):
        errors[fault]||(faults[fault]?'Défaut · '+faults[fault]:fault))
      $('swapNow').hidden=fault!=='reserve'
      text('swapNow',p.count===1?'Nouveau lot':'Échanger à 100 %')
      $('recover').disabled=!!io.stale.length||(fault==='reserve'&&p.soc<=p.reserve_soc+1e-8)
      if(newIncident)$('incident').scrollIntoView({block:'nearest'})
    }
    if(result&&lastResult!==result.seq){
      lastResult=result.seq
      notify(result.error?(errors[result.error]||'Commande refusée.'):
        ({conditions:'Charge et pente appliquées.',bank:'Lot configuré.',swap:'Cartouche remplacée.'})[result.op]||'')
    }
    if(performance.now()>noticeUntil)$('notice').hidden=true
    text('briefWh',fmt(p.soc*100,1)+' %')
    text('briefW',fmt(p.pack_w)+' W')
    text('briefTask',fault?'Défaut':p.low?'Charge basse':s.cue?.body?.held?'Arrêt maintenu':u.cycle?.active?'Mission froid':u.id?labels[u.phase]:sourceName[io.source])
    $('liveBar').classList.toggle('alert',!!fault||p.low)
    const name=u.id==='cargo'?'Plateau passif':equipment[u.id]?.title||''
    text('spec',$('spec').dataset.base.replace('base nue',u.mounted?'module fixé':'base nue'))
    text('trayTitle',[name?name+' · '+labels[u.phase]:'',$('cones').getAttribute('aria-pressed')==='true'?'Vue éclatée':''].filter(Boolean).join(' · '))
    if(page==='upper')upper(s)
    if(page==='energy')energy(p,u)
    if(page==='system')systems(s)
  }
  return {update,select}
}
