// node cams.mjs shots.json  -> { frame: camera } of every frame of the film and of the `extra` frames after a shot (key NAME:frame)
import { readFileSync } from 'node:fs'; import { cameraAt } from '../../../teaser/path.mjs';
const plan = JSON.parse(readFileSync(process.argv[2])), out = {}, mix = (a, b, k) => a.map((v, i) => v + (v - b[i]) * k);
for (const s of plan.shots) {
  const at = n => cameraAt({ ...s, duration: s.frames / plan.fps }, n / s.frames), N = s.frames;
  const cam = n => { if (n <= N) return at(n); const a = at(N), b = at(N - 1); return { pos: mix(a.pos, b.pos, n - N), look: mix(a.look, b.look, n - N), fov: a.fov }; }; // past its end it goes on at the speed it had
  out[s.name] = Array.from({ length: N + (s.extra ?? 0) + 1 }, (_, n) => cam(n));
}
console.log(JSON.stringify(out));
