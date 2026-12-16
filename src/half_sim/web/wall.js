// Paired ideal/noisy experiments and a separate read-only HELIOS++ reference.
import {benchRows} from './helios.js'

export const wallLabels={
  spike:['Un retour −20 mm','One −20 mm return'],
  bare:['Base seule','Bare base'],cold:['Caisson froid','Cold box'],cargo:['Plateau','Tray'],
  locker:['Consigne','Locker'],tools:['Outillage','Tools'],bin:['Benne','Tipper'],
  survey:['Mesure','Survey'],reserve:['Réserve','Reserve'],relay:['Relais','Relay'],
  ideal:['Idéale','Ideal'],matte:['Mate','Matte'],dark:['Sombre','Dark'],gloss:['Brillante','Glossy'],
  inertia:['Avec inertie','With inertia'],insufficient:['Retours insuffisants','Too few returns'],
  inconsistent:['Paroi incertaine','Uncertain plane'],unconfirmed:['À vérifier','Unconfirmed'],
  mass_unknown:['Masse inconnue','Unknown mass'],timeout:['Temps écoulé','Timed out'],
  occluded:['Plan laser masqué','Blocked laser plane']
}

export const wallFields={
  module:['UpperHALF','UpperHALF',['bare','cold','cargo','locker','tools','bin','survey','reserve','relay']],
  surface:['Surface simulée','Simulated surface',['ideal','matte','dark','gloss']],
  angle_deg:['Angle de paroi · °','Wall angle · °',0,-35,35,1],
  fault:['Incident','Incident',['none','laser','obstacle','frozen','spike']],
  payload_kg:['Charge ajoutée · kg','Extra load · kg',0,0,500,1],
  drive:['Cinématique','Motion',['inertia','ideal']],
  noise_mm:['Bruit ajouté σ · mm','Added noise σ · mm',0,0,50,1],
  common_mm:['Bruit commun σ · mm','Shared noise σ · mm',0,0,50,1],
  bias_mm:['Biais · mm','Bias · mm',0,-100,100,1],
  loss_pct:['Pertes ajoutées · %','Extra misses · %',0,0,100,1],
  lag_ms:['Retard · ms','Latency · ms',0,0,500,1],
  seed:['Graine aléatoire','Random seed',42,0,999999,1],
  lift_mm:['Levage · mm','Lift · mm',60,-100,100,1],
  extra_height_mm:['Surépaisseur · mm','Added height · mm',0,0,1000,1]
}

