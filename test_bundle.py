import sqlite3
from zipfile import ZipFile
import hashlib
import json
import unittest
from pathlib import Path

from bundle import map_point, encode

PACK = Path("dist/packages/open-golf-courses-v1.zip")


class BundleTest(unittest.TestCase):
    def test_manifest_and_clubs(self):
        with ZipFile(PACK) as z:
            self.assertIsNone(z.testzip())
            self.assertCountEqual(z.namelist(), [
                "catalog.json", "clubs.json", "rated.json", "catalog.sqlite",
                "locations.geojson", "tee-labels.json", "manifest.json",
                "LICENSE", "DATA-LICENSE.md", "README.md",
            ])
            manifest = json.loads(z.read("manifest.json"))
            self.assertEqual(manifest["version"],1)
            self.assertEqual(manifest["revision"],manifest["sha256"]["catalog.json"])
            for name,digest in manifest["sha256"].items():
                self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(),digest)
            assets = {k:json.loads(z.read(k)) for k in manifest["sha256"] if k.endswith("json")}
            db = sqlite3.connect(":memory:")
            self.addCleanup(db.close)
            db.deserialize(z.read("catalog.sqlite"))
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(),("ok",))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM clubs").fetchone()[0],manifest["clubCount"])
        summaries = assets["clubs.json"]
        details = {c["id"]:c for c in assets["catalog.json"]}
        self.assertEqual(len(details),len(summaries))
        self.assertEqual(len(summaries),manifest["clubCount"])
        self.assertEqual(len(assets["rated.json"]),manifest["ratedRouteCount"])
        points = {p["id"]:p for p in assets["locations.geojson"]["features"]}
        self.assertEqual(len(points),manifest["mappedCount"])
        directory = json.loads(Path("dist/directory.js").read_text(encoding="utf8").split(" = ",1)[1])
        self.assertEqual([c["id"] for c in summaries], [c["id"] for c in directory])
        for entry, listing in zip(summaries, directory):
            key = entry["id"]
            payload,digest = db.execute("SELECT payload,sha256 FROM clubs WHERE id=?",(key,)).fetchone()
            self.assertEqual(hashlib.sha256(payload.encode()).hexdigest(),entry["sha256"])
            self.assertEqual(digest,entry["sha256"])
            club = json.loads(payload)
            self.assertEqual(club["id"],key)
            self.assertEqual(details[key],club)
            self.assertEqual(entry["routeCount"],len(club["routes"]))
            self.assertEqual(entry["complete"],all(
                tee.get("strokeIndex",r["strokeIndex"]) and tee.get("group") and None not in tee["yards"]
                for r in listing["routes"] for tee in r["tees"]))
            loc = entry["mapPoint"]
            self.assertEqual(loc,listing["mapPoint"])
            self.assertEqual(loc,club["mapPoint"])
            self.assertEqual(key in points, bool(loc))
            if loc:
                self.assertEqual(points[key]["geometry"]["coordinates"],[loc["longitude"],loc["latitude"]])
                self.assertEqual("location" in club,loc["precision"]=="club")

    def test_centroid_selection(self):
        cache = {"LS28 8NT":[53.8,-1.6]}
        club = dict(code="gb",region="eng",address="Test, LS28 8NT")
        self.assertEqual(map_point(club,cache)["precision"],"postcode")
        self.assertEqual(map_point(dict(club,region="nir"),cache)["precision"],"postcode")
        self.assertIsNone(map_point(dict(club,address="Unknown"),cache))
        self.assertIsNone(map_point(dict(club,code="us"),cache))
        club.update(location=dict(latitude=53.1,longitude=-1.0),locationSource="https://example.org")
        self.assertEqual(map_point(club,cache)["precision"],"club")
