# Viewer test tools

- `shots.mjs`: screenshots of the viewer from a pose file. Every worker uses it for before/after pictures; do not write a shoot script of your own.
- `smoke.mjs`: browser check of every mode and tool. CI runs it on the built site as three parallel parts (`--part N`) behind the required `viewer-smoke` job (`.github/workflows/ci.yml`) on every PR and push to `main`: the runner's system Chrome, sandbox on, SwiftShader WebGL, `playwright-core` from `PLAYWRIGHT_PATH`; about 6 minutes on hosted runners, 9 when tiles changed. Run it by hand with `node tools/viewer-test/smoke.mjs` after `tools/web-export/site.sh`.
- `offline.mjs`: check of the offline cache (`sw.js`) on the built site: install criteria, offline reload, budget, manifest, update, kill switch, `?sw=0` (about 4 minutes; no screenshots, under the same lock as `shots.mjs`).
- `lib.mjs`: the static server and the Chrome launch the tools use.

## Setup

- Node 22 and Playwright (`playwright` or `playwright-core`) next to the repo or in the folder `PLAYWRIGHT_PATH` names (default `/opt/node-tools/node_modules`).
- Chrome 156.0.8078.73 or newer: `CHROME_PATH`, else `/opt/google/chrome/chrome`, else Playwright's own browser. An older build is refused.
- The site build's tools: `npm ci --prefix tools/web-export` (the tool runs it when it has to build and they are missing).

Chrome always runs with its sandbox on, which it cannot do as root. Started as root (a4000 and Legion WSL), `shots.mjs` runs the browser as the user named by `--user` (default `shooter`, or `SHOTS_USER`), with that user's `HOME` and a `TMPDIR` of its own in the run's work folder, in a memory scope of its own (`systemd-run --scope`, `MemoryMax` one third of the machine's memory, 7G on Legion and a4000, or `SHOTS_MEMORY`; no swap). The lock allows one Chrome per machine, and that scope keeps it from being charged to the memory cap of the worker that started the run: a full desktop load at medium quality takes about 4 GB between the renderer and the GPU process, and Legion's worker scopes allow 4.5 GB. Started as an ordinary user, Chrome stays in the caller's own memory limits; create it once with `useradd --system --create-home shooter`. Playwright must then sit where that user can read it (`PLAYWRIGHT_PATH`). To run `smoke.mjs` as that user by hand, give it its home (`sudo -u shooter -H ...`): without a writable `HOME`, Chrome's crash handler stops it at launch ("chrome_crashpad_handler: --database is required").

## Use

```sh
node tools/viewer-test/shots.mjs tools/viewer-test/poses/standard.json /tmp/shots                 # this working tree
node tools/viewer-test/shots.mjs tools/viewer-test/poses/standard.json /tmp/shots --compare       # origin/main against this working tree
node tools/viewer-test/shots.mjs my-poses.json /tmp/shots --compare --base my-branch~1 --only overview,top
node tools/viewer-test/shots.mjs my-poses.json /tmp/shots --before-url https://jamditis.github.io/campus-explorer/
node tools/viewer-test/shots.mjs tools/viewer-test/poses/frametime.json /tmp/ft --gpu                # frame times on the GPU (Legion, a4000 WSL; halo)
node tools/viewer-test/shots.mjs tools/viewer-test/poses/frametime.json /tmp/ft --gpu --compare      # before and after
```

| Option | What it does |
|---|---|
| `--compare` | Before/after. Shoots `--base` (default `origin/main`; fetch first) and the working tree, and writes `<name>.before.png`, `<name>.after.png` (a strip's frames as `<name>.before-NN.png`, `<name>.after-NN.png`) and `<name>.compare.png` (before left, after right) |
| `--base REF` | The before build. When the newest successful Pages deployment is REF's commit (`gh api`), it is the published site and nothing is built. Otherwise built once per commit with `site.sh` in a detached worktree under `~/.cache/campus-shots/<sha>`, kept for later runs (`git worktree remove` it when done). Far versions share the repo's `.lodcache` |
| `--before-url URL` | Before/after against a site that is already served (the live site, for example) instead of building one |
| `--url URL` | Shoot this site instead of the working tree. Without it the tool builds the working tree's `_site/` with `site.sh`, unless the last build came from the same tree (its commit, changes and new files with their contents) |
| `--only a,b` | Only these poses |
| `--quality q` | `low`, `medium` (default) or `high`, unless a pose sets its own |
| `--size WxH` | Viewport, default `1280x800` |
| `--ui` | Keep the panels and buttons in the picture (default: only the 3D view) |
| `--timeout MIN` | Hard limit for the whole run, default 60. The message names the step the run was in |
| `--stall MIN` | End the run when one browser step (opening the page, loading tiles with no new bytes, settling a view, taking a picture) makes no progress for this long, default 15, at least 1. The message names the step |
| `--user NAME` | The user Chrome runs as when the tool is started as root |
| `--resume` | Carry on a stopped run into the same output folder: poses (and compare sheets) that `progress.json` records as finished are not shot again. Refused when the poses, the options, the working tree (its commit, changes and new files, when the after build comes from it) or the `--base` commit differ from the stopped run |
| `--software` | Render in software (SwiftShader) on a machine where the GPU is the default |
| `--gpu` | The default on WSL with Windows interop, where a GPU browser that cannot start falls back to software; named, it must work or the run fails. Run the browser on the machine's GPU: from WSL on Legion (RTX 4080 SUPER) or a4000 (RTX A4000), the Windows Chrome, else Edge (`GPU_BROWSER` names another), through Direct3D 11; on Linux with a GPU render node (`/dev/dri/renderD*`, halo's Radeon 8060S), the local Chrome through ANGLE on Vulkan. See "Frame time on a GPU" |

Exit codes: 0 done; 1 a console error, page error or failed request in the working tree's build (listed under `problems:`; the before build's are listed but do not fail the run), the browser failed, or a pose ended without its picture (`no picture written:` names them); 2 bad arguments; 124 the time limit or a stall; 129, 130, 143 SIGHUP, SIGINT, SIGTERM.

