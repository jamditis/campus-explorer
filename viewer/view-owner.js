// Pure. Who drives the view: one owner at a time (docs/STATE-MACHINES.md "View owner"). null is the user; a module
// that moves the camera or the walker by itself (the tour, the film, follow me) or needs the view held still in one
// mode (measure) registers a name, takes the view to run and releases it when it ends. Taking the view stops the
// owner before it, so no two of them ever run together and none of them needs to know about the others.

/**
 * @param {{ cancel?: () => void, changed?: (detail: { owner: string|null, previous: string|null, reason: string }) => void }} hooks
 *   `cancel`: stop any eased move and its landing (they belong to the owner that started them). `changed`: after
 *   each change of owner.
 */
export function createViewOwner({ cancel = () => {}, changed = () => {} } = {}) {
  const owners = new Map();
  let owner = null, handing = false; // handing: the old owner's stop is running

  /**
   * Register a module. `stop(reason, next)` ends it when the view goes to `next` for `reason`. `mode`: the navigation
   * mode it runs in (a switch to another mode hands the view to the user). `userDriven`: the user works in the view
   * while it owns it (measure: clicking points; follow me: dragging to look), so their input and the moves they ask for
   * leave it running (a move to a place still ends follow me: it switches to orbit, and follow me runs in walk).
   */
  function define(name, { stop, mode = null, userDriven = false }) {
    owners.set(name, { stop, mode, userDriven });
  }

  /** Give the view to `name` (null: the user), for `reason`. The owner before it is stopped first. */
  function take(name, reason = 'take') {
    if (name !== null && !owners.has(name)) throw new Error(`no view owner named ${name}`);
    const previous = owner;
    if (previous === name) return false;
    owner = name;
    cancel();
    // the old owner's stop may release (a no-op now) or switch the mode back; the moves and mode switches it makes
    // while it stops are its own, not the user's, so they do not take the view from the new owner (moved, mode)
    if (previous !== null) {
      handing = true;
      try { owners.get(previous).stop(reason, name); } finally { handing = false; }
    }
    changed({ owner, previous, reason });
    return true;
  }

  /** `name` ends by itself: the view goes back to the user. A no-op when `name` does not own it. */
  function release(name, reason = 'release') {
    if (owner === null || owner !== name) return false;
    owner = null;
    changed({ owner: null, previous: name, reason });
    return true;
  }

  /** A camera move asked for by `by` (null: the user): unless the owner asked for it, the user takes the view. */
  function moved(by) {
    if (handing || owner === null || by === owner || owners.get(owner).userDriven) return false;
    return take(null, 'move');
  }

  /** Input on the view (pointer, wheel, touch): any move under way stops, and the user takes the view. */
  function input() {
    if (owner === null || owners.get(owner).userDriven) { cancel(); return false; }
    return take(null, 'input');
  }

  /** A switch to navigation `mode`: an owner that runs in another mode gives the view to the user. */
  function mode(next) {
    const need = handing || owner === null ? null : owners.get(owner).mode;
    if (need === null || need === next) return false;
    return take(null, 'mode');
  }

  return {
    define, take, release, moved, mode, input,
    get owner() { return owner; },
    /** Whether the user works in the view: nobody owns it, or one that leaves it to them (`userDriven`). */
    get byUser() { return owner === null || owners.get(owner).userDriven; },
    /** The mode `name` runs in, or null. */
    modeOf: name => owners.get(name)?.mode ?? null,
  };
}