export function wallPanel(root,{t,word,format,fr}) {
  const panel=root.querySelector('.hw-side')
  const main=root.querySelector('.hw-main')
  main.classList.add('hw-lidar')
  panel.classList.add('hw-wall-controls')
  const form=panel.querySelector('form')
  const fields=form.querySelector('.hw-fields')
  const advanced=document.createElement('details')
  advanced.className='hw-character hw-noise'
  advanced.innerHTML=`<summary>${t('Bruit, délai et chargement','Noise, latency and loading')}</summary>
    <div class="hw-fields"></div><p>${t('Les réglages s’ajoutent aux hypothèses de surface. Un même nombre de départ reproduit les mêmes tirages.','These values add to the surface assumptions. Reuse the seed for the same random draws.')}</p>`
  for(const key of ['noise_mm','common_mm','bias_mm','loss_pct','lag_ms','seed','lift_mm','extra_height_mm']){
    advanced.querySelector('div').append(form.elements[key].closest('label'))
  }
  fields.after(advanced)
  const sheet=document.createElement('section')
  sheet.className='hw-module'
  form.after(sheet)
  const bench=document.createElement('details')
  bench.className='hw-character hw-bench'
  bench.innerHTML=`<summary>HELIOS++ · ${t('24 essais de surface','24 surface trials')}</summary>
    <p>${t('Banc séparé, capteur fixe. Ces simulations ne règlent pas la commande de HALF.','Separate static simulation. These results do not set the HALF control parameters.')}</p>
    <div class="hw-fields">
    <label>${t('Modèle simulé','Simulated model')}<select data-bench="device"><option value="vlp16">Velodyne VLP-16</option><option value="livox_mid-40">Livox Mid-40</option></select></label>
    <label>${t('Paroi','Wall')}<select data-bench="geometry">${[2.2,5].flatMap(d=>[0,30].map(a=>`<option value="${d}/${a}">${format(d,1)} m · ${a}°</option>`)).join('')}</select></label></div>
    <div class="hw-reflections"></div>
    <p data-bench="info"></p>
    <p>${t('L’intensité est rapportée à la paroi à 10 %. Les retours couvrent toute la paroi. Le 95ᵉ percentile porte sur l’erreur absolue axiale au centre.','Intensity is relative to the 10% wall. Counts cover the entire panel. The 95th percentile is for absolute axial error in the centre patch.')}</p>
    <a href="https://github.com/3dgeo-heidelberg/helios/tree/v2.2.2" target="_blank" rel="noopener noreferrer">HELIOS++ 2.2.2 ↗</a>`
  panel.append(bench)
  const shortcut=document.createElement('button')
  shortcut.type='button'
  shortcut.className='hw-link'
  shortcut.textContent=t('Voir les 24 essais HELIOS++ ↓','View 24 HELIOS++ trials ↓')
  shortcut.onclick=()=>{bench.open=true;bench.querySelector('summary').focus();bench.scrollIntoView({block:'center'})}
  panel.querySelector('h3').after(shortcut)
  function reference(){
    const [range,angle]=bench.querySelector('[data-bench=geometry]').value.split('/').map(Number)
    const device=bench.querySelector('[data-bench=device]').value
    const rows=benchRows.filter(v=>v[0]===device&&v[1]===range&&v[2]===angle)
    const f=rows[0]
    bench.querySelector('.hw-reflections').innerHTML=`<p>${t('Réflectivité et intensité relative','Reflectivity and relative intensity')}</p>`+
      rows.map(row=>`<div><span>${row[3]} %</span><i style="width:${100*row[5]/rows.at(-1)[5]}%"></i><strong>× ${format(row[5]/f[5],1)}</strong></div>`).join('')
    bench.querySelector('[data-bench=info]').textContent=t(
      `Pour les trois parois, ${f[4]} retours et une erreur P95 de ${format(f[6],1)} mm.`,
      `All three walls produced ${f[4]} returns and a P95 error of ${format(f[6],1)} mm.`)
  }
  bench.onchange=reference
  reference()
  const compare=main.querySelector('.hw-results')
  const mm=v=>format(v==null?null:v*1000,0,' mm')
  const text=(el,value)=>{el.textContent=value}
  const n=(tag,v)=>{const node=document.createElement(tag);text(node,v);return node}
  function update(report){
    const {result:r,reference:old,module:m,inputs:c,assumptions:a}=report
    main.classList.remove('hw-dirty')
    sheet.hidden=false
    compare.replaceChildren()
    const column=(name,val,note,warning=false)=>{
      const div=document.createElement('div'),v=n('strong',val)
      if(warning)v.className='hw-caution'
      div.append(n('span',name),v,n('small',note));compare.append(div)
    }
    const signed=x=>(x>0?'+':'')+format(x,1,' mm')
    const verdict=x=>x.false_arrival?t('Hors tolérance','Outside tolerance'):
      x.result==='arrived'?t('Dans la cible','In tolerance'):word(x.result)
    const status=x=>x.result==='arrived'?signed(x.error_mm):'—'
    column(t('Un rayon','Single beam'),status(old),verdict(old),old.false_arrival)
    column(t('Sept rayons','Seven beams'),status(r),verdict(r),r.false_arrival||r.result!=='arrived')
    column(t('Distance finale','Final range'),format(r.truth_m,3,' m'),
      t('Centre → paroi','Centre → wall'))
    column(t('Scans à l’arrêt','Scans at rest'),`${r.confirmations} / ${a.confirmations}`,
      t(r.missed_beams<2?`${r.missed_beams} retour perdu`:`${r.missed_beams} retours perdus`,
        r.missed_beams===1?'1 missed return':`${r.missed_beams} missed returns`))
    const desc=main.querySelector('.hw-lead p')
    const caption=t('V20 · Écart final à la cible de ','V20 · Final error from a target of ')+format(c.target_m,3,' m')+' · ±25 mm'
    text(desc,caption)
    const details=document.createElement('div')
    function pair(label,value){
      const row=document.createElement('div')
      row.append(n('span',label),n('b',value));details.append(row)
    }
    pair(t('Masse totale','Total mass'),m.total_kg==null?t('Inconnue','Unknown'):format(m.total_kg,1,' kg'))
    pair(t('Empreinte au sol','Ground footprint'),m.footprint_m.map(v=>format(v,2)).join(' × ')+' m')
    if(m.load_envelope_m){
      pair(t('Masse du module','Module mass'),format(m.module_kg,1,' kg'))
      pair(t('Enveloppe du module','Load envelope'),m.load_envelope_m.map(v=>format(v,2)).join(' × ')+' m')
      pair(t('Sous le plan laser','Below scan plane'),mm(m.vertical_gap_m))
      pair(t('Puissance du module','Module power'),format(m.power_w,0,' W'))
    }
    pair(t('Freinage à 0,7 m/s','Braking at 0.7 m/s'),mm(m.brake_from_07_m))
    pair(t('Marge à la paroi','Wall clearance'),mm(r.clearance_m))
    const summary=t('Fiche · ','Profile · ')+word(m.id)
    const warning=m.total_kg==null?t('Masse du plateau inconnue. Choisissez la cinématique idéale.','Unknown tray mass. Choose ideal motion.'):
      t('Enveloppe centrée, roues droites. Freinage théorique à 180 N. Visibilité à vérifier.','Centred envelope, straight wheels. Braking assumes 180 N. Visibility is unverified.')
    const noise=a.noise
    const sig=t('Bruit par rayon','Per beam')+' σ '+format(noise.sigma_mm,1,' mm')+
      t(' · commun',' · shared')+' σ '+format(noise.common_mm,1,' mm')+
      t(' · pertes ',' · misses ')+format(noise.miss*100,1,' %')
    sheet.replaceChildren(n('h4',summary),details,n('p',warning),n('p',sig))
    advanced.open=!!(c.bias_mm || c.lag_ms || c.common_mm || c.noise_mm || c.loss_pct || c.seed!==42 || c.lift_mm!==60 || c.extra_height_mm)
    if(r.result==='occluded')text(desc,t('Départ suspendu. La charge traverse le plan laser.','Start blocked. Load intersects the laser plane.'))
    if(r.false_arrival){
      text(desc,t('Arrivée annoncée hors tolérance. Écart simulé de ','Arrival outside tolerance. Simulated error of ')+signed(r.error_mm))
    }
    if(!fr)main.lang='en'
  }
  return {update,dirty(){main.classList.add('hw-dirty');sheet.hidden=true}}
}
