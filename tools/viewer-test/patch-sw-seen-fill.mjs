import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
const p=process.argv[2], s=readFileSync(p,'utf8');
const at="// the page sends its budget";
const a="        if (!path?.startsWith('models/') || await models.match(url)) continue;\n        await fetchAndStore(new Request(url)).catch(() => {});";
assert.equal(s.split(at).length,2);
assert.equal(s.split(a).length,2);
const declaration=readFileSync(new URL('./seen-fill-function.js',import.meta.url),'utf8');
writeFileSync(p,s.replace(at,declaration+'\n'+at).replace(a,"        if (!path?.startsWith('models/')) continue;\n        await seedSeenModel(models, url).catch(() => {});"));
