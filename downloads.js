function downloadLinks(data,stem){
 const group=document.createElement('section')
 group.className='downloads'
 const caption=document.createElement('small')
 caption.textContent=t('sample')
 group.append(caption)
 const filename=stem.replaceAll('/','-')
 for(const [ext,label] of Object.entries({json:'JSON',csv:'CSV',xlsx:'Excel',sqlite:'SQLite'})){
  const link=document.createElement(ext==='json'?'button':'a')
  link.textContent=label
  if(ext==='json') link.onclick=()=>save(data,false,filename)
  else {
   link.href=new URL('downloads/', $('#catalog').src).href+stem+'.'+ext
   link.download='open-golf-courses-'+filename+'.'+ext
  }
  group.append(link)
 }
 return group
}
function downloadPicker(initial='all',selection=''){
 popup(t('download'),'<p id="description"></p><div id="choices"><select id="scopeType"></select><select id="scopeValue"></select></div><strong id="chosen"></strong><p id="summary"></p><div id="files"></div><p id="packLinks"></p>')
 $('#description').textContent=t('ratedOnly')
 const type=$('#scopeType'),value=$('#scopeValue')
 type.setAttribute('aria-label',t('scope'))
 value.setAttribute('aria-label',t('selection'))
 const labels={all:'global',country:'country',region:'area',city:'town',club:'club',route:'route',tee:'tee'}
 for(const [id,key] of Object.entries(labels)) type.add(new Option(t(key),id))
 type.value=initial
 function populate(){
  const groups=new Map()
  function add(stem,label,c){
   if(!groups.has(stem)) groups.set(stem,{label,records:[]})
   groups.get(stem).records.push(c)
  }
  for(const c of courses){
   const area=c.code+'/'+c.region
   const name=c.name+' · '+c.route
   switch(type.value){
    case 'all':add('all',t('global'),c); break
    case 'country':add('country/'+c.code,region(c.code),c); break
    case 'region':add('region/'+area,place(c.area)+' · '+region(c.code),c); break
    case 'city':add('city/'+cityKey(c),local(c),c); break
    case 'club':add('club/'+c.clubId,c.name+' · '+place(c.city),c); break
    case 'route':add(c.id,name,c); break
    case 'tee':
     for(const tee of c.tees){
      add(['tee',c.id,tee.id,tee.group].join('/'),[name,teeName(tee),t(tee.group)].join(' · '),{...c,tees:[tee]})
     }
   }
  }
  const collator=new Intl.Collator(locale)
  const options=[...groups].sort((a,b)=>collator.compare(a[1].label,b[1].label))
  value.replaceChildren(...options.map(([id,g])=>new Option(g.label,id)))
  value.hidden=type.value==='all'
  if(groups.has(selection)) value.value=selection
  value.onchange=()=>{
   const {label,records}=groups.get(value.value)
   $('#chosen').textContent=type.value==='all'?'':label
   $('#summary').textContent=t('dataset').replace('{clubs}',new Set(records.map(c=>c.clubId)).size).replace('{routes}',records.length)
   $('#files').replaceChildren(downloadLinks(['tee','route'].includes(type.value)?records[0]:records,value.value))
  }
  value.onchange()
 }
 type.onchange=populate
 populate()
 const pack=$('#packLinks')
 const a=document.createElement('a')
 a.download='open-golf-courses-v1.zip'
 a.href=new URL('packages/'+a.download,$('#catalog').src).href
 a.textContent=t('pack')+' ↓ ZIP'
 pack.append(a,document.createElement('br'),t('allIndex')+' · JSON / SQLite / GeoJSON')
}
