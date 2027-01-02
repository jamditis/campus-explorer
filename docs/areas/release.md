# Review, merge and release

## From evidence to the live page

```mermaid
stateDiagram-v2
  direction LR
  evidence --> paint: tools/evidence/fetch.py
  paint --> build: blender/scripted/paint.py
  build --> export: build.py writes sw .blend
  export --> pr: build_web.sh writes models/main
  pr --> merged: another model has looked, the checks are green
  merged --> built: site workflow builds _site from main
  built --> live: tools/edge/publish.sh publishes it
```

## Review, merge and deploy

```mermaid
stateDiagram-v2
  direction LR
  branch --> looked: it works, and another model has looked at the diff
  looked --> pr_open: auto-merge is set
  pr_open --> affected: classify the exact PR diff
  affected --> browser: the site of the PR is built and opened in Chrome
  affected --> merged: a confirmed skip reports success
  browser --> merged: the checks pass
  affected --> branch: a check fails, push a fix
  browser --> branch: a check fails, push a fix
  merged --> built: pages.yml builds the site of main
  built --> live: publish.sh
  built --> branch: the build fails, nothing is published
  live --> checked_after: the browser runs on the live page and the checks of the files, which block nothing
  checked_after --> branch: a check is red, repair it forward
```

- **Quick checks.** The [checks workflow](../../.github/workflows/ci.yml) reports `lint`, `viewer` and `repo-guard` on every push to a PR. On a confirmed docs-only PR, `viewer` checks local references and offline links and `repo-guard` still runs; GitHub records skipped lint as successful. When the PR changes a file that they read (Python, a plan or other JSON of `blender/scripted` and `tools`, the JSON data and four scripts of `viewer/`, a tile of `models/main` or `models/bloomfield`), four `python-tests part N` jobs share the files of `tests/py/`; `lint` starts after them and fails if one of them failed or was cancelled. Blender session archive and generated tile or label changes can skip JavaScript syntax and HTML validation. Viewer unit tests still check the tile set. Workflow changes run all of them, and so does an unavailable or unrecognized comparison. Blender smoke runs when its own files change, and CodeQL each Monday. `main` runs none of these again.
- **Browser checks.** `viewer-smoke` in the same workflow builds the site of the PR as it would be on `main` and opens it in Chrome, in three jobs side by side: `gate.mjs` (both towns on a phone and a computer: menu, search, a walk, one card, the trip between them), `smoke.mjs` (the steps that have found faults) and `phonestart.mjs` (the start on a phone with a slow line: how often the logo comes, and what loads before the choice). `viewer-smoke` is the one required name; it fails when the build or one of the three fails. A check that was green for the same files, on `main` or earlier in the PR, does not run again (`tools/ci/checked.sh`), and a confirmed docs-only PR has none.
- **Look:** the author runs the change and sees that it works. One model of another provider looks at the diff once; a later fix or rebase needs no second look. What would break the page, lose something or show something private gets repaired. The rest is one line in the PR text, which also says what changed and who looked.
- **Merge:** one PR is one round of work in one area, with its small repairs in it, and not every fix goes live at once. Its author sets auto-merge at the full head (`gh pr merge N --squash --auto --match-head-commit HEAD`), and GitHub merges when the four required checks are green. Then the author looks at redhawk.world.
- **Deploy** ([pages.yml](../../.github/workflows/pages.yml)): a push to `main` starts the `site` workflow. It builds the site with the ground steps and detail levels that earlier builds kept, and the `cloudflare` job publishes it at redhawk.world (`tools/edge/publish.sh`). A build that fails stops the release; the browser checks ran before the merge. The builds of several commits run side by side. A build that gets its machine after `main` has moved on stops at once, because the run of the newer commit has its change too. One release goes out at a time. It takes the newest site that is built (`tools/edge/newest.sh`), so a build that ends late never puts an older site over a newer one; a release that finds the newest site live does nothing.
- **After a release** ([after.yml](../../.github/workflows/after.yml)): the release starts it with the site and the commit that went out. Its jobs run side by side, and each has a line of its own: a job that has begun goes on to its end, also when a newer release comes, and of the runs that wait for that job the newest stays. A job that was green does not run again until a file that it reads has changed (`tools/ci/checked.sh`); a red one runs at each release. On redhawk.world it runs the three browser checks of the PR again, as Cloudflare serves the page. `phonestart.mjs` also reports the time to the walk; the frames of the train need a graphics card and a run by hand. On the files it checks that a phone loads every tile (`phone_tiles.mjs`), that the ground agrees in height (`curb_check.mjs`), trees in buildings (`tree_walls.mjs`), props in each other and blank signs (`town_clash.mjs`), faces in one plane (`oneplane.mjs`), a new hole that a visitor sees into, in either town (`holes.mjs`: a red run names each place, its tile and a link, and keeps the pictures as the `holes` artifact; the known ones are in `holes.json`, and a row is taken out when the run says that it is closed), a walk to each door of Bloomfield (`test_town_frontwalks.py`), and the tests of the export's tools. It blocks nothing; a failure is a red run on `main`, and the repair is the next release.
- **A release at redhawk.world** (`tools/edge/README.md`) goes out in two steps: the last site with the new files beside it, then the new site with the files beside it that the releases of the last 24 hours dropped (the last ten at least). So a page finds its files at a place that is one step behind or ahead, and an old page that stays open finds its own. A file with a hash in its name, or in `?v=` once its content fits the hash, is kept for a year; every other file for a minute.
- **Files of one release:** each page takes its scripts, style sheets and JSON files by names that hold the hash of the content ([build.md](build.md), "Names with a hash"). The server keeps each address by itself for a minute, so plain names gave a page files of two releases while a release went out.
- **Old address:** `jamditis.github.io/campus-explorer` holds one page that forwards to the same path, query and `#` part at redhawk.world, and a service worker that removes the stored site there (`tools/edge/old-address`). The `old address` workflow publishes it by hand.
- **Manual run:** Dispatch `site` to build the site of a branch without publishing. A release always takes the newest site, so an earlier one comes back by a revert on `main`, or as `tools/edge/README.md` says.

## Daily model release

The `.blend` models are GitHub Releases, one a day, tagged `model-YYYYMMDD` (`README.md:40`). The last main model is ws457d (`model-20261230`, sha256 `e2a9267b…`). Its changes since ws447 stay out of the published tiles: scripted areas stand in place of the buildings and grounds it changed, and what the cuts would leave of it is pinned to no tile (`plan_pins.json`). The hourly modelling sessions have stopped. The release steps are in the session runbooks (latest: `blender/montclair-state/scripts/ws278/RUNBOOK.md` and `strip278.sh`; Void's last: ws268): memory gate, strip imagery, check that no libraries or unpacked images remain, size check, sha256, then a manual `gh release create` with the file and `SHA256SUMS.txt`. A main file rebuilt from a release has no ortho images: the strip gave each such material a stand-in RGB. The export sets those stand-ins from the published tiles' colours (Export, stage 4), so a re-exported tile keeps the published colours; a material that is new since the last publish keeps its stand-in. The repo holds no automation for it; a routine after the evening session is open in `docs/ROADMAP.md:83`. The export checks the hourly sessions' lock files before each Blender start (`build_web.sh:30`, `:36-39`) but never creates them, so a session that starts after the check runs beside the export.
