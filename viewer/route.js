// Walking directions in walk mode, in both places: pick a building, place, address or room, get a route along the paths to
// its entrance (viewer/paths.json, a town's <town>-paths.json, A* in route-math.js), and for a room on inside to the room (viewer/indoor.json,
// indoor-math.js). Starts from the walker: the GPS position when follow me is on, else wherever they stand in
// the model. viewer/nav.js draws the route and guides.
import { suggestPlaces } from './places.js';
import { roundDistance } from './nav-math.js';
import { parsePaths, route as findRoute, walkMinutes } from './route-math.js';
import { parseIndoor, roomRoute, STAIR, LIFT } from './indoor-math.js';
import { volumeAt, floorAt, roomHere } from './rooms-math.js';

/**
 * Builds the destination picker. Returns { go(place), clear(), pick(), get current }. Emits `route` with { route, place,
 * stepFree, again } or null; `again`: the same walk by a new way, because the walker left the old one.
 */
export function createRoute(app) {
  const { player } = app;
  const box = document.querySelector('.follow') ?? document.getElementById('overlay');
  const open = document.createElement('button');
  open.type = 'button'; open.className = 'follow-btn route-open'; open.setAttribute('aria-expanded', 'false');
  open.innerHTML = '<svg class="follow-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M5 21V4h10l-1.5 3.5L15 11H7v10z"/></svg><span class="follow-main">Go to a place</span>';
  open.setAttribute('aria-label', 'Go to a place');
  const pick = document.createElement('div'); pick.className = 'route-pick'; pick.hidden = true;
  pick.innerHTML = `<div class="route-row"><input type="search" class="route-search" placeholder="Address, building or room" autocomplete="off" spellcheck="false" aria-label="Where to">
    <button type="button" class="route-close" aria-label="Close">×</button></div>
    <label class="route-free"><input type="checkbox" class="route-stepfree"> Step-free</label>
    <ul class="route-results" role="listbox" aria-label="Places"></ul>`;
  const card = document.createElement('div'); card.className = 'route-card'; card.hidden = true; card.setAttribute('aria-live', 'polite');
  box.append(open, pick, card);
  const input = pick.querySelector('.route-search'), list = pick.querySelector('.route-results'), free = pick.querySelector('.route-stepfree');

  let indoor = null, indoorLoading = null, current = null, ask = 0;
  // a failed fetch is not kept, so the next try fetches again
  // with the edges the walker cannot follow on the model (paths-blocked.json, tools/viewer-test/routecheck.mjs); a
  // missing list blocks nothing
  const nets = new Map(); // the campus's paths and each town's: { graph, unblocked, loading }
  const net = () => { const at = app.away ?? ''; if (!nets.has(at)) nets.set(at, { graph: null, unblocked: null, loading: null }); return nets.get(at); };
  const loadGraph = () => {
    const n = net(), file = `./viewer/${app.away ? `${app.away}-` : ''}paths`;
    const blocked = () => fetch(`${file}-blocked.json`).then(r => (r.ok ? r.json() : null)).catch(() => null);
    return n.loading ??= Promise.all([fetch(`${file}.json`).then(r => r.json()), blocked()])
      .then(([j, b]) => { n.unblocked = b ? parsePaths(j) : null; return (n.graph = parsePaths(j, b)); })
      .catch(() => { n.loading = null; return null; });
  };
  // a place every way to which crosses a blocked edge still gets a route, over it: better than none
  const outdoor = (from, place, opts) => { const { graph, unblocked } = net(); return findRoute(graph, from, place, opts) ?? (unblocked && findRoute(unblocked, from, place, opts)); };
  // the indoor graphs, the first time a room is chosen
  const loadIndoor = () => indoorLoading ??= fetch('./viewer/indoor.json').then(r => r.json()).then(j => (indoor = parseIndoor(j)))
    .catch(() => { indoorLoading = null; return (indoor = null); });

  function showPick(on) {
    pick.hidden = !on; open.setAttribute('aria-expanded', on);
    if (on) { loadGraph(); app.finder.load().then(() => { if (!pick.hidden && input.value) offer(); }); input.value = ''; offer(); if (document.pointerLockElement) document.exitPointerLock(); input.focus(); }
  }
  open.onclick = () => showPick(pick.hidden);
  pick.querySelector('.route-close').onclick = () => showPick(false);
  // with nothing typed: where the last walks went, then the places most people look for, nearest first
  const last = [];
  function offer() {
    const from = player.guide ?? player.position;
    const asked = input.value.trim(), found = asked ? app.finder.find(asked, { limit: 6 }) : { results: [], note: '' }, here = app.away ?? null;
    const places = asked ? found.results : suggestPlaces(app.places ?? [], from.x, from.z, last, 6).map(place => ({ place, map: here }));
    const note = text(found.note, 'route-none'); note.setAttribute('role', 'status');
    list.replaceChildren(...(found.note ? [note] : []), ...places.map(({ place, map }) => {
      const li = document.createElement('li'); li.setAttribute('role', 'option');
      const b = document.createElement('button'); b.type = 'button';
      const far = text(map === here ? roundDistance(Math.hypot(place.x - from.x, place.z - from.z)) : `By train, ${map ? 'Bloomfield' : 'Montclair'}`, 'route-far');
      b.append(text(place.name), far);
      b.onclick = () => { showPick(false); if (map === here) go(place); else toTrain(place, from); };
      li.append(b); return li;
    }));
  }
  input.oninput = offer;
  // the arrows step through the list and back to the box; Enter in the box takes the first (not one of the near names: they are guesses)
  pick.onkeydown = e => {
    if (e.key === 'Escape') { showPick(false); open.focus(); return; }
    if (e.key === 'Enter' && e.target === input) { if (!list.querySelector('.route-none')) list.querySelector('button')?.click(); e.preventDefault(); return; }
    if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
    e.stopPropagation(); // the arrows walk too (viewer/input.js), also with a button in focus
    const all = [input, ...list.querySelectorAll('button')], i = all.indexOf(document.activeElement);
    if (i < 0) return;
    all[(i + (e.key === 'ArrowDown' ? 1 : -1) + all.length) % all.length].focus(); e.preventDefault();
  };

  function describe() {
    const { route: r, place, stepFree } = current, inside = r.indoor;
    const notes = [];
    if (inside) {
      const rides = inside.events.filter(e => e.kind === STAIR || e.kind === LIFT).map(e => e.text);
      notes.push(...(rides.length ? rides : [`Floor ${inside.floor}`]));
    } else if (r.buildingOnly) notes.push(`As far as ${place.building}`);
    if (r.steps) notes.push('Stairs');
    if (r.steep) notes.push('Steep');
    if (stepFree) notes.push('Step-free');
    card.replaceChildren(
      text(`To ${place.name}`, 'route-to'),
      text(`${Math.round(r.length)} m · ${walkMinutes(r.length)} min walk`, 'route-len'),
      ...(notes.length ? [text(notes.join(' · '), 'route-notes')] : []),
      clearButton(),
    );
  }
  function text(t, cls = '') { const s = document.createElement('span'); s.className = cls; s.textContent = t; return s; }
  function clearButton() { const b = document.createElement('button'); b.type = 'button'; b.className = 'route-clear'; b.textContent = 'Clear route'; b.onclick = clear; return b; }

  /** The other place is a train ride away: the way to the nearest station here. */
  function toTrain(place, from) {
    const far = p => Math.hypot(p.x - from.x, p.z - from.z), stop = (app.places ?? []).filter(p => p.kind === 'station').sort((a, b) => far(a) - far(b))[0];
    if (!stop) return;
    app.toast(app.away ? 'Take the train to Montclair' : 'Take the train to Bloomfield'); go(stop);
  }

  /** Route from the walker to `place`. Resolves the route, or null when there is none. */
  async function go(place, { stepFree = free.checked, again = false } = {}) {
    const my = ++ask;
    await loadGraph();
    // the walker's position is stale until walk mode has put them on the ground
    while (!player.guide && (!player.placed || player.busy) && my === ask && app.state.mode === 'walk') await new Promise(r => setTimeout(r, 150));
    if (my !== ask) return null; // cleared, or left walk mode, while the map loaded or the walker landed
    const { graph, unblocked } = net();
    if (!graph) { app.toast('Directions did not load'); return null; }
    const from = player.guide ?? player.position;
    let r = null;
    if (place.kind === 'room') {
      await loadIndoor();
      if (my !== ask) return null;
      // inside the room's building: start on the floor the walker stands on
      // (the GPS point has no height: the walker's feet give it)
      const at = { x: from.x, y: player.position.y, z: from.z };
      const vols = app.rooms?.volumes ?? [], v = vols[volumeAt(vols, at)];
      const here = app.rooms?.rooms[roomHere(app.rooms, { ...at, y: at.y + 0.6 })];
      const inside = v && v.building === place.building ? { floor: floorAt(v.levels, at.y + 0.6), room: here?.building === v.building ? here.name : null } : null;
      r = indoor ? roomRoute(graph, indoor, { x: from.x, z: from.z }, place, { stepFree, inside })
        ?? (unblocked && roomRoute(unblocked, indoor, { x: from.x, z: from.z }, place, { stepFree, inside })) : { missing: true };
      if (r?.missing) {
        // no indoor map: to the building's entrance, as for any building
        const b = (app.places ?? []).find(p => p.kind === 'building' && p.name === place.building);
        r = b ? outdoor({ x: from.x, z: from.z }, b, { stepFree }) : null;
        if (r) r = { ...r, buildingOnly: true };
      }
    } else r = outdoor({ x: from.x, z: from.z }, place, { stepFree });
    if (!r && again) return null; // no way from this spot: the old route stays, and the next look may find one
    if (!r) {
      current = null;
      const none = stepFree ? `No step-free route to ${place.name}` : `No route to ${place.name}`;
      card.hidden = false; card.replaceChildren(text(none), clearButton());
      app.emit('route', null); return null;
    }
    current = { route: r, place, stepFree, again };
    if (!again) { const i = last.indexOf(place); if (i >= 0) last.splice(i, 1); last.unshift(place); last.length = Math.min(last.length, 2); }
    describe(); card.hidden = false;
    app.emit('route', current);
    return r;
  }

  function clear() {
    ask++; current = null; card.hidden = true; card.replaceChildren(); app.emit('route', null);
  }

  app.on('mode', ({ mode }) => { if (mode !== 'walk') { showPick(false); clear(); } });
  app.on('away', () => { last.length = 0; showPick(false); clear(); }); // the paths and names there are others

  return { go, clear, pick: () => showPick(pick.hidden), get current() { return current; }, get graph() { return net().graph; }, loadGraph };
}
