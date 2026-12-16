$('#about').onclick=()=>contribute()
function contribute(course,route,tee,missing){
 const title=course?(missing?t('supply'):t('fix')):t('contribute')
 popup(title,`
 <p>${t('draft')}</p>
 <a id="guide" href="https://github.com/Zuwei-Wang/OpenGolfCourses/blob/main/CONTRIBUTING.md" target="_blank" rel="noopener noreferrer"></a>
 <p id="context" hidden></p>
 <form id="suggest">
 <label>${t('action')}
 <select name="kind">
 <option value="add">${t('add')}</option>
 <option value="fix">${t('correct')}</option>
 </select></label>
 <label>${t('club')}<input name="club" required maxlength="140"></label>
 <label>${t('city')}<input name="place" required maxlength="140"></label>
 <label><span id="prompt"></span><textarea name="notes" rows="3" maxlength="1500" required></textarea></label>
 <label>${t('source')}<input name="source" type="url" placeholder="https://" required maxlength="1000"></label>
 <small>${t('privacy')}</small>
 <button>${t('review')} →</button>
 </form><section id="review" hidden></section>`)
 const form=$('#suggest'), f=form.elements
 $('#guide').textContent=t('guide')+' ↗'
 const context=course?[
  course.id,route.name+' ('+route.id+')',
  t('tee')+' · '+tee.name+' ('+tee.id+')',
  tee.group?t('group')+' · '+t(tee.group):'',
  missing?t('pending')+' · '+missing:''
 ].filter(Boolean).join('\n'):''
 if(course){
  $('#context').textContent=context
  $('#context').hidden=false
  f.kind.value='fix'
  f.club.value=course.name
  f.place.value=local(course)
  f.kind.selectedOptions[0].textContent=title
  f.kind.disabled=true
 }
 f.kind.onchange=()=>{
  const fix=f.kind.value==='fix'
  $('#prompt').textContent=fix?t('change'):t('describe')
  f.notes.placeholder=fix?t('correctionExample'):t('example')
 }
 f.kind.onchange()
 for(const input of form.querySelectorAll('input,textarea')){
  input.oninput=()=>{
   const value=input.value.trim()
   let error=value?'':t('required')
   if(input===f.source){
    try{
     const url=new URL(value)
     if(!['http:','https:'].includes(url.protocol)||url.username||url.password) error=t('link')
    }catch{error=t('link')}
   }
   input.setCustomValidity(error)
  }
 }
 form.onsubmit=e=>{
  e.preventDefault()
  const draft=[f.kind.selectedOptions[0].textContent,f.club.value,f.place.value,context,f.notes.value,f.source.value].filter(Boolean).join('\n\n')
  form.hidden=true
  const box=$('#review')
  box.hidden=false
  box.innerHTML='<pre></pre><button id="edit">'+t('edit')+'</button> <button id="export">'+t('save')+'</button>'
  $('pre').textContent=draft
  const url=new URL('https://github.com/Zuwei-Wang/OpenGolfCourses/issues/new')
  url.searchParams.set('template','course.md')
  url.searchParams.set('title',f.kind.selectedOptions[0].textContent+' · '+f.club.value)
  url.searchParams.set('body',draft)
  if(url.href.length>7000){
   url.searchParams.delete('body')
   const hint=document.createElement('p')
   hint.textContent=t('longDraft')
   box.append(hint)
  }
  const link=document.createElement('a')
  link.id='issue'
  link.href=url.href
  link.target='_blank'
  link.rel='noopener noreferrer'
  link.textContent=t('openIssue')
  box.append(link)
  $('#edit').onclick=()=>{box.hidden=true;form.hidden=false;f.notes.focus()}
  $('#export').onclick=()=>save(draft,true)
  link.focus()
 }
}
