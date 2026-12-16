function distanceKm(a,b){
 const rad=Math.PI/180
 const h=Math.sin((a.latitude-b.latitude)*rad/2)**2+
  Math.cos(a.latitude*rad)*Math.cos(b.latitude*rad)*Math.sin((a.longitude-b.longitude)*rad/2)**2
 return 12742*Math.asin(Math.sqrt(Math.min(1,h)))
}
if(typeof module!=='undefined') module.exports=distanceKm

let areaBounds=null,atlas,markers,origin=null,request=0,message=''
const distances=new Map(),pins=new Map()
let plotted=[]
function startMap(){
 const el=document.querySelector('#map')
 atlas=L.map(el,{scrollWheelZoom:true,maxZoom:19,zoomSnap:0.25,zoomControl:false}).setView([54,-3],5)
 L.control.zoom({position:'bottomright'}).addTo(atlas)
 if(location.protocol!=='file:'){
  const tiles=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{
   maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).addTo(atlas)
  tiles.on('tileerror',()=>{$('#mapNotice').textContent=t('tileError')})
 }else $('#mapNotice').textContent=t('tileError')
 markers=L.layerGroup().addTo(atlas)
 atlas.on('moveend',()=>{drawPins();$('#here').hidden=false})
 $('#here').onclick=()=>{
  areaBounds=atlas.getBounds()
  origin=null
  request++
  message=''
  $('#without').checked=false
  limit=24
  list(false)
  $('#here').hidden=true
  $('#list').scrollTop=0
 }
 atlas.on('click',e=>setOrigin({latitude:e.latlng.lat,longitude:e.latlng.lng}))
 $('#locate').onclick=()=>{
  const ticket=++request
  message='locating'
  $('#geoStatus').textContent=t(message)
  function fail(){
   if(ticket!==request)return
   message='denied'
   $('#geoStatus').textContent=t(message)
  }
  $('#clearOrigin').hidden=false
  if(!navigator.geolocation)return fail()
  navigator.geolocation.getCurrentPosition(({coords})=>{
   if(ticket===request) setOrigin({latitude:coords.latitude,longitude:coords.longitude})
  },fail,{timeout:10000,maximumAge:60000})
 }
 $('#radius').onchange=refresh
 $('#precise').onchange=()=>{$('#without').checked=false;refresh()}
 $('#clearOrigin').onclick=()=>setOrigin(null)
}
function setOrigin(point){
 request++
 message=''
 areaBounds=null
 if(point)$('#without').checked=false
 origin=point
 refresh()
}
function mapRows(rows,refit){
 distances.clear()
 if(typeof L==='undefined'){
  $('#mapNotice').textContent=t('tileError')
  $('.mapTools').hidden=true
  $('#preciseLabel').textContent=t('precise')
  return $('#precise').checked?rows.filter(c=>c.mapPoint?.precision==='club'):rows
 }
 const first=!atlas
 if(first)startMap()
 for(const [selector,key] of [['in','zoomIn'],['out','zoomOut']]){
  const b=$('.leaflet-control-zoom-'+selector)
  b.title=t(key)
  b.setAttribute('aria-label',t(key))
 }
 if($('#mapNotice').textContent)$('#mapNotice').textContent=t('tileError')
 atlas.invalidateSize()
 markers.clearLayers()
 for(const id of ['locate','clearOrigin','legend','mapHelp']) $('#'+id).textContent=t(id)
 $('#preciseLabel').textContent=t('precise')
 $('#radius').setAttribute('aria-label',t('radius'))
 $('#range').hidden=!origin
 $('#clearOrigin').hidden=!origin&&!message&&!areaBounds
 $('#geoStatus').textContent=message?t(message):origin?t('straight'):''
 const mapped=rows.filter(c=>c.mapPoint)
 const bounds=[]
 const visible=origin||areaBounds||$('#precise').checked?[]:rows.filter(c=>!c.mapPoint)
 if(origin){
  const pos=[origin.latitude,origin.longitude]
  const radius=L.circle(pos,{radius:Number($('#radius').value)*1000,weight:1.5,color:'#185bdb',fillOpacity:.05,interactive:false}).addTo(markers)
  bounds.push(radius.getBounds().getNorthEast(),radius.getBounds().getSouthWest())
  bounds.push(pos)
  L.circleMarker(pos,{radius:9,weight:3,color:'#fff',fillOpacity:1,fillColor:'#185bdb'}).addTo(markers)
 }
 for(const c of mapped){
  const point=c.mapPoint, exact=point.precision==='club'
  if(!exact&&$('#precise').checked)continue
  if(origin){
   const km=distanceKm(origin,point)
   if(km>Number($('#radius').value))continue
   distances.set(c.id,km)
  }
  const pos=[point.latitude,point.longitude]
  if(areaBounds&&!areaBounds.contains(pos))continue
  visible.push(c)
  bounds.push(pos)
 }
 plotted=visible.filter(c=>c.mapPoint)
 if((first||refit)&&bounds.length&&!areaBounds){
  atlas.fitBounds(bounds,{padding:[36,78],maxZoom:13,animate:false})
  $('#here').hidden=true
 }
 drawPins()
 return visible
}
function highlight(c,on){
 pins.get(c.id)?.getElement()?.classList.toggle('lit',on)
}
const pinLayer=typeof L==='undefined'?null:L.layerGroup()
function drawPins(){
 if(!atlas||!pinLayer)return
 if(!atlas.hasLayer(pinLayer))pinLayer.addTo(atlas)
 pinLayer.clearLayers()
 pins.clear()
 const groups=new Map()
 const zoom=atlas.getZoom()
 for(const c of plotted){
  const p=c.mapPoint
  const {x,y}=atlas.project([p.latitude,p.longitude])
  const cell=[Math.floor(x/80),Math.floor(y/80)].join('/')
  if(!groups.has(cell))groups.set(cell,[])
  groups.get(cell).push(c)
 }
 for(const group of groups.values()){
  const n=group.length,c=group[0], exact=c.mapPoint.precision==='club'
  const coords=group.map(({mapPoint:p})=>[p.latitude,p.longitude])
  const bounds=L.latLngBounds(coords)
  const label=n>1?format('manyCourses',n):c.name+' · '+t(exact?'exact':'approx')
  const size=n>1?32+Math.min(12,Math.floor(Math.sqrt(n))):21
  const icon=L.divIcon({className:'pin '+(n>1?'cluster':exact?'exact':'approx'),html:n>1?String(n):'',iconSize:[size,size]})
  const marker=L.marker(bounds.getCenter(),{icon,title:label}).addTo(pinLayer)
  marker.getElement().setAttribute('aria-label',label)
  marker.on('click',()=>{
   if(n===1)return detail(c)
   if(zoom<atlas.getMaxZoom()&&!bounds.getNorthEast().equals(bounds.getSouthWest())){
    atlas.fitBounds(bounds,{maxZoom:18,padding:[30,60]})
    return
   }
   popup(label,'')
   for(const row of group){
    const b=document.createElement('button')
    b.textContent=row.name
    b.onclick=()=>detail(row)
    article.append(b)
   }
  })
  for(const row of group)pins.set(row.id,marker)
 }
}
