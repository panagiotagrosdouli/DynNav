import fs from 'node:fs';
import crypto from 'node:crypto';
import * as core from './plateau_search_core.mjs';
import {createPlanner} from '../code/optimal_grid_planner.mjs';
import {makeGridBranchBounds,selectGlobal,indices} from '../code/global_certified_landmarks.mjs';
 function reconstruct(raw,kind){
  if(kind==='json')return core.grid(raw);
  const scans={};let count=0,used=0;
  for(const line of raw.split(/\r?\n/)){
   if(kind==='mit'&&!line.startsWith('ROBOTLASER1 ')||kind==='orebro'&&!line.startsWith('FLASER '))continue;
   const a=line.trim().split(/\s+/),n=Number(a[kind==='mit'?8:1]),offset=kind==='mit'?9:2;
   if(n!==(kind==='mit'?361:181))throw Error('scan size');
   if(kind==='mit'&&(Math.abs(Number(a[2])+Math.PI/2)>1e-5||Math.abs(Number(a[3])-Math.PI)>1e-5||Math.abs(Number(a[4])-Math.PI/360)>1e-5))throw Error('scan geometry');
   const range=a.slice(offset,offset+n).map(Number),rem=kind==='mit'?Number(a[offset+n]):0,pos=offset+n+(kind==='mit'?1+rem:0);
   if(!Number.isInteger(rem)||rem<0||a.length<pos+6)throw Error('pose fields');
   const [x,y,theta]=a.slice(pos,pos+3).map(Number);
   if(![x,y,theta,...range].every(Number.isFinite))throw Error('nonfinite');
   if(count++%(kind==='mit'?3:1)===0)scans[used++]={x,y,theta,range};
  }
  if(count!==(kind==='mit'?1988:237))throw Error('scan count');
  return core.grid(JSON.stringify({map:scans}));
 }





const args=process.argv.slice(2);
if(args.length!==4)throw Error('usage: node eval_global_certified_landmarks.mjs mit.log orebro.log ngco.json expansion-budget-or-infinity');
const budget=args[3]==='infinity'?Infinity:Number(args[3]);
if(!(budget===Infinity||Number.isSafeInteger(budget)&&budget>=0))throw Error('invalid budget');
const pins=['e6dc6aaceb44eaca7b628e59cfff9646ef15205b','377161a5cec7cdb59786646d859eb4b49c02c2fa','bd13035653bf0644ed1802c18a4d4eb234a184df'];
const data=args.slice(0,3).map((file,i)=>{const b=fs.readFileSync(file);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('blob mismatch '+i);return b.toString('utf8');});
const prior=JSON.parse(data[2]),sites=[];
for(let i=0;i<2;i++){
 const m=reconstruct(data[i],i?'orebro':'mit'),ref=prior.sites[i];
 if(JSON.stringify(m.summary)!==JSON.stringify(ref.map))throw Error('map identity mismatch');
 const pl=createPlanner(m.w,m.h,m.g,{landmarkStorage:'adaptive'}),n=pl.landmarkIds.length;
 if(n!==16)throw Error('expected 16 landmarks');
 const cal=ref.calibration,b=makeGridBranchBounds(m.w,m.h,m.g,pl.landmarkIds,cal);
 if(cal.some((q,j)=>q.cost!==b.costs[j]))throw Error('calibration cost mismatch');
 const groups=[];
 for(const g of ref.groups){
  const forbidden=new Set(g.testQueries.flatMap(q=>[q.s,q.t]));
  if(cal.some(q=>forbidden.has(q.s)||forbidden.has(q.t)))throw Error('calibration/test endpoint overlap');
  const evaluate=(mask,j,limit)=>pl.plan(cal[j].s,cal[j].t,{mode:'euclidean',landmarkIndices:indices(mask),expansionLimit:limit});
  const order=Array.from({length:n},(_,i)=>i);
  const gapScores=order.map(l=>cal.reduce((v,q)=>v+(pl.landmarkFeatures(q.s,q.t)[l]?.[0]??0),0));
  const gapOrder=order.slice().sort((a,b)=>gapScores[b]-gapScores[a]||a-b);
  const runs={};
  for(const [name,ord] of [['index',order],['gap',gapOrder]]){
   const r=selectGlobal({n,k:g.k,costs:b.costs,lowerBound:b.lowerBound,evaluate,order:ord,expansionBudget:budget});
   if(!Number.isSafeInteger(g.runs.full.expanded)||g.runs.full.expanded!==g.candidateCalibration[g.runs.full.index].expanded)throw Error('invalid pinned finite-pool reference');
   if(r.certified&&r.best.objective>g.runs.full.expanded)throw Error('global worse than finite pool');
   if(r.best){
    const rows=g.testQueries.map(q=>{const a=pl.plan(q.s,q.t,{mode:'euclidean',landmarkIndices:r.best.indices});const d=m.bfs(q.t).d[q.s];if(a.status!=='found'||a.cost!==d||a.path.length!==d+1||a.path[0]!==q.s||a.path.at(-1)!==q.t||a.path.some((v,j)=>!m.g[v]||(j&&!m.nb(a.path[j-1]).includes(v))))throw Error('invalid held-out route');return a.expanded;});
    r.testMeanExpansions=rows.reduce((a,b)=>a+b,0)/rows.length;r.testExpansions=rows;
   }
   runs[name]=r;
  }
  if(runs.index.certified&&runs.gap.certified&&(runs.index.best.mask!==runs.gap.best.mask||runs.index.best.objective!==runs.gap.best.objective))throw Error('certified policy disagreement');
  groups.push({k:g.k,runs});
 }
 sites.push({site:ref.site,map:m.summary,preprocessing:b.stats,groups});
}
console.log(JSON.stringify({status:'executed_native_cli',expansionBudget:budget===Infinity?'infinity':budget,sites,limitations:'Calibration BFS and subset-zeta preprocessing are reported separately and excluded from A* budget. Full 16-table memory retained; no new model training. Held-out tasks from the previous study, not independent sites. No native timing or RSS claim.'},null,2));
