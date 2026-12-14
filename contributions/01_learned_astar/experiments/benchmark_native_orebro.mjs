import fs from 'node:fs';
import os from 'node:os';
import { performance } from 'node:perf_hooks';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { createPlanner } from '../code/optimal_grid_planner.mjs';

const methods=['classic','euclidean','intel_eager','intel_lazy','mit_eager','mit_lazy'];
const expected=[[17056,0],[15342,0],[15861,38242],[15861,17908],[15569,38287],[15569,18913]];
const [file,worker]=process.argv.slice(2);
if(!file|| (worker&&!methods.includes(worker)))throw Error('usage: node benchmark_native_orebro.mjs fixture.json [method]');
const now=()=>performance.now();
function fnv(bytes){let h=2166136261;for(let x of bytes)h=Math.imul(h^x,16777619)>>>0;return h.toString(16).padStart(8,'0');}
function decode(){const f=JSON.parse(fs.readFileSync(file,'utf8')),g=new Uint8Array(f.w*f.h);let n=0,shift=0,v=0,i=0;
 for(let b of Buffer.from(f.runs,'base64')){n+=(b&127)*2**shift;if(b&128){shift+=7;continue;}if(i+n>g.length)throw Error('RLE overflow');g.fill(v,i,i+n);i+=n;v^=1;n=shift=0;}
 const wb=Buffer.from(f.weights,'base64'),tb=Buffer.from(f.tasks,'base64');
 if(i!==g.length||shift||f.w!==235||f.h!==264||fnv(g)!=='d8376719'||fnv(wb)!=='f8400bde'||fnv(tb)!=='350f3fb6'||wb.length!==2688||tb.length!==576)throw Error('fixture fingerprint');
 const rankers=Array.from({length:2},(_,j)=>{const a=Array.from({length:12},(_,k)=>Array.from({length:13},(_,l)=>wb.readDoubleLE(8*(j*168+k*13+l)))),b=Array.from({length:12},(_,k)=>wb.readDoubleLE(8*(j*168+156+k)));return x=>a.reduce((s,row,k)=>s+b[k]*Math.tanh(row[12]+x.reduce((t,v,l)=>t+v*row[l],0)),0);});
 const tasks=Array.from({length:96},(_,k)=>[tb.readUInt16LE(k*6),tb.readUInt16LE(k*6+2),tb.readUInt16LE(k*6+4)]);return {w:f.w,h:f.h,g,rankers,tasks,sha256:{grid:createHash('sha256').update(g).digest('hex'),weights:createHash('sha256').update(wb).digest('hex'),tasks:createHash('sha256').update(tb).digest('hex')}};}
const begin=now(),data=decode(),decode_ms=now()-begin;const {w,h,g,tasks,rankers}=data;
const prep=now(),planner=createPlanner(w,h,g,{landmarkCount:16}),landmark_ms=now()-prep;
function plan(name,s,t){const mode=name.includes('_')?name.split('_')[1]:name;return planner.plan(s,t,{mode,predict:name.startsWith('intel')?rankers[0]:name.startsWith('mit')?rankers[1]:null});}
function neighbors(u){const x=u%w,y=Math.floor(u/w);return [[x-1,y],[x+1,y],[x,y-1],[x,y+1]].filter(([a,b])=>a>=0&&a<w&&b>=0&&b<h&&g[b*w+a]).map(([a,b])=>b*w+a);}
function bfs(s,t){const d=new Int32Array(g.length).fill(-1),q=[s];d[s]=0;for(let i=0;i<q.length;i++){let u=q[i];if(u===t)return d[u];for(let v of neighbors(u))if(d[v]<0){d[v]=d[u]+1;q.push(v);}}return -1;}
function verify(q,s,t,c){if(q.status!=='found'||q.cost!==c||q.path.length!==c+1||q.path[0]!==s||q.path.at(-1)!==t||q.path.some((v,i)=>!g[v]||(i&&!neighbors(q.path[i-1]).includes(v))))throw Error('invalid path');}
function batch(name,timed){let expansions=0,calls=0,wall=0;const times=[],cpu=process.cpuUsage();for(const [s,t,c] of tasks){let start=now(),q=plan(name,s,t),elapsed=now()-start;if(timed){times.push(elapsed);wall+=elapsed;}if(timed){if(q.status!=='found'||q.cost!==c)throw Error('timed cost');}else verify(q,s,t,c);expansions+=q.expanded;calls+=q.calls;}const used=process.cpuUsage(cpu);const exp=expected[methods.indexOf(name)];if(expansions!==exp[0]||calls!==exp[1])throw Error('retained checksum mismatch '+name);return {wall_ms:wall,cpu_ms:(used.user+used.system)/1000,times,expansions,calls};}
function quantile(a,p){let x=[...a].sort((a,b)=>a-b);return x[Math.ceil(p*x.length)-1];}
if(worker){let [s,t,c]=tasks[0],start=now(),q=plan(worker,s,t),first_query_ms=now()-start;verify(q,s,t,c);batch(worker,false);console.log(JSON.stringify({method:worker,decode_ms,landmark_ms,first_query_ms,max_rss_kib:process.resourceUsage().maxRSS,landmark_bytes:planner.metadata.landmarkBytes}));}
else{for(let [s,t,c] of tasks)if(bfs(s,t)!==c)throw Error('independent BFS mismatch');for(let name of methods){batch(name,false);batch(name,false);}let seed=20261217;const random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};const rounds=[];
 for(let r=0;r<7;r++){const order=[...methods];for(let j=order.length-1;j>0;j--){let i=Math.floor(random()*(j+1));[order[i],order[j]]=[order[j],order[i]];}const batches={};for(let name of order)batches[name]=batch(name,true);rounds.push({order,batches});}
 const memory=methods.map(name=>{const r=spawnSync(process.execPath,[fileURLToPath(import.meta.url),file,name],{encoding:'utf8'});if(r.status!==0)throw Error(r.stderr||'memory worker failed');return JSON.parse(r.stdout);});
 const summary=methods.map(name=>{const batches=rounds.map(r=>r.batches[name]),latencies=batches.flatMap(b=>b.times),wall=quantile(batches.map(b=>b.wall_ms),.5),cpu=quantile(batches.map(b=>b.cpu_ms),.5),m=memory.find(x=>x.method===name);return {method:name,median_batch_wall_ms:wall,wall_ms_per_query:wall/tasks.length,p95_query_wall_ms:quantile(latencies,.95),median_batch_cpu_ms:cpu,amortized_ms_per_query_Q96:(wall+m.decode_ms+m.landmark_ms)/tasks.length,...m};});
 console.log(JSON.stringify({status:'executed_native_derived_map_benchmark',environment:{node:process.version,platform:process.platform,arch:process.arch,cpu:os.cpus()[0]?.model,logical_cpus:os.cpus().length,available_parallelism:os.availableParallelism(),total_memory_bytes:os.totalmem()},fixture_sha256:data.sha256,queries:tasks.length,methods:methods.length,measured_searches:7*tasks.length*methods.length,validation_and_warmup_searches:2*tasks.length*methods.length,worker_searches:methods.length*(tasks.length+1),summary,rounds,scope:'Native shared container; derived map and weights transferred with fingerprints, all retained expansion/call checksums and independent BFS matched. Wall timing brackets planner only; CPU batch includes loop/check overhead. RSS is whole fresh process peak, not incremental planner memory. Worker startup time excluded; decode includes fixture and both models; no raw map reconstruction, affinity or thermal control. Exposed Örebro tasks, descriptive timing, not confirmatory.'},null,2));}
