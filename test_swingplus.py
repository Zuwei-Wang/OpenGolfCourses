import json
import unittest
from pathlib import Path
from zipfile import ZipFile

from swingplus import native_cards
from catalog import VALIDATORS, tee_options, rated_tees


class NativeTest(unittest.TestCase):
    def test_custom_layout_and_groups(self):
        white = dict(id="white",name="White",color="white",yards=[111,None,131,150,141,140],
                     strokeIndex=[6,5,4,3,2,1],ratings=[])
        card = dict(id="short",name="Six",pars=[3]*6,strokeIndex=[],tees=[white])
        VALIDATORS["route"].validate(card)
        def files():
            return dict(native_cards({"name":"Test"},card,list(tee_options(card))))
        result = files()["unrated"]
        self.assertTrue(result["isShortCourse"])
        self.assertEqual(result["tees"][0]["yards"][1],0)
        self.assertEqual(result["tees"][0]["strokeIndex"],white["strokeIndex"])
        card.update(isShortCourse=False,pars=[4]*9)
        white.update(yards=[321]*9,strokeIndex=list(range(9,0,-1)),nineHoleRatings=[
            dict(group="men",courseRating=33.7,slopeRating=105),
            dict(group="women",courseRating=36.2,slopeRating=121)])
        self.assertNotIn("isShortCourse",files()["men"])
        self.assertEqual(files()["women"]["tees"][0]["courseRating"],36.2)
        self.assertEqual(files()["men"]["tees"][0]["courseRating"],33.7)
        self.assertEqual(next(rated_tees(card))["holes"][0]["strokeIndex"],9)

    def test_gold_and_yellow(self):
        tees = [dict(id=k,name=k.title(),color=k,yards=[None]*9,ratings=[]) for k in ("yellow","gold")]
        route = dict(name="Mixed",pars=[4]*9,strokeIndex=[],tees=tees)
        def keys():
            _,card = next(native_cards({"name":"Club"},route,list(tee_options(route))))
            return [t["tee"] for t in card["tees"]]
        self.assertTrue(keys()[0].startswith("catalog:"))
        self.assertEqual(keys()[1],"gold")
        tees.pop()
        self.assertEqual(keys(),["gold"])

    def test_all_files(self):
        with ZipFile("dist/packages/open-golf-courses-v1.zip") as archive:
            routes = {r["id"]:r for c in json.loads(archive.read("catalog.json")) for r in c["routes"]}
            covered = set()
            for path in archive.namelist():
                if not path.endswith(".swingcourse"):
                    continue
                route_id = path.split("/")[1]
                covered.add(route_id)
                payload = archive.read(path)
                self.assertEqual(payload,(Path("dist")/path).read_bytes())
                card = json.loads(payload)
                self.assertEqual(card["pars"],routes[route_id]["pars"])
                self.assertEqual(len(card["tees"]),len(routes[route_id]["tees"]))
                self.assertEqual(len({t["tee"] for t in card["tees"]}),len(card["tees"]))
            self.assertEqual(covered,set(routes))
