import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'

const code=await readFile(new URL('../src/half_sim/web/language.js',import.meta.url),'utf8')
const {preferredLanguage}=await import('data:text/javascript;charset=utf-8,'+encodeURIComponent(code))
for(const [url,prefs,primary,expected] of [
  ['', ['fr-MC','en-GB'],'fr-MC','fr'],
  ['', ['de','fr-CA','en'],'de','fr'],
  ['', ['en-AU','fr-FR'],'en-AU','en'],
  ['', ['ja-JP'],'ja-JP','en'],
  ['', undefined,'fr-FR','fr'],
  ['?model=v20&lang=en',['fr'],'fr','en'],
  ['?lang=FR&workshop=approach',['en-US'],'en-US','fr'],
  ['?lang=es',['fr-BE'],'fr-BE','fr'],
  ['?lang=french',['en-US'],'en-US','en'],
  ['', [],undefined,'en']
]){
  test(JSON.stringify([url,prefs,primary]),()=>assert.equal(preferredLanguage(url,prefs,primary),expected))
}
