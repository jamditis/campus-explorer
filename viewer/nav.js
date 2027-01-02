// Navigation HUD for walking directions: a ribbon on the ground ahead of the walker, a direction arrow, the next
// turn or step (go in, take the stairs or lift) with what stands there and the step after it, the distance and time
// left, a marker over the place itself (viewer/nav-marker.js), and an arrival message. Follows `route` events from viewer/route.js. A route to a room runs on indoors: its points carry
// the floor's height, and at a stair or lift landing the walker is taken to the landing on the next floor
// (the plans model stair and lift cores as closed blocks). Cheap on the lite profile: one mesh with one small
// texture; the words change 5 times a second, the arrow and the marker with every frame drawn.
import * as THREE from 'three';
import { LIFT as BY_LIFT } from './indoor-math.js';
import { polyline, progress, pointAt, turns, stepsAhead, landmark, rejoin, easeAngle, roundDistance, arrowAngle, isHop, arrival, sameStep } from './nav-math.js';
import { createMarker } from './nav-marker.js';
import { walkMinutes } from './route-math.js';
import { canvasTexture } from './canvas-texture.js';
import { groundAhead } from './ground-math.js';

const WIDTH = 1;      // ribbon width, metres
const LIFT = 0.1;       // above the ground
const DRAPE_M = 2;      // a ribbon point at least this often, so it follows the ground
const CHEVRON_M = 2.5;  // one chevron every this many metres
const AHEAD_M = 12;     // the arrow points at the route this far ahead
const ARRIVE_M = 10;    // this close to the entrance is arrival
const WALL_M = 40;      // this close to the end, look for a wall across the rest of an outdoor route
const ARRIVE_ROOM_M = 3; // this close to a room's point, on its floor, is arrival
const LANDING_M = 2.5;  // this close to a stair or lift landing, on its floor, rides it
// farther than this from the route for this long: a new route from here. A phone's GPS wanders (its accuracy is added)
const OFF = { model: { m: 10, s: 0.8 }, gps: { m: 20, s: 3 } };
const FLOW = 0.7;       // chevrons a second that run along the ribbon, while frames are drawn
const BEHIND_DEG = 125; // the route goes on this far round from the view: "Turn around"
const DONE_MS = 12000;  // the arrival card goes by itself after this
const UI_MS = 200;

