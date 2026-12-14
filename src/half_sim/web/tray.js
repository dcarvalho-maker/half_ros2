import * as T from './three.module.js'

// View of ROS geometry. A separate scene group keeps a waiting tray on the bay.
export function trayView(scene,equipment){
  let key, root, cargo, signs=[], rings=[]
  const clear=group=>{
    if(!group)return
    scene.remove(group)
    group.traverse(m=>{m.geometry?.dispose();m.material?.map?.dispose();m.material?.dispose()})
  }
  function socket(name){
    const c=document.createElement('canvas')
    c.width=128;c.height=64
    const ctx=c.getContext('2d')
    ctx.fillStyle='#132325';ctx.beginPath();ctx.roundRect(0,0,128,64,16);ctx.fill()
    ctx.font='600 40px sans-serif';ctx.fillStyle='white';ctx.textAlign='center'
    ctx.fillText(name,64,47)
    const texture=new T.CanvasTexture(c);texture.colorSpace=T.SRGBColorSpace
    const label=new T.Sprite(new T.SpriteMaterial({map:texture,depthTest:false,depthWrite:false}))
    label.scale.set(.24,.12,1)
    label.renderOrder=10
    label.position.set(0,name[1]==='G'?.17:-.17,.09)
    return label
  }
  function attach(robot){
    rings=[]
    for(const [i,name] of ['AG','AD','BG','BD'].entries()){
      const point=robot.getObjectByName('socket_'+i)
      if(!point)continue
      const ring=new T.Mesh(new T.TorusGeometry(.074,.01,12,48),new T.MeshBasicMaterial())
      ring.position.z=.006
      const line=new T.Mesh(new T.CylinderGeometry(.004,.004,.72,8).rotateX(Math.PI/2),new T.MeshBasicMaterial({transparent:true,opacity:.6}))
      line.position.z=.36
      const tag=socket(name)
      point.add(ring,line,tag)
      rings.push({ring,tag,line})
    }
  }
  function build(id){
    clear(root)
    root=null
    key=id
    if(!id)return
    const item=equipment[id]
    root=new T.Group()
    cargo=new T.Group()
    cargo.position.z=item.thickness
    root.add(cargo)
    signs=[]
    for(const part of item.shapes){
      const [x,y,z]=part.size
      const mesh=new T.Mesh(part.box?new T.BoxGeometry(x,y,z):
        new T.CylinderGeometry(x/2,x/2,z,48).rotateX(Math.PI/2),
        new T.MeshStandardMaterial({color:new T.Color().setRGB(...part.color,T.SRGBColorSpace),metalness:.27,roughness:.48}))
      mesh.position.set(...part.xyz)
      mesh.castShadow=mesh.receiveShadow=true
      if(item.task==='deliver'&&part.xyz[0]>.4&&part.xyz[1]<-.36&&part.xyz[2]>.35)signs.push(mesh)
      ;(part.frame==='upper_load'?cargo:root).add(mesh)
    }
    scene.add(root)
  }
  function update(u,pose,exploded,arms){
    const id=u?.tray&&equipment[u.id]?u.id:null
    if(key!==id)build(id)
    if(root){
      const [x,y,a,z]=u.tray
      root.visible=!arms
      root.position.set(x-pose[0],y-pose[1],z+(exploded?.72:0))
      root.rotation.z=a
      if(u.capability==='unload'){
        const angle=(u.reading.tilt_deg||0)*Math.PI/180
        cargo.rotation.y=-angle
        cargo.position.z=equipment[id].thickness+.89*Math.sin(angle)
        cargo.position.x=.89*(Math.cos(angle)-1)
      }
      for(const m of signs){
        m.userData.original??=m.position.y
        m.position.y=m.userData.original-(u.reading.door_open?.22:0)
      }
    }
    rings.forEach(({ring,line,tag},i)=>{
      const bad=u?.fault?.endsWith('_'+['ag','ad','bg','bd'][i])
      ring.visible=!!(u&&!arms&&(exploded||u.id))
      line.visible=tag.visible=!!(exploded&&u)
      const color=bad?0xfa785e:u?.locks[i]?0x78e3c9:u?.contacts[i]?0xf6bf68:0xc2d5d5
      ring.material.color.setHex(color)
      line.material.color.setHex(color)
    })
  }
  return {attach,update}
}
