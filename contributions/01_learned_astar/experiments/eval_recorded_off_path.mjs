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



function study(data){
 const prior=JSON.parse(data[2]),prev=JSON.parse(data[3]),sites=[];
 for(let i=0;i<2;i++){
  const m=reconstruct(data[i],i?'orebro':'mit'),ref=prior.sites[i],cal=ref.calibration;
  if(JSON.stringify(m.summary)!==JSON.stringify(ref.map))throw Error('map identity');
  const pl=createPlanner(m.w,m.h,m.g,{landmarkCount:16,landmarkStorage:'adaptive'}),b=makeCombinedBounds(m.w,m.h,m.g,pl.landmarkIds,cal);
  if(cal.some((q,j)=>q.cost!==b.costs[j]))throw Error('calibration cost');
  const groups=[];
  for(const g of ref.groups){
   const old=prev.sites[i].groups.find(x=>x.k===g.k).curve.at(-1),warmMask=old.best.mask,opts={n:16,k:g.k,costs:b.costs,lowerBound:b.lowerBound,warmMask,startSearch:(mask,q)=>pl.startPlan(cal[q].s,cal[q].t,{mode:'euclidean',landmarkIndices:indices(mask)})};
   let curve=[],final=old;
   if(g.k===8){
    const s=createAnytimeSelector(opts);let pre=s.snapshot();
    for(const budget of [150000,600000,1200000,3000000]){
     const v=s.advance(budget);if(v.work>budget||v.globalLowerBound<pre.globalLowerBound||v.best&&pre.best&&v.best.objective>pre.best.objective)throw Error('nonmonotone curve');curve.push({budget,...v});pre=v;
    }
    final=curve.at(-1);if(final.warmObjective!==old.best.objective)throw Error('warm reevaluation');
   }
   const selected=final.best.indices,rows=[];
   const calEndpoints=new Set(cal.flatMap(q=>[q.s,q.t]));
   for(const q of g.testQueries){
    if(calEndpoints.has(q.s)||calEndpoints.has(q.t))throw Error('split overlap');
    const d=m.bfs(q.t).d[q.s];if(d!==q.cost)throw Error('BFS cost');
    const methods={subset:pl.plan(q.s,q.t,{mode:'euclidean',landmarkIndices:selected}),priorPool:pl.plan(q.s,q.t,{mode:'euclidean',landmarkIndices:g.pool[g.runs.full.index]}),full:pl.plan(q.s,q.t,{mode:'euclidean'}),manhattan:pl.plan(q.s,q.t,{mode:'euclidean',landmarkIndices:[]})};
    for(const a of Object.values(methods))if(a.status!=='found'||a.cost!==d||a.path.length!==d+1||a.path[0]!==q.s||a.path.at(-1)!==q.t||a.path.some((v,j)=>!m.g[v]||j&&!m.nb(a.path[j-1]).includes(v)))throw Error('invalid route');
    rows.push({s:q.s,t:q.t,cost:d,...Object.fromEntries(Object.entries(methods).map(([m,v])=>[m,v.expanded]))});
   }
   const means=Object.fromEntries(['subset','priorPool','full','manhattan'].map(name=>[name,rows.reduce((s,q)=>s+q[name],0)/rows.length]));
   groups.push({k:g.k,previous:old,final,curve,means,heldout:rows});
  }
  sites.push({site:ref.site,map:m.summary,storage:{original:b.original.storageStats(),off:b.off.storageStats()},groups});
 }
 return {status:'recorded_off_path_certification_isolated_js',sites};
}
const args=process.argv.slice(2);if(args.length!==4)throw Error('usage: MIT.log orebro.log ngco.json recorded_persistent.json');const pins=["e6dc6aaceb44eaca7b628e59cfff9646ef15205b","377161a5cec7cdb59786646d859eb4b49c02c2fa","bd13035653bf0644ed1802c18a4d4eb234a184df","deed34ad0372a388cebaad651ec0084e34bcb0e8"];
const data=args.map((file,i)=>{const b=fs.readFileSync(file);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('blob mismatch');return b.toString('utf8');});console.log(JSON.stringify(study(data),null,2));
