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
const [root] = process.argv.slice(2);
const routeName=process.env.CAMPUS_AB_ROUTE||'plain';
assert.ok(['plain','focus'].includes(routeName));
const suffix=routeName==='focus'?'#v=1&m=orbit&c=38.3,147.5,-192.0&t=26.8,151.3,-198.1&d=2026-09-22T10:20':'';
const output=process.env.CAMPUS_AB_SHOTS;
await mkdir(output,{recursive:true});
const src=async path=>readFile(resolve(root,path),'utf8');
const patch=(s,from,to)=>{
  assert.equal(s.split(from).length,2,'Missing or ambiguous instrumentation anchor: '+from);
  return s.replace(from,to);
};
let app=await src('app.js'),stockThree=await src('vendor/three.module.js');
app=patch(app,"    app.look.update(mode === 'orbit' ? controls.target : null, settle || (dirty > 0 && !swayFrame));",`    const trace=globalThis.__ceTiming.frame===null ? (globalThis.__ceTiming.frame={updateStart:performance.now(),programCalls:0,programMs:0}) : null;
    app.look.update(mode === 'orbit' ? controls.target : null, settle || (dirty > 0 && !swayFrame));
    if(trace)trace.renderStart=performance.now();`);
app=patch(app,'    app.look.render(changed);',`    if(trace)globalThis.__ceTiming.active=trace;
    try { app.look.render(changed); }
    finally { if(trace){
      trace.renderEnd=performance.now();globalThis.__ceTiming.active=null;
      const gl=renderer.getContext(), w=gl.drawingBufferWidth,h=gl.drawingBufferHeight, pixels=new Uint8Array(w*h*4);
      gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
      trace.framebufferEnd=performance.now();
      let hash=2166136261, variation=0;
      for(let i=0;i<pixels.length;i++){hash=Math.imul(hash^pixels[i],16777619);if(i>=4&&pixels[i]!==pixels[i-4])variation++;}
      trace.framebuffer={w,h,hash:hash>>>0,variation};
    } }`);
let tracedThree=patch(stockThree,'\t\t\tprojectObject( scene, camera, 0, _this.sortObjects );',`            const campusFrame=globalThis.__ceTiming?.active;
            if(campusFrame)campusFrame.projectStart=performance.now();
            projectObject( scene, camera, 0, _this.sortObjects );
            if(campusFrame)campusFrame.projectEnd=performance.now();`);
tracedThree=patch(tracedThree,'\t\t\tshadowMap.render( shadowsArray, scene, camera );',`            if(campusFrame)campusFrame.shadowStart=performance.now();
            shadowMap.render( shadowsArray, scene, camera );
            if(campusFrame)campusFrame.shadowEnd=performance.now();`);
tracedThree=patch(tracedThree,'\t\t\t\trenderScene( currentRenderList, scene, camera );',`              if(campusFrame)campusFrame.submitStart=performance.now();
              renderScene( currentRenderList, scene, camera );
              if(campusFrame)campusFrame.submitEnd=performance.now();`);
tracedThree=patch(tracedThree,'\t\t\tconst program = setProgram( camera, scene, geometry, material, object );',`            const campusProgramTrace=globalThis.__ceTiming?.active;
            const at=campusProgramTrace?performance.now():0;
            const program = setProgram( camera, scene, geometry, material, object );
            if (campusProgramTrace) { campusProgramTrace.programCalls++; campusProgramTrace.programMs+=performance.now()-at; }`);
const bucketHelper = '\nfunction campusProgramBucket() {\n' +
  '  const t = globalThis.__ceTiming;\n' +
  '  if (t?.active) return t.programDetail.firstDraw;\n' +
  '  if (t && !t.frame?.renderEnd) return t.programDetail.beforeFirstDraw;\n' +
  '  return null;\n}\n' +
  'function campusProgramRecord(bucket, name, start) {\n' +
  '  if (bucket) { const row = bucket[name] ??= {count:0, ms:0}; row.count++; row.ms += performance.now() - start; }\n}\n';
