import {creativeBrief,checkScore,sampleScore,poseFrom,playScore,social,eventsEN,eventsFR,gestures,withGesture,postureLabel,checkCharacter,exampleCharacter} from './scores.js'

const names=['C','C♯','D','D♯','E','F','F♯','G','G♯','A','A♯','B']
const note=n=>n?names[n%12]+(Math.floor(n/12)-1):'—'
const clone=object=>JSON.parse(JSON.stringify(object))
const key='half.studio.v1'
const library='half.character.v1'

function draw(canvas,frame,focus) {
  const ctx=canvas.getContext('2d')
  ctx.setTransform(canvas.width/28,0,0,canvas.height/12,0,0)
  ctx.clearRect(0,0,28,12)
  for(let side=0;side<2;side++)for(let j=0;j<12;j++)for(let i=0;i<12;i++){
    const lit=frame[j+12*side] & (1<<(11-i))
    ctx.fillStyle=lit?'#f4f4ff':'#303039'
    if(lit&&canvas.width>500){ctx.shadowColor='#b3a6ff88';ctx.shadowBlur=12}
    ctx.beginPath()
    ctx.arc(i+.5+16*side,j+.5,lit?.39:.32,0,Math.PI*2)
    ctx.fill();ctx.shadowBlur=0
  }
  if(focus){
    ctx.strokeStyle='#b1a6ff';ctx.lineWidth=.11
    ctx.strokeRect(focus.x+(focus.side?16:0)+.05,focus.y+.05,.90,.90)
  }
}

