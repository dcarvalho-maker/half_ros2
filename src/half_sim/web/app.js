import {fr,t,localise,translate} from './locale.js'
import * as T from './three.module.js'
import {jouerSon, YEUX} from './companion.js'
import {cueFrame,playScore,phraseEvent,postureLabel} from './scores.js'
import {createWorkshop,sections} from './workshop.js'
import {mountDisplays,room} from './sight.js'
import {laboratory} from './lab.js'
import {trayView} from './tray.js'
import {gravityMarker} from './gravity.js'

const $ = id => document.getElementById(id)
const {current, models, plate, equipment, devices} = await fetch('/profiles').then(r=>r.json()).then(localise)
const input = (...command) => fetch('/input', {
  method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(command)
})
const container = $('stage'), scene = new T.Scene()
const tray = trayView(scene,equipment)
const gravity = gravityMarker(T,scene)
const renderer = new T.WebGLRenderer({antialias:true,alpha:true})
renderer.setPixelRatio(Math.min(devicePixelRatio,2))
renderer.shadowMap.enabled=true
renderer.shadowMap.type=T.PCFSoftShadowMap
container.append(renderer.domElement)
const camera = new T.PerspectiveCamera(36,1,.02,120)
camera.up.set(0,0,1)
scene.add(new T.HemisphereLight(0xfffaff,0x829294,1.8))
const lamp = new T.DirectionalLight(0xfff4dd,2.4)
lamp.position.set(3,-3,6)
lamp.castShadow = true
lamp.shadow.mapSize.set(2048,2048)
Object.assign(lamp.shadow.camera,{left:-4,right:4,bottom:-4,top:4})
lamp.shadow.bias=-.0002
scene.add(lamp)
const edge = new T.DirectionalLight(0xbdeaff,2.3)
edge.position.set(-2,3,2)
scene.add(edge)
const ground = new T.Mesh(new T.PlaneGeometry(34,34),new T.ShadowMaterial({opacity:.46}))
ground.receiveShadow=true
scene.add(ground)
const grid = new T.GridHelper(34,68,0x789592,0x7e9798)
grid.rotation.x=Math.PI/2
grid.material.transparent=true
grid.material.opacity=.19
scene.add(grid)
let angles=[-.94,.54], zoom=1, active, robot, joints={}, state={}, sound, sequence, held, drag
const world=room(T,scene)
let displays, onboard='', cueStart=0, cancelSong, received=0
const caption=key=>({v20:t('4 roues','4 wheels'),v33:t('3 roues','3 wheels'),v33base:t('3 roues · base nue','3 wheels · bare base'),v20b4:t('4 bras','4 arms'),v20b2:t('4 bras · base nue','4 arms · bare base')}[key]||models[key].name)
const targets = new T.Vector3()
const v = str => str.split(' ').map(Number)
function build(key){
  if (robot) {
    scene.remove(robot)
    robot.traverse(m=>{m.geometry?.dispose();m.material?.map?.dispose();m.material?.dispose()})
  }
  active=key
  const p=models[key], xml=new DOMParser().parseFromString(p.xml,'application/xml')
  const groups={}, paints={}
  joints={}
  for(const mat of xml.querySelectorAll('robot > material')){
    const [r,g,b]=v(mat.firstElementChild.getAttribute('rgba'))
    paints[mat.getAttribute('name')] = new T.Color().setRGB(r,g,b,T.SRGBColorSpace)
  }
  for(const link of xml.querySelectorAll('robot > link')){
    const name=link.getAttribute('name'), group=groups[name]=new T.Group()
    group.name=name
    for(const shape of link.querySelectorAll('visual')){
      const geom=shape.querySelector('geometry').firstElementChild, origin=shape.querySelector('origin')
      const mesh=geom.tagName==='mesh' ? new T.BufferGeometry() :
        geom.tagName==='box' ? new T.BoxGeometry(...v(geom.getAttribute('size'))) :
        new T.CylinderGeometry(+geom.getAttribute('radius'),+geom.getAttribute('radius'),+geom.getAttribute('length'),64).rotateX(Math.PI/2)
      if(geom.tagName==='mesh'){
        mesh.setAttribute('position',new T.Float32BufferAttribute(plate.flat(2),3))
        mesh.scale(...v(geom.getAttribute('scale')))
        mesh.computeVertexNormals()
      }
      const paint=shape.querySelector('material').getAttribute('name')
      const obj=new T.Mesh(mesh,new T.MeshStandardMaterial({color:paints[paint],roughness:paint==='tire'?.93:.48,metalness:['gold','steel','alloy'].includes(paint)?.38:.07}))
      obj.material.name=paint
      obj.position.set(...v(origin.getAttribute('xyz')))
      obj.rotation.set(...v(origin.getAttribute('rpy')),'ZYX')
      obj.castShadow=true
      obj.receiveShadow=true
      group.add(obj)
    }
  }
  for(const j of xml.querySelectorAll('robot > joint')){
    const child=groups[j.querySelector('child').getAttribute('link')]
    groups[j.querySelector('parent').getAttribute('link')].add(child)
    child.position.set(...v(j.querySelector('origin').getAttribute('xyz')))
    const axis=j.querySelector('axis')
    if(axis) joints[j.getAttribute('name')]={child,axis:new T.Vector3(...v(axis.getAttribute('xyz'))),type:j.getAttribute('type'),source:j.querySelector('mimic')?.getAttribute('joint')}
  }
  robot=groups.base_link
  if(key===current&&key==='v20')tray.attach(robot)
  for(const end of ['A','B']){
    const c=document.createElement('canvas')
    c.width=c.height=160
    const ctx=c.getContext('2d')
    ctx.fillStyle='#c1b7ff';ctx.font='600 80px sans-serif';ctx.textAlign='center';ctx.fillText(end,80,110)
    const tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace
    const tag=new T.Sprite(new T.SpriteMaterial({map:tex,transparent:true,depthTest:false,depthWrite:false}))
    tag.position.set((end==='A'?-1:1)*(p.span/2+p.radius+.29),0,.19)
    tag.renderOrder=10;tag.scale.setScalar(.38);robot.add(tag)
  }
  displays=mountDisplays(T,robot)
  scene.add(robot)
  $('model').value=key
  $('meta').textContent='HALF   /   '+p.family
  $('title').textContent=caption(key)
  document.querySelectorAll('[data-camera]').forEach(b=>b.hidden=key!==current)
  $('spec').textContent=(p.wheels===4?'Pivots ':t('Essieux ','Axles '))+Math.round(p.span*1000)+' mm · Ø '+Math.round(p.radius*2000)+' mm · '+(p.upper==='none'?t('base nue','bare base'):p.upper)
  $('spec').dataset.base=$('spec').textContent
  $('lab').hidden=key!==current
  $('liveBar').hidden=key!==current
  $('trayTitle').hidden=key!==current
  $('preview').hidden=key===current
  $('launch').textContent='ros2 launch half_sim sim.launch.py web:=true profile:='+key
  $('lift').min=p.lift[0]*1000;$('lift').max=p.lift[1]*1000;$('lift').disabled=p.lift[0]===p.lift[1]
  document.querySelectorAll('[data-cmd]').forEach(el=>{
    if(!el.dataset.orig)el.dataset.orig=el.dataset.cmd
    el.dataset.cmd=el.dataset.orig
    let [x,y,w]=v(el.dataset.cmd.replaceAll(',',' '))
    if(p.family==='swing4'&&y){
      x=0;el.dataset.cmd=[x,y,w].join(',')
    }
    if(y)el.textContent=p.family==='swing4'?(y>0?t('← Latéral','← Side'):t('Latéral →','Side →')):(y>0?t('↖ Crabe','↖ Crab'):t('Crabe ↗','Crab ↗'))
    el.disabled=(p.wheels===3&&(!!y||!x)) || (p.family==='swing4'&&!!x&&(!!y||!!w)) || (key==='v34'&&(!x||!!y))
    el.dataset.available=String(!el.disabled)
  })
  $('arms').hidden=!Object.keys(p.arms).length
  $('orbit').click()
  if(key===current)lab.select('pilot')
}
for(const [id,p] of Object.entries(models)) $('model').add(new Option(caption(id)+(id===current?'  • ROS':''),id))
$('model').onchange=e=>{release();build(e.target.value)}
$('back').onclick=()=>build(current)
function selectCamera(end=''){
  onboard=end
  for(const el of document.querySelectorAll('[data-camera]'))el.setAttribute('aria-pressed',String(el.dataset.camera===end))
  container.parentElement.classList.toggle('onboard',!!end)
  $('cameraInfo').hidden=!end
}
for(const el of document.querySelectorAll('[data-camera]')){
  el.onclick=()=>{
    if(active!==current)return
    if(el.dataset.camera===onboard){$('orbit').click();return}
    $('cones').setAttribute('aria-pressed','false')
    inspectArms(false);selectCamera(el.dataset.camera)
  }
}
for(const [id,az,el,z] of [['orbit',-.94,.54,1],['top',-1.57,1.57,1],['side',-Math.PI/2,.12,1],['detail',-1.32,.19,.42]]){
  $(id).onclick=()=>{
    selectCamera()
    $('cones').setAttribute('aria-pressed','false')
    inspectArms(false)
    angles=[az,el];zoom=z
    const p=models[active]
    if(p.upper==='cabin'&&id!=='detail')zoom*=1.33
    targets.set(0,0,p.upper==='cabin'?1.04:['tools','cabin','mail','bag','big_bag'].includes(p.upper)?.62:p.radius+.05)
    if(id==='detail')targets.set(-p.span/2,-p.width/2,p.radius)
  }
}
const mm=(x,d=1)=>(x*1000).toFixed(d).replace('.',fr?',':'.')
function inspectArms(show){
  const a=models[active].arms
  $('arms').setAttribute('aria-pressed',String(show))
  $('measure').hidden=!show
  robot.traverse(m=>{
    if(!m.isMesh)return
    const name=m.parent.name
    const skin=name==='deck'||name.startsWith('socket_')||name.startsWith('upper_')
    const wheel=name.endsWith('_wheel')
    if(!skin&&!wheel)return
    m.material.opacity=show ? (wheel ? .21 : .08) : 1
    m.visible=!show||(!wheel||m.material.name==='tire')
    m.material.needsUpdate=true
    m.material.transparent=show
    m.material.depthWrite=!show
    m.castShadow=!show
  })
  if(!show)return
  $('study').hidden=!a.length
  if(a.length){
    $('nominal').click()
    actualArm()
  } else $('actual').textContent=a.swing?t('Pivot → roue  ','Pivot → wheel  ')+mm(a.swing,0)+' mm':
    (a.front?t('Bras A  ','Arm A  ')+mm(a.front,0)+' mm':t('A · Fusées fixes','A · Fixed spindles'))+t(' · Chasse B  ',' · Trail B  ')+mm(a.trail,0)+' mm'
}
function actualArm(){
  const a=models[active].arms
  if(!a.length||$('measure').hidden)return
  const q=active===current?(shownJoints().ag_suspension||0):0
  $('actual').textContent=t('Entraxe ','Length ')+mm(a.length)+' mm · Angle '+(q*180/Math.PI).toFixed(1).replace('.',fr?',':'.')+t('° · Portée au sol ','° · Ground reach ')+mm(a.reach*Math.cos(q)+a.dz*Math.sin(q))+t(' mm · Déport ',' mm · Offset ')+mm(a.offset,0)+' mm'
}
$('arms').onclick=()=>{
  selectCamera()
  $('cones').setAttribute('aria-pressed','false')
  if(!$('measure').hidden){$('orbit').click();return}
  angles=[-1.11,.68];zoom=1.07
  targets.set(0,0,models[active].radius)
  inspectArms(true)
  lab.select('pilot')
}
$('length').oninput=()=>{
  const a=models[active].arms
  const length=+$('length').value/1000
  const reach=Math.sqrt(length*length-a.dz*a.dz)
  const [lo,hi]=a.limits.map(q=>a.dz*(1-Math.cos(q))+reach*Math.sin(q))
  const k=490, cx=27, cy=137
  const xy=q=>[cx+k*(reach*Math.cos(q)+a.dz*Math.sin(q)),cy+k*(reach*Math.sin(q)-a.dz*Math.cos(q))]
  const [x0,y0]=xy(a.limits[0]), [x1,y1]=xy(a.limits[1])
  $('arc').setAttribute('d',`M${x0} ${y0} A${length*k} ${length*k} 0 0 1 ${x1} ${y1}`)
  $('sweep').setAttribute('d',`M${x0} ${y0} L${cx} ${cy} L${x1} ${y1} M${x0} ${y0} H270 V${y1} H${x1}`)
  $('arm_line').setAttribute('d','M27 137 L'+xy(0).join(' '))
  $('arm_mm').textContent=mm(length)+' mm'
  $('stroke').textContent=t('Bas ','Low ')+mm(lo)+t(' mm · Haut +',' mm · High +')+mm(hi)+t(' mm · Course ',' mm · Travel ')+mm(hi-lo)+' mm'
}
$('nominal').onclick=()=>{
  $('length').value=models[active].arms.length*1000
  $('length').oninput()
}
new ResizeObserver(()=>{
  const {clientWidth:w,clientHeight:h}=container
  renderer.setSize(w,h)
  camera.aspect=w/h;camera.updateProjectionMatrix()
}).observe(container)
container.onpointerdown=e=>{container.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,...angles]}
container.onpointermove=e=>{if(drag)angles=[drag[2]-(e.clientX-drag[0])*.009,Math.max(.04,Math.min(1.57,drag[3]+(e.clientY-drag[1])*.009))]}
container.onlostpointercapture=()=>drag=null
container.onwheel=e=>{e.preventDefault();zoom=Math.max(.31,Math.min(4,zoom*Math.exp(e.deltaY*.001)))}
function release(){
  if(held){clearInterval(held);held=null;input('drive',0,0,0)}
  document.querySelectorAll('.on').forEach(el=>el.classList.remove('on'))
}
function inspect(show){
  if(!show){$('orbit').click();return}
  inspectArms(false)
  selectCamera()
  $('cones').setAttribute('aria-pressed','true')
  angles=[-.94,.37];zoom=1.16
  targets.set(0,0,1.04)
}
for(const b of document.querySelectorAll('[data-cmd]')){
  function press(){
    release()
    b.classList.add('on')
    const send=()=>input('drive',...b.dataset.cmd.split(',').map(Number))
    send();held=setInterval(send,95)
  }
  b.onpointerdown=e=>{b.setPointerCapture(e.pointerId);press()}
  b.onlostpointercapture=b.onpointercancel=b.onpointerup=b.onblur=release
  b.onkeydown=e=>{if([' ','Enter'].includes(e.key)&&!e.repeat)press()}
  b.onkeyup=release
}
window.onblur=release
document.onvisibilitychange=release
const lab=laboratory({current,equipment,devices,input,release,inspect})
function shownJoints(){
  const b=state.cue?.body
  return state.live&&performance.now()-received<600&&b?.profile===current&&b.active?b.joints:state.joints||{}
}
function say(key){
  if(key==='Stop !')release()
  if(key && active===current && state.live && performance.now()-received<600)void input('cue',key)
}
function attitude(){
  const body=state.cue?.body
  const live=state.live&&active===current&&performance.now()-received<600
  const status=live?postureLabel(fr,body):t('État inconnu','State unknown')
  const space=body?.active && models[current].family!=='swing4'?' · Pose '+Math.round(body.lift_m*1000)+' mm':''
  if($('posture').textContent!==status)$('posture').textContent=status
  $('posture').dataset.phase=live?body?.phase||'neutral':'offline'
  $('emotion').dataset.offset=live?space:''
  for(const b of document.querySelectorAll('[data-cue]'))b.disabled=!live||!!body?.held
  for(const b of document.querySelectorAll('[data-phrase]'))b.disabled=!live||(b.dataset.phrase==='Debout'&&!body?.held)
  $('phrase').disabled=!live
}
const workshop=createWorkshop({
  fr,
  current:()=>({...state,profile:current,live:!!state.live&&performance.now()-received<950,
    moving:state.speed?.some(n=>Math.abs(n)>.001)}),
  stop:()=>$('stop').click(),
  calculate:async request=>{
    const r=await fetch('/study',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(request),signal:AbortSignal.timeout(5000)})
    if(!r.ok)throw Error('Bad trial')
    return r.json()
  },
  perform:key=>{
    lab.select('pilot')
    $('orbit').click()
    $('emotion').scrollIntoView({block:'nearest'})
    say(key)
  },
  register:async score=>{
    const reply=state.artist?.reply
    if(!(await input('signature',score)).ok)throw Error('Invalid signature')
    for(let i=0;i<25;i++){
      await new Promise(done=>setTimeout(done,90))
      const ack=state.artist
      if(ack && ack.reply!==reply && ack.event===(score.event||'character') && ack.name===score.name && ack.accepted)return ack
    }
    throw Error('No acknowledgement')
  }
})
let requested=new URL(location.href).searchParams.get('workshop')
for(const b of document.querySelectorAll('[data-workshop]'))b.onclick=()=>{
  release()
  if(active!==current)build(current)
  workshop.open(b.dataset.workshop)
}
$('reset').onclick=()=>{release();input('reset')}
$('lift').oninput=e=>input('lift',+e.target.value/1000)
$('sound').onclick=async()=>{
  if(sound){await sound.close();sound=null}
  else {sound=new AudioContext();await sound.resume();jouerSon(sound,'tic',sound.destination,.27)}
  $('sound').textContent=sound?t('Couper le son','Mute'):t('Activer le son','Enable sound')
}
for(const b of document.querySelectorAll('[data-cue],[data-phrase]')) b.onclick=()=>say(b.dataset.cue||b.dataset.phrase)
$('words').onsubmit=e=>{
  e.preventDefault()
  say(phraseEvent($('phrase').value))
  $('phrase').value=''
}
const eyes=$('eyes').getContext('2d')
function drawEyes(t){
  const cue=state.cue
  if(!cue)return
  const frame=cueFrame(cue,Math.max(0,t-cueStart))
  eyes.clearRect(0,0,186,76)
  for(const [k,g] of [frame.G,frame.D].entries())g.forEach((row,j)=>row.forEach((on,i)=>{
    eyes.fillStyle=on?frame.teinte:'#273332';eyes.globalAlpha=on?frame.lum:1
    eyes.beginPath();eyes.arc(5+i*6+k*108,5+j*6,2.24,0,Math.PI*2);eyes.fill()
  }))
  $('emotion').textContent=(cue.signature?.name||(cue.event==='idle'&&cue.character)||translate(YEUX[cue.eyes].nom))+' · '+cue.lead
}
function frame(timestamp){
  if(document.querySelector('.half-workshop[open]')){
    setTimeout(()=>requestAnimationFrame(frame),100)
    return
  }
  const p=models[active], [az,el]=angles
  const direct=active===current
  const exploded=$('cones').getAttribute('aria-pressed')==='true'
  const carrying=direct&&state.upper?.tray&&!exploded&&$('measure').hidden&&zoom>=.9
  const r=Math.max(p.span+2*p.radius,1.95)*1.78*zoom*(carrying?1.13:1)/Math.min(1,camera.aspect*.90)
  const centre=targets.clone()
  if(carrying)centre.z=.76
  camera.position.set(r*Math.cos(el)*Math.cos(az),r*Math.cos(el)*Math.sin(az),r*Math.sin(el)).add(centre)
  camera.lookAt(centre)
  const [x,y,a]=direct&&state.pose||[0,0,0]
  grid.position.set(-x,-y,0);robot.rotation.z=a
  tray.update(direct?state.upper:null,[x,y],exploded,!$('measure').hidden)
  gravity(state.upper,a,direct&&state.live&&performance.now()-received<600&&!exploded&&!onboard&&$('measure').hidden)
  const displayed=direct?shownJoints():{}
  for(const [name,j] of Object.entries(joints)){
    const pos=displayed[j.source||name]||0
    if(j.type==='prismatic')j.child.position.z=pos
    else j.child.quaternion.setFromAxisAngle(j.axis,pos)
  }
  displays.draw(direct?state:null,!$('measure').hidden,!!onboard)
  displays.view(camera,world,onboard,state)
  if(onboard){
    const age=Math.max(0,performance.now()-received)+(state.state_age_s||0)*1000
    const stale=!state.live||age>600
    $('cameraInfo').textContent=t('Vue simulée ','Virtual view ')+onboard+' · '+(stale?t('Flux interrompu · état inconnu','Stream interrupted · state unknown'):
      'Pose '+Math.round(age)+' ms · '+(state.cue?.lead||'—')+t(' en tête',' leading'))
    container.classList.toggle('stale',stale)
  }else container.classList.remove('stale')
  renderer.render(scene,camera)
  if(direct)drawEyes(timestamp/1000)
  requestAnimationFrame(frame)
}
async function poll(){
  try{
    state=await fetch('/state',{signal:AbortSignal.timeout(900)}).then(r=>r.json())
    if(!state.live||!state.pose||!state.speed)throw Error()
    received=performance.now()
    if(requested){if(sections.includes(requested))workshop.open(requested);requested=null}
    const live=active===current
    $('live').textContent=live?t('Simulation en direct','Live simulation'):t('Aperçu URDF','URDF preview')
    if(live){lab.update(state);attitude()}
    $('pose').textContent=live?'X '+state.pose[0].toFixed(2)+'   Y '+state.pose[1].toFixed(2)+' m':''
    $('speed').textContent=(3.6*Math.hypot(...state.speed.slice(0,2))).toFixed(1)+' km/h'
    const end=onboard||state.cue?.lead||'B'
    $('range').textContent=!live?'':'Lidar '+end+' · '+(state.scan&&state.scan_age_s<.35?
      state.scan[end==='A'?0:180].toFixed(2)+t(' m · centre',' m · centre'):t('mesure indisponible','reading unavailable'))
    actualArm()
    $('mm').textContent=Math.round((state.joints?.deck_lift||0)*1000)+' mm'
    if(state.cue&&sequence!==state.cue.seq){
      cancelSong?.();cueStart=performance.now()/1000
      if(sound&&live&&state.cue.signature)cancelSong=playScore(sound,state.cue.signature)
      else if(sound&&live&&state.cue.sound)jouerSon(sound,state.cue.sound,sound.destination,.33)
      sequence=state.cue.seq
    }
  }catch(err){state.live=false;cancelSong?.();release();attitude();$('live').textContent=t('Hors connexion','Offline');if(err instanceof TypeError)console.warn(err)}
  setTimeout(poll,state.cue?.body?.active||state.status==='moving'?28:65)
}
build(current);requestAnimationFrame(frame);poll()