const timedStatement=(anchor,label,indent)=>{
  const body=anchor.trim();
  return indent+'{\n'+indent+'  const bucket=campusProgramBucket(), at=bucket?performance.now():0;\n'+indent+'  '+body+'\n'+indent+"  campusProgramRecord(bucket, '"+label+"', at);\n"+indent+'}';
};
let detailedThree = bucketHelper + tracedThree;
detailedThree = patch(detailedThree,'\tfunction onFirstUse( self ) {',
  '\tfunction onFirstUse( self ) {\n\t\tconst firstUseBucket=campusProgramBucket(), firstUseAt=firstUseBucket?performance.now():0;');
detailedThree = patch(detailedThree,'\t\tcachedAttributes = fetchAttributeLocations( gl, program );',
  "\t\tcachedAttributes = fetchAttributeLocations( gl, program );\n\t\tcampusProgramRecord(firstUseBucket, 'firstUseReflectionAndDiagnostics', firstUseAt);");
for (const [statement,label,indent] of [
  ['program = new WebGLProgram( renderer, cacheKey, parameters, bindingStates );','newProgram','\t\t\t'],
  ['program = programCache.acquireProgram( parameters, programCacheKey );','cacheAcquire','\t\t\t\t'],
]) {
  const anchor=indent+statement;
  detailedThree=patch(detailedThree,anchor,timedStatement(anchor,label,indent));
}
const useAnchor='\t\t\tif ( state.useProgram( program.program ) ) {';
detailedThree=patch(detailedThree,useAnchor,
  '\t\t\tconst useBucket=campusProgramBucket(), useAt=useBucket?performance.now():0;\n'+
  '\t\t\tconst programChanged=state.useProgram( program.program );\n'+
  "\t\t\tcampusProgramRecord(useBucket, programChanged ? 'useProgramChanged' : 'useProgramUnchanged', useAt);\n"+
  '\t\t\tif ( programChanged ) {');
const uploadAnchor='\t\t\t\tWebGLUniforms.upload( _gl, getUniformList( materialProperties ), m_uniforms, textures );';
assert.equal(detailedThree.split(uploadAnchor).length,3,'Expected two upload sites');
detailedThree=detailedThree.split(uploadAnchor).join(timedStatement(uploadAnchor,'uniformAndTextureUpload','\t\t\t\t'));
// Cache acquisition includes newProgram when the cache misses; those two timings overlap.
const linesBefore = [
  ['const programLog = gl.getProgramInfoLog( program ).trim();', 'programInfoLog', '\t\t\t'],
  ['const vertexLog = gl.getShaderInfoLog( glVertexShader ).trim();', 'vertexInfoLog', '\t\t\t'],
  ['const fragmentLog = gl.getShaderInfoLog( glFragmentShader ).trim();', 'fragmentInfoLog', '\t\t\t'],
  ['cachedUniforms = new WebGLUniforms( gl, program );', 'uniformReflection', '\t\t'],
  ['cachedAttributes = fetchAttributeLocations( gl, program );', 'attributeReflection', '\t\t'],
];
for (const [line,label,indent] of linesBefore) {
  const anchor = indent+line;
  detailedThree=patch(detailedThree,anchor,
    indent+'const '+label+'At=firstUseBucket?performance.now():0;\n'+anchor+'\n'+
    indent+"campusProgramRecord(firstUseBucket, '"+label+"', "+label+"At);");
}
const linkStatusLine='\t\t\tif ( gl.getProgramParameter( program, gl.LINK_STATUS ) === false ) {';
detailedThree=patch(detailedThree,linkStatusLine,
  '\t\t\tconst linkAt=firstUseBucket?performance.now():0;\n'+
  '\t\t\tconst linkSucceeded=gl.getProgramParameter( program, gl.LINK_STATUS );\n'+
  "\t\t\tcampusProgramRecord(firstUseBucket, 'linkStatus', linkAt);\n"+
  '\t\t\tif ( linkSucceeded === false ) {');
