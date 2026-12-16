const test = require('node:test')
const assert = require('node:assert/strict')
const validate = require('./web/validate')
const demo = require('./examples/demo.json')
const { matchLanguage } = require('./web/locales')

test('match supported languages, respecting script, region and fallback order', () => {
  const available = ['en','zh-Hans','zh-Hant','es','fr','de','ja','ko']
  for (const tag of available) assert.equal(matchLanguage([tag],available),tag)
  for (const tag of ['zh-HK','zh-MO','zh-TW','zh-Hant-CN'])
    assert.equal(matchLanguage([tag],available),'zh-Hant')
  for (const tag of ['zh','zh-SG','zh-CN','zh-Hans-HK'])
    assert.equal(matchLanguage([tag],available),'zh-Hans')
  assert.equal(matchLanguage(['sv-SE','invalid_tag','es-MX','fr'],available),'es')
  assert.equal(matchLanguage(['sv-SE'],available),'en')
})

test('all demo routes and every tee pass', () => {
  assert.equal(demo.length, 24)
  for (const c of demo) {
    validate(c)
    assert.equal(c.sample, true)
    assert.equal(c.tees.length, 3)
  }
})

test('nine holes and separate groups on the same tee', () => {
  const c = structuredClone(demo[0])
  c.holeCount = 9
  c.tees = [c.tees[0]]
  c.tees[0].holes = c.tees[0].holes.slice(0,9).map((h,i)=>({...h,strokeIndex:i+1}))
  c.tees.push({...c.tees[0],group:'women',courseRating:37.2})
  validate(c)
})

const invalid = {
  empty: c=>c.tees=[],
  duplicate: c=>c.tees.push(c.tees[0]),
  short: c=>c.tees[1].holes.pop(),
  index: c=>c.tees[0].holes[0].strokeIndex=3,
  low: c=>c.tees[0].slopeRating=54,
  high: c=>c.tees[0].slopeRating=156,
  placeholder: c=>c.tees[1].courseRating=0,
  missingSource: c=>c.sample=false,
  missingPermission: c=>Object.assign(c,{sample:false,source:'https://example.org'})
}
for (const field of ['tees','holeCount','route']) invalid[field]=c=>delete c[field]
for (const field of ['name','group','courseRating','slopeRating','holes'])
  invalid[field]=c=>delete c.tees[2][field]
for (const field of ['number','yards','par','strokeIndex'])
  invalid[field]=c=>delete c.tees[1].holes[17][field]
for (const [name,mutate] of Object.entries(invalid)) {
  test('reject '+name,()=>{
    const c=structuredClone(demo[0])
    mutate(c)
    assert.throws(()=>validate(c),/Invalid or missing/)
  })
}

const {missingFields,coverage}=require('./web/coverage')
test('coverage keeps missing positions and combines all routes and tees',()=>{
  const tee={group:'men',courseRating:35,slopeRating:99,yards:Array(9).fill(120)}
  const route={tees:[tee],strokeIndex:[1,2,3,4,5,6,7,8,9]}
  assert.deepEqual(coverage([route]),[])
  const incomplete={...tee,group:undefined,yards:[null,...tee.yards.slice(1)]}
  assert.deepEqual(missingFields(route,incomplete),['group','yards'])
  assert.deepEqual(coverage([route,{...route,tees:[tee,incomplete]}]),['group','yards'])
  assert.deepEqual(missingFields({strokeIndex:[]},{yards:[120]}),['group','cr','sr','si'])
})

test('nearby distances use kilometres and handle the date line',()=>{
  const distance=require('./web/explore')
  const point=(latitude,longitude)=>({latitude,longitude})
  assert.equal(distance(point(0,0),point(0,0)),0)
  assert.ok(Math.abs(distance(point(0,179),point(0,-179))-222.39)<0.01)
  assert.ok(Math.abs(distance(point(60,0),point(60,1))-55.597)<0.01)
})

test('tee options group ratings by route-local ID without changing the source',()=>{
 const {groupTees}=require('./web/tees')
 const red={id:'red',name:'Red',group:'men',courseRating:70.6}
 const white={id:'white',name:'White'}
 const women={...red,group:'women',courseRating:77.4}
 const custom={id:'red-winter',name:'Red'}
 const options=[red,white,women,custom]
 assert.deepEqual(groupTees(options),[[red,women],[white],[custom]])
 assert.equal(options.length,4)
})
