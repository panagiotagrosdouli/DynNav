import fs from 'node:fs';
import crypto from 'node:crypto';
import {grid} from './plateau_search_core.mjs';
import {createPlanner} from '../code/optimal_grid_planner.mjs';
import {indices} from '../code/global_certified_landmarks.mjs';
import {makeCombinedBounds} from '../code/off_path_bounds.mjs';
import {createAnytimeSelector} from '../code/anytime_certified_selector.mjs';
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




function runCurve(opts,budgets){
 let lookups=0;const floor=opts.lowerBound;
 const s=createAnytimeSelector({...opts,lowerBound:(m,q)=>{lookups++;return floor(m,q);}}),curve=[];
 let pre=s.snapshot();
 for(const budget of budgets){
  const v=s.advance(budget);
  if(v.work>budget||v.globalLowerBound<pre.globalLowerBound||v.best&&pre.best&&v.best.objective>pre.best.objective||v.certified&&(!v.best||v.globalLowerBound!==v.best.objective||v.unresolvedCandidates!==0))throw Error('invalid budget curve');
  curve.push({budget,...v,boundLookups:lookups});pre=v;
 }
 return curve;
}
function study(data){
 const prior=JSON.parse(data[2]),prev=JSON.parse(data[3]),sites=[];
 for(let i=0;i<2;i++){
  const m=reconstruct(data[i],i?'orebro':'mit'),ref=prior.sites[i],cal=ref.calibration,g=ref.groups.find(g=>g.k===8),old=prev.sites[i].groups.find(g=>g.k===8).final;
  if(JSON.stringify(m.summary)!==JSON.stringify(ref.map))throw Error('map identity');
  const pl=createPlanner(m.w,m.h,m.g,{landmarkCount:16,landmarkStorage:'adaptive'}),b=makeCombinedBounds(m.w,m.h,m.g,pl.landmarkIds,cal);
  if(cal.some((q,j)=>q.cost!==b.costs[j]))throw Error('calibration cost');
  const warmMask=old.best.mask,opts={n:16,k:8,costs:b.costs,warmMask,startSearch:(mask,q)=>pl.startPlan(cal[q].s,cal[q].t,{mode:'euclidean',landmarkIndices:indices(mask)})};
  const budgets=i?[150000,600000,1200000,3000000,6000000,9000000]:[150000,600000,1200000,3000000,6000000];
  const runs={original:runCurve({...opts,lowerBound:b.original.lowerBound},budgets),combined:runCurve({...opts,lowerBound:b.lowerBound},budgets)};
  const x=runs.original.at(-1),y=runs.combined.at(-1);
  if(x.warmObjective!==old.best.objective||y.warmObjective!==old.best.objective)throw Error('warm reevaluation');
  if(x.certified&&y.certified&&JSON.stringify(x.best)!==JSON.stringify(y.best))throw Error('certified disagreement');
  if(old.certified&&[x,y].some(v=>v.best.objective<old.best.objective||v.certified&&JSON.stringify(v.best)!==JSON.stringify(old.best)))throw Error('prior certificate disagreement');
  const rows=[],forbidden=new Set(cal.flatMap(q=>[q.s,q.t]));
  for(const q of g.testQueries){
   if(forbidden.has(q.s)||forbidden.has(q.t))throw Error('split overlap');
   const d=m.bfs(q.t).d[q.s];if(d!==q.cost)throw Error('BFS cost');
   const methods={original:pl.plan(q.s,q.t,{mode:'euclidean',landmarkIndices:x.best.indices}),combined:pl.plan(q.s,q.t,{mode:'euclidean',landmarkIndices:y.best.indices}),priorPool:pl.plan(q.s,q.t,{mode:'euclidean',landmarkIndices:g.pool[g.runs.full.index]}),full:pl.plan(q.s,q.t,{mode:'euclidean'}),manhattan:pl.plan(q.s,q.t,{mode:'euclidean',landmarkIndices:[]})};
   for(const a of Object.values(methods))if(a.status!=='found'||a.cost!==d||a.path.length!==d+1||a.path[0]!==q.s||a.path.at(-1)!==q.t||a.path.some((v,j)=>!m.g[v]||j&&!m.nb(a.path[j-1]).includes(v)))throw Error('invalid route');
   rows.push({s:q.s,t:q.t,cost:d,...Object.fromEntries(Object.entries(methods).map(([m,v])=>[m,v.expanded]))});
  }
  const means=Object.fromEntries(['original','combined','priorPool','full','manhattan'].map(name=>[name,rows.reduce((s,q)=>s+q[name],0)/rows.length]));
  sites.push({site:ref.site,map:m.summary,warmMask,warmObjective:old.best.objective,budgets,runs,means,heldout:rows,storage:{original:b.original.storageStats(),off:b.off.storageStats()},preprocessing:{original:b.original.stats,off:b.off.stats}});
 }
 return {status:'recorded_controlled_bound_ablation_isolated_js',sites};
}
const args=process.argv.slice(2);if(args.length!==4)throw Error('usage: MIT.log orebro.log ngco.json recorded_off_path.json');const pins=["e6dc6aaceb44eaca7b628e59cfff9646ef15205b","377161a5cec7cdb59786646d859eb4b49c02c2fa","bd13035653bf0644ed1802c18a4d4eb234a184df","adb85711461faa4c8dbcf24d26f483be5153dd9a"];
const data=args.map((file,i)=>{const b=fs.readFileSync(file);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('blob mismatch');return b.toString('utf8');});console.log(JSON.stringify(study(data),null,2));
