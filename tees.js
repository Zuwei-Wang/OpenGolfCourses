const teeColors={black:'#252826',white:'#fff',yellow:'#f4d232',gold:'#cea336',
 blue:'#1869bc',red:'#cc3434',green:'#1b845a',orange:'#e78029',silver:'#c6cdd4',
 purple:'#894aa0',pink:'#f084a6',bronze:'#a65d33',burgundy:'#782342',gray:'#8b9392'}
function teeName(tee){
 const raw=tee.name
 if(locale==='en')return raw
 const match=raw.match(/^([a-z]+)(?: tees?)?(?: (F9|B9))?$/i)
 const color=match?.[1].toLowerCase()
 const label=teeLabels[color]?.[locale]
 if(!label)return raw
 const suffix=match[2]?t(match[2].toUpperCase()==='F9'?'out':'in'):''
 return [label,suffix,'('+raw+')'].filter(Boolean).join(' ')
}
// One picker entry per physical tee within the route, regardless of rating count.
function groupTees(options){
 const byId=new Map()
 for(const tee of options){
  if(!byId.has(tee.id)) byId.set(tee.id,[])
  byId.get(tee.id).push(tee)
 }
 return [...byId.values()]
}
if(typeof module!=='undefined') module.exports={groupTees}

function showRatings(options,selected,onChange){
 const table=$('#ratings')
 table.replaceChildren()
 table.hidden=!options.some(o=>o.group||o.courseRating!=null||o.slopeRating!=null)
 if(table.hidden)return
 const head=table.createTHead().insertRow()
 for(const key of ['group','cr','sr']){
  const th=document.createElement('th')
  th.scope='col'
  th.textContent=t(key)
  head.append(th)
 }
 const body=table.createTBody()
 for(const option of options){
  const row=body.insertRow()
  const group=row.insertCell()
  const name=option.group?t(option.group):'–'
  if(options.length===1)group.textContent=name
  else{
   const label=document.createElement('label')
   const radio=document.createElement('input')
   radio.type='radio'
   radio.name='ratingGroup'
   radio.value=option.group||'unrated'
   radio.checked=option===selected
   radio.onchange=()=>onChange(option)
   label.append(radio,name)
   group.append(label)
  }
  row.insertCell().textContent=option.courseRating??'–'
  row.insertCell().textContent=option.slopeRating??'–'
 }
}

function swingDownload(route,tee){
 const link=$('#swingFile')
 const group=tee.group||'unrated'
 const stem=route.id+'-'+group
 link.download=stem+'.swingcourse'
 link.href=new URL('swingplus/'+route.id+'/'+group+'.swingcourse',$('#catalog').src).href
 link.textContent=t('swingFile')+' · '+(tee.group?t('group')+' · '+t(tee.group):t('noRating'))
 const aliases=route.tees.some(item=>item.id==='yellow'&&item.color==='yellow'&&item.name==='Yellow')
 const separate=route.tees.some(item=>item.color==='gold')
 $('#swingNote').textContent=[t('nativeHint'),aliases?t(separate?'separateYellow':'goldAlias'):''].join(' ')
}
