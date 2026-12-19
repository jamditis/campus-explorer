// Navigation HUD for walking directions: a glowing ribbon on the ground ahead of the walker, a direction
// arrow, the next turn or step (go in, take the stairs or lift), the distance and time left, and an arrival
// message. Follows `route` events from viewer/route.js. A route to a room runs on indoors: its points carry
// the floor's height, and at a stair or lift landing the walker is taken to the landing on the next floor
// (the plans model stair and lift cores as closed blocks). Cheap on the lite profile: one mesh with one small
// texture, DOM updated 5 times a second.
import * as THREE from 'three';
import { polyline, progress, pointAt, turns, nextStep, roundDistance, arrowAngle, isHop, arrival } from './nav-math.js';
import { walkMinutes } from './route-math.js';
import { canvasTexture } from './canvas-texture.js';
import { groundAhead } from './ground-math.js';

const WIDTH = 1.4;      // ribbon width, metres
const LIFT = 0.1;       // above the ground
const DRAPE_M = 2;      // a ribbon point at least this often, so it follows the ground
const CHEVRON_M = 2.5;  // one chevron every this many metres
const AHEAD_M = 12;     // the arrow points at the route this far ahead
const ARRIVE_M = 10;    // this close to the entrance is arrival
const WALL_M = 40;      // this close to the end, look for a wall across the rest of an outdoor route
const ARRIVE_ROOM_M = 3; // this close to a room's point, on its floor, is arrival
const LANDING_M = 2.5;  // this close to a stair or lift landing, on its floor, rides it
const OFF_M = 25;       // farther than this from the route (and the GPS accuracy) for OFF_S seconds: route again
const OFF_S = 3;
const UI_MS = 200;

