"""Validate all source records, then select complete rated tees for publication."""
import json
from pathlib import Path
from urllib.parse import urlsplit
from bundle import map_point

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path("data")
SCHEMA = json.loads(Path("schema/catalog.json").read_text(encoding="utf8"))
Draft202012Validator.check_schema(SCHEMA)
VALIDATORS = {
    key: Draft202012Validator({"$defs": SCHEMA["$defs"], "$ref": "#/$defs/"+key},
                              format_checker=FormatChecker())
    for key in ("registry", "club", "route")
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path, kind):
    def unique(pairs):
        values = {}
        for key, item in pairs:
            require(key not in values, f"{path}: duplicate JSON key {key}")
            values[key] = item
        return values

    def invalid_number(token):
        raise ValueError(f"{path}: invalid number {token}")

    value = json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique,
                       parse_constant=invalid_number)
    error = next(VALIDATORS[kind].iter_errors(value), None)
    if error:
        raise ValueError(f"{path} {error.json_path}: {error.message}")
    return value


def tee_options(route):
    """Keep incomplete tees without inventing groups or ratings."""
    for tee in route["tees"]:
        ratings = list(tee["ratings"])
        if len(route["pars"]) == 9:
            ratings.extend(tee.get("nineHoleRatings", []))
        full = [rating for rating in ratings if "segment" not in rating]
        for rating in full or [{}]:
            yield {**{k:tee[k] for k in ("id","name","color","yards","strokeIndex","pars") if k in tee}, **rating}


def rated_tees(route):
    n = len(route["pars"])
    si = route["strokeIndex"]
    require(not si or sorted(si) == list(range(1,n+1)), "invalid strokeIndex")
    ids, pairs = set(), set()
    for tee in route["tees"]:
        require(tee["id"] not in ids, "duplicate tee ID")
        ids.add(tee["id"])
        if "strokeIndex" in tee:
            require(sorted(tee["strokeIndex"])==list(range(1,n+1)),tee["id"]+" strokeIndex")
        require(len(tee["yards"]) == n, tee["id"]+" yard count")
        require(len(tee.get("pars", route["pars"])) == n, tee["id"]+" par count")
    for tee in tee_options(route):
        if not tee.get("group"):
            continue
        pair = (tee["name"].strip().casefold(),tee["group"])
        require(pair not in pairs, f"duplicate tee/group {pair}")
        pairs.add(pair)
        effective = tee.pop("strokeIndex",si)
        if not effective or None in tee["yards"]:
            continue
        yards = tee.pop("yards")
        pars = tee.pop("pars", route["pars"])
        yield dict(**tee, holes=[
            dict(number=i+1,par=par,yards=yards[i],strokeIndex=effective[i])
            for i,par in enumerate(pars)
        ])


def catalog(root=ROOT, *, directory=None, records=None):
    centroids = json.loads(Path("gb-postcodes.json").read_text(encoding="utf8"))
    files = set(root.rglob("*.json"))
    places = {}
    for path in sorted(root.glob("*/regions.json")):
        item = read(path,"registry")
        require(item["code"] == path.parent.name, path)
        places[item["code"]] = item
        files.remove(path)
    require(len(places)==246 and not {"tw","mo","hk"} & places.keys(), "country registry")
    require({"tw","hk","mo"} <= places["cn"]["regions"].keys(), "China regions")
    clubs, routes, published = set(), set(), []
    for path in sorted(root.glob("*/*/*/*/club.json")):
        club = read(path,"club")
        files.remove(path)
        code, region = club["code"], club["region"]
        country = places[code]
        require(region in country["regions"] or (not country["regions"] and region=="national"),path)
        require(path.parent == root/code/region/club["cityId"]/club["id"], path)
        require(club["id"] not in clubs, f"duplicate club {path}")
        clubs.add(club["id"])
        for url in club["sources"]:
            parts = urlsplit(url)
            require(parts.hostname and not parts.username and not parts.password, path)
        cards = sorted(set(path.parent.glob("*.json"))-{path})
        require(cards, f"no routes at {path}")
        listing = {k:club[k] for k in ("id","name","code","region","cityId","city","address","reviewed")}
        listing.update(area=country["regions"].get(region,country["name"]),country=country["name"],
                       district=club.get("district",""),sources=club["sources"],routes=[])
        listing["mapPoint"] = map_point(club, centroids)
        record = dict(**club, mapPoint=listing["mapPoint"], routes=[], complete=True)
        if records is not None:
            records.append(record)
        if directory is not None:
            directory.append(listing)
        for card in cards:
            route = read(card,"route")
            files.remove(card)
            key = route["id"]
            require(key==card.stem and key not in routes and key!="all", f"bad route ID {card}")
            routes.add(key)
            try:
                tees = list(rated_tees(route))
            except ValueError as e:
                raise ValueError(f"{card}: {e}") from e
            options = list(tee_options(route))
            route.setdefault("isShortCourse",all(p==3 for p in route["pars"]))
            listing["routes"].append({**route,"tees":options})
            record["routes"].append(route)
            record["complete"] &= len(tees) == len(options)
            if tees:
                published.append({**club,"id":key,"clubId":club["id"],"route":route["name"],
                    "source":club["sources"][0],"sample":False,"isShortCourse":route["isShortCourse"],"holeCount":len(route["pars"]),
                    "en":country["name"]["en"],"cn":country["name"].get("zh",country["name"]["en"]),
                    "area":country["regions"].get(region,country["name"]),"tees":tees})
    require(not files, f"unrecognized JSON: {sorted(files)[:3]}")
    require(published, "No complete routes")
    print(f"{len(clubs)} clubs, {len(routes)} routes in directory. Exporting "
          f"{len({c['clubId'] for c in published})} clubs, {len(published)} routes, "
          f"{sum(len(c['tees']) for c in published)} rated tees")
    return published


if __name__=="__main__":
    catalog()
