// Optional, no npm installation. Run with node --test scripts/test_scores.mjs.
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import test from 'node:test'
const read=p=>readFileSync(new URL(p,import.meta.url),'utf8')
const moduleUrl=s=>'data:text/javascript;base64,'+Buffer.from(s,'utf8').toString('base64')
const web='../src/half_sim/web/'
const companion=moduleUrl(read(web+'companion.js'))
const lib=moduleUrl(read(web+'scores.js').replace('./companion.js',companion))
const {checkScore,sampleScore,creativeBrief,cueFrame,playScore,social}=await import(lib)

test('Public scores match the studio and the two creative briefs',()=>{
  for(const [name,event] of [['wait','pack.wait'],['welcome','pack.reunited'],['done','done']]){
    const score=JSON.parse(read('../examples/'+name+'.json'))
    assert.equal(checkScore(score),true)
    assert.deepEqual(score,sampleScore(event))
    for(const fr of [true,false]){
      assert.deepEqual(JSON.parse(creativeBrief(fr,event).split('\n').at(-1)),score)
    }
  }
})
test('Every social pose round trips through the two 12-bit grids',()=>{
  for(const event of social){
    const signature=sampleScore(event)
    for(let n=0;n<4;n++){
      const {G,D}=cueFrame({event,signature},(n+.5)*60/signature.tempo)
      const rows=[...G,...D].map(p=>p.reduce((acc,b)=>acc*2+Number(b),0))
      assert.deepEqual(rows,signature.frames[n])
    }
  }
})
test('Reject control fields, reserved events and out of range notes',()=>{
  const score=sampleScore()
  for(const change of [{drive:1},{event:'halted'},{event:'fault'},{event:'blocked'},
    {wave:'sample'},{tempo:0},{tempo:Infinity},{name:'\n'},{frames:[[4096]]},{notes:Array(8).fill(110)}]){
    assert.equal(checkScore({...score,...change}),false)
  }
})
test('An interruption cancels each queued tone, rests are silent',()=>{
  const starts=[],ends=[]
  const gain={setValueAtTime(){},linearRampToValueAtTime(){},exponentialRampToValueAtTime(){}}
  const ctx={
    currentTime:0, destination:{},
    createGain:()=>({gain,connect(){},disconnect(){}}),
    createOscillator:()=>({frequency:{},connect:x=>x,start:t=>starts.push(t),stop:t=>ends.push(t)})
  }
  const score=sampleScore()
  const stop=playScore(ctx,score)
  assert.equal(starts.length,5)
  assert.ok(Math.abs(starts[1]-starts[0]-60/score.tempo)<1e-8)
  stop()
  assert.equal(ends.filter(t=>t===undefined).length,5)
})

test('One gesture per score, no arbitrary joint angles or reserved orders',async()=>{
  const {gestures,withGesture}=await import(lib)
  const sample=sampleScore('pack.wait')
  for(const gesture of Object.keys(gestures)){
    const score=withGesture(sample,gesture)
    assert(checkScore(score))
    assert.deepEqual(withGesture(score,'auto'),sample)
    for(const bad of [{gesture:'stop'},{event:'crouch'},{gesture:'constructor'},{gesture:[]},
                      {gesture:undefined},{joints:{}},{version:'half.signature/1'}]){
      assert(!checkScore({...score,...bad}))
    }
  }
  const file=JSON.parse(read('../examples/with_me.json'))
  assert.deepEqual(file,{...withGesture(sample,'wait'),name:'À ton rythme'})
})

test('The text field maps complete phrases to events only',async()=>{
  const {phraseEvent,postureLabel}=await import(lib)
  assert.equal(phraseEvent(' STOP ! '),'Stop !')
  assert.equal(phraseEvent('stand up.'),'Debout')
  assert.equal(phraseEvent('Attends-moi !'),'pack.wait')
  assert.equal(phraseEvent('你好'),'hello')
  assert.equal(phraseEvent('please do not stop'),'clarify')
  assert.equal(phraseEvent('drive'),'clarify')
  assert.equal(phraseEvent(''),'')
  assert.match(postureLabel(true,{phase:'down',profile:'v20'}),/basse/)
  assert.match(postureLabel(false,{phase:'down',profile:'v20b4'}),/Arms/)
  assert.match(postureLabel(false,{phase:'stopped',reason:'loaded',held:true}),/Load/)
})

test('A character is portable and has exactly five independent social responses',async()=>{
  const {exampleCharacter,checkCharacter}=await import(lib)
  const c=exampleCharacter()
  assert.ok(checkCharacter(c))
  assert.deepEqual(c,JSON.parse(read('../examples/tempo.json')))
  const scores=c.signatures
  assert.deepEqual(scores[1],JSON.parse(read('../examples/with_me.json')))
  const copy=list=>({...c,signatures:list})
  for(const change of [copy(scores.slice(1)),copy([...scores,scores[0]]),copy([...scores.slice(1),scores[2]]),
     copy([...scores.slice(1),{...scores[0],drive:true}]),{...c,history:[]},{...c,name:'\t'}]){
    assert.equal(checkCharacter(change),false)
  }
  assert(!checkScore(c))
  const s=scores[1]
  const cue={signature:s,event:s.event,elapsed_s:0,duration_s:240/s.tempo}
  assert.deepEqual(cueFrame(cue,1.1),cueFrame(cue,0))
})
