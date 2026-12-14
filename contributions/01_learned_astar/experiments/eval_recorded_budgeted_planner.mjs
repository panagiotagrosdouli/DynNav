import fs from 'node:fs';
import crypto from 'node:crypto';
import {grid} from './plateau_search_core.mjs';
import {createPlanner} from '../code/optimal_grid_planner.mjs';
import {makeGridBranchBounds,selectGlobal,indices} from '../code/global_certified_landmarks.mjs';
import {createBudgetedCertifiedPlanner} from '../code/budgeted_certified_planner.mjs';
function reconstruct(raw,kind){
  if(kind==='json')return grid(raw);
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
  return grid(JSON.stringify({map:scans}));
 }
function study(data,budget=150000){
 const prior=JSON.parse(data[2]),sites=[];
 for(let i=0;i<2;i++){
  const m=reconstruct(data[i],i?'orebro':'mit'),ref=prior.sites[i],cal=ref.calibration;
  if(JSON.stringify(m.summary)!==JSON.stringify(ref.map))throw Error('map identity mismatch');
  const pl=createPlanner(m.w,m.h,m.g,{landmarkCount:16,landmarkStorage:'adaptive'}),n=pl.landmarkIds.length;
  if(n!==16)throw Error('expected 16 landmarks');
  const b=makeGridBranchBounds(m.w,m.h,m.g,pl.landmarkIds,cal);
  if(cal.some((q,j)=>q.cost!==b.costs[j]))throw Error('calibration cost mismatch');
  const generous=makeGridBranchBounds(m.w,m.h,m.g,pl.landmarkIds,cal,{storage:'budgeted',sharedMaxBytes:6291456});
  const min=generous.storageStats().shared.minimumBytes,cap=min+16384;
  const compressed=makeGridBranchBounds(m.w,m.h,m.g,pl.landmarkIds,cal,{storage:'budgeted',sharedMaxBytes:cap});
  let boundChecks=0;
  // Separate table audit from selection so cache warm-up cannot affect the reported search.
  for(let mask=0;mask<65536;mask++)for(let q=0;q<cal.length;q++){if(b.lowerBound(mask,q)!==compressed.lowerBound(mask,q))throw Error('bound discrepancy');boundChecks++;}
  const groups=[];
  for(const g of ref.groups){
   const forbidden=new Set(g.testQueries.flatMap(q=>[q.s,q.t]));
   if(cal.some(q=>forbidden.has(q.s)||forbidden.has(q.t)))throw Error('endpoint overlap');
   const expected=g.runs.full.expanded;
   if(expected!==g.candidateCalibration[g.runs.full.index].expanded)throw Error('invalid reference');
   const evaluate=(mask,q,limit)=>pl.plan(cal[q].s,cal[q].t,{mode:'euclidean',landmarkIndices:indices(mask),expansionLimit:limit});
   const dense=selectGlobal({n,k:g.k,costs:b.costs,lowerBound:b.lowerBound,evaluate,tiePruning:true,expansionBudget:budget});
   const integrated=createBudgetedCertifiedPlanner(m.w,m.h,m.g,cal,{landmarkCount:16,subsetSize:g.k,sharedMaxBytes:cap,expansionBudget:budget});
   const r=integrated.selection;
   if(JSON.stringify(r)!==JSON.stringify(dense)||r.work>budget||r.certified&&r.best.objective>expected||r.globalLowerBound>expected||integrated.storageStats().shared.peakTypedBytes>cap)throw Error('selector or budget mismatch');
   const heldout=[];
   const fullIndices=Array.from({length:16},(_,i)=>i);
   for(const q of g.testQueries){
    const d=m.bfs(q.t).d[q.s];if(d!==q.cost)throw Error('pinned query cost mismatch');
    const methods={integrated:integrated.plan(q.s,q.t),fullALT:pl.plan(q.s,q.t,{mode:'euclidean',landmarkIndices:fullIndices})};
    if(r.best)methods.incumbentDiagnostic=pl.plan(q.s,q.t,{mode:'euclidean',landmarkIndices:r.best.indices});
    for(const a of Object.values(methods))if(a.status!=='found'||a.cost!==d||a.path.length!==d+1||a.path[0]!==q.s||a.path.at(-1)!==q.t||a.path.some((v,j)=>!m.g[v]||j&&!m.nb(a.path[j-1]).includes(v)))throw Error('invalid heldout route');
    heldout.push({s:q.s,t:q.t,cost:d,...Object.fromEntries(Object.entries(methods).map(([m,a])=>[m,a.expanded]))});
   }
   const means=Object.fromEntries(Object.keys(heldout[0]).filter(k=>!['s','t','cost'].includes(k)).map(k=>[k,heldout.reduce((s,q)=>s+q[k],0)/heldout.length]));
   groups.push({k:g.k,finitePoolObjective:expected,finitePoolTestMean:g.runs.full.mean_test_expansions,selection:r,fallback:integrated.fallback,landmarkBytes:integrated.landmarkBytes,denseBytes:b.stats.boundTableBytes,storage:integrated.storageStats(),means,heldout});
  }
  sites.push({site:ref.site,map:m.summary,calibrationCount:cal.length,cap,min,boundChecks,groups});
 }
 return {status:'executed_recorded_grid_isolated_js',budget,sites};
}
const args=process.argv.slice(2);if(args.length!==3&&args.length!==4)throw Error('usage: node eval_recorded_budgeted_planner.mjs MIT.log orebro.log ngco.json [budget]');
const budget=args[3]===undefined?150000:Number(args[3]);if(!Number.isSafeInteger(budget)||budget<0)throw Error('invalid budget');
const pins=["e6dc6aaceb44eaca7b628e59cfff9646ef15205b","377161a5cec7cdb59786646d859eb4b49c02c2fa","bd13035653bf0644ed1802c18a4d4eb234a184df"];
const data=args.slice(0,3).map((file,i)=>{const b=fs.readFileSync(file);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('blob mismatch '+i);return b.toString('utf8');});
console.log(JSON.stringify(study(data,budget),null,2));
