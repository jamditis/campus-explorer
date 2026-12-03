// ws303: cast a ray A->B (model coords from argv: ax ay az bx by bz) (model frame -> glTF (x, z, -y)) against every triangle of a tile; list hits by mesh/material.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(process.argv[2]);
const g=process.argv.slice(3).map(Number); const A=[g[0],g[2],-g[1]], B=[g[3],g[5],-g[4]]; const D=B.map((v,i)=>v-A[i]); const L=Math.hypot(...D); const d=D.map(v=>v/L);
const sub=(a,b)=>a.map((v,i)=>v-b[i]), cr=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]], dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
function mul(m,p){return [m[0]*p[0]+m[4]*p[1]+m[8]*p[2]+m[12],m[1]*p[0]+m[5]*p[1]+m[9]*p[2]+m[13],m[2]*p[0]+m[6]*p[1]+m[10]*p[2]+m[14]];}
const hits=[];
for (const node of doc.getRoot().listNodes()) { const mesh=node.getMesh(); if(!mesh) continue; const M=node.getWorldMatrix();
  if (node.listChildren().length && 0) continue;
  for (const prim of mesh.listPrimitives()) { const pos=prim.getAttribute('POSITION'); if(!pos) continue; const idx=prim.getIndices(); const n=idx?idx.getCount():pos.getCount();
    const P=i=>mul(M,pos.getElement(idx?idx.getScalar(i):i,[]));
    for(let t=0;t<n;t+=3){const a=P(t),b=P(t+1),c=P(t+2);const e1=sub(b,a),e2=sub(c,a),p=cr(d,e2),det=dot(e1,p);if(Math.abs(det)<1e-9)continue;const s=sub(A,a),u=dot(s,p)/det;if(u<0||u>1)continue;const q=cr(s,e1),v=dot(d,q)/det;if(v<0||u+v>1)continue;const tt=dot(e2,q)/det;if(tt>0&&tt<L)hits.push([+tt.toFixed(2),mesh.getName(),prim.getMaterial()?.getName()]);}
  }
}
console.log(process.argv[2].split('/').pop(), 'hits', hits.length, JSON.stringify(hits.sort((x,y)=>x[0]-y[0]).slice(0,10)));
