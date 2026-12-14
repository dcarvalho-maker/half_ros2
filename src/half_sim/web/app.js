import * as T from './three.module.js'
import {frameYeux, jouerSon, YEUX, SONS} from './companion.js'

const $ = id => document.getElementById(id)
const {current, models} = await fetch('/profiles').then(r=>r.json())
const input = (...command) => fetch('/input', {
  method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(command)
})
const container = $('stage'), scene = new T.Scene()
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
      const mesh=geom.tagName==='box' ? new T.BoxGeometry(...v(geom.getAttribute('size'))) :
        new T.CylinderGeometry(+geom.getAttribute('radius'),+geom.getAttribute('radius'),+geom.getAttribute('length'),64).rotateX(Math.PI/2)
      const paint=shape.querySelector('material').getAttribute('name')
      const obj=new T.Mesh(mesh,new T.MeshStandardMaterial({color:paints[paint],roughness:paint==='tire'?.93:.48,metalness:['gold','steel','alloy'].includes(paint)?.38:.07}))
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
    if(axis) joints[j.getAttribute('name')]={child,axis:new T.Vector3(...v(axis.getAttribute('xyz'))),type:j.getAttribute('type')}
  }
  robot=groups.base_link
  for(const end of ['A','B']){
    const c=document.createElement('canvas')
    c.width=c.height=160
    const ctx=c.getContext('2d')
    ctx.fillStyle='#ffcb7c';ctx.font='600 80px sans-serif';ctx.textAlign='center';ctx.fillText(end,80,110)
    const tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace
    const tag=new T.Sprite(new T.SpriteMaterial({map:tex,transparent:true,depthTest:false,depthWrite:false}))
    tag.position.set((end==='A'?-1:1)*(p.span/2+p.radius+.29),0,.19)
    tag.renderOrder=10;tag.scale.setScalar(.38);robot.add(tag)
  }
  scene.add(robot)
  $('model').value=key
  $('meta').textContent=key.toUpperCase()+'   /   '+p.wheels+' roues   /   '+p.family
  $('title').textContent=p.name.split(' · ')[0]
  $('spec').textContent=(p.wheels===4?'Pivots ':'Essieux ')+Math.round(p.span*1000)+' mm · Ø '+Math.round(p.radius*2000)+' mm · '+(p.upper==='none'?'base nue':p.upper)
  $('pilot').hidden=key!==current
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
    if(y)el.textContent=p.family==='swing4'?(y>0?'← Latéral':'Latéral →'):(y>0?'↖ Crabe':'Crabe ↗')
    el.disabled=(p.wheels===3&&(!!y||!x)) || (p.family==='swing4'&&!!x&&(!!y||!!w)) || (key==='v34'&&(!x||!!y))
  })
  $('orbit').click()
}
for(const [id,p] of Object.entries(models)) $('model').add(new Option(id.toUpperCase()+'  ·  '+p.name+(id===current?'  • ROS':''),id))
$('model').onchange=e=>{release();build(e.target.value)}
$('back').onclick=()=>build(current)
for(const [id,az,el,z] of [['orbit',-.94,.54,1],['top',-1.57,1.57,1],['side',-Math.PI/2,.12,1],['detail',-1.32,.19,.42]]){
  $(id).onclick=()=>{
    angles=[az,el];zoom=z
    const p=models[active]
    if(p.upper==='cabin'&&id!=='detail')zoom*=1.33
    targets.set(0,0,p.upper==='cabin'?1.04:['tools','cabin','mail','bag','big_bag'].includes(p.upper)?.62:p.radius+.05)
    if(id==='detail')targets.set(-p.span/2,-p.width/2,p.radius)
  }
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
$('stop').onclick=()=>{release();input('drive',0,0,0)}
$('reset').onclick=()=>{release();input('reset')}
$('lift').oninput=e=>input('lift',+e.target.value/1000)
$('sound').onclick=async()=>{
  if(sound){await sound.close();sound=null}
  else {sound=new AudioContext();await sound.resume();jouerSon(sound,'tic',sound.destination,.27)}
  $('sound').textContent=sound?'Couper le son':'Activer le son'
}
for(const b of document.querySelectorAll('[data-cue]')) b.onclick=()=>input('cue',b.dataset.cue)
const eyes=$('eyes').getContext('2d')
function drawEyes(t){
  const cue=state.cue
  if(!cue)return
  const frame=frameYeux(cue.eyes,t)
  eyes.clearRect(0,0,186,76)
  for(const [k,g] of [frame.G,frame.D].entries())g.forEach((row,j)=>row.forEach((on,i)=>{
    eyes.fillStyle=on?frame.teinte:'#273332';eyes.globalAlpha=on?frame.lum:1
    eyes.beginPath();eyes.arc(5+i*6+k*108,5+j*6,2.24,0,Math.PI*2);eyes.fill()
  }))
  $('emotion').textContent=YEUX[cue.eyes].nom+' · '+cue.lead
}
function frame(t){
  const p=models[active], [az,el]=angles
  const direct=active===current
  const r=Math.max(p.span+2*p.radius,1.95)*1.78*zoom/Math.min(1,camera.aspect*.90)
  camera.position.set(r*Math.cos(el)*Math.cos(az),r*Math.cos(el)*Math.sin(az),r*Math.sin(el)).add(targets)
  camera.lookAt(targets)
  const [x,y,a]=direct&&state.pose||[0,0,0]
  grid.position.set(-x,-y,0);robot.rotation.z=a
  for(const [name,j] of Object.entries(joints)){
    const pos=direct&&state.joints?.[name]||0
    if(j.type==='prismatic')j.child.position.z=pos
    else j.child.quaternion.setFromAxisAngle(j.axis,pos)
  }
  renderer.render(scene,camera)
  if(direct)drawEyes(t/1000)
  requestAnimationFrame(frame)
}
async function poll(){
  try{
    state=await fetch('/state',{signal:AbortSignal.timeout(900)}).then(r=>r.json())
    if(!state.live)throw Error()
    const live=active===current
    $('live').textContent=live?'Simulation en direct':'Aperçu URDF'
    $('state').textContent=state.status
    $('pose').textContent=live?'X '+state.pose[0].toFixed(2)+'   Y '+state.pose[1].toFixed(2)+' m':''
    $('speed').textContent=(3.6*Math.hypot(...state.speed.slice(0,2))).toFixed(1)+' km/h'
    $('range').textContent=live&&state.scan?'Lidar B  '+state.scan[180].toFixed(2)+' m':''
    $('mm').textContent=Math.round((state.joints?.deck_lift||0)*1000)+' mm'
    if(state.cue&&sequence!==state.cue.seq){
      if(sound&&live&&state.cue.sound)jouerSon(sound,state.cue.sound,sound.destination,.33)
      sequence=state.cue.seq
    }
  }catch{release();$('live').textContent='Hors connexion'}
  setTimeout(poll,65)
}
build(current);requestAnimationFrame(frame);poll()
