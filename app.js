const $=s=>document.querySelector(s)
let expanded=false, country=null

courses.forEach(validateCourse)
const countries = [...new Set(courses.map(c=>c.code))].map(code=>{
 const group=courses.filter(c=>c.code===code)
 return [code,group[0].en,group[0].cn,...group.map(c=>c.city)]
})
const field=$('input'), modal=$('dialog'), article=$('article')
function render(){
 document.documentElement.lang=locale
 $('#language').value=locale
 $('#browse').textContent=t('browse')
 $('#download').textContent=t('download')
 $('#about').textContent=t('contribute')
 $('h1').innerHTML=t('title')
 $('#intro').textContent=t('intro')
 field.placeholder=t('placeholder')
 field.setAttribute('aria-label',field.placeholder)
 $('#submit').textContent=t('search')
 $('#quick').textContent=t('try')
 for(const city of [['Edinburgh','爱丁堡'],['Kyoto','京都'],['Shanghai','上海']]){
  const b=document.createElement('button')
  b.textContent=place(city)
  b.onclick=()=>{field.value=b.textContent;search()}
  $('#quick').append(b)
 }
 $('#note').textContent=t('preview')
 $('.close').setAttribute('aria-label',t('close'))
 list()
}
function list(){
 const q=field.value.trim().toLowerCase()
 const results=country||q||country===''
 const rows=results?courses.filter(c=>country?c.code===country[0]:[c.code,c.en,c.cn,region(c.code),place(c.city),...c.city,c.name].join(' ').toLowerCase().includes(q)):countries.slice(0,expanded?12:8)
 $('#items').className=results?'results':''
 $('h2').textContent=country?region(country[0]):results?t('courses')+' ('+rows.length+')':t('byCountry')
 $('#more').textContent=results?t('back'):expanded?t('less'):t('more')
 $('#items').replaceChildren()
 if(!rows.length) $('#items').textContent=t('empty')
 for(const r of rows){
  const b=document.createElement('button')
  const n=r.length-3
  b.innerHTML='<img alt="" src="flags/'+(results?r.code:r[0])+'.svg"><span>'+(results?r.name:region(r[0]))+'<small>'+(results?place(r.city)+' · '+t('holes'):t(n===1?'oneCourse':'manyCourses').replace('{n}',n))+'</small></span>'
  b.onclick=()=>{if(results)detail(r);else{country=r;show()}}
  $('#items').append(b)
 }
}
function show(){list();$('h2').focus({preventScroll:true});$('#list').scrollIntoView()}
function search(){country='';show()}
function reset(){country=null;field.value='';show()}
$('#more').onclick=()=>{if(country===null&&!field.value.trim())expanded=!expanded;reset()}
$('#browse').onclick=()=>{expanded=true;reset()}
$('.brand').onclick=()=>{field.value='';country=null;expanded=false;render();window.scrollTo(0,0)}
$('#language').onchange=e=>{
 locale=e.target.value
 try{localStorage.setItem('ogc-lang',locale)}catch{}
 render()
}
field.oninput=()=>{country=null;list()}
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
 modal.scrollTop=0;article.innerHTML='<h2>'+title+'</h2>'+body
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
   link.href='downloads/'+stem+'.'+ext
   link.download='open-golf-courses-'+stem+'.'+ext
  }
  group.append(link)
 }
 article.append(group)
 }
 modal.showModal()
}
$('#download').onclick=()=>popup($('#download').textContent,'<p>'+t('dataset')+'</p>',courses)
function detail(c){
 popup(c.name,'<p>'+place(c.city)+' · '+region(c.code)+' · '+t('scorecard')+'</p><select aria-label="'+t('tee')+'"></select><select id="unit" aria-label="'+t('unit')+'"><option>'+t('yards')+'</option><option>'+t('metres')+'</option></select><div class="scroll"></div>',c)
 const fix=document.createElement('button')
 fix.textContent=t('fix')
 fix.onclick=()=>contribute(c)
 article.insertBefore(fix,article.lastElementChild)
 const picker=$('article select')
 picker.replaceChildren(...c.tees.map(tee=>new Option(t(tee.name)+' · '+t(tee.group),tee.name)))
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
