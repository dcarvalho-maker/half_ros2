import {plot} from './plots.js'
import {wallFields,wallLabels,wallPanel} from './wall.js'
import {balanceFields,balanceLabels,balancePanel,balancePresets} from './balance.js'
import {balancePlot} from './balance-plot.js'

const labels={
  ...wallLabels,
  ...balanceLabels,
  A:['A','A'],B:['B','B'],up:['Montée','Uphill'],down:['Descente','Downhill'],
  power:['Perte de traction','Traction power loss'],radio:['Perte radio','Radio loss'],
  laser:['Laser interrompu','Lost laser'],none:['Aucun','None'],frozen:['Calcul figé','Frozen state'],
  obstacle:['Objet trop proche','Close object'],wall:['Parois pleines','Solid walls'],rack:['Rayonnage','Racks'],
  left:['Gauche','Left'],right:['Droite','Right'],v20b2:['Base nue','Bare base'],v20b4:['Capteurs','Sensors'],
  approach_failed:['Élan perdu','Approach stalled'],depleted:['Batterie vide','Pack empty'],
  returned:['Redémarrage','Restarted'],held:['Position tenue','Position held'],
  no_stop:['Arrêt non atteint','Did not stop'],drift:['Dérive','Drift'],
  restart_failed:['Reprise impossible','Restart failed'],arrived:['Cible atteinte','Target reached'],
  too_close:['Objet trop proche','Object too close'],stale_scan:['Laser en retard','Stale laser'],
  approach:['Approche','Approach'],delay:['Réaction','Delay'],brake:['Freinage','Braking'],
  hold:['Maintien','Hold'],restart:['Reprise','Restart'],load:['Charge','Load'],deck:['Plateau','Deck'],
  body:['Châssis','Chassis'],sensor:['Capteur','Sensor'],support:['Support','Mount'],
  beam:['Traverse','Beam'],post:['Montant','Upright'],tire:['Pneu','Tyre'],arm:['Bras','Arm']
}
const common={
  end:['Côté en tête','Leading end',['B','A']],
  payload_kg:['Charge ajoutée · kg','Added load · kg',90,0,1000,1],
  grip:['Adhérence μ','Grip μ',.65,.02,1,.01]
}
const fields={
  balance:balanceFields,
  ramp:{
    direction:['Trajet initial','Initial travel',['down','up']],end:common.end,
    grade_pct:['Pente · %','Grade · %',10,0,30,.5], payload_kg:common.payload_kg,
    speed_m_s:['Vitesse · m/s','Speed · m/s',1,.2,2.5,.1],grip:common.grip,
    soc_pct:['Batterie · %','Battery · %',80,0,100,1],
    fault:['Défaut injecté','Injected fault',['none','power','laser','radio']],
    regen:['Récupération électrique','Regeneration',true],assist:['Aide au départ','Hill assist',true],
    restart:['Demander le retour','Request return',true],
    margin_m:['Repère à · m','Marker at · m',1,.1,5,.1],
    hold_n:['Retenue · N','Holding force · N',640,0,3000,10],
    aux_w:['Équipement · W','Equipment · W',0,0,500,1]
  },
  warehouse:{
    profile:['4 bras','4 arms',['v20b4','v20b2']],turn:['Sens du pivot','Turn',['left','right']],
    obstacle:['Environnement','Environment',['wall','rack']],width_m:['Largeur libre · m','Clear width · m',2.40,1,5,.01],
    pitch_m:['Entraxe poteaux · m','Post pitch · m',2,.75,5,.01],
    beam_m:['Sous traverse · m','Below beam · m',.95,.2,3,.01],
    load_height_m:['Hauteur de charge · m','Load height · m',0,0,2,.01],
    load_width_m:['Largeur de charge · m','Load width · m',1,.4,2.5,.01],
    load_length_m:['Longueur de charge · m','Load length · m',1.84,.4,3,.01],
    shift_m:['Décalage vers B · m','Shift toward B · m',0,-.6,.6,.01]
  },
  terrain:{
    arm_mm:['Bras · mm','Arm · mm',330.304,240,480,.001],payload_kg:common.payload_kg,
    bump_mm:['Bosse AG · mm','AG bump · mm',12,0,120,.1],
    cross_pct:['Dévers · %','Cross slope · %',5,-25,25,.1],
    spring_n_mm:['Raideur · N/mm','Spring rate · N/mm',25,5,100,.1],
    cg_height_m:['Centre de gravité · m','Centre of mass · m',.65,.2,2,.01],grip:common.grip
  },
  approach:{
    end:common.end,target_m:['Cible · m','Target · m',2.2,2.1,5.5,.01],
    ...wallFields
  }
}
const headings={
  balance:['Centre de gravité','Centre of gravity','V20 · Prise, pente et correction.','V20 · Pickup, slope and levelling.'],
  ramp:['Freiner en pente','Braking on a slope','4 roues · Départ opposé sur demande après 10 s de maintien.','4 wheels · Opposite end leads on request after a 10 s hold.'],
  warehouse:['Pivoter ou ressortir ?','Turn or reverse out?','4 bras · Vue de dessus, trajectoire théorique même en cas de contact.','4 arms · Top view, planned path shown even after contact.'],
  terrain:['Suspension et relief','Suspension and terrain','4 roues · Force et compression de chaque appui. AG est le côté A gauche.','4 wheels · Corner force and compression. AG means A, left side.'],
  approach:['Approcher une paroi','Approach a wall','4 roues · Lidar à 10 Hz. Délai maximal de 350 ms.','4 wheels · Laser at 10 Hz. Data expires after 350 ms.']
}
const hints={
  balance:['Positions du centre de gravité supposées. Les quatre appuis ont la même raideur. Le levage indépendant est une hypothèse de calcul. Cette étude ne commande pas les bras.','Assumed centres of gravity and identical support stiffness. Independent corner lift is hypothetical. This study sends no commands to the arms.'],
  ramp:['La batterie à 100 % refuse la récupération. L’icône indique la position du repère de la mule. Les forces de freinage sont des hypothèses.','At 100% the battery refuses regeneration. The icon tracks the reference position. Brake forces are assumptions.'],
  warehouse:['Une hauteur de charge nulle désigne la base seule. Le calcul échantillonne le pivot par degré. Les cotes excluent les tolérances.','Zero load height means no cargo. Sampled at one-degree intervals. Dimensions exclude tolerances.'],
  terrain:['Étude quasi statique à ressorts linéaires. La course géométrique diffère de la compression sous charge.','Quasi-static study with linear springs. Geometric travel differs from loaded deflection.'],
  approach:['Profils de surface hypothétiques. La distance simulée sert à vérifier l’arrêt. La commande reçoit les mesures du lidar à 10 Hz.','Surface settings are hypothetical. The controller receives 10 Hz scans. Simulated distance is used to check the stop.']
}
const defaults=k=>Object.fromEntries(Object.entries(fields[k]).map(([name,v])=>[name,Array.isArray(v[2])?v[2][0]:v[2]]))
const presets={
  balance:balancePresets,
  ramp:[['Batterie pleine','Full battery',{soc_pct:100}],['Dérive','Drift',{hold_n:50}],['Glissant','Slippery',{grip:.04}]],
  warehouse:[['Sous le rack','Below rack',{obstacle:'rack',pitch_m:4,width_m:1.8}],['Avec charge','Loaded',{obstacle:'rack',pitch_m:4,width_m:1.8,load_height_m:.85}]],
  terrain:[['Bras 400 mm','400 mm arms',{arm_mm:400}],['Perte d’appui','Contact loss',{bump_mm:100,spring_n_mm:70}]],
  approach:[['Pic −20 mm','−20 mm spike',{fault:'spike',drive:'ideal'}],
    ['Biais +60 mm','+60 mm bias',{bias_mm:60,drive:'ideal'}],
    ['Paroi sombre','Dark wall',{module:'cold',surface:'dark',angle_deg:30,lag_ms:40}],
    ['Perte du laser','Lost laser',{fault:'laser',end:'A'}],
    ['Charge haute','Tall load',{module:'survey',extra_height_mm:150}],
    ['Bruit commun','Shared noise',{drive:'ideal',common_mm:10,seed:319}]]
}

