import fs from 'node:fs';
import crypto from 'node:crypto';
import {grid} from './plateau_search_core.mjs';
import {createPlanner} from '../code/optimal_grid_planner.mjs';
import {makeGridBranchBounds,indices} from '../code/global_certified_landmarks.mjs';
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
 const prior=JSON.parse(data[2]),sites=[];
 for(let i=0;i<2;i++){
  const m=reconstruct(data[i],i?'orebro':'mit'),ref=prior.sites[i],cal=ref.calibration;
  if(JSON.stringify(m.summary)!==JSON.stringify(ref.map))throw Error('map identity');
  const pl=createPlanner(m.w,m.h,m.g,{landmarkCount:16,landmarkStorage:'adaptive'}),b=makeGridBranchBounds(m.w,m.h,m.g,pl.landmarkIds,cal,{storage:'budgeted',sharedMaxBytes:32768});
  if(cal.some((q,j)=>q.cost!==b.costs[j]))throw Error('calibration cost');
  const groups=[];
  for(const g of ref.groups){
   const warmMask=g.pool[g.runs.full.index].reduce((s,i)=>s|(1<<i),0),opts={n:16,k:g.k,costs:b.costs,lowerBound:b.lowerBound,startSearch:(mask,q)=>pl.startPlan(cal[q].s,cal[q].t,{mode:'euclidean',landmarkIndices:indices(mask)})},runs={};
   for(const name of ['cold','warm']){
    const s=createAnytimeSelector({...opts,warmMask:name==='warm'?warmMask:null}),curve=[];let prev=s.snapshot();
    for(const budget of [150000,300000,600000]){
     const v=s.advance(budget);if(v.work>budget||v.globalLowerBound<prev.globalLowerBound||v.best&&prev.best&&v.best.objective>prev.best.objective)throw Error('invalid curve');curve.push({budget,...v});prev=v;
    }
    if(name==='warm'&&prev.warmObjective!==g.runs.full.expanded)throw Error('warm reevaluation mismatch');
    runs[name]=curve;
   }
   groups.push({k:g.k,warmMask,priorObjective:g.runs.full.expanded,runs});
  }
  sites.push({site:ref.site,map:m.summary,storage:b.storageStats().shared,groups});
 }
 return {status:'recorded_anytime_isolated_js',sites};
}
const args=process.argv.slice(2);if(args.length!==3)throw Error('usage: MIT.log orebro.log ngco.json');const pins=["e6dc6aaceb44eaca7b628e59cfff9646ef15205b","377161a5cec7cdb59786646d859eb4b49c02c2fa","bd13035653bf0644ed1802c18a4d4eb234a184df"];
const data=args.map((file,i)=>{const b=fs.readFileSync(file);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('blob mismatch');return b.toString('utf8');});console.log(JSON.stringify(study(data),null,2));
