// Eased camera moves in orbit mode, and the landing step that can follow one. A move ends early, at any step,
// when the user touches the view, a newer move starts, `cancel` is called or the mode changes (app.setMode cancels).
import * as THREE from 'three';
import { landPose } from './pose-math.js';

const ease = t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

export function createCamera(app) {
  const { camera, controls, canvas } = app;
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let move = null, seq = 0; // seq names the current move, through its landing: every stop bumps it
  const p0 = new THREE.Vector3(), t0 = new THREE.Vector3(), p = new THREE.Vector3(), t = new THREE.Vector3();

  function finish(done) {
    if (!move) return;
    const m = move; move = null; m.resolve(done);
  }
  function stop() { seq++; finish(false); }
  // input on the view stops the move and its landing through the view owner (app.js app.view.input: cancel)

  /**
   * Glide to a pose. `pose` = { position: Vector3, target: Vector3 }. Options: `duration` seconds,
   * `lift` extra height at the middle of the move as a fraction of the distance travelled, `land` (moves to a
   * place): after arrival, wait for the tiles there, then put the target on the real ground and keep the camera
   * above the ground or roof under it (pose-math.js landPose).
   * Resolves true when it arrives (and has landed) and false when it was stopped at any step.
   */
  function flyTo(pose, { duration = 1.6, lift = 0.12, land = false } = {}) {
    stop();
    if (app.state.mode !== 'orbit') app.setMode('orbit');
    const my = ++seq; // after setMode, which cancels
    let eased;
    if (calm || duration <= 0) {
      camera.position.copy(pose.position); controls.target.copy(pose.target); controls.update(); app.invalidate();
      eased = Promise.resolve(true);
    } else {
      p0.copy(camera.position); t0.copy(controls.target);
      eased = new Promise(resolve => {
        move = { pose: { position: pose.position.clone(), target: pose.target.clone() }, t: 0, duration, arc: p0.distanceTo(pose.position) * lift, resolve };
      });
    }
    return land ? eased.then(done => done && landing(my)) : eased;
  }

  // the lookup before the move may have hit nothing (tiles still streaming) or only the far-field skirt
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  async function landing(my) {
    const t = controls.target, c = camera.position, w = app.world;
    // in a town a square can be out (town-squares.js): one that does not come back ends the move where it is
    const here = await Promise.all([w.bringRound?.(t.x, t.z), w.bringRound?.(c.x, c.z, 0, true)]); if (my !== seq || here.includes(null)) return false; if (here.includes(false)) return true;
    while (!w.isLoaded(t.x, t.z) || !w.isLoaded(c.x, c.z)) {
      w.prioritize(t.x, t.z); w.prioritize(c.x, c.z);
      await sleep(250); if (my !== seq) return false;
    }
    await w.warm(t.x, t.z, 2); await w.warm(c.x, c.z, 2);
    if (my !== seq) return false;
    const next = landPose({ position: c, target: t }, w.groundAt(t.x, t.z), w.groundAt(c.x, c.z));
    if (next) { c.set(next.position.x, next.position.y, next.position.z); t.set(next.target.x, next.target.y, next.target.z); controls.update(); app.invalidate(); }
    return true;
  }

  // timed by the clock, not by the frame time (capped at 0.1 s a frame): on a slow phone or in software rendering a
  // move takes its duration in fewer, coarser steps instead of minutes (a Walk tap's walk-in glide, the welcome settle)
  app.on('frame', ({ time }) => {
    if (!move) return;
    move.start ??= time;
    move.t = Math.min(1, (time - move.start) / 1000 / move.duration);
    const k = ease(move.t);
    p.lerpVectors(p0, move.pose.position, k); p.y += Math.sin(Math.PI * k) * move.arc;
    t.lerpVectors(t0, move.pose.target, k);
    camera.position.copy(p); controls.target.copy(t); camera.lookAt(t);
    if (move.t >= 1) { controls.update(); finish(true); }
  });

  return { flyTo, cancel: stop, get busy() { return !!move; } };
}