export function experiment(root,{fr,calculate,save,load,notify,current},kind,index) {
  const lang=fr?0:1,t=(a,b)=>fr?a:b,desc=headings[kind]
  const word=k=>labels[k]?.[lang]||k
  const format=(x,n=2,unit='')=>x==null?'—':x.toFixed(n).replace('.',fr?',':'.')+unit
  const field=([k,f])=>{
    const [a,b,d,min,max,step]=f
    const name=t(a,b)
    if(Array.isArray(d))return `<label>${name}<select name="${k}">${d.map(v=>`<option value="${v}">${word(v)}</option>`).join('')}</select></label>`
    if(typeof d==='boolean')return `<label class="hw-check"><input type="checkbox" name="${k}" checked>${name}</label>`
    return `<label>${name}<input type="number" name="${k}" required step="${step}" min="${min}" max="${max}" value="${d}"></label>`
  }
  root.innerHTML=`<section class="hw-main">
    <div class="hw-lead"><div class="hw-id">0${index} / 07 · ${t('ESSAI VIRTUEL','VIRTUAL TRIAL')}</div>
      <h2>${desc[lang]}</h2><p>${desc[lang+2]}</p></div>
    <canvas class="hw-plot" role="img" width="1440" height="750" aria-label="${desc[lang]}"></canvas>
    <div class="hw-scrub"><button data-t="play">▶</button><input data-t="time" type="range" min="0" step="1" aria-label="${t('Progression de l’essai','Trial progress')}"><output></output></div>
    <div class="hw-results" role="status"></div></section>
    <aside class="hw-side"><h3>${t('Réglages','Parameters')}</h3>
    <div class="hw-row hw-samples">${presets[kind].map((p,i)=>`<button data-preset="${i}">${p[lang]}</button>`).join('')}</div>
    <form><div class="hw-fields">${Object.entries(fields[kind]).map(field).join('')}</div>
    <div class="hw-row"><button type="submit" class="hw-accent">${t('Calculer','Run trial')}</button><button type="button" data-t="reset">${t('Réinitialiser','Reset')}</button></div></form>
    <p>${hints[kind][lang]}</p>
    <div class="hw-row"><button data-t="save">${t('Exporter','Export')} JSON</button><button data-t="load">${t('Rejouer un fichier','Replay file')}</button></div>
    <p>${t('Partagez un essai dans #essais. Simulation sans commande matérielle.','Share a trial in #essais. No hardware commands.')}</p>
    </aside>`
  const $=k=>root.querySelector('[data-t="'+k+'"]')
  const form=root.querySelector('form'), canvas=root.querySelector('canvas')
  const wall=kind==='approach'?wallPanel(root,{t,word,format,fr}):null
  const balance=kind==='balance'?balancePanel(root,{t,word,format},frame=>{
    if(report){pause();$('time').value=String(frame);draw()}
  }):null
  let report,serial=0,id,active=true,playing=false
  const selection=() => Object.fromEntries([...form.elements].filter(x=>x.name).map(x=>
    [x.name,x.type==='checkbox'?x.checked:x.type==='number'?x.valueAsNumber:x.value]))
  function toggleFields(){
    const values=selection()
    if(kind==='approach'){
      const height=form.elements.extra_height_mm
      height.disabled=values.module==='bare'
      if(height.disabled)height.value=0
    }
    for(const key of ['pitch_m','beam_m'])if(form.elements[key])form.elements[key].disabled=values.obstacle!=='rack'
    for(const key of ['load_width_m','load_length_m','shift_m'])if(form.elements[key])form.elements[key].disabled=!values.load_height_m
  }
  function populate(inputs){
    for(const [name,value] of Object.entries(inputs)){
      const el=form.elements.namedItem(name)
      if(!el)throw Error()
      if(el.type==='checkbox')el.checked=value
      else el.value=value
    }
    toggleFields()
  }
  function results(){
    if(wall)return wall.update(report)
    if(balance)return balance.update(report)
    const r=report.result, items=[]
    const show=(a,b,v)=>items.push([t(a,b),v])
    const yesno=ok=>ok?t('Libre','Clear'):t('Conflit','Conflict')
    if(kind==='ramp'){
      show('Issue','Outcome',word(r.outcome))
      show('Arrêt','Stop',format(r.stopping_m,3,' m'))
      show('Temps d’arrêt','Stop time',format(r.time_s,2,' s'))
      show('Délai','Delay',format(r.delay_s,2,' s'))
      show('Marge minimale','Min. margin',format(r.marker_margin_m,2,' m'))
      show('Dérive','Drift',format(r.drift_m==null?null:r.drift_m*100,1,' cm'))
      show('Recul','Rollback',format(r.rollback_m==null?null:r.rollback_m*100,1,' cm'))
      show('Récupérés','Recovered',format(r.recovered_wh,3,' Wh'))
      show('Dissipés','Dissipated',format(r.dissipated_wh,3,' Wh'))
      show('Auxiliaires','Auxiliaries',format(r.aux_wh,3,' Wh'))
      if(r.pack_depleted)show('Batterie','Battery',word('depleted'))
      if(r.restart_end)show('Reprise côté','Restart end',r.restart_end)
    }else if(kind==='warehouse'){
      show('Pivot','Turn',yesno(r.pivot_clear))
      show('Sortie inverse','Reverse exit',yesno(r.exit_clear))
      show('Largeur','Width',format(r.straight_m,2,' m'))
      show('Diamètre','Sweep',format(r.swept_m,3,' m'))
      show('Marge latérale','Side margin',format(r.pivot_margin_m==null?null:100*r.pivot_margin_m,1,' cm'))
      const hit=r.first_contact
      if(hit){
        const labels=(hit.pieces||[hit.piece]).map(piece=>{
          const [part,side]=piece.split('_')
          return word(part)+(side?' '+side.toUpperCase():'')
        })
        show('Premier contact','First contact',labels.join(' + ')+' · '+word(hit.obstacle))
      }
    }else if(kind==='terrain'){
      show('Course','Travel',format(r.geometric_travel_mm,1,' mm'))
      show('Voie','Track',format(r.track_m,3,' m'))
      show('Empattement','Wheelbase',format(r.wheelbase_m,3,' m'))
      show('Appuis','Contacts',r.continuous_contact?t('4 roues','4 wheels'):t('Perte','Lost'))
      show('Marge μ','Grip margin',format(r.grip_margin))
    }
    const output=root.querySelector('.hw-results')
    output.replaceChildren()
    for(const [title,value] of items){
      const el=document.createElement('div'),strong=document.createElement('strong')
      strong.textContent=value
      if([word('approach_failed'),word('drift'),word('no_stop'),word('restart_failed'),word('stale_scan'),
        word('too_close'),word('frozen'),word('depleted'),t('Conflit','Conflict'),t('Perte','Lost')].includes(value)
        || String(value).startsWith('-') && !['-', '—'].includes(value))strong.className='hw-caution'
      el.append(title,strong);output.append(el)
    }
  }
  function draw(){
    if(!report||!active)return
    const i=Number($('time').value)
    if(balance){
      balancePlot(canvas,report,i,fr)
      return balance.draw(report,i)
    }
    plot(canvas,report,i,fr)
    const phase=report.samples[i]?.[4]
    root.querySelector('output').textContent=kind==='ramp'?word(phase):`${i+1}/${Math.max(1,report.samples.length)}`
  }
  function pause(){
    cancelAnimationFrame(id);playing=false
    $('play').textContent='▶';$('play').setAttribute('aria-label',t('Lire','Play'))
  }
  function play(){
    if(!report||playing||!report.samples.length)return pause()
    let i=Number($('time').value)
    const max=report.samples.length-1
    if(i>=max)i=0
    const begin=performance.now(),start=i
    playing=true;$('play').textContent='Ⅱ';$('play').setAttribute('aria-label','Pause')
    function animate(){
      if(!active||!playing)return
      i=Math.min(max,start+Math.floor((performance.now()-begin)/(balance?8800:4100)*max))
      $('time').value=String(i);draw()
      if(i===max||document.hidden)pause()
      else id=requestAnimationFrame(animate)
    }
    animate()
  }
  async function run(inputs,animate=true){
    const n=++serial
    pause();notify('');$('save').disabled=true
    try{
      const next=await calculate({version:'half.trial/1',case:kind,inputs})
      if(!active||n!==serial)return
      if(next.error||next.case!==kind)throw Error()
      report=next;populate(report.inputs);results()
      if(wall||balance){
        root.querySelectorAll('[data-preset]').forEach(button=>{
          const preset={...defaults(kind),...presets[kind][Number(button.dataset.preset)][2]}
          button.setAttribute('aria-pressed',String(Object.keys(preset).every(k=>preset[k]===report.inputs[k])))
        })
      }
      $('save').disabled=false
      $('time').max=String(Math.max(0,report.samples.length-1))
      const worst=kind==='warehouse'&&report.result.first_contact
        ? report.samples.reduce((best,row,i)=>((row[3]??Infinity)<(report.samples[best][3]??Infinity)?i:best),0)
        : null
      $('time').value=worst!==null&&!animate?String(worst):$('time').max
      draw()
      if(animate&&!matchMedia('(prefers-reduced-motion: reduce)').matches)play()
    }catch{
      if(active&&n===serial)notify(t('Essai refusé. Contrôlez le fichier et les valeurs.','Trial refused. Check the file and inputs.'))
    }
  }
  form.oninput=()=>{
    wall?.dirty()
    balance?.dirty()
    if(wall||balance)root.querySelectorAll('[data-preset]').forEach(b=>b.setAttribute('aria-pressed','false'))
    serial++;pause();toggleFields();$('save').disabled=true
    notify(t('Réglages modifiés. Recalculez pour actualiser la vue.','Changed settings. Run the trial to refresh.'))
  }
  form.onsubmit=e=>{e.preventDefault();run(selection())}
  $('reset').onclick=()=>run(defaults(kind),false)
  root.querySelectorAll('[data-preset]').forEach(button=>button.onclick=()=>
    run({...defaults(kind),...presets[kind][Number(button.dataset.preset)][2]}))
  $('play').onclick=play
  $('time').oninput=()=>{pause();draw()}
  $('save').onclick=()=>save(report,kind)
  $('load').onclick=()=>load(data=>{
    if(data.version!=='half.trial/1'||data.case!==kind)throw Error()
    run(wall && data.model_version==='0.3.0'?{...data.inputs,drive:'ideal'}:data.inputs)
  })
  const observer=new ResizeObserver(draw);observer.observe(canvas)
  const initial=defaults(kind)
  const mounted=current?.()?.upper?.id
  if(balance||wall){
    const selected=mounted||(balance?document.getElementById('module')?.value:null)
    if(fields[kind].module[2].includes(selected))initial.module=selected
  }
  run(initial,false)
  return ()=>{active=false;cancelAnimationFrame(id);observer.disconnect()}
}
