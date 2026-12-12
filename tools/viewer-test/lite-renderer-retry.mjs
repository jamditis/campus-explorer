import assert from 'node:assert/strict';
import { mkdir,readFile,writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { launch,serve } from './lib.mjs';

const root=resolve(process.argv[2]);
const output=process.env.CAMPUS_HEALTH_OUT;
await mkdir(output,{recursive:true});
const original=await readFile(resolve(root,'app.js'),'utf8');
const anchor="    frames++; app.emit('drawn');";
assert.equal(original.split(anchor).length,2);
const observed=original.replace(anchor,`
    if (!window.__ceHealth.frame && renderer.info.render.triangles>100) {
      const gl=renderer.getContext(), w=gl.drawingBufferWidth,h=gl.drawingBufferHeight;
      const pixels=new Uint8Array(w*h*4);
      gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
      let varying=0;for(let i=4;i<pixels.length;i++) if(pixels[i]!==pixels[i-4]) varying++;
      window.__ceHealth.frame={ms:performance.now(),triangles:renderer.info.render.triangles,varying,tiles:app.world.viewState(),lost:gl.isContextLost()};
    }
`+anchor);

const site=await serve(root);
const cases=['init-no-webgl'];
const results=[];
async function trial(name){
 const r={name,phase:'launch',errors:[],http:[],events:[],assertion:null};
 let browser,page,closing=false;
 try{
  browser=await launch();
  browser.on('disconnected',()=>{if(!closing)r.events.push('unexpected-browser-disconnect');});
  page=await (await browser.newContext({viewport:{width:800,height:500},serviceWorkers:'block'})).newPage();
  page.on('crash',()=>r.events.push('renderer-crash'));
  page.on('close',()=>{if(!closing)r.events.push('unexpected-page-close');});
  page.on('pageerror',e=>r.errors.push(e.message));
  page.on('requestfailed',req=>{if(req.failure()?.errorText!=='net::ERR_ABORTED')r.http.push([new URL(req.url()).pathname,req.failure()?.errorText]);});
  page.on('response',res=>{if(res.status()>=400)r.http.push([new URL(res.url()).pathname,res.status()]);});
  await page.addInitScript(name=>{
   window.__ceHealth={frame:null,loss:0,restore:0,long:[],denied:0,stall:null};
   document.addEventListener('webglcontextlost',()=>window.__ceHealth.loss++,true);
   document.addEventListener('webglcontextrestored',()=>window.__ceHealth.restore++,true);
   try{new PerformanceObserver(l=>{for(const e of l.getEntries()) if(window.__ceHealth.long.length<200)window.__ceHealth.long.push([e.startTime,e.duration]);}).observe({type:'longtask',buffered:true});}catch{}
   if(name==='init-no-webgl' && sessionStorage.getItem('test-webgl-retry')!=='1'){
    const get=HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext=function(kind,...args){
     if(this.id==='canvas'&&/webgl/i.test(kind)){window.__ceHealth.denied++;return null;}
     return get.call(this,kind,...args);
    };
   }
   if(name==='responsive-after-long-task'){
    addEventListener('DOMContentLoaded',()=>setTimeout(()=>{
     const start=performance.now();while(performance.now()-start<850){}
     window.__ceHealth.stall=[start,performance.now()];
    },20),{once:true});
   }
  },name);
  await page.route('**/app.js',p=>p.fulfill({status:200,contentType:'application/javascript',body:observed}));
  if(name==='manifest-unavailable')await page.route('**/models/main/manifest.json',p=>p.fulfill({status:503,contentType:'text/plain',body:'Temporary fixture failure'}));
  r.phase='navigate';
  await page.goto(site.url,{waitUntil:'domcontentloaded',timeout:45000});
  const visibleError=()=>page.evaluate(()=>{const el=document.querySelector('#error');return {shown:!el.hidden,title:document.querySelector('#error-title').textContent,text:document.querySelector('#error-text').textContent};});
  if(name==='init-no-webgl'){
   r.phase='inspect no-WebGL path';
   await page.waitForFunction(()=>window.__ceHealth.denied>0,null,{timeout:15000});
   await page.waitForSelector('#error',{state:'visible',timeout:10000});
   r.visibleError=await visibleError();
   assert.match(r.visibleError.text,/couldn’t start WebGL/);
   assert.equal(await page.evaluate(()=>document.activeElement.id),'retry');
   assert(r.errors.some(x=>/context|webgl/i.test(x)),JSON.stringify(r.errors));
   assert(!(await page.evaluate(()=>Boolean(window.__campus))));
   await page.evaluate(()=>sessionStorage.setItem('test-webgl-retry','1'));
   r.phase='click retry and render the same URL';
   await Promise.all([page.waitForEvent('domcontentloaded',{timeout:50000}),page.locator('#retry').click()]);
   assert.equal(page.url(),site.url);
   await page.waitForFunction(()=>Boolean(window.__ceHealth.frame),null,{timeout:150000,polling:100});
   await page.waitForSelector('#load',{state:'hidden',timeout:55000});
   r.recoveredFrame=await page.evaluate(()=>window.__ceHealth.frame);
   assert(r.recoveredFrame.varying>100&&!r.recoveredFrame.lost&&r.recoveredFrame.tiles.ready);
   const b=await page.locator('#canvas').boundingBox();
   assert(b);
   const pose=await page.evaluate(()=>window.__campus.camera.position.toArray());
   await page.mouse.move(b.x+b.width*.47,b.y+b.height*.52);
   await page.mouse.down();
   await page.mouse.move(b.x+b.width*.57,b.y+b.height*.56,{steps:3});
   await page.mouse.up();
   await page.waitForFunction(p=>window.__campus.camera.position.toArray().some((x,i)=>Math.abs(x-p[i])>.005),pose,{timeout:45000});
   r.recoveredOrbit=await page.evaluate(()=>window.__campus.camera.position.toArray());
   assert(!(await visibleError()).shown);
  } else if(name==='manifest-unavailable'){
   r.phase='inspect unavailable manifest';
   await page.waitForSelector('#error',{state:'visible',timeout:15000});
   r.visibleError=await visibleError();
   assert(r.http.some(([path,status])=>path.endsWith('/manifest.json')&&status===503));
  } else {
   r.phase='first actual frame';
   await page.waitForFunction(()=>Boolean(window.__ceHealth.frame),null,{timeout:150000,polling:100});
   await page.waitForSelector('#load',{state:'hidden',timeout:55000});
   r.frame=await page.evaluate(()=>window.__ceHealth.frame);
   assert(r.frame.varying>100&&!r.frame.lost&&r.frame.tiles.ready);
   r.phase='actual orbit';
   const camera=()=>page.evaluate(()=>window.__campus.camera.position.toArray());
   const p=await camera(),b=await page.locator('#canvas').boundingBox();
   assert(b);
   await page.mouse.move(b.x+b.width*.47,b.y+b.height*.52);
   await page.mouse.down();
   await page.mouse.move(b.x+b.width*.57,b.y+b.height*.56,{steps:3});
   await page.mouse.up();
   await page.waitForFunction(p=>window.__campus.camera.position.toArray().some((x,i)=>Math.abs(x-p[i])>.005),p,{timeout:45000});
   r.orbit={initial:p,after:await camera()};
   if(name==='responsive-after-long-task'){
    await page.waitForFunction(()=>window.__ceHealth.long.some(x=>x[1]>=800)&&window.__ceHealth.stall!==null,null,{timeout:10000});
   }else{
    r.phase='loss in this test tab';
    r.lossFixture=await page.evaluate(()=>{
     const gl=window.__campus.app.renderer.getContext(),x=gl.getExtension('WEBGL_lose_context');
     if(!x)return 'unsupported';
     x.loseContext();
     return 'triggered';
    });
    if(r.lossFixture==='triggered'){
     await page.waitForSelector('#error',{state:'visible',timeout:15000});
     r.visibleError=await visibleError();
     assert.equal(await page.evaluate(()=>window.__ceHealth.loss),1);
     assert(await page.evaluate(()=>window.__campus.app.renderer.getContext().isContextLost()));
    }
   }
  }
  r.phase='liveness';
  r.liveness={connected:browser.isConnected(),pageOpen:!page.isClosed(),dom:await page.evaluate(()=>Boolean(document.querySelector('#canvas')))};
  assert(Object.values(r.liveness).every(Boolean));
  r.health=await page.evaluate(()=>window.__ceHealth);
  r.phase='complete';
 } catch(e){r.assertion=String(e);r.liveness={connected:browser?.isConnected()??false,pageOpen:!!page&&!page.isClosed()};}
 finally{closing=true;await browser?.close().catch(()=>{});}
 console.log(JSON.stringify(r));
 await writeFile(resolve(output,name+'.json'),JSON.stringify(r,null,2)+'\n');
 return r;
}
try{for(const name of cases)results.push(await trial(name));}finally{await site.close();}
assert(results.every(r=>r.assertion===null), results.filter(r=>r.assertion).map(r=>r.name).join(', '));
