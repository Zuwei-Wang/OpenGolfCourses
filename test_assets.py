"""A returning browser must never reuse a different release's script bytes."""
import hashlib
import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from build_exports import SITE, publish_index


def references(html):
    return re.findall(r'(?:src|href)="([^"]+\.(?:css|js))"', html)


class SiteAssetsTest(unittest.TestCase):
    def test_index_matches_source_bytes(self):
        source = references(Path("index.html").read_text(encoding="utf8"))
        built = references((SITE / "index.html").read_text(encoding="utf8"))
        self.assertIn("web/locales.js", source)
        self.assertLess(source.index("dist/translations.js"), source.index("web/locales.js"))
        self.assertEqual(len(source), len(built))
        for name, url in zip(source, built):
            with self.subTest(name=name):
                original = Path(name)
                data = original.read_bytes()
                digest = hashlib.sha256(data).hexdigest()[:16]
                expected = original.with_name(f"{original.stem}.{digest}{original.suffix}")
                self.assertEqual(url, expected.as_posix().removeprefix("dist/"))
                self.assertEqual((SITE / url).read_bytes(), data)

    def test_directory_controls(self):
        html = (SITE / "index.html").read_text(encoding="utf8")
        ids = re.findall(r'\bid="([^"]+)"', html)
        self.assertEqual(len(ids), len(set(ids)))
        for key in ("map", "items", "locate", "radius", "here", "language",
                    "filters", "country", "town", "area", "without", "submit"):
            self.assertIn(key, ids)
        self.assertRegex(html, r'(?s)<nav>.*?<a href="https://github.com/Zuwei-Wang/OpenGolfCourses" id="github".*?</nav>')
        self.assertLess(html.index('id="geography"'), html.index('id="filters"'))
        self.assertIn('type="search"', html)
        self.assertIn('src="web/dumbarnie.jpg"', html)
        self.assertTrue((SITE / "web/dumbarnie.jpg").is_file())

    def test_returning_browser(self):
        with TemporaryDirectory() as tmp:
            site = Path(tmp)
            for ref in references(Path("index.html").read_text(encoding="utf8")):
                target = site / ref.removeprefix("dist/")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b"unchanged")
            locale = site / "web/locales.js"
            locale.write_bytes(b"const translations = {}")
            publish_index(site)
            cached = set(references((site / "index.html").read_text(encoding="utf8")))
            locale.write_bytes(b"Object.keys(translations)")
            publish_index(site)
            current = set(references((site / "index.html").read_text(encoding="utf8")))
            self.assertEqual(len(current - cached), 1)
            self.assertEqual((site / (current - cached).pop()).read_bytes(), locale.read_bytes())
