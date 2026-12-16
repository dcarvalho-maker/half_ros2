// Shared by the ROS HTTP console and the offline browser simulation.
import {studio} from './editor.js'
import {experiment} from './experiments.js'

export const sections=['signature','ramp','warehouse','terrain','approach','balance','journal']
const captions=[
  ['Expression','Rampe','Allée','Suspension','Lidar','Assiette','Journal'],
  ['Expression','Ramp','Aisle','Suspension','Lidar','Balance','Log']
]

function journal(root,{fr,current,save}) {
  const t=(a,b)=>fr?a:b
  root.innerHTML=`<section class="hw-main hw-log">
    <div class="hw-lead"><div class="hw-id">07 / 07 · UPPERHALF</div>
      <h2>${t('Journal de la mule','Mule log')}</h2>
      <p>${t('États observés dans le laboratoire. Appuis et verrous dans l’ordre AG, AD, BG, BD.','Lab states. Contacts and locks in AG, AD, BG, BD order.')}</p></div>
    <div class="hw-table"><table><thead><tr>${(fr?['Temps','Phase','Appuis','Verrous','Données','Puissance','Signal']:['Time','Phase','Seats','Locks','Data','Power','Signal']).map(title=>`<th>${title}</th>`).join('')}</tr></thead><tbody></tbody></table></div>
  </section><aside class="hw-side"><h3>${t('Dernier état','Latest state')}</h3>
    <div data-feed></div>
    <button class="hw-accent">${t('Exporter le journal','Export log')} · JSON</button>
    <p>${t('Pour enregistrer un échange, choisissez la 4 roues et accouplez le caisson froid dans UpperHALF. Provoquez ensuite une perte de contact.','To record a session, select 4 wheels, dock the cold box in UpperHALF, then try a contact fault.')}</p>
    <p>${t('Les 48 derniers changements sont conservés en mémoire pour ce profil.','The last 48 changes are kept in memory for this profile.')}</p></aside>`
  let previous=''
  const bits=values=>values.map(v=>v?'●':'○').join(' ')
  const words=fr?{
    waiting:'Initialisation',empty:'Libre',seating:'Appui',lowering:'Descente',lifting:'Levage',locking:'Verrouillage',
    identifying:'Identification',ready:'Prêt',fault:'Défaut',returning:'Retour',isolating:'Coupure',
    unlocking:'Déverrouillage',separating:'Séparation',transfer:'Transfert',moving:'En mouvement',
    idle:'Au repos',interrupted:'Interruption',blocked:'Bloqué',halted:'Arrêt',aligning:'Alignement',
    local:'Console',remote:'Télécommande',mission:'Mission',cold:'Caisson froid',survey:'Mesure',
    locker:'Consigne',bin:'Benne',tools:'Outils',reserve:'Réserve',relay:'Relais',cargo:'Chargement'
  }:{}
  const word=value=>words[value]||value
  const columns=Array.from(root.querySelectorAll('th'),th=>th.textContent)
  function record(){
    const s=current()||{}
    return {version:'half.timeline/1',scope:'simulation-only',profile:s.profile||s.upper?.profile,
      events:s.timeline?.events||[],source:s.io?.source,approach:s.approach,
      scan_age_s:s.scan_age_s,live:s.live!==false}
  }
  function refresh(){
    const s=current()||{}, data=record(), events=data.events
    const lines=root.querySelector('[data-feed]')
    const u=s.upper
    const metrics=[
      [t('Module','Module'),word(u?.id)||'—'],
      [t('Liaison','State'),!data.live?t('État inconnu','Unknown'):word(data.source)||'—'],
      [t('Côté en tête','Leading end'),s.cue?.lead||'—'],
      [t('Mesure laser','Laser reading'),!data.live||data.scan_age_s==null?'—':Math.round(data.scan_age_s*1000)+' ms'],
      [t('Approche','Approach'),data.approach?.result||'—'],
      [t('Défaut','Fault'),s.fault||u?.fault||s.io?.link_fault||'—'],
      [t('Énergie du module','Module energy'),(s.power?.upper_wh||0).toFixed(3)+' Wh'],
      [t('Relevé','Reading'),Object.entries(u?.reading||{}).map(([k,v])=>(k==='cold_c'?'':k+' ')+(typeof v==='number'?v.toFixed(2).replace('.',fr?',':'.'):String(v))+(k==='cold_c'?' °C':'')).join(' · ')||'—']
    ]
    lines.replaceChildren()
    for(const [title,value] of metrics){
      const line=document.createElement('div'),v=document.createElement('strong')
      v.textContent=value;line.append(title,v);lines.append(line)
    }
    root.querySelector('.hw-side button').disabled=!events.length
    const changed=JSON.stringify([data.profile,events.length,events.at(-1)])
    if(previous===changed)return
    previous=changed
    const tbody=root.querySelector('tbody')
    tbody.replaceChildren()
    for(const e of events.slice().reverse()){
      const row=tbody.insertRow()
      if(e.fault&&e.fault!=='waiting')row.className='hw-bad'
      const values=[e.t_s.toFixed(2).replace('.',fr?',':'.')+' s',word(e.phase),bits(e.contacts),bits(e.locks),
        e.data?'✓':'—', e.powered?Math.round(e.draw_w)+' W':'—',word(e.fault||e.status)]
      values.forEach((value,i)=>{
        const cell=row.insertCell()
        cell.dataset.label=columns[i]
        cell.textContent=value
        if(i===2||i===3)cell.setAttribute('aria-label', (i===2?e.contacts:e.locks).map(
          (v,n)=>['AG','AD','BG','BD'][n]+' '+(v?t('oui','yes'):t('non','no'))).join(', '))
      })
    }
  }
  root.querySelector('.hw-side button').onclick=()=>save(record(),'journal')
  refresh();const id=setInterval(refresh,250)
  return ()=>clearInterval(id)
}

