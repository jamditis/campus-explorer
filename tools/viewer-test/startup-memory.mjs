import assert from 'node:assert/strict';
import {mkdir, writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {playwright, chromeOptions, checkChrome, serve} from './lib.mjs';
import {sampler} from './startup-process-sampler.mjs';

const out=process.env.CAMPUS_HEALTH_OUT;
assert(out,'set CAMPUS_HEALTH_OUT');
await mkdir(out,{recursive:true});
let onOrigin;
const control=resolve(process.argv[2]??'_site'), candidate=process.argv[3]&&resolve(process.argv[3]);
const {chromium}=await playwright();
const options=chromeOptions(), results=[];
const trials=Number(process.env.CAMPUS_TRIAL_COUNT??2);
assert(Number.isInteger(trials)&&trials>=1&&trials<=2);
assert.equal(options.chromiumSandbox,true);

async function trial(number, arm){
 const site=await serve(arm==='B'?candidate:control,{liveCache:true,observe:x=>onOrigin?.(x)});
 const mark=performance.now(), r={number,arm,events:[],responses:[],origin:[],failedRequests:[],errors:[],phase:'launch'};
 const ms=()=>Math.round(performance.now()-mark);
 const isModel=path=>/manifest\.json$|\.glb$|\/geo\/|\/tex\//.test(path);
 onOrigin=q=>{if(isModel(q.path))r.origin.push({...q,ms:ms()});};
 const event=(name,detail)=>r.events.push({name,ms:ms(),detail});
 let browser, server, page, monitor, teardown=false;
 try{
  server=await chromium.launchServer({...options,host:'127.0.0.1'});
  const proc=server.process(); assert(proc?.pid);
  proc.once('exit',(code,signal)=>{if(!teardown)event('browser process exited',{code,signal});});
  r.processStartMs=ms();
  monitor=sampler(proc.pid,{intervalMs:500});
  browser=await chromium.connect(server.wsEndpoint());
  browser.on('disconnected',()=>{if(!teardown)event('browser disconnected');});
  r.version=browser.version(); checkChrome(r.version);
  r.phase='new page';
  const context=await browser.newContext({viewport:{width:800,height:500}});
  r.workerRequests=[];
  context.on('request',q=>{
   const url=new URL(q.url());
   if(url.origin===new URL(site.url).origin && isModel(url.pathname) && q.serviceWorker())
    r.workerRequests.push({ms:ms(),path:url.pathname});
  });
  page=await context.newPage();
  page.on('crash',()=>event('page crashed'));
  page.on('close',()=>{if(!teardown)event('page closed');});
  page.on('pageerror',e=>r.errors.push({ms:ms(),message:e.message}));
  page.on('requestfailed',q=>r.failedRequests.push({ms:ms(),path:new URL(q.url()).pathname,reason:q.failure()?.errorText}));
  page.on('response',q=>{
   const url=new URL(q.url());
   if(url.origin===new URL(site.url).origin && /manifest\.json$|\.glb$|\/geo\/|\/tex\//.test(url.pathname))
    r.responses.push({ms:ms(),path:url.pathname,status:q.status(),fromServiceWorker:q.fromServiceWorker()});
  });
  await page.exposeBinding('campusLifecycle',(_,name)=>event(name));
  await page.addInitScript(()=>{
   const s=window.__startupProbe={first:null,loss:0,long:[],overlay:null,error:null};
   document.addEventListener('webglcontextlost',()=>{
    s.loss++;void window.campusLifecycle('WebGL context lost').catch(()=>{});
   },true);
   document.addEventListener('webglcontextrestored',()=>void window.campusLifecycle('WebGL context restored').catch(()=>{}),true);
   try{new PerformanceObserver(l=>{
    for(const e of l.getEntries())if(s.long.length<256)s.long.push([e.startTime,e.duration]);
   }).observe({type:'longtask',buffered:true});}catch{}
   document.addEventListener('DOMContentLoaded',()=>{
    const el=document.getElementById('load');
    if(!el)return;
    const check=()=>{if(el.hidden&&s.overlay===null)s.overlay=performance.now();};
    new MutationObserver(check).observe(el,{attributes:true,attributeFilter:['hidden']});check();
   },{once:true});
   const install=()=>{
    const a=window.__campus?.app;
    if(!a?.renderer){requestAnimationFrame(install);return;}
    const check=()=>{
     if(s.first)return;
     try{
      const renderer=a.renderer, g=renderer.getContext();
      if(g.isContextLost()||renderer.info.render.triangles<=100)return;
      const w=Math.min(320,g.drawingBufferWidth),h=Math.min(200,g.drawingBufferHeight);
      const buf=new Uint8Array(w*h*4);
      const readStart=performance.now();
      g.readPixels((g.drawingBufferWidth-w)>>1,(g.drawingBufferHeight-h)>>1,w,h,g.RGBA,g.UNSIGNED_BYTE,buf);
      let varied=0;for(let k=4;k<buf.length;k++)if(buf[k]!==buf[k-4])varied++;
      if(varied>100)s.first={ms:performance.now(),readbackMs:performance.now()-readStart,varied,triangles:renderer.info.render.triangles};
     }catch(e){s.error=String(e);}
    };
    const off=a.on('drawn',()=>{check();if(s.first)off();});a.invalidate();
   };
   requestAnimationFrame(install);
  });
  r.phase='plain navigation';
  r.navigationMs=ms();
  const response=await page.goto(site.url,{waitUntil:'domcontentloaded',timeout:45000});
  assert.equal(response?.status(),200);
  r.phase='first map and loading overlay';
  await page.waitForFunction(()=>window.__startupProbe.first,null,{timeout:150000,polling:100});
  await page.waitForSelector('#load',{state:'hidden',timeout:45000});
  r.first=await page.evaluate(()=>window.__startupProbe.first);
  r.phase='physical Orbit';
  const camera=()=>page.evaluate(()=>window.__campus.camera.position.toArray());
  const before=await camera(), b=await page.locator('#canvas').boundingBox();assert(b);
  await page.mouse.move(b.x+b.width*.47,b.y+b.height*.52);
  await page.mouse.down();
  await page.mouse.move(b.x+b.width*.57,b.y+b.height*.56,{steps:3});
  await page.mouse.up();
  await page.waitForFunction(p=>window.__campus.camera.position.toArray().some((x,i)=>Math.abs(x-p[i])>.005),before,{timeout:45000});
  r.orbit={ms:ms(),before,after:await camera()};
  r.renderer=await page.evaluate(()=>({
   ...window.__startupProbe, serviceWorker:!!navigator.serviceWorker?.controller,
   contextLost:window.__campus.app.renderer.getContext().isContextLost(),
  }));
  assert(!r.renderer.loss&&!r.renderer.contextLost&&!r.events.some(e=>/crashed|closed|exited|disconnected/.test(e.name)));
  r.phase='complete';
 }catch(e){r.failure=String(e);r.browserConnected=browser?.isConnected()??false;r.pageClosed=page?.isClosed()??null;}
 finally{
  if(monitor){monitor.sample();r.processes=monitor.stop();}
  teardown=true;
  await server?.close().catch(()=>{});
  onOrigin=null;
  site.close();
  const seq=r.processes??[], use=(key,choose)=>seq.map(x=>x[key]).filter(Number.isFinite).reduce((a,b)=>a===null?b:choose(a,b),null);
  r.summary={sampleCount:seq.length,rssKiBPeak:use('rssKiB',Math.max),pssKiBPeak:use('pssKiB',Math.max),hostAvailableKiBMin:use('memAvailableKiB',Math.min),pssCompleteSamples:seq.filter(s=>s.pssKiB!==null).length};
  await writeFile(resolve(out,'trial-'+number+'.json'),JSON.stringify(r,null,2));
  console.log(JSON.stringify({number,arm,phase:r.phase,first:r.first,orbit:r.orbit?.ms,events:r.events,summary:r.summary,origin:{requests:r.origin.length,paths:new Set(r.origin.map(q=>q.path)).size,context:r.origin.filter(q=>q.path.endsWith('/context.glb')),workerRequests:r.workerRequests.length,bytes:r.origin.reduce((s,q)=>s+q.bytes,0)},faults:r.responses.filter(q=>q.status>=400).length,failed:r.failedRequests.length,hasSW:r.renderer?.serviceWorker,failure:r.failure}));
 }
 return r;
}
const arms=trials===2?['A','B','B','A']:['A'];
for(let i=0;i<arms.length;i++)results.push(await trial(i+1,arms[i]));
assert(results.every(r=>r.phase==='complete'),'see trial receipts; do not treat a timeout as a crash');
