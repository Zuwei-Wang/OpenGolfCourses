const test = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const validate = require('./validate')
const demo = require('./demo.json')

test('all demo routes and every tee pass', () => {
  assert.equal(demo.length, 24)
  for (const c of demo) {
    validate(c)
    assert.equal(c.sample, true)
    assert.equal(c.tees.length, 3)
  }
})

test('production records are complete, unique and separate from samples', () => {
  const ids = new Set()
  if (!fs.existsSync('clubs')) return
  for (const file of fs.readdirSync('clubs', {recursive:true})) {
    if (!file.endsWith('.json')) continue
    const course = validate(JSON.parse(fs.readFileSync('clubs/'+file,'utf8')))
    assert.equal(course.sample, false)
    assert(!ids.has(course.id), 'Duplicate route id')
    ids.add(course.id)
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
