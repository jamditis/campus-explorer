// Bloomfield, with Montclair State University's Bloomfield campus: a town of its own in the campus's scene (away.js), in the
// campus's frame, 7 km south of it. It comes in squares of the map (viewer/bloomfield.json, tools/town/bloomfield): under the
// cover those round the place where the visitor begins and the far country, then the others, the nearest first.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { beginWith, campusReady, inLines, levelOf, plainGround, viewCentre } from './bloomfield-math.js';
import { compileReady } from './compile.js';
import { rideFilm } from './ride-film.js';
import { planTown } from './town-trains.js';
import { parseTracks } from './trains-math.js';

const BASE = './models/bloomfield/', LINES = 4; // files on their way at the same time

/** `away`: another place in the campus's scene (away.js). */
export function createBloomfield(app, { away }) {
  const film = rideFilm(app); // the black cover
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  let meta = null, line = null, trip = 0, busy = false, back = null; // trip: a new number ends what still loads; back: the view that the visitor came from

  async function fetchRoot({ file, sha256 }) {
    const got = await fetch(`${BASE}${file}?v=${sha256.slice(0, 12)}`);
    if (!got.ok) throw new Error(`${file}: ${got.status}`);
    const { scene } = await loader.parseAsync(await got.arrayBuffer(), BASE);
    scene.name = file.replace('.glb', ''); return scene;
  }

  const plain = new Map(); // square's file: the plain ground in its place, in the lawn of the far country
  function lay(square, lawn) {
    const { position, index } = plainGround(meta.ground, square), g = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
    g.setIndex(index); g.computeVertexNormals();
    const mesh = new THREE.Mesh(g, lawn); mesh.name = 'plain ground'; plain.set(square.file, mesh); app.scene.add(mesh);
  }
  function lift(file) { const mesh = plain.get(file); if (mesh) { mesh.removeFromParent(); mesh.geometry.dispose(); plain.delete(file); } }

  app.on('trains:there', () => { if (app.away === 'bloomfield') app.trains.visit(line); }); // they came after the visitor

  /** From the campus to the town; `arrive`: by train, onto the platform; `from`: the view to come back to, if not the one now; `view`: a link's (permalink.js), to begin at. */
  async function go({ arrive = false, from = null, view = null } = {}) {
    if (busy || app.away) return;
    busy = true; const my = ++trip;
    const { mode } = app.state, eye = app.camera.position.clone(), look = app.camera.quaternion.clone(), aim = app.controls.target.clone(), at = app.player.position.clone();
    back = from ?? { mode, eye, look, aim, at };
    app.follow?.stop?.(); app.route?.clear?.(); document.exitPointerLock?.();
    const roots = [];
    await film.cover('Bloomfield');
    try {
      await campusReady(app); // the start card's button can come before the campus is in
      if (!line) {
        const [town, service] = await Promise.all(['bloomfield', 'bloomfield-trains'].map(async f => (await fetch(`./viewer/${f}.json`)).json()));
        const { routes } = parseTracks(town); // its trains (trains.js visit)
        meta = town; line = { routes, service, plan: (timetable, news) => planTown(timetable, { routes }, news) };
      }
      const spawn = arrive ? meta.platform : meta.spawn, { first, rest } = beginWith(meta.squares, viewCentre(view) ?? spawn);
      await away.props.load(); // before the squares, which say where each stands
      await inLines([meta.far, ...first], LINES, async f => { const root = await fetchRoot(f); away.dress(root); roots.push(root); });
      await away.enter({ id: 'bloomfield', ...meta, spawn, level: (x, z) => levelOf(meta.ground, x, z), placed: () => app.trains?.visit(line), stand: view?.position && view.target ? () => app.goToView(view) : null }, roots);
      let lawn; roots[0].parent.traverse(o => { if (o.material?.name === 'far_green') lawn = o.material; });
      for (const square of rest) lay(square, lawn);
      for (const root of roots) await compileReady(app.renderer, root, app.camera, app.scene, { into: app.look.drawTarget });
      await away.props.ready();
      app.say('Bloomfield.');
      follow(rest, my);
    } catch (e) {
      console.warn(e); app.toast('Bloomfield did not load. Try again.');
      if (app.away) home(); else roots.forEach(away.drop);
      await restore();
    } finally { busy = false; await film.end(); }
  }
  /** The other squares; one that does not come is tried once more at the end. */
  async function follow(rest, my) {
    const failed = [];
    const bring = async f => {
      if (my !== trip) return;
      try { const root = await fetchRoot(f); if (my !== trip) return; away.dress(root); away.add(root); lift(f.file); } catch (e) { console.warn(e); failed.push(f); }
    };
    await inLines(rest, LINES, bring); await inLines(failed.splice(0), LINES, bring);
  }
  function home(stop = { ...back.at, face: { x: back.at.x, z: back.at.z - 1 } }) { [...plain.keys()].forEach(lift); app.trains?.visit(null); away.leave(stop); }
  /** Back to the campus: to the view that the visitor came from, by train to `stop` (ride-math.js STOPS), or to a link's `view`. */
  async function leave(stop, view = null) {
    if (busy || app.away !== 'bloomfield') return;
    busy = true; trip++; document.exitPointerLock?.();
    await film.cover(stop?.name ?? 'Montclair');
    try { home(stop); await (stop ? away.land(stop) : view?.position && view.target ? app.goToView(view) : restore()); } finally { busy = false; await film.end(); }
  }
  async function restore() {
    const { mode, eye, look, aim, at } = back;
    app.camera.position.copy(eye); app.camera.quaternion.copy(look); app.camera.updateMatrixWorld(); // the walker and the flyer look where the camera does
    await app.setMode(mode, mode === 'walk' ? { at: { x: at.x, y: at.y, z: at.z } } : undefined);
    if (mode === 'orbit') { app.camera.position.copy(eye); app.controls.target.copy(aim); app.controls.update(); }
    app.invalidate();
  }
  return { go, leave, get busy() { return busy; } };
}
