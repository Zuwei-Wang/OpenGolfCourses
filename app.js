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
  c.name,c.address,c.district,...c.routes.flatMap(r=>[r.name,...r.tees.map(tee=>tee.name)])].join(' ').toLowerCase()
}
const modes={map:['clubs'],clubs:['clubs'],countries:['countries','areas','cities','clubs']}
let mode='countries', path=[], limit=24
function render(){
 document.documentElement.lang=locale
 $('#language').value=locale
 $('#language').setAttribute('aria-label',t('language'))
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
 $('#dev').textContent=t('pack')+' ↗'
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
 const matching=directory.filter(c=>{
  if(!path.every((parent,i)=>key(c,levels[i])===key(parent,levels[i]))) return false
  if(pending.checked&&!c.missing.length) return false
  return !q||c.search.includes(q)||region(c.code).toLowerCase().includes(q)
 })
 for(const c of mapRows(matching)){
  const id=key(c,level)
  if(!groups.has(id)) groups.set(id,[])
  groups.get(id).push(c)
 }
 const heading=path.length?label(path.at(-1),levels[path.length-1]):
  mode==='map'?t('map'):mode==='clubs'&&!q?t('clubs'):t('courses')
 $('h2').textContent=heading+' ('+(level==='countries'?matching.length:groups.size)+')'
 $('#more').hidden=!q&&!path.length&&mode!=='clubs'
 $('#more').textContent=t('back')
 for(const b of document.querySelectorAll('[data-mode]')) b.setAttribute('aria-pressed',b.dataset.mode===mode)
 $('#items').className=level==='clubs'?'results':''
 $('#items').replaceChildren()
 if(!groups.size) $('#items').textContent=t('empty')
 const collator=new Intl.Collator(locale)
 const visible=[...groups.values()].sort(([a],[b])=>(distances.get(a.id)-distances.get(b.id))||collator.compare(label(a,level),label(b,level)))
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
  sub.textContent=level==='clubs'?local(c)+' · '+format(c.routes.length===1?'oneRoute':'routes',c.routes.length):
   (level==='cities'?place(c.area)+' · '+region(c.code)+' · ':'')+format(n===1?'oneCourse':'manyCourses',n)
  if(mode==='map'){
   const km=distances.get(c.id)
   sub.textContent=(km!=null?km.toLocaleString(locale,{minimumFractionDigits:1,maximumFractionDigits:1})+' km · ':'')+t(c.mapPoint.precision==='club'?'exact':'approx')+' · '+place(c.city)
  }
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
function search(){if(mode!=='map')mode='clubs';path=[];show()}
function browse(next){
 mode=next
 path=[]
 if(next!=='map')field.value=''
 show()
}
for(const b of document.querySelectorAll('[data-mode]')) b.onclick=()=>browse(b.dataset.mode)
pending.onchange=()=>{limit=24;list()}
$('#more').onclick=()=>{
 if(path.length)path.pop()
 else if(mode==='clubs')return browse('countries')
 else field.value=''
 show()
}
$('#next').onclick=()=>{
 const previous=limit
 limit+=24
 list()
 $('#items').children[previous]?.focus()
}
$('#browse').onclick=()=>{pending.checked=false;browse('clubs')}
$('.brand').onclick=()=>{pending.checked=false;browse('countries');window.scrollTo(0,0)}
$('#language').onchange=e=>{
 locale=e.target.value
 try{localStorage.setItem('ogc-lang',locale)}catch{}
 render()
}
field.oninput=()=>{
 if(mode!=='map')mode=field.value.trim()?'clubs':'countries'
 path=[]
 limit=24
 list()
}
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
 if(data) article.append(downloadLinks(data,data.id))
 if(!modal.open) modal.showModal()
}
$('#download').onclick=()=>downloadPicker()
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
  '<span id="teeDot" aria-hidden="true"></span><select id="tee" aria-label="'+t('tee')+'"></select><select id="unit" aria-label="'+t('unit')+'"><option>'+t('yards')+'</option><option>'+t('metres')+'</option></select>'+
  '<div id="gap"></div><table id="ratings"></table><div class="scroll"></div><button id="fix"></button><small id="scope"></small><div class="native"><a id="swingFile"></a><small id="swingNote"></small></div>',data)
 $('#location').append(c.address+' · ')
 const source=document.createElement('a')
 source.textContent=t('reference')
 source.href=c.sources[0]
 source.target='_blank'
 source.rel='noopener noreferrer'
 $('#location').append(source)
 if(c.mapPoint){
  const loc=document.createElement('a')
  loc.textContent=t(c.mapPoint.precision==='club'?'exact':'approx')
  loc.href=c.mapPoint.source
  loc.target='_blank'
  loc.rel='noopener noreferrer'
  const showMap=document.createElement('button')
  showMap.className='showMap'
  showMap.textContent=t('map')
  showMap.onclick=()=>{
   modal.close()
   mode='map'
   field.value=''
   path=[]
   pending.checked=false
   $('#precise').checked=false
   setOrigin(c.mapPoint)
   $('#explorer').scrollIntoView()
  }
  $('#location').append(' · ',loc,' · ',showMap)
 }
 $('#routeLabel').prepend(t('route')+' ')
 const routes=$('#route')
 routes.replaceChildren(...c.routes.map(r=>new Option(r.name+' · '+format('holes',r.pars.length)+(r.isShortCourse?' · '+t('shortCourse'):'')+
  (coverage([r]).length?' · '+t('pending'):''),r.id)))
 routes.selectedIndex=routeIndex
 routes.onchange=()=>{detail(c,routes.selectedIndex);$('#route').focus()}
 const picker=$('#tee')
 const tees=groupTees(route.tees)
 picker.replaceChildren(...tees.map(([tee])=>new Option(teeName(tee),tee.id)))
 const firstGap=pending.checked&&route.tees.find(tee=>missingFields(route,tee).length)
 if(firstGap) picker.value=firstGap.id
 let tee=firstGap||tees[0][0]
 function selectTee(){
  const options=tees[picker.selectedIndex]
  tee=options.find(option=>option.group===tee.group)||options[0]
  showRatings(options,tee,selected=>{tee=selected;update()})
  update()
 }
 function update(){
  const dot=$('#teeDot')
  dot.style.backgroundColor=teeColors[tee.color]||'#adb5b2'
  swingDownload(route,tee)
  const missing=missingText(route,tee)
  $('#gap').textContent=missing?t('pending')+' · '+missing:t('complete')
  $('#gap').className=missing?'incomplete':'complete'
  $('#fix').textContent=missing?t('supply'):t('fix')
  $('#fix').onclick=()=>contribute(c,route,tee,missing)
  article.querySelectorAll('.extraScope').forEach(el=>el.remove())
  const stem=['tee',route.id,tee.id,tee.group].join('/')
  for(const [type,id,key] of [['club','club/'+c.id,'clubDownload'],['tee',stem,'teeDownload']]){
   if(type==='club'?!courses.some(row=>row.clubId===c.id):!!missing) continue
   const button=document.createElement('button')
   button.className='extraScope'
   button.textContent=t(key)
   button.onclick=()=>downloadPicker(type,id)
   article.append(button)
  }
  $('#scope').textContent=data?(missing?t('otherTees'):''):t('noDownload')
  const par=route.pars
  const si=par.map((_,i)=>(tee.strokeIndex??route.strokeIndex)[i]??'–')
  const d=tee.yards.map(y=>y==null?'–':Math.round(y*($('#unit').selectedIndex?0.9144:1)))
  const sum=a=>a.includes('–')?'–':a.reduce((x,y)=>x+y,0)
  let html='<table>'
  const segment=par.length<=9?par.length:Math.ceil(par.length/2)
  for(let start=0;start<par.length;start+=segment){
   const part=a=>a.slice(start,start+segment)
   const title=[9,18].includes(par.length)?(start?t('in'):t('out')):(start+1)+'–'+(start+part(par).length)
   html+='<tr><th>'+t('hole')+'</th>'+part(par).map((_,i)=>'<th>'+(i+1+start)+'</th>').join('')+'<th>'+title+'</th></tr>'
   for(const [name,a] of [[t('par'),par],[$('#unit').value,d],[t('si'),si]]){
    html+='<tr><td>'+[name,...part(a),a===si?'–':sum(part(a))].join('</td><td>')+'</td></tr>'
   }
  }
  $('.scroll').innerHTML=html+'</table><p>'+t('total')+' · '+sum(d)+' '+$('#unit').value+' · '+t('totalPar')+sum(par)+'</p>'
 }
 picker.onchange=selectTee
 $('#unit').onchange=update
 selectTee()
}
render()
