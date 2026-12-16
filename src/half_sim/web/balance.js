// The study is a replay of computed static states. It never publishes a command.
export const balanceLabels={
  seating:['Accostage','At bay'],lifting:['Prise de charge','Picking up'],
  loaded:['À plat','Level ground'],slope:['En pente','On slope'],
  levelling:['Correction','Levelling'],corrected:['Assiette finale','Final attitude'],
  limited:['Course limitée','Travel limited'],cone_unloaded:['Cône déchargé','Cone unloaded'],
  wheel_unloaded:['Roue déchargée','Wheel unloaded'],slip:['Adhérence insuffisante','Insufficient grip']
}
export const balanceFields={
  module:['UpperHALF','UpperHALF',['cold','cargo','locker','tools','bin','survey','reserve','relay']],
  payload_kg:['Charge ajoutée · kg','Extra load · kg',0,0,500,1],
  grade_pct:['Pente vers B · %','Down to B · %',8,-25,25,1],
  cross_pct:['Dévers vers G · %','Down to G · %',12,-25,25,1],
  correction_pct:['Correction · %','Correction · %',100,0,100,1],
  ride_mm:['Levage en route · mm','Travel lift · mm',0,-100,100,1],
  offset_b_mm:['Vers B · mm','Toward B · mm',0,-900,900,1],
  offset_g_mm:['Vers G · mm','Toward G · mm',0,-450,450,1],
  height_pct:['Hauteur relative · %','Relative height · %',50,0,100,1],
  base_cg_mm:['CG de la base · mm','Base CG · mm',400,200,600,1],
  grip:['Adhérence μ','Grip μ',.65,.02,1,.01]
}
export const balancePresets=[
  ['Caisson froid','Cold box',{}],
  ['Charge décalée','Offset load',{module:'tools',payload_kg:90,offset_b_mm:200,offset_g_mm:80,height_pct:70}],
  ['Course limitée','Travel limit',{grade_pct:15,cross_pct:12,ride_mm:60,payload_kg:90}],
  ['Cône déchargé','Unloaded cone',{grade_pct:15,cross_pct:20,offset_g_mm:190,payload_kg:90}],
]

