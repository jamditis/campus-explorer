#!/usr/bin/env python3
"""The check `viewer-smoke` of a pull request, and the label `next` that starts its slow tests.

The site build and the browser parts take about 100 minutes of machines. They run for a change that
can merge next, on the join of its head with the main of that moment. Until then the check is
queued ("Not tested yet"), which blocks the merge. A skipped job would not: GitHub counts it as
passed.

    python3 tools/ci/merge_next.py wait|start|finish|main

wait: a push, another base, a hold or a label taken off; the label goes. start: the label came;
looks whether the change can merge, and joins it with main. finish: the tests ended (RESULTS: their
results, as JSON). main: main moved; the changes that it touches lose the label.

The events give PR, ACTION and LABEL; GH_TOKEN is the token of the job (.github/workflows/next.yml).
"""

import json
import os
import re
import subprocess
import sys
import time

CHECK, MARK, HOLD = "viewer-smoke", "next", "hold:merge"
DOCS = re.compile(r"(docs|notes)/.*\.md|README\.md")
NO_TREE = "040000"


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


def markdown(path):
    return path.lower().endswith((".md", ".markdown"))


def shared_path(paths, before, after):
    """The first path that the change and main's move both touch, without Markdown, or None.

    The same rule as the merge gate: compareBaseMovement in internal/njpbs/merge_base.go of
    jawn-ops. `paths`: those of the change; `before` and `after`: path -> what stands there, at the
    tested main and now."""
    hit = (p for p in paths if before.get(p) != after.get(p) and not markdown(p))
    return min(hit, default=None)


def changed_paths(files):
    """The paths of a comparison; a renamed file counts with both names. GitHub gives at most 300
    files and does not say that it left some out."""
    if len(files) >= 300:
        raise OverflowError("more files than GitHub compares")
    return {f["filename"] for f in files} | {
        f["previous_filename"] for f in files if f["status"] == "renamed"
    }


def review_of(statuses):
    """Whether the independent review passed on this head. `statuses`: newest first. The merge
    gate reads the signature too."""
    last = {}
    for s in statuses:
        if s["context"].startswith("cross-review/"):
            last.setdefault(s["context"], s["state"])
    return bool(last) and all(state == "success" for state in last.values())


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

    def tree(self, commit):
        got = self.gh.call(f"git/trees/{commit}?recursive=1")
        if got["truncated"]:
            raise OverflowError("the tree is too long for one answer")
        return {e["path"]: (e["mode"], e["sha"]) for e in got["tree"] if e["mode"] != NO_TREE}

    def main_tip(self):
        return self.gh.call("git/ref/heads/main")["object"]["sha"]

    def change(self, main, head):
        return changed_paths(self.gh.call(f"compare/{main}...{head}?per_page=1&page=1")["files"])

    def overlap(self, tested, tip, head):
        """What main's move from `tested` to `tip` shares with the change, or None. What cannot be
        compared counts as shared."""
        if tested == tip:
            return None
        try:
            return shared_path(self.change(tested, head), self.tree(tested), self.tree(tip))
        except OverflowError as e:
            return f"a file that could not be compared ({e})"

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
        """The commit that joins the pull request with main. GitHub makes it when somebody
        asks for the pull request; `mergeable` is null until then."""
        for _ in range(30):
            pr = self.gh.call(f"pulls/{number}")
            if pr["mergeable"] is False:
                return None
            if pr["mergeable"] and pr["merge_commit_sha"]:
                parents = [
                    p["sha"]
                    for p in self.gh.call(f"git/commits/{pr['merge_commit_sha']}")["parents"]
                ]
                if parents == [tip, pr["head"]["sha"]]:
                    return pr["merge_commit_sha"]
            self.sleep(2)
        raise TimeoutError("GitHub gave no join of this pull request with main")

    def ahead(self, pr, tip):
        """Another change with the label that shares a path with this one: only one of the two
        can merge on its tests."""
        mine = None
        for other in self.gh.call("pulls?state=open&base=main&per_page=100"):
            if other["number"] == pr["number"] or MARK not in labels_of(other):
                continue
            try:
                mine = self.change(tip, pr["head"]["sha"]) if mine is None else mine
                shared = {
                    p for p in mine & self.change(tip, other["head"]["sha"]) if not markdown(p)
                }
            except OverflowError as e:
                shared = {f"a file that could not be compared ({e})"}
            if shared:
                return f"#{other['number']} goes first: both change {min(shared)}"
        return None

    def start(self, number):
        """The join to test and its main, or None when the change cannot merge next."""
        pr = self.gh.call(f"pulls/{number}")
        head = pr["head"]["sha"]
        why = refusal(pr, review_of(self.gh.call(f"commits/{head}/statuses?per_page=100")))
        tip = self.main_tip()
        why = why or self.ahead(pr, tip)
        join = None if why else self.join(number, tip)
        if not join:
            self.refuse(pr, why or "It does not join with main without a conflict")
            return None
        self.write(head, "The tests run", status="in_progress", main=tip)
        return {"join": join, "main": tip, "head": head}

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
        elif shared := self.overlap(main, self.main_tip(), head):
            self.refuse(pr, f"Main moved during the run, and both change {shared}")
        else:
            self.write(head, "Every test passed", conclusion="success", main=main)

    def main(self):
        tip = self.main_tip()
        for listed in self.gh.call("pulls?state=open&base=main&per_page=100"):
            if MARK not in labels_of(listed):
                continue
            head, check = listed["head"]["sha"], self.check(listed["head"]["sha"])
            tested = (check or {}).get("external_id", "").partition(":")[2]
            if not tested:  # the run has not joined it yet, and takes this main
                continue
            shared = self.overlap(tested, tip, head)
            if not shared:
                continue
            self.refuse(listed, f"Main moved, and both change {shared}")
            for state in ("queued", "in_progress"):
                for run in self.gh.call(
                    f"actions/workflows/next.yml/runs?head_sha={head}&status={state}"
                )["workflow_runs"]:
                    self.gh.call(f"actions/runs/{run['id']}/cancel", "POST")


def main(argv):
    work = Next(Gh(os.environ["GITHUB_REPOSITORY"]))
    if argv == ["main"]:
        work.main()
        return 0
    number = int(os.environ["PR"])
    if argv == ["wait"]:
        work.wait(number)
    elif argv == ["start"]:
        got = work.start(number)
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            for key, value in (got or {}).items():
                out.write(f"{key}={value}\n")
    elif argv == ["finish"]:
        work.finish(
            number, os.environ["HEAD"], os.environ["MAIN"], json.loads(os.environ["RESULTS"])
        )
    else:
        print(__doc__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
