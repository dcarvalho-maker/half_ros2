// A signature is data. No external media, URLs, speech or driving commands.
import {frameYeux} from './companion.js'

export const social=['hello','pack.wait','pack.reunited','pack.rest','done']
export const eventsFR=['Salut','Attente','Retrouvailles','Repos','Réussite']
export const eventsEN=['Hello','Waiting','Reunion','Rest','Success']

export const gestures={
  bow:['Saluer','Bow'], listen:['Tendre l’oreille','Listen'], wait:['Attendre','Wait'],
  play:['Inviter à jouer','Invite to play'], rest:['Se poser','Settle'],
  proud:['Se redresser','Stand tall'], still:['Rester immobile','Keep still']
}
export function withGesture(score,gesture) {
  const next={...score}
  if(gesture==='auto') {
    next.version='half.signature/1'
    delete next.gesture
  }else{
    next.version='half.signature/2'
    next.gesture=gesture
  }
  return next
}

// Only the matching event leaves the field, never the visitor's sentence.
export function phraseEvent(text) {
  const word=text.normalize('NFKC').trim().toLowerCase().replace(/[!.。 ]+$/u,'').trim()
  if(!word||[...text].length>80)return ''
  if(['stop','arrêt','arrete','arrête','halte','ferma','alto','stopp','止まれ'].includes(word))return 'Stop !'
  if(['debout','relève-toi','stand up','stand','alzati','levántate','aufstehen','立って'].includes(word))return 'Debout'
  if(['bonjour','hello','salut','ciao','hola','こんにちは','مرحبا','你好','olá'].includes(word))return 'hello'
  if(['attends-moi','attends','wait for me','wait'].includes(word))return 'pack.wait'
  if(['merci','thanks','gracias','grazie','شكرا','ありがとう'].includes(word))return 'pack.joined'
  if(['à demain','bonne nuit','boa noite','good night'].includes(word))return 'pack.rest'
  if(['on se retrouve','together again'].includes(word))return 'pack.reunited'
  return 'clarify'
}

export function postureLabel(fr,b) {
  const t=(a,c)=>fr?a:c
  if(!b)return t('En attente du modèle','Waiting for model')
  const swing=['v20b2','v20b4'].includes(b.profile)
  const why={
    alert:t('Alerte','Alert'),low:t('Batterie faible','Low battery'),busy:t('Opération en cours','Operation active'),
    slope:t('Pente','Slope'),fixed:t('Châssis fixe','Fixed deck'),brake:t('Freinage','Braking'),
    motion:t('Mouvement','In motion'),loaded:t('Charge ou module','Load or module'),cancelled:t('Geste interrompu','Gesture cancelled')
  }[b.reason]
  if(why)return (b.held?t('Arrêt maintenu','Stop held'):t('Geste suspendu','Gesture paused'))+' · '+why
  if(b.phase==='stopping')return t('À l’arrêt','Stopped')
  if(b.phase==='rising')return t('Retour au repos','Returning to neutral')
  if(b.phase==='lowering')return swing?t('Les bras s’ouvrent','Arms opening'):t('HALF se baisse','HALF crouches')
  if(b.phase==='down')return swing?t('Bras ouverts · en attente','Arms open · waiting'):t('Position basse · en attente','Low stance · waiting')
  if(b.phase==='gesture')return gestures[b.style]?.[fr?0:1]||t('Geste','Gesture')
  return t('À vide · gestes disponibles','Unloaded · gestures enabled')
}

const checkName=name=>typeof name==='string' && name.trim().length>0 && [...name].length<=36 &&
  !/[^\p{L}\p{M}\p{N}\p{P}\p{S} ]/u.test(name)

export function checkCharacter(c) {
  return !!c && typeof c==='object' && c.version==='half.character/1' &&
    Object.keys(c).sort().join(',')==='name,signatures,version' && checkName(c.name) &&
    Array.isArray(c.signatures) && c.signatures.length===social.length &&
    c.signatures.every(checkScore) && new Set(c.signatures.map(s=>s.event)).size===social.length
}

export function exampleCharacter(){
  const style=['bow','wait','play','rest','proud']
  const names=['Bonjour','À ton rythme','Bienvenue','À demain','Bravo']
  const signatures=social.map((e,i)=>({...withGesture(sampleScore(e),style[i]),name:names[i]}))
  return {version:'half.character/1',name:'Tempo',signatures}
}

export function checkScore(s) {
  const ok=Array.isArray, num=Number.isInteger
  return !!s && typeof s==='object' &&
    (s.version==='half.signature/1' && Object.keys(s).sort().join(',')==='event,frames,name,notes,tempo,version,wave' ||
      s.version==='half.signature/2' && Object.keys(s).sort().join(',')==='event,frames,gesture,name,notes,tempo,version,wave' &&
      typeof s.gesture==='string' && Object.hasOwn(gestures,s.gesture)) &&
    social.includes(s.event) &&
    checkName(s.name) &&
    num(s.tempo) && s.tempo>=60 && s.tempo<=160 && ['sine','triangle'].includes(s.wave) &&
    ok(s.notes) && s.notes.length===8 && s.notes.every(n=>num(n)&&(n===0||n>=48&&n<=84)) &&
    ok(s.frames) && s.frames.length===4 && s.frames.every(
      p=>ok(p)&&p.length===24&&p.every(v=>num(v)&&v>=0&&v<=4095))
}

