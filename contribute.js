$('#about').onclick=()=>contribute()
function contribute(course){
 const title=course?t('fix'):t('contribute')
 popup(title,`
 <p>${t('draft')}</p>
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
 if(course){
  f.kind.value='fix'
  f.club.value=course.name
  f.place.value=place(course.city)+' · '+region(course.code)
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
   if(input===f.source && !/^https?:\/\/[^/]/i.test(value))error=t('link')
   input.setCustomValidity(error)
  }
 }
 form.onsubmit=e=>{
  e.preventDefault()
  const draft=[f.kind.selectedOptions[0].textContent,f.club.value,f.place.value,f.notes.value,f.source.value].join('\n\n')
  form.hidden=true
  const box=$('#review')
  box.hidden=false
  box.innerHTML='<pre></pre><button id="edit">'+t('edit')+'</button> <button id="export">'+t('save')+'</button>'
  $('pre').textContent=draft
  $('#edit').onclick=()=>{box.hidden=true;form.hidden=false;f.notes.focus()}
  $('#export').onclick=()=>save(draft,true)
  $('#export').focus()
 }
}
