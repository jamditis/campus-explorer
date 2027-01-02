// node over.mjs BRANCH OUT.json: the files that BRANCH changes, for the driver to put over the live page.
import { execFileSync } from 'node:child_process'; import { existsSync, readFileSync, writeFileSync } from 'node:fs';
const [branch, out] = process.argv.slice(2), repo = new URL('../../', import.meta.url).pathname, dir = new URL('run/start/', import.meta.url).pathname, git = (...a) => execFileSync('git', ['-C', ...a], { encoding: 'utf8' });
const sha = /^[0-9a-f]{7,40}$/.test(branch); git(repo, 'fetch', '-q', 'origin', 'main', ...(sha ? [] : [branch])); const tip = sha ? git(repo, 'rev-parse', branch).trim() : git(repo, 'ls-remote', 'origin', `refs/heads/${branch}`).split('\t')[0]; // a branch of GitHub, or a commit
if (!existsSync(dir)) git(repo, 'worktree', 'add', '-q', '--detach', dir, tip); else git(dir, 'checkout', '-q', '--detach', tip);
const changed = git(dir, 'diff', '--name-only', '--diff-filter=AM', 'origin/main..HEAD').split('\n'), files = git(dir, 'ls-files').split('\n').filter(f => !/^(tools|tests|docs|plan)\//.test(f) && (/\.js$/.test(f) || /^(viewer|styles)\/.*\.(json|css)$/.test(f) && changed.includes(f))), o = {};
for (const f of files) o[f] = readFileSync(dir + f).toString('base64'); o['index.html'] = readFileSync(`${dir}index.html`).toString('base64');
const join = `${dir}tools/web-export/join_styles.mjs`; o['style.css'] = Buffer.from(existsSync(join) ? (await import(join)).joinedStyles(dir) : readFileSync(`${dir}style.css`)).toString('base64'); // an older commit has one style sheet
writeFileSync(out, JSON.stringify(o)); console.log(`${branch} ${tip.slice(0, 8)}, ${git(dir, 'rev-list', '--count', 'HEAD..origin/main').trim()} behind main:`, Object.keys(o).length, 'files, changed:', changed.filter(f => o[f]).join(' '));
