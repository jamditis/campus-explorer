import assert from 'node:assert/strict';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { launch, serve } from './lib.mjs';

const root=resolve(process.argv[2]), out=process.env.CAMPUS_HEALTH_OUT;
await mkdir(out,{recursive:true});
const site=await serve(root);
const original=await readFile(resolve(root,'app.js'),'utf8');
const ui=await readFile(resolve(root,'viewer/ui.js'),'utf8');
const hook="    frames++; app.emit('drawn');";
const listen="app.on('far', () => { lastBytesAt = performance.now(); showView(); });";
assert.equal(original.split(hook).length,2);
assert.equal(ui.split(listen).length,2);
const observed=original.replace(hook, `
    if (!window.__test.first && renderer.info.render.triangles>100) {
      const g=renderer.getContext(), pixel=new Uint8Array(g.drawingBufferWidth*g.drawingBufferHeight*4);
      g.readPixels(0,0,g.drawingBufferWidth,g.drawingBufferHeight,g.RGBA,g.UNSIGNED_BYTE,pixel);
      let varying=0; for(let i=4;i<pixel.length;i++) if(pixel[i]!==pixel[i-4])varying++;
      window.__test.first={ms:performance.now(),triangles:renderer.info.render.triangles,varying,view:app.world.viewState(),lost:g.isContextLost()};
    }
`+hook)+`
app.on('scene:ready',()=>window.__test.ready=performance.now());
app.on('far',({tile})=>window.__test.far.push([performance.now(),tile.lod,!!tile.far,tile.farFails??0]));
`;
const candidate=ui.replace(listen,"app.on('far', ({ tile }) => { if (tile.far) lastBytesAt = performance.now(); showView(); });");
const browser=await launch(), results=[];
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
try {
  for (const [name,fault,variant] of [['control',false,false],['control-clock',false,true],['paced-429',true,false],['paced-429-clock',true,true]]) {
    const ctx=await browser.newContext({viewport:{width:800,height:500},serviceWorkers:'block'});
    const page=await ctx.newPage(), t=performance.now();
    const r={name,phase:'navigate',crash:false,closed:false,errors:[],responses:[],faults:[],farInflightMax:0};
    let next=t, inflight=0, closing=false;
    page.on('crash',()=>r.crash=true);
    page.on('close',()=>{if(!closing)r.closed=true;});
    page.on('pageerror',e=>r.errors.push(e.message));
    page.on('response',res=>{const p=new URL(res.url()).pathname;if(p.endsWith('.glb'))r.responses.push([Math.round(performance.now()-t),p,res.status(),res.fromServiceWorker()]);});
    try {
      await page.addInitScript(()=>{
        window.__test={first:null,ready:null,far:[],loss:0,long:[],hidden:null};
        document.addEventListener('webglcontextlost',()=>window.__test.loss++,true);
        try{new PerformanceObserver(l=>{for(const e of l.getEntries())if(window.__test.long.length<250)window.__test.long.push([e.startTime,e.duration]);}).observe({type:'longtask',buffered:true});}catch{}
        document.addEventListener('DOMContentLoaded',()=>{
          const el=document.getElementById('load');
          new MutationObserver(()=>{if(el.hidden&&window.__test.hidden===null)window.__test.hidden=performance.now();}).observe(el,{attributes:true,attributeFilter:['hidden']});
        },{once:true});
      });
      await page.route('**/app.js',x=>x.fulfill({contentType:'application/javascript',body:observed}));
      if(variant)await page.route('**/viewer/ui.js',x=>x.fulfill({contentType:'application/javascript',body:candidate}));
      if(fault)await page.route(/\/models\/main\/lod\/[^/]+\.glb$/,async x=>{
        if(new URL(x.request().url()).origin!==new URL(site.url).origin)return x.continue();
        const at=performance.now();
        if(at>=t+66000)return x.continue();
        next=Math.max(at,next)+2300;
        const due=Math.min(next,t+66000), path=new URL(x.request().url()).pathname;
        inflight++; r.farInflightMax=Math.max(inflight,r.farInflightMax);
        try{
          await sleep(Math.max(0,due-performance.now()));
          if(due>=t+66000)return await x.continue();
          r.faults.push([Math.round(at-t),Math.round(performance.now()-t),path]);
          await x.fulfill({status:429,headers:{'Retry-After':'2','Cache-Control':'no-store'},body:'Paced local fixture'});
        }catch(e){if(!closing&&!page.isClosed())r.errors.push(String(e));}
        finally{inflight--;}
      });
      await page.goto(site.url,{waitUntil:'domcontentloaded',timeout:45000});
      r.phase='first map and overlay';
      await page.waitForFunction(()=>window.__test.first?.varying>100&&!window.__test.first.lost,null,{timeout:145000,polling:100});
      await page.waitForSelector('#load',{state:'hidden',timeout:40000});
      r.first=await page.evaluate(()=>({frame:window.__test.first,ready:window.__test.ready,hidden:window.__test.hidden}));
      r.phase='physical Orbit';
      const camera=()=>page.evaluate(()=>window.__campus.camera.position.toArray());
      const p=await camera(), b=await page.locator('#canvas').boundingBox();
      assert(b);
      await page.mouse.move(b.x+b.width*.47,b.y+b.height*.52);
      await page.mouse.down();
      await page.mouse.move(b.x+b.width*.57,b.y+b.height*.56,{steps:3});
      await page.mouse.up();
      await page.waitForFunction(p=>window.__campus.camera.position.toArray().some((x,i)=>Math.abs(x-p[i])>.005),p,{timeout:45000});
      r.orbit={at:await page.evaluate(()=>performance.now()),before:p,after:await camera()};
      r.phase='full distant recovery';
      await page.waitForFunction(()=>{
        const t=window.__campus?.app.world.tiles.filter(x=>x.lod);
        return t?.length>0&&t.every(x=>x.far);
      },null,{timeout:175000,polling:500});
      r.coverage=await page.evaluate(()=>window.__campus.app.world.tiles.filter(x=>x.lod).map(x=>x.lod).sort());
      r.observed=await page.evaluate(()=>({test:window.__test,hasSW:!!navigator.serviceWorker?.controller}));
      if(fault)assert(r.faults.length>0);
      assert(!r.crash&&!r.closed&&!r.observed.hasSW&&!r.observed.test.loss);
      r.phase='complete';
    } catch(e){r.failure=String(e);r.connected=browser.isConnected();}
    finally {
      closing=true;await ctx.close().catch(()=>{});
      results.push(r);
      await writeFile(resolve(out,name+'.json'),JSON.stringify(r,null,2));
      console.log(JSON.stringify({name,phase:r.phase,first:r.first,orbit:r.orbit?.at,coverage:r.coverage?.length,faults:r.faults.length,range:r.faults.length?[r.faults[0],r.faults.at(-1)]:null,errors:r.errors.slice(0,5),failure:r.failure,longest:Math.max(0,...(r.observed?.test.long??[]).map(x=>x[1]))}));
    }
  }
  assert(results.every(r=>r.phase==='complete'));
  for(const r of results)assert.deepEqual(r.coverage,results[0].coverage);
} finally {await browser.close().catch(()=>{});await site.close();}
