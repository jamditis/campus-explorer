import assert from 'node:assert/strict';
function withStartupTrace(source) {
  const replace = (before, after) => {
    assert.equal(source.split(before).length, 2, 'Nonunique anchor: ' + before);
    source = source.replace(before, after);
  };
  replace("  async function loadTile(tile, my) {",
    `  function startupTrace(stage, tile) {
      if (!globalThis.__ceStartupTrace) return;
      const counts = { queued: 0, loading: 0, ready: 0, nearRoots: 0, farRoots: 0, farLoading: 0 };
      for (const t of tiles) {
        if (t.state === 'queued' || t.state === 'loading' || t.state === 'ready') counts[t.state]++;
        if (t.root) counts.nearRoots++;
        if (t.far) counts.farRoots++;
        if (t.farLoading && !t.far) counts.farLoading++;
      }
      if (globalThis.__ceStartupTrace.length < 500) globalThis.__ceStartupTrace.push({
        stage, file: tile?.file ?? null, ms: performance.now(), ...counts,
        geometries: renderer.info.memory.geometries, textures: renderer.info.memory.textures
      });
    }
    async function loadTile(tile, my) {`);
  replace("    tile.state = 'loading'; tile.got = 0;", "    tile.state = 'loading'; tile.got = 0; startupTrace('fetch-start', tile);");
  replace("      const gltf = await loader.parseAsync(buf, path);\n      if (my !== token) return;\n      const root = gltf.scene; root.name",
    "      startupTrace('fetch-done', tile);\n      const gltf = await loader.parseAsync(buf, path);\n      startupTrace('parse-done', tile);\n      if (my !== token) return;\n      const root = gltf.scene; root.name");
  replace("      await fitTextures(root, LITE_TEX.tile);", "      await fitTextures(root, LITE_TEX.tile);\n      startupTrace('fit-done', tile);");
  replace("      await compileReady(renderer, root, camera, scene); // what it cannot compile is compiled on first draw",
    "      startupTrace('prepare-done', tile);\n      await compileReady(renderer, root, camera, scene);\n      startupTrace('compile-done', tile);");
  replace("      progress.tiles++; progress.loaded += newBytes(tile, texSeen, texSizes);",
    "      startupTrace('attached', tile);\n      progress.tiles++; progress.loaded += newBytes(tile, texSeen, texSizes);");
  replace("    app.emit('scene:ready');", "    startupTrace('scene-ready');\n    app.emit('scene:ready');");
  replace("      tile.farLoading = true;", "      tile.farLoading = true; startupTrace('far-start', tile);");
  replace("      group.add(root); tile.far = root;", "      group.add(root); tile.far = root; startupTrace('far-attached', tile);");
  return source;
}
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {launch, serve} from './lib.mjs';
import {resolve} from 'node:path';
const [root] = process.argv.slice(2);
if (!root) throw Error('Usage: startup-ab.mjs SITE');
const world = withStartupTrace(await readFile(resolve(root,'viewer/world.js'),'utf8'));
const stockApp=await readFile(resolve(root,'app.js'),'utf8');
function tracedApp() {
  const replace=(s,before,after)=>{
    assert.equal(s.split(before).length,2,before);
    return s.replace(before,after);
  };
  return replace(stockApp,'    app.look.render(changed);',`    const traceFrame = globalThis.__ceAB.firstFrame==null;
    if (traceFrame) globalThis.__ceAB.firstFrame={start:performance.now()};
    app.look.render(changed);
    if (traceFrame) globalThis.__ceAB.firstFrame.returned=performance.now();`);
}
const source=tracedApp();
const stockLook=await readFile(resolve(root,'look.js'),'utf8');
const scaleAnchor='renderer.setPixelRatio(Math.min(devicePixelRatio, cap) * s);';
const governAnchor='    if (want !== applied) applyScale(want);';
for (const anchor of [scaleAnchor,governAnchor]) assert.equal(stockLook.split(anchor).length,2,anchor);
const paintLook=stockLook.replace(scaleAnchor,
  'renderer.setPixelRatio(Math.min(devicePixelRatio, cap) * s * (globalThis.__ceAB?.startupScale ?? 1));')
  .replace(governAnchor,
  '    if (want !== applied || globalThis.__ceAB?.rescale) { if (globalThis.__ceAB) globalThis.__ceAB.rescale=false; applyScale(want); }');
