import json
import unittest
from pathlib import Path

from languages import LANGUAGES, check_strings


class LanguageTest(unittest.TestCase):
    def test_shipped_languages(self):
        def bundle(filename):
            script = (Path("dist") / filename).read_text(encoding="utf8")
            return json.loads(script.split(" = ", 1)[1])

        strings = bundle("translations.js")
        self.assertEqual(tuple(strings), LANGUAGES)
        for lang in LANGUAGES:
            path = Path("locales") / f"{lang}.json"
            self.assertEqual(strings[lang], json.loads(path.read_text(encoding="utf8")))
        colors = bundle("tee-labels.js")
        self.assertIn("red", colors)
        for labels in colors.values():
            self.assertEqual(set(labels), set(LANGUAGES))

    def test_validation(self):
        base = {"title": "Find <em>{n}</em> courses"}
        check_strings("en", base, base)
        for invalid in ({}, {"title": ""}, {"title": "{m}"}, {"title": "{n}{n}"},
                        {"title": "<img src=x> {n}"}):
            with self.assertRaises(ValueError):
                check_strings("test", invalid, base)
