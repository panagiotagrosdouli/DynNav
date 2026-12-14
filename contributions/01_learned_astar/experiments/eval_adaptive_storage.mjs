import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import * as core from './plateau_search_core.mjs';
import {createPlanner} from '../code/optimal_grid_planner.mjs';
function experiment(raw,prior,core,createPlanner){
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

 const sites=[];
 const {weights,mean,scale}=prior.training;
 const score=x=>x.reduce((s,v,j)=>s+weights[j]*(v-mean[j])/scale[j],0);
 for(let i=0;i<2;i++){
  const m=reconstruct(raw[i],i?'orebro':'mit'),ref=prior.tests[i];assert.deepEqual(m.summary,ref.map);
  const b=createPlanner(m.w,m.h,m.g),n=createPlanner(m.w,m.h,m.g,{landmarkStorage:'adaptive'});
  assert.deepEqual(b.landmarkIds,n.landmarkIds);
  let count=0,exp=0,terms=0;
  const rows=[];
  for(const row of ref.rows){
   const F=b.landmarkFeatures(row.s,row.t);assert.deepEqual(F,n.landmarkFeatures(row.s,row.t));
   const order=F.map((_,j)=>j).sort((a,b)=>score(F[a])-score(F[b])||a-b);
   const exact=m.bfs(row.t).d[row.s];assert.equal(exact,row.cost);
   for(const opts of [{mode:'euclidean'},{mode:'classic'}]){
    const x=b.plan(row.s,row.t,opts),y=n.plan(row.s,row.t,opts);assert.deepEqual(x,y);assert.equal(y.cost,exact);count++;
   }
   const opts={order,initial:4,certify:true,trace:true};
   const x=b.planProgressive(row.s,row.t,opts),y=n.planProgressive(row.s,row.t,opts);assert.deepEqual(x,y);assert.equal(y.cost,exact);
   count++;exp+=y.expanded;terms+=y.terms;rows.push({s:row.s,t:row.t,opts});
  }
  const summary={site:ref.site,map:m.summary,queries:ref.rows.length,comparisons:count,baselineBytes:b.metadata.landmarkBytes,adaptiveBytes:n.metadata.landmarkBytes,widths:n.metadata.landmarkWidths,progressiveExpansions:exp,progressiveTerms:terms};
  // Optional native exploratory timing; paired alternating order, identical frozen queries.
  // Excludes ordering, preprocessing, trace instrumentation and whole-process RAM.
  if(process.env.C01_TIMING==='1'){
   const run=(p,row)=>p.planProgressive(row.s,row.t,{...row.opts,trace:false});
   for(let j=0;j<2;j++)for(const row of rows){run(b,row);run(n,row);}
   const paired=[];
   for(let rep=0;rep<5;rep++)for(let j=0;j<rows.length;j++){
    const row=rows[j],times={};
    for(const [name,p] of ((rep+j)%2?[['adaptive',n],['int32',b]]:[['int32',b],['adaptive',n]])){
     const start=performance.now();run(p,row);times[name]=performance.now()-start;
    }
    paired.push(times);
   }
   summary.nativeTiming={node:process.version,platform:process.platform,arch:process.arch,paired,scope:'warm query time; not end-to-end'};
  }
  sites.push(summary);
 }
 return {sites};
}
const pins=["e6dc6aaceb44eaca7b628e59cfff9646ef15205b","377161a5cec7cdb59786646d859eb4b49c02c2fa","17b893e9675750654b26f4024d4ba832e842bb05"];const args=process.argv.slice(2);if(args.length!==3)throw Error('usage: node eval_adaptive_storage.mjs mit.log orebro.log learned_landmark_selection.json');const data=args.map((file,i)=>{const b=fs.readFileSync(file);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('blob mismatch');return b.toString('utf8');});console.log(JSON.stringify(experiment(data.slice(0,2),JSON.parse(data[2]),core,createPlanner),null,2));