export function studio(root,{fr,save,load,notify,register,canPlay,current,perform,close}) {
  const t=(a,b)=>fr?a:b
  const events=fr?eventsFR:eventsEN
  let score=sampleScore(), frame=1, step=-1, timer, stopSound, audio, mark, mirror=true
  let cursor={x:5,y:5,side:0}, previewId=0
  const past=[],future=[],edits=[]
  let character=exampleCharacter()
  try {
    const kept=JSON.parse(localStorage.getItem(library))
    if(checkCharacter(kept))character=kept
  } catch { /* A local draft is optional. */ }
  try {
    const last=JSON.parse(localStorage.getItem(key))
    if(checkScore(last))score=last
  } catch { /* Persistence is optional. */ }
  const presets=[['attentif','Écoute','Listening'],['doute','Doute','Unsure'],
    ['joie','Joie','Joy'],['complice','Clin d’œil','Wink'],['synchro','Lien','Bond'],
    ['veille','Repos','Rest']]
  const option=(k,label)=>`<option value="${k}">${label}</option>`
  root.innerHTML=`<section class="hw-main hw-studio">
    <div class="hw-lead"><div class="hw-id">01 / 06 · ${t('EXPRESSION','EXPRESSION')}</div>
      <h2>${t('À vous de créer son caractère.','Give HALF a character of its own.')}</h2>
      <p>${t('Comment lui faire dire « je t’attends » sans un mot ? Dessinez ses yeux, choisissez quelques notes et un geste.','How could HALF say “I’ll wait for you” without a word? Draw its eyes, choose a few notes and a gesture.')}</p>
    </div>
    <div class="hw-face">
      <canvas data-s="eyes" width="1120" height="480" tabindex="0" role="application"
        aria-label="${t('Dessiner les yeux. Flèches pour déplacer, espace pour peindre.','Eye editor. Arrows move, space paints.')}"></canvas>
      <div class="hw-face-info"><span>${t('Gauche','Left')}</span><button data-s="mirror" aria-pressed="true">↔ ${t('Miroir','Mirror')}</button><span>${t('Droite','Right')}</span></div>
    </div>
    <div class="hw-listen">
      <button data-mobile-play class="hw-accent">▶ ${t('Écouter','Play')}</button>
      <button data-mobile-mute>${t('Sans son','Silent')}</button>
    </div>
    <div class="hw-edit-tools">
      <button data-s="undo">↶ ${t('Annuler','Undo')}</button>
      <button data-s="redo">↷ ${t('Rétablir','Redo')}</button>
      <button data-s="copy">${t('Copier la pose précédente','Copy previous pose')}</button>
      <button data-s="blank">${t('Effacer la pose','Clear pose')}</button>
    </div>
    <div class="hw-sequence"><div class="hw-poses">
     ${[1,2,3,4].map((n,i)=>`<button data-pos="${i}" aria-label="Pose ${n}"><span>0${n}</span><canvas width="224" height="96" aria-hidden="true"></canvas></button>`).join('')}
    </div>
    <div class="hw-beats">${Array.from({length:8},(_,i)=>`<select aria-label="Note ${i+1}" data-beat="${i}">${[0,...Array.from({length:37},(_,n)=>n+48)].map(n=>option(n,n?note(n):t('Silence','Rest'))).join('')}</select>`).join('')}</div>
    <p>${t('Choisissez une pose, puis deux notes ou des silences.','Choose a pose, then two notes or rests.')}</p></div>
  </section>
  <aside class="hw-side">
    <div class="hw-shelf"><h3>${t('Ma signature','My signature')}</h3>
      <button class="hw-link" data-book="open">${t('Son caractère','Character')} ↘</button>
    </div>
    <label>${t('Nom','Name')}<input data-s="name" type="text" maxlength="36" autocomplete="off"></label>
    <label>${t('Quand HALF répond','When HALF responds')}<select data-s="event">${social.map((k,i)=>option(k,events[i])).join('')}</select></label>
    <button data-s="sample" class="hw-link">${t('Charger un exemple pour cette émotion','Load an example for this emotion')} ↗</button>
    <h4>${t('Modifier la pose','Edit pose')} <span data-s="number"></span></h4>
    <div class="hw-presets">${presets.map(([id,a,b])=>`<button data-eye="${id}">${t(a,b)}</button>`).join('')}</div>
    <div class="hw-fields"><label>Tempo · BPM<input data-s="tempo" min="60" max="160" type="number" step="1"></label>
      <label>${t('Timbre','Tone')}<select data-s="wave"><option value="sine">${t('Doux','Soft')}</option><option value="triangle">${t('Boisé','Woody')}</option></select></label></div>
    <label>${t('Geste à vide','Gesture when unloaded')}<select data-s="gesture">
      ${option('auto',t('Selon l’émotion','Match the emotion'))}
      ${Object.entries(gestures).map(([id,[a,b]])=>option(id,t(a,b))).join('')}
    </select></label>
    <div class="hw-row"><button data-s="play" class="hw-accent">▶ ${t('Écouter','Play')}</button><button data-s="silent">${t('Sans son','Silent')}</button></div>
    <div class="hw-apply">
      <button data-s="try" class="hw-accent">${t('Essayer sur la mule','Try it on the mule')} ↗</button>
      <button data-s="send" class="hw-wide">${t('Appliquer sans jouer','Apply without playing')}</button>
      <p data-s="availability"></p>
    </div>
    <p>${t('Les gestes sont simulés à vide, à plat et à l’arrêt. Votre signature reste active pour cette session.','Gestures play at rest on a level, empty base. Your signature stays active for this session.')}</p>
    <div class="hw-row"><button data-s="save">${t('Exporter','Export')} JSON</button><button data-s="load">${t('Importer','Import')}</button></div>
    <details class="hw-character" data-book="panel">
      <summary>${t('Son caractère','Character')} · <span data-book="title"></span></summary>
      <p>${t('Donnez un nom à HALF. Gardez ses cinq réponses dans un seul fichier et retrouvez-les sur une autre mule. Les gestes s’adaptent à ses bras.','Give HALF a name. Keep five responses together in one file and bring them to another mule. Gestures adapt to its arms.')}</p>
      <label>${t('Nom du compagnon','Companion name')}<input type="text" data-book="name" maxlength="36" autocomplete="off"></label>
      <div data-book="list"></div>
      <button class="hw-wide" data-book="keep"></button>
      <button class="hw-link" data-book="undo">${t('Annuler la dernière modification du caractère','Undo last character change')}</button>
      <div class="hw-row"><button data-book="save">${t('Exporter les 5','Export all 5')}</button><button data-book="load">${t('Importer les 5','Import all 5')}</button></div>
      <button class="hw-accent" data-book="apply">${t('Appliquer les cinq réponses','Apply all five responses')}</button>
      <p>${t('Seuls les cinq choix ci-dessus sont appliqués. Testez-les dans Piloter → Compagnon. Le fichier contient un nom et cinq signatures, sans historique.','Only the five responses listed above are applied. Try them in Drive → Companion. The file stores a name and five signatures, with no history.')}</p>
      <button class="hw-link" data-book="example">${t('Reprendre l’exemple Tempo','Restore the Tempo example')}</button>
    </details>
    <details class="hw-assistant">
      <summary>${t('Créer avec un modèle de langage','Create with a language model')}</summary>
      <p>${t('Personnalisez la consigne dans l’outil de votre choix. Importez sa réponse en JSON, puis testez-la. HALF ne transmet rien.','Adapt the brief in your preferred tool. Import its JSON response, then try it. HALF sends nothing.')}</p>
      <textarea readonly rows="5" data-s="brief" aria-label="${t('Consigne','Creative brief')}"></textarea>
      <button data-s="brief-copy">${t('Copier la consigne','Copy brief')}</button>
    </details>
    <p>${t('Partagez votre fichier dans #compagnon sur Discord.','Share your file in #compagnon on Discord.')}</p>
  </aside>`
  const $=k=>root.querySelector('[data-s="'+k+'"]')
  const book=k=>root.querySelector('[data-book="'+k+'"]')
  const poses=[...root.querySelectorAll('[data-pos]')]
  const beats=[...root.querySelectorAll('[data-beat]')]
  const stage=$('eyes')
  const hint=t('Utilisez un nom, un tempo de 60 à 160 et huit notes ou silences.','Use a name, a tempo of 60–160 and eight notes or rests.')
  function paint(){
    const pos=step<0?frame:Math.floor(step/2)
    draw(stage,score.frames[pos],document.activeElement===stage&&step<0?cursor:null)
    poses.forEach((button,i)=>{
      button.setAttribute('aria-pressed',String(i===pos))
      draw(button.querySelector('canvas'),score.frames[i])
    })
    beats.forEach((el,i)=>el.classList.toggle('is-playing',i===step))
    $('number').textContent='0'+(pos+1)
    root.querySelector('[data-mobile-play]').textContent=$('play').textContent=step<0?'▶ '+t('Écouter','Play'):'■ Stop'
    $('undo').disabled=!past.length
    $('redo').disabled=!future.length
  }
  function persist(){
    if(!checkScore(score))return
    try {localStorage.setItem(key,JSON.stringify(score))}
    catch {notify(t('Stockage indisponible. Exportez votre fichier.','Storage unavailable. Export your file.'))}
  }
  function sync(){
    for(const key of ['name','wave','tempo','event'])$(key).value=score[key]
    $('gesture').value=score.gesture||'auto'
    book('keep').textContent=t('Remplacer « ','Replace “')+events[social.indexOf(score.event)]+t(' » par ma signature','” with my signature')
    beats.forEach((el,i)=>el.value=score.notes[i])
    $('brief').value=creativeBrief(fr,score.event)
    persist();paint()
  }
  function halt(){
    previewId++;clearInterval(timer);stopSound?.();stopSound=null;step=-1;paint()
  }
  function checkpoint(){
    halt();past.push([clone(score),frame]);if(past.length>80)past.shift()
    future.length=0;notify('')
  }
  function travel(from,to){
    if(!from.length)return
    halt();to.push([clone(score),frame]);[score,frame]=from.pop();sync()
  }
  $('undo').onclick=()=>travel(past,future)
  $('redo').onclick=()=>travel(future,past)
  $('mirror').onclick=()=>{mirror=!mirror;$('mirror').setAttribute('aria-pressed',String(mirror))}
  $('copy').onclick=()=>{checkpoint();score.frames[frame]=score.frames[(frame+3)%4].slice();sync()}
  $('blank').onclick=()=>{checkpoint();score.frames[frame]=Array(24).fill(0);sync()}
  $('sample').onclick=()=>{checkpoint();score=sampleScore(score.event);frame=1;sync()}
  for(const k of ['name','wave','tempo','event'])$(k).onchange=()=>{
    const val=$(k).value
    const next={...score,[k]:k==='tempo'?Number(val):val.trim()}
    if(!checkScore(next)){sync();return notify(hint)}
    checkpoint();score=next;sync()
  }
  $('gesture').onchange=()=>{
    const next=withGesture(score,$('gesture').value)
    if(!checkScore(next))return sync()
    checkpoint();score=next;sync()
  }
  poses.forEach((el,i)=>el.onclick=()=>{halt();frame=i;paint()})
  beats.forEach((el,i)=>el.onchange=()=>{checkpoint();score.notes[i]=Number(el.value);frame=Math.floor(i/2);sync()})
  for(const el of root.querySelectorAll('[data-eye]')){
    el.onclick=()=>{checkpoint();score.frames[frame]=poseFrom(el.dataset.eye);sync()}
  }
  const cell=e=>{
    const b=stage.getBoundingClientRect()
    const n=Math.floor((e.clientX-b.left)*28/b.width),y=Math.floor((e.clientY-b.top)*12/b.height)
    if(n<0||n>=28||y<0||y>=12||(n>=12&&n<16))return
    return {side:Number(n>15),x:n%16,y}
  }
  function ink({x,y,side},value){
    const grid=score.frames[frame], row=y+12*side, bit=1<<(11-x)
    const on=value??!(grid[row]&bit)
    grid[row]=on?grid[row]|bit:grid[row]&~bit
    if(mirror){
      const other=y+12*(1-side),flipped=1<<x
      grid[other]=on?grid[other]|flipped:grid[other]&~flipped
    }
    paint();return on
  }
  stage.onpointerdown=e=>{
    const pt=cell(e)
    if(!pt||!e.isPrimary||e.button!==0)return
    e.preventDefault();stage.setPointerCapture(e.pointerId)
    checkpoint();cursor=pt;mark={id:e.pointerId,on:ink(pt)}
  }
  stage.onpointermove=e=>{
    if(mark?.id!==e.pointerId)return
    const pt=cell(e);if(!pt)return
    cursor=pt;ink(pt,mark.on)
  }
  stage.onlostpointercapture=()=>{mark=null;persist()}
  stage.onfocus=stage.onblur=paint
  stage.onkeydown=e=>{
    if(e.key===' '||e.key==='Enter'){e.preventDefault();checkpoint();ink(cursor);persist();return}
    if(!['ArrowRight','ArrowLeft','ArrowDown','ArrowUp'].includes(e.key))return
    e.preventDefault()
    const x=Math.max(0,Math.min(23,cursor.side*12+cursor.x+Number(e.key==='ArrowRight')-Number(e.key==='ArrowLeft')))
    cursor={x:x%12,side:Number(x>=12),y:Math.max(0,Math.min(11,cursor.y+Number(e.key==='ArrowDown')-Number(e.key==='ArrowUp')))}
    paint()
  }
  async function preview(sound){
    if(step>=0){halt();notify("");return}
    if(!canPlay())return notify(current()?.io?.link_fault
      ?t('Liaison interrompue. Ouvrez Laboratoire pour vérifier la liaison et réarmer.','Link lost. Open Lab to check the link and reset.')
      :t('Attendez la fin du mouvement ou de l’alerte.','Wait for motion or alerts to end.'))
    if(!checkScore(score))return notify(hint)
    const request=++previewId
    let muted=false
    if(sound){
      notify(t('Préparation du son…','Preparing audio…'))
      try {
        audio??=new AudioContext()
        if(audio.state!=='running')await Promise.race([audio.resume(),new Promise(done=>setTimeout(done,900))])
        // Opening an audio device can block the main thread. Give the
        // simulator a chance to deliver its latest sample before playback.
        // Never start against outdated state or queue a vehicle command.
        if(current()?.live===false)await new Promise(done=>setTimeout(done,45))
        if(!root.contains(stage)||request!==previewId)return
        if(!canPlay()||document.hidden)return notify(t('Lecture interrompue.','Playback interrupted.'))
        if(audio.state==='running')stopSound=playScore(audio,score)
        else muted=true
      }catch{muted=true}
    }
    if(!root.contains(stage)||request!==previewId)return
    const start=performance.now()
    step=0;paint()
    notify(muted?t('Son indisponible. Lecture visuelle.','Audio unavailable. Visual playback.'):t('Lecture · ','Playing · ')+score.name)
    timer=setInterval(()=>{
      const elapsed=Math.floor((performance.now()-start)*score.tempo/30000)
      if(elapsed>=8 || document.hidden || !canPlay()){
        halt()
        return notify(elapsed>=8?t('Lecture terminée.','Playback complete.'):t('Lecture interrompue.','Playback interrupted.'))
      }
      if(step!==elapsed){step=elapsed;paint()}
    },24)
  }
  root.querySelector('[data-mobile-play]').onclick=$('play').onclick=()=>preview(true)
  root.querySelector('[data-mobile-mute]').onclick=$('silent').onclick=()=>preview(false)
  $('brief-copy').onclick=async()=>{
    try{
      await navigator.clipboard.writeText($('brief').value)
      if(root.contains(stage))notify(t('Consigne copiée.','Brief copied.'))
    }catch{
      if(!root.contains(stage))return
      $('brief').focus();$('brief').select()
      notify(t('Copiez la consigne sélectionnée.','Copy the selected brief.'))
    }
  }
  $('save').onclick=()=>checkScore(score)?save(score,'signature-'+score.event):notify(hint)
  $('load').onclick=()=>load(data=>{
    if(!checkScore(data))throw Error()
    checkpoint();score=clone(data);frame=0;sync()
    notify(t('Signature importée. Prévisualisez-la avant de l’appliquer.','Signature loaded. Preview it before applying.'))
  })
  // The character and the current drawing are separate drafts. Opening a
  // response never modifies the other four or applies anything to the lab.
  function showBook(){
    book('name').value=book('title').textContent=character.name
    book('undo').disabled=!edits.length
    book('list').replaceChildren()
    social.forEach((event,i)=>{
      const entry=character.signatures.find(s=>s.event===event)
      const button=document.createElement('button'), label=document.createElement('span')
      label.textContent=events[i]
      button.type='button'
      button.dataset.response=event
      button.append(label,entry.name+' ↗')
      button.onclick=()=>{
        checkpoint();score=clone(entry);frame=0;sync()
        book('panel').open=false
        $('name').focus({preventScroll:true})
        $('name').scrollIntoView({block:'center'})
        notify(t('Réponse ouverte. Vous pouvez la modifier.','Response opened for editing.'))
      }
      book('list').append(button)
    })
  }
  function changeBook(next,undo=false){
    if(!checkCharacter(next)){
      showBook()
      return notify(t('Choisissez un nom de 1 à 36 caractères.','Use a name of 1–36 characters.'))
    }
    if(!undo){edits.push(character);if(edits.length>16)edits.shift()}
    character=clone(next)
    showBook()
    notify(t('Caractère prêt à exporter.','Character ready to export.'))
    try {localStorage.setItem(library,JSON.stringify(character))}
    catch {notify(t('Stockage indisponible. Exportez les cinq réponses.','Local storage unavailable. Export all five.'))}
  }
  book('open').onclick=()=>{
    book('panel').open=true
    book('panel').scrollIntoView({block:'start'})
    book('panel').querySelector('summary').focus({preventScroll:true})
  }
  book('keep').onclick=()=>changeBook({...character,signatures:character.signatures.map(
    s=>s.event===score.event?score:s)})
  book('name').onchange=()=>changeBook({...character,name:book('name').value.trim()})
  book('undo').onclick=()=>{if(edits.length)changeBook(edits.pop(),true)}
  book('save').onclick=()=>save(character,'character')
  book('load').onclick=()=>load(data=>{
    if(!checkCharacter(data))throw Error()
    changeBook(data)
    notify(t('Cinq réponses importées. Vérifiez-les avant de les appliquer.','Five responses imported. Review them before applying.'))
  })
  book('example').onclick=()=>changeBook(exampleCharacter())
  showBook()
  let sending=false
  function availability(){
    const sample=current(), body=sample?.cue?.body, ok=canPlay()
    const blocked=score.gesture!=='still' && !body?.available
    book('apply').disabled=$('send').disabled=sending||!ok
    $('try').disabled=sending||!ok||blocked
    const hint=!sample?.live?t('Connexion en attente','Waiting for connection'):
      body?.held?t('Choisissez Debout dans Piloter pour reprendre.','Choose Stand up in Drive first.'):
      blocked?postureLabel(fr,body)+t(' · regard et son disponibles',' · eyes and sound available'):
      score.gesture==='still'?t('Regard et son uniquement','Eyes and sound only'):postureLabel(fr,body)
    if($('availability').textContent!==hint)$('availability').textContent=hint
  }
  async function apply(tryNow,all=false){
    halt()
    if(sending||!checkScore(score))return notify(hint)
    if(!canPlay())return notify(t('Revenez à l’arrêt et acquittez les alertes.','Stop and clear any alerts first.'))
    const saved=clone(all?character:score), request=previewId, profile=current().profile
    const allowed=()=>canPlay() && current().profile===profile &&
      (saved.gesture==='still'||current().cue?.body?.available)
    if(tryNow&&!allowed())return availability()
    sending=true;availability()
    try{
      await register(saved)
      if(!root.contains(stage))return
      if(all)return notify(saved.name+t(' · 5 réponses actives dans Piloter → Compagnon.',' · 5 active responses in Drive → Companion.'))
      if(tryNow && allowed() && !document.hidden && request===previewId){
        close()
        perform(saved.event)
        return
      }
      notify(t('Signature active dans Piloter → Compagnon.','Active signature in Drive → Companion.')+' '+events[social.indexOf(saved.event)])
    } catch {if(root.contains(stage))notify(t('Aucune confirmation du compagnon. Réessayez à l’arrêt.','No acknowledgement. Try again at rest.'))}
    finally {sending=false;if(root.contains(stage))availability()}
  }
  $('send').onclick=()=>apply(false)
  $('try').onclick=()=>apply(true)
  book('apply').onclick=()=>apply(false,true)
  sync();availability()
  const watch=setInterval(availability,160)
  return ()=>{previewId++;clearInterval(timer);clearInterval(watch);stopSound?.();if(audio)void audio.close()}
}
