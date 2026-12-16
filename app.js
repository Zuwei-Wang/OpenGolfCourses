const $=s=>document.querySelector(s)
const field=$('input'), modal=$('dialog'), article=$('article')
const pending=$('#pending')
const flags=new Set('au ca cn de es fr gb ie jp kr nz us'.split(' '))
const exportsById=new Map(courses.map(c=>[validateCourse(c).id,c]))
const exportClubs=new Set(courses.map(c=>c.clubId)).size
const routeCount=directory.reduce((n,c)=>n+c.routes.length,0)
const cityKey=c=>[c.code,c.region,c.cityId].join('/')
const local=c=>[place(c.city),place(c.area),region(c.code)].join(' · ')
const format=(key,n)=>t(key).replace('{n}',n)
const gaps=fields=>fields.map(k=>t(k==='yards'?'distance':k)).join(' · ')
for(const c of directory){
 c.missing=coverage(c.routes)
 c.search=[c.code,...Object.values(c.country),...Object.values(c.city),...Object.values(c.area),
  c.name,c.address,c.district,...c.routes.map(r=>r.name)].join(' ').toLowerCase()
}
const modes={clubs:['clubs'],cities:['cities','clubs'],countries:['countries','areas','cities','clubs']}
let mode='clubs', path=[], limit=24
function render(){
 document.documentElement.lang=locale
 $('#language').value=locale
 for(const id of ['browse','download','intro']) $('#'+id).textContent=t(id)
 $('#about').textContent=t('contribute')
 $('h1').innerHTML=t('title')
 field.placeholder=t('placeholder')
 field.setAttribute('aria-label',field.placeholder)
 $('#submit').textContent=t('search')
 $('#quick').textContent=t('try')
 const cities=new Map()
 for(const c of directory){
  const name=place(c.city)
  cities.set(name,(cities.get(name)||0)+1)
 }
 for(const [name] of [...cities].sort((a,b)=>b[1]-a[1]).slice(0,3)){
  const b=document.createElement('button')
  b.textContent=name
  b.onclick=()=>{field.value=name;search()}
  $('#quick').append(b)
 }
 $('#note').textContent=t('preview').replace('{clubs}',directory.length).replace('{routes}',routeCount)
 $('.close').setAttribute('aria-label',t('close'))
 $('#filters label span').textContent=t('pendingOnly')
 for(const b of document.querySelectorAll('[data-mode]')) b.textContent=t(b.dataset.mode)
 $('#license').textContent=t('license')
 list()
}
function key(c,level){
 return {countries:c.code,areas:c.region,cities:cityKey(c),clubs:c.id}[level]
}
function label(c,level){
 return {countries:region(c.code),areas:place(c.area),cities:place(c.city),clubs:c.name}[level]
}
function list(){
 const q=field.value.trim().toLowerCase()
 const levels=modes[mode], level=levels[path.length]
 const groups=new Map()
 for(const c of directory){
  if(!path.every((parent,i)=>key(c,levels[i])===key(parent,levels[i]))) continue
  if(pending.checked&&!c.missing.length) continue
  if(q&&!c.search.includes(q)) continue
  const id=key(c,level)
  if(!groups.has(id)) groups.set(id,[])
  groups.get(id).push(c)
 }
 const heading=path.length?label(path.at(-1),levels[path.length-1]):t(level)
 $('h2').textContent=heading+' ('+groups.size+')'
 $('#more').hidden=!q&&!path.length
 $('#more').textContent=t('back')
 for(const b of document.querySelectorAll('[data-mode]')) b.setAttribute('aria-pressed',b.dataset.mode===mode)
 $('#items').className=level==='clubs'?'results':''
 $('#items').replaceChildren()
 if(!groups.size) $('#items').textContent=t('empty')
 const collator=new Intl.Collator(locale)
 const visible=[...groups.values()].sort(([a],[b])=>collator.compare(label(a,level),label(b,level)))
 for(const group of visible.slice(0,limit)){
  const c=group[0], n=group.length
  const b=document.createElement('button')
  if(level==='countries'&&flags.has(c.code)){
   const img=document.createElement('img')
   img.alt=''
   img.src='flags/'+c.code+'.svg'
   b.append(img)
  }
  const title=document.createElement('span'), sub=document.createElement('small')
  title.textContent=label(c,level)
  sub.textContent=level==='clubs'?local(c)+' · '+format('routes',c.routes.length):
   (level==='cities'?place(c.area)+' · '+region(c.code)+' · ':'')+format(n===1?'oneCourse':'manyCourses',n)
  title.append(sub)
  const status=document.createElement('small')
  const needs=group.filter(item=>item.missing.length).length
  status.className=needs?'incomplete':'complete'
  status.textContent=needs?(level==='clubs'?t('pending')+' · '+gaps(c.missing):format('needCount',needs)):t('complete')
  title.append(status)
  b.append(title)
  b.onclick=()=>{
   if(level==='clubs'){
    const match=c.routes.findIndex(r=>q&&r.name.toLowerCase().includes(q))
    const gap=c.routes.findIndex(r=>coverage([r]).length)
    return detail(c,match>=0?match:pending.checked&&gap>=0?gap:0)
   }
   path.push(c)
   show()
  }
  $('#items').append(b)
 }
 $('#next').hidden=groups.size<=limit
 $('#next').textContent=format('loadMore',Math.min(24,groups.size-limit))
}
function show(){
 limit=24
 list()
 $('h2').focus({preventScroll:true})
 $('#list').scrollIntoView()
}
function search(){mode='clubs';path=[];show()}
function browse(next){
 mode=next
 path=[]
 field.value=''
 show()
}
for(const b of document.querySelectorAll('[data-mode]')) b.onclick=()=>browse(b.dataset.mode)
pending.onchange=()=>{limit=24;list()}
$('#more').onclick=()=>{if(path.length)path.pop();else field.value='';show()}
$('#next').onclick=()=>{
 const previous=limit
 limit+=24
 list()
 $('#items').children[previous]?.focus()
}
$('#browse').onclick=()=>{pending.checked=false;browse('clubs')}
$('.brand').onclick=()=>{pending.checked=false;browse('clubs');window.scrollTo(0,0)}
$('#language').onchange=e=>{
 locale=e.target.value
 try{localStorage.setItem('ogc-lang',locale)}catch{}
 render()
}
field.oninput=()=>{mode='clubs';path=[];limit=24;list()}
$('form').onsubmit=e=>{e.preventDefault();search()}
$('.close').onclick=()=>modal.close()
modal.onclick=e=>{if(e.target===modal && (e.offsetX<0||e.offsetY<0||e.offsetX>modal.clientWidth||e.offsetY>modal.clientHeight))modal.close()}
function save(data,text=false,stem='all'){
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([text?data:JSON.stringify(data,null,2)],{type:text?'text/plain':'application/json'}))
 a.download=text?'suggestion.txt':'open-golf-courses-'+stem+'.json'
 a.click()
 setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
