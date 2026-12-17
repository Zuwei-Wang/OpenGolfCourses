import hashlib
import json
import os
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.club_updates import response, snapshot


class ClubUpdatesTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(folder.name)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Catalog test")
        self.git("config", "user.email", "test@example.org")
        self.git("config", "commit.gpgsign", "false")
        self.club = Path("data/gb/eng/town/a")
        for name in ("a", "b"):
            folder = self.club.parent / name
            folder.mkdir(parents=True)
            (folder / "club.json").write_text(json.dumps(dict(id=name, reviewed="2025-01-01")))
            (folder / "route.json").write_text('{"name":"Original"}')
        self.commit("2025-01-01T12:00:00Z")

    def git(self, *args, date=None):
        env = os.environ.copy()
        if date:
            env.update(GIT_COMMITTER_DATE=date, GIT_AUTHOR_DATE=date)
        subprocess.run(["git", *args], check=True, env=env, stdout=subprocess.PIPE)

    def commit(self, date):
        self.git("add", ".")
        self.git("commit", "-m", "Update", date=date)

    def test_merge_day_in_utc_and_same_day_cache_invalidation(self):
        self.git("switch", "-q", "-c", "edit")
        route = self.club / "route.json"
        route.write_text('{"name":"New"}')
        self.commit("2025-01-02T12:00:00Z")
        self.git("switch", "-q", "main")
        self.git("merge", "--no-ff", "--no-edit", "edit", date="2025-01-04T01:00:00+02:00")
        commit, files, dates = snapshot("main")
        self.assertEqual(dates, {"a": "2025-01-03", "b": "2025-01-01"})
        route.write_text('{"name":"Changed again"}')
        self.commit("2025-01-03T23:30:00Z")
        body, etag = response(commit, files["a"], dates["a"])
        self.assertEqual(json.loads(body), dict(id="a", updatedAt="2025-01-03", routes=[{"name": "New"}]))
        self.assertEqual(etag, '"' + hashlib.sha256(body).hexdigest() + '"')
        latest, files, same_day = snapshot("main")
        self.assertEqual(dates, same_day)
        self.assertNotEqual(response(latest, files["a"], same_day["a"])[1], etag)

    def test_deleted_route_and_unrelated_docs(self):
        (self.club / "route.json").unlink()
        self.commit("2025-01-05T12:00:00Z")
        Path("README.md").write_text("Docs")
        self.commit("2025-01-06T12:00:00Z")
        self.assertEqual(snapshot("main")[2], {"a": "2025-01-05", "b": "2025-01-01"})