const firstUseLine='\t\tconst firstUseBucket=campusProgramBucket(), firstUseAt=firstUseBucket?performance.now():0;';
detailedThree=patch(detailedThree,firstUseLine,firstUseLine+'\n'+
  '\t\tif (firstUseBucket) {\n'+
  '\t\t\tconst ids=firstUseBucket.uniqueFirstUseProgramIds ??= [];\n'+
  '\t\t\tif (!ids.includes(self.id)) ids.push(self.id);\n'+
  '\t\t}\n');
const readyLine='\t\t\tprogramReady = gl.getProgramParameter( program, COMPLETION_STATUS_KHR );';
detailedThree=patch(detailedThree,readyLine,
  '\t\t\tconst pollBucket=campusProgramBucket(), pollAt=pollBucket?performance.now():0;\n'+readyLine+'\n'+
  "\t\t\tcampusProgramRecord(pollBucket, programReady?'parallelPollReady':'parallelPollNotReady', pollAt);");
const vertexCreate='\tconst glVertexShader = WebGLShader( gl, gl.VERTEX_SHADER, vertexGlsl );';
detailedThree=patch(detailedThree,vertexCreate,
  '\tconst stats = globalThis.__ceVertexPool;\n'+
  '\tif(stats) stats.gl ??= gl;\n'+
  '\tconst pool = stats?.gl === gl ? stats : null;\n'+
  '\tpool?.seen.add(vertexGlsl);\n'+
  '\tif(pool) pool.requests++;\n'+
  '\tlet glVertexShader=pool?.enabled ? pool.shaders.get(vertexGlsl) : undefined;\n'+
  '\tif(glVertexShader) { pool.hits++; }\n'+
  '\telse {\n'+
  '\t  glVertexShader=WebGLShader( gl, gl.VERTEX_SHADER, vertexGlsl );\n'+
  '\t  if(pool?.enabled && pool.shaders.size<32) { pool.shaders.set(vertexGlsl,glVertexShader); pool.kept.add(glVertexShader); }\n'+
  '\t}\n');
const vertexDelete='\t\tgl.deleteShader( glVertexShader );';
detailedThree=patch(detailedThree,vertexDelete,
  '\t\tif(!globalThis.__ceVertexPool?.kept.has(glVertexShader)) gl.deleteShader( glVertexShader );');