function chevronTexture() {
  const t = canvasTexture(64, g => {
    // soft glow across the ribbon (u), bright chevron pointing along it (v up)
    const glow = g.createLinearGradient(0, 0, 64, 0);
    glow.addColorStop(0, 'rgba(70,160,255,0)'); glow.addColorStop(0.25, 'rgba(70,160,255,0.55)');
    glow.addColorStop(0.75, 'rgba(70,160,255,0.55)'); glow.addColorStop(1, 'rgba(70,160,255,0)');
    g.fillStyle = glow; g.fillRect(0, 0, 64, 64);
    g.strokeStyle = 'rgba(235,248,255,0.95)'; g.lineWidth = 9; g.lineCap = 'round'; g.lineJoin = 'round';
    g.beginPath(); g.moveTo(16, 46); g.lineTo(32, 22); g.lineTo(48, 46); g.stroke();
  });
  t.wrapS = THREE.ClampToEdgeWrapping; t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

export function createNav(app) {
  const { scene, world, player, camera } = app;
  const box = document.querySelector('.follow') ?? document.getElementById('overlay');
  const hud = document.createElement('div'); hud.className = 'nav'; hud.hidden = true; hud.setAttribute('role', 'status');
  hud.innerHTML = `<svg class="nav-arrow" viewBox="0 0 48 48" aria-hidden="true"><path d="M24 4 L40 40 L24 31 L8 40 Z"/></svg>
    <div class="nav-text"><span class="nav-step"></span><span class="nav-left"></span></div><button type="button" class="nav-more" aria-label="Route details" aria-expanded="false">⋯</button>`;
  box.append(hud);
  const arrow = hud.querySelector('.nav-arrow'), stepEl = hud.querySelector('.nav-step'), leftEl = hud.querySelector('.nav-left');
  // on a phone the banner is the route: the route card (destination, notes, Clear route) opens from a tap on it, or
  // from its details button (keyboard)
  const more = hud.querySelector('.nav-more');
  function showCard(on) { box.classList.toggle('route-open-card', on); more.setAttribute('aria-expanded', String(on)); }
  hud.onclick = () => showCard(!box.classList.contains('route-open-card'));

  const material = new THREE.MeshBasicMaterial({
    map: chevronTexture(), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, side: THREE.DoubleSide, fog: false, toneMapped: false,
  });
  let mesh = null, nav = null, lastUi = 0, offSince = 0, arrived = false;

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
      if (g !== null) y = g; else if (Number.isFinite(fy)) y = fy;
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
    const { geo, along, first } = ribbon(nav.line.pts);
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
    showCard(false);
    if (!r) { nav = null; hud.hidden = true; build(); return; }
    const line = polyline(r.route.points), indoor = r.route.indoor ?? null;
    const events = (indoor?.events ?? []).map(e => ({ ...e, s: line.at[e.index], done: false }));
    nav = { line, turns: turns(line), place: r.place, stepFree: r.stepFree, s: 0, seg: 0, along: null, indoor, events, wall: undefined, goal: r.route.goal };
    arrived = false; offSince = 0; hud.hidden = false; hud.classList.remove('arrived');
    build(); update(performance.now(), true);
  });
  app.on('tile', () => { if (nav) build(); });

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
  function update(now, force = false) {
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
          if (!ok || nav !== n) return;
          ride.done = true; app.toast(`${ride.text}.`);
          nav.s = nav.line.at[ride.to]; nav.seg = ride.to;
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
        leftEl.textContent = `The entrance is just past this wall, about ${roundDistance(nav.line.length - nav.wall)} ahead`;
        app.say(`${stepEl.textContent}.`);
        return;
      }
    }
    const end = nav.line.pts.at(-1);
    const near = Math.hypot(from.x - end[0], from.z - end[1]) < (room ? ARRIVE_ROOM_M : ARRIVE_M) && (!Number.isFinite(end[2]) || Math.abs(fy - end[2]) < 2.5);
    if (!arrived && near && !nav.events.some(e => !e.done && e.kind !== 'enter')) {
      arrived = true; hud.classList.add('arrived');
      if (room && nav.indoor.door) {
        stepEl.textContent = `You have arrived at ${nav.place.name}`;
        leftEl.textContent = `Floor ${nav.indoor.floor} · room position read off a plan, may be a little off`;
      } else if (room) {
        stepEl.textContent = `You are beside ${nav.place.name}`;
        leftEl.textContent = `Floor ${nav.indoor.floor} · the plan shows no door into this room, and plans may be a little off`;
      } else if (nav.place.kind === 'room' && !nav.indoor) {
        stepEl.textContent = `You are at ${nav.place.building}`;
        leftEl.textContent = `${nav.place.name} is inside; there is no indoor map for this building`;
      } else if (nav.indoor) {
        stepEl.textContent = `You are at the entrance of ${nav.indoor.building}`;
        leftEl.textContent = `${nav.place.name} is on floor ${nav.indoor.floor}; the model has no door cut here yet`;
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
      return;
    }
    if (arrived) return;
    // off the route for a while: route again from here
    const slack = OFF_M + (app.follow?.accuracy ?? 0);
    if (p.off > slack && !player.busy) { // not while a ride to the next floor is still placing the walker
      offSince ||= now;
      if (now - offSince > OFF_S * 1000) { offSince = 0; app.route?.go(nav.place, { stepFree: nav.stepFree }); return; }
    } else offSince = 0;
    if (!force && now - lastUi < UI_MS) return;
    lastUi = now;
    const next = nextStep(nav.line, nav.turns, nav.s, nav.place.name, nav.events);
    // the arrow points along this floor: no further than the next stair or lift landing
    const [tx, tz] = pointAt(nav.line, Math.min(nav.s + AHEAD_M, ride ? ride.s : Infinity));
    camera.getWorldDirection(_dir);
    const view = (Math.atan2(_dir.x, -_dir.z) * 180 / Math.PI + 360) % 360;
    arrow.style.transform = `rotate(${arrowAngle(from.x, from.z, tx, tz, view).toFixed(0)}deg)`;
    stepEl.textContent = next.inM < 8 ? next.text : `${next.text} in ${roundDistance(next.inM)}`;
    leftEl.textContent = `${roundDistance(left)} · ${walkMinutes(left)} min · ${nav.place.name}`;
  }

  app.on('frame', ({ time }) => { if (nav && app.state.mode === 'walk') update(time); });

  return { get active() { return !!nav; } };
}
