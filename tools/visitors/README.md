# Visitors

Agents that know nothing of the page use it with a finger or a mouse and write down what they see. They get only `wander.md`, a name and a place to begin.

| File | What it does |
| --- | --- |
| `wander.md` | the page that each visitor reads |
| `screen.sh NAME desk\|phone` | opens a visitor's screen, or opens it again after it was closed |
| `phone.mjs NAME GESTURE` | one step: the answer is a picture, the link of the place and the quality |
| `bridge.mjs`, `halo/driver.mjs` | keep the screen open between two steps |
| `over.mjs BRANCH\|COMMIT run/NAME.json` | lets a visitor use the code of a branch or an older commit over the live page (fourth argument of `bridge.mjs`, with its full path) |
| `six-faults.mjs OVER.json OUT` | plays three faults from the notes on a computer and a phone |
| `trips.md` | plan of a test of two versions of the train trip, not run yet |
| `notes/` | six walks of January 2, 2027 (`ana`, `bert`, `chloe`, `dov`, `edda`, `finn`: 116 notes) and the three rounds before them |

Set `PLAYWRIGHT_PATH` to a folder with `playwright-core`. The files were used outside the repository; after the move only their syntax is checked. The pictures that the notes name are not in the repository.
