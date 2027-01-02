// The command that runs shots.mjs on another machine (tools/viewer-test/remote.sh), with an `ssh` and a `node` that stand in for the other machine
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const TOOL = fileURLToPath(new URL('../tools/viewer-test/remote.sh', import.meta.url));
/** A folder with the stand-ins: `ssh` notes its arguments and runs what comes in here, `node` notes its own and then does `work`. */
async function machine(t, work) {
  const dir = mkdtempSync(join(tmpdir(), 'remote-')), bin = join(dir, 'bin'), server = createServer((_, res) => res.end('ok'));
  await new Promise(f => server.listen(0, '127.0.0.1', f));
  t.after(() => { server.close(); rmSync(dir, { recursive: true, force: true }); });
  mkdirSync(bin);
  const put = (name, text) => { writeFileSync(join(bin, name), `#!/usr/bin/env bash\n${text}\n`); chmodSync(join(bin, name), 0o755); };
  put('ssh', `case "$*" in *' places') for h in legion2025 halo a4000; do case "$*" in *" $h "*) cat "${dir}/says-$h";; esac; done; exit;; esac; echo "$*" > "${dir}/ssh"; bash -s || exit 1`); // PowerShell, the ssh shell of a4000, gives 1 for every code that is not 0
  put('node', `echo "$*" > "${dir}/node"; cat "$2" > "${dir}/poses"; echo "$1" > "${dir}/at"; ${work}`);
  put('jawn-ops', `[ "$1 $2 $3 $4 $6" = 'heavy run --end --worker --' ] && shift 6 && exec "$@"`);
  writeFileSync(join(dir, 'poses.json'), '[{"name":"a"}]');
  const url = `http://127.0.0.1:${server.address().port}/`, read = name => readFileSync(join(dir, name), 'utf8').trim();
  const start = (...args) => spawn('bash', [TOOL, '--on', 'there', join(dir, 'poses.json'), join(dir, 'out'), url, ...args], { env: { ...process.env, PLAYWRIGHT_PATH: 'none', PATH: `${bin}:${process.env.PATH}` }, stdio: 'ignore' });
  return { dir, url, read, start };
}
const end = child => new Promise(f => child.on('close', (code, signal) => f(code ?? signal)));

test('remote.sh: the local sites get ports there, and the output folder and the exit code come back', async t => {
  const m = await machine(t, 'mkdir "$3"; echo picture > "$3/a.png"; exit 7');
  assert.equal(await end(m.start(m.url, '--size', '390x844@3')), 7);
  const port = new URL(m.url).port, [, a, b] = m.read('ssh').match(new RegExp(`-R 127\\.0\\.0\\.1:(\\d+):127\\.0\\.0\\.1:${port} -R 127\\.0\\.0\\.1:(\\d+):127\\.0\\.0\\.1:${port} `));
  assert.notEqual(a, b);
  assert.match(m.read('ssh'), / there wsl\.exe /, 'the machine that was named');
  assert.ok(m.read('node').endsWith(`--gpu --url http://127.0.0.1:${a}/ --before-url http://127.0.0.1:${b}/ --size 390x844@3 --stall 3`));
  assert.equal(m.read('poses'), '[{"name":"a"}]');
  assert.equal(m.read('out/a.png'), 'picture');
  assert.ok(!existsSync(m.read('at')), 'nothing stays there');
});

test('remote.sh: a run there ends when the script here is stopped', async t => {
  const m = await machine(t, `trap 'echo stopped > "$(dirname "$0")/../end"; exit 1' TERM; echo > "$(dirname "$0")/../began"; while :; do sleep 0.05; done`);
  const run = m.start(), ended = end(run), comes = async name => { while (!existsSync(join(m.dir, name))) await new Promise(f => setTimeout(f, 20)); };
  await comes('began'); run.kill('SIGTERM'); await ended; await comes('end');
});

