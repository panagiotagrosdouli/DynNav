import fs from 'node:fs';
import crypto from 'node:crypto';
import * as core from './plateau_search_core.mjs';
import {createPlanner} from '../code/optimal_grid_planner.mjs';
import {selectCertified} from '../code/certified_subset_selection.mjs';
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




function experiment(raw,prior,createPlanner,reconstruct,selectCertified){
 const eq=(x,y)=>{if(JSON.stringify(x)!==JSON.stringify(y))throw Error("identity mismatch");};
 function valid(m,s,t,d,q){if(q.status!=="found"||q.cost!==d||q.path.length!==d+1||q.path[0]!==s||q.path.at(-1)!==t||q.path.some((v,i)=>!m.g[v]||(i&&!m.nb(q.path[i-1]).includes(v))))throw Error("bad path");}
 const sites=[];let fullChecks=0,policyChecks=0,cappedChecks=0,testChecks=0;
 for(let i=0;i<2;i++){
  const m=reconstruct(raw[i],i?"orebro":"mit"),ref=prior.sites[i];eq(m.summary,ref.map);
  const pl=createPlanner(m.w,m.h,m.g,{landmarkStorage:"adaptive"}),groups=[];
  const cal=ref.calibration.map(q=>{eq(m.bfs(q.t).d[q.s],q.cost);return q;});
  for(const g of ref.groups){
   const forbidden=new Set(g.testQueries.flatMap(q=>[q.s,q.t]));if(cal.some(q=>forbidden.has(q.s)||forbidden.has(q.t)))throw Error("endpoint overlap");
   const matrix=g.pool.map(S=>cal.map(q=>{const a=pl.plan(q.s,q.t,{mode:"euclidean",landmarkIndices:S});valid(m,q.s,q.t,q.cost,a);fullChecks++;return a.expanded;}));
   const totals=matrix.map(row=>row.reduce((s,v)=>s+v,0));eq(totals,g.candidateCalibration.map(q=>q.expanded));
   const winner=totals.map((v,j)=>j).sort((a,b)=>totals[a]-totals[b]||a-b)[0];eq(winner,g.runs.full.index);
   const full={index:winner,objective:totals[winner],calls:g.pool.length*cal.length,work:totals.reduce((a,b)=>a+b,0)};
   const runs={};
   for(const name of ["gap","fusion","attention","random0"])for(const cap of [false,true]){
    const label=name+(cap?"_capped":"_whole");
    const a=selectCertified(g.pool.length,cal.length,g.order[name],(j,k,limit)=>{
     const q=cal[k],result=pl.plan(q.s,q.t,{mode:"euclidean",landmarkIndices:g.pool[j],expansionLimit:limit});
     if(result.status==="expansion_limit"){if(result.expanded!==limit||matrix[j][k]<=limit||result.path.length!==0||result.cost!==null)throw Error("cap prefix mismatch");cappedChecks++;}
     else {valid(m,q.s,q.t,q.cost,result);eq(result.expanded,matrix[j][k]);policyChecks++;}
     return result;
    },{cap,reorder:true});
    eq([a.index,a.objective],[full.index,full.objective]);
    for(const ev of a.events)if(ev.status==="pruned"&&(ev.lower>totals[ev.index]||totals[ev.index]<full.objective))throw Error("invalid certificate vs full");
    a.call_saving_pct=100*(1-a.calls/full.calls);a.work_saving_pct=100*(1-a.work/full.work);runs[label]=a;
   }
   const test=g.testQueries.map(q=>{const d=m.bfs(q.t).d[q.s];eq(d,q.cost);const a=pl.plan(q.s,q.t,{mode:"euclidean",landmarkIndices:g.pool[winner]});valid(m,q.s,q.t,d,a);testChecks++;return a.expanded;});
   eq(test,g.finalists[winner].rows);
   groups.push({k:g.k,full,runs,test_mean_expansions:test.reduce((a,b)=>a+b,0)/test.length,test_expansions:test,calibrationMatrix:matrix});
  }
  sites.push({site:ref.site,map:m.summary,groups});
 }
 return {status:"executed_isolated_js",fullChecks,policyChecks,cappedChecks,testChecks,sites,limitations:"Exact winner only within each previously exposed 32-subset pool and 24 calibration queries. Independent full evaluation verifies pruning; policy runs actually execute searches, no shared cache. Floors come from first exact A* candidate, not BFS or test data; BFS is separate audit. Retains all 16 tables in this main-based replay; no new storage claim. Work counts expanded nodes, not queue/feature overhead, CPU time or RSS. No new training, independent site, physical trials, native CLI or AAC reproduction."};
}
const pins=["e6dc6aaceb44eaca7b628e59cfff9646ef15205b","377161a5cec7cdb59786646d859eb4b49c02c2fa","bd13035653bf0644ed1802c18a4d4eb234a184df"];
const args=process.argv.slice(2);if(args.length!==3)throw Error('usage: node eval_certified_combinatorial_alt.mjs mit.log orebro.log ngco.json');
const data=args.map((file,i)=>{const b=fs.readFileSync(file);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('blob mismatch '+i);return b.toString('utf8');});
function regression(createPlanner,selectCertified){
 let cases=0,capChecks=0,selectorChecks=0;
 for(let mask=0;mask<512;mask++){
  const g=Array.from({length:9},(_,i)=>(mask>>i)&1),p=createPlanner(3,3,g,{landmarkCount:4});
  for(let s=0;s<9;s++)for(let t=0;t<9;t++){
   const full=p.plan(s,t,{mode:"euclidean"});cases++;
   for(const limit of new Set([0,Math.max(0,full.expanded-1),full.expanded])){
    const a=p.plan(s,t,{mode:"euclidean",expansionLimit:limit});
    if(limit<full.expanded){if(a.status!=="expansion_limit"||a.expanded!==limit||a.cost!==null||a.path.length)throw Error("cap semantics");}
    else if(JSON.stringify(a)!==JSON.stringify(full))throw Error("uncapped equivalence");
    capChecks++;
   }
  }
 }
 let seed=34128;const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
 for(let trial=0;trial<1000;trial++){
  const N=2+Math.floor(rand()*7),Q=1+Math.floor(rand()*5),floor=Array.from({length:Q},()=>1+Math.floor(rand()*4)),M=Array.from({length:N},()=>floor.map(x=>x+Math.floor(rand()*6)));
  const order=Array.from({length:N},(_,i)=>i);for(let j=N-1;j>0;j--){const k=Math.floor(rand()*(j+1));[order[j],order[k]]=[order[k],order[j]];}
  const totals=M.map(row=>row.reduce((s,v)=>s+v,0)),win=order.slice().sort((a,b)=>totals[a]-totals[b]||a-b)[0];
  for(const cap of [false,true])for(const reorder of [false,true]){
   const a=selectCertified(N,Q,order,(i,q,limit)=>M[i][q]>limit?{status:"expansion_limit",expanded:limit}:{status:"found",cost:floor[q]-1,expanded:M[i][q]},{cap,reorder});
   if(a.index!==win||a.objective!==totals[win]||a.work>totals.reduce((s,v)=>s+v,0))throw Error("selector mismatch");
   selectorChecks++;
  }
 }
 return {endpointCases:cases,capChecks,selectorChecks};
}
const report=experiment(data.slice(0,2),JSON.parse(data[2]),createPlanner,reconstruct,selectCertified);report.regression=regression(createPlanner,selectCertified);console.log(JSON.stringify(report,null,2));
