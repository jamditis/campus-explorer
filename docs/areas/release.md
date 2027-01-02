# Review, merge and release

## From evidence to the live page

```mermaid
stateDiagram-v2
  direction LR
  evidence --> paint: tools/evidence/fetch.py
  paint --> build: blender/scripted/paint.py
  build --> export: build.py writes sw .blend
  export --> pr: build_web.sh writes models/main
  pr --> review: CI green
  review --> merged: one review pass
  merged --> built: site workflow builds _site from main
  built --> live: tools/edge/publish.sh publishes it
```

## Review, merge and deploy

```mermaid
stateDiagram-v2
  direction LR
  branch --> pr_open: jawn-ops pr create (ready)
  pr_open --> affected: classify the exact PR diff
  affected --> ci_green: selected quick checks pass and confirmed skips report success
  ci_green --> reviewed: one independent review pass
  reviewed --> review_ready: real bugs fixed, the rest listed in the PR body
  review_ready --> join_tested: the label next, site and browser on the join with main
  join_tested --> merged: coordinator merges
  join_tested --> pr_open: a test fails, push a fix
  join_tested --> review_ready: main changed a file of this PR, the merge gate refuses
  merged --> live: the tests built the same files, publish.sh puts their site at Cloudflare
  merged --> pages_build: main had moved or no tested site fits, the site is built again
  pages_build --> live: publish.sh
  live --> checked_after: the long browser run and the model checks, which block nothing
  ci_green --> pr_open: a quick check fails, push a fix
```

- **Quick checks.** The [checks workflow](../../.github/workflows/ci.yml) reports `lint`, `viewer` and `repo-guard` on every push to a PR. On a confirmed docs-only PR, `viewer` checks local references and offline links and `repo-guard` still runs; GitHub records skipped lint as successful. When the PR changes a file that they read (Python, a plan or other JSON of `blender/scripted` and `tools`, the JSON data and four scripts of `viewer/`, a tile of `models/main` or `models/bloomfield`), four `python-tests part N` jobs share the files of `tests/py/`; `lint` starts after them and fails if one of them failed or was cancelled. Blender session archive and generated tile or label changes can skip JavaScript syntax and HTML validation. Viewer unit tests still check the tile set. Workflow changes run all of them, and so does an unavailable or unrecognized comparison. Blender smoke runs when its own files change, and CodeQL each Monday. `main` runs none of these again.
- **The turn of a PR** ([next.yml](../../.github/workflows/next.yml), `tools/ci/merge_next.py`). The required check `viewer-smoke` of a PR is not a job: this workflow writes it.
  - `queued` ("Not tested yet" and the reason): from each push on. It blocks the merge. A PR that changes documents alone gets `success` at once.
  - The label `next` says that the PR merges next. The change must have `main` as its base, join with it without a conflict, have an independent review that passed on this head, and be no draft and not on hold (`hold:merge`). If one of these is missing, the label goes and the check says which.
  - `in_progress`: two jobs at the same time on the join of the head with `main`. One runs the quick checks. The other builds the site, checks that a phone loads every tile it stands on (`tools/ci/phone_tiles.mjs`) and that the ground agrees in height (`curb_check.mjs`), and opens both towns on a phone and a computer (`tools/viewer-test/gate.mjs`: menu, search, a walk, one card, the trip between them). It keeps the site for three days as the artifact `site-<head>-<tree>`, named by the git tree that was built.
  - `success` or `failure`: the result for that head and that `main`, and the check names both commits. After a failure the label goes.
  - Back to `queued`, without the label, and a run that goes on ends: a push, another base, a draft, a hold, the label taken off, or a run that was stopped. A `main` that moves leaves the run and its result: the merge gate compares it with the `main` of the check, and refuses when both changed the same file (Markdown excepted).
  - A new label starts the tests again. A run that GitHub lost leaves the check `in_progress`, which also blocks: take the label off and add it again. On a PR that conflicts with `main` GitHub starts no workflow, so nothing happens there until the conflict is gone.
  - **A fork.** Its token cannot write a check, so its PR gets no `viewer-smoke` and cannot merge. A maintainer puts the commits on a branch of this repository after the review.
  - **Train.** Several changes that go together are one PR on `main` with their branches merged in. The train alone gets its review and the label. If it fails, take the change that fails out, push, and add the label after the review. The PRs of its members never build the site.