test('remote.sh: without a name the run goes where a place is free, from halo and from a machine without a card: Legion, a4000, halo; a run that measures time asks a4000 first; a name is heeded', async t => {
  const timed = '[{"name":"a"},{"name":"b","frametime":true}]', plain = '[{"name":"a"}]', none = ''; // what Legion and a4000 say: free places and runs that wait, nothing for a machine in use
  for (const [poses, card, named, legion, a4000, here, host, self = 'halo'] of [
    [plain, 'yes', '', '2 0 3', '3 0 0', '9 0', 'legion2025'], [plain, 'yes', '', '0 0 5', '3 0 0', '9 0', 'a4000'], [plain, 'yes', '', '0 0 5', '0 0 3', '9 0', null], [plain, 'yes', '', none, '3 0 0', '0 4', 'a4000'], [plain, 'yes', '', '0 2 5', '0 1 3', '0 4', 'a4000'], [plain, 'yes', '', '0 2 5', '0 1 3', '0 3', null], [plain, 'yes', '', '0 2 1', '0 1 1', '0 4', 'a4000'],
    [plain, 'yes', '', none, none, '0 4', null], [timed, 'yes', '', '5 0 0', '3 0 0', '9 0', 'a4000'], [timed, 'yes', '', '5 0 0', '2 0 1', '9 0', 'legion2025'], [timed, 'yes', '', '5 0 0', none, '9 0', 'legion2025'],
    [timed, 'yes', '', none, none, '0 3', null], [plain, 'yes', 'legion2025', none, none, '9 0', 'legion2025'], [plain, 'yes', 'here', '5 0 0', '3 0 0', '0 4', null],
    [plain, 'yes', '', '0 0 5', '0 0 3', '9 0 3', 'halo', 'small'], [plain, 'yes', '', none, none, none, null, 'small'], [plain, '', '', none, none, none, 'a4000', 'small'], [timed, 'yes', '', none, none, '9 0 3', 'halo', 'small']]) {
    const m = await machine(t, 'mkdir -p "$3"'), line = join(m.dir, 'shots', 'line'), [free, wait] = here.split(' ').map(Number); writeFileSync(join(m.dir, 'poses.json'), poses);
    mkdirSync(line, { recursive: true }); writeFileSync(join(m.dir, 'shots/places'), String(free)); // this machine is asked for real: a line with `wait` runs in it
    const ids = Array.from({ length: wait }, (_, i) => join(line, `00000${i}.turns.wait.x`)), locks = ids.map(f => spawn('flock', [f, 'sh', '-c', 'echo; exec cat'], { stdio: ['pipe', 'pipe', 'ignore'] })); await Promise.all(locks.map(l => new Promise(f => l.stdout.once('data', f))));
    writeFileSync(join(m.dir, 'says-legion2025'), legion && `${legion}\n`); writeFileSync(join(m.dir, 'says-a4000'), a4000 && `${a4000}\n`); writeFileSync(join(m.dir, 'says-halo'), self === 'small' && here ? `${here}\n` : '');
    const run = spawn('bash', [TOOL, join(m.dir, 'poses.json'), join(m.dir, 'out'), m.url], { env: { ...process.env, PLAYWRIGHT_PATH: 'none', SHOTS_SELF: self, SHOTS_HOST: named, SHOTS_CARD: card, SHOTS_LINE: join(m.dir, 'shots'), PATH: `${m.dir}/bin:${process.env.PATH}` }, stdio: 'ignore' });
    const code = await end(run); for (const l of locks) l.stdin.end(); assert.equal(code, 0);
    if (host) assert.ok(m.read('ssh').includes(` ${host} ${host === 'halo' ? 'bash -s' : 'wsl.exe '}`), `${[legion, a4000, here]}: ${host}`); else { assert.ok(!existsSync(join(m.dir, 'ssh')), `${[legion, a4000, here]}: drawn here`); assert.ok(m.read('node').endsWith(`--url ${m.url} --gpu --stall 3`), m.read('node')); }
  }
});

test('remote.sh --free says the machine with a free place, and nothing when there is none', async t => {
  for (const [legion, a4000, says] of [['0 0 5', '2 0 1', 'a4000'], ['0 1 5', '', '']]) {
    const m = await machine(t, ''); mkdirSync(join(m.dir, 'shots/line'), { recursive: true }); writeFileSync(join(m.dir, 'shots/places'), '0');
    writeFileSync(join(m.dir, 'says-legion2025'), `${legion}\n`); writeFileSync(join(m.dir, 'says-a4000'), a4000 && `${a4000}\n`);
    const r = spawnSync('bash', [TOOL, '--free'], { encoding: 'utf8', env: { ...process.env, SHOTS_SELF: 'halo', SHOTS_CARD: 'yes', SHOTS_LINE: join(m.dir, 'shots'), PATH: `${m.dir}/bin:${process.env.PATH}` } });
    assert.deepEqual([r.stdout.trim(), r.status], [says, says ? 0 : 1]);
  }
});

test('a script gets its browser from elsewhere only where nobody said otherwise', async () => {
  const { mayGo } = await import('../tools/viewer-test/far.mjs'), on = (more, env = {}) => mayGo({ linux: true, env, ...more });
  assert.ok(on({})); assert.ok(on({ gpu: { angle: 'vulkan' } })); assert.ok(on({ held: true }, { SHOTS_RELEASE: 'x' }), 'a command of slot.mjs: its place goes back');
  for (const no of [on({ gpu: null }), on({ gpu: { browser: 'x' } }), on({ held: true }), on({ windows: true }), on({ linux: false }), on({}, { CI: '1' }), on({}, { CAMPUS_GPU: 'software' }), on({}, { CAMPUS_HERE: '1' })]) assert.ok(!no);
});

