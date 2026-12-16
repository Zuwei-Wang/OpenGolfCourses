function validateCourse(c) {
  function check(ok, key) {
    if (!ok) throw new Error('Invalid or missing '+key)
  }
  const text = s => typeof s==='string' && s.trim().length>0
  for (const key of ['id','name','route']) check(text(c?.[key]),key)
  check(text(c.code) && /^[a-z]{2}$/.test(c.code),'code')
  check(c.sample ? Array.isArray(c.city) && c.city.length && c.city.every(text) : text(c.city?.en),'city')
  check(typeof c.sample==='boolean','sample')
  if (!c.sample) {
    for(const field of ['clubId','region','cityId']) check(text(c[field]),field)
    check(text(c.source) && URL.canParse(c.source) &&
      ['http:','https:'].includes(new URL(c.source).protocol),'source')
    check(text(c.permission),'permission')
  }
  const n=c.holeCount
  check(Number.isInteger(n) && n>=1 && n<=18,'holeCount')
  check(Array.isArray(c.tees) && c.tees.length,'tees')
  const pairs=new Set()
  for (const [i,tee] of c.tees.entries()) {
    const path='tees['+i+'].'
    check(text(tee?.name),path+'name')
    check(['men','women'].includes(tee.group),path+'group')
    const pair=tee.name.trim().toLowerCase()+'/'+tee.group
    check(!pairs.has(pair),path+'duplicate tee/group')
    pairs.add(pair)
    check(Number.isFinite(tee.courseRating) && tee.courseRating>0,path+'courseRating')
    check(Number.isInteger(tee.slopeRating) && tee.slopeRating>=55 && tee.slopeRating<=155,path+'slopeRating')
    check(Array.isArray(tee.holes) && tee.holes.length===n,path+'holes')
    const indexes=new Set()
    for (const [j,h] of tee.holes.entries()) {
      const key=path+'holes['+j+'].'
      check(h?.number===j+1,key+'number')
      for (const field of ['yards','par','strokeIndex']) {
        check(Number.isSafeInteger(h[field]) && h[field]>0,key+field)
      }
      check(h.strokeIndex<=n && !indexes.has(h.strokeIndex),key+'strokeIndex')
      indexes.add(h.strokeIndex)
    }
  }
  return c
}
if (typeof module!=='undefined') module.exports=validateCourse