- **Review:** one independent review pass per PR, by a model from a different provider than the author. Real bugs found in that pass are fixed in the same PR; other findings are listed in the PR body. No second verify round. Codex connector threads are handled per AGENTS.md rule 12.
- **Merge:** a PR is ready for merge when CI is green and the one review is done, at a named head SHA. The coordinator merges.
- **Deploy** ([pages.yml](../../.github/workflows/pages.yml)): a push to `main` starts the `site` workflow. When the commit has the same git tree that the tests of its PR built, `tools/ci/merge_next.py tested` finds the site that they kept. It counts only from a run of `next.yml` that passed, on the head that merged, for a PR from a branch of this repository, and with a digest, which the download compares. In every other case the workflow says why in one line and builds the site. A digest that does not fit stops the publish. The `cloudflare` job publishes it at redhawk.world (`tools/edge/publish.sh`) and keeps what the tests' build added to `.lodcache`, as the cache of a PR serves only that PR. A run in progress on `main` finishes. A newer push waits behind it and replaces a run that is still waiting.
- **After a release** ([after.yml](../../.github/workflows/after.yml)): the long browser run (`smoke.mjs`, eight parts at the same time) and the checks of the committed models: trees in buildings (`tree_walls.mjs`), props in each other and blank signs (`town_clash.mjs`), faces in one plane (`oneplane.mjs`). It blocks nothing. A newer release ends it and begins its own.
- **A release at redhawk.world** (`tools/edge/README.md`) goes out in two steps: the last site with the new files beside it, then the new site with the files beside it that the last ten releases dropped. So a page finds its files at a place that is one step behind or ahead, and an old page that stays open finds its own. A file with a hash in its name, or in `?v=` once its content fits the hash, is kept for a year; every other file for a minute.
- **Old address:** `jamditis.github.io/campus-explorer` holds one page that forwards to the same path, query and `#` part at redhawk.world, and a service worker that removes the stored site there (`tools/edge/old-address`). The `old address` workflow publishes it by hand.
- **Manual run:** Dispatch `site` to build the site of a branch without publishing, and `after the release` for the long browser run on it. To publish a commit of `main` again, rerun its `site` run.

## Daily model release

The `.blend` models are GitHub Releases, one a day, tagged `model-YYYYMMDD` (`README.md:40`). The last main model is ws457d (`model-20261230`, sha256 `e2a9267b…`). Its changes since ws447 stay out of the published tiles: scripted areas stand in place of the buildings and grounds it changed, and what the cuts would leave of it is pinned to no tile (`plan_pins.json`). The hourly modelling sessions have stopped. The release steps are in the session runbooks (latest: `blender/montclair-state/scripts/ws278/RUNBOOK.md` and `strip278.sh`; Void's last: ws268): memory gate, strip imagery, check that no libraries or unpacked images remain, size check, sha256, then a manual `gh release create` with the file and `SHA256SUMS.txt`. A main file rebuilt from a release has no ortho images: the strip gave each such material a stand-in RGB. The export sets those stand-ins from the published tiles' colours (Export, stage 4), so a re-exported tile keeps the published colours; a material that is new since the last publish keeps its stand-in. The repo holds no automation for it; a routine after the evening session is open in `docs/ROADMAP.md:83`. The export checks the hourly sessions' lock files before each Blender start (`build_web.sh:30`, `:36-39`) but never creates them, so a session that starts after the check runs beside the export.