test('remote.sh: a run that steps aside there keeps its finished pairs, and the poses that are left are drawn here; frame times do not move', async t => {
  const there = `[ "$1" != - ] || exec ${process.execPath} "$@"
if [ -e "${'$'}{0%/bin/node}/ran" ]; then mkdir -p "$3"; cat "$2" > "${'$'}{0%/bin/node}/rest"; echo here > "$3/b.compare.png"; exit 0; fi
echo > "${'$'}{0%/bin/node}/ran"; mkdir -p "$3"; echo there > "$3/a.compare.png"; echo '{"done":{"after/a":{},"before/a":{},"compare/a":{},"after/b":{}}}' > "$3/progress.json"; exit 143`;
  for (const [b, code] of [['{"name":"b"}', 0], ['{"name":"b","frametime":true}', 143]]) {
    const m = await machine(t, there); writeFileSync(join(m.dir, 'poses.json'), `[{"name":"a"},${b}]`);
    const run = spawn('bash', [TOOL, '--on', 'there', join(m.dir, 'poses.json'), join(m.dir, 'out'), m.url, m.url], { env: { ...process.env, PLAYWRIGHT_PATH: 'none', SHOTS_CARD: 'yes', SHOTS_SELF: 'small', PATH: `${m.dir}/bin:${process.env.PATH}` }, stdio: 'ignore' });
    assert.equal(await end(run), code); assert.equal(m.read('out/a.compare.png'), 'there'); assert.equal(existsSync(join(m.dir, 'out/b.compare.png')), code === 0);
    if (code === 0) assert.equal(m.read('rest'), '[{"name":"b"}]', 'the pose with one build only is drawn again, in both');
  }
});

test('remote.sh: a run that does not start there draws every pose here, whatever an earlier run left in the folder', async t => {
  const m = await machine(t, `[ "$1" != - ] || exec ${process.execPath} "$@"
if [ -e "${'$'}{0%/bin/node}/ran" ]; then mkdir -p "$3"; cat "$2" > "${'$'}{0%/bin/node}/rest"; echo new > "$3/a.png"; exit 0; fi
echo > "${'$'}{0%/bin/node}/ran"; exit 69`);
  mkdirSync(join(m.dir, 'out')); writeFileSync(join(m.dir, 'out/progress.json'), '{"done":{"shot/a":{}}}'); writeFileSync(join(m.dir, 'out/a.png'), 'old');
  const run = spawn('bash', [TOOL, '--on', 'there', join(m.dir, 'poses.json'), join(m.dir, 'out'), m.url], { env: { ...process.env, PLAYWRIGHT_PATH: 'none', SHOTS_CARD: 'yes', SHOTS_SELF: 'small', PATH: `${m.dir}/bin:${process.env.PATH}` }, stdio: 'ignore' });
  assert.equal(await end(run), 0); assert.equal(m.read('rest'), '[{"name":"a"}]'); assert.equal(m.read('out/a.png'), 'new');
});

test('remote.sh: of a run with --only the poses that were asked for move here, and no others', async t => {
  const m = await machine(t, `[ "$1" != - ] || exec ${process.execPath} "$@"
if [ -e "${'$'}{0%/bin/node}/ran" ]; then mkdir -p "$3"; cat "$2" > "${'$'}{0%/bin/node}/rest"; exit 0; fi
echo > "${'$'}{0%/bin/node}/ran"; exit 69`);
  writeFileSync(join(m.dir, 'poses.json'), '[{"name":"a"},{"name":"b"},{"name":"c"}]');
  const run = spawn('bash', [TOOL, '--on', 'there', join(m.dir, 'poses.json'), join(m.dir, 'out'), m.url, '--only', 'c,a'], { env: { ...process.env, PLAYWRIGHT_PATH: 'none', SHOTS_CARD: 'yes', SHOTS_SELF: 'small', PATH: `${m.dir}/bin:${process.env.PATH}` }, stdio: 'ignore' });
  assert.equal(await end(run), 0); assert.equal(m.read('rest'), '[{"name":"a"},{"name":"c"}]');
});

