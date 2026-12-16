function distanceKm(a,b){
 const rad=Math.PI/180
 const h=Math.sin((a.latitude-b.latitude)*rad/2)**2+
  Math.cos(a.latitude*rad)*Math.cos(b.latitude*rad)*Math.sin((a.longitude-b.longitude)*rad/2)**2
 return 12742*Math.asin(Math.sqrt(Math.min(1,h)))
}
if(typeof module!=='undefined') module.exports=distanceKm

let atlas,markers,origin=null,request=0,message=''
const distances=new Map()
function startMap(){
 const el=document.querySelector('#map')
 atlas=L.map(el,{scrollWheelZoom:false}).setView([54,-3],5)
 if(location.protocol!=='file:'){
  const tiles=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{
   maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).addTo(atlas)
  tiles.on('tileerror',()=>{$('#mapNotice').textContent=t('tileError')})
 }else $('#mapNotice').textContent=t('tileError')
 markers=L.layerGroup().addTo(atlas)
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
  if(!navigator.geolocation)return fail()
  navigator.geolocation.getCurrentPosition(({coords})=>{
   if(ticket===request) setOrigin({latitude:coords.latitude,longitude:coords.longitude})
  },fail,{timeout:10000,maximumAge:60000})
 }
 $('#radius').onchange=$('#precise').onchange=()=>{limit=24;list()}
 $('#clearOrigin').onclick=()=>setOrigin(null)
}
function setOrigin(point){
 request++
 message=''
 origin=point
 limit=24
 list()
}
function mapRows(rows){
 const active=mode==='map'
 $('#explorer').hidden=!active
 distances.clear()
 if(!active){
  if(atlas){request++;origin=null;message='';markers.clearLayers()}
  return rows
 }
 if(!atlas) startMap()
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
 $('#radius').disabled=!origin
 $('#clearOrigin').hidden=!origin&&!message
 $('#geoStatus').textContent=message?t(message):origin?t('straight'):''
 const mapped=rows.filter(c=>c.mapPoint)
 $('#coverage').textContent=t('mapped').replace('{mapped}',mapped.length).replace('{total}',rows.length)
 const bounds=[]
 const visible=[]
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
  visible.push(c)
  const pos=[point.latitude,point.longitude]
  bounds.push(pos)
  const tooltip=document.createElement('span')
  tooltip.textContent=c.name+' · '+t(exact?'exact':'approx')
  L.circleMarker(pos,{radius:exact?8:6,weight:1.5,color:'white',fillOpacity:.94,
   fillColor:exact?'#006244':'#b96510',bubblingMouseEvents:false})
   .bindTooltip(tooltip).on('click',()=>detail(c)).addTo(markers)
 }
 if(bounds.length)atlas.fitBounds(bounds,{padding:[22,22],maxZoom:13,animate:false})
 return visible
}