// The retained pool lives only in one fresh test page; context teardown owns its cleanup.
const world=withStartupTrace(await src('viewer/world.js'));
const site=await serve(resolve(root));
async function probe(pooled,trial){
 const profiled=true;
 let browser,page;
 const rec={pooled,profiled,trial,routeName,phase:'navigation',failures:[],http:[],hits:{}};
 try {
  browser=await launch();
  page=await (await browser.newContext({viewport:{width:800,height:500}})).newPage();
  page.on('crash',()=>rec.failures.push('renderer crash'));
  page.on('pageerror',e=>rec.failures.push(e.message));
  page.on('requestfailed',r=>{if(r.failure()?.errorText!=='net::ERR_ABORTED')rec.http.push([r.url(),r.failure()?.errorText]);});
  page.on('response',r=>{if(r.status()>=400)rec.http.push([r.url(),r.status()]);});
  await page.addInitScript(pooled=>{
   window.__ceTiming={frame:null,active:null,lost:[],restored:[],programDetail:{beforeFirstDraw:{},firstDraw:{}},warm:{enabled:pooled,errors:[],durations:[]},longTasks:[]};
   try { new PerformanceObserver(l=>{for(const e of l.getEntries())if(window.__ceTiming.longTasks.length<500)window.__ceTiming.longTasks.push({start:e.startTime,ms:e.duration});}).observe({type:'longtask',buffered:true}); } catch {}
   window.__ceStartupTrace=[];
   window.__ceVertexPool={enabled:pooled,seen:new Set(),shaders:new Map(),kept:new WeakSet(),requests:0,hits:0};
   document.addEventListener('webglcontextlost',()=>window.__ceTiming.lost.push(performance.now()),true);
   document.addEventListener('webglcontextrestored',()=>window.__ceTiming.restored.push(performance.now()),true);
  },pooled);
  for(const [pattern,key,body] of [['**/app.js*','app',app],['**/viewer/world.js*','world',world],['**/vendor/three.module.js*','three',profiled?detailedThree:stockThree]]){
   await page.route(pattern,async r=>{rec.hits[key]=(rec.hits[key]||0)+1;await r.fulfill({status:200,contentType:'application/javascript',body});});
  }
  await page.goto(site.url+suffix,{waitUntil:'domcontentloaded',timeout:50000});
  rec.phase='first usable frame';
  await page.waitForFunction(()=>Boolean(window.__ceTiming?.frame?.framebuffer||window.__ceTiming?.lost.length),null,{timeout:150000,polling:100});
  await page.waitForSelector('#load',{state:'hidden',timeout:90000});
  rec.first=await page.evaluate(()=>{
    const {app:a,camera}=window.__campus,g=a.renderer.getContext(),p=new Uint8Array(4),readStart=performance.now();
    g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,p);
    return {readStart,readEnd:performance.now(),pos:camera.position.toArray(),parallelShaderCompile:a.renderer.extensions.has('KHR_parallel_shader_compile'),shaderDiagnostics:a.renderer.debug.checkShaderErrors,triangles:a.renderer.info.render.triangles,drawCalls:a.renderer.info.render.calls,lost:g.isContextLost(),profile:a.world.profile,frame:window.__ceTiming.frame,programDetail:window.__ceTiming.programDetail,pool:{requests:window.__ceVertexPool.requests,unique:window.__ceVertexPool.seen.size,hits:window.__ceVertexPool.hits,retained:window.__ceVertexPool.shaders.size}};
  });
  assert.deepEqual(rec.hits,{app:1,world:1,three:1});
  assert.ok(rec.first.triangles&&rec.first.profile==='lite'&&!rec.first.lost);
  assert.ok(rec.first.frame.framebuffer.variation>0);
  assert.ok(rec.first.pool.requests>=rec.first.pool.unique&&rec.first.pool.retained<=32);
  if(profiled){
    assert.ok(rec.first.frame.submitEnd&&rec.first.frame.programCalls>0);
    const {beforeFirstDraw,firstDraw}=rec.first.programDetail;
    assert.ok(Object.keys(beforeFirstDraw).length>0&&Object.keys(firstDraw).length>0);
  }
  rec.phase='orbit';
  const box=await page.locator('#canvas').boundingBox();
  assert.ok(box);
  const x=box.x+box.width/2,y=box.y+box.height/2,t=Date.now();
  await page.mouse.move(x,y);await page.mouse.down();await page.mouse.move(x+72,y+18,{steps:3});await page.mouse.up();
  await page.waitForFunction(pos=>{const {app:a,camera}=window.__campus;return !a.renderer.getContext().isContextLost()&&camera.position.toArray().some((v,i)=>Math.abs(v-pos[i])>.05);},rec.first.pos,{timeout:45000});
  rec.orbitMs=Date.now()-t;
  rec.phase='complete';
 }catch(e){rec.error=String(e);}
 finally{
  if(page&&!page.isClosed()){
   let timer;
   rec.witness=await Promise.race([page.evaluate(()=>{const a=window.__campus?.app;return {events:(({warm,...t})=>t)(window.__ceTiming),contextLost:a?.renderer.getContext().isContextLost(),trace:window.__ceStartupTrace?.slice(0,200),programs:a?.renderer.info.programs?.length};}).catch(e=>String(e)),new Promise(res=>{timer=setTimeout(()=>res('final snapshot timed out'),5000);})]);
   clearTimeout(timer);
  }
  await browser?.close();
  const data=JSON.stringify(rec);
  await writeFile(resolve(output,`trace-${trial}.json`),data);
  console.log(data);
 }
 return rec.phase==='complete';
}
try {
 const results=[]; for(const [i,warm] of [false,true,true,false].entries())results.push(await probe(warm,1+i));
 if(results.some(x=>!x))process.exitCode=1;
}finally{site.close();}
