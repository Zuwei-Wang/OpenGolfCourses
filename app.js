const $=s=>document.querySelector(s)
const field=$('input'), modal=$('dialog'), article=$('article')
const levels=['code','region','cityId','clubId']
const flags=new Set('au ca cn de es fr gb ie jp kr nz us'.split(' '))
let path=[], expanded=false
courses.forEach(validateCourse)
const count=rows=>new Set(rows.map(c=>c.clubId)).size
const totals=key=>t(key).replace('{clubs}',count(courses)).replace('{routes}',courses.length)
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
 for(const c of courses){
  const name=place(c.city)
  if(!cities.has(name)) cities.set(name,new Set())
  cities.get(name).add(c.clubId)
 }
 for(const [name] of [...cities].sort((a,b)=>b[1].size-a[1].size).slice(0,3)){
  const b=document.createElement('button')
  b.textContent=name
  b.onclick=()=>{field.value=name;search()}
  $('#quick').append(b)
 }
 $('#note').textContent=totals('preview')
 $('.close').setAttribute('aria-label',t('close'))
 list()
}
function list(){
 const q=field.value.trim().toLowerCase()
 const rows=courses.filter(c=>path.every((value,i)=>c[levels[i]]===value) &&
  (!q || [c.code,c.en,c.cn,region(c.code),...Object.values(c.area),...Object.values(c.city),
          c.district,c.name,c.route,c.address].join(' ').toLowerCase().includes(q)))
 const depth=q ? 3 : path.length
 const key=levels[depth] || 'id'
 const groups=new Map()
 for(const c of rows){
  if(!groups.has(c[key])) groups.set(c[key],[])
  groups.get(c[key]).push(c)
 }
 const label=c=>[region(c.code),place(c.area),place(c.city),c.name,c.route]
 $('h2').textContent=q?t('courses')+' ('+groups.size+')':depth?label(rows[0])[depth-1]:t('byCountry')
 $('#more').hidden=!q&&!depth&&groups.size<=8
 $('#more').textContent=q||depth?t('back'):expanded?t('less'):t('more')
 $('#items').className=depth>=3?'results':''
 $('#items').replaceChildren()
 if(!rows.length) $('#items').textContent=t('empty')
 const visible=[...groups.values()].sort((a,b)=>label(a[0])[depth].localeCompare(label(b[0])[depth],locale))
 for(const group of !depth&&!expanded?visible.slice(0,8):visible){
  const c=group[0], n=count(group)
  const b=document.createElement('button')
  if(flags.has(c.code)){
   const img=document.createElement('img')
   img.alt=''
   img.src='flags/'+c.code+'.svg'
   b.append(img)
  }
  const title=document.createElement('span'), sub=document.createElement('small')
  title.textContent=label(c)[depth]
  sub.textContent=depth===4?t('holes').replace('{n}',c.holeCount):
   depth===3?place(c.city)+' · '+place(c.area)+' · '+t('routes').replace('{n}',group.length):
   t(n===1?'oneCourse':'manyCourses').replace('{n}',n)
  title.append(sub)
  b.append(title)
  b.onclick=()=>{
   if(depth===4 || (depth===3 && group.length===1)) return detail(c)
   path=levels.slice(0,depth+1).map(k=>c[k])
   if(q){field.dataset.previous=field.value;field.value=''}
   show()
  }
  $('#items').append(b)
 }
}
function show(){list();$('h2').focus({preventScroll:true});$('#list').scrollIntoView()}
function search(){path=[];delete field.dataset.previous;show()}
function reset(){path=[];field.value='';delete field.dataset.previous;show()}
$('#more').onclick=()=>{
 if(field.dataset.previous){field.value=field.dataset.previous;search()}
 else if(field.value.trim()) reset()
 else if(path.length){path.pop();show()}
 else {expanded=!expanded;show()}
}
$('#browse').onclick=()=>{expanded=true;reset()}
$('.brand').onclick=()=>{field.value='';path=[];delete field.dataset.previous;expanded=false;render();window.scrollTo(0,0)}
$('#language').onchange=e=>{
 locale=e.target.value
 try{localStorage.setItem('ogc-lang',locale)}catch{}
 render()
}
field.oninput=()=>{path=[];delete field.dataset.previous;list()}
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
 modal.showModal()
}
$('#download').onclick=()=>popup($('#download').textContent,'<p>'+totals('dataset')+'</p>',courses)
function detail(c){
 popup(c.name,'<p id="location"></p><select aria-label="'+t('tee')+'"></select><select id="unit" aria-label="'+t('unit')+'"><option>'+t('yards')+'</option><option>'+t('metres')+'</option></select><div class="scroll"></div>',c)
 const source=document.createElement('a')
 source.textContent=t('reference')
 source.href=c.source
 source.target='_blank'
 source.rel='noopener noreferrer'
 $('#location').append([c.route,place(c.city),place(c.area),region(c.code),t('scorecard')].join(' · ')+' · ',source)
 const fix=document.createElement('button')
 fix.textContent=t('fix')
 fix.onclick=()=>contribute(c)
 article.insertBefore(fix,article.lastElementChild)
 const picker=$('article select')
 picker.replaceChildren(...c.tees.map(tee=>new Option(tee.name+' · '+t(tee.group),tee.name)))
 function update(){
 const tee=c.tees[picker.selectedIndex]
 const par=tee.holes.map(h=>h.par)
 const si=tee.holes.map(h=>h.strokeIndex)
 const d=tee.holes.map(h=>Math.round(h.yards*($('#unit').selectedIndex ? 0.9144 : 1)))
 const sum=a=>a.reduce((x,y)=>x+y,0)
 let html='<table>'
 for(let start=0;start<c.holeCount;start+=9){
 const part=a=>a.slice(start,start+9)
 html+='<tr><th>'+t('hole')+'</th>'+part(par).map((_,i)=>'<th>'+(i+1+start)+'</th>').join('')+'<th>'+ (start?t('in'):t('out'))+'</th></tr>'
 for(const [label,a] of [[t('par'),par],[$('#unit').value,d],[t('si'),si]]) html+='<tr><td>'+[label,...part(a),a===si?'–':sum(part(a))].join('</td><td>')+'</td></tr>'
 }
 $('.scroll').innerHTML='<p class="rating">'+t('cr')+' '+tee.courseRating+' · '+t('sr')+' '+tee.slopeRating+'</p>'+html+'</table><p>'+t('total')+' · '+sum(d)+' '+$('#unit').value+' · '+t('totalPar')+sum(par)+'</p>'
 }
 $('article select').onchange=$('#unit').onchange=update
 update()
}
render()
