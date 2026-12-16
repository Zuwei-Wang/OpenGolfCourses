"""Read back every shipped download and compare with the source records."""
import csv
import json
import sqlite3
import unittest
from pathlib import Path

from openpyxl import load_workbook

from catalog import catalog
from build_exports import SITE, OUT, FIELDS, rows, scopes as download_scopes


class ExportTest(unittest.TestCase):
    def test_downloads(self):
        directory = []
        courses = catalog(directory=directory)
        listings = (SITE/"directory.js").read_text(encoding="utf8")
        self.assertEqual(json.loads(listings.split("const directory = ", 1)[1]), directory)
        self.assertEqual({c["id"] for c in directory},
                         {p.parent.name for p in Path("data").rglob("club.json")})
        self.assertEqual({r["id"] for c in directory for r in c["routes"]},
                         {p.stem for p in Path("data").glob("*/*/*/*/*.json") if p.name!="club.json"})
        eligible = {(r["id"], tee["id"], tee["group"]) for c in directory for r in c["routes"]
                    for tee in r["tees"] if tee.get("strokeIndex",r["strokeIndex"]) and None not in tee["yards"]
                    and tee.get("group") and tee.get("courseRating") and tee.get("slopeRating")}
        self.assertEqual(eligible, {(c["id"], tee["id"], tee["group"])
                                    for c in courses for tee in c["tees"]})
        script = (SITE/"catalog.js").read_text(encoding="utf-8")
        self.assertEqual(json.loads(script.split("const courses = ", 1)[1]), courses)
        scopes = download_scopes(courses)
        self.assertEqual({p.relative_to(OUT).as_posix() for p in OUT.rglob("*") if p.is_file()},
                         {f"{stem}.{ext}" for stem in scopes for ext in ("csv", "xlsx", "sqlite")})
        for stem, records in scopes.items():
            with self.subTest(scope=stem):
                expected = list(rows(records))
                self.assertEqual(len(expected), sum(c["holeCount"] * len(c["tees"]) for c in records))
                with (OUT / f"{stem}.csv").open(encoding="utf-8-sig", newline="") as f:
                    reader = csv.reader(f)
                    self.assertEqual(next(reader), list(FIELDS))
                    self.assertEqual(list(reader), [list(map(str, row)) for row in expected])
                book = load_workbook(OUT / f"{stem}.xlsx", read_only=True)
                try:
                    values = book["Holes"].values
                    self.assertEqual(next(values), tuple(FIELDS))
                    self.assertEqual(list(values), expected)
                finally:
                    book.close()
                db = sqlite3.connect(f"file:{OUT}/{stem}.sqlite?mode=ro", uri=True)
                try:
                    self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))
                    result = db.execute("SELECT * FROM holes ORDER BY rowid")
                    self.assertEqual([col[0] for col in result.description], list(FIELDS))
                    self.assertEqual(result.fetchall(), expected)
                finally:
                    db.close()
