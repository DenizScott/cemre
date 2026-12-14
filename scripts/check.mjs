import assert from 'node:assert/strict'
import { key, url, active, changed, pct, sortMix, primary } from '../src/lib.ts'
assert.equal(new Set(primary.map(key)).size,primary.length)
assert.ok(primary.includes('Pandora'))
for (const [query, name] of [['pull and bear','Pull&Bear'], ['Stadivarius','Stradivarius'], ['EMAR','Emaar'], ['IPEKYOL','İpekyol'],['mac','M·A·C']]) {
  assert.equal(key(query),key(name))
}
assert.equal(url('markalar',{marka:'Pull&Bear'}),'/cemre/indirimler/markalar/?marka=Pull%26Bear')
const before=Date.parse('2026-12-14T20:59:59Z')
const offer={kind:'code', checked:'2026-12-14T12:00:00Z',end:'2026-12-14'}
assert.ok(active(offer,before))
assert.ok(!active(offer,before+1000))
assert.ok(!active({...offer,kind:'product',end:undefined},before+36*3600000))
assert.ok(!active({...offer,end:undefined},before+72*3600000))
assert.equal(pct({price:1190,old:1990}),40)
assert.ok(changed({history:[{date:'2026-12-13',price:90},{date:'2026-12-14',price:70}]},before))
assert.deepEqual(sortMix(['A','A','B','C'].map(brand=>({brand}))).map(x=>x.brand),['A','B','C','A'])
