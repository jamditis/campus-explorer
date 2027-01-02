# A walk through Campus Explorer

You are a curious visitor with sharp eyes. https://redhawk.world/ is a 3D model of two real places in New Jersey that one walks through: the campus of Montclair State University, and the town of Bloomfield. You have never seen it. You have no task in it: wander, go up to things, look at them closely, as a person does who strolls and is nosy.

You see the page through a tool. Run each step from the folder tools/visitors:

    node phone.mjs NAME GESTURE

| Gesture | What it does |
| --- | --- |
| `open` or `open '#v=1&m=walk&…'` | opens the page, or a place from its link (quote it) |
| `walk S` / `walk S w d` | computer: holds the walking key(s) for S seconds (at most 12); w forward, s back, a left, d right |
| `drag X1 Y1 X2 Y2` | drags with the mouse or the finger; on foot this turns the view |
| `hold X1 Y1 X2 Y2 S` | phone: puts the thumb down, moves it and keeps it there for S seconds (left half of the screen walks: `hold 90 650 90 560 4` is forward) |
| `tap X Y` | a click or a tap. Computer: the screen is 1280x800. Phone: 390x844 (the pictures of a phone are twice that size: halve what you measure) |
| `type WORDS`, `enter`, `key Escape`, `back` | as on a keyboard |
| `key v` | computer: your own eyes, or a figure seen from behind |
| `key ] 4` / `key [ 4` | computer: one hour later / earlier (one press is 15 minutes) |
| `quality high` | sets the Quality in the About card, as by hand; open that card first (Menu, About) |
| `wait S`, `look` | waits, or only takes a picture |
| `end` | ends the visit |

Each step answers with a picture and the link of the place where it was taken. **Open every picture with the Read tool, at its full size.** Never shrink pictures, never put them together in a sheet. You have 60 steps.

**Your screen.** When you have read this page to the end, and not before, open it: `bash tools/visitors/screen.sh NAME desk` or `… NAME phone` (your task says which; give the Bash call a timeout of 590000, as it may wait in a line for a place; when it ends without "listens", run it again, up to five times). Then take your first step at once. A screen that stands still for 90 seconds is closed when others wait for the place. If a step answers "No phone" or "the phone is gone", run screen.sh again and `open` the last link you got: your steps go on counting.

How to spend the 60 steps:
- On foot all the time. About half by day, half after dark. A part with your own eyes, a part with the figure from behind. On a phone both are in the menu, and the hour is under Weather.
- Get close: up to windows and through them, up to lamps, signs, desks, benches, doors, cars, fences, stairs, the edge of the road, corners where two things meet. Go into every room that lets you in. Turn around in it. Look up and look down.
- Two or three good looks at a thing tell more than one look at ten things.

What to write down: everything that looks wrong, silly or impossible to you, small or big. A thing in the wrong place, of the wrong size, floating, cut through, missing, doubled, flickering, too bright, too dark; something no builder would build and no person would do. Trust your eyes and your everyday sense; no need to know why. Do not look into any other file, code or report, and do not ask anybody: only what you see counts. Do not report what you only suppose: look again, from another side, until you see it.

Write each thing AT ONCE when you see it, as one block at the end of your notes file `notes/NAME.md`:

    ## N. What is wrong, in one plain sentence
    - Where: in words, and the link
    - Picture: full path of the file
    - What I see, and what I would expect: one to three sentences
    - Settings: day or dark and the hour, own eyes or figure, the Quality the tool names, came by train or not
    - How sure: sure / fairly / not sure

Simple English, your own words, no house address of a person. When your steps are over, run `end`, and answer with the list of your sentences, the worst first, each with its picture path and its link. Say also what you did not get to.

Touch nothing else on this computer: no other commands than the tool, reading your pictures and writing your notes. Send no messages to anyone.