const focus = '#v=1&m=orbit&c=38.3,147.5,-192.0&t=26.8,151.3,-198.1&d=2026-09-22T10:20';
const site = await serve(resolve(root));
const shots = process.env.CAMPUS_AB_SHOTS;
if (shots) await mkdir(shots,{recursive:true});
async function run(variant, suffix, trial) {
  const started = Date.now();
  const bucket = { variant, suffix, trial, phase: 'navigation', assets: [], errors: [], routeHits: 0, appRouteHits: 0, lookRouteHits: 0 };
  let browser;
  try {
    browser = await launch();
    const context = await browser.newContext({ viewport: { width: 800, height: 500 } });
    const page = await context.newPage();
    page.setDefaultTimeout(150000);
    await page.addInitScript(startupScale => {
      window.__ceStartupTrace = [];
      window.__ceAB = { lost: [], restored: [], startupScale };
      document.addEventListener('webglcontextlost', () => window.__ceAB.lost.push(performance.now()), true);
      document.addEventListener('webglcontextrestored', () => window.__ceAB.restored.push(performance.now()), true);
    },variant==='candidate'?0.8:1);
    await page.route('**/look.js*', async route=>{
      bucket.lookRouteHits++;
      await route.fulfill({status:200,contentType:'application/javascript',body:paintLook});
    });
    await page.route('**/viewer/world.js*', async route => {
      bucket.routeHits++;
      await route.fulfill({status: 200, contentType: 'application/javascript', body: world});
    });
    await page.route('**/app.js*', async route => {
      bucket.appRouteHits++;
      await route.fulfill({status: 200, contentType: 'application/javascript', body: source});
    });
    page.on('pageerror', e => bucket.errors.push(e.message));
    page.on('crash', () => bucket.errors.push('renderer process crashed'));
    page.on('response', r => { if (r.status() >= 400) bucket.assets.push([r.status(),r.url()]); });
    page.on('requestfailed', r => { const e=r.failure()?.errorText; if(e!=='net::ERR_ABORTED') bucket.assets.push([e,r.url()]); });
    await page.goto(site.url+suffix, {waitUntil: 'domcontentloaded'});
    bucket.phase = 'first view';
    await page.waitForFunction(() => {
      const a=window.__campus?.app;
      return a?.world.viewState().ready || Boolean(window.__ceAB.lost.length);
    }, null, { timeout: 150000, polling: 200 });
    if (await page.evaluate(() => window.__ceAB.lost.length)) throw Error('WebGL context lost before the first view');
    await page.waitForSelector('#load', { state: 'hidden', timeout: 150000 });
    const first = await page.evaluate(() => {
      const { app: a, camera }=window.__campus;
      const r=a.renderer, g=r.getContext(), p=new Uint8Array(4);
      const readStart=performance.now();
      g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,p);
      const sample=g.getContextAttributes()?.antialias ?? null;
      return {ms: Math.round(performance.now()), readStart, antialias:sample, backing:[g.drawingBufferWidth,g.drawingBufferHeight], css:[r.domElement.clientWidth,r.domElement.clientHeight], frame:window.__ceAB.firstFrame, profile: a.world.profile, triangles:r.info.render.triangles, lost:g.isContextLost(), pos: camera.position.toArray()};
    });
    bucket.first = first;
    const ratio=variant==='candidate'?0.8:1;
    if(first.profile!=='lite'||first.lost||!first.triangles||bucket.routeHits!==1||bucket.appRouteHits!==1||bucket.lookRouteHits!==1||first.antialias!==true||
       first.css.some((d,i)=>Math.floor(d*ratio)!==first.backing[i])) throw Error('Expected Lite geometry with AA and requested backing-buffer size');
    const restoreSize=async()=>{
      await page.evaluate(()=>{
        window.__ceAB.startupScale=1;
        window.__ceAB.rescale=true;
        window.__campus.app.invalidate();
      });
      await page.waitForFunction(()=>{
        const {app:a}=window.__campus, r=a.renderer, g=r.getContext(), c=r.domElement;
        return !window.__ceAB.rescale&&!g.isContextLost()&&g.drawingBufferWidth===c.clientWidth&&g.drawingBufferHeight===c.clientHeight;
      },null,{timeout:30000});
    };
    if (shots && trial===1) {
      bucket.phase = 'visual capture';
      const describe = () => {
        const {app:a,camera}=window.__campus;
        const quant=(n)=>Math.round(n*1e5)/1e5;
        const tiles=a.world.tiles;
        const loading=tiles.filter(t=>(t.farLoading&&!t.far)||t.state==='loading').length;
        const have=tiles.filter(t=>t.lod&&t.far).length;
        const expected=tiles.filter(t=>t.lod).length;
        return {
          pos:camera.position.toArray().map(quant),quat:camera.quaternion.toArray().map(quant),
          triangles:a.renderer.info.render.triangles, loading, have, expected,
          visible: tiles.map(t=>[t.file,t.root?.visible||false,t.far?.visible||false]).filter(t=>t[1]||t[2]),
          lost:a.renderer.getContext().isContextLost(),
          backing:[a.renderer.domElement.width,a.renderer.domElement.height]
        };
      };
      // All far roots must be installed, not simply outside the currently visible area.
      await page.waitForFunction(() => {
        const a=window.__campus?.app;
        return a?.world.tiles.length>0 && a.world.tiles.every(t=>(!t.lod||t.far)&&!(t.farLoading&&!t.far)&&t.state!=='loading');
      },null,{timeout:120000,polling:400});
      const beforeCap=await page.evaluate(describe);
      await page.locator('#canvas').screenshot({path:resolve(shots,variant+'-initial-buffer.png'),timeout:90000});
      const afterCap=await page.evaluate(describe);
      bucket.initialBufferVisual={valid:JSON.stringify(beforeCap)===JSON.stringify(afterCap),before:beforeCap,after:afterCap};
      await restoreSize();
      for(let attempt=1;attempt<=3;attempt++) {
        const before=await page.evaluate(describe);
        assert.equal(before.lost,false,'Context lost before capture');
        assert.equal(before.loading,0,'Asset still loading before capture');
        assert.equal(before.have,before.expected,'Distance roots incomplete');
        await page.locator('#canvas').screenshot({path:resolve(shots,variant+'.png'),timeout:90000});
        const after=await page.evaluate(describe);
        if (JSON.stringify(after)===JSON.stringify(before)) {
          bucket.visual={...after,attempt};
          break;
        }
        bucket.visualRejected={attempt,before:before.triangles,after:after.triangles};
      }
      assert.ok(bucket.visual,'No capture had matching coverage and pose');
    }
    bucket.phase = 'orbit';
    const box=await page.locator('#canvas').boundingBox();
    if(!box) throw Error('Canvas not visible');
    const x=box.x+box.width/2, y=box.y+box.height/2;
    const orbitStart=Date.now();
    await page.mouse.move(x,y);await page.mouse.down();await page.mouse.move(x+72,y+18,{steps:3});await page.mouse.up();
    await page.waitForFunction(pos=>{
      const {app:a,camera}=window.__campus;
      return !a.renderer.getContext().isContextLost()&&camera.position.toArray().some((q,i)=>Math.abs(q-pos[i])>.05);
    }, first.pos, {timeout:30000});
    bucket.orbitRespondedMs=Date.now()-orbitStart;
    await restoreSize();
    bucket.events=await page.evaluate(()=>window.__ceAB);
    bucket.trace=await page.evaluate(end=>{
      const rows=window.__ceStartupTrace.filter(row=>row.ms <= end);
      const max=key=>Math.max(0,...rows.map(row=>row[key]));
      return {
        peaks:{loading:max('loading'),queued:max('queued'),nearRoots:max('nearRoots'),farRoots:max('farRoots'),farLoading:max('farLoading'),geometries:max('geometries'),textures:max('textures')},
        rows,
        resources: performance.getEntriesByType('resource').filter(e=>e.name.includes('/models/main/')&&e.startTime<=end).map(e=>({path:new URL(e.name).pathname,start:e.startTime,responseEnd:e.responseEnd,bytes:e.transferSize}))
      };
    },first.ms);
    bucket.phase = 'complete';
  } catch(e) { bucket.failure = String(e); }
  finally {
    await browser?.close();
    bucket.elapsedMs=Date.now()-started;
    if (shots) await writeFile(resolve(shots,variant+'-'+trial+'.json'),JSON.stringify(bucket));
    console.log(JSON.stringify(bucket));
  }
}
try {
  for (const suffix of (process.env.CAMPUS_AB_ROUTE === 'focus' ? [focus] : process.env.CAMPUS_AB_ROUTE === 'plain' ? [''] : ['',focus])) {
    await run('baseline',suffix,1); await run('candidate',suffix,1);
    await run('candidate',suffix,2); await run('baseline',suffix,2);
  }
} finally { site.close(); }

