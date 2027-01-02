// node bridge.mjs NAME HOST: keeps one visitor's phone open and listens on run/NAME.sock for the visitor's commands. Ends after `end`, or when the phone goes.
import { execFileSync, spawn } from 'node:child_process'; import { createServer } from 'node:net'; import { createInterface } from 'node:readline';
import { appendFileSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
const [name, host, view = 'phone', over = ''] = process.argv.slice(2), here = new URL('.', import.meta.url).pathname, tool = `${here}../viewer-test`, sock = `${here}run/${name}.sock`, pics = `${here}pictures/${name}`, log = `${here}run/${name}.jsonl`, MOST = Number(process.env.VISIT_MOST ?? 32);
mkdirSync(pics, { recursive: true }); if (existsSync(sock)) rmSync(sock);
let child;
if (host === 'halo') child = spawn('node', [`${here}halo/driver.mjs`], { stdio: ['pipe', 'pipe', 'inherit'], env: { ...process.env, SHOTS_WORKER: 'hlo-menu', VISIT_DESK: view === 'desk' ? '1' : '', VISIT_OVER: over, VISIT_FILM: process.env.VISIT_FILM ?? '' } });
else {
  child = spawn('ssh', ['-o', 'BatchMode=yes', '-o', 'ServerAliveInterval=15', host, 'wsl.exe -u root -- bash -s'], { stdio: ['pipe', 'pipe', 'inherit'] });
  const files = ['there.mjs', 'driver.mjs'].map(f => [f, `${here}${f}`]).concat(['lib.mjs', 'slot.mjs'].map(f => [f, `${tool}/${f}`]));
  child.stdin.write(`{ dir=$(mktemp -d /tmp/campus-visit-XXXXXX); trap 'rm -r -- "$dir"' EXIT; exec 4<&0\n${files.map(([f, at]) => `base64 -d > "$dir/${f}" <<'PACK'\n${readFileSync(at).toString('base64').replace(/.{76}/g, '$&\n')}\nPACK\n`).join('')}SHOTS_WORKER=hlo-menu PATH=/root/.local/lib/jawn-ops/current:$PATH jawn-ops heavy run --end --worker hlo-menu -- node "$dir/there.mjs" <&4; exit; }\n`);
}
let waits = null, n = existsSync(log) ? readFileSync(log, 'utf8').split('\n').length - 1 : 0, ended = false; const start = Date.now();
const note = m => appendFileSync(log, `${JSON.stringify(m)}\n`);
createInterface({ input: child.stdout }).on('line', l => { let m; try { m = JSON.parse(l); } catch { console.log('there:', l.slice(0, 300)); return; } if (m.ready) { console.log(`${name} on ${host}: ${m.ready}, ready after ${Math.round((Date.now() - start) / 1000)} s`); serve(); } else waits?.(m); });
child.on('close', c => { console.log(`${name}: phone gone (${c})`); waits?.({ problem: 'the phone is gone' }); setTimeout(() => process.exit(c ?? 0), 300); });
const ask = (cmd, args) => new Promise(d => { waits = d; child.stdin.write(`${JSON.stringify({ n, cmd, args })}\n`); });
function strip(frames, pic) { // sheets of six pictures with their time
  const dir = pic.replace('.jpg', '-film'), out = []; mkdirSync(dir, { recursive: true }); frames.forEach((f, i) => writeFileSync(`${dir}/${String(i).padStart(2, '0')}.jpg`, Buffer.from(f.data, 'base64')));
  const wide = view === 'desk';
  for (let i = 0; i < frames.length; i += 6) { const part = frames.slice(i, i + 6), to = pic.replace('.jpg', `-film-${i / 6 + 1}.jpg`), cols = wide ? 2 : 3;
    execFileSync('ffmpeg', ['-loglevel', 'error', '-y', ...part.flatMap((_, k) => ['-i', `${dir}/${String(i + k).padStart(2, '0')}.jpg`]), '-filter_complex', `${part.map((f, k) => `[${k}]scale=${wide ? '760:475' : '390:844'},drawtext=text='${(f.t / 1000).toFixed(1)} s':x=w-tw-8:y=h-th-8:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.7:boxborderw=5,pad=iw+6:ih+6[v${k}]`).join(';')};${part.length > 1 ? `${part.map((_, k) => `[v${k}]`).join('')}xstack=inputs=${part.length}:fill=black:layout=${part.map((_, k) => `${k % cols ? Array(k % cols).fill('w0').join('+') : 0}_${k >= cols ? Array(Math.floor(k / cols)).fill('h0').join('+') : 0}`).join('|')}[o]` : '[v0]copy[o]'}`, '-map', '[o]', to]); out.push(to); }
  return out;
}
function serve() {
  createServer(s => { let text = ''; s.on('data', async d => { text += d; if (!text.includes('\n')) return; const [cmd, ...a] = text.trim().split(/\s+/); text = '';
    const args = a.map(v => (/^-?[\d.]+$/.test(v) ? Number(v) : v));
    if (cmd === 'end') { child.stdin.write(`${JSON.stringify({ cmd: 'end' })}\n`); child.stdin.end(); return s.end('The visit is over.\n'); }
    if (!['open', 'look', 'tap', 'drag', 'hold', 'pinch', 'type', 'key', 'quality', 'walk', 'enter', 'back', 'wait'].includes(cmd)) return s.end('There is no such gesture.\n');
    if (ended || n >= MOST) { ended = true; return s.end('Your time is up. Put the phone down and write what you were asked for.\n'); }
    n++; const m = await ask(cmd, args), pic = `${pics}/${String(n).padStart(2, '0')}.jpg`; if (m.shot) writeFileSync(pic, Buffer.from(m.shot, 'base64')); const mid = m.middle && pic.replace('.jpg', '-halfway.jpg'); if (mid) writeFileSync(mid, Buffer.from(m.middle, 'base64')); const strips = m.frames?.length ? strip(m.frames, pic) : []; delete m.shot; delete m.middle; if (m.frames) m.frames = m.frames.map(f => f.t); note({ s: Math.round((Date.now() - start) / 1000), cmd, args, ...m });
    s.end(`${m.problem ? `The phone says: ${m.problem}\n` : ''}${mid ? `Halfway through the wait: ${mid}\n` : ''}${strips.length ? `What the screen showed since the last picture, left to right, row by row (in each corner: seconds after your last press):\n${strips.join('\n')}\n` : ''}What you see now: ${pic}\n${m.state?.url ? `Link of this place: https://redhawk.world/${m.state.url}\n` : ''}${m.state?.quality ? `Quality: ${m.state.quality}\n` : ''}${MOST - n} steps left.\n`);
  }); s.on('error', () => {}); }).listen(sock, () => console.log(`${name} listens`));
}
