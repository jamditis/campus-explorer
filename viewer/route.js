// Walking directions in walk mode: pick a building, place or room, get a route along the paths of the place shown
// (the campus, or Bloomfield) to its entrance (viewer/paths.json, paths-bloomfield.json, A* in route-math.js), and for a room on inside to the room (viewer/indoor.json,
// indoor-math.js). Starts from the walker: the GPS position when follow me is on, else wherever they stand in
// the model. viewer/nav.js draws the route and guides.
// This module is the one owner of where the visitor wants to go (`wish`). The line on the ground is drawn only while they
// walk: in every other view, and in the other place, the wish waits, and the line comes back with the walk. Only End, a
// new destination or arrival ends it.
import { suggestPlaces } from './places.js';
import { roundDistance } from './nav-math.js';
import { asWalked, frontsOf, parsePaths, route as findRoute, tracksBar } from './route-math.js';
import { parseIndoor, roomRoute } from './indoor-math.js';
import { volumeAt, floorAt, roomHere } from './rooms-math.js';
import { fetchJson, ofRelease } from './fetching.js';

/**
 * Builds the destination picker. Returns { go(place), clear(), restore(way), walkOn(), arrived(), link(), get wish,
 * get current }. Emits `route` with { route, place, stepFree, again } or null (`again`: the same walk by a new way,
 * because the walker left the old one), and `way` with { name, waiting, ended } whenever the wish or its standing changes:
 * `waiting`, the visitor looks at something else in the same place and can walk on; `ended`, they ended the way.
 */
