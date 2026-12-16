const countries=[
['us','United States','美国','Monterey|蒙特雷','Portland|波特兰','Austin|奥斯汀'],
['gb','United Kingdom','英国','Edinburgh|爱丁堡','London|伦敦','York|约克'],
['jp','Japan','日本','Kyoto|京都','Osaka|大阪','Sapporo|札幌'],
['cn','China','中国','Shanghai|上海','Shenzhen|深圳','Beijing|北京'],
['au','Australia','澳大利亚','Sydney|悉尼','Perth|珀斯'],
['ca','Canada','加拿大','Vancouver|温哥华','Toronto|多伦多'],
['fr','France','法国','Nice|尼斯','Paris|巴黎'],
['es','Spain','西班牙','Madrid|马德里','Seville|塞维利亚'],
['ie','Ireland','爱尔兰','Dublin|都柏林'],['nz','New Zealand','新西兰','Auckland|奥克兰'],
['kr','South Korea','韩国','Seoul|首尔'],['de','Germany','德国','Berlin|柏林']]
const par=[4,5,3,4,4,3,5,4,4,5,3,4,4,5,4,3,4,4]
const courses=countries.flatMap(([code,en,cn,...cities],i)=>cities.map((city,j)=>{
 const name=['Amber','Willow','Silver','Cloud','Coral','Cedar','Pearl','Sunset','Fern','Harbour','Maple','Birch'][i]+' '+['Dune','Glen','Grove'][j]+' Golf Club'
 const tees=['blue','white','red'].map((color,idx)=>({
  name:color,group:'men',
  courseRating:[72.4,70.2,68.1][idx],
  slopeRating:[132,125,118][idx],
  holes:par.map((value,k)=>({
   number:k+1,
   yards:value*100-115+(k*37+i*23+j*9)%78+(2-idx)*value*9,
   par:value,
   strokeIndex:[7,3,17,9,1,15,5,11,13,6,18,10,2,4,8,16,12,14][k]
  }))
 }))
 return {sample:true,id:'demo-'+code+'-'+j,code,en,cn,city:city.split('|'),name,route:'Main',holeCount:18,tees}
}))
if (typeof module !== 'undefined') module.exports = courses
