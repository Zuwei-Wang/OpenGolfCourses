import unittest
from unittest.mock import patch

from scripts.ci_scope import fingerprint, scope, site_tree


class ScopeTests(unittest.TestCase):
    def test_non_published_docs_do_not_supersede_site(self):
        with patch("scripts.ci_scope.subprocess.check_output") as tree:
            tree.return_value = b"blob a\tweb/app.js\0blob b\tdocs/README.es.md\0"
            before = site_tree("HEAD")
            tree.return_value = b"blob a\tweb/app.js\0blob c\tREADME.md\0"
            after = site_tree("HEAD")
            self.assertEqual(scope(before, after), "docs")
            self.assertEqual(fingerprint(before), fingerprint(after))
            tree.return_value = b"blob a\tweb/app.js\0blob d\tDEVELOPERS.md\0"
            published = site_tree("HEAD")
            self.assertEqual(scope(before, published), "full")
            self.assertNotEqual(fingerprint(before), fingerprint(published))

    def test_only_known_web_paths_take_shortcut(self):
        self.assertEqual(scope(None, {}), "full")
        self.assertEqual(scope({"web/app.js": 1}, {"web/app.js": 2}), "web")
        self.assertEqual(scope({"locales/en.json": 1}, {}), "web")
        for path in ("data/gb/regions.json", "tee-labels.json", "DATA-LICENSE.md",
                     "examples/demo.json", "build_exports.py", "unknown"):
            with self.subTest(path=path):
                self.assertEqual(scope({path: 1}, {"index.html": 2}), "full")
