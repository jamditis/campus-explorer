import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile, writeFile, mkdtemp, rm, mkdir} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {setTimeout as wait} from 'node:timers/promises';
import {launch} from './lib.mjs';

const tmp=await mkdtemp(join(tmpdir(),'campus-seen-'));
try {
 const sw=join(tmp,'sw.js');
 const input=await readFile(new URL('../../sw.js',import.meta.url),'utf8');
 // Production-style shell navigation and a hermetic origin.
 assert(input.includes("const BUILD = 'dev';") && input.includes('const SHELL = [];'));
 await writeFile(sw,input.replace("const BUILD = 'dev';","const BUILD = 'seen-fixture';").replace('const SHELL = [];',"const SHELL = ['index.html'];"));
 for(const f of ['patch-sw-origin-probe.mjs','patch-sw-seen-fill.mjs']){
  const job=spawnSync(process.execPath,[fileURLToPath(new URL(f,import.meta.url)),sw],{encoding:'utf8'});
  assert.equal(job.status,0,job.stderr);
 }
 const script=await readFile(sw);
 const seen=[], manifest='/models/main/manifest.json', model='/models/main/context.glb', hashed='/models/main/geo/aa22.bin', retry='/models/main/retry.glb';
 const shell='<title>offline seed fixture</title>';
 let version=1, failOnce=true;
 const server=createServer(async (req,res)=>{
  const path=new URL(req.url,'http://unused').pathname;
  const tag=req.headers['x-campus-probe-source'];
  const etag='"v'+version+'"';
  const send=(code,body,headers={})=>{res.writeHead(code,{'cache-control':'no-store',...headers});res.end(body);};
  if(path==='/sw.js')return send(200,script,{'content-type':'text/javascript'});
  if(path==='/'||path==='/index.html')return send(200,shell,{'content-type':'text/html'});
  if(path===manifest)return send(200,JSON.stringify({version}),{'content-type':'application/json'});
  if([model,hashed,retry].includes(path)){
   seen.push({path,tag,etag:req.headers['if-none-match']});
   if(tag==='sw-seen-model')await wait(500);
   if(path===retry&&failOnce){failOnce=false;return send(503,'temporary');}
   if(req.headers['if-none-match']===etag)return send(304,'',{etag});
   return send(200,path===hashed?'immutable':'model-'+version,{etag});
  }
  send(404,'no');
 });
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const base='http://127.0.0.1:'+server.address().port;
 const browser=await launch();
 try {
  const ctx=await browser.newContext();
  const a=await ctx.newPage(), b=await ctx.newPage();
  await a.goto(base);
  await a.evaluate(async()=>{await navigator.serviceWorker.register('/sw.js');await navigator.serviceWorker.ready;});
  await a.waitForFunction(()=>navigator.serviceWorker.controller);
  await b.goto(base);
  await b.waitForFunction(()=>navigator.serviceWorker.controller);
  const cached=(p,path)=>p.evaluate(async path=>Boolean(await caches.match(new URL(path,location.href),{cacheName:'models'})),path);
  const until=async (check,label)=>{
   for(let i=0;i<100;i++){if(await check())return;await wait(100);}
   throw Error('Waiting for '+label+': '+JSON.stringify(seen));
  };
  const waitCached=(p,path)=>until(()=>cached(p,path),path+' cache entry');
  const request=(p,path)=>p.evaluate(async path=>await (await fetch(path)).text(),path);
  const signal=(p,paths)=>p.evaluate(paths=>navigator.serviceWorker.controller.postMessage({type:'seen',urls:paths.map(x=>new URL(x,location.href).href)}),paths);
  assert.equal(JSON.parse(await request(a,manifest)).version,1);
  await Promise.all([signal(a,[model,hashed]),signal(b,[model,hashed])]);
  await waitCached(a,model);await waitCached(b,hashed);
  assert.equal(seen.filter(x=>x.path===model&&x.tag==='sw-seen-model').length,1,JSON.stringify(seen));
  assert.equal(seen.filter(x=>x.path===hashed&&x.tag==='sw-seen-model').length,1,JSON.stringify(seen));
  assert.equal(await request(b,model),'model-1');
  await until(()=>seen.some(x=>x.path===model&&x.tag==='sw-refresh'&&x.etag==='"v1"'),'conditional warm refresh');
  await ctx.setOffline(true);
  await b.reload();
  assert.equal(await b.title(),'offline seed fixture');
  assert.equal(await request(b,model),'model-1');
  assert.equal(await request(b,hashed),'immutable');
  assert.equal(JSON.parse(await request(b,manifest)).version,1);
  await ctx.setOffline(false);
  version=2;
  assert.equal(JSON.parse(await request(a,manifest)).version,2);
  assert.equal(await cached(a,model),false);
  assert.equal(await cached(a,hashed),true);
  assert.equal(await request(a,model),'model-2');
  await waitCached(a,model);
  await signal(a,[retry]);await wait(750);
  assert.equal(await cached(a,retry),false);
  await signal(b,[retry]);await waitCached(b,retry);
  assert.equal(seen.filter(x=>x.path===retry&&x.tag==='sw-seen-model').length,2);
  const evidence={twoTabSingleFill:true,warmConditionalRefresh:true,offlineShellAndAssets:true,changedManifestEvictsMutableOnly:true,failedFillRetried:true,seen};
  const out=process.env.CAMPUS_HEALTH_OUT??tmp;
  await mkdir(out,{recursive:true});await writeFile(join(out,'seen-fill-browser.json'),JSON.stringify(evidence,null,2));console.log(JSON.stringify(evidence));
 } catch (error) { console.error(JSON.stringify({seen,error:String(error)})); throw error; } finally {await browser.close();server.close();}
} finally {await rm(tmp,{recursive:true,force:true});}
