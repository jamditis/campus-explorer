"""The label `next` and the check `viewer-smoke` (tools/ci/merge_next.py)."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "ci"))

import merge_next as mn  # noqa: E402

HEAD, TIP, LATER, JOIN = "a" * 40, "b" * 40, "c" * 40, "d" * 40
GREEN = {name: {"result": "success"} for name in ("mark", "quick", "python", "slow")}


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
    """What the tool asks for. `trees`: commit -> path -> sha; `changes`: head -> its files."""

    def __init__(self, *pulls, tip=TIP, reviews=(("cross-review/claude", "success"),)):
        self.pulls, self.tip, self.reviews = {p["number"]: p for p in pulls}, tip, reviews
        self.checks, self.cancelled, self.runs = [], [], [{"id": 7}]
        self.trees = {TIP: {"app.js": "1", "look.js": "1", "README.md": "1"}}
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
            return {"parents": [{"sha": s} for s in self.parents()]}
        elif part[:2] == ["git", "trees"]:
            tree = [{"path": p, "mode": "100644", "sha": s} for p, s in self.trees[part[2]].items()]
            return {"truncated": False, "tree": tree}
        elif part[0] == "compare":
            files = self.changes[part[1].split("...")[1]]
            return {"files": [{"filename": f, "status": "modified"} for f in files]}
        elif part[:2] == ["actions", "workflows"]:
            return {"workflow_runs": self.runs if path.endswith("in_progress") else []}
        elif part[:2] == ["actions", "runs"]:
            self.cancelled.append(int(part[2]))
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


class BaseRule(unittest.TestCase):
    """The cases of TestMergeBaseMovementContract in internal/njpbs/merge_base_test.go of jawn-ops.
    None: its gate lets the change through."""

    def movement(self, change, moved, tip=LATER):
        gh = GitHub(pull())
        gh.changes[HEAD] = change
        gh.trees[TIP] = {p: "1" for p in {*change, *moved}}
        gh.trees[LATER] = {**gh.trees[TIP], **{p: "2" for p in moved}}
        return work(gh).overlap(TIP, tip, HEAD)

    def test_the_cases_of_the_gate(self):
        code, doc = "internal/njpbs/eventrunner.go", "docs/STATE-MACHINES.md"
        self.assertIsNone(self.movement([code], [code], tip=TIP), "same base")
        self.assertEqual(self.movement([code], [code]), code, "code overlap")
        self.assertEqual(
            self.movement([code, "README.md"], [code, "README.md"]), code, "code and Markdown"
        )
        self.assertIsNone(self.movement([doc], [doc]), "Markdown overlap as in issue 1846")
        self.assertIsNone(self.movement(["README.md"], ["docs/pr-merge.md"]), "unrelated")

    def test_a_file_that_main_added_or_took_away_counts(self):
        self.assertEqual(mn.shared_path({"a.js"}, {"a.js": 1}, {}), "a.js")
        self.assertEqual(mn.shared_path({"b.js", "a.js"}, {}, {"b.js": 1, "a.js": 1}), "a.js")

    def test_a_renamed_file_counts_with_both_names_and_a_cut_list_as_shared(self):
        self.assertEqual(
            mn.changed_paths([{"filename": "b", "previous_filename": "a", "status": "renamed"}]),
            {"a", "b"},
        )
        self.assertIn("could not be compared", self.movement([f"{i}.js" for i in range(300)], []))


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
        self.assertEqual(work(gh).start(1), {"join": JOIN, "main": TIP, "head": HEAD})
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

    def test_two_that_share_a_file_do_not_run_together(self):
        other = "e" * 40
        gh = GitHub(pull(), pull(2, head=other))
        gh.changes[other] = ["app.js"]
        self.assertIsNone(work(gh).start(1))
        self.assertIn("#2 goes first: both change app.js", gh.last["output"]["title"])
        gh = GitHub(pull(), pull(2, head=other))
        gh.changes[other] = ["look.js", "README.md"]
        self.assertTrue(work(gh).start(1))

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
        gh = self.ended({**GREEN, "quick": {"result": "failure"}, "slow": {"result": "skipped"}})
        self.assertEqual(
            (gh.last["conclusion"], gh.last["output"]["title"]), ("failure", "Failed: quick")
        )
        self.assertFalse(gh.marked())
        gh.pulls[1] = pull()
        self.assertTrue(work(gh).start(1))
        self.assertEqual((len(gh.checks), gh.last["status"]), (2, "in_progress"))

    def test_a_run_that_was_stopped_blocks(self):
        for end in ("cancelled", "skipped"):
            gh = self.ended({**GREEN, "slow": {"result": end}})
            self.assertEqual(
                (gh.last["status"], "conclusion" in gh.last, gh.marked()), ("queued", False, False)
            )

    def test_a_result_without_its_label_or_for_an_old_head_does_not_count(self):
        self.assertEqual(self.ended(GREEN, pulls={1: pull(labels=())}).last["status"], "queued")
        self.assertEqual(self.ended(GREEN, pulls={1: pull(head=LATER)}).last["status"], "queued")

    def test_main_that_moved_during_the_run(self):
        before = {"app.js": "1", "look.js": "1"}
        gh = self.ended(GREEN, tip=LATER, trees={TIP: before, LATER: {**before, "app.js": "2"}})
        self.assertEqual((gh.last["status"], gh.marked()), ("queued", False))
        self.assertIn("app.js", gh.last["output"]["title"])
        gh = self.ended(GREEN, tip=LATER, trees={TIP: before, LATER: {**before, "look.js": "2"}})
        self.assertEqual(gh.last["conclusion"], "success")


class MainMoved(unittest.TestCase):
    def test_a_shared_file_ends_the_run_and_another_file_does_not(self):
        for path, hit in (("app.js", True), ("look.js", False), ("README.md", False)):
            for done in (False, True):
                with self.subTest(path, done=done):
                    gh = GitHub(pull())
                    work(gh).start(1)
                    if done:
                        work(gh).finish(1, HEAD, TIP, GREEN)
                    gh.tip, gh.trees[LATER] = LATER, {**gh.trees[TIP], path: "2"}
                    work(gh).main()
                    self.assertEqual(gh.marked(), not hit)
                    self.assertEqual(gh.cancelled, [7] if hit else [])
                    self.assertEqual(gh.last["status"] == "queued", hit)


if __name__ == "__main__":
    unittest.main()
