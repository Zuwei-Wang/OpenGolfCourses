const $=s=>document.querySelector(s)
const field=$('input'), modal=$('dialog'), article=$('article')
const pending=$('#pending')
const exportsById=new Map(courses.map(c=>[validateCourse(c).id,c]))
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
let limit=24
const flagCodes=new Set('au ca cn de es fr gb ie jp kr nz us'.split(' '))
const geography=['country','area','town']
function places(){
 let choices=directory
 const collator=new Intl.Collator(locale)
 for(const id of geography){
  const picker=$('#'+id), previous=picker.value
  const key=c=>id==='country'?c.code:id==='area'?c.code+'/'+c.region:cityKey(c)
  const label=c=>id==='country'?region(c.code):id==='area'?place(c.area):place(c.city)
  const entries=new Map(), counts=new Map()
  for(const c of choices){
   const value=key(c)
   entries.set(value,label(c))
   counts.set(value,(counts.get(value)||0)+1)
  }
  const sorted=[...entries].sort((a,b)=>collator.compare(a[1],b[1]))
  picker.replaceChildren(new Option(t(id),''),...sorted.map(([v,name])=>new Option(name+' ('+counts.get(v)+')',v)))
  picker.setAttribute('aria-label',t(id))
  if(entries.has(previous))picker.value=previous
  if(id==='country')picker.hidden=entries.size===1
  if(picker.value)choices=choices.filter(c=>key(c)===picker.value)
 }
 updatePlace(choices[0])
}
function updatePlace(club){
 const selected=geography.some(id=>!$('#'+id).hidden&&$('#'+id).value)
 const code=selected||$('#country').hidden?club?.code:null
 const current=$('#placeName')
 current.replaceChildren()
 if(flagCodes.has(code)){
  const flag=document.createElement('img')
  flag.src='flags/'+code+'.svg'
  flag.alt=''
  current.append(flag)
 }
 const names=[]
 if($('#town').value)names.push(place(club.city))
 if($('#area').value)names.push(place(club.area))
 if(code)names.push(region(code))
 const text=names.join(' · ')||t('country')
 const label=document.createElement('span')
 label.className='placeText'
 label.textContent=text
 current.title=text
 current.append(label)
 $('#clearPlace').hidden=!selected
}
function render(){
 document.documentElement.lang=locale
 $('#language').value=locale
 $('#language').setAttribute('aria-label',t('language'))
 for(const id of ['download','reset','here'])$('#'+id).textContent=t(id)
 $('#about').textContent=t('contribute')
 $('h1').textContent=t('directory')
 $('#subtitle').textContent=t('intro')
 $('#viewList .lbl').textContent=t('courses')
 $('#viewMap .lbl').textContent=t('viewMap')
 $('#filterLabel').textContent=t('filters')
 $('#countryTitle').textContent=t('countries')
 $('#clearPlace').textContent=t('reset')
 $('#mapDetails summary').textContent=t('mapInfo')
 field.placeholder=t('placeholder')
 field.setAttribute('aria-label',field.placeholder)
 $('#submit').setAttribute('aria-label',t('search'))
 $('#note').textContent=t('preview').replace('{clubs}',directory.length).replace('{routes}',routeCount)
 $('.close').setAttribute('aria-label',t('close'))
 $('#pending + span').textContent=t('pendingOnly')
 $('#without + span').textContent=t('unmapped')
 $('#dev').textContent=t('pack')+' ↗'
 $('#license').textContent=t('license')
 places()
 list(false)
}
function list(refit=true){
 const q=field.value.trim().toLowerCase()
 const matching=directory.filter(c=>{
  if($('#country').value&&c.code!==$('#country').value)return false
  if($('#area').value&&c.code+'/'+c.region!==$('#area').value)return false
  if($('#town').value&&cityKey(c)!==$('#town').value)return false
  if(pending.checked&&!c.missing.length)return false
  if($('#without').checked&&c.mapPoint)return false
  return !q||c.search.includes(q)||region(c.code).toLowerCase().includes(q)
 })
 const visible=mapRows(matching,refit)
 const collator=new Intl.Collator(locale)
 visible.sort((a,b)=>(distances.get(a.id)-distances.get(b.id))||collator.compare(a.name,b.name))
 $('h2').textContent=format(visible.length===1?'oneCourse':'manyCourses',visible.length)
 const unmapped=visible.filter(c=>!c.mapPoint).length
 $('#coverage').textContent=unmapped?t('unmapped')+' · '+unmapped:''
 const activeChecks=[pending.checked,$('#precise').checked,$('#without').checked].filter(Boolean).length
 const filtered=activeChecks>0||!$('#clearPlace').hidden
 $('#filterCount').hidden=!activeChecks
 $('#filterCount').textContent=activeChecks?String(activeChecks):''
 $('#filterToggle').classList.toggle('active',filtered)
 $('#list').classList.toggle('focused',!!(q||filtered||origin||areaBounds))
 $('#items').replaceChildren()
 if(!visible.length)$('#items').textContent=t('empty')
 for(const c of visible.slice(0,limit)){
  const b=document.createElement('button')
  b.className='courseCard'
  const top=document.createElement('div')
  top.className='cardTop'
  const head=document.createElement('div')
  head.className='cardHead'
  const title=document.createElement('span')
  title.className='cardTitle'
  title.textContent=c.name
  const arrow=document.createElement('span')
  arrow.className='cardArrow'
  arrow.setAttribute('aria-hidden','true')
  arrow.textContent='↗'
  head.append(title,arrow)
  const sub=document.createElement('small')
  sub.className='cardLoc'
  const km=distances.get(c.id), approx=c.mapPoint?.precision==='postcode'
  const distance=km==null?'':(approx?'≈ ':'')+km.toLocaleString(locale,{maximumFractionDigits:approx?0:1})+' km · '
  sub.textContent=distance+place(c.city)+' · '+place(c.area)
  top.append(head,sub)
  const foot=document.createElement('div')
  foot.className='cardFoot'
  const status=document.createElement('small')
  status.className='cardBadge '+(c.missing.length?'incomplete':'complete')
  status.textContent=[c.missing.length?t('pending'):t('complete'),!c.mapPoint?t('unmapped'):approx?t('approx'):t('exact')].filter(Boolean).join(' · ')
  status.title=gaps(c.missing)
  const routesEl=document.createElement('span')
  routesEl.className='cardRoutes'
  routesEl.textContent=format(c.routes.length===1?'oneRoute':'routes',c.routes.length)
  foot.append(status,routesEl)
  if(c.missing.length)b.setAttribute('aria-label',[c.name,sub.textContent,routesEl.textContent,t('pending'),status.title].join(' · '))
  b.append(top,foot)
  b.onmouseenter=b.onfocus=()=>highlight(c,true)
  b.onmouseleave=b.onblur=()=>highlight(c,false)
  b.onclick=()=>{
   const match=c.routes.findIndex(r=>q&&r.name.toLowerCase().includes(q))
   const gap=c.routes.findIndex(r=>coverage([r]).length)
   detail(c,match>=0?match:pending.checked&&gap>=0?gap:0)
  }
  $('#items').append(b)
 }
 $('#next').hidden=visible.length<=limit
 $('#next').textContent=format('loadMore',Math.min(24,visible.length-limit))
}
function refresh(){
 clearTimeout(searchTimer)
 limit=24
 $('#list').scrollTop=0
 list()
}
$('#clearPlace').onclick=()=>{
 for(const id of geography)$('#'+id).value=''
 places()
 refresh()
}
function resetFilters(){
 for(const id of geography)$('#'+id).value=''
 for(const id of ['precise','pending','without'])$('#'+id).checked=false
 places()
}
for(const id of geography)$('#'+id).onchange=()=>{
 for(const child of geography.slice(geography.indexOf(id)+1))$('#'+child).value=''
 places()
 refresh()
}
$('#filterToggle').onclick=()=>{
 const panel=$('#filterPanel')
 panel.hidden=!panel.hidden
 $('#filterToggle').setAttribute('aria-expanded',String(!panel.hidden))
}
pending.onchange=refresh
$('#without').onchange=()=>{
 if($('#without').checked){$('#precise').checked=false;setOrigin(null)}
 else refresh()
}
$('#next').onclick=()=>{
 const previous=limit
 limit+=24
 list(false)
 $('#items').children[previous]?.focus()
}
$('#reset').onclick=$('.brand').onclick=e=>{
 e.preventDefault()
 resetFilters()
 field.value=''
 if(!$('#filterPanel').hidden)$('#filterToggle').click()
 setView('directory')
 setOrigin(null)
}
function setView(mode){
 const isMap=mode==='map'
 $('main').classList.toggle('mapView',isMap)
 $('main').classList.toggle('dirView',!isMap)
 $('#viewList').setAttribute('aria-selected',String(!isMap))
 $('#viewMap').setAttribute('aria-selected',String(isMap))
 if(isMap){
  requestAnimationFrame(()=>{
   if(typeof atlas!=='undefined'&&atlas){atlas.invalidateSize();list(true)}
  })
 }
}
function expand(open){setView(open?'directory':'map')}
$('#viewList').onclick=()=>setView('directory')
$('#viewMap').onclick=()=>setView('map')
$('#language').onchange=e=>{
 locale=e.target.value
 try{localStorage.setItem('ogc-lang',locale)}catch{}
 render()
}
let searchTimer
field.oninput=()=>{
 clearTimeout(searchTimer)
 limit=24
 $('#list').scrollTop=0
 list(false)
 searchTimer=setTimeout(()=>list(),350)
}
$('form').onsubmit=e=>{e.preventDefault();field.blur();refresh()}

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
 modal.classList.remove('card')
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
  '<div id="gap"></div><table id="ratings"></table><div class="scroll"></div><button id="fix"></button><small id="scope"></small>',data)
 modal.classList.add('card')
 const url='#club/'+c.id+'/'+route.id
 if(location.hash!==url){
  const action=location.hash.startsWith('#club/')?'replaceState':'pushState'
  history[action]({card:true},'',url)
 }
 const back=document.createElement('button')
 back.className='back'
 back.textContent=t('back')
 back.onclick=()=>modal.close()
 article.prepend(back)
 const lead=document.createElement('small')
 lead.className='kicker'
 lead.textContent=local(c)
 back.after(lead)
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
   expand(false)
   field.value=''
   resetFilters()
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
  const missing=missingText(route,tee)
  $('#gap').textContent=teeName(tee)+' · '+(missing?t('pending')+' · '+missing:t('complete'))
  $('#gap').className=missing?'incomplete':'complete'
  const hole=tee.yards.indexOf(null)
  $('#fix').textContent=missing?t('supply')+(hole>=0&&tee.yards.lastIndexOf(null)===hole?' · '+t('hole')+' '+(hole+1):''):t('fix')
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
  const par=tee.pars??route.pars
  const si=par.map((_,i)=>(tee.strokeIndex??route.strokeIndex)[i]??'–')
  const d=tee.yards.map(y=>y==null?'–':Math.round(y*($('#unit').selectedIndex?0.9144:1)))
  const sum=a=>a.includes('–')?'–':a.reduce((x,y)=>x+y,0)
  let html='<table class="wide">'
  let mobile='<table class="narrow"><tr>'+[t('hole'),t('par'),$('#unit').value,t('si')].map(v=>'<th>'+v+'</th>').join('')+'</tr>'
  const segment=par.length<=9?par.length:Math.ceil(par.length/2)
  for(let start=0;start<par.length;start+=segment){
   const part=a=>a.slice(start,start+segment)
   const title=[9,18].includes(par.length)?(start?t('in'):t('out')):(start+1)+'–'+(start+part(par).length)
   mobile+=part(par).map((v,j)=>'<tr><td>'+[start+j+1,v,d[start+j],si[start+j]].join('</td><td>')+'</td></tr>').join('')
   mobile+='<tr><th>'+[title,sum(part(par)),sum(part(d)),'–'].join('</th><th>')+'</th></tr>'
   html+='<tr><th>'+t('hole')+'</th>'+part(par).map((_,i)=>'<th>'+(i+1+start)+'</th>').join('')+'<th>'+title+'</th></tr>'
   for(const [name,a] of [[t('par'),par],[$('#unit').value,d],[t('si'),si]]){
    html+='<tr><td>'+[name,...part(a),a===si?'–':sum(part(a))].join('</td><td>')+'</td></tr>'
   }
  }
  $('.scroll').innerHTML=html+'</table>'+mobile+'</table><p>'+t('total')+' · '+sum(d)+' '+$('#unit').value+' · '+t('totalPar')+sum(par)+'</p>'
 }
 picker.onchange=selectTee
 $('#unit').onchange=update
 selectTee()
}
function restoreClub(){
 const [,id,route]=location.hash.split('/')
 const club=location.hash.startsWith('#club/')&&directory.find(c=>c.id===id)
 if(club)detail(club,Math.max(0,club.routes.findIndex(r=>r.id===route)))
 else if(modal.open)modal.close()
}
modal.addEventListener('close',()=>{
 if(location.hash.startsWith('#club/')){
  if(history.state?.card)history.back()
  else history.replaceState(null,'',location.pathname+location.search)
 }
})
window.addEventListener('popstate',restoreClub)
render()
restoreClub()
