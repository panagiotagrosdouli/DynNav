import {makeRescueTable} from '../code/global_certified_landmarks.mjs';
import {performance} from 'node:perf_hooks';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {cpus} from 'node:os';
const modes=['adaptive','sparse0','sparse64','auto'];
const specs=[
 [12,8,256,.25],[12,64,2048,.5],[12,256,512,0],[12,1024,4096,.25],
 [16,8,1024,.25],[16,64,4096,.5],[16,256,256,0],[16,1024,2048,.25],
 [16,2048,1024,0],[16,16,8192,.75],[12,32,8192,.75],[16,512,8192,.5],
 [12,24,1024,0],[12,192,4096,.5],[12,768,1024,.75],[16,12,512,.5],
 [16,96,8192,.25],[16,384,2048,.75],[16,1536,256,0],[16,3072,4096,.25]];
const Q=8,trainCount=12;
function rng(s){return ()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s;};}
function features(id,mode){const [k,c,l,h]=specs[id];const sparse=mode.startsWith('sparse');return [1,Q*c/1000,Q*l/1000,sparse?0:Q*k*2**(k-1)/1e6,sparse?Q*c*l*(1-h)/1e6:0,sparse?Q*c*l*h/1e6:0];}
function worker(id,mode){const [k,c,l,hot]=specs[id],random=rng(731009+id*173),input=[],masks=[];for(let q=0;q<Q;q++){const h=new Map();while(h.size<c)h.set((random()>>>16)&((1<<k)-1),20+(random()>>>16)%30);input.push(h);const m=new Uint16Array(l);for(let i=0;i<l;i++)m[i]=random()/2**32<hot?i%8:(random()>>>16)&((1<<k)-1);masks.push(m);}
 const options={storage:mode.startsWith('sparse')?'sparse':mode,cacheEntries:mode==='sparse0'?0:64},out=new Uint32Array(Q*l);
 for(let j=0;j<3;j++){const t=makeRescueTable(8,new Map([[0,100],[7,10]]),80,options);for(let m=0;m<256;m++)t.get(m);}
 global.gc();const cpu=process.cpuUsage(),start=performance.now(),tables=input.map(h=>makeRescueTable(k,h,80,options)),built=performance.now();for(let q=0;q<Q;q++)for(let i=0;i<l;i++)out[q*l+i]=tables[q].get(masks[q][i]);const end=performance.now(),used=process.cpuUsage(cpu);
 return {id,mode,build:built-start,lookup:end-built,total:end-start,cpu:(used.user+used.system)/1000,bytes:tables.reduce((s,t)=>s+t.stats.payloadBytes+t.stats.cacheBytes,0),peakRssKiB:process.resourceUsage().maxRSS,digest:createHash('sha256').update(out).digest('hex')};}
function median(a){return a.slice().sort((x,y)=>x-y)[Math.floor(a.length/2)];}
function fit(rows,mode){const data=rows.filter(r=>r.mode===mode).map(r=>({x:features(r.id,mode),y:r.total})),w=Array(6).fill(0);for(let epoch=0;epoch<300;epoch++)for(let j=0;j<w.length;j++){let a=0,b=1e-8;for(const {x,y} of data){const other=x.reduce((s,v,i)=>s+(i===j?0:v*w[i]),0);a+=x[j]*(y-other);b+=x[j]*x[j];}w[j]=Math.max(0,a/b);}return w;}
function predict(id,mode,w){return features(id,mode).reduce((s,v,i)=>s+v*w[i],0);}
function main(){const repeats=Number(process.argv[2]??3);if(!Number.isInteger(repeats)||repeats<1||repeats>20)throw Error('repeats');const rows=[];for(let id=0;id<specs.length;id++)for(let r=0;r<repeats;r++)for(let j=0;j<modes.length;j++){const mode=modes[(j+r)%modes.length],child=spawnSync(process.execPath,['--expose-gc',fileURLToPath(import.meta.url),'--worker',String(id),mode],{encoding:'utf8'});if(child.status!==0)throw Error(child.stderr);rows.push({...JSON.parse(child.stdout),repeat:r});}
 const aggregate=specs.flatMap((_,id)=>{const rr=rows.filter(r=>r.id===id);if(new Set(rr.map(r=>r.digest)).size!==1)throw Error('digest mismatch');return modes.map(mode=>{const a=rr.filter(r=>r.mode===mode);return {id,mode,total:median(a.map(r=>r.total)),build:median(a.map(r=>r.build)),lookup:median(a.map(r=>r.lookup)),cpu:median(a.map(r=>r.cpu)),bytes:a[0].bytes,peakRssKiB:median(a.map(r=>r.peakRssKiB)),digest:a[0].digest};});});
 const alternatives=modes.slice(0,3),weights=Object.fromEntries(alternatives.map(m=>[m,fit(aggregate.filter(r=>r.id<trainCount),m)]));const tests=[];for(let id=trainCount;id<specs.length;id++){const a=aggregate.filter(r=>r.id===id),predictions=Object.fromEntries(alternatives.map(m=>[m,predict(id,m,weights[m])])),selected=alternatives.slice().sort((a,b)=>predictions[a]-predictions[b])[0],oracle=a.filter(r=>alternatives.includes(r.mode)).sort((a,b)=>a.total-b.total)[0].mode;tests.push({id,spec:specs[id],predictions,selected,oracle,rows:a});}
 const names=[...modes,'learned','oracle'],summary=Object.fromEntries(names.map(name=>{const rr=tests.map(t=>t.rows.find(r=>r.mode===(name==='learned'?t.selected:name==='oracle'?t.oracle:name)));return [name,{total:rr.reduce((s,r)=>s+r.total,0),bytes:rr.reduce((s,r)=>s+r.bytes,0),wins:rr.filter((r,i)=>r.mode===tests[i].oracle).length}];}));const src=makeRescueTable.toString();let fnv=2166136261;for(let i=0;i<src.length;i++)fnv=Math.imul(fnv^src.charCodeAt(i),16777619)>>>0;return {node:process.version,cpu:cpus()[0]?.model,sourceLength:src.length,sourceFNV:fnv,repeats,Q,trainCount,specs,weights,aggregate,tests,summary,rows};}
console.log(JSON.stringify(process.argv[2]==='--worker'?worker(Number(process.argv[3]),process.argv[4]):main()));
