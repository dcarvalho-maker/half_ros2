// All dimensions, poses and sensor values in this view come from the report.
const grey='#b6b9bc', white='#f2f2f2', purple='#b1a6ff', solid='#5c47f4', warn='#ffac77'
const rad=a=>a*Math.PI/180
const turn=([x,y],a)=>[x*Math.cos(a)-y*Math.sin(a),x*Math.sin(a)+y*Math.cos(a)]

export function plot(canvas,report,i,fr) {
  const t=(a,b)=>fr?a:b
  const fmt=(v,k=2)=>Number(v).toFixed(k).replace('.',fr?',':'.')
  const ctx=canvas.getContext('2d'), w=960,h=500
  ctx.setTransform(canvas.width/w,0,0,canvas.height/h,0,0)
  ctx.clearRect(0,0,w,h)
  const {assumptions:m,samples:rows,inputs:c,result:r}=report
  const point=rows[i], compact=canvas.clientWidth<500
  function line(a,b,color=grey,width=1.5,dash=[]){
    ctx.setLineDash(dash);ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b)
    ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();ctx.setLineDash([])
  }
  function poly(pts,fill,stroke){
    ctx.beginPath();pts.forEach(([x,y],k)=>k?ctx.lineTo(x,y):ctx.moveTo(x,y))
    ctx.closePath();ctx.fillStyle=fill;ctx.fill()
    ctx.strokeStyle=stroke;ctx.lineWidth=2;ctx.stroke()
  }
  function dot(x,y,r,color){
    ctx.fillStyle=color;ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill()
  }
  function text(s,x,y,colour=grey,align='left',size=21){
    ctx.font=`500 ${size+(compact?5:0)}px "Helvetica Neue", Arial, sans-serif`
    ctx.fillStyle=colour;ctx.textAlign=align;ctx.fillText(s,x,y)
  }
  for(let x=30;x<w;x+=45)for(let y=25;y<h;y+=45)dot(x,y,1.1,'#32323c')
  if(report.case==='approach'){
    const sheet=report.module,expiry=report.assumptions.expiry_s,angle=rad(c.angle_deg),slope=Math.tan(angle)
    const scale=89,wall=785,origin=wall-point[6]*scale,mid=130
    const axis=wall-c.target_m*scale
    const edge=y=>wall+(mid-y)*slope
    const stamp=fmt(point[0],2)+' s'
    const ink='#23242d'
    text(t('En tête','Leading')+'  '+c.end+'    /    '+fmt(Math.abs(point[2]))+' m/s',28,29,white,'left',22)
    text(stamp,930,29,white,'right',22)
    line([axis,38],[axis,217],purple,2,[5,6])
    line([edge(40),40],[edge(220),220],white,3)
    for(let y=46;y<218;y+=13)line([edge(y),y],[edge(y)+13,y-6],grey,1.3)
    const rect=(length,width,fill,stroke=fill,x=origin,y=mid)=>{
      const a=length*scale/2,b=width*scale/2
      poly([[x-a,y-b],[x+a,y-b],[x+a,y+b],[x-a,y+b]],fill,stroke)
    }
    rect(2.24,1.084,ink,grey)
    for(const sx of [-1,1])for(const sy of [-1,1]){
      const x=origin+sx*.9317*scale,y=mid+sy*.747*scale
      line([x,mid+sy*30],[x,y],grey,5)
      rect(.755,.283,'#101012',grey,x,y)
      for(const k of [-1,0,1])line([x+14*k-2,y-7],[x+14*k+2,y+7],'#797982',2)
    }
    if(sheet.load_envelope_m)rect(...sheet.load_envelope_m.slice(0,2),'#392f7a',purple)
    for(const end of [-1,1])text(end>0?c.end:(c.end==='B'?'A':'B'),origin+end*68,mid-10,white,'center',19)
    dot(origin,mid,12,white);dot(origin,mid,7,solid)
    if(point[8] && point[4]!=null && point[4]<expiry){
      for(let k=-3;k<=3;k++){
        if(point[11][k+3]==null)continue
        const a=rad(k),d=point[11][k+3]*scale
        const hit=[origin+d*Math.cos(a),mid-d*Math.sin(a)]
        line([origin,mid],hit,purple,k===0?2:.85);dot(...hit,2,white)
      }
    }
    const measure=point[3]==null||point[4]>=expiry?'—':fmt(point[3],3)+' m'
    text(t('Lidar','LiDAR')+'  '+measure,28,262,purple,'left',23)
    text(t('Scène','Scene')+'  '+fmt(point[6],3)+' m',932,262,white,'right',23)
    // Sliding scale in millimetres. No line bridges a missing measurement.
    const start=Math.max(0,i-23),view=rows.slice(start,i+1)
    const left=100,right=922,top=307,base=441
    const horizon=Math.max(.1,point[0]-view[0][0])
    const err=d=>1000*(d-c.target_m)
    const values=view.flatMap(row=>[row[3],row[6],row[7]].filter(d=>d!=null).map(err))
    const low=Math.min(-35,Math.floor(Math.min(...values)/10)*10)
    const high=Math.max(35,Math.ceil(Math.max(...values)/10)*10)
    const X=t=>left+(right-left)*(t-view[0][0])/horizon
    const Y=e=>base-(base-top)*(e-low)/(high-low)
    ctx.fillStyle='#322a61'
    ctx.fillRect(left,Y(25),right-left,Y(-25)-Y(25))
    line([left,Y(0)],[right,Y(0)],purple,1.5,[7,5])
    text('mm',left-15,top-18,grey,'right',17)
    for(const y of [low,high])text((y>0?'+':'')+y,left-15,Y(y)+6,grey,'right',17)
    for(const index of [6,3]){
      const colour=index===6?white:purple
      let last=null
      for(const row of view){
        const d=row[index]
        if(d==null||(index===3&&row[4]>=expiry)){last=null;continue}
        const p=[X(row[0]),Y(err(d))]
        if(last)line(last,p,colour,index===6?2.5:3,index===6?[7,6]:[])
        if(index===3)dot(...p,3.4,colour)
        last=p
      }
      if(last)dot(...last,index===6?6:4,colour)
    }
    for(const row of view)if(row[7]!=null && row[4]<expiry){
      const x=X(row[0]),y=Y(err(row[7]))
      ctx.strokeStyle=grey;ctx.lineWidth=1.5;ctx.beginPath()
      ctx.arc(x,y,4.7,0,Math.PI*2);ctx.stroke()
    }
    text(fmt(view[0][0],1)+' s',left,483,grey,'left',19)
    text(t('○  Rayon central    ·    Bande ±25 mm','○  Centre beam    ·    Band ±25 mm'),510,483,grey,'center',19)
    text(fmt(point[0],1)+' s',right,483,grey,'right',19)
    return
  }
  if(report.case==='warehouse'){
    const [yaw,steer,,margin,name,touching]=point
    const scale=Math.min(648/Math.max(3.2,r.swept_m),406/Math.max(2.9,c.width_m,r.swept_m))
    const screen=([x,y])=>[w/2+scale*x,h/2-scale*y]
    const clear=c.width_m/2
    for(const side of [-1,1]){
      const y=screen([0,clear*side])[1]
      const rack=c.obstacle==='rack'
      line([35,y],[925,y],rack?grey:white,rack?1.5:3,rack?[12,8]:[])
      if(rack)for(let k=-4;k<4;k++){
        const x=screen([(k+.5)*c.pitch_m,0])[0]
        ctx.fillStyle='#90919a'
        ctx.fillRect(x-scale*.05,y,scale*.1,-side*32)
      }
    }
    ctx.strokeStyle='#9383ff8c';ctx.lineWidth=2;ctx.setLineDash([6,7])
    ctx.beginPath();ctx.arc(w/2,h/2,scale*r.swept_m/2,0,Math.PI*2);ctx.stroke();ctx.setLineDash([])
    for(const [id,,path] of m.parts){
      const wheel=m.pivots.find(([k])=>id.endsWith('_'+k))
      const coords=path.map(([x,y])=>{
        if(wheel){
          const [,px,py]=wheel
          const off=turn([x-px,y-py],rad(steer)*-Math.sign(px*py))
          x=px+off[0];y=py+off[1]
        }
        return screen(turn([x,y],rad(yaw)))
      })
      const hit=touching?touching.includes(id):margin!==null&&margin<=0&&id===name
      const color=hit?warn:id==='load'?purple:grey
      poly(coords,id==='load'?'#5c47f47d':id.startsWith('tire')?'#101012':'#383945',color)
    }
    for(const sign of [-1,1]){
      const [x,y]=screen(turn([.47*sign,0],rad(yaw)))
      text(sign<0?'A':'B',x,y+8,white,'center',23)
    }
    text(fmt(c.width_m)+' m',30,30,white)
    text('⌀ '+fmt(r.swept_m)+' m',925,30,purple,'right')
    text(t('Pivot','Turn')+'  '+fmt(yaw,0)+'°',30,484,white)
    text(margin===null?t('Ouverture libre','Open bay'):t('Marge ici  ','Margin here  ')+fmt(100*margin,1)+' cm',925,484,
         margin!==null&&margin<=0?warn:white,'right')
    return
  }
  if(report.case==='terrain'){
    text(t('Charge par roue','Load at each wheel'),32,39,white)
    text(t('Bosse AG','AG bump')+'  '+fmt(point?.[0]??0,1)+' mm',930,39,purple,'right')
    if(!point){text(t('Appui perdu','Contact lost'),480,262,warn,'center',30);return}
    const max=Math.max(...rows.flatMap(p=>p.slice(1,5)))
    const positions=[[-1,-1],[-1,1],[1,-1],[1,1]]
    const dx=112*r.wheelbase_m/1.8634,dy=100*r.track_m/1.494
    poly([[480-dx,245-dy],[480+dx,245-dy],[480+dx,245+dy],[480-dx,245+dy]],'#26262f',grey)
    text(t('Dévers','Cross slope'),480,236,grey,'center')
    text(fmt(c.cross_pct,1)+' %',480,278,white,'center',35)
    for(const [k,[sx,sy]] of positions.entries()){
      const x=480+dx*sx,y=245+dy*sy
      const pct=point[k+1]/max
      dot(x,y,42,'#15151a');dot(x,y,41*Math.sqrt(pct),solid)
      text(['AG','AD','BG','BD'][k],x,y+8,white,'center',20)
      const left=sx<0?30:930,align=sx<0?'left':'right'
      line([left,y],[left-sx*217*pct,y],purple,6)
      text(fmt(point[k+1],0)+' N',left,y-20,white,align,28)
      text(fmt(point[k+5],1)+' mm',left,y+40,grey,align,22)
    }
    if(!r.continuous_contact)text(t('Calcul interrompu au premier appui perdu','Stopped at first contact loss'),480,484,warn,'center')
    return
  }
  const ramp=report.case==='ramp'
  const first=rows[0][0], duration=Math.max(.1,rows.at(-1)[0]-first)
  const peak=Math.max(.5,...rows.flatMap(p=>[Math.abs(p[2]),ramp?Math.abs(p[3]):0]))
  const xy=(s,v)=>[60+850*(s-first)/duration,366-80*v/peak]
  const incline=ramp?Math.atan(c.grade_pct/100):0
  const sign=c.end==='A'?-1:1
  const direction=ramp?(c.direction==='down'?1:-1):sign
  const end=point[2]<-.0001?'A':point[2]>.0001?'B':c.end
  const progress=point[1]*direction
  const marker=ramp?(r.trigger_x_m==null?null:r.trigger_x_m*direction+c.margin_m):6-c.target_m
  const far=Math.max(2.2,(marker??0)+.3,...rows.map(row=>row[1]*direction))
  const near=Math.min(0,...rows.map(row=>row[1]*direction))
  const amplitude=incline>.16?400:670
  const position=s=>480-amplitude/2+amplitude*(s-near)/(far-near)
  ctx.save();ctx.translate(480,165);ctx.rotate(ramp?incline*direction:0);ctx.translate(-480,0)
  const d=incline>.16?274:455
  line([480-d,0],[480+d,0],grey,3)
  for(let x=490-d;x<480+d;x+=38)line([x,1],[x-10,13],'#555560',1)
  const x=position(progress),stopX=position(marker)
  if(marker!==null)line([stopX,-76],[stopX,14],progress>marker?warn:purple,3,[7,5])
  if(ramp&&r.trigger_x_m!==null)line([position(r.trigger_x_m*direction),-45],[position(r.trigger_x_m*direction),0],grey,2,[5,5])
  if(!ramp)line([x,-23],[stopX,-23],point[4]>.34?warn:purple,2,[6,7])
  // The front datum is the reference point. The cart icon is not to scale.
  ctx.fillStyle=white;ctx.fillRect(x-94,-48,94,24)
  for(const a of [-77,-17]){dot(x+a,-14,14,'#787c7f');dot(x+a,-14,6,'#101012')}
  if(ramp&&c.payload_kg){ctx.fillStyle=solid;ctx.fillRect(x-85,-73,76,24)}
  ctx.restore()
  text((ramp?t('Pente','Grade')+' '+fmt(c.grade_pct,1)+' %':t('Lidar','Lidar'))+'  ·  '+end,30,32,white)
  text(fmt(point[0],2)+' s',930,32,white,'right')
  line([60,366],[910,366],'#5b5c67')
  line([60,274],[60,456],'#5b5c67')
  for(const k of ramp?[3,2]:[2]){
    ctx.beginPath();ctx.strokeStyle=k===2?purple:grey;ctx.lineWidth=k===2?4:2
    ctx.setLineDash(k===2?[]:[8,7])
    rows.forEach((p,n)=>n?ctx.lineTo(...xy(p[0],p[k])):ctx.moveTo(...xy(p[0],p[k])))
    ctx.stroke();ctx.setLineDash([])
  }
  const pos=xy(point[0],point[2])
  line([pos[0],278],[pos[0],460],white,1);dot(...pos,7,white)
  text(t('Vitesse simulée','Simulated speed')+'  '+fmt(point[2])+' m/s',42,257,purple)
  text(ramp?t('– –  Consigne','– –  Target'):t('Mesure','Reading')+'  '+fmt(point[3])+' m',928,257,grey,'right')
  text('0',38,373,grey,'center',17)
  text('0 s',56,488);text(fmt(duration,1)+' s',914,488,grey,'right')
}
