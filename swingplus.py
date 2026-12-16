"""Adapter for SwingPlus course file v1. Never rewrite source tee IDs or labels."""
from base64 import b64encode


def tee_key(tee, colors):
    color = tee.get("color","")
    name = tee["name"]
    if tee["id"] == color and name == color.capitalize():
        if color in ("black","blue","white","red","gold"):
            return color
        if color == "yellow":
            if "gold" not in colors:
                return "gold"
            return custom_key("legacy-yellow","yellow","Yellow tees")
    return custom_key(tee["id"],color,name)


def custom_key(key,color,name):
    def encode(value):
        return b64encode(value.encode("utf8")).decode("ascii")
    return f"catalog:{encode(key)}:{encode(color)}:{name}"


def native_cards(club, route, options):
    """One file per selectable group, with all distances but no cross-group ratings."""
    pars = route["pars"]
    colors = {t.get("color") for t in route["tees"]}
    for group in sorted({opt.get("group","unrated") for opt in options}):
        suffix = {"men":"Men","women":"Women","unrated":""}[group]
        title = " · ".join(filter(None,[club["name"],route["name"],suffix]))
        card = dict(format="swingplus.course",version=1,name=title,pars=pars,
                    parConfirmed=[True]*len(pars),strokeIndex=route["strokeIndex"],tees=[])
        if route.get("isShortCourse",all(par==3 for par in pars)):
            card["isShortCourse"] = True
        for tee in route["tees"]:
            item = {"tee":tee_key(tee,colors)}
            if any(tee["yards"]):
                item["yards"] = [yards or 0 for yards in tee["yards"]]
            if "strokeIndex" in tee:
                item["strokeIndex"] = tee["strokeIndex"]
            for opt in options:
                if opt["id"]==tee["id"] and opt.get("group")==group:
                    item.update(courseRating=opt["courseRating"],slopeRating=opt["slopeRating"])
            card["tees"].append(item)
        if len({item["tee"] for item in card["tees"]}) != len(card["tees"]):
            raise ValueError(f"SwingPlus tee collision in {route['id']}")
        yield group,card