export function poseFrom(id,time=.4) {
  const {G,D}=frameYeux(id,time)
  return [...G,...D].map(row=>row.reduce((v,lit)=>v*2+Number(!!lit),0))
}

export function sampleScore(event='pack.reunited') {
  const options={
    hello:['Nova',['pret','complice','oui','pret'],120,[62,69,0,74,0,0,69,0]],
    'pack.wait':['Tempo',['attentif','doute','attentif','veille'],76,[57,0,0,64,0,0,0,0]],
    'pack.reunited':['Bienvenue',['pret','joie','joie','joie'],112,[62,0,69,74,0,71,69,0]],
    'pack.rest':['Lune',['pret','veille','veille','veille'],68,[62,0,0,57,0,0,50,0]],
    done:['Bravo',['attentif','oui','synchro','joie'],128,[62,66,69,0,74,0,78,0]],
  }
  const [name,ids,tempo,notes]=options[event]
  const frames=ids.map((id,i)=>poseFrom(id,.15+i*.31))
  if(event==='pack.reunited') {
    const blink=[0,0,0,0,0,504,504,0,0,0,0,0]
    const smile=[0,0,0,240,504,924,1542,1026,0,0,0,0]
    const lift=[...smile.slice(1),0]
    frames.splice(0,4,...[blink,smile,lift,smile].map(x=>[...x,...x]))
  }
  return {version:'half.signature/1',name,event,frames,tempo,wave:'sine',notes}
}

export function pixels(frame) {
  const grid=frame.map(row=>Array.from({length:12},(_,i)=>!!(row & (1<<(11-i)))))
  return {G:grid.slice(0,12),D:grid.slice(12),lum:1,teinte:'#eef6ff'}
}

export function cueFrame(cue,time) {
  // The simulated clock is shared by eyes and posture. Stand-alone previews
  // and idle blinking use the local time supplied by the renderer.
  if(cue?.duration_s>0 && Number.isFinite(cue.elapsed_s))time=cue.elapsed_s
  const s=cue?.signature
  if(s&&checkScore(s)&&s.event===cue.event) {
    return pixels(s.frames[Math.max(0,Math.min(3,Math.floor(time*s.tempo/60)))])
  }
  return frameYeux(cue?.eyes || 'pret',time)
}

// Use a short gain envelope and a fixed, quiet ceiling. Return a stop handle
// so alerts immediately cancel queued notes as well as the current one.
export function playScore(ctx,score) {
  if(!ctx||!checkScore(score))return ()=>{}
  const dt=30/score.tempo, start=ctx.currentTime+.025
  const bus=ctx.createGain()
  bus.gain.value=.14
  bus.connect(ctx.destination)
  const tones=[]
  score.notes.forEach((n,i)=>{
    if(!n)return
    const when=start+i*dt
    const tone=ctx.createOscillator(), gain=ctx.createGain()
    tone.type=score.wave
    tone.frequency.value=440*2**((n-69)/12)
    gain.gain.setValueAtTime(0,when)
    gain.gain.linearRampToValueAtTime(.65,when+.018)
    gain.gain.exponentialRampToValueAtTime(.001,when+dt*.94)
    tone.connect(gain).connect(bus)
    tone.start(when);tone.stop(when+dt)
    tones.push(tone)
  })
  const stop=()=>{bus.disconnect();for(const tone of tones){try{tone.stop()}catch{ /* ended */ }}}
  const release=setTimeout(()=>bus.disconnect(),(8*dt+.1)*1000)
  return ()=>{clearTimeout(release);stop()}
}

// This helper prepares a plain-text brief locally. Only the built-in example
// is included. The artist chooses whether to share it with anyone.
export function creativeBrief(fr,event) {
  const example=sampleScore(event)
  return [
    fr?'Imagine un personnage pour HALF, compagnon mobile qui s’exprime sans parler.':
      'Imagine a character for HALF, a mobile companion that communicates without speech.',
    fr?'Intention à personnaliser — un geste tendre et discret. Garde un silence pour laisser l’autre répondre.':
      'Intent to customise — a warm, understated gesture. Leave a rest for the other to reply.',
    fr?'Rends uniquement un objet JSON valide. Conserve les sept champs, la version et le même événement.':
      'Return one valid JSON object only. Keep the seven keys, version and event unchanged.',
    fr?'Nom imprimable de 1 à 36 caractères. Tempo entier de 60 à 160 BPM. Timbre sine ou triangle.':
      'Printable name, 1–36 characters. Integer tempo from 60 to 160 BPM. Use sine or triangle.',
    fr?'Quatre poses de 24 entiers chacune. Les 12 premiers codent les lignes de l’œil gauche, puis les 12 de l’œil droit.':
      'Four poses with 24 integers each. First 12 rows for the left eye, then 12 rows for the right eye.',
    fr?'Une ligne de 12 pixels correspond à un entier de 0 à 4095. Le bit 11 est à gauche, le bit 0 à droite.':
      'Each 12-pixel row is an integer from 0 to 4095. Bit 11 is on the left, bit 0 on the right.',
    fr?'Huit croches au total, deux par pose. Entiers MIDI de 48 à 84 ou 0 pour un silence.':
      'Eight eighth notes in total, two per pose. Integer MIDI 48–84 or 0 for a rest.',
    fr?'Évite toute alerte, signal de freinage ou instruction de mouvement. Réponds sans code, liens ou champs supplémentaires.':
      'Avoid warnings, brake signals or motion instructions. Exclude code, links and extra fields.',
    JSON.stringify(example),
  ].join('\n')
}
