// True gravity is vertical in the section. The plan is fixed to the ground.
export function balancePlot(canvas,report,index,fr) {
  const narrow=canvas.clientWidth<530
  const width=narrow?480:960,height=narrow?926:480
  if(canvas.width!==width*2||canvas.height!==height*2){
    canvas.width=width*2;canvas.height=height*2
    canvas.style.aspectRatio=width+'/'+height
  }
  const ctx=canvas.getContext('2d')
  ctx.setTransform(2,0,0,2,0,0)
  ctx.clearRect(0,0,width,height)
  ctx.lineJoin='round'
  const t=(a,b)=>fr?a:b
  const fmt=(v,k=0)=>Number(v).toFixed(k).replace('.',fr?',':'.')
  const row=report.samples[index], sheet=report.module
  const ivory='#f2f2f2',dim='#b6b9bc',light='#baafff',violet='#5c47f4',ink='#14141b',warn='#ffac77'
  function text(s,x,y,size=18,color=dim,align='left'){
    ctx.fillStyle=color;ctx.textAlign=align
    ctx.font='500 '+size+'px "Helvetica Neue", Arial, sans-serif'
    ctx.fillText(s,x,y)
  }
  function shape(points,stroke,fill=null,size=2,dash=[]){
    ctx.save();ctx.setLineDash(dash);ctx.beginPath()
    points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y))
    if(fill){ctx.closePath();ctx.fillStyle=fill;ctx.fill()}
    ctx.lineWidth=size;ctx.strokeStyle=stroke;ctx.stroke();ctx.restore()
  }
  function circle(x,y,r,fill,stroke){
    ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2)
    ctx.fillStyle=fill;ctx.fill()
    if(stroke){ctx.lineWidth=2;ctx.strokeStyle=stroke;ctx.stroke()}
  }
  function centre(x,y){
    circle(x,y,13,ink,ivory)
    for(const a of [0,Math.PI]){
      ctx.beginPath();ctx.moveTo(x,y);ctx.arc(x,y,11,a,a+Math.PI/2)
      ctx.fillStyle=light;ctx.fill()
    }
  }
  const slope=Math.atan(Math.hypot(row.grade_pct,row.cross_pct)/100)
  const residual=row.residual_deg*Math.PI/180
  const ca=Math.cos(slope),sa=Math.sin(slope)
  const norm=Math.hypot(row.grade_pct,row.cross_pct)
  const downhill=norm?[row.grade_pct/norm,row.cross_pct/norm]:[1,0]
  const along=p=>p[0]*downhill[0]+p[1]*downhill[1]
  const ground=(x,z=0)=>[231+146*(x*ca+z*sa),337+146*(x*sa-z*ca)]
  const seat=report.assumptions.seat_z_m+row.lift_mm/1000
  const origin=ground(0,seat)
  const deck=(x,z=0)=>[origin[0]+146*(x*Math.cos(residual)+z*Math.sin(residual)),
                     origin[1]+146*(x*Math.sin(residual)-z*Math.cos(residual))]
  text(t('Coupe dans la pente','Downhill section'),12,28,21,ivory)
  text(fmt(row.residual_deg,1)+'°',456,28,23,row.travel_limited?warn:light,'right')
  shape([[12,48],[456,48]],'#42424b',null,1)
  shape([ground(-1.49),ground(1.49)],dim,null,2)
  for(let x=-1.4;x<1.45;x+=.12)shape([ground(x),ground(x-.06,-.07)],'#595964',null,1.3)
  // Schematic suspension in a downhill section. Contact forces use the plan.
  for(const sign of [-1,1]){
    const x=sign*.86
    const hub=ground(x,.26),fix=deck(sign*.66,-.04)
    shape([hub,fix],light,null,5)
    circle(...hub,38,'#202027',dim);circle(...hub,22,ink,'#747584');circle(...hub,7,dim)
  }
  shape([deck(-1.10,-.07),deck(1.1,-.07),deck(1.1),deck(-1.1)],ivory,'#767785')
  if(row.phase!=='mass_unknown'){
    const h=sheet.load_envelope_m[2],w=sheet.load_envelope_m[0]/2
    const gap=row.fraction>0?0:Math.max(0,.740-.172-seat)
    const z=.172+gap
    for(const sx of [-1,1])shape([deck(.68*sx,gap),deck(.68*sx,z)],light,null,5)
    shape([deck(-1,z),deck(1,z)],ivory,null,5)
    shape([deck(-w,z+.035),deck(w,z+.035),deck(w,z+.035+h),deck(-w,z+.035+h)],
      light,'rgba(92,71,244,'+(.18+.46*row.fraction)+')',2)
    if(row.fraction>0){
      const upper=report.assumptions.upper_cg_from_seats_m
      circle(...deck(along(upper),upper[2]),5,ivory)
    }
  }
  const cg=ground(along(row.cg_m),row.cg_m[2])
  const below=ground(along(row.projected_m))
  shape([cg,below],ivory,null,2,[6,5])
  circle(...below,6,light,ink)
  centre(...cg)
  const side=cg[0]>192?-1:1
  shape([cg,[cg[0]+side*24,cg[1]-30],[cg[0]+side*63,cg[1]-30]],ivory,null,1.5)
  centre(...cg)
  text('CG',cg[0]+side*43,cg[1]-36,18,ivory,'center')
  text(t('Hauteur du CG','CG height'),12,435,18,dim)
  text(fmt(1000*row.cg_m[2])+' mm',12,468,28,ivory)
  text(t('Masse portée au sol','Supported mass'),456,435,18,dim,'right')
  text(fmt(row.mass_kg,1)+' kg',456,468,28,ivory,'right')
  if(!narrow)shape([[480,0],[480,480]],'#43434c',null,1)
  ctx.save()
  if(narrow){ctx.translate(0,494);ctx.scale(.92,.90);ctx.translate(20,0)}
  else ctx.translate(488,0)
  text(t('Projection au sol','Ground projection'),12,28,21,ivory)
  text('AG · AD · BG · BD',455,28,16,dim,'right')
  shape([[12,48],[456,48]],'#42424b',null,1)
  const plan=([x,y])=>[234+162*x,226-162*y]
  const tyres=row.wheel_xy_m.map(plan)
  const sockets=report.assumptions.seats_m.map(plan)
  const order=a=>[a[0],a[2],a[3],a[1]]
  shape(order(tyres),'#8d8c9a','#20202a',1.5,[7,5])
  shape(order(sockets),'#76728b','#2c2b3e',1.5)
  shape([plan([-1.09,0]),plan([1.09,0])],'#83818b',null,1,[4,6])
  shape([plan([0,.78]),plan([0,-.78])],'#83818b',null,1,[4,6])
  const previous=report.samples[report.result.uncorrected_frame]
  for(let k=0;k<4;k++){
    const [x,y]=tyres[k]
    const fraction=row.wheel_n?row.wheel_n[k]/row.ground_n:0
    circle(x,y,33,ink,row.wheel_n?'#747384':warn)
    circle(x,y,Math.min(31,43*Math.sqrt(fraction)),violet)
    text(['AG','AD','BG','BD'][k],x,y+6,18,ivory,'center')
    const cone=row.cone_n?.[k]||0
    circle(...sockets[k],5+Math.sqrt(cone/Math.max(1,row.cone_total_n))*13,cone?light:ink,row.cone_n?light:warn)
  }
  if(index>report.result.uncorrected_frame){
    const before=plan(previous.projected_m)
    circle(...before,13,'#292541',dim)
  }
  const projected=plan(row.projected_m)
  centre(...projected)
  const dir=projected[0]>360?-1:1,vert=projected[1]<120?1:-1
  shape([[projected[0]+dir*10,projected[1]+vert*10],[projected[0]+dir*36,projected[1]+vert*32],[projected[0]+dir*72,projected[1]+vert*32]],ivory,null,1.5)
  text('CG',projected[0]+dir*53,projected[1]+vert*46+6,18,ivory,'center')
  text(t('B · longitudinal','B · longitudinal'),12,435,18,dim)
  text(fmt(1000*row.projected_m[0])+' mm',12,468,28,ivory)
  text(t('G · transversal','G · transverse'),455,435,18,dim,'right')
  text(fmt(1000*row.projected_m[1])+' mm',455,468,28,ivory,'right')
  ctx.restore()
}
