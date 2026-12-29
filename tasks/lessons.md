# Lessons

Rules learned from corrections. Read at the start of a session.

## 2026-11-18: one campus, one scene

- **Correction (Joe, during the viewer upgrade):** "the goal is to have a single unified scene with all buildings and textures and everything in one scene, not multiple scenes."
- **What went wrong:** the viewer work kept the main / north scene switch and built new features (permalinks, places, tests) around a `scene` setting.
- **Rule:** the campus is one scene everywhere: viewer, links, docs, tools. Do not add or keep a scene switch.
- **How it is done:** the export merges the source files into `models/main/` (north tiles carry the `n_` prefix; the manifest's `hide` list drops superseded ground). I first built a viewer-side rule that divided the ground between two tile sets on a 2 m grid. Main gained the export-level merge while I worked, so I removed my rule.
- **Method that worked:** a software top-down render of the tiles showed what each file covers in seconds, when WebGL renders on this machine took many minutes.

## 2026-11-18: mesh names in the tiles are not object names

- The exporter joins meshes by material. A node called "Morehead Hall walls" spans several buildings.
- **Rule:** never show a tile's node name as the identity of what the user clicked. Names in the viewer come from a cited source (OpenStreetMap today).

## 2026-11-18: check compass directions against the axes

- The old default sun used a spherical angle that put it in the north-west sky, which cannot happen at 40.86° N. Viewer space has grid north on **-Z**.
- **Rule:** derive directions from `viewer/geo.js` and `viewer/sun.js`, and test them, instead of typing angles by hand.

## 2026-11-19: short probes beat a long browser test on a machine without a GPU

- **Question (Joe, while a smoke run was in progress):** "do we really need a smoke test"
- **What went wrong:** three full smoke runs of 20 minutes each failed on the test's own fixed waits, not on the viewer. A second browser in parallel also ran the container out of memory.
- **Rule (my reading of the question, not Joe's words):** where WebGL runs in software, check one behaviour with one short probe script (one or two tiles, a few minutes) and run one browser at a time. Keep the full smoke test for a machine with a GPU. Browser tests wait for a condition, never for a fixed time.

## 2026-11-19: fetch main before long work, and again before the pull request

- **What went wrong:** this branch ran for a day without a fetch. Main gained ten pull requests in that time (merged tiles, far versions, a tree module, new materials) that touched the same files. I found out only when I was ready to open the pull request, and one of my features (the ownership grid) duplicated work that main had done better.
- **Rule:** run `git fetch origin main` at the start of each work block and compare `git log HEAD..origin/main`. Merge main early when it touches the same files. Before a design that works around a limit of the data (two tile sets, missing names), check if the export side is already fixing it.

## 2026-11-19: start in the place that was named, not with a survey of everything

- **Correction (Joe, an hour into "improve the fidelity, realism and completeness of the models"):** he stopped a whole-campus survey and said to use any resource on the internet and to "start in the southwest corner by Sprague field and the Montclair heights train station and work your way towards the College of communication and media".
- **What went wrong:** I measured the whole campus (triangle counts, material statistics, a Blender inventory) and was about to wait on whole-campus screenshots before I had changed anything.
- **Rule (my reading):** for a broad modelling ask, pick one area, look at it in the viewer and in the evidence within the first minutes, and start building there. Measure the rest only when a decision needs the number.
- **Method that worked:** fetch the public evidence for the area (NJ 2020 ortho by WMS, 3DEP point clouds from the public EPT bucket, OpenStreetMap) with `tools/evidence/fetch.py`, draw it with a metre grid, and draw the plan of the published tiles over the same grid. The gaps show at once.

## 2026-11-19: check what a neighbour model already has before you draw a boundary

- **What happened:** the first footprint for the southwest build ran to x -300 everywhere. A list of every existing mesh inside it showed the main model's fine-tuned corner south-east of Sprague Field (drive mouth, dumpster enclosure, mulch bed, shrubs from sessions ws162 to ws182) inside the footprint.
- **Rule:** before a new source takes over ground, list every existing mesh inside the proposed footprint (`tools/evidence/dump_tiles.mjs` and `plan.py`), visible or hidden. Keep the footprint out of fine-tuned work; replace only what the evidence shows is wrong, and write down why.

## 2026-11-19: the Overpass API and the 2017 LiDAR have gaps here

- Overpass servers reset or timed out for a small box; the OpenStreetMap API `map` call returned the same elements. `fetch.py osm` falls back to it.
- The 2017 NW 6-County point cloud ends near y -262 (just south of the station shelter). The 2014 Sandy cloud covers the rest. `fetch.py lidar` takes each 10 m block from the newest cloud that has ground there.
- ~~The 2017 cloud has no west grandstand at Sprague Field.~~ Wrong: see the next entry.

## 2026-11-19: a tool bug became a "fact" about the data

- **What went wrong:** `fetch.py lidar` kept a 10 m block only if it had ground returns. Under a wide roof or a solid stand a block has none, so those blocks were dropped. I then read the hole as "the 2017 LiDAR has no west grandstand", wrote that into the plan notes and the PR, and set the stand height by a guess. The stand is in the cloud, classed as ground, 5.7 m high at the back. Its deck also went into the terrain as a 3 m bank, which made the lot and walk beside it lumpy.
- **Rule:** when data is missing where something large should be, suspect the tool first. Plot the raw returns of every class before writing "the data does not show it".
- **Rule:** a solid stand, deck or ramp can be classed as ground. Leave ground returns inside such outlines out of the terrain (`Terrain(voids=...)`).

## 2026-11-19: paving is a graded surface, not terrain

- **Correction (Joe, on the first southwest build):** "I'm seeing a lot of lumpy and bumpy roads and sidewalks".
- **What went wrong:** road and walk heights were the LiDAR ground smoothed over 2.5 m, and every vertex within 4 m of the footprint edge was bent to the neighbouring model's ground. Measured against a local plane, Normal Avenue left it by up to 23.5 cm, the ring walk by 41 cm and the north plaza by 65 cm. The edge blend alone moved road edges by up to 86 cm, up a bank that stands beside the road.
- **Rule:** grade paving as paving. Smooth it over 5 m from paved cells only; never bend it to a neighbour unless the two are already nearly level; close a real step with a face. Soft ground may bend. This is AGENTS rule 4 (no wobbles) for heights, not only for plan edges.
- **Rule:** measure smoothness before showing a result. `tests/py/test_terrain.py` holds the cases (noisy ground, a bank beside a road, a level neighbour). After the fix: Normal Avenue 4.0 cm away from the crossing, the plaza 2.4 cm, the cross walk 0.4 cm.
- **Still lumpy:** the ring walk (10 cm) and Lot 42 (14 cm) by the west stand, where the 2017 LiDAR has a 3 m bank that the plan does not model as a wall.

## 2026-11-19: Joe answers questions only through the question dialog

- **Instruction (Joe):** "i only answer questions via AUQ".
- **What went wrong:** I ended three reports with open questions in plain text (logo artwork, reference sources, how to work in main-model areas). None was answered.
- **Rule:** when a decision is Joe's, ask it with the AskUserQuestion dialog, with a recommended option first. Do not leave questions in the text of a report. Decide everything else myself and record the reasoning.

## Do not switch branches in a checkout that subagents are writing to (2026-11-19)

- What happened: while subagents were writing plan files in the working tree, I checked out another branch there to fix a PR. Their files vanished and came back as an older copy; one subagent had to regenerate its file.
- Rule: when a subagent works in the checkout, do other-branch work in a separate `git worktree`, never with `git checkout` or `git stash` in the shared tree.

## Do not stage everything while an export is writing tiles (2026-11-19)

- What happened: a docs commit made with `git add -A` during a tile export took half-written tiles with it and was pushed. The next commit replaced them, and the branch had no PR yet, so nothing reached a reviewer.
- Rule: while an export, a subagent or any other job writes in the tree, stage by path (`git add docs/ ...`), never `git add -A`.

## A detached job gives no wake-up (2026-11-19)

- What happened: I started the screenshots with `( ... &)` inside a shell call and told Joe "about 8 minutes". The session restarted, the job died after one picture, and nothing told me. Joe had to ask.
- Rule: start every long job with the harness's background option (it reports completion and failure). Never detach with `&`. Do not give a time estimate for a job that cannot report back.

## Read the shader before changing a colour rule (2026-11-19)

- What happened: brick dorm walls looked near black in one eye-level picture. I assumed the viewer multiplies the wall colour into a red brick texture and added a correcting tint. The walls then came out white. The viewer's textures are normalised to a mid-grey mean (`look.js`, `t *= 2.7`), so a material's colour passes through; the dark wall was the shaded side of a dark brick.
- Rule: before changing how a colour is written, read the code that shows it, and look at a sunlit and a shaded view. One picture of one side is not evidence of a wrong colour.

## Check a place's name against the data before naming an area (2026-11-20)

- What happened: I called the block north of the stadium district the "Floyd Hall Arena block" in my reports, in the plan, and in the question I put to Joe, and he chose it as the next area under that name. It is the Overlook Corporate Center, a private office tower and its garage at 150 Clove Road. Floyd Hall Arena is the university's Ice Arena, which the north model already has. Both names were in data I had already listed (OpenStreetMap: "Overlook Corporate Center, office" at that position; "Montclair State University Ice Arena" in the north-east district). I took the name from an early gap list of my own and never checked it.
- Rule: before an area gets a name in a plan, a report or a question, read the names of its buildings from OpenStreetMap at those coordinates and say whether the ground is campus or not. A choice made on a wrong label is not a choice: put the question again with the right facts.

## Stack pull requests and merge the stack from the top (2026-11-20)

- What happened: after PR #58 went up I stopped and waited for the merge, with work still listed. Joe asked why I was not working on and stacking further PRs, and told me to merge from the top of the stack so CI does not run again after every merge.
- Rule: while a PR waits, start the next one on a branch based on it (base = the branch below, not `main`). Merge top-down: the top PR into the one below it, and so on, then the bottom PR into `main` once. Never merge the bottom first: every PR above it then needs a new base and a new CI run. Merge only on Joe's word (he gave merge and deploy authority for that session; it does not carry over).

## Use the university's name for a building, not the map's (2026-11-20)

- What happened: I wrote "communication school" and "School of Communication and Media" in reports, plans and agent briefs. Joe corrected it: the building is the College of Communication and Media. The viewer's label, search and landmark hunt carried the same wrong name, taken from OpenStreetMap.
- Rule: OpenStreetMap is a source for positions, not for what the university calls a place. Where Joe or the university's own signs give a name, use it everywhere (reports, plans, viewer labels) and record it in `NAMES` in `tools/places/build_places.py` so a rebuild keeps it. Object names inside the main `.blend` and the historical scripts stay as they are.

## Export from a clean checkout of the commit, not from the tree agents work in (2026-11-21)

- What happened: I started an export from the working tree while an agent was changing `blender/scripted/terrain.py` (uncommitted, 11 seconds before the Blender build read it). The tiles would have been built from code that is in no commit. I saw it in `git status`, stopped the export and ran it again from a clean checkout.
- Rule: an export builds from a separate checkout at the commit being published (`ENG`), and publishes tiles into the working tree (`SITE` in `build_web.sh`). The export script refuses to start unless that checkout is clean and at the working tree's HEAD. Agents may then keep editing the working tree during an export.
- Added the same day: a clean checkout is not enough. My second export built from a commit that held a work-in-progress snapshot of `terrain.py` (the stop hook asks for a commit of whatever is in the tree). Rule: start an export only after every agent that edits the engine has reported and the tests pass at that commit; name snapshot commits "Work in progress" and never export from one.

## Show a cheap sample before a long render (2026-11-21)

- What happened: the teaser film took about a day of capture, several redraws and many tokens before Joe saw it. He judged the result bad and stopped the work: "let's abandon the video idea because that's really bad so far and not worth all the time and token we wasted".
- Rule: for work whose worth only Joe can judge (a film, a look, a style), send a sample that costs minutes (a few stills, a 5 s clip) and wait for his view before the full run. Give the cost of the full run with the sample. The model's speed, accuracy and realism come first; side products wait for his go-ahead at each stage.

## Questions for Joe go in the question dialog, never in report text (2026-11-22)

- What happened: my wrap-up report listed open questions for Joe as prose (Blanton Hall's dock, passage and walk; the commit identity). Joe: "I only answer questions via a auq". The rule was already known; I broke it at the end of a long session.
- Rule: every question that needs Joe's answer goes through AskUserQuestion, recommended option first, at most four at a time, each with a "not sure, needs a photo" option where a fact may be unknown. A report may say that questions exist; it does not ask them. Record the answers in the repository the same turn.

## Look for public evidence before a question goes to Joe (2026-11-22)

- What happened: I asked Joe what stands at Blanton Hall (dock, passage, walk) because no photo of his shows the place. Joe: "you'll have to get creative and check online sources and open data and Google maps street view and social media or Flickr posts".
- Rule: when the ortho, LiDAR, OpenStreetMap and Joe's photos leave a place open, search public sources first: street-level imagery (Mapillary, KartaView, Street View), Wikimedia Commons, Flickr, the university's pages and tours, student media, video tours, open data. Keep downloads outside the repository with a source list (URL, date, licence, what it shows); never commit them. Ask Joe only what those sources cannot answer, and say which sources were tried.
- Added the same day, from the first search: Google Street View thumbnails, the state ortho and the university's own archive answered most of what was open at Blanton Hall; Mapillary and KartaView have no campus coverage, and Flickr and Wikimedia Commons rate-limit. An agent used a public demo token for one Mapillary query: do not use tokens that are not ours; a source that needs a key is reported as blocked.

## Ask what a screenshot shows before naming its fault (2026-11-30)

- **Correction (Joe, on 13 phone screenshots of the live site; recorded in [#247](https://github.com/jamditis/campus-explorer/issues/247), row 7):** "shot 7 is not showing problems with the leaves or at least I didn't mean to show them, I was showing a tree coming out of a building and the ground being separated". I had read the dark leaf cards in it as the fault and started on a leaf-lighting change to `look.js`.
- **Rule:** when Joe sends screenshots without words for each, list what I think each one shows before changing anything, and read the spot in the tiles first. The most striking thing in a picture is not always the thing he meant. A fault already in an open issue (#223, dark foliage) is a hint that it is not the new report.
- **Correction (Joe, same message; recorded in [#240](https://github.com/jamditis/campus-explorer/issues/240)):** the Sprague Field north apron "says State Montclair instead of just Montclair". I had read it as lettering in the wrong order. The fix is one word, not a rotation.
- **Method that worked:** convert the viewer readout (latitude, longitude, heading) to the model frame with `viewer/geo.js` `latLonToLocal`, dump the tiles there (`tools/evidence/dump_tiles.mjs`) and trace the top surface along the view's bearing. A 0.5 m raster of every tile (ground, paving, roofs, tree trunks) then finds the same class across the campus in about five minutes.

## Read a site's terms before any automated access to it (2026-12-09)

- **What happened:** Joe passed on a Matterport tour of CCOM from the director of broadcast and media operations. I sent an agent to read its public metadata and the JSON the viewer loads. It pulled the model's data (rooms, sweeps, floor plans, photos) with scripts. Matterport's Terms of Use forbid scrapers, AI agents and automated scripts from extracting content, data, imagery or models, and forbid derivative works. The agent read the terms only after the download. I deleted every file it fetched; nothing reached the repository.
- **Rule:** before a script, a headless browser or an agent touches a third-party service, read its terms. Where they forbid automated access, do not fetch. Ask the owner for an export instead (for Matterport: the schematic floor plans and the MatterPak from the model's owner, with permission to use them as reference).
- **Rule:** a link shared with Joe is not permission to extract its data. Permission comes from the content's owner.

## Draw the paint sheets before the build, and look for the paint in the shots (2026-12-09)

- **What happened:** in #388 I built the `valley` area without running `blender/scripted/paint.py` first. The build found no `authored/` folder, made the painted asphalt with no image and gave no error. The tiles went out with no centre line, lane lines, stop bars or crosswalks. I saw it only in the after shots.
- **Rule:** the run order is evidence, `paint.py`, `build.py`, export (README, run steps). `ground.sheet_material` now stops the build when a sheet is missing, so the skipped step fails loudly.
- **Rule:** in the after shots, check each kind of thing the plan adds (surfaces, curbs, paint) is there before calling the shots good.

## No artifact pages for shots (2026-12-09)

- **Correction (Joe, in the session of #388, [record](https://github.com/jamditis/campus-explorer/pull/390#issuecomment-7560914642)):** "no artifacts they are a waste of tokens". I had published the before/after shots as a private claude.ai page and linked it from the PR.
- **Rule:** put before/after shots in the PR as text: where the files are and what each pair shows, as earlier PRs did. Make no artifact pages unless Joe asks for one.

## Questions go through the question dialog; roads are one network (2026-12-09)

- **Correction (Joe, [record](https://github.com/jamditis/campus-explorer/pull/390#issuecomment-7560914642)):** "I only answer questions via auq". I had ended a report with questions in plain text.
- **Rule:** every question to Joe goes in the AskUserQuestion dialog, never as text at the end of a message.
- **Correction (Joe, on the Valley Road and Normal Avenue junction after #388, [record](https://github.com/jamditis/campus-explorer/pull/390#issuecomment-7560914642)):** "part of the problem is you're trying to create individual roads and then connect them all instead of treating the road system itself as an individual unit". The junction had no owner: four ground sources at four heights (skirt 114.9 m, valley asphalt 115.1 m, main WS110 115.5 m, WS134 lawn 116.2 m) in a 2,400 m2 gap between the `valley`, `normal` and `core` footprints.
- **Rule:** plan streets as one network: one set of centre lines and cross sections, junctions designed whole, one owner. Do not add a street as a strip that stops short of its neighbours.

## A visible defect is fixed, not listed (2026-12-09)

- **Correction (Joe, on the trench beside Skyline Way north of the junction, #390, [record](https://github.com/jamditis/campus-explorer/pull/390#issuecomment-7560914642)):** "when you see stuff like this it is obviously bad and needs to be fixed". I had found a 2 to 3 m trench in the main model's ground beside the road, showing the skirt, and put it in the PR as an open item because it was there before the change and outside the footprint.
- **Rule:** a hole, trench, floating road, step or anything else in a render that the real place does not have is a defect of the work in hand when it is in or next to the area being built. Fix it in the same PR (extend the owner's footprint, claim or supersede the bad ground). "It was there before" and "it is outside the footprint" are not reasons to ship it.
- **Rule:** before calling shots good, look at every edge where the new area meets other ground, from the air and at walking height, for holes, cliffs, steps and floating pieces.

## Read the lessons before the first step (2026-12-21)

- **Correction (Joe, on PR #621, [record](https://github.com/jamditis/campus-explorer/pull/622#issuecomment-7919417772)):** "I only answer questions via auq". I had again ended a report with a question in plain text, a rule this file has held since 2026-12-09; I had not read this file at the start of the session.
- **Rule:** read `tasks/lessons.md` whole at the start of every session, before the first report to Joe, and check each report against it.

## Sound is recorded, not made (2026-12-27)

- **Correction (Joe, 27 December 2026, [recorded in #721](https://github.com/jamditis/campus-explorer/pull/721)):** the footsteps that I had cut and mixed by meter sounded wrong at once to a person who listened, and no footsteps were asked for. Sounds must be real, natural recordings in the public domain or under Creative Commons.
- **Rule:** no sound from oscillators or noise, and no sound that nobody asked for. I cannot hear: a spectrogram shows clicks, words and levels, not whether a sound is right, so Joe gets a clip of every new sound to listen to.
- **Rule (Joe, 27 December 2026, [recorded in #723](https://github.com/jamditis/campus-explorer/pull/723)):** a sound that belongs to a place is one that can be heard at that place. A studio performance of Bach stood for students at practice, and a bell answered an arrival though the real one strikes the hours. Find out what is heard there, or ask, before choosing the recording; mark what stays assumed UNVERIFIED.

## A mix is measured as it is heard (2026-12-28)

- **Correction (Joe, 28 December 2026, [recorded in #725](https://github.com/jamditis/campus-explorer/pull/725)):** the sounds were real now, but steady rain was harsh, loops could be heard as loops, levels did not sit together, and the empty College had busy halls and talking students. I had set each file by its RMS level and each gain by itself, and never measured a whole scene.
- **Rule:** make every recording equally loud first (LUFS), then set the balance with the gains alone, then render whole scenes with the real modules and measure them: loudness, how much it moves, and how much a scene repeats itself.
- **Correction (the same day, the same pull request):** I took "levelling" as "all recordings equally loud". What was meant is a layered mix: each sound with the loudness it has beside the others, a far bird softer than a near one, the wind under both. It was named for birds and meant for every sound.
- **Rule:** equal loudness is only how files are stored. The balance comes from one table of real loudness and one law of distance for all sounds (`viewer/sound-levels.js`), and each layer is measured alone as well as in the scene.
- **Rule:** an example in a request stands for its class: find the rule behind it and apply it everywhere. And look for the known way first; sound designers have solved this before.
- **Rule:** a sound needs something in the scene that makes it. People are heard only where the model shows an event with people.

## A film shows the whole campus, and a wish names the result (2026-12-27)

- **Correction (Joe, 27 December 2026, [recorded in #722](https://github.com/jamditis/campus-explorer/pull/722)):** the film mode circled round one part of the campus and began the same way each time. I had checked each shot, and not what a visitor sees over several films from one place.
- **Rule:** check a thing that plays by itself as it is lived: several runs one after the other, from more than one place, and look at where they go and how they begin.
- **Correction (the same day):** I took "not shiny and plastic" about the grass as "matte". It named what must not be seen, and left the way open.
- **Rule:** hold to the result that was asked for, and do not turn it into a method or a limit that nobody set.

## The interface explained itself too much (2026-12-28)

- **Correction (Joe, 28 December 2026, recorded in the pull request "Fewer words on the screen"):** the train line on a phone took five lines, three of them on where the times come from and how exact they are. Such lines stood all over the viewer.
- **Rule:** a control shows its name, a readout its value. If it needs an explanation, change the control. Sources, estimates and privacy stand once, short, in the info box.
- **Correction (the same day):** the button that loads the whole campus stood in the info box, where nobody looks for it.
- **Rule:** what a visitor can do stands in the panel; the info box holds only what they can read.

## An empty relief that every check passed (2026-12-29)

- **Mistake (my own, found before a pull request):** the roof tiles' relief came out empty from the new worker, so roofs took the light wrongly. The tests compared the new code with itself, and so did the pictures.
- **Rule:** compare a change that must not be seen with the live version, from several places, and test what a job gives against its known size and meaning, not only against a second run.

## A Python test reads the viewer (29 December 2026)

`tests/py/test_paving_tone.py` reads `look.js` as text. A change of the paving tables passed every viewer test here and failed in CI.

**Rule:** after a change of `look.js`, `app.js` or a file of `viewer/`, run also the Python tests that name it: `grep -ln "look.js\|app.js\|\"viewer\"" tests/py/*.py`.

## A shorter order that shaded more (29 December 2026)

One material after the other saved the processor work, and the graphics chip shaded 8 % more pixels for it. A second count of both, with the order near to far kept up to 80 m, gave the one without the other.

**Rule:** a change of the drawing order is measured on both sides, material changes and shaded pixels, at three places or more.
