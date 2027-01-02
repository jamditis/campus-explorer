"""The label `next` and the check `viewer-smoke` (tools/ci/merge_next.py)."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "ci"))

import merge_next as mn  # noqa: E402

HEAD, TIP, LATER, JOIN, TREE = (c * 40 for c in "abcde")
REPO = "someone/campus"
GREEN = {name: {"result": "success"} for name in ("mark", "quick", "site")}

KEPT = {
    "name": f"site-{HEAD}-{TREE}",
    "expired": False,
    "digest": "sha256:1",
    "workflow_run": {"id": 5, "head_sha": HEAD},
}
RUN = {
    "id": 5,
    "head_sha": HEAD,
    "path": ".github/workflows/next.yml",
    "event": "pull_request",
    "head_repository": {"full_name": REPO},
    "conclusion": "success",
}


def pull(number=1, labels=("next",), head=HEAD, **more):
    return {
        "number": number,
        "state": "open",
        "draft": False,
        "base": {"ref": "main"},
        "head": {"sha": head},
        "labels": [{"name": n} for n in labels],
        "mergeable": True,
        "merge_commit_sha": JOIN,
        **more,
    }


class GitHub:
    """What the tool asks for. `changes`: head -> its files; `kept`: the artifacts."""

    def __init__(self, *pulls, tip=TIP, reviews=(("cross-review/claude", "success"),)):
        self.pulls, self.tip, self.reviews = {p["number"]: p for p in pulls}, tip, reviews
        self.checks, self.kept, self.run, self.tree, self.repo = [], [], RUN, TREE, REPO
        self.changes = {HEAD: ["app.js", "README.md"]}
        self.parents = lambda: [self.tip, HEAD]

    def call(self, path, method="GET", body=None, pages=False):
        part = path.split("?")[0].split("/")
        if part[0] == "check-runs":
            if method == "POST":
                self.checks.append(
                    {"id": len(self.checks) + 1, "app": {"slug": "github-actions"}, **body}
                )
            else:
                self.checks[int(part[1]) - 1].update(body)
        elif method == "DELETE":
            p = self.pulls[int(part[1])]
            p["labels"] = [n for n in p["labels"] if n["name"] != part[3]]
        elif part[0] == "pulls" and part[-1] == "files":
            return [[{"filename": f} for f in self.changes[HEAD]]]
        elif part[0] == "pulls":
            return self.pulls[int(part[1])] if len(part) > 1 else list(self.pulls.values())
        elif part[-1] == "check-runs":
            return {"check_runs": [c for c in self.checks if c["head_sha"] == part[1]]}
        elif part[-1] == "statuses":
            return [{"context": c, "state": s} for c, s in self.reviews]
        elif part[:2] == ["git", "ref"]:
            return {"object": {"sha": self.tip}}
        elif part[:2] == ["git", "commits"]:
            return {"parents": [{"sha": s} for s in self.parents()], "tree": {"sha": self.tree}}
        elif part[0] == "commits" and part[-1] == "pulls":
            return list(self.pulls.values())
        elif part[:2] == ["actions", "artifacts"]:
            return {"artifacts": [k for k in self.kept if f"name={k['name']}&" in path]}
        elif part[:3] == ["actions", "runs", "5"]:
            return self.run
        else:
            raise AssertionError(path)
        return None

    @property
    def last(self):
        return self.checks[-1]

    def marked(self, number=1):
        return "next" in mn.labels_of(self.pulls[number])


def work(gh):
    return mn.Next(gh, sleep=lambda s: None)


class Turn(unittest.TestCase):
    def test_a_push_waits_queued_and_loses_the_label(self):
        gh = GitHub(pull())
        work(gh).wait(1)
        self.assertFalse(gh.marked())
        self.assertEqual((gh.last["status"], "conclusion" in gh.last), ("queued", False))
        self.assertIn("Not tested yet", gh.last["output"]["title"])

    def test_documents_alone_pass(self):
        gh = GitHub(pull())
        gh.changes[HEAD] = ["docs/viewer/app.md", "README.md"]
        work(gh).wait(1)
        self.assertEqual(gh.last["conclusion"], "success")
        gh.changes[HEAD] = ["docs/viewer/app.md", "docs/a.js"]
        work(gh).wait(1)
        self.assertEqual(gh.last["status"], "queued")

    def test_the_label_starts_the_tests_on_the_join_with_main(self):
        gh = GitHub(pull())
        self.assertEqual(
            work(gh).start(1),
            {"join": JOIN, "main": TIP, "head": HEAD, "site": f"site-{HEAD}-{TREE}"},
        )
        self.assertEqual(gh.last["status"], "in_progress")
        self.assertIn(HEAD, gh.last["output"]["summary"])
        self.assertIn(TIP, gh.last["output"]["summary"])

    def test_what_cannot_merge_next_does_not_start(self):
        for why, gh in {
            "base is not main": GitHub(pull(base={"ref": "other"})),
            "draft": GitHub(pull(draft=True)),
            "hold:merge": GitHub(pull(labels=("next", "hold:merge"))),
            "not open": GitHub(pull(state="closed")),
            "without a conflict": GitHub(pull(mergeable=False)),
            "review": GitHub(pull(), reviews=()),
            "No independent review": GitHub(
                pull(),
                reviews=(("cross-review/claude", "pending"), ("cross-review/claude", "success")),
            ),
        }.items():
            with self.subTest(why):
                self.assertIsNone(work(gh).start(1))
                self.assertFalse(gh.marked())
                self.assertEqual(gh.last["status"], "queued")
                self.assertIn(why, gh.last["output"]["title"])

    def test_an_old_join_is_not_taken(self):
        gh = GitHub(pull())
        seen = iter([[LATER, HEAD], [TIP, HEAD]])
        gh.parents = lambda: next(seen)
        self.assertEqual(work(gh).start(1)["join"], JOIN)
        gh.parents = lambda: [LATER, HEAD]
        with self.assertRaises(TimeoutError):
            work(gh).start(1)


class Result(unittest.TestCase):
    def ended(self, results, **more):
        gh = GitHub(pull())
        work(gh).start(1)
        for key, value in more.items():
            setattr(gh, key, value)
        work(gh).finish(1, HEAD, TIP, results)
        return gh

    def test_green_names_the_head_and_the_main(self):
        gh = self.ended(GREEN)
        self.assertEqual((len(gh.checks), gh.last["conclusion"]), (1, "success"))
        self.assertEqual(gh.last["external_id"], f"{HEAD}:{TIP}")

    def test_red_takes_the_label_and_a_second_one_starts_again(self):
        gh = self.ended({**GREEN, "quick": {"result": "failure"}, "site": {"result": "skipped"}})
        self.assertEqual(
            (gh.last["conclusion"], gh.last["output"]["title"]), ("failure", "Failed: quick")
        )
        self.assertFalse(gh.marked())
        gh.pulls[1] = pull()
        self.assertTrue(work(gh).start(1))
        self.assertEqual((len(gh.checks), gh.last["status"]), (2, "in_progress"))

    def test_a_run_that_was_stopped_blocks(self):
        for end in ("cancelled", "skipped"):
            gh = self.ended({**GREEN, "site": {"result": end}})
            self.assertEqual(
                (gh.last["status"], "conclusion" in gh.last, gh.marked()), ("queued", False, False)
            )

    def test_a_result_without_its_label_or_for_an_old_head_does_not_count(self):
        self.assertEqual(self.ended(GREEN, pulls={1: pull(labels=())}).last["status"], "queued")
        self.assertEqual(self.ended(GREEN, pulls={1: pull(head=LATER)}).last["status"], "queued")


class Tested(unittest.TestCase):
    """A merged change goes out as the site that its tests kept, if they built the same files."""

    def found(self, kept=None, run=None, **more):
        gh = GitHub(pull(state="closed", merge_commit_sha=LATER))
        gh.kept, gh.run = [{**KEPT, **(kept or {})}], {**RUN, **(run or {})}
        for name, value in more.items():
            setattr(gh, name, value)
        return work(gh).tested(LATER)

    def test_the_same_files(self):
        self.assertEqual(self.found(), {"run": 5, "site": f"site-{HEAD}-{TREE}"})

    def test_what_does_not_count(self):
        self.assertIsNone(self.found(tree=JOIN), "main moved in between, so the files differ")
        for kept in (
            {"expired": True},
            {"digest": None},
            {"workflow_run": {"id": 5, "head_sha": JOIN}},
        ):
            self.assertIsNone(self.found(kept=kept), kept)
        for run in (
            {"conclusion": "failure"},
            {"conclusion": None},
            {"event": "workflow_dispatch"},
            {"path": ".github/workflows/other.yml"},
            {"head_sha": JOIN},
            {"head_repository": {"full_name": "other/campus"}},
            {"head_repository": None},
        ):
            self.assertIsNone(self.found(run=run), run)
        gh = GitHub(pull(state="closed"))
        self.assertIsNone(work(gh).tested(LATER), "no pull request made this commit")


if __name__ == "__main__":
    unittest.main()
