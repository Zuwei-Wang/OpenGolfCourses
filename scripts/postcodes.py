"""Refresh optional Great Britain postcode centroids. Never run during catalog validation."""
import json
import re
import subprocess
from pathlib import Path


def postcode(address, *, include_bt=False):
    match = re.search(r"\b([A-Z]{1,2}\d[A-Z\d]?)\s*(\d[A-Z]{2})\b", address.upper())
    if match and (include_bt or not match[1].startswith("BT")):
        return match[1]+" "+match[2]


if __name__ == "__main__":
    codes = set()
    for path in Path("data/gb").glob("*/*/*/club.json"):
        club = json.loads(path.read_text(encoding="utf8"))
        code = postcode(club["address"])
        if code and not club.get("location") and club["region"] != "nir":
            codes.add(code)
    locations = {}
    for start in range(0, len(codes), 100):
        batch = sorted(codes)[start:start+100]
        raw = subprocess.check_output([
            "curl", "-fsS", "--retry", "3", "--max-time", "30",
            "-H", "Content-Type: application/json", "--data", json.dumps({"postcodes":batch}),
            "https://api.postcodes.io/postcodes?filter=postcode,latitude,longitude,quality,country"
        ])
        for entry in json.loads(raw)["result"]:
            point = entry["result"]
            if (point and point["postcode"] == entry["query"] and point["quality"] in (1,2,3,4,5)
                    and point["country"] in ("England","Scotland","Wales")
                    and point["latitude"] and point["longitude"]):
                locations[entry["query"]] = [point["latitude"],point["longitude"]]
    print(len(locations),"matched of",len(codes))
    if len(locations) < len(codes)*0.8:
        raise ValueError("Check API response before replacing the centroid index")
    Path("gb-postcodes.json").write_text(
        "{\n"+",\n".join(f'  "{k}": {locations[k]}' for k in sorted(locations))+"\n}\n",
        encoding="utf8")
