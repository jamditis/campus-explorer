# Loading, files and offline

How the files of the viewer and of the two places come to a device, what the page does when one does not come, and what it keeps. It describes the viewer as it is now. `docs/STATE-MACHINES.md` has the flows that were written down before this file: "Startup", "Downloads and retries", "Offline cache" and "Bloomfield". Each section here adds to the one that it names.

## The scripts of the viewer

Adds to "Startup" in `docs/STATE-MACHINES.md`.

`app.js` and the modules that it imports show every later error, so the page's own script after the start card (`index.html`) shows the error when they do not arrive. The `error` event of the module script, or its `load` event without `window.__campus` (the files are in but do not fit together), takes the start card and the still away, stops the loading overlay (`failed`) and shows the error card: "Part of the page did not load.", or that the device is offline. Try again reloads the page, and the page reloads by itself when the device is online again. What was chosen on the start card goes along in `campus-reload`, as in "Offline cache" (`docs/STATE-MACHINES.md`).

A script that hangs gives no event for minutes, so the script looks at the time since a file of the page last came in: after 15 s the words are "Slow connection…", and after 30 s the card offers Try again, but not while the start card is up. The card takes the focus, and what the overlay hides is `inert`. Card and words go when a file comes in or the viewer runs. A reason that the viewer gave itself ("Renderer startup" there) stays.
