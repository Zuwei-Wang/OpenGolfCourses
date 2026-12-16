"""Build a clean static site from the validated catalog. Run from the repository root."""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import sqlite3
import subprocess
import shutil
from concurrent.futures import ProcessPoolExecutor
from catalog import catalog, tee_options
from swingplus import native_cards
from languages import bundle_languages
from bundle import write_bundle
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


def scopes(courses):
    """Existing route paths remain stable. All other scopes live in subdirectories."""
    groups = {"all":courses}
    for course in courses:
        country = course["code"]
        area = country+"/"+course["region"]
        for key in ("country/"+country,"region/"+area,"city/"+area+"/"+course["cityId"],
                    "club/"+course["clubId"]):
            groups.setdefault(key,[]).append(course)
        groups[course["id"]] = [course]
        for tee in course["tees"]:
            key = "/".join(("tee",course["id"],tee["id"],tee["group"]))
            groups[key] = [{**course,"tees":[tee]}]
    return groups


def run_scopes(task, groups):
    """Keep local runs serial by default. CI can use the runner's spare cores."""
    workers = int(os.environ.get("OGC_EXPORT_WORKERS", "1"))
    if workers <= 1:
        for stem, records in groups.items():
            task(stem, records)
        return
    with ProcessPoolExecutor(max_workers=workers) as pool:
        # Schedule the large country and region files first. Consume every
        # result so any failed export or readback fails the build.
        keys = sorted(groups, key=lambda key: len(groups[key]), reverse=True)
        for _ in pool.map(task, keys, (groups[k] for k in keys)):
            pass


def export(stem, courses):
    (OUT/stem).parent.mkdir(parents=True,exist_ok=True)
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


def publish_index(site):
    """Give each script and stylesheet a URL tied to its exact bytes."""
    html = Path("index.html").read_text(encoding="utf8")

    def versioned(match):
        attribute, path = match.groups()
        asset = site / path.removeprefix("dist/")
        digest = hashlib.sha256(asset.read_bytes()).hexdigest()[:16]
        # Keep the original for older pages and local tools. Keep the same
        # directory so relative download paths and CSS URLs keep working.
        target = asset.with_name(f"{asset.stem}.{digest}{asset.suffix}")
        shutil.copyfile(asset, target)
        return f'{attribute}="{target.relative_to(site).as_posix()}"'

    html = re.sub(r'\b(src|href)="([\w./-]+\.(?:js|css))"', versioned, html)
    (site / "index.html").write_text(html, encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--web-check", action="store_true",
                        help="Check the web UI without producing a deployable downloads directory")
    args = parser.parse_args()
    subprocess.run(["node", "--test", "catalog.test.js"], check=True)
    directory = []
    records = []
    courses = catalog(directory=directory,records=records)
    if SITE.exists():
        shutil.rmtree(SITE)
    OUT.mkdir(parents=True)
    for name in ("style.css", "dumbarnie.jpg", "app.js", "contribute.js",
                 "validate.js", "locales.js", "coverage.js", "tees.js", "explore.js", "downloads.js"):
        shutil.copyfile(name, SITE / name)
    shutil.copytree("flags", SITE / "flags")
    shutil.copytree("vendor", SITE/"vendor")
    bundle_languages(SITE)
    native = {}
    for club in records:
        for route in club["routes"]:
            for group,card in native_cards(club,route,list(tee_options(route))):
                name = f"swingplus/{route['id']}/{group}.swingcourse"
                file = SITE/name
                file.parent.mkdir(parents=True,exist_ok=True)
                native[name] = json.dumps(card,ensure_ascii=False,separators=(",",":")).encode("utf8")
                file.write_bytes(native[name])
    write_bundle(SITE, records, courses, native)
    listings = json.dumps(directory, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    (SITE/"directory.js").write_text("const directory = "+listings+"\n", encoding="utf8")
    body = json.dumps(courses, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    (SITE/"catalog.js").write_text("const courses = "+body+"\n", encoding="utf8")
    publish_index(SITE)
    subprocess.run(["node", "-e",
        "const fs=require('node:fs');const validate=require('./validate');"
        "JSON.parse(fs.readFileSync('dist/catalog.js','utf8').split('const courses = ')[1]).forEach(validate)"],
        check=True)
    if not args.web_check:
        run_scopes(export, scopes(courses))