## Pose file

A JSON array. Each pose:

| Field | Meaning |
|---|---|
| `name` | File name stem: letters, digits, `.`, `_`, `-` |
| `camera`, `target` | `[x, y, z]` in viewer metres |
| `ground` | Optional `[x, z]`: `camera` and `target` heights are then above the ground there (eye level is `1.65`). The height is read once the tile there is in (the lite profile asks for it first); a pose with no ground there fails |
| `mode` | `orbit` (default), `walk` (stands the walker at the camera, looking at the target) or `fly`. Use `walk` at eye level: `orbit` cannot look up and raises the camera instead |
| `lite` | `true` or `false` forces the lite profile (`?lite=1` or `?lite=0`); absent, the viewer decides (desktop: off) |
| `quality` | Overrides `--quality` for this pose |
| `time` | `"HH:MM"` on the viewer's default day (22 September 2026, Montclair daylight time), or a full ISO time with its offset. Absent: the default light, not the hour it is (the pages open with `?live=0`) |
| `weather` | `cloudy`, `overcast`, `rain`, `storm`, `snow` or `fog`; absent, clear. Its clock is held, so the picture is the same every time |
| `after` | `rain` or `snow`: the sky has just cleared and the ground still shows it |
| `clock` | Seconds at which the weather's clock is held, default 8 (a storm's first strike is at 5) |
| `params` | More URL parameters, for example `{"interiors": "0", "tiles": 9}` |
| `strip` | A frame strip of something that runs (the film's own layer stays in the picture): `{"press": "n", "every": 5, "frames": 6}` presses the key (`n` starts the film), takes a frame every `every` seconds, presses the key again to stop (`"hold": "KeyW"` instead holds a key down for the whole strip, so the walker walks on), and writes `<name>-00.png` ... and `<name>-strip.png` (with `--compare`, one `<name>.compare.png` with before on the top row). A route strip instead follows walking directions: `{"route": "CCOM 2007", "stepFree": false, "at": ["start", "start+120", "enter-8", "enter+4", "ride-4", "ride+2", "end"]}` routes from the walker (pose `mode` `walk`) to that place or room, then for each mark stands the walker on the route there, facing along it, waits as for a pose and takes a frame. A mark is metres from the start, or `start`, `enter` (the entrance), `ride` (the first stair or lift landing; `ride2` the second) or `end`, with an optional `+n` or `-n` metres (after a ride, `+` counts from the landing on the next floor). `poses/route.json` holds the room routes; shoot it with `--ui` to keep the route card and the guidance in the picture |
| `frametime` | `true` or `{"frames": 300, "warmup": 30, "seconds": 60}` (the defaults): after the picture's view is settled, time `frames` still frames after `warmup` unmeasured ones, or as many as fit in `seconds` (at least 5; software rendering takes seconds a frame, so without `--gpu` a pose gets few frames), and write the median and 95th percentile to `frametime.json` (see "Frame time on a GPU"). `"blank": true` times the same frames with everything in the scene but its lights hidden: the cost of a frame with nothing to draw (passes, clears, the readPixels wait, the timing loop) |
| `note` | Free text |

`poses/standard.json` holds the standard views. `poses/frametime.json` holds three of them (`overview`, `eye_cole_hall`, `north_oblique`), each in the lite and the full profile, with `frametime`. Poses that share `lite`, `quality` and `params` share one page load; the tool loads each group once per build.

## How a run works

1. Build the sites that are not built yet (`site.sh`) and serve each on a local port; the published site is used as it is. This does not hold the browser lock, so another run can shoot during a cold build. A lock on the working tree's folder, held to the end of the run, keeps another run from rebuilding the site being shot; a lock on `~/.cache/campus-shots` lets one before build run at a time.
2. Take the machine-wide browser lock: `flock` on the folder `/tmp/campus-shots` (`SHOTS_LOCK` overrides it), held by a child process of this run, waiting while another run holds it. One browser per machine. The kernel drops each lock when its child ends, however the run ends, so there is never a stale lock; root and ordinary-user runs share it. On macOS, shoot a served site with `--url`: install `flock` first (`brew install flock`); Chrome's process is found with `ps`, since macOS has no `/proc`. The working-tree build does not run there: `site.sh` uses GNU `realpath -m` and `cp --parents`.
3. Start `shots-run.mjs` in a process group of its own, as `--user` when root. It starts one Chrome, on the GPU waits until a small WebGL page keeps its context for 2 s (Chrome on a Windows GPU loses the first ones), and, for each build and each group: loads the page, waits until every tile is in (a progress line a minute; console errors or failed requests show within 10 s), then for each pose sets the time, the camera and the mode and waits until the view is settled (`viewTools` in `lib.mjs`, the one wait the tools share before they shoot or measure): the WebGL context is not lost (Chrome on a Windows GPU loses the first page's context once, about a second after it starts; the log shows three.js's `Context Lost` and `Context Restored` lines, and the viewer bakes its sky light again), the tiles under the target are in and nothing has downloaded for 1.5 s (longer than the lite profile's 600 ms rebalance). Then it asks for a redraw, waits for the two frames and takes the picture. No fixed sleeps. If the page's renderer process dies (on Linux most often the out-of-memory killer), the pose is shot again once on a fresh page, which is a fresh renderer. Each relaunch is logged (`renderer relaunch N`, with a pointer to `dmesg`) and the total is printed at the end. A second death on the same pose leaves it without a picture, and the run fails. It closes Chrome in `finally`. Each picture goes back to `shots.mjs` as soon as it is taken, and `shots.mjs` writes it at once (so the output belongs to the caller, and a stopped run keeps every picture it took). When a pose is finished (its pictures, a strip's sheet, its frame time), `shots.mjs` records it in `progress.json` in the output folder (`run`, `total`, `done` with each finished pose's files, `problems` (fatal problems, so a resumed run still fails), `frametime`, `updated`), written to a temporary file and renamed, so it is never half written. The compare sheets are drawn at the end, each recorded when written. `--resume` reads `progress.json` and skips what it records; a page group whose poses are all done is not loaded at all.
4. On the time limit or a signal, `shots.mjs` sends SIGKILL to the `shots-run.mjs` group and to Chrome's own group (Playwright starts Chrome in a group of its own), checks that both are gone, then ends the lock holder, so a waiting run starts only after this run's browser has ended. If `shots.mjs` itself is killed with SIGKILL, `shots-run.mjs` sees the IPC channel close and exits, Chrome goes with it, and the lock holder ends when its input closes.

## Frame time on a GPU

WSL has no GPU for Chrome, and SwiftShader times say nothing about a phone or a desktop GPU. On the GPU path, `shots.mjs` still takes the lock, builds and serves the site in WSL, and then starts `shots-run.mjs` under Windows `node.exe`, which drives the Windows Chrome or Edge headless on the GPU (ANGLE on Direct3D 11, sandbox on). Windows reaches the WSL server through WSL's localhost forwarding; WSL cannot reach a Windows port under its NAT network, so the job and every message travel on `node.exe`'s stdin and stdout. The first run installs `playwright-core` (the version CI uses) in `%LOCALAPPDATA%\campus-shots\pw`; each run copies the two scripts to a `run-` folder beside it and deletes that folder at the end. Windows programs start through the WSL session socket in `WSL_INTEROP`. A detached job (`jawn-ops fleet run --detach --wsl-held`) inherits the socket of the session that started it, which closes when that session ends, so the tool then uses the first open socket under `/run/WSL`; with none open it stops and says to run from a WSL shell or a foreground `fleet run`. On the time limit or a signal, `taskkill /T` stops `node.exe` and its browser, then the lock is released. The memory scope does not apply: the browser runs in Windows memory, not in WSL's.

On Linux with a GPU render node and no Windows interop (halo), `--gpu` starts `shots-run.mjs` as on the software path (over IPC, as `--user` when root) and launches the local Chrome with `--use-angle=vulkan --ignore-gpu-blocklist`, sandbox on. The user Chrome runs as needs read and write access to the render node (the `render` group on Ubuntu); without it Chrome falls back to a software renderer and the run fails. On halo the renderer reads `ANGLE (AMD, Vulkan 1.4.354 (AMD Radeon 8060S Graphics (RADV STRIX_HALO) (0x00001586)), radv)`. `--gpu` is not the default there: name it.

A pose with `frametime` is timed in the page after its view is settled (every tile under it in): each frame is the viewer's own work for one frame (`look.update`, then `look.render` at full resolution, as a still frame), followed by a one-pixel `readPixels` that waits until the GPU has drawn it. The frames are drawn back to back, since headless Chrome paces `requestAnimationFrame` at 60 Hz. A sample is the render cost of one still frame, CPU and GPU, waited for. It is not a frame rate: the viewer's own loop also runs input, controls and the camera checks, and lets the CPU and the GPU overlap. Compare samples between builds, profiles and poses on the same GPU.

`frametime.json` in the output folder holds the browser version, `gpu`, the viewport and one entry per pose and build: `pose`, `build` (`after`/`before` with `--compare`), `lite`, `quality`, `renderer` (the WebGL renderer string, for example `ANGLE (NVIDIA, NVIDIA GeForce RTX 4080 SUPER ...)`), `frames` (the number timed), `median_ms`, `p95_ms`, `min_ms`, `max_ms`, `mean_ms` and `triangles` (drawn in one frame, every render pass). With `--gpu`, every page logs its WebGL renderer once its tiles are in, and a software renderer (SwiftShader, for example) fails the run, with or without `frametime` poses. The tool prints one line per pose; quote those in a PR. Run it twice and give the spread when two numbers are close: a GPU shared with other work moves a few per cent between runs.