export function createWorkshop(config) {
  const {fr,current,stop}=config
  const t=(a,b)=>fr?a:b
  const dialog=document.createElement('dialog')
  dialog.className='half-workshop'
  dialog.setAttribute('aria-label',t('Ateliers HALF','HALF workshops'))
  dialog.innerHTML=`<header class="hw-top"><div class="hw-stripes"><i></i><i></i><i></i></div>
    <div class="hw-brand"><b>HALF</b><span>ROS 2 · 0.4</span></div>
    <nav aria-label="${t('Atelier','Workshop')}">${sections.map((id,i)=>`<button data-kind="${id}">${captions[fr?0:1][i]}</button>`).join('')}</nav>
    <button class="hw-back" title="${t('Retour au laboratoire','Return to lab')}">${t('Laboratoire','Lab')} ↗</button></header>
    <div class="hw-wrap"></div><footer class="hw-foot">
    <span data-notice role="status"></span>
    <a href="https://discord.gg/JHdwrA8pCT" target="_blank" rel="noopener noreferrer">Discord ↗</a>
    <a href="https://github.com/dcarvalho-maker/half_ros2/blob/main/docs/WORKSHOP.md" target="_blank" rel="noopener noreferrer">Guide ↗</a>
    <button data-stop>Stop</button></footer>`
  document.body.append(dialog)
  const content=dialog.querySelector('.hw-wrap')
  let dispose, warning, interval, oldOverflow, lastFocus
  const notify=msg=>{dialog.querySelector('[data-notice]').textContent=msg||
    t('Simulation · Aucun matériel connecté','Simulation · No hardware connected')}
  const canPlay=()=>{
    const s=current()
    return !!s && s.live!==false && !s.fault && !s.io?.link_fault && !s.upper?.fault &&
      !s.upper?.cycle?.active && !s.cue?.body?.held && !s.moving && !['moving','aligning','fault','halted','blocked'].includes(s.status)
  }
  function save(data,name){
    if(!data)return
    const a=document.createElement('a')
    a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
    a.download='HALF-'+name+'.json'
    a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
  }
  function load(accept){
    const input=document.createElement('input')
    input.type='file';input.accept='.json,application/json'
    const parent=content.firstElementChild
    input.onchange=async()=>{
      try{
        const file=input.files[0]
        if(!file||file.size>131072)throw Error()
        const obj=JSON.parse(await file.text())
        if(parent!==content.firstElementChild||!dialog.open)return
        await accept(obj)
      }catch{
        notify(t('Fichier incompatible. Importez le JSON de cet atelier (128 Ko max).','Incompatible file. Import JSON from this workshop (128 KiB max).'))
      }
    }
    input.click()
  }
  function route(kind){
    if(location.protocol==='file:')return
    const url=new URL(location.href)
    if(kind)url.searchParams.set('workshop',kind)
    else url.searchParams.delete('workshop')
    history.replaceState(history.state,'',url)
  }
  function activate(kind){
    dispose?.();content.replaceChildren();notify('');warning=false
    const index=sections.indexOf(kind)
    if(index<0)return
    dialog.querySelectorAll('[data-kind]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.kind===kind)))
    const opts={...config,save,load,notify,canPlay,close}
    dispose=kind==='signature'?studio(content,opts):kind==='journal'?journal(content,opts):experiment(content,opts,kind,index+1)
    content.scrollTop=0
    route(kind)
    const selected=dialog.querySelector('[data-kind][aria-pressed=true]')
    selected?.focus({preventScroll:true})
    selected?.scrollIntoView({block:'nearest',inline:'nearest'})
  }
  function cleanup(){
    dispose?.();dispose=undefined;clearInterval(interval)
    if(oldOverflow!==undefined){document.body.style.overflow=oldOverflow;oldOverflow=undefined}
    content.replaceChildren()
  }
  function close(){
    if(!dialog.open)return
    cleanup();dialog.close();route(null)
    lastFocus?.focus?.({preventScroll:true})
  }
  function open(kind='signature'){
    if(!sections.includes(kind))return
    if(!dialog.open){
      lastFocus=document.activeElement
      oldOverflow=document.body.style.overflow;document.body.style.overflow='hidden'
      dialog.showModal()
      interval=setInterval(()=>{
        const s=current()
        const fault=s?.live===false?'offline':s?.fault||s?.upper?.fault||s?.io?.link_fault
        if(fault && fault!==warning){warning=fault;notify(t('Laboratoire en alerte · ','Lab alert · ')+fault)}
        if(!fault&&warning){warning=false;notify('')}
      },180)
    }
    activate(kind)
  }
  dialog.oncancel=e=>{e.preventDefault();close()}
  dialog.querySelector('.hw-back').onclick=close
  dialog.querySelector('[data-stop]').onclick=()=>{stop();close()}
  for(const b of dialog.querySelectorAll('[data-kind]'))b.onclick=()=>activate(b.dataset.kind)
  return {open,close,destroy(){cleanup();dialog.remove()}}
}
