import * as T from './three.module.js'
import {frameYeux, jouerSon, YEUX, SONS} from './companion.js'
import {laboratory} from './lab.js'
import {trayView} from './tray.js'

const $ = id => document.getElementById(id)
const {current, models, plate, equipment, devices} = await fetch('/profiles').then(r=>r.json())
const input = (...command) => fetch('/input', {
  method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(command)
})
const container = $('stage'), scene = new T.Scene()
const tray = trayView(scene,equipment)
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
    if(y)el.textContent=p.family==='swing4'?(y>0?'← Latéral':'Latéral →'):(y>0?'↖ Crabe':'Crabe ↗')
    el.disabled=(p.wheels===3&&(!!y||!x)) || (p.family==='swing4'&&!!x&&(!!y||!!w)) || (key==='v34'&&(!x||!!y))
    el.dataset.available=String(!el.disabled)
  })
  $('arms').hidden=!Object.keys(p.arms).length
  $('orbit').click()
  if(key===current)lab.select('pilot')
}
for(const [id,p] of Object.entries(models)) $('model').add(new Option(id.toUpperCase()+'  ·  '+p.name+(id===current?'  • ROS':''),id))
$('model').onchange=e=>{release();build(e.target.value)}
$('back').onclick=()=>build(current)
for(const [id,az,el,z] of [['orbit',-.94,.54,1],['top',-1.57,1.57,1],['side',-Math.PI/2,.12,1],['detail',-1.32,.19,.42]]){
  $(id).onclick=()=>{
    $('cones').setAttribute('aria-pressed','false')
    inspectArms(false)
    angles=[az,el];zoom=z
    const p=models[active]
    if(p.upper==='cabin'&&id!=='detail')zoom*=1.33
    targets.set(0,0,p.upper==='cabin'?1.04:['tools','cabin','mail','bag','big_bag'].includes(p.upper)?.62:p.radius+.05)
    if(id==='detail')targets.set(-p.span/2,-p.width/2,p.radius)
  }
}
const mm=(x,d=1)=>(x*1000).toFixed(d).replace('.',',')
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
  } else $('actual').textContent=a.swing?'Pivot → roue  '+mm(a.swing,0)+' mm':
    (a.front?'Bras A  '+mm(a.front,0)+' mm':'A · Fusées fixes')+' · Chasse B  '+mm(a.trail,0)+' mm'
}
function actualArm(){
  const a=models[active].arms
  if(!a.length||$('measure').hidden)return
  const q=(active===current&&state.joints?.ag_suspension)||0
  $('actual').textContent='Entraxe '+mm(a.length)+' mm · Angle '+(q*180/Math.PI).toFixed(1).replace('.',',')+'° · Portée au sol '+mm(a.reach*Math.cos(q)+a.dz*Math.sin(q))+' mm · Déport '+mm(a.offset,0)+' mm'
}
$('arms').onclick=()=>{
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
  $('stroke').textContent='Bas '+mm(lo)+' mm · Haut +'+mm(hi)+' mm · Course '+mm(hi-lo)+' mm'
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
  for(const [name,j] of Object.entries(joints)){
    const pos=direct&&state.joints?.[j.source||name]||0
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
    if(live)lab.update(state)
    $('pose').textContent=live?'X '+state.pose[0].toFixed(2)+'   Y '+state.pose[1].toFixed(2)+' m':''
    $('speed').textContent=(3.6*Math.hypot(...state.speed.slice(0,2))).toFixed(1)+' km/h'
    $('range').textContent=live&&state.scan?'Lidar B  '+state.scan[180].toFixed(2)+' m':''
    actualArm()
    $('mm').textContent=Math.round((state.joints?.deck_lift||0)*1000)+' mm'
    if(state.cue&&sequence!==state.cue.seq){
      if(sound&&live&&state.cue.sound)jouerSon(sound,state.cue.sound,sound.destination,.33)
      sequence=state.cue.seq
    }
  }catch(err){release();$('live').textContent='Hors connexion';if(err instanceof TypeError)console.warn(err)}
  setTimeout(poll,65)
}
build(current);requestAnimationFrame(frame);poll()
