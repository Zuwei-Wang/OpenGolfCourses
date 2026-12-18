"""Derive club change dates and single-club responses from a committed main snapshot."""
import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone


def git(*args):
    return subprocess.check_output(["git", *args], encoding="utf-8")


def snapshot(ref):
    if git("rev-parse", "--is-shallow-repository").strip() == "true":
        raise ValueError("Full history required. Run git fetch --unshallow origin first.")
    commit = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip()
    files = {}
    for path in git("ls-tree", "-r", "--name-only", commit, "--", "data/").splitlines():
        parts = path.split("/")
        if len(parts) == 6 and path.endswith(".json"):
            files.setdefault(parts[4], []).append(path)

    # A merge is compared with its first parent. Show both paths for moves
    # so that both the old and new club receive the change.
    dates = {}
    history = git("log", "--first-parent", "--diff-merges=first-parent", "--no-renames",
                  "--format=@%ct", "--name-only", commit, "--", "data/")
    for line in history.splitlines():
        if line.startswith("@"):
            date = datetime.fromtimestamp(int(line[1:]), timezone.utc).date().isoformat()
            continue
        parts = line.split("/")
        if len(parts) == 6 and line.endswith(".json") and parts[4] in files:
            dates.setdefault(parts[4], date)
    if files.keys() != dates.keys():
        raise ValueError("Missing change history for one or more clubs")
    return commit, files, dates


def response(commit, paths, updated):
    """Return the exact UTF-8 response bytes and a strong HTTP ETag."""
    routes = []
    for path in sorted(paths):
        item = json.loads(git("show", f"{commit}:{path}"))
        if path.endswith("/club.json"):
            club = item
        else:
            routes.append(item)
    body = detail_bytes(club, routes, updated)
    return body, '"' + hashlib.sha256(body).hexdigest() + '"'


def detail_bytes(club, routes, updated):
    """Serialize a complete detail without changing the source record."""
    club = club.copy()
    del club["reviewed"]
    club.update(updatedAt=updated, routes=routes)
    return json.dumps(club, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("club", nargs="?", help="Club ID. Omit to list change dates by ID.")
    parser.add_argument("--ref", default="origin/main", help="Main snapshot (default origin/main)")
    args = parser.parse_args()
    try:
        commit, files, dates = snapshot(args.ref)
    except ValueError as error:
        parser.error(str(error))
    if args.club is None:
        print(json.dumps(dates, sort_keys=True, indent=2))
    elif args.club not in files:
        parser.error(f"Unknown club ID: {args.club}")
    else:
        body, etag = response(commit, files[args.club], dates[args.club])
        print("ETag:", etag, file=sys.stderr)
        sys.stdout.buffer.write(body)
