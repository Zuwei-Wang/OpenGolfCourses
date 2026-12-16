"""Select work without skipping the required build status on documentation PRs."""
import hashlib
import os
import subprocess
import sys

# DATA-LICENSE.md and DEVELOPERS.md ship inside the developer archive.
DOCS = {"README.md", "AGENTS.md", "CONTRIBUTING.md", ".github/PULL_REQUEST_TEMPLATE.md"}
WEB = {"index.html", "style.css", "dumbarnie.jpg", "app.js", "contribute.js",
       "coverage.js", "downloads.js", "explore.js", "locales.js", "tees.js"}


def site_tree(ref):
    output = subprocess.check_output(["git", "ls-tree", "-r", "-z", ref])
    entries = {}
    for record in output.split(b"\0"):
        if record:
            info, path = record.split(b"\t", 1)
            name = os.fsdecode(path)
            if name not in DOCS and not name.startswith(("docs/", ".github/ISSUE_TEMPLATE/")):
                entries[name] = record
    return entries


def scope(before, after):
    if before is None:
        return "full"
    changed = {p for p in before.keys() | after.keys() if before.get(p) != after.get(p)}
    if not changed:
        return "docs"
    if all(p in WEB or p.startswith(("locales/", "flags/", "vendor/")) for p in changed):
        return "web"
    return "full"


def fingerprint(tree):
    return hashlib.sha256(b"\0".join(sorted(tree.values()))).hexdigest()


if __name__ == "__main__":
    head = site_tree("HEAD")
    base = None
    if len(sys.argv) > 1 and sys.argv[1]:
        # A shallow checkout may lack the previous tip after a multi-commit push.
        # Unknown bases and manual runs always get the complete suite.
        try:
            base = site_tree(sys.argv[1])
        except subprocess.CalledProcessError:
            pass
    print("scope=" + scope(base, head))
    print("site=" + fingerprint(head))
