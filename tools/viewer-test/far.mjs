// A browser on another machine of the fleet, for a script that runs here: lib.mjs `launch` asks for one before it starts a browser on this machine.
// The script, its pictures and its local servers stay here. `remote.sh --free` says which desktop has a free place. There `shots.mjs --lend` takes the place
// and starts Playwright's own server on that machine's loopback, which opens a Windows Chrome on the graphics card when this end connects. One ssh session carries the tool there and the
// line to the browser back; the browser reaches this machine's loopback through the same line (exposeNetwork). When the script here ends, however it ends, the
// session's input closes, the browser there stops and its place is free. SHOTS_LEND=HOST names the desktop and waits there for a place.
import { execFile, execFileSync, spawn } from 'node:child_process';
import { createServer } from 'node:net';
import { join } from 'node:path';
import { createInterface } from 'node:readline';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';

const HERE = fileURLToPath(new URL('.', import.meta.url)), quote = s => `'${String(s).replaceAll("'", "'\\''")}'`;
/** Whether `launch` may look elsewhere: on Linux outside CI, WSL and the unit tests, when nobody named what to draw on (CAMPUS_GPU) or said CAMPUS_HERE=1, and no run of the tool holds the place that the browser belongs to. */
export const mayGo = ({ gpu, env = process.env, linux = process.platform === 'linux', windows = false, held = false }) =>
  linux && !windows && !env.CI && !env.NODE_TEST_CONTEXT && !env.CAMPUS_GPU && !env.CAMPUS_HERE && (!held || Boolean(env.SHOTS_RELEASE)) && (gpu === undefined || gpu?.angle === 'vulkan');

const freePort = () => new Promise((done, no) => { const s = createServer(); s.once('error', no); s.listen(0, '127.0.0.1', () => { const { port } = s.address(); s.close(() => done(port)); }); });
/** What runs there, as remote.sh does it: the tool comes in with it, and the run ends when its standard input closes. */
function script({ port, version, who, minutes }) {
  const tool = execFileSync('bash', ['-c', `tar -cz -C ${quote(HERE)} lib.mjs shots.mjs shots-run.mjs slot.mjs | base64`], { encoding: 'utf8' });
  return `{ set -u; dir=$(mktemp -d /tmp/campus-lend-XXXXXX); trap 'rm -r -- "$dir"' EXIT; exec 4<&0; mkdir -p "$dir/tools/viewer-test"; base64 -d <<"PACK" | tar -xz -C "$dir/tools/viewer-test"
${tool}PACK
SHOTS_WORKER=${quote(who)} SHOTS_PLAYWRIGHT=${quote(version)} PATH=/root/.local/lib/jawn-ops/current:$PATH jawn-ops heavy run --end --worker ${quote(who)} -- node "$dir/tools/viewer-test/shots.mjs" --lend ${port} --gpu --timeout ${minutes} < /dev/null & run=$!
{ cat > /dev/null; kill -TERM $run; } <&4 2> /dev/null & line=$!
wait $run; code=$?; kill $line 2> /dev/null; exit $code; }
`;
}

/** A browser of `chromium` (Playwright `version`) on a desktop with a free place, or null when none has one or it does not come: the caller then starts one here. */
export async function farBrowser({ chromium, version, who, minutes = Number(process.env.SHOTS_LEND_MINUTES) || 60, say = text => console.error(text) }) {
  const { stdout } = process.env.SHOTS_LEND ? { stdout: process.env.SHOTS_LEND } : await promisify(execFile)('bash', [join(HERE, 'remote.sh'), '--free'], { timeout: 30000 }).catch(() => ({ stdout: '' }));
  const host = stdout.trim(); if (!host || host === 'here' || host === 'halo') return null;
  const [near, port] = [await freePort(), 20000 + Math.floor(Math.random() * 20000)];
  const ssh = spawn('ssh', ['-o', 'BatchMode=yes', '-o', 'ExitOnForwardFailure=yes', '-o', 'ServerAliveInterval=15', '-L', `127.0.0.1:${near}:127.0.0.1:${port}`, host, 'wsl.exe -u root -- bash -s'], { stdio: ['pipe', 'pipe', 'pipe'], detached: true });
  const gone = new Promise(done => { ssh.once('error', done); ssh.once('close', done); });
  ssh.stdin.on('error', () => { /* it ended first */ }); ssh.stdin.write(script({ port, version, who, minutes }));
  const last = []; createInterface({ input: ssh.stderr }).on('line', l => { if (!/^\*\*|post-quantum/.test(l)) { last.push(l); last.splice(0, last.length - 5); } });
  let timer, taken; const end = () => { clearTimeout(timer); clearTimeout(taken); ssh.stdin.end(); };
  try {
    const at = await Promise.race([
      // "waiting" there and nothing after it: another run took the place in between
      new Promise((done, no) => createInterface({ input: ssh.stdout }).on('line', l => {
        l = l.trim(); clearTimeout(taken); const m = /^LEND (.*)$/.exec(l);
        if (m) done(JSON.parse(m[1])); else if (/^waiting for one of/.test(l)) taken = setTimeout(() => no(new Error('its places are taken')), process.env.SHOTS_LEND ? 85000 : 8000); else last.push(l);
      })),
      gone.then(code => { throw new Error(`the run there ended (${code}): ${last.slice(-2).join(' ')}`); }),
      new Promise((_, no) => { timer = setTimeout(() => no(new Error('no browser in 90 s')), 90000); })]);
    clearTimeout(timer);
    const browser = await chromium.connect(`ws://127.0.0.1:${near}${at.path}?browser=chromium`, { exposeNetwork: '<loopback>', timeout: 60000, headers: { 'x-playwright-launch-options': JSON.stringify(at.options) } });
    say(`the browser is on ${host}`); browser.on('disconnected', end);
    for (const o of [ssh, ssh.stdin, ssh.stdout, ssh.stderr]) o.unref?.(); // the script here ends when its own work is done
    return browser;
  } catch (e) { end(); say(`no browser on ${host}: ${e.message}`); return null; }
}
