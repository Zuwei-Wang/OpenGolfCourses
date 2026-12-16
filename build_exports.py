"""Build a clean static site from the validated catalog. Run from the repository root."""
import csv
import io
import json
import re
import sqlite3
import subprocess
import shutil
from catalog import catalog
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

SITE = Path("dist")
OUT = SITE / "downloads"
FIELDS = {
    "id": "TEXT", "name": "TEXT", "route": "TEXT", "code": "TEXT",
    "clubId": "TEXT", "region": "TEXT", "region_en": "TEXT", "source": "TEXT", "reviewed": "TEXT",
    "country_en": "TEXT", "country_zh": "TEXT", "city_en": "TEXT", "city_zh": "TEXT",
    "sample": "INTEGER", "holeCount": "INTEGER", "tee": "TEXT", "ratingGroup": "TEXT",
    "courseRating": "REAL", "slopeRating": "INTEGER", "number": "INTEGER",
    "yards": "INTEGER", "par": "INTEGER", "strokeIndex": "INTEGER",
}


def rows(courses):
    for c in courses:
        for tee in c["tees"]:
            for h in tee["holes"]:
                yield (c["id"], c["name"], c["route"], c["code"], c["clubId"], c["region"],
                       c["area"]["en"], c["source"], c["reviewed"], c["en"], c["cn"],
                       c["city"]["en"], c["city"].get("zh", c["city"]["en"]), int(c["sample"]), c["holeCount"],
                       tee["name"], tee["group"], tee["courseRating"], tee["slopeRating"],
                       h["number"], h["yards"], h["par"], h["strokeIndex"])


def excel(path, data):
    book = Workbook()
    sheet = book.active
    sheet.title = "Holes"
    sheet.append(list(FIELDS))
    for row in data:
        sheet.append(row)
    for cell in sheet[1]:
        cell.font = Font(color="FFFFFF", bold=True)
        cell.fill = PatternFill("solid", fgColor="12543F")
    for i, key in enumerate(FIELDS, 1):
        width = max(len(key), max(len(str(r[i-1])) for r in data))
        sheet.column_dimensions[get_column_letter(i)].width = max(13, width + 5)
    sheet.freeze_panes = "C2"
    sheet.auto_filter.ref = sheet.dimensions
    # Make repeated exports reproducible.
    stamp = datetime(2000, 1, 1)
    book.properties.created = stamp
    buf = io.BytesIO()
    book.save(buf)
    with ZipFile(buf) as source, ZipFile(path, "w", ZIP_DEFLATED) as out:
        for entry in source.infolist():
            content = source.read(entry)
            entry.date_time = stamp.timetuple()[:6]
            if entry.filename == "docProps/core.xml":
                content = re.sub(rb"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", b"2000-01-01T00:00:00Z", content)
            out.writestr(entry, content)


def export(stem, courses):
    data = list(rows(courses))
    for row in data:
        if any(isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")) for v in row):
            raise ValueError("Unsafe spreadsheet text")
    with (OUT / (stem + ".csv")).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS)
        writer.writerows(data)
    excel(OUT / (stem + ".xlsx"), data)
    db = sqlite3.connect(":memory:")
    columns = ", ".join(f"{k} {v} NOT NULL" for k, v in FIELDS.items())
    db.execute(f"CREATE TABLE holes ({columns}, PRIMARY KEY (id, tee, ratingGroup, number))")
    db.executemany("INSERT INTO holes VALUES (" + ",".join("?" * len(FIELDS)) + ")", data)
    (OUT / (stem + ".sqlite")).write_bytes(db.serialize())
    db.close()


if __name__ == "__main__":
    subprocess.run(["node", "--test", "catalog.test.js"], check=True)
    directory = []
    courses = catalog(directory=directory)
    if SITE.exists():
        shutil.rmtree(SITE)
    OUT.mkdir(parents=True)
    for name in ("index.html", "style.css", "links.png", "app.js", "contribute.js",
                 "validate.js", "locales.js", "coverage.js"):
        shutil.copyfile(name, SITE / name)
    index = SITE/"index.html"
    index.write_text(index.read_text(encoding="utf8").replace('src="dist/','src="'),encoding="utf8")
    shutil.copytree("flags", SITE / "flags")
    listings = json.dumps(directory, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    (SITE/"directory.js").write_text("const directory = "+listings+"\n", encoding="utf8")
    body = json.dumps(courses, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    (SITE/"catalog.js").write_text("const courses = "+body+"\n", encoding="utf8")
    subprocess.run(["node", "-e",
        "const fs=require('node:fs');const validate=require('./validate');"
        "JSON.parse(fs.readFileSync('dist/catalog.js','utf8').split('const courses = ')[1]).forEach(validate)"],
        check=True)
    export("all", courses)
    for course in courses:
        export(course["id"], [course])
