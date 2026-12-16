"""One-time offline import. Only explicitly listed public facts may leave the source."""
import json
import re
import sys
import unicodedata
from pathlib import Path

SCOTLAND = set("""aberdeen-city aberdeenshire angus argyll-and-bute city-of-edinburgh clackmannanshire
dumfries-and-galloway east-ayrshire east-dunbartonshire east-lothian east-renfrewshire falkirk
fife glasgow-city highland inverclyde midlothian moray na-h-eileanan-siar north-ayrshire
north-lanarkshire orkney-islands perth-and-kinross renfrewshire scottish-borders shetland-islands
south-ayrshire south-lanarkshire stirling west-dunbartonshire west-lothian""".split())
WALES = set("""bridgend caerphilly cardiff carmarthenshire ceredigion conwy denbighshire gwynedd
isle-of-anglesey newport pembrokeshire powys rhondda-cynon-taf swansea vale-of-glamorgan wrexham""".split())
COUNTIES = """England|Scotland|Wales|Northern Ireland|UK|United Kingdom|Great Britain|Aberdeenshire|
Angus|Argyll|Ayrshire|Banffshire|Bedfordshire|Berkshire|Berwickshire|Buckinghamshire|Bucks|Caithness|
Cambridgeshire|Carmarthenshire|Ceredigion|Cheshire|Clackmannanshire|Cornwall|Cumbria|Denbighshire|
Derbyshire|Devon|Dorset|Dumfries & Galloway|Dumfriesshire|Dunbartonshire|East Lothian|Essex|Fife|
Flintshire|Glamorgan|Gloucestershire|Greater Manchester|Gwynedd|Hampshire|Hants|Hertfordshire|
Highland|Highlands|Inverness-shire|Kent|Kincardineshire|Kirkcudbrightshire|Lanarkshire|Lancashire|
Leicestershire|Lincolnshire|Merseyside|Middlesex|Midlothian|Moray|Norfolk|Northumberland|
Oxfordshire|Pembrokeshire|Perthshire|Powys|Renfrewshire|Roxburghshire|Scottish Borders|Shropshire|
Somerset|Stirlingshire|Suffolk|Surrey|Sussex|Tyne & Wear|Tyne and Wear|West Lothian|Wiltshire|
Yorkshire|East Riding of Yorkshire|Co Durham|Co. Durham|County Durham|Co. Down|County Down|
E. Yorks.|Herts|Oxon|Berks|Glos|Salop|Vale of Glamorgan|Mid Glamorgan|Gwent|The Trossachs|Sutherland|Selkirkshire|Ross-shire|Outer Hebrides|Inverclyde|Nottinghamshire|Herefordshire|E. Yorks|Cleveland|Royal Deeside|Borders|East Renfrewshire""".replace('\n','')
SKIP = re.compile(r'(?:(?:East|West|North|South) )?(?:'+COUNTIES.replace('.',r'\.')+')',re.I)


def city_from(address):
    address = re.sub(r'\b[A-Z]{1,2}\d[A-Z\d]?\s*[\dO][A-Z]{2}\b','',address,flags=re.I)
    for piece in reversed(address.split(',')):
        city = re.sub('^(near |nr[. ]+|by )','',piece.strip(' .'),flags=re.I)
        if not city or SKIP.fullmatch(city):
            continue
        if re.search(r'\d| (road|rd|lane|street|drive|golf club|estate|avenue|parkway)$',city,re.I):
            break
        return city if not city.isupper() else city.title()
    return 'Unassigned'


def save(file, data):
    with file.open('x',encoding='utf8',newline='\n') as out:
        json.dump(data,out,ensure_ascii=False,indent=2)
        out.write('\n')


def take(obj, keys):
    return {k:obj[k] for k in keys.split() if k in obj}


def rating(item):
    result = take(item,'courseRating slopeRating source segment')
    group = (item.get('group') or '').lower().replace('’',"'")
    if group in ('men',"men's",'mens','male','gents','m'):
        result['group'] = 'men'
    elif group in ('women',"women's",'female','ladies',"ladies'",'w','l','f'):
        result['group'] = 'women'
    elif group:
        raise ValueError(group)
    return result


def migrate(path, target):
    src = json.loads(path.read_text(encoding='utf-8-sig'))
    district = path.parent.name
    region = 'sct' if district in SCOTLAND else 'wls' if district in WALES else 'nir' if district=='down' else 'eng'
    city = {
        'Helensburgh Golf Club':'Helensburgh', 'Leadhills Golf Club':'Leadhills',
        'Longniddry Golf Club':'Longniddry', 'Strathpeffer Spa Golf Club':'Strathpeffer',
        'Tobermory Golf Club':'Tobermory', 'Fulneck Golf Club':'Fulneck',
        'Archerfield Links':'Dirleton', 'Grange Fell Golf Club':'Grange over Sands',
    }.get(src['name'], city_from(src['address']))
    city = {'Blackburn Lancashire':'Blackburn', 'Bramhall. Stockport':'Stockport',
            'Peebles near Edinburgh':'Peebles'}.get(city,city)
    slug = unicodedata.normalize('NFKD',city).encode('ascii','ignore').decode().lower()
    slug = re.sub('[^a-z0-9]+','-',slug).strip('-')
    club = take(src,'id name address reviewed sources locationSource')
    if 'location' in src:
        club['location'] = take(src['location'],'latitude longitude')
    club.update(code='gb',region=region,district=district,city={'en':city},cityId=slug,
                permission='Public redistribution of factual data confirmed by catalog owner, 2026-12-16')
    folder = target/'gb'/region/slug/club['id']
    folder.mkdir(parents=True,exist_ok=True)
    save(folder/'club.json',club)
    extra = src.get('verification',{}).get('nineHoleRatings',[])
    used = 0
    for original in src['routes']:
        route = take(original,'id name pars strokeIndex')
        route['name'] = route['name'].strip() or route['id']
        route['tees'] = []
        for entry in original['tees']:
            tee = take(entry,'id name color yards')
            tee['ratings'] = [rating(i) for i in entry.get('ratings',[])]
            for item in extra:
                if item['routeID']==route['id'] and item['teeID']==tee['id']:
                    used += 1
                    tee.setdefault('nineHoleRatings',[]).append(rating(item))
            route['tees'].append(tee)
        save(folder/(route['id']+'.json'),route)
    if used!=len(extra):
        raise ValueError(('unmatched ratings',path,used,len(extra)))


if __name__=='__main__':
    for file in sorted(Path(sys.argv[1]).glob('clubs/GB/*/*.json')):
        migrate(file,Path(sys.argv[2]))
