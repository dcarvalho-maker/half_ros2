// Camera-facing marker on the V20. Feedback only, no motion or authority.
export function gravityMarker(T,scene){
  const group=new T.Group()
  scene.add(group)
  const glyph=document.createElement('canvas')
  glyph.width=256;glyph.height=128
  const ctx=glyph.getContext('2d')
  ctx.fillStyle='#101012';ctx.strokeStyle='#f2f2f2';ctx.lineWidth=6
  ctx.beginPath();ctx.arc(128,64,33,0,Math.PI*2);ctx.fill();ctx.stroke()
  ctx.fillStyle='#ac9fff'
  for(const angle of [0,Math.PI]){
    ctx.beginPath();ctx.moveTo(128,64);ctx.arc(128,64,28,angle,angle+Math.PI/2);ctx.fill()
  }
  ctx.font='bold 41px Helvetica,Arial,sans-serif'
  ctx.strokeStyle='#101012';ctx.lineWidth=9
  ctx.strokeText('CG',176,79);ctx.fillStyle='#fff';ctx.fillText('CG',176,79)
  const texture=new T.CanvasTexture(glyph)
  texture.colorSpace=T.SRGBColorSpace
  const label=new T.Sprite(new T.SpriteMaterial({map:texture,transparent:true,depthTest:false,depthWrite:false}))
  label.scale.set(.66,.33,1)
  label.renderOrder=101
  const ring=new T.Mesh(new T.RingGeometry(.047,.064,36),
    new T.MeshBasicMaterial({color:0x5c47f4,depthTest:false,depthWrite:false,transparent:true,side:T.DoubleSide}))
  ring.renderOrder=99
  const geometry=new T.BufferGeometry().setFromPoints([new T.Vector3(),new T.Vector3()])
  const line=new T.Line(geometry,new T.LineDashedMaterial({color:0xefeaff,dashSize:.036,gapSize:.023,depthTest:false,depthWrite:false,transparent:true}))
  line.renderOrder=100;line.frustumCulled=false
  group.add(label,ring,line)
  group.visible=false
  return (u,yaw,show)=>{
    const q=u?.balance
    group.visible=!!(show && u?.id && q?.available)
    if(!group.visible)return
    group.rotation.z=yaw
    label.position.set(...q.cg_m)
    ring.position.set(...q.projected_m,.003)
    const p=geometry.attributes.position
    p.setXYZ(0,...q.cg_m);p.setXYZ(1,...q.projected_m,.003)
    p.needsUpdate=true
    line.computeLineDistances()
  }
}

export function liveReading(u,fr){
  const q=u?.balance
  const t=(a,b)=>fr?a:b
  if(!q?.available)return q?.reason==='mass_unknown'?t('Masse du module inconnue','Unknown module mass'):t('Estimation indisponible','Estimate unavailable')
  const mm=Math.round(1000*q.cg_m[2]), share=Math.round(100*q.fraction)
  const mass=Number(q.mass_kg.toFixed(1)).toLocaleString(fr?'fr':'en')
  return `CG · ${mm} mm  /  ${mass} kg  /  ${t('prise','pickup')} ${share} %`
}
