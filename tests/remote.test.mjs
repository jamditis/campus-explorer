// The command that runs shots.mjs on another machine (tools/viewer-test/remote.sh), with an `ssh` and a `node` that stand in for the other machine
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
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
  put('ssh', `echo "$*" > "${dir}/ssh"; exec bash -s`);
  put('node', `echo "$*" > "${dir}/node"; cat "$2" > "${dir}/poses"; echo "$1" > "${dir}/at"; ${work}`);
  writeFileSync(join(dir, 'poses.json'), '[{"name":"a"}]');
  const url = `http://127.0.0.1:${server.address().port}/`, read = name => readFileSync(join(dir, name), 'utf8').trim();
  const start = (...args) => spawn('bash', [TOOL, '--on', 'there', join(dir, 'poses.json'), join(dir, 'out'), url, ...args], { env: { ...process.env, PATH: `${bin}:${process.env.PATH}` }, stdio: 'ignore' });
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

test('remote.sh: no machine named: pictures go to Legion, a run that measures time to a4000', async t => {
  for (const [poses, host] of [['[{"name":"a"}]', 'legion2025'], ['[{"name":"a"},{"name":"b","frametime":true}]', 'a4000']]) {
    const m = await machine(t, 'mkdir "$3"'); writeFileSync(join(m.dir, 'poses.json'), poses);
    const run = spawn('bash', [TOOL, join(m.dir, 'poses.json'), join(m.dir, 'out'), m.url], { env: { ...process.env, SHOTS_HOST: '', PATH: `${m.dir}/bin:${process.env.PATH}` }, stdio: 'ignore' });
    assert.equal(await end(run), 0); assert.ok(m.read('ssh').includes(` ${host} wsl.exe `), m.read('ssh'));
  }
});

test('after a lost context both builds of each pose that browser timed are timed again, and the rest stays', async () => {
  const { again, shot } = await import('../tools/viewer-test/lib.mjs'), t = (pose, build) => ({ pose, build }), kept = [t('hill', 'before'), t('hill', 'after'), t('road', 'before')], all = [...kept, t('road', 'after'), t('lake', 'before')];
  const done = { 'before/hill': 1, 'after/hill': 1, 'compare/hill': 1, 'before/road': 1, 'after/road': 1, 'compare/road': 1, 'before/lake': 1, 'before/plain': 1 };
  assert.deepEqual(again(all, kept, done), kept.slice(0, 2)); assert.deepEqual(Object.keys(done), ['before/hill', 'after/hill', 'compare/hill', 'before/plain'], 'a pose without a time keeps its picture');
  assert.deepEqual(again(kept, kept, done), kept);
  assert.ok(shot([{ label: '' }], { 'shot/hill': {} }, 'hill'), 'a run of one build'); assert.ok(!shot([{ label: 'after' }, { label: 'before' }], { 'after/hill': {} }, 'hill'));
});
