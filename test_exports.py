"""Read back every shipped download and compare with the source records."""
import csv
import json
import sqlite3
import unittest
from pathlib import Path

from openpyxl import load_workbook

from build_exports import OUT, FIELDS, rows


class ExportTest(unittest.TestCase):
    def test_downloads(self):
        courses = json.loads(Path("demo.json").read_text(encoding="utf-8"))
        script = Path("demo.js").read_text(encoding="utf-8")
        self.assertEqual(json.loads(script.split("const courses = ", 1)[1]), courses)
        scopes = {"all": courses, **{c["id"]: [c] for c in courses}}
        self.assertEqual({p.name for p in OUT.iterdir()},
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
