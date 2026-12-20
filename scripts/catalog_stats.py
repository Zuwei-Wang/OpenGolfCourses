"""Shared by validation and the dependency-free D1 publisher."""
from scripts.postcodes import postcode


def require(ok, message):
    if not ok:
        raise ValueError(message)


def tee_options(route):
    """Keep incomplete tees without inventing groups or ratings."""
    for tee in route["tees"]:
        ratings = list(tee["ratings"])
        if len(route["pars"]) == 9:
            ratings.extend(tee.get("nineHoleRatings", []))
        full = [rating for rating in ratings if "segment" not in rating]
        for rating in full or [{}]:
            yield {**{k:tee[k] for k in ("id","name","color","yards","strokeIndex","strokeIndex18","pars") if k in tee}, **rating}


def rated_tees(route):
    n = len(route["pars"])
    si = route["strokeIndex"]
    require(not si or sorted(si) == list(range(1,n+1)), "invalid strokeIndex")
    si18 = route.get("strokeIndex18")
    if si18 is not None:
        require(n == 9 and sorted(si18) == list(range(1,19)), "invalid strokeIndex18")
    ids, pairs = set(), set()
    for tee in route["tees"]:
        require(tee["id"] not in ids, "duplicate tee ID")
        ids.add(tee["id"])
        if "strokeIndex" in tee:
            require(sorted(tee["strokeIndex"])==list(range(1,n+1)),tee["id"]+" strokeIndex")
        if "strokeIndex18" in tee:
            require(n == 9 and sorted(tee["strokeIndex18"])==list(range(1,19)),tee["id"]+" strokeIndex18")
        require(len(tee["yards"]) == n, tee["id"]+" yard count")
        require(len(tee.get("pars", route["pars"])) == n, tee["id"]+" par count")
    for tee in tee_options(route):
        if not tee.get("group"):
            continue
        pair = (tee["name"].strip().casefold(),tee["group"])
        require(pair not in pairs, f"duplicate tee/group {pair}")
        pairs.add(pair)
        effective = tee.pop("strokeIndex",si)
        if "strokeIndex18" not in tee and si18 is not None:
            tee["strokeIndex18"] = si18
        if not effective or None in tee["yards"]:
            continue
        yards = tee.pop("yards")
        pars = tee.pop("pars", route["pars"])
        yield dict(**tee, holes=[
            dict(number=i+1,par=par,yards=yards[i],strokeIndex=effective[i])
            for i,par in enumerate(pars)
        ])


def location_kind(club, centroids):
    if "location" in club:
        return "club"
    if club["code"] == "gb" and postcode(club["address"]) in centroids:
        return "postcode"
    return "unmapped"


def count_route(counts, route):
    """Count physical tees separately from playable rating options."""
    options = list(rated_tees(route))
    ready = {option["id"] for option in options}
    counts["ready_tees"] += len(ready)
    counts["with_rating"] += len({option["id"] for option in tee_options(route) if option.get("group")})
    counts["routes"] += 1
    counts["rated_routes"] += int(bool(options))
    counts["rated_tees"] += len(options)
    tees = route["tees"]
    counts["indexed"] += all(t.get("strokeIndex", route["strokeIndex"]) for t in tees)
    if len(route["pars"]) == 9:
        counts["nines"] += 1
        counts["twice"] += all(t.get("strokeIndex18", route.get("strokeIndex18")) for t in tees)
    for tee in tees:
        counts["tees"] += 1
        counts["yards"] += None not in tee["yards"]
        for rating in [*tee["ratings"], *tee.get("nineHoleRatings", [])]:
            counts["ratings"] += 1
            counts["groups"] += rating.get("group") in ("men", "women")
    return len(ready)


def count_club(counts, club, routes, centroids):
    counts["clubs"] += 1
    counts[location_kind(club, centroids)] += 1
    ready = 0
    for route in routes:
        try:
            ready += count_route(counts, route)
        except ValueError as error:
            raise ValueError(f"{club['id']}/{route['id']}.json: {error}") from error
    counts["rated_clubs"] += ready > 0
    counts["all_ready"] += ready > 0 and ready == sum(len(route["tees"]) for route in routes)
