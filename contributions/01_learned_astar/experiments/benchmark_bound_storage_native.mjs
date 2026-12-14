import {makeRescueTable} from '../code/global_certified_landmarks.mjs';
import {performance} from 'node:perf_hooks';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {cpus,platform,arch,totalmem} from 'node:os';
import {fileURLToPath} from 'node:url';
const modes=['dense32','adaptive','sparse','auto'],cases=[['constant',4,4],['sparse8',8,40],['medium128',128,6],['dense2048',2048,80]],K=16,Q=24,L=1024;
function rng(s){return ()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s;};}
function dense(k,hist,floor){const all=(1<<k)-1,t=new Uint32Array(1<<k);for(const [m,v] of hist)t[m]=v;for(let bit=1;bit<=all;bit<<=1)for(let m=0;m<=all;m++)if(m&bit)t[m]+=t[m^bit];return {stats:{payloadBytes:t.byteLength,cacheBytes:0},get:m=>Math.max(floor,t[all^m])};}
function build(mode,k,hist,floor){return mode==='dense32'?dense(k,hist,floor):makeRescueTable(k,hist,floor,{storage:mode,cacheEntries:64});}
function worker(mode,id){
 const [name,count,max]=cases[id],random=rng(182001+id*71),input=[];
 for(let q=0;q<Q;q++){const h=new Map();while(h.size<count){const m=random()>>>16;h.set(m,1+(random()>>>16)%max);}input.push(h);}
 const masks=new Uint16Array(Q*L);for(let i=0;i<masks.length;i++)masks[i]=i%4===0?(i%16):random()>>>16;
 const out=new Uint32Array(masks.length);
 for(let j=0;j<3;j++){const t=build(mode,8,new Map([[0,100],[7,10]]),80);for(let m=0;m<256;m++)t.get(m);}
 global.gc();const before=process.memoryUsage(),cpu=process.cpuUsage(),start=performance.now();
 const tables=input.map(h=>build(mode,K,h,80)),built=performance.now();
 for(let q=0;q<Q;q++)for(let i=0;i<L;i++){const j=q*L+i;out[j]=tables[q].get(masks[j]);}
 const end=performance.now(),used=process.cpuUsage(cpu);global.gc();const after=process.memoryUsage();
 const bytes=tables.reduce((s,t)=>s+t.stats.payloadBytes+t.stats.cacheBytes,0),digest=createHash('sha256').update(out).digest('hex');
 return {name,mode,bytes,digest,buildMs:built-start,lookupMs:end-built,cpuMs:(used.user+used.system)/1000,arrayBufferDelta:after.arrayBuffers-before.arrayBuffers,rssBefore:before.rss,rssAfter:after.rss,peakRssKiB:process.resourceUsage().maxRSS,scanPairs:tables.reduce((s,t)=>s+(t.stats.scannedPairs??0),0)};
}
function main(){const repeats=Number(process.argv[2]??5);if(!Number.isInteger(repeats)||repeats<1||repeats>30)throw Error('invalid repeats');const rows=[];for(let id=0;id<cases.length;id++)for(let r=0;r<repeats;r++)for(let m=0;m<modes.length;m++){const mode=modes[(m+r)%modes.length],child=spawnSync(process.execPath,['--expose-gc',fileURLToPath(import.meta.url),'--worker',mode,String(id)],{encoding:'utf8'});if(child.status!==0)throw Error(child.stderr);rows.push({repeat:r,...JSON.parse(child.stdout)});}for(const [name] of cases)if(new Set(rows.filter(r=>r.name===name).map(r=>r.digest)).size!==1)throw Error('backend mismatch');const s=makeRescueTable.toString();let h=2166136261;for(let i=0;i<s.length;i++)h=Math.imul(h^s.charCodeAt(i),16777619)>>>0;return {status:'executed_native_node_storage_microbenchmark',node:process.version,platform:platform(),arch:arch(),cpu:cpus()[0]?.model,logicalCpus:cpus().length,hostMemory:totalmem(),sourceLength:s.length,sourceFNV:h,K,Q,L,repeats,rows};}
console.log(JSON.stringify(process.argv[2]==='--worker'?worker(process.argv[3],Number(process.argv[4])):main()));
