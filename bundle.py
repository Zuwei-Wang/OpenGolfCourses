"""Build a self-contained developer archive from public facts."""
import sqlite3
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo
import hashlib
import json
from pathlib import Path

from scripts.postcodes import postcode


def map_point(club, centroids):
    if "location" in club:
        return dict(**club["location"], precision="club", source=club["locationSource"])
    if club["code"] == "gb" and club["region"] != "nir":
        code = postcode(club["address"])
        if code in centroids:
            lat, lon = centroids[code]
            if not (49 <= lat <= 61 and -9 <= lon <= 2.5):
                raise ValueError(f"Invalid GB centroid for {code}")
            return dict(latitude=lat, longitude=lon, precision="postcode", postcode=code,
                        source="https://api.postcodes.io/postcodes/"+code.replace(" ",""))
    return None


def encode(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False,
                      sort_keys=True).encode("utf8")


def database(clubs):
    db = sqlite3.connect(":memory:")
    db.executescript("""
        PRAGMA user_version=1;
        CREATE TABLE clubs (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, address TEXT NOT NULL,
            country TEXT NOT NULL, region TEXT NOT NULL, city_id TEXT NOT NULL,
            complete INTEGER NOT NULL, reviewed TEXT NOT NULL, latitude REAL,
            longitude REAL, precision TEXT, sha256 TEXT NOT NULL, payload TEXT NOT NULL
        );
        CREATE INDEX area ON clubs(country, region, city_id);
        CREATE INDEX position ON clubs(latitude, longitude);
        CREATE INDEX club_name ON clubs(name COLLATE NOCASE);
    """)
    for c in clubs:
        pt = c["mapPoint"] or {}
        payload = encode(c)
        db.execute("INSERT INTO clubs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (
            c["id"], c["name"], c["address"], c["code"], c["region"], c["cityId"],
            int(c["complete"]), c["reviewed"], pt.get("latitude"), pt.get("longitude"),
            pt.get("precision"), hashlib.sha256(payload).hexdigest(), payload.decode("utf8")))
    db.commit()
    body = db.serialize()
    db.close()
    return body


def write_bundle(site, clubs, courses, native):
    root = site/"packages"
    root.mkdir(exist_ok=True)
    summaries, points, details = [], [], []
    for club in clubs:
        detail = {**club, "routes":[]}
        for route in club["routes"]:
            card = {**route, "tees":[]}
            for tee in route["tees"]:
                # Swift requires a group on every rating. Preserve other facts separately.
                item = {**tee, "ratings":[]}
                for rating in tee["ratings"]:
                    if not rating.get("group") or "segment" in rating:
                        item.setdefault("otherRatings", []).append(rating)
                    else:
                        item["ratings"].append(rating)
                card["tees"].append(item)
            detail["routes"].append(card)
        key = club["id"]
        details.append(detail)
        digest = hashlib.sha256(encode(detail)).hexdigest()
        summary = {k:club[k] for k in ("id","name","address","code","region","cityId","city",
                                      "reviewed","mapPoint","complete")}
        summaries.append(dict(**summary, routeCount=len(club["routes"]), sha256=digest))
        point = club["mapPoint"]
        if point:
            points.append(dict(type="Feature",id=key,
                geometry=dict(type="Point",coordinates=[point["longitude"],point["latitude"]]),
                properties=dict(name=club["name"],precision=point["precision"],source=point["source"])))
    files = {
        **native,
        "tee-labels.json": Path("tee-labels.json").read_bytes(),
        "catalog.json": encode(details),
        "clubs.json": encode(summaries),
        "locations.geojson": encode(dict(type="FeatureCollection",features=points)),
        "rated.json": encode(courses),
        "catalog.sqlite": database(details),
        "LICENSE": Path("LICENSE").read_bytes(),
        "DATA-LICENSE.md": Path("DATA-LICENSE.md").read_bytes(),
        "README.md": Path("DEVELOPERS.md").read_bytes(),
        "OpenGolfCourses.swift": Path("examples/OpenGolfCourses.swift").read_bytes(),
    }
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in files.items()}
    files["manifest.json"] = encode(dict(version=1,revision=hashes["catalog.json"],
        sha256=hashes,clubCount=len(clubs),mappedCount=len(points),ratedRouteCount=len(courses),
        license="https://github.com/Zuwei-Wang/OpenGolfCourses/blob/main/DATA-LICENSE.md"))
    with ZipFile(root/"open-golf-courses-v1.zip","w") as archive:
        for name, body in files.items():
            archive.writestr(ZipInfo(name),body,compress_type=ZIP_DEFLATED)
    print(f"Developer pack: {len(summaries)} clubs, {len(points)} mapped")
    (site/"404.html").write_text('<!doctype html><title>404</title><a href="/">Open Golf Courses</a>',encoding="utf8")
