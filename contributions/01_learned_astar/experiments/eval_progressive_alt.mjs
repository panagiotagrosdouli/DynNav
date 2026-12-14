import fs from 'node:fs';
import crypto from 'node:crypto';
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
 const {weights,mean,scale}=prior.training;
 const score=x=>x.reduce((s,v,j)=>s+weights[j]*(v-mean[j])/scale[j],0);
 const sites=[];
 let checks=0;
 for(let i=0;i<2;i++){
  const m=reconstruct(raw[i],i?'orebro':'mit'),ref=prior.tests[i];
  if(JSON.stringify(m.summary)!==JSON.stringify(ref.map))throw Error('map identity');
  const p=createPlanner(m.w,m.h,m.g),rows=[];
  for(const r of ref.rows){
   const F=p.landmarkFeatures(r.s,r.t),fixed=F.map((_,j)=>j),gap=[...fixed].sort((a,b)=>F[b][0]-F[a][0]||a-b),learned=[...fixed].sort((a,b)=>score(F[a])-score(F[b])||a-b);
   const methods={eager16:{order:fixed,initial:16},cert16:{order:fixed,initial:16,certify:true},fixed4:{order:fixed,initial:4},gap4:{order:gap,initial:4},learned4:{order:learned,initial:4},certGap4:{order:gap,initial:4,certify:true},certLearned4:{order:learned,initial:4,certify:true}};
   const row={s:r.s,t:r.t,cost:r.cost,methods:{}},exact=m.bfs(r.t).d[r.s],original=p.plan(r.s,r.t,{mode:'euclidean'});
   if(exact!==r.cost||original.expanded!==r.methods.full16.expanded)throw Error('reference mismatch');
   let base;
   for(const [name,opts] of Object.entries(methods)){
    const q=p.planProgressive(r.s,r.t,{...opts,trace:true});
    if(q.status!=='found'||q.cost!==exact||q.expanded!==original.expanded||JSON.stringify(q.path)!==JSON.stringify(original.path)||q.path.some((v,i)=>!m.g[v]||(i&&!m.nb(q.path[i-1]).includes(v))))throw Error('path/count mismatch');
    if(!base)base=q.expansionOrder;else if(JSON.stringify(base)!==JSON.stringify(q.expansionOrder))throw Error('trace mismatch');
    if(name!=='eager16'&&q.terms>row.methods.eager16.terms)throw Error('term count increase');
    checks++;const {path,expansionOrder,...stats}=q;row.methods[name]=stats;
   }
   rows.push(row);
  }
  const total=(name,k)=>rows.reduce((s,r)=>s+r.methods[name][k],0),base=total('eager16','terms');
  const summary=Object.keys(rows[0].methods).map(name=>({name,mean_expansions:total(name,'expanded')/rows.length,terms:total(name,'terms'),term_saving_pct:100*(1-total(name,'terms')/base),pops:total(name,'pops'),requeues:total(name,'requeues'),certificates:total(name,'certificates')}));
  sites.push({site:ref.site,queries:rows.length,map:m.summary,summary,rows});
 }
 return {status:'executed_progressive_exact_alt',checks,sites,limitations:'Exposed recorded-derived maps. Frozen model from earlier Intel/MIT development. Term counts exclude query-order selection, preprocessing and arithmetic overhead. All tables retained. No native timing, physical trials, independent confirmation or new training.'};
}
const pins=["e6dc6aaceb44eaca7b628e59cfff9646ef15205b","377161a5cec7cdb59786646d859eb4b49c02c2fa","17b893e9675750654b26f4024d4ba832e842bb05"];const args=process.argv.slice(2);if(args.length!==3)throw Error('usage: node eval_progressive_alt.mjs mit.log orebro.log learned_landmark_selection.json');const data=args.map((file,i)=>{const b=fs.readFileSync(file);if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==pins[i])throw Error('blob mismatch');return b.toString('utf8');});console.log(JSON.stringify(experiment(data.slice(0,2),JSON.parse(data[2]),core,createPlanner),null,2));
