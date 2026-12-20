"""Choose the work needed by each required check. No third-party dependencies."""
import json
import os
import subprocess


def output(*args):
    return subprocess.check_output(args)


def previous_complete(sha):
    """A newer docs push must recover an interrupted or superseded data release."""
    repo = "repos/" + os.environ["GITHUB_REPOSITORY"]
    path = repo + "/actions/workflows/validate-data.yml/runs"
    runs = json.loads(output("gh", "api", path + "?branch=main&event=push&head_sha=" + sha))
    last = next(iter(runs["workflow_runs"]), None)
    if not last or last["conclusion"] != "success":
        return False
    jobs = json.loads(output("gh", "api", f"{repo}/actions/runs/{last['id']}/jobs"))
    for job in jobs["jobs"]:
        if job["name"] == "publish":
            # Deliberately skipped jobs are fine. A started job that found
            # itself stale before writing is not a successful reconciliation.
            return job["conclusion"] == "skipped" or any(
                s["name"] == "Reconcile and verify D1" and s["conclusion"] == "success"
                for s in job["steps"]
            )
    return False


def scope(event, before, parent, paths, complete=previous_complete):
    if event not in ("pull_request", "push") or not paths:
        return "publish"
    if event == "push" and before != parent:
        return "publish"
    mode = "docs"
    for path in paths:
        if path in (b"AGENTS.md", b"README.md", b"CONTRIBUTING.md", b"DATA-LICENSE.md", b"LICENSE"):
            continue
        if path.startswith(b"docs/") and path.endswith(b".md"):
            continue
        if path in (b"catalog.py", b"requirements.txt", b"schema/catalog.json",
                    b"test_catalog.py", b"test_club_updates.py", b"test_coverage.py",
                    b"scripts/d1.test.mjs", b"scripts/ci_scope.py", b"test_ci_scope.py",
                    b"scripts/check_contribution.py", b"test_check_contribution.py",
                    b".github/workflows/validate-data.yml"):
            mode = "validate"
        else:
            return "publish"
    if event == "push" and not complete(before):
        return "publish"
    return mode


if __name__ == "__main__":
    event = os.environ["GITHUB_EVENT_NAME"]
    parent = output("git", "rev-parse", "HEAD^1").decode().strip()
    # Compare the entire PR merge against its first parent. Include both
    # sides of renames and don't rely on GitHub's path-filter file limit.
    paths = output("git", "diff", "--no-renames", "--name-only", "-z", parent, "HEAD").split(b"\0")[:-1]
    mode = scope(event, os.getenv("BEFORE"), parent, paths)
    print(f"{len(paths)} changed paths, scope={mode}")
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        print("mode=" + mode, file=out)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
        print(f"Checked {len(paths)} paths. Scope: **{mode}**.", file=out)
