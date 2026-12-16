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
function swingDownload(route,tee){
 const link=$('#swingFile')
 const group=tee.group||'unrated'
 const stem=route.id+'-'+group
 link.download=stem+'.swingcourse'
 link.href=new URL('swingplus/'+route.id+'/'+group+'.swingcourse',$('#catalog').src).href
 link.textContent=t('swingFile')+' · '+(tee.group?t(tee.group):t('noRating'))
 const aliases=route.tees.some(item=>item.id==='yellow'&&item.color==='yellow'&&item.name==='Yellow')
 const separate=route.tees.some(item=>item.color==='gold')
 $('#swingNote').textContent=[t('nativeHint'),aliases?t(separate?'separateYellow':'goldAlias'):''].join(' ')
}
