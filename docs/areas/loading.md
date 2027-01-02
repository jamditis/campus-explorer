# Loading, files and offline

How the files of the viewer and of the two places come to a device, what the page does when one does not come, and what it keeps. It describes the viewer as it is now. `docs/STATE-MACHINES.md` has the flows that were written down before this file: "Startup", "Downloads and retries", "Offline cache" and "Bloomfield". Each section here adds to the one that it names.

## A download that stalls at the start

Adds to "Downloads and retries" in `docs/STATE-MACHINES.md`.

The light town (`lite/town.glb`), for which the opening view and every full tile wait, is asked for once more beside the first time after 4 s without a byte (`QUIET_MS`, `fetchEither`), past the browser's cache, and the first to be whole counts.