export function balancePanel(root,{t,format,word},seek){
  const main=root.querySelector('.hw-main'),panel=root.querySelector('.hw-side')
  main.classList.add('hw-balance');panel.classList.add('hw-wall-controls')
  const form=panel.querySelector('form')
  const advanced=document.createElement('details')
  advanced.className='hw-character'
  advanced.innerHTML=`<summary>${t('Position du centre de gravité','Centre of gravity position')}</summary>
    <div class="hw-fields"></div><p>${t('Position supposée du module chargé, dans son enveloppe. La hauteur va du bas (0 %) au haut (100 %). G indique le côté gauche de HALF.','Assumed loaded module position within its envelope. Height runs from bottom (0%) to top (100%). G marks the left side of HALF.')}</p>`
  for(const key of ['offset_b_mm','offset_g_mm','height_pct','base_cg_mm','grip'])
    advanced.querySelector('div').append(form.elements[key].closest('label'))
  form.querySelector('.hw-fields').after(advanced)
  const steps=document.createElement('div')
  steps.className='hw-steps'
  for(const [value,label] of [[0,t('Base','Base')],[16,t('Prise','Pickup')],[31,t('Pente','Slope')],[44,t('Correction','Correction')]]){
    const b=document.createElement('button');b.textContent=label
    b.dataset.frame=value;b.onclick=()=>seek(value);steps.append(b)
  }
  main.querySelector('.hw-scrub').after(steps)
  const readout=main.querySelector('.hw-results')
  readout.innerHTML=`<div class="hw-force-table" role="table" aria-label="${t('Répartition des forces estimées','Estimated force distribution')}"></div>`
  const table=readout.firstElementChild
  const info=document.createElement('section')
  info.className='hw-module';form.after(info)
  const label=t('Efforts estimés','Estimated loads')
  const keys=['AG','AD','BG','BD']
  const builds=[
    [label,...keys],
    [t('Roues · N','Wheels · N'),...keys],
    [t('Cônes · N','Cones · N'),...keys],
    [t('Levage · mm','Lift · mm'),...keys]
  ].map((values,i)=>{
    const row=document.createElement('div');row.setAttribute('role','row')
    table.append(row)
    return values.map((v,j)=>{
      const cell=document.createElement('span')
      cell.setAttribute('role',i===0?'columnheader':j===0?'rowheader':'cell')
      cell.textContent=v;row.append(cell);return cell
    })
  })
  function update(report){
    const {inputs:c,result:r,samples,assumptions:a}=report
    const before=samples[r.uncorrected_frame],after=samples.at(-1)
    main.classList.remove('hw-dirty');info.hidden=false
    const heading=document.createElement('h4')
    heading.textContent=word(c.module)+' · '+(r.warnings.map(word).join(' · ')||t('Avant → après','Before → after'))
    info.replaceChildren(heading)
    const values=document.createElement('div');info.append(values)
    const pair=(key,value)=>{
      const row=document.createElement('div'),bold=document.createElement('b')
      bold.textContent=value;row.append(key,bold);values.append(row)
    }
    const range=(cb,units,k=0)=>format(cb(before),k)+' → '+format(cb(after),k,units)
    const spread=f=>f?Math.max(...f)-Math.min(...f):null
    if(r.result!=='mass_unknown'){
      pair(t('Masse en charge','Loaded mass'),format(after.mass_kg,1,' kg'))
      pair(t('Inclinaison résiduelle','Residual tilt'),range(row=>row.residual_deg,'°',1))
      pair(t('Écart aux roues','Wheel load spread'),range(row=>spread(row.wheel_n),' N'))
      pair(t('Écart aux cônes','Cone load spread'),range(row=>spread(row.cone_n),' N'))
      pair(t('CG au-dessus des cônes','Module CG above seats'),format(1000*a.upper_cg_from_seats_m[2],0,' mm'))
    }
    const note=document.createElement('p')
    note.textContent=r.result==='mass_unknown'?t('Masse du plateau inconnue. Seule la base est représentée.','Unknown tray mass. Only the base is shown.'):
      t('Écart entre le plus fort et le plus faible des quatre efforts. Un tiret indique que le modèle ne permet plus de conclure sur les quatre appuis.','Spread between the highest and lowest loads. A dash means the four-contact assumption no longer holds.')
    info.append(note)
    advanced.open=!!(c.offset_b_mm||c.offset_g_mm||c.height_pct!==50||c.base_cg_mm!==400||c.grip!==.65)
    steps.querySelectorAll('button').forEach(b=>b.disabled=Number(b.dataset.frame)>=samples.length)
  }
  function draw(report,i){
    const row=report.samples[i]
    steps.querySelectorAll('button').forEach((b,j)=>b.setAttribute('aria-pressed',
      String(j===(i<6?0:i<22?1:i<=31?2:3))))
    for(const [index,values] of [row.wheel_n,row.cone_n,row.pivot_mm].entries()){
      const max=values?Math.max(1,...values):1
      for(let k=0;k<4;k++){
        const cell=builds[index+1][k+1]
        cell.textContent=values?format(values[k],0):'—'
        cell.style.setProperty('--part',values&&index<2?100*values[k]/max+'%':'0%')
      }
    }
    const warnings=[]
    if(!row.wheel_n)warnings.push(word('wheel_unloaded'))
    if(!row.cone_n)warnings.push(word('cone_unloaded'))
    if(row.travel_limited)warnings.push(word('limited'))
    if(row.grip_margin<0)warnings.push(word('slip'))
    main.querySelector('.hw-lead p').textContent=[word(report.inputs.module),word(row.phase),
      ...warnings, t('Étude statique','Static study')].join(' · ')
    main.querySelector('output').textContent=format(row.fraction*100,0,' %')+' · '+t('prise','pickup')
  }
  return {update,draw,dirty(){main.classList.add('hw-dirty');info.hidden=true}}
}