function chevronTexture() {
  const t = canvasTexture(64, g => {
    // a blue band with light edges (u across), a white chevron pointing along it (v up): seen on snow, on pale concrete
    // and at night alike, which a glow added to the ground was not
    const band = g.createLinearGradient(0, 0, 64, 0);
    for (const [at, a] of [[0, 0], [0.06, 0.85], [0.94, 0.85], [1, 0]]) band.addColorStop(at, `rgba(24,104,232,${a})`);
    g.fillStyle = band; g.fillRect(0, 0, 64, 64);
    g.fillStyle = 'rgba(214,234,255,.9)'; g.fillRect(5, 0, 3, 64); g.fillRect(56, 0, 3, 64);
    g.strokeStyle = '#fff'; g.lineWidth = 8; g.lineCap = 'round'; g.lineJoin = 'round';
    g.beginPath(); g.moveTo(19, 43); g.lineTo(32, 23); g.lineTo(45, 43); g.stroke();
  });
  t.wrapS = THREE.ClampToEdgeWrapping; t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

/** What a walker may want to know of the route, for the banner: ' · Stairs'. */
const notesOf = ({ route: r, place, stepFree }) => [r.steps ? (stepFree ? 'Starts with stairs' : 'Stairs') : r.steep && 'Steep', stepFree && !r.steps && 'Step-free', r.buildingOnly && `As far as ${place.building}`].filter(Boolean).map(s => ` · ${s}`).join('');

export function createNav(app) {
  const { scene, world, player, camera } = app;
  const box = document.createElement('div'); box.className = 'way';
  const hud = document.createElement('div'); hud.className = 'nav';
  hud.innerHTML = `<span class="nav-sign"><svg class="nav-arrow" viewBox="0 0 48 48" aria-hidden="true"><path d="M24 4 L40 40 L24 31 L8 40 Z"/></svg></span>
    <div class="nav-text"><span class="nav-step"></span><span class="nav-then"></span><span class="nav-left"></span></div>
    <button type="button" class="nav-walk">Walk on</button><button type="button" class="nav-end" aria-label="End directions" title="End directions">×</button><i class="nav-bar"></i>`;
  box.append(hud, app.route.card); app.out.add('way', box);
  const arrow = hud.querySelector('.nav-arrow'), stepEl = hud.querySelector('.nav-step'), thenEl = hud.querySelector('.nav-then'), leftEl = hud.querySelector('.nav-left');
  hud.querySelector('.nav-end').onclick = () => app.route.clear();
  hud.querySelector('.nav-walk').onclick = () => app.route.walkOn();
  const bar = hud.querySelector('.nav-bar'), marker = createMarker(app);
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

  const material = new THREE.MeshBasicMaterial({
    map: chevronTexture(), transparent: true, opacity: 0.8, depthWrite: false,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, side: THREE.DoubleSide, fog: false, toneMapped: false,
  });
  let mesh = null, nav = null, lastUi = 0, offSince = 0, arrived = false, angle = null, doneTimer = 0;
  let told = null, holdUntil = 0; // the step a screen reader was last told; no new route is looked for before this time
  const put = (el, text) => { if (el.textContent !== text) el.textContent = text; };

  function ribbon(points) {
    // drape: a point every DRAPE_M at the surface under it; indoors on the floor (`fy`), and no ribbon across a hop
    const flat = [];
    for (let k = 0; k < points.length; k++) {
      if (!k) { flat.push({ x: points[0][0], z: points[0][1], fy: points[0][2], cut: false }); continue; }
      const [x0, z0] = points[k - 1], [x1, z1, fy] = points[k];
      const hop = isHop(points, k - 1);
      const n = hop ? 1 : Math.max(1, Math.ceil(Math.hypot(x1 - x0, z1 - z0) / DRAPE_M));
      for (let i = 1; i <= n; i++) flat.push({ x: x0 + (x1 - x0) * i / n, z: z0 + (z1 - z0) * i / n, fy: Number.isFinite(fy) ? fy : points[k - 1][2], cut: hop });
    }
    const n = flat.length, pos = new Float32Array(n * 6), uv = new Float32Array(n * 4), index = [], along = [0], first = [0];
    let y = player.position.y;
    for (let i = 0; i < n; i++) {
      const { x, z, fy } = flat[i];
      const { x: px, z: pz } = flat[Math.max(0, i - 1)], { x: nx, z: nz } = flat[Math.min(n - 1, i + 1)];
      let dx = nx - px, dz = nz - pz; const l = Math.hypot(dx, dz) || 1; dx /= l; dz /= l;
      if (i) along.push(along[i - 1] + Math.hypot(x - flat[i - 1].x, z - flat[i - 1].z));
      // the ground ahead of the last point (indoors: of the floor level), so the ribbon is never laid on a roof,
      // a wall top or a tree it passes under, and still climbs a steep slope
      const run = i ? Math.hypot(x - flat[i - 1].x, z - flat[i - 1].z) : 0;
      const g = groundAhead(top => world.groundAt(x, z, top), Number.isFinite(fy) ? fy : y, run);
      if (g !== null) y = g; else if (Number.isFinite(fy)) y = fy; else if (app.away) { const land = world.roughGroundAt(x, z); if (land !== null) { y = land; nav.rough = true; } } // far off, until the ground there can be measured
      // the two edges, half the width either side across the direction of travel
      const hx = -dz * WIDTH / 2, hz = dx * WIDTH / 2;
      pos.set([x + hx, y + LIFT, z + hz, x - hx, y + LIFT, z - hz], i * 6);
      const v = along[i] / CHEVRON_M; uv.set([0, v, 1, v], i * 4);
      if (i && !flat[i].cut) index.push(2 * i - 2, 2 * i - 1, 2 * i, 2 * i - 1, 2 * i + 1, 2 * i);
      first.push(index.length); // where the piece from point i on starts (a hop has none)
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    geo.setIndex(index);
    geo.computeBoundingSphere();
    return { geo, along, first };
  }

  function build() {
    if (mesh) { scene.remove(mesh); mesh.geometry.dispose(); mesh = null; }
    if (!nav) { app.invalidate(); return; }
    nav.rough = false; const { geo, along, first } = ribbon(nav.line.pts);
    nav.along = along; nav.first = first;
    mesh = new THREE.Mesh(geo, material); mesh.name = 'route-ribbon'; mesh.renderOrder = 3;
    scene.add(mesh); trim(); app.invalidate();
  }

  // hide the ribbon the walker has already passed
  function trim() {
    if (!mesh || !nav.along) return;
    let i = 0; while (i < nav.along.length - 1 && nav.along[i + 1] < nav.s - 1) i++;
    const start = nav.first[i], count = Math.max(0, nav.first.at(-1) - start);
    if (mesh.geometry.drawRange.start !== start) { mesh.geometry.setDrawRange(start, count); app.invalidate(); }
  }

  app.on('route', r => {
    clearTimeout(doneTimer);
    if (!r) { nav = null; hud.hidden = true; app.out.show('way', !app.route.card.hidden); marker.hide(); build(); return; }
    const line = polyline(r.route.points), indoor = r.route.indoor ?? null;
    const events = (indoor?.events ?? []).map(e => ({ ...e, s: line.at[e.index], done: false }));
    nav = { line, turns: turns(line), place: r.place, stepFree: r.stepFree, s: 0, seg: 0, along: null, indoor, events, wall: undefined, goal: r.route.goal, notes: notesOf(r) };
    arrived = false; offSince = 0; angle = null; if (!r.again) told = null; hud.hidden = false; app.out.show('way', true); hud.classList.remove('arrived', 'waiting');
    // a new walk begins with the way ahead in view; with Follow me the phone's compass holds the view
    const ahead = pointAt(line, Math.min(8, line.length));
    if (!r.again && !app.follow?.active && !player.busy && line.length > 1) player.faceToward(ahead[0], ahead[1]);
    build(); update(performance.now(), true);
  });
  // while something else is on the screen: where the way leads, and the step back onto it
  app.on('way', ({ name, waiting }) => {
    if (nav) return;
    if (waiting) {
      hud.classList.remove('arrived'); hud.classList.add('waiting'); hud.hidden = false; app.out.show('way', true);
      stepEl.textContent = `Way to ${name}`; thenEl.textContent = ''; leftEl.textContent = '';
    } else if (hud.classList.contains('waiting')) { hud.classList.remove('waiting'); hud.hidden = true; app.out.show('way', !app.route.card.hidden); }
  });
  app.on('tile', () => { if (nav && !arrived) build(); }); // (at the end the ribbon is gone)
  app.on('ground', ({ seen }) => { if (nav && !arrived && (!seen || nav.rough)) { nav.wall = nav.goalOf = undefined; build(); } }); // a square of the town came in

  // A wall across the last stretch of an outdoor route (a path that meets a building where the model has no way
  // through): where along the line the walker must stop, the last open metre before it, or null for none. Looks once
  // the walker is within WALL_M of the end and the tiles on the way are in. A wall is a near-upright surface 1 m up that
  // a ray 0.6 m to each side also meets, so a post, a bench or a tree on the path is not one.
  const _o = new THREE.Vector3(), _d = new THREE.Vector3();
  function wallOn(line, s, y) {
    // every tile on the way must be in, or a missing wall reads as an open way: not yet, look again on the next update
    for (let k = s; k < line.length + 1; k += 10) { const [x, z] = pointAt(line, Math.min(k, line.length)); if (!world.isLoaded(x, z)) return undefined; }
    let [x0, z0] = pointAt(line, s), h0 = y;
    for (let k = s; k < line.length - 0.5; k += 1) {
      const [x1, z1] = pointAt(line, Math.min(k + 1, line.length));
      const g = world.groundAt(x1, z1, h0 + 1.2), dx = x1 - x0, dz = z1 - z0, len = Math.hypot(dx, dz) || 1;
      _d.set(dx / len, 0, dz / len);
      const blocked = [0, 0.6, -0.6].every(side => {
        _o.set(x0 - _d.z * side, h0 + 1, z0 + _d.x * side);
        const h = world.raycast(_o, _d, len + 0.5);
        return h && Math.abs(h.normal.y) < 0.4;
      });
      // a wall within arrival reach of the end is the building itself: arrival there is as usual
      if (blocked) return line.length - k > ARRIVE_M ? Math.max(s, k - 1) : null;
      x0 = x1; z0 = z1; if (g !== null) h0 = g;
    }
    return null;
  }

  const _dir = new THREE.Vector3();
  function update(now, force = false, dt = 0) {
    if (!nav) return;
    const from = player.guide ?? player.position, fy = player.position.y;
    const p = progress(nav.line, from.x, from.z, nav.seg, nav.s, 40, nav.indoor ? fy : null);
    nav.s = p.s; nav.seg = p.seg;
    trim();
    const left = Math.max(0, nav.line.length - nav.s);
    for (const e of nav.events) if (!e.done && e.kind === 'enter' && nav.s > e.s + 1) e.done = true;
    // at a stair or lift landing on its floor: take the walker to the landing on the next floor
    const ride = nav.events.find(e => !e.done && e.kind !== 'enter');
    if (ride && !player.busy) {
      const [lx, lz, ly] = nav.line.pts[ride.index], [tx, tz, ty] = nav.line.pts[ride.to];
      if (Math.hypot(from.x - lx, from.z - lz) < LANDING_M && Math.abs(fy - ly) < 2.5) {
        // the ride counts once the walker stands on the next floor; a cancelled or failed move leaves it to do
        const n = nav;
        player.teleport(tx, tz, ty).then(ok => {
          if (nav !== n) return;
          if (ok === false && !ride.told) { ride.told = true; app.toast('Nothing to stand on there'); } // once: the walker still stands at the landing
          if (!ok) return;
          ride.done = true; app.toast(`${ride.text}.`);
          nav.s = nav.line.at[ride.to]; nav.seg = ride.to;
          if (ride.kind === BY_LIFT && !app.follow?.active) { const [x, z] = pointAt(nav.line, Math.min(nav.s + 3, nav.line.length)); player.faceToward(x, z); } // out of the lift, with the way ahead
        });
        return;
      }
    }
    // arrival is the walker near the end itself (on its floor indoors), not a short route left from a point off to the side
    const room = nav.place.kind === 'room' && nav.indoor?.cut;
    if (nav.wall === undefined && !nav.indoor && nav.place.kind !== 'room' && left < WALL_M) nav.wall = wallOn(nav.line, nav.s, fy);
    if (Number.isFinite(nav.wall) && !arrived) {
      const [wx, wz] = pointAt(nav.line, nav.wall);
      if (Math.hypot(from.x - wx, from.z - wz) < ARRIVE_M) {
        arrived = true; hud.classList.add('arrived');
        stepEl.textContent = `You are at ${nav.place.name}`;
        leftEl.textContent = nav.goal?.mapped ? `Entrance ${roundDistance(nav.line.length - nav.wall)} ahead` : ''; // a guessed one is not told as a fact
        app.say(`${stepEl.textContent}.`); done();
        return;
      }
    }
    const end = nav.line.pts.at(-1);
    const near = Math.hypot(from.x - end[0], from.z - end[1]) < (room ? ARRIVE_ROOM_M : ARRIVE_M) && (!Number.isFinite(end[2]) || Math.abs(fy - end[2]) < 2.5);
    if (!arrived && near && !nav.events.some(e => !e.done && e.kind !== 'enter')) {
      arrived = true; hud.classList.add('arrived');
      if (room && nav.indoor.door) {
        stepEl.textContent = `You have arrived at ${nav.place.name}`;
        leftEl.textContent = `Floor ${nav.indoor.floor}`;
      } else if (room) {
        stepEl.textContent = `You are beside ${nav.place.name}`;
        leftEl.textContent = `Floor ${nav.indoor.floor}`;
      } else if (nav.place.kind === 'room' && !nav.indoor) {
        stepEl.textContent = `You are at ${nav.place.building}`;
        leftEl.textContent = `${nav.place.name} is inside`;
      } else if (nav.indoor) {
        stepEl.textContent = `You are at the entrance of ${nav.indoor.building}`;
        leftEl.textContent = `${nav.place.name} is on floor ${nav.indoor.floor}`;
      } else {
        // up to 10 m short of the end: turned to face the door when it is mapped, else the building, so the visitor sees
        // it; a guessed or missing entrance is not given a direction or distance (arrival, nav-math.js)
        const at = arrival(from.x, from.z, end[0], end[1], {
          building: [nav.place.x, nav.place.z], entrance: nav.goal?.node !== undefined, mapped: !!nav.goal?.mapped,
          turn: !app.follow?.active && !player.busy,
        });
        stepEl.textContent = `You have arrived at ${nav.place.name}`; leftEl.textContent = at.note;
        if (at.face) player.faceToward(at.face[0], at.face[1]);
      }
      app.say(`${stepEl.textContent}.`); // the green card shows it; a toast would repeat it over the view
      done();
      return;
    }
    if (arrived) return;
    // off the route: a short cut to a later part of it is progress; else, after a moment, a new route from here
    const gps = !!app.follow?.active, off = gps ? OFF.gps : OFF.model;
    if (p.off > off.m / 2 && !gps && !player.busy) {
      const on = rejoin(nav.line, from.x, from.z, nav.s, nav.indoor ? fy : null);
      // not past a floor change that is still to do
      if (on && (!ride || on.s < ride.s)) { nav.s = on.s; nav.seg = on.seg; offSince = 0; trim(); return; }
    }
    if (p.off > off.m + (gps ? app.follow?.accuracy ?? 0 : 0) && !player.busy && now > holdUntil) { // not while a ride to the next floor is still placing the walker
      offSince ||= now;
      if (now - offSince > off.s * 1000) { offSince = 0; app.route?.go(nav.place, { stepFree: nav.stepFree, again: true }).then(r => { if (!r) holdUntil = performance.now() + 5000; }); return; }
    } else offSince = 0;
    // the arrow points along this floor: no further than the next stair or lift landing
    const [tx, tz] = pointAt(nav.line, Math.min(nav.s + AHEAD_M, ride ? ride.s : Infinity));
    camera.getWorldDirection(_dir);
    const view = (Math.atan2(_dir.x, -_dir.z) * 180 / Math.PI + 360) % 360;
    const to = arrowAngle(from.x, from.z, tx, tz, view);
    angle = angle === null || calm ? to : easeAngle(angle, to, dt);
    arrow.style.transform = `rotate(${angle.toFixed(1)}deg)`;
    // the marker stands over where this floor's way ends: the next stairs or lift, else the place itself
    const goal = ride ? nav.line.pts[ride.index] : nav.line.pts.at(-1), metres = Math.hypot(from.x - goal[0], from.z - goal[1]);
    if (nav.goalY === undefined || nav.goalOf !== goal) { nav.goalOf = goal; nav.goalY = Number.isFinite(goal[2]) ? goal[2] : world.groundAt(goal[0], goal[1], null, { builtOnly: true }) ?? undefined; }
    marker.show(goal[0], nav.goalY ?? fy, goal[1], ride ? ride.text : nav.place.name, roundDistance(metres), metres);
    if (!force && now - lastUi < UI_MS) return;
    lastUi = now;
    const [next, then] = stepsAhead(nav.line, nav.turns, nav.s, nav.place.name, nav.events, ([x, z]) => landmark(app.places ?? [], x, z, nav.place));
    const step = next.angle || next.event || next.inM < 20 ? next.text : `Straight on to ${nav.place.name}`;
    const round = Math.abs(to) > BEHIND_DEG && !gps;
    put(stepEl, round ? 'Turn around' : next.inM < 8 ? step : `${roundDistance(next.inM)} · ${step}`);
    if (!sameStep(told, { text: step, s: next.s })) { app.say(`${step}, in ${roundDistance(next.inM)}${told ? '' : nav.notes}.`); told = { text: step, s: next.s }; } // each step once, not each metre; the notes with the first
    put(thenEl, then ? `Then ${then.text[0].toLowerCase()}${then.text.slice(1)}` : '');
    put(leftEl, `${roundDistance(left)} · ${walkMinutes(left)} min${nav.notes} · ${nav.place.name}`);
    bar.style.transform = `scaleX(${(nav.line.length ? nav.s / nav.line.length : 1).toFixed(3)})`;
  }
  /** Arrived: the ribbon and the marker go, and the card a little later, unless another route was asked for. */
  function done() {
    app.route.arrived(); marker.hide(); put(thenEl, ''); if (mesh) mesh.visible = false;
    const n = nav; doneTimer = setTimeout(() => { if (nav === n && arrived) app.route?.clear(); }, DONE_MS);
  }

  app.on('frame', ({ time, dt = 0 }) => {
    if (!nav || app.state.mode !== 'walk') return;
    update(time, false, Math.min(dt, 0.1));
    if (!calm) material.map.offset.y = (material.map.offset.y - Math.min(dt, 0.1) * FLOW) % 1;
  });

  return { get active() { return !!nav; }, /** The way still ahead, for the small map: [[x, z], ...], or null. */ get ahead() { return nav && !arrived ? [pointAt(nav.line, nav.s), ...nav.line.pts.filter((_, i) => nav.line.at[i] > nav.s)] : null; } };
}
