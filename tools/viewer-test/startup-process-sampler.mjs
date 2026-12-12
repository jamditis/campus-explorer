import { readdirSync, readFileSync } from 'node:fs';
import { performance } from 'node:perf_hooks';

function read(path){try{return readFileSync(path,'utf8');}catch(e){if(['ENOENT','ESRCH','EACCES','EPERM','EINVAL','ENOTDIR'].includes(e.code))return null;throw e;}}
function statInfo(pid){
 const s=read('/proc/'+pid+'/stat');if(!s)return null;const a=s.slice(s.lastIndexOf(')')+2).split(' ');
 return {pid, ppid:Number(a[1]), state:a[0], startTick:a[19]};
}
function kind(pid,root){
 if(pid===root)return 'browser';
 const c=read('/proc/'+pid+'/cmdline')??'';
 const t=c.split('\0').find(x=>x.startsWith('--type='))?.slice(7)??'other';
 return ['renderer','gpu-process','utility','zygote','broker'].includes(t)?t:'other';
}
const kb=(t,key)=>{const m=t?.match(new RegExp('^'+key+':\\s+(\\d+) kB$','m'));return m?Number(m[1]):null;};
export function sampler(browserPid,{intervalMs=500,clock=()=>performance.now()}={}){
 if(!Number.isInteger(browserPid)||browserPid<1||!Number.isFinite(intervalMs)||intervalMs<100)throw Error('invalid process or interval');
 const start=clock(), startTick=statInfo(browserPid)?.startTick, samples=[];
 function sample(){
  const index=new Map();
  for(const d of readdirSync('/proc'))if(/^\d+$/.test(d)){const p=statInfo(Number(d));if(p)index.set(p.pid,p);}
  const live=index.get(browserPid);
  const alive=!!live&&live.startTick===startTick&&!['Z','X'].includes(live.state);
  const tree=new Set(alive?[browserPid]:[]);
  let again=true; while(again){again=false;for(const {pid,ppid} of index.values())if(tree.has(ppid)&&!tree.has(pid)){tree.add(pid);again=true;}}
  const rows=[...tree].flatMap(pid=>{
   const prev=index.get(pid);if(!prev||['Z','X'].includes(prev.state))return [];
   const status=read('/proc/'+pid+'/status'),rollup=read('/proc/'+pid+'/smaps_rollup');
   const now=statInfo(pid);if(now?.startTick!==prev.startTick||!now||['Z','X'].includes(now.state))return [];
   return [{pid,kind:kind(pid,browserPid),rssKiB:kb(status,'VmRSS'),pssKiB:kb(rollup,'Pss')}];
  });
  const aggregate=key=>rows.length&&rows.every(r=>r[key]!==null)?rows.reduce((s,r)=>s+r[key],0):null;
  const rec={ms:Math.round(clock()-start),browserAlive:alive,rssKiB:aggregate('rssKiB'),pssKiB:aggregate('pssKiB'),memAvailableKiB:kb(read('/proc/meminfo'),'MemAvailable'),rows};
  samples.push(rec);return rec;
 }
 sample(); const timer=setInterval(sample,intervalMs).unref();
 return {sample,stop(){clearInterval(timer);return samples;}};
}