export function createRoute(app, { picked }) {
  const { player } = app;
  const pick = document.createElement('div'); pick.className = 'route-pick';
  pick.innerHTML = `<div class="route-row"><input type="search" class="route-search" placeholder="Address, building or room" autocomplete="off" spellcheck="false" aria-label="Where to"></div>
    <label class="route-free"><input type="checkbox" class="route-stepfree"> Step-free</label>
    <ul class="route-results" role="listbox" aria-label="Places"></ul>`;
  const card = document.createElement('div'); card.className = 'route-card'; /* says that there is no route */ card.hidden = true; card.setAttribute('aria-live', 'polite');
  document.getElementById('menu-way').append(pick);
  const input = pick.querySelector('.route-search'), list = pick.querySelector('.route-results'), free = pick.querySelector('.route-stepfree');

  const maps = new Map(); // the place shown (app.away) -> its paths: { graph, unblocked, loading }
  const here = () => { const id = app.away ?? null; if (!maps.has(id)) maps.set(id, { graph: null, unblocked: null, loading: null }); return maps.get(id); };
  let indoor = null, indoorLoading = null, current = null, ask = 0;
  // { name, spot: [x, z], map, stepFree, from: [x, y, z] | null, place: null until looked up, back: {x, y, z} | null }
  let wish = null;
  // once Follow me has run, where the walker stands can be where the visitor is: no spot of theirs is kept or shared
  let located = false;
  const shown = () => app.away ?? null;
  // the wish stays in the tab too: a reload in the other place, whose address holds none, brings it back
  const KEPT = 'campus-way', keep = () => { try { sessionStorage.setItem(KEPT, JSON.stringify(wish && { ...wish, place: null, back: null })); } catch {} };
  try { if (performance.getEntriesByType('navigation')[0]?.type === 'reload') wish = JSON.parse(sessionStorage.getItem(KEPT)); } catch {}
  const waiting = () => !!wish && !current && app.state.mode !== 'walk' && !app.travelling && app.view.owner === null && wish.map === shown();
  const tell = (ended = false) => { keep(); app.emit('way', { name: wish?.name ?? null, waiting: waiting(), ended }); };
  // a failed fetch is not kept, so the next try fetches again
  // with the edges the walker cannot follow on the model (paths-blocked.json, tools/viewer-test/routecheck.mjs); a
  // missing list blocks nothing, and is asked for again with the next route
  const loadGraph = () => {
    const map = here(), of = app.away ? `-${app.away}` : '', blocked = () => fetchJson(`./viewer/paths-blocked${of}.json`).catch(() => { without = true; return null; }); let without = false;
    return map.loading ??= Promise.all([fetch(ofRelease(`./viewer/paths${of}.json`)).then(r => r.json()), blocked()])
      .then(([j, b]) => { map.unblocked = b ? parsePaths(j, { rooms: b.rooms }) : null; if (without) map.loading = null; return (map.graph = parsePaths(j, b)); })
      .catch(() => { map.loading = null; return (map.graph = null); });
  };
  // a place every way to which crosses a blocked edge still gets a route, over it: better than none
  // (in the town the doors are guesses, so a walk ends on the sidewalk before the place)
  const way = (g, from, place, opts) => findRoute(g, from, place, app.away ? { ...opts, goals: frontsOf(g, place, opts) } : opts);
  const outdoor = (from, place, opts) => { const { graph, unblocked } = here(); return way(graph, from, place, opts) ?? (unblocked && way(unblocked, from, place, opts)); };
  // the indoor graphs, the first time a room is chosen
  const loadIndoor = () => indoorLoading ??= fetch(ofRelease('./viewer/indoor.json')).then(r => r.json()).then(j => (indoor = parseIndoor(j)))
    .catch(() => { indoorLoading = null; return (indoor = null); });

  // Directions in the menu opens the picker in the card
  app.on('menu:page', ({ id }) => {
    if (id !== 'way') return;
    loadGraph(); app.finder.load().then(() => { if (input.value) offer(); }); input.value = ''; offer(); input.focus();
  });
  // with nothing typed: where the last walks went, then the places most people look for, nearest first
  let last = [];
  function offer() {
    const from = player.guide ?? player.position;
    const asked = input.value.trim(), found = asked ? app.finder.find(asked, { limit: 6, only: app.away ?? null }) : { results: [], note: '' };
    const places = asked ? found.results.map(h => h.place) : suggestPlaces(app.places ?? [], from.x, from.z, last, 6);
    const note = text(found.note, 'route-none'); note.setAttribute('role', 'status');
    list.replaceChildren(...(found.note ? [note] : []), ...places.map(place => {
      const li = document.createElement('li'); li.setAttribute('role', 'option');
      const b = document.createElement('button'); b.type = 'button';
      const far = text(roundDistance(Math.hypot(place.x - from.x, place.z - from.z)), 'route-far');
      b.append(text(place.name), far);
      b.onclick = () => { picked(); app.walkTo(place); }; // from above or in flight the walk begins first
      li.append(b); return li;
    }));
  }
  input.oninput = offer;
  // the arrows step through the list and back to the box; Enter in the box takes the first (not one of the near names: they are guesses)
  pick.onkeydown = e => {
    if (e.key === 'Enter' && e.target === input) { if (!list.querySelector('.route-none')) list.querySelector('button')?.click(); e.preventDefault(); return; }
    if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
    e.stopPropagation(); // the arrows walk too (viewer/input.js), also with a button in focus
    const all = [input, ...list.querySelectorAll('button')], i = all.indexOf(document.activeElement);
    if (i < 0) return;
    all[(i + (e.key === 'ArrowDown' ? 1 : -1) + all.length) % all.length].focus(); e.preventDefault();
  };

  function text(t, cls = '') { const s = document.createElement('span'); s.className = cls; s.textContent = t; return s; }
  function clearButton() { const b = document.createElement('button'); b.type = 'button'; b.className = 'route-clear'; b.textContent = 'Clear route'; b.onclick = clear; return b; }

  /**
   * Route from the walker to `place`. Resolves the route, or null when there is none. A call without `again` or `resume`
   * is a new wish; `resume` draws the wish that waited, from where the walker stands now.
   */
  async function go(place, { stepFree = free.checked, again = false, resume = false } = {}) {
    const my = ++ask;
    if (!again && !resume) {
      // the old way goes at once: while the new one is looked for, nobody is guided along it, or arrives by it
      if (current) { current = null; app.emit('route', null); }
      wish = { name: place.name, spot: [place.x, place.z], map: shown(), stepFree, from: null, place, back: null }; tell();
    }
    await loadGraph();
    // the walker's position is stale until walk mode has put them on the ground
    while (!player.guide && (!player.placed || player.busy) && my === ask && app.state.mode === 'walk') await new Promise(r => setTimeout(r, 150));
    if (my !== ask) return null; // cleared, or left walk mode, while the map loaded or the walker landed
    const { graph, unblocked } = here();
    if (!graph) { app.toast('Directions did not load'); return null; }
    const from = player.guide ?? player.position;
    // where this walk began, for a link: never the visitor's own position (follow me)
    if (app.follow?.private) located = true;
    if (wish && !wish.from && !located) wish.from = [from.x, player.position.y, from.z];
    // a walker on a station platform starts on the paths of that side: none of the line goes over the rails
    const bar = tracksBar(app.trains?.tracks.routes, from.x, player.position.y, from.z);
    let r = null;
    if (place.kind === 'room') {
      await loadIndoor();
      if (my !== ask) return null;
      // inside the room's building: start on the floor the walker stands on
      // (the GPS point has no height: the walker's feet give it)
      const at = { x: from.x, y: player.position.y, z: from.z };
      const vols = app.rooms?.volumes ?? [], v = vols[volumeAt(vols, at)];
      const roomAt = (x, z) => app.rooms?.rooms[roomHere(app.rooms, { x, y: at.y + 0.6, z })], here = roomAt(at.x, at.z);
      const inside = v && v.building === place.building ? { floor: floorAt(v.levels, at.y + 0.6), room: here?.building === v.building ? here.name : null, same: (x, z) => !!here && roomAt(x, z) === here } : null;
      r = indoor ? roomRoute(graph, indoor, { x: from.x, z: from.z }, place, { stepFree, inside, bar })
        ?? (unblocked && roomRoute(unblocked, indoor, { x: from.x, z: from.z }, place, { stepFree, inside, bar })) : { missing: true };
      if (r?.missing) {
        // no indoor map: to the building's entrance, as for any building
        const b = (app.places ?? []).find(p => p.kind === 'building' && p.name === place.building);
        r = b ? outdoor({ x: from.x, z: from.z }, b, { stepFree, bar }) : null;
        if (r) r = { ...r, buildingOnly: true };
      }
    } else r = outdoor({ x: from.x, z: from.z }, place, { stepFree, bar });
    if (!r && again) return null; // no way from this spot: the old route stays, and the next look may find one
    if (!r) {
      current = null;
      if (!resume) { wish = null; tell(); } // a wish that waited stays: another spot may have a way
      const none = stepFree ? `No step-free route to ${place.name}` : `No route to ${place.name}`;
      card.hidden = false; card.replaceChildren(text(none), clearButton());
      app.emit('route', null); return null;
    }
    r = asWalked(r);
    // beside a railway the first path can be far off (a platform): the line begins at the walker, and leads them there
    if (bar && !r.indoor && r.offPath > 10) r = { ...r, points: [[from.x, from.z], ...r.points], length: r.length + r.offPath };
    current = { route: r, place, stepFree, again };
    if (wish) wish.back = null;
    if (!again) { const i = last.indexOf(place); if (i >= 0) last.splice(i, 1); last.unshift(place); last.length = Math.min(last.length, 2); }
    card.hidden = true; // the banner says it all (nav.js)
    app.emit('route', current);
    tell();
    return r;
  }

  function hide() { ask++; current = null; card.hidden = true; card.replaceChildren(); app.emit('route', null); }
  /** The visitor ends the way (End, Clear). */
  function clear() { wish = null; hide(); tell(true); }
  /** The walker is there: nothing is wished for any more, while the arrival card stays. */
  function arrived() { wish = null; tell(); }
  /** Something else is on the screen, or the other place: the line goes and the wish stays. */
  function wait() {
    if (wish && current && !located) { const { x, y, z } = player.position; wish.back = { x, y, z }; } // where the walker stood
    hide(); tell();
  }

  /** The place a link names, by its name and the nearest spot; null when this place has none of that name. */
  async function lookUp({ name, spot, map }) {
    await Promise.all([app.finder.load(), app.roomsReady]);
    const same = app.finder.find(name, { limit: 20, only: map }).results.map(h => h.place).filter(p => p.name === name);
    const far = p => Math.hypot(p.x - spot[0], p.z - spot[1]);
    return same.sort((a, b) => far(a) - far(b))[0] ?? null;
  }

  /** Draw the wish that waits, once the visitor walks in its place. */
  async function resume() {
    const w = wish;
    if (!w || current || app.state.mode !== 'walk' || app.travelling || w.map !== shown()) return;
    if (!w.place) {
      const my = ++ask, found = await lookUp(w);
      if (my !== ask || wish !== w) return;
      if (!found) { if (app.places?.length) { wish = null; app.toast(`${w.name} is not on the map`); tell(); } return; } // else: asked again with the names
      w.place = found;
    }
    await go(w.place, { stepFree: w.stepFree, resume: true });
  }

  /** A wish from a link: `way` of permalink.js, in the place `map`. */
  function restore({ name, at, from, stepFree }, map) {
    hide(); free.checked = stepFree;
    wish = { name, spot: at, map, stepFree, from: from ?? null, place: null, back: null };
    tell(); resume();
  }

  /** The wish as a link holds it, while its place is shown. */
  function link() {
    if (!wish || wish.map !== shown()) return null;
    const { name, spot, stepFree, from } = wish;
    return { name, at: spot, stepFree, from: app.follow?.private ? null : from };
  }

  /** Back on foot where the walker stood, else where the walk began. The line follows with the mode. */
  async function walkOn() {
    const w = wish; if (!w || w.map !== shown()) return;
    const at = w.back ?? (w.from && { x: w.from[0], y: w.from[1], z: w.from[2] });
    if (at) await app.setMode('walk', { at }); else await app.walkIn();
  }

  app.on('away', ({ place }) => { // the paths and the names there are others, and the town's search has no rooms
    wait(); last = []; input.placeholder = place ? 'Address or place' : 'Address, building or room';
    if (pick.offsetParent) picked(); // the picker shows the names of the other place
  });
  app.on('mode', ({ mode }) => { if (mode !== 'walk') wait(); else { resume(); tell(); } });
  app.on('travel', () => { resume(); tell(); });
  app.on('follow', ({ on }) => { if (on) { located = true; if (wish) wish.back = null; } });
  // the tracks came in after the way was drawn: it is looked for again, on the walker's side of them
  app.on('trains:there', () => { if (current) go(current.place, { stepFree: current.stepFree, again: true }); });
  app.on('places', () => resume());
  // a tour that the visitor closes gives them their walk back; one that ran to its end shows the whole campus instead
  let toured = false, over = false;
  app.on('tour', ({ running, index, count }) => { over = !running && index >= count; });
  app.on('view', ({ owner, previous, reason }) => {
    if (owner === 'tour') toured = app.state.mode === 'walk' && !!wish;
    else if (previous === 'tour' && toured) {
      toured = false;
      // after the tour's own stop or end, which says which of the two it was
      if (owner === null && reason === 'release') queueMicrotask(() => { if (!over && app.view.owner === null && app.state.mode === 'orbit') walkOn(); });
    }
    tell();
  });

  return { go, clear, arrived, restore, walkOn, link, card, get wish() { return wish; }, /** Where a walker stood when the wish began to wait, in the place shown; else null. */ get back() { return wish?.map === shown() ? wish.back : null; }, get current() { return current; }, /** The paths of the place shown, or null until they are in. */ get graph() { return here().graph; }, loadGraph };
}
