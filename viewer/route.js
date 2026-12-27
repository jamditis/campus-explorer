// Walking directions in walk mode: pick a building, place or room, get a route along the campus paths to its
// entrance (viewer/paths.json, A* in route-math.js), and for a room on inside to the room (viewer/indoor.json,
// indoor-math.js). Starts from the walker: the GPS position when follow me is on, else wherever they stand in
// the model. viewer/nav.js draws the route and guides.
import { searchPlaces, suggestPlaces } from './places.js';
import { roundDistance } from './nav-math.js';
import { parsePaths, route as findRoute, walkMinutes } from './route-math.js';
import { parseIndoor, roomRoute, STAIR, LIFT } from './indoor-math.js';
import { searchPool, volumeAt, floorAt, roomHere } from './rooms-math.js';

/**
 * Builds the destination picker. Returns { go(place), clear(), pick(), get current }. Emits `route` with { route, place,
 * stepFree, again } or null; `again`: the same walk by a new way, because the walker left the old one.
 */
export function createRoute(app) {
  const { player } = app;
  const box = document.querySelector('.follow') ?? document.getElementById('overlay');
  const open = document.createElement('button');
  open.type = 'button'; open.className = 'follow-btn route-open'; open.setAttribute('aria-expanded', 'false');
  open.innerHTML = '<svg class="follow-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M5 21V4h10l-1.5 3.5L15 11H7v10z"/></svg><span class="follow-main">Go to a place</span><span class="follow-note">Walking directions</span>';
  open.setAttribute('aria-label', 'Go to a place');
  const pick = document.createElement('div'); pick.className = 'route-pick'; pick.hidden = true;
  pick.innerHTML = `<div class="route-row"><input type="search" class="route-search" placeholder="Building, place or room" autocomplete="off" spellcheck="false" aria-label="Where to">
    <button type="button" class="route-close" aria-label="Close">×</button></div>
    <label class="route-free"><input type="checkbox" class="route-stepfree"> Step-free (no stairs or steep slopes)</label>
    <ul class="route-results" role="listbox" aria-label="Places"></ul>`;
  const card = document.createElement('div'); card.className = 'route-card'; card.hidden = true; card.setAttribute('aria-live', 'polite');
  box.append(open, pick, card);
  const input = pick.querySelector('.route-search'), list = pick.querySelector('.route-results'), free = pick.querySelector('.route-stepfree');

  let graph = null, unblocked = null, loading = null, indoor = null, indoorLoading = null, current = null, ask = 0;
  // a failed fetch is not kept, so the next try fetches again
  // with the edges the walker cannot follow on the model (paths-blocked.json, tools/viewer-test/routecheck.mjs); a
  // missing list blocks nothing
  const blocked = () => fetch('./viewer/paths-blocked.json').then(r => (r.ok ? r.json() : null)).catch(() => null);
  const loadGraph = () => loading ??= Promise.all([fetch('./viewer/paths.json').then(r => r.json()), blocked()])
    .then(([j, b]) => { unblocked = b ? parsePaths(j) : null; return (graph = parsePaths(j, b)); })
    .catch(() => { loading = null; return (graph = null); });
  // a place every way to which crosses a blocked edge still gets a route, over it: better than none
  const outdoor = (from, place, opts) => findRoute(graph, from, place, opts) ?? (unblocked && findRoute(unblocked, from, place, opts));
  // the indoor graphs, the first time a room is chosen
  const loadIndoor = () => indoorLoading ??= fetch('./viewer/indoor.json').then(r => r.json()).then(j => (indoor = parseIndoor(j)))
    .catch(() => { indoorLoading = null; return (indoor = null); });

  function showPick(on) {
    pick.hidden = !on; open.setAttribute('aria-expanded', on);
    if (on) { loadGraph(); input.value = ''; offer(); if (document.pointerLockElement) document.exitPointerLock(); input.focus(); }
  }
  open.onclick = () => showPick(pick.hidden);
  pick.querySelector('.route-close').onclick = () => showPick(false);
  // with nothing typed: where the last walks went, then the places most people look for, nearest first
  const last = [];
  function offer() {
    const from = player.guide ?? player.position;
    const places = input.value.trim()
      ? searchPlaces(searchPool(app.places ?? [], app.roomPlaces ?? [], input.value), input.value, 6).map(h => h.place)
      : suggestPlaces(app.places ?? [], from.x, from.z, last, 6);
    list.replaceChildren(...places.map(place => {
      const li = document.createElement('li'); li.setAttribute('role', 'option');
      const b = document.createElement('button'); b.type = 'button';
      const far = text(roundDistance(Math.hypot(place.x - from.x, place.z - from.z)), 'route-far'); far.title = 'Straight line';
      b.append(text(place.name), far);
      b.onclick = () => { showPick(false); go(place); };
      li.append(b); return li;
    }));
  }
  input.oninput = offer;
  // the arrows step through the list and back to the box; Enter in the box takes the first
  pick.onkeydown = e => {
    if (e.key === 'Escape') { showPick(false); open.focus(); return; }
    if (e.key === 'Enter' && e.target === input) { list.querySelector('button')?.click(); e.preventDefault(); return; }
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
      if (!inside.cut) notes.push(`No door is cut into the model at the entrance yet: the route ends there. ${place.name} is on floor ${inside.floor}, about ${Math.round(inside.length)} m inside`);
      if (!inside.door) notes.push('The plan shows no door into this room: the route ends beside it');
      notes.push('Rooms, doors and stairs are read off plans and may be a little off');
    } else if (r.buildingOnly) notes.push(`No indoor map for ${place.building}: the route ends at the building`);
    else if (!r.goal.mapped) notes.push('Entrance approximate');
    if (r.steps) notes.push('Has stairs');
    if (r.steep) notes.push('Has steep stretches');
    if (stepFree) notes.push('Step-free');
    if (r.offPath > 8) notes.push(`Starts at the nearest ${stepFree ? 'step-free ' : ''}path, ${Math.round(r.offPath)} m from you`);
    card.replaceChildren(
      text(`To ${place.name}`, 'route-to'),
      text(`${Math.round(r.length)} m · ${walkMinutes(r.length)} min walk`, 'route-len'),
      ...(notes.length ? [text(notes.join(' · '), 'route-notes')] : []),
      clearButton(),
    );
  }
  function text(t, cls = '') { const s = document.createElement('span'); s.className = cls; s.textContent = t; return s; }
  function clearButton() { const b = document.createElement('button'); b.type = 'button'; b.className = 'route-clear'; b.textContent = 'Clear route'; b.onclick = clear; return b; }

  /** Route from the walker to `place`. Resolves the route, or null when there is none. */
  async function go(place, { stepFree = free.checked, again = false } = {}) {
    const my = ++ask;
    await loadGraph();
    // the walker's position is stale until walk mode has put them on the ground
    while (!player.guide && (!player.placed || player.busy) && my === ask && app.state.mode === 'walk') await new Promise(r => setTimeout(r, 150));
    if (my !== ask) return null; // cleared, or left walk mode, while the map loaded or the walker landed
    if (!graph) { app.toast('The path map did not load.'); return null; }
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
        app.toast(`No indoor map for ${place.building}: the route ends at the building.`);
        r = b ? outdoor({ x: from.x, z: from.z }, b, { stepFree }) : null;
        if (r) r = { ...r, buildingOnly: true };
      }
    } else r = outdoor({ x: from.x, z: from.z }, place, { stepFree });
    if (!r && again) return null; // no way from this spot: the old route stays, and the next look may find one
    if (!r) {
      current = null;
      const none = stepFree ? `No step-free route to ${place.name} on the path map.` : `No route to ${place.name}: you are away from the campus paths.`;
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

  return { go, clear, pick: () => showPick(pick.hidden), get current() { return current; }, get graph() { return graph; }, loadGraph };
}
