import json
import unittest
from unittest.mock import patch

from scripts.ci_scope import previous_complete, scope


class ScopeTest(unittest.TestCase):
    def test_docs_pr(self):
        self.assertEqual(scope("pull_request", None, "a", [b"AGENTS.md", b"docs/d1.md"]), "docs")

    def test_mixed_unknown_and_renamed_paths(self):
        for path in (b"data/ie/regions.json", b"data/gb/eng/x/y/club.json", b"gb-postcodes.json",
                     b"scripts/postcodes.py", b"scripts/club_updates.py", b"scripts/d1_source.py",
                     b"scripts/d1.mjs", b"scripts/publish-d1.mjs", b"docs/code.py", b"unknown"):
            with self.subTest(path=path):
                # A rename is passed as two paths, including the removed source.
                paths = [b"README.md"] * 350 + [path, b"docs/new.md"]
                self.assertEqual(scope("pull_request", None, "a", paths), "publish")

    def test_validation_only(self):
        for path in (b".github/workflows/validate-data.yml", b"catalog.py", b"schema/catalog.json"):
            self.assertEqual(scope("push", "a", "a", [path], lambda _: True), "validate")

    def test_main_and_recovery(self):
        docs = [b"AGENTS.md"]
        self.assertEqual(scope("push", "a", "a", docs, lambda _: True), "docs")
        self.assertEqual(scope("push", "a", "a", docs, lambda _: False), "publish")
        self.assertEqual(scope("push", "b", "a", docs), "publish")
        self.assertEqual(scope("workflow_dispatch", None, "a", docs), "publish")
        self.assertEqual(scope("push", "a", "a", []), "publish")

    @patch.dict("os.environ", GITHUB_REPOSITORY="example/catalog")
    @patch("scripts.ci_scope.output")
    def test_previous_writer(self, output):
        for conclusion in ("failure", "cancelled", None):
            output.return_value = json.dumps({"workflow_runs": [{"conclusion": conclusion}]})
            self.assertFalse(previous_complete("a"))
        for job, step, expected in (("skipped", None, True), ("success", "skipped", False),
                                    ("success", "success", True)):
            output.side_effect = [
                json.dumps({"workflow_runs": [{"id": 1, "conclusion": "success"}]}),
                json.dumps({"jobs": [{"name": "publish", "conclusion": job, "steps": [
                    {"name": "Reconcile and verify D1", "conclusion": step}]}]}),
            ]
            self.assertEqual(previous_complete("a"), expected)
