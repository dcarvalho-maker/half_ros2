// Camera and signal displays are virtual. The planes follow half_sim.world
// and the two white pairs in the generated URDF, including the asymmetric trike.
import {cueFrame} from './scores.js'

function canvas(width,height) {
  const c=document.createElement('canvas')
  c.width=width;c.height=height
  return c.getContext('2d')
}
function surface(T,parent,w,h,angle,ctx) {
  const texture=new T.CanvasTexture(ctx.canvas)
  texture.colorSpace=T.SRGBColorSpace
  const mesh=new T.Mesh(new T.PlaneGeometry(w,h),
    new T.MeshBasicMaterial({map:texture,toneMapped:false}))
  mesh.rotation.set(Math.PI/2,0,angle,'ZYX')
  parent.add(mesh)
  return mesh
}

export function room(T,scene) {
  const world=new T.Group()
  world.visible=false
  scene.add(world)
  for(const [x,y,theta,label] of [[6,0,-Math.PI/2,'+X'],[-6,0,Math.PI/2,'−X'],
    [0,5,0,'+Y'],[0,-5,Math.PI,'−Y']]){
    const m=x?10:12, u=128
    const c=canvas(m*u,4*u)
    const grad=c.createLinearGradient(0,0,0,4*u)
    grad.addColorStop(0,'#434450');grad.addColorStop(.8,'#272731');grad.addColorStop(1,'#1a1923')
    c.fillStyle=grad;c.fillRect(0,0,m*u,4*u)
    for(let n=0;n<m*10;n++){
      const h=n%10===0?.39:n%5===0?.23:.12
      c.fillStyle='#484854'
      if(n%10===0)c.fillRect(n*u/10,0,2,3.97*u)
      c.fillStyle='#d2cef0';c.fillRect(n*u/10,(3.75-h)*u,n%10?2:4,h*u)
    }
    c.fillStyle='#7058fa';c.fillRect(0,3.76*u,m*u,.1*u)
    c.fillStyle='#c5bbff';c.fillRect(m*u/2-3,2.68*u,6,.61*u)
    c.fillStyle='#f2f2f2';c.font='500 46px Helvetica,Arial,sans-serif';c.textAlign='center'
    for(let i=1;i<m;i+=2)c.fillText(label,i*u,3.28*u)
    const wall=surface(T,world,m,4,theta,c)
    wall.position.set(x,y,2)
  }
  return world
}

export function mountDisplays(T,robot) {
  const deck=robot.getObjectByName('deck')
  const lights=deck.children.filter(m=>m.isMesh && m.material.name==='white')
  if(lights.length!==4)throw Error('Expected two pairs of end lights on the deck')
  const centre=lights.reduce((sum,m)=>sum+m.position.x/4,0)
  const tags=robot.children.filter(m=>m.isSprite)
  const panels=lights.map(m=>{
    const end=m.position.x>centre?'B':'A',sign=end==='B'?1:-1
    const c=canvas(144,144)
    const face=surface(T,deck,.093,.093,sign*Math.PI/2,c)
    face.position.copy(m.position)
    face.position.x+=sign*.024
    m.visible=false
    return {face,c,end,light:m,which:sign*m.position.y>0?'D':'G'}
  })
  let token='',seq=-1,start=0
  function draw(s,hidden=false,onboard=false){
    const now=performance.now()/1000, cue=s?.cue
    if(seq!==cue?.seq){seq=cue?.seq;start=now}
    for(const tag of tags)tag.visible=!onboard
    for(const p of panels){
      p.light.visible=false
      p.face.visible=!hidden&&!onboard
    }
    if(hidden||onboard)return
    const key=[seq,cue?.brake,cue?.lead,Math.floor((now-start)*12)].join(':')
    if(key===token)return
    token=key
    const f=cueFrame(cue,now-start)
    for(const {face,c,end,which} of panels) {
      c.fillStyle='#090910';c.fillRect(0,0,144,144)
      const tail=end===(cue?.tail||'A')
      for(let i=0;i<12;i++)for(let j=0;j<12;j++){
        const brake=tail&&cue?.brake
        const lit=tail ? brake ? [2,3,5,6,8,9].includes(j) : j===6 : f[which][j][i]
        c.fillStyle=!lit?'#202029':tail ? brake?'#ff392c':'#a6312b' : f.teinte
        c.beginPath();c.arc(i*12+6,j*12+6,lit?5.7:3.7,0,Math.PI*2);c.fill()
      }
      face.material.map.needsUpdate=true
    }
  }
  function view(camera,world,end,s) {
    world.visible=!!end
    const fov=end?70:36
    if(camera.fov!==fov){camera.fov=fov;camera.updateProjectionMatrix()}
    if(!end)return
    const [x,y,a]=s?.pose||[0,0,0], sign=end==='B'?1:-1
    world.position.set(-x,-y,0)
    const {position:p}=panels.find(m=>m.end===end).face
    // Centreline viewpoint at the selected end. A slight downward tilt
    // shows the floor grid. Ranges remain measured at the odometry origin.
    const dx=Math.cos(a), dy=Math.sin(a)
    const offset=p.x+.055*sign, z=p.z+deck.position.z+.21
    camera.position.set(dx*offset,dy*offset,z)
    camera.lookAt(dx*(offset+sign),dy*(offset+sign),z-.22)
  }
  return {draw,view}
}
