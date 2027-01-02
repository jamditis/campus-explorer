#!/usr/bin/env python3
"""The check `viewer-smoke` of a pull request, the label `next` that starts its tests, and the site
that they tested.

The tests run for a change that can merge next, on the join of its head with the main of that
moment. Until then the check is queued ("Not tested yet"), which blocks the merge. A skipped job
would not: GitHub counts it as passed. When main moves on, the merge gate compares it with the main
commit that the check names (joinedBaseChecks in internal/njpbs/merge_base.go of jawn-ops).

    python3 tools/ci/merge_next.py wait|start|finish|tested

wait: a push, another base, a hold or a label taken off; the label goes. start: the label came;
looks whether the change can merge, and joins it with main. finish: the tests ended (RESULTS: their
results, as JSON). tested: on main, the run that built and tested the files of this commit.

The events give PR, ACTION and LABEL; GH_TOKEN is the token of the job (.github/workflows/next.yml,
pages.yml).
"""

import json
import os
import re
import subprocess
import sys
import time

CHECK, MARK, HOLD = "viewer-smoke", "next", "hold:merge"
WORKFLOW = ".github/workflows/next.yml"
DOCS = re.compile(r"(docs|notes)/.*\.md|README\.md")


class Gh:
    """GitHub's API through `gh`, for one repository."""

    def __init__(self, repo):
        self.repo = repo

    def call(self, path, method="GET", body=None, pages=False):
        args = ["gh", "api", "-X", method, f"repos/{self.repo}/{path}"]
        args += ["--paginate", "--slurp"] if pages else []
        args += ["--input", "-"] if body is not None else []
        done = subprocess.run(args, input=json.dumps(body) if body is not None else None,
                              capture_output=True, text=True, check=False)  # fmt: skip
        if done.returncode:
            raise OSError(f"{method} {path}: {done.stderr.strip()}")
        return json.loads(done.stdout) if done.stdout.strip() else None


def review_of(statuses):
    """Whether the independent review passed on this head. `statuses`: newest first. The merge
    gate reads the signature too."""
    last = {}
    for s in statuses:
        if s["context"].startswith("cross-review/"):
            last.setdefault(s["context"], s["state"])
    return bool(last) and all(state == "success" for state in last.values())


def site_name(head, tree):
    """The artifact with the site of the files `tree`, which the tests of `head` built."""
    return f"site-{head}-{tree}"


def not_ours(kept, run, head, repo):
    """Why the site of this artifact is not one that passed the tests of `head`, or None."""
    faults = {
        "it is gone": kept["expired"],
        "it has no digest": not kept.get("digest"),
        "it is of another head": not kept["workflow_run"]["head_sha"] == run["head_sha"] == head,
        "another workflow made it": run["path"] != WORKFLOW or run["event"] != "pull_request",
        "it came from another repository": (run["head_repository"] or {}).get("full_name") != repo,
        "its tests did not pass": run["conclusion"] != "success",
    }
    return next((why for why, fault in faults.items() if fault), None)


def labels_of(pr):
    return {label["name"] for label in pr["labels"]}


def refusal(pr, reviewed):
    """Why this change cannot merge next, or None."""
    if pr["state"] != "open":
        return "The pull request is not open"
    if pr["base"]["ref"] != "main":
        return "The base is not main"
    if pr["draft"]:
        return "The pull request is a draft"
    if HOLD in labels_of(pr):
        return f"The label {HOLD} holds it"
    if not reviewed:
        return "No independent review has passed on this head"
    return None


