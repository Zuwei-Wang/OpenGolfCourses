"""Validate and bundle the interface resources for the static site."""
import json
import re
from pathlib import Path

LANGUAGES = ("en", "zh-Hans", "zh-Hant", "es", "fr", "de", "ja", "ko")


def read_labels(path):
    def unique(pairs):
        values = dict(pairs)
        if len(values) != len(pairs):
            raise ValueError(f"{path}: repeated translation key")
        return values

    return json.loads(Path(path).read_text(encoding="utf8"), object_pairs_hook=unique)


def check_strings(lang, values, base):
    if values.keys() != base.keys():
        raise ValueError(f"{lang}: check keys {values.keys() ^ base.keys()}")
    for key, value in values.items():
        expected = sorted(re.findall(r"{\w+}", base[key]))
        if not value.strip() or sorted(re.findall(r"{\w+}", value)) != expected:
            raise ValueError(f"{lang}: invalid translation or placeholders in {key}")
        plain = re.sub(r"<br>|</?em>", "", value) if key == "title" else value
        if "<" in plain or ">" in plain or '"' in plain:
            raise ValueError(f"{lang}: unsupported markup or quotes in {key}")


def bundle_languages(site):
    strings = {lang: read_labels(f"locales/{lang}.json") for lang in LANGUAGES}
    for lang, values in strings.items():
        check_strings(lang, values, strings["en"])
    colors = read_labels("tee-labels.json")
    for color, labels in colors.items():
        if set(labels) != set(LANGUAGES) or not all(v.strip() for v in labels.values()):
            raise ValueError(f"Incomplete tee labels for {color}")
    for name, variable, data in (("translations", "translations", strings),
                                 ("tee-labels", "teeLabels", colors)):
        script = f"const {variable} = " + json.dumps(data, ensure_ascii=False)
        (site / f"{name}.js").write_text(script, encoding="utf8")