test('remote.sh: a run that stands in a line goes to a machine that gets a free place, also one that began with --on; --stay keeps it, and so does a run at work', async t => {
  for (const [how, line, moves] of [['--on', 'waiting for one of 3 browser slots (x)', true], ['--stay', 'waiting for one of 3 browser slots (x)', false], ['--on', 'browser 150, Windows process 1', false]]) {
    const m = await machine(t, `[ "$1" != - ] || exec ${process.execPath} "$@"
top="${'$'}{0%/bin/node}"; if [ -e "$top/ran" ]; then mkdir -p "$3"; cat "$2" > "$top/rest"; echo moved > "$3/a.png"; exit 0; fi
echo > "$top/ran"; echo '${line}'; trap 'echo > "$top/left"; exit 143' TERM; for i in $(seq 40); do sleep 0.05; done; mkdir -p "$3"; echo stayed > "$3/a.png"; exit 0`);
    writeFileSync(join(m.dir, 'says-legion2025'), '0 1 5\n'); writeFileSync(join(m.dir, 'says-halo'), '4 0 8\n');
    const run = spawn('bash', [TOOL, how, 'legion2025', join(m.dir, 'poses.json'), join(m.dir, 'out'), m.url], { env: { ...process.env, PLAYWRIGHT_PATH: 'none', SHOTS_CARD: '', SHOTS_SELF: 'small', SHOTS_LOOK: '0.2', PATH: `${m.dir}/bin:${process.env.PATH}` }, stdio: 'ignore' });
    assert.equal(await end(run), 0); assert.equal(m.read('out/a.png'), moves ? 'moved' : 'stayed'); assert.equal(existsSync(join(m.dir, 'left')), moves); assert.match(m.read('ssh'), moves ? / halo bash -s/ : / legion2025 wsl/);
  }
});

test('after a lost context both builds of each pose that browser timed are timed again, and the rest stays', async () => {
  const { again, shot } = await import('../tools/viewer-test/lib.mjs'), t = (pose, build) => ({ pose, build }), kept = [t('hill', 'before'), t('hill', 'after'), t('road', 'before')], all = [...kept, t('road', 'after'), t('lake', 'before')];
  const done = { 'before/hill': 1, 'after/hill': 1, 'compare/hill': 1, 'before/road': 1, 'after/road': 1, 'compare/road': 1, 'before/lake': 1, 'before/plain': 1 };
  assert.deepEqual(again(all, kept, done), kept.slice(0, 2)); assert.deepEqual(Object.keys(done), ['before/hill', 'after/hill', 'compare/hill', 'before/plain'], 'a pose without a time keeps its picture');
  assert.deepEqual(again(kept, kept, done), kept);
  assert.ok(shot([{ label: '' }], { 'shot/hill': {} }, 'hill'), 'a run of one build'); assert.ok(!shot([{ label: 'after' }, { label: 'before' }], { 'after/hill': {} }, 'hill'));
});

test('a browser that is lent opens no port to the network: every listener of its server is on the loopback', async t => {
  const code = JSON.parse(/^const LOOPBACK = (".*");$/m.exec(readFileSync(new URL('../tools/viewer-test/shots-run.mjs', import.meta.url), 'utf8'))[1]), dir = mkdtempSync(join(tmpdir(), 'loopback-')); t.after(() => rmSync(dir, { recursive: true, force: true }));
  writeFileSync(join(dir, 'cli.js'), `const { createServer } = require('net'), on = []; for (const how of [[0, undefined], [0], [0, '127.0.0.1'], [0, '0.0.0.0'], ['0'], [{ port: 0 }], []]) { const s = createServer(); s.listen(...how, () => { on.push(s.address().address); s.close(); if (on.length === 7) console.log(JSON.stringify([on, process.argv.slice(2)])); }); }`);
  const r = spawnSync(process.execPath, ['-e', code, join(dir, 'cli.js'), 'run-server', '--host', 'x'], { encoding: 'utf8' });
  assert.deepEqual(JSON.parse(r.stdout), [Array(7).fill('127.0.0.1'), ['run-server', '--host', 'x']], r.stderr);
});

test('remote.sh: a run that is stopped brings back what it has finished, from there and from here', async t => {
  for (const how of [['--on', 'there'], ['--on', 'here']]) {
    const m = await machine(t, `top="${'$'}{0%/bin/node}"; mkdir -p "$3"; echo picture > "$3/a.png"; trap 'exit 143' TERM; echo > "$top/began"; while :; do sleep 0.05; done`);
    const run = spawn('bash', [TOOL, ...how, join(m.dir, 'poses.json'), join(m.dir, 'out'), m.url], { env: { ...process.env, PLAYWRIGHT_PATH: 'none', SHOTS_CARD: 'yes', SHOTS_SELF: 'small', PATH: `${m.dir}/bin:${process.env.PATH}` }, stdio: 'ignore' }), ended = end(run);
    while (!existsSync(join(m.dir, 'began'))) { assert.equal(run.exitCode, null); await new Promise(f => setTimeout(f, 20)); }
    run.kill('SIGTERM'); run.kill('SIGINT'); assert.equal(await ended, 143); assert.equal(m.read('out/a.png'), 'picture', how[1]);
  }
});
