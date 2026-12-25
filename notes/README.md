# Notes

Working notes from the modelling sessions, published as-is. Times are US Eastern. Session IDs such as `ws205` match the folders in `blender/montclair-state/scripts/`. Coordinates are local scene metres.

- `UNIFY_SWEEP.md` is the ranked list of breakage and wobbles, worst first, with what was fixed and what is still UNVERIFIED.
- `BOUNDARY.md` records how the modelled area was drawn and extended.
- `DATA.md` lists data inputs and their licences. The data itself is not in this repo.
- `ADDONS.md` lists the free Blender add-ons used.

## What an export commits (for the hourly modelling sessions)
An export commits only its tiles (`models/main/*.glb`, each final, images and geometry inside) and one snapshot label per tile it wrote (`models/main/labels/<tile>.json`: `version`, `saved`); a north run also writes `models/main/hide.json` (main ground the north merge superseded). `levels/`, `land/`, `tex/`, `geo/`, `manifest.json` and `viewer/rooms.json` are built by `tools/web-export/site.sh` in the `site` workflow after every merge, and `.gitignore` refuses them. Two export PRs touch the same file only when they change the same tile, so they merge in any order with no rebase or regeneration. To look at an export before the PR: `npm ci --prefix tools/web-export`, `tools/web-export/site.sh`, then the viewer-test tools serve `_site/`.
