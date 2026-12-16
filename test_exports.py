"""Read back every shipped download and compare with the source records."""
import csv
import json
import sqlite3
import unittest
from pathlib import Path

from openpyxl import load_workbook

from catalog import catalog
from build_exports import SITE, OUT, FIELDS, rows, run_scopes, scopes as download_scopes


class ExportTest(unittest.TestCase):
    def test_web_catalog(self):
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

    def test_downloads(self):
        courses = json.loads((SITE / "catalog.js").read_text(encoding="utf8").split(" = ", 1)[1])
        scopes = download_scopes(courses)
        self.assertEqual({p.relative_to(OUT).as_posix() for p in OUT.rglob("*") if p.is_file()},
                         {f"{stem}.{ext}" for stem in scopes for ext in ("csv", "xlsx", "sqlite")})
        run_scopes(check_download, scopes)


def check_download(stem, records):
    # A running TestCase carries non-picklable test state. Create assertions
    # in the worker and preserve the offending scope on failure.
    check = unittest.TestCase()
    try:
        expected = list(rows(records))
        check.assertEqual(len(expected), sum(c["holeCount"] * len(c["tees"]) for c in records))
        with (OUT / f"{stem}.csv").open(encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f)
            check.assertEqual(next(reader), list(FIELDS))
            check.assertEqual(list(reader), [list(map(str, row)) for row in expected])
        book = load_workbook(OUT / f"{stem}.xlsx", read_only=True)
        try:
            values = book["Holes"].values
            check.assertEqual(next(values), tuple(FIELDS))
            check.assertEqual(list(values), expected)
        finally:
            book.close()
        db = sqlite3.connect(f"file:{OUT}/{stem}.sqlite?mode=ro", uri=True)
        try:
            check.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))
            result = db.execute("SELECT * FROM holes ORDER BY rowid")
            check.assertEqual([col[0] for col in result.description], list(FIELDS))
            check.assertEqual(result.fetchall(), expected)
        finally:
            db.close()
    except Exception as error:
        error.add_note(f"Download scope: {stem}")
        raise
