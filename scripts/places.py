"""Bootstrap geographic registries with pycountry==26.2.16 and Node ICU."""
import json
import subprocess
from pathlib import Path
import pycountry

cn = dict(pair.split(':') for pair in """
AH:安徽 BJ:北京 CQ:重庆 FJ:福建 GD:广东 GS:甘肃 GX:广西 GZ:贵州 HA:河南 HB:湖北
HE:河北 HI:海南 HK:香港 HL:黑龙江 HN:湖南 JL:吉林 JS:江苏 JX:江西 LN:辽宁 MO:澳门
NM:内蒙古 NX:宁夏 QH:青海 SC:四川 SD:山东 SH:上海 SN:陕西 SX:山西 TJ:天津
TW:台湾 XJ:新疆 XZ:西藏 YN:云南 ZJ:浙江
""".split())
gb = {'ENG':'英格兰','SCT':'苏格兰','WLS':'威尔士','NIR':'北爱尔兰'}
codes = sorted(c.alpha_2 for c in pycountry.countries if c.alpha_2 not in ('TW','HK','MO'))
names = json.loads(subprocess.check_output(['node','-e',"""
const codes=JSON.parse(process.argv[1])
const names=['en','zh-Hans','ja'].map(lang=>new Intl.DisplayNames(lang,{type:'region'}))
console.log(JSON.stringify(codes.map(code=>names.map(n=>n.of(code)))))
""",json.dumps(codes)]))
for code, labels in zip(codes, names):
    areas = {}
    for item in sorted(pycountry.subdivisions.get(country_code=code) or [], key=lambda s:s.code):
        key = item.code.split('-',1)[1]
        if code=='GB' and key not in gb:
            continue
        area = {'en':item.name}
        if code=='CN':
            area = {'en':{'HK':'Hong Kong','MO':'Macao','TW':'Taiwan'}.get(key,item.name),'zh':cn[key]}
        if code=='GB':
            area['en'] = item.name.split(' [')[0]
            area['zh'] = gb[key]
        areas[key.lower()] = area
    root = Path('data',code.lower())
    root.mkdir(parents=True,exist_ok=True)
    record = {'code':code.lower(),'name':dict(zip(('en','zh','ja'),labels)), 'regions':areas}
    path = root / 'regions.json'
    if path.exists():
        # Preserve manually maintained translations when refreshing base labels.
        previous = json.loads(path.read_text(encoding='utf8'))
        record['name'] = {**previous['name'], **record['name']}
        for key, labels in areas.items():
            areas[key] = {**previous['regions'].get(key, {}), **labels}
    path.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
