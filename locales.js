function matchLanguage(preferences,available){
 for(const tag of preferences){
  try{
   const language=new Intl.Locale(tag)
   const code=language.language==='zh'?'zh-'+language.maximize().script:language.language
   if(available.includes(code))return code
  }catch{}
 }
 return 'en'
}
function preferredLocale(){
 try{
  const saved=localStorage.getItem('ogc-lang')
  if(Object.hasOwn(translations,saved))return saved
 }catch{}
 return matchLanguage(navigator.languages,Object.keys(translations))
}
const regions=new Map()
const region=code=>{
 if(!regions.has(locale))regions.set(locale,new Intl.DisplayNames([locale],{type:'region'}))
 return regions.get(locale).of(code.toUpperCase())
}
const place=names=>names[locale]||(locale==='zh-Hans'&&names.zh)||names.en
const t=key=>translations[locale][key]??translations.en[key]??key
let locale='en'
if(typeof module!=='undefined')module.exports={matchLanguage}
else{
 const picker=document.querySelector('#language')
 for(const code of Object.keys(translations)){
  const name=new Intl.DisplayNames([code],{type:'language'}).of(code)
  const label={'zh-Hans':'简体中文','zh-Hant':'繁體中文'}[code]||name
  picker.add(new Option(label,code))
 }
 locale=preferredLocale()
}
