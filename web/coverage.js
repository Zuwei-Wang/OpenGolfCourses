function missingFields(route,tee){
 const fields=[]
 if(!tee.group) fields.push('group')
 if(tee.courseRating==null) fields.push('cr')
 if(tee.slopeRating==null) fields.push('sr')
 if(!(tee.strokeIndex??route.strokeIndex).length) fields.push('si')
 if(tee.yards.includes(null)) fields.push('yards')
 return fields
}
function coverage(routes){
 const fields=new Set()
 for(const route of routes){
  for(const tee of route.tees){
   for(const field of missingFields(route,tee)) fields.add(field)
  }
 }
 return [...fields]
}
if(typeof module!=='undefined') module.exports={missingFields,coverage}
