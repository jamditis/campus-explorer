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

import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { launch, serve } from './lib.mjs';
const [root]=process.argv.slice(2);
const route=process.env.CAMPUS_AB_ROUTE||'plain';
const suffix=route==='focus'?'#v=1&m=orbit&c=38.3,147.5,-192.0&t=26.8,151.3,-198.1&d=2026-09-22T10:20':'';
const output=process.env.CAMPUS_AB_SHOTS; await mkdir(output,{recursive:true});
const src=async path=>readFile(resolve(root,path),'utf8');
const patch=(s,a,b)=>{assert.equal(s.split(a).length,2,'unmatched anchor: '+a);return s.replace(a,()=>b);};
let app=await src('app.js'),ui=await src('viewer/ui.js');
ui=patch(ui,"if (waiting && app.covered && viewDone()) uncover();","if (waiting && app.covered && (viewDone() || (globalThis.__preview.enabled && app.world.profile==='lite' && app.state.ready))) uncover();");
const probeCode = [
"    const probe=globalThis.__preview;",
"    const nowDraw=performance.now();",
"    probe.uncoveredAt ??= nowDraw;",
"    const ready=app.world.viewState().ready;",
"    const staged=probe.enabled && !probe.full && app.world.profile==='lite';",
"    const sinceInput=nowDraw-(probe.lastInput??-Infinity),step=probe.step??0;",
"    const advance=staged&&probe.first&&ready&&sinceInput>1400&&nowDraw-(probe.stageAt??probe.first.ms)>950;",
"    const next=advance?step+1:step;",
"    const quotas=[3,8,18,36];",
"    const preview=staged&&(!probe.first||next<quotas.length&&nowDraw-probe.uncoveredAt<35000);",
"    if(preview&&probe.first&&!advance&&(!changed||nowDraw-(probe.lastPreviewDraw??0)<750)) return;",
"    const states=[];",
"    if(preview){",
"      const focus=app.focus();",
"      const pairs=app.world.tiles.filter(t=>t.center).sort((a,b)=>Math.hypot(a.center[0]-focus.x,a.center[1]-focus.z)-Math.hypot(b.center[0]-focus.x,b.center[1]-focus.z));",
"      const roots=[...pairs.map(t=>t.root),...pairs.map(t=>t.far)].filter(r=>r?.visible);",
"      const keep=new Set(roots.slice(0,quotas[next]));",
"      for(const root of roots)if(!keep.has(root)){states.push([root,root.visible]);root.visible=false;}",
"      if(probe.step!==next){probe.step=next;probe.stageAt=nowDraw;}",
"      probe.lastPreviewDraw=nowDraw;",
"      probe.previewDraws++;",
"    }",
"    try { app.look.render(changed); } finally { for(const [object,was] of states)object.visible=was; }",
"    if(preview)probe.stages.push({at:nowDraw,end:performance.now(),step:next,triangles:renderer.info.render.triangles});",
"    if((preview&&!probe.first)||(!preview&&!probe.full)){",
"      const gl=renderer.getContext(),w=gl.drawingBufferWidth,h=gl.drawingBufferHeight,p=new Uint8Array(w*h*4);",
"      gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,p);",
"      const ms=performance.now();let hash=2166136261,variance=0;",
"      for(let i=0;i<p.length;i++){hash=Math.imul(hash^p[i],16777619);if(i>=4&&p[i]!==p[i-4])variance++;}",
"      const result={ms,start:nowDraw,w,h,hash:hash>>>0,variance,tiles:app.world.viewState(),triangles:renderer.info.render.triangles,draws:renderer.info.render.calls,camera:camera.position.toArray(),target:controls.target.toArray(),lost:gl.isContextLost()};",
"      if(preview) probe.first=result;else probe.full=result;",
"    }",
].join('\n');
app=patch(app,'    app.look.render(changed);',probeCode);
app=patch(app,'  const settle = moving && !changed;',[
"  const early=globalThis.__preview;",
"  if(early.enabled&&early.first&&!early.full) dirty=Math.max(dirty,1);",
"  const settle = moving && !changed;",
].join('\n'));
const world=withStartupTrace(await src('viewer/world.js'));
const site=await serve(resolve(root));
async function trial(enabled,i){
 const out={enabled,route,i,phase:'navigate',failures:[],http:[],hits:{}};
 let browser,page;
 try{
  browser=await launch();
  page=await (await browser.newContext({viewport:{width:800,height:500}})).newPage();
  page.on('crash',()=>out.failures.push('renderer crash'));
  page.on('pageerror',e=>out.failures.push(e.message));
  page.on('requestfailed',r=>{if(r.failure()?.errorText!=='net::ERR_ABORTED')out.http.push([r.url(),r.failure()?.errorText]);});
  page.on('response',r=>{if(r.status()>=400)out.http.push([r.url(),r.status()]);});
  await page.addInitScript(enabled=>{
   window.__preview={enabled,first:null,full:null,previewDraws:0,stages:[],longTasks:[],contextLoss:[]};
   for(const type of ['pointerdown','pointerup','wheel'])addEventListener(type,()=>{window.__preview.lastInput=performance.now();},{capture:true,passive:true});
   window.__ceStartupTrace=[];
   try{new PerformanceObserver(l=>{for(const e of l.getEntries())if(window.__preview.longTasks.length<500)window.__preview.longTasks.push([e.startTime,e.duration]);}).observe({type:'longtask',buffered:true});}catch{}
   document.addEventListener('webglcontextlost',()=>window.__preview.contextLoss.push(performance.now()),true);
  },enabled);
  for(const [pattern,key,body] of [['**/app.js*','app',app],['**/viewer/ui.js*','ui',ui],['**/viewer/world.js*','world',world]]){
   await page.route(pattern,r=>{out.hits[key]=(out.hits[key]??0)+1;return r.fulfill({status:200,contentType:'application/javascript',body});});
  }
  await page.goto(site.url+suffix,{waitUntil:'domcontentloaded',timeout:50000});
  out.phase='visible frame';
  await page.waitForFunction(()=>Boolean(window.__preview?.first||window.__preview?.full),null,{timeout:150000,polling:100});
  await page.waitForSelector('#load',{state:'hidden',timeout:60000});
  const read=()=>page.evaluate(()=>({first:window.__preview.first,full:window.__preview.full,profile:window.__campus.app.world.profile}));
  out.visible=await read();
  assert.equal(out.visible.profile,'lite');assert.deepEqual(out.hits,{app:1,ui:1,world:1});
  const first=out.visible.first??out.visible.full;
  assert.ok(first?.triangles>0&&first?.variance>0&&!first?.lost);
  if(enabled)assert.ok(out.visible.first,'early preview did not draw');
  out.phase='real Orbit';
  const box=await page.locator('#canvas').boundingBox();assert.ok(box);
  const x=box.x+box.width/2,y=box.y+box.height/2;
  const t=Date.now();
  await page.mouse.move(x,y);await page.mouse.down();await page.mouse.move(x+72,y+18,{steps:3});await page.mouse.up();
  out.orbit=await page.waitForFunction(pos=>{
   const a=window.__campus,p=window.__preview,now=performance.now();
   if(a.camera.position.toArray().some((v,i)=>Math.abs(v-pos[i])>.05))return {now,fullAlready:!!p.full,previewDraws:p.previewDraws,position:a.camera.position.toArray()};
   return false;
  },first.camera,{timeout:45000}).then(x=>x.jsonValue());
  out.orbit.wallMs=Date.now()-t;
  out.phase='full frame';
  await page.waitForFunction(()=>Boolean(window.__preview?.full),null,{timeout:150000,polling:100});
  out.final=await read();
  assert.ok(out.final.full.variance&&out.final.full.triangles&&!out.final.full.lost&&out.final.full.tiles.ready);
  out.phase='complete';
  if(i<=2)await page.screenshot({path:resolve(output,'final-'+i+'.png'),timeout:45000}).catch(e=>out.finalScreenshotError=String(e));
 }catch(e){out.error=String(e);}
 finally{
  if(page&&!page.isClosed()){
   let timer;
   out.witness=await Promise.race([page.evaluate(()=>({probe:window.__preview,trace:window.__ceStartupTrace?.slice(0,200)})).catch(e=>String(e)),new Promise(r=>{timer=setTimeout(()=>r('final snapshot timed out'),5500);})]);clearTimeout(timer);
  }
  await browser?.close();const text=JSON.stringify(out);await writeFile(resolve(output,'trial-'+i+'.json'),text);console.log(text);
 }
 return out.phase==='complete';
}
try{const results=[];for(const [i,on] of [false,true,true,false].entries())results.push(await trial(on,i+1));if(results.some(x=>!x))process.exitCode=1;}finally{site.close();}