function popup(title,body,data){
 modal.scrollTop=0;article.innerHTML='<h2></h2>'+body
 article.querySelector('h2').textContent=title
 if(data){
 const stem=Array.isArray(data)?'all':data.id
 const group=document.createElement('section')
 group.className='downloads'
 const caption=document.createElement('small')
 caption.textContent=t('sample')
 group.append(caption)
 for(const [ext,label] of Object.entries({json:'JSON',csv:'CSV',xlsx:'Excel',sqlite:'SQLite'})){
  const link=document.createElement(ext==='json'?'button':'a')
  link.textContent=label
  if(ext==='json') link.onclick=()=>save(data,false,stem)
  else {
   link.href=new URL('downloads/', $('#catalog').src).href+stem+'.'+ext
   link.download='open-golf-courses-'+stem+'.'+ext
  }
  group.append(link)
 }
 article.append(group)
 }
 if(!modal.open) modal.showModal()
}
$('#download').onclick=()=>popup(t('download'),'<p>'+t('dataset').replace('{clubs}',exportClubs).replace('{routes}',courses.length)+'</p>',courses)
function missingText(route,tee){
 const fields=missingFields(route,tee)
 const numbers=tee.yards.flatMap((v,i)=>v==null?[i+1]:[])
 const suffix=numbers.length&&numbers.length<route.pars.length?' ('+t('hole')+' '+numbers.join(', ')+')':''
 return gaps(fields)+suffix
}
function detail(c,routeIndex=0){
 const route=c.routes[routeIndex]
 const data=exportsById.get(route.id)
 popup(c.name,'<p id="location"></p><label id="routeLabel"><select id="route"></select></label>'+
  '<select id="tee" aria-label="'+t('tee')+'"></select><select id="unit" aria-label="'+t('unit')+'"><option>'+t('yards')+'</option><option>'+t('metres')+'</option></select>'+
  '<div id="gap"></div><div class="scroll"></div><button id="fix"></button><small id="scope"></small>',data)
 $('#location').append(c.address+' · ')
 const source=document.createElement('a')
 source.textContent=t('reference')
 source.href=c.sources[0]
 source.target='_blank'
 source.rel='noopener noreferrer'
 $('#location').append(source)
 $('#routeLabel').prepend(t('route')+' ')
 const routes=$('#route')
 routes.replaceChildren(...c.routes.map(r=>new Option(r.name+' · '+format('holes',r.pars.length)+
  (coverage([r]).length?' · '+t('pending'):''),r.id)))
 routes.selectedIndex=routeIndex
 routes.onchange=()=>{detail(c,routes.selectedIndex);$('#route').focus()}
 const picker=$('#tee')
 picker.replaceChildren(...route.tees.map(tee=>new Option([tee.name,tee.group?t(tee.group):'',
  missingFields(route,tee).length?t('pending'):''].filter(Boolean).join(' · '),tee.id)))
 if(pending.checked){
  const gap=route.tees.findIndex(tee=>missingFields(route,tee).length)
  if(gap>=0) picker.selectedIndex=gap
 }
 function update(){
  const tee=route.tees[picker.selectedIndex]
  const missing=missingText(route,tee)
  $('#gap').textContent=missing?t('pending')+' · '+missing:t('complete')
  $('#gap').className=missing?'incomplete':'complete'
  $('#fix').textContent=missing?t('supply'):t('fix')
  $('#fix').onclick=()=>contribute(c,route,tee,missing)
  $('#scope').textContent=data?(missing?t('otherTees'):''):t('noDownload')
  const par=route.pars
  const si=par.map((_,i)=>route.strokeIndex[i]??'–')
  const d=tee.yards.map(y=>y==null?'–':Math.round(y*($('#unit').selectedIndex?0.9144:1)))
  const sum=a=>a.includes('–')?'–':a.reduce((x,y)=>x+y,0)
  let html='<table>'
  for(let start=0;start<par.length;start+=9){
   const part=a=>a.slice(start,start+9)
   html+='<tr><th>'+t('hole')+'</th>'+part(par).map((_,i)=>'<th>'+(i+1+start)+'</th>').join('')+'<th>'+(start?t('in'):t('out'))+'</th></tr>'
   for(const [name,a] of [[t('par'),par],[$('#unit').value,d],[t('si'),si]]){
    html+='<tr><td>'+[name,...part(a),a===si?'–':sum(part(a))].join('</td><td>')+'</td></tr>'
   }
  }
  $('.scroll').innerHTML='<p class="rating">'+t('cr')+' '+(tee.courseRating??'–')+' · '+t('sr')+' '+(tee.slopeRating??'–')+'</p>'+html+'</table><p>'+t('total')+' · '+sum(d)+' '+$('#unit').value+' · '+t('totalPar')+sum(par)+'</p>'
 }
 picker.onchange=$('#unit').onchange=update
 update()
}
render()