class Next:
    def __init__(self, gh, sleep=time.sleep):
        self.gh, self.sleep = gh, sleep

    def main_tip(self):
        return self.gh.call("git/ref/heads/main")["object"]["sha"]

    def check(self, head):
        runs = self.gh.call(
            f"commits/{head}/check-runs?check_name={CHECK}&filter=latest&per_page=100"
        )["check_runs"]
        own = [r for r in runs if r["app"]["slug"] == "github-actions"]
        return max(own, key=lambda r: r["id"], default=None)

    def write(self, head, title, *, status="queued", conclusion=None, main=None, text=""):
        """The check of `head`. `main`: the commit of main that it was joined with."""
        where = f"Head {head}" + (f", joined with main {main}" if main else "")
        body = {
            "name": CHECK,
            "external_id": f"{head}:{main or ''}",
            "output": {"title": title, "summary": f"{where}.\n\n{text}".strip()},
        }
        body.update(
            {"status": "completed", "conclusion": conclusion} if conclusion else {"status": status}
        )
        if url := os.environ.get("RUN_URL"):
            body["details_url"] = url
        old = self.check(head)
        # a check that has ended stays ended: a new one takes its place
        if old and old["status"] != "completed":
            self.gh.call(f"check-runs/{old['id']}", "PATCH", body)
        else:
            self.gh.call("check-runs", "POST", {**body, "head_sha": head})
        print(f"{CHECK} on {head}: {conclusion or status}, {title}")

    def unmark(self, pr):
        if MARK in labels_of(pr):
            self.gh.call(f"issues/{pr['number']}/labels/{MARK}", "DELETE")

    def refuse(self, pr, why):
        self.unmark(pr)
        self.write(
            pr["head"]["sha"],
            f"Not tested yet. {why}",
            text=f"Add the label `{MARK}` when the change can merge next.",
        )

    def wait(self, number):
        pr = self.gh.call(f"pulls/{number}")
        self.unmark(pr)
        files = [
            f
            for page in self.gh.call(f"pulls/{number}/files?per_page=100", pages=True)
            for f in page
        ]
        paths = {f["filename"] for f in files} | {
            f.get("previous_filename", f["filename"]) for f in files
        }
        if paths and all(DOCS.fullmatch(p) for p in paths):
            self.write(pr["head"]["sha"], "Only documents changed", conclusion="success")
        else:
            self.refuse({**pr, "labels": []}, "It waits for its turn")

    def join(self, number, tip):
        """The commit that joins the pull request with main, and its tree. GitHub makes it when
        somebody asks for the pull request; `mergeable` is null until then."""
        for _ in range(30):
            pr = self.gh.call(f"pulls/{number}")
            if pr["mergeable"] is False:
                return None
            if pr["mergeable"] and pr["merge_commit_sha"]:
                made = self.gh.call(f"git/commits/{pr['merge_commit_sha']}")
                if [p["sha"] for p in made["parents"]] == [tip, pr["head"]["sha"]]:
                    return pr["merge_commit_sha"], made["tree"]["sha"]
            self.sleep(2)
        raise TimeoutError("GitHub gave no join of this pull request with main")

    def start(self, number):
        """The join to test and its main, or None when the change cannot merge next."""
        pr = self.gh.call(f"pulls/{number}")
        head = pr["head"]["sha"]
        why = refusal(pr, review_of(self.gh.call(f"commits/{head}/statuses?per_page=100")))
        tip = self.main_tip()
        made = None if why else self.join(number, tip)
        if not made:
            self.refuse(pr, why or "It does not join with main without a conflict")
            return None
        self.write(head, "The tests run", status="in_progress", main=tip)
        join, tree = made
        return {"join": join, "main": tip, "head": head, "site": site_name(head, tree)}

    def finish(self, number, head, main, results):
        pr = self.gh.call(f"pulls/{number}")
        if MARK not in labels_of(pr) or pr["head"]["sha"] != head:
            now = self.check(head)
            if now and now["status"] == "in_progress":  # else the check says why already
                self.write(head, "Not tested yet. The label went before the tests ended")
            return
        ends = {name: r["result"] for name, r in results.items()}
        if bad := sorted(name for name, end in ends.items() if end == "failure"):
            self.unmark(pr)
            self.write(head, f"Failed: {', '.join(bad)}", conclusion="failure", main=main)
        elif set(ends.values()) != {"success"}:
            self.refuse(pr, "The run was stopped")
        else:
            self.write(head, "Every test passed", conclusion="success", main=main)

    def tested(self, commit):
        """The run that kept the site of this commit of main, or None: the tests of the pull
        request that became this commit built the same tree."""
        why = "no pull request became this commit"
        for pr in self.gh.call(f"commits/{commit}/pulls"):
            if pr["merge_commit_sha"] != commit:
                continue
            head = pr["head"]["sha"]
            name = site_name(head, self.gh.call(f"git/commits/{commit}")["tree"]["sha"])
            why = f"no artifact {name}"
            for kept in self.gh.call(f"actions/artifacts?name={name}&per_page=100")["artifacts"]:
                run = self.gh.call(f"actions/runs/{kept['workflow_run']['id']}")
                why = not_ours(kept, run, head, self.gh.repo)
                if not why:
                    return {"run": run["id"], "site": name}
        print(f"The site is built here: {why}")
        return None


def put(got):
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        for key, value in (got or {}).items():
            out.write(f"{key}={value}\n")


def main(argv):
    work, env = Next(Gh(os.environ["GITHUB_REPOSITORY"])), os.environ
    if argv == ["tested"]:
        put(work.tested(env["GITHUB_SHA"]))
    elif argv == ["wait"]:
        work.wait(int(env["PR"]))
    elif argv == ["start"]:
        put(work.start(int(env["PR"])))
    elif argv == ["finish"]:
        work.finish(int(env["PR"]), env["HEAD"], env["MAIN"], json.loads(env["RESULTS"]))
    else:
        print(__doc__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
