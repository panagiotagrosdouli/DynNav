import {readFileSync,writeFileSync} from "node:fs";
import {join,basename} from "node:path";
import {createHash} from "node:crypto";
import {graph,connected,minInternalCut} from "../code/internal_vertex_cut.mjs";
function controls(){
 const all=Array.from({length:9},(_,i)=>`${i%3},${Math.floor(i/3)}`);let pairs=0,cases=0,subsets=0;
 for(let mask=1;mask<512;mask++){const g=graph(all.filter((_,i)=>mask&(1<<i)));
  for(let s=0;s<g.keys.length;s++)for(let t=s+1;t<g.keys.length;t++){pairs++;
   for(const allowed of [null,new Set(g.keys.filter(k=>{const [x,y]=k.split(",").map(Number);return (x+y)%2===0}))]){
    const eligible=g.keys.map((k,i)=>i).filter(i=>i!==s&&i!==t&&(allowed===null||allowed.has(g.keys[i])));
    let best=Infinity;for(let m=0;m<(1<<eligible.length);m++){const del=new Set(eligible.filter((_,i)=>m&(1<<i)));subsets++;if(!connected(g,s,t,del))best=Math.min(best,del.size)}
    const r=minInternalCut(g,g.keys[s],g.keys[t],allowed),expected=best===Infinity?null:best;
    if(r.minimum!==expected||r.status!==(expected===null?"no_finite_internal_cut":expected===0?"disconnected":"finite"))throw Error("oracle mismatch");
    if(expected!==null&&r.witness.length!==expected)throw Error("witness mismatch");cases++;
   }
  }
 }
 return {grid_masks:511,unordered_pairs:pairs,cut_model_cases:cases,exhaustive_deletion_subsets:subsets};
}
function parse(raw,format){
 if(format==="json")return Object.entries(JSON.parse(raw).map).map(([t,s])=>({...s,t:+t,r:s.range})).sort((a,b)=>a.t-b.t);
 const scans=[];for(const line of raw.split(/\r?\n/)){const a=line.trim().split(/\s+/);if(a[0]!=="FLASER")continue;const n=Number(a[1]);if(n!==181)throw Error("beam count");const r=a.slice(2,2+n).map(Number),[x,y,theta]=a.slice(2+n,5+n).map(Number),t=Number(a[8+n]);scans.push({x,y,theta,t,r})}return scans;
}
function reconstruct(raw,format){
 const scans=parse(raw,format);if(!scans.length||scans.some((s,i)=>![s.x,s.y,s.theta,s.t,...s.r].every(Number.isFinite)||s.r.length<2||(i&&s.t<scans[i-1].t)))throw Error("scan contract");
 function map(rows){const m=new Map();for(const s of rows){const obs=new Map(),x=Math.floor(s.x/.25),y=Math.floor(s.y/.25);
 for(let i=0;i<s.r.length;i+=2){const r=s.r[i];if(r<=.05)continue;const a=s.theta-Math.PI/2+Math.PI*i/(s.r.length-1),d=Math.min(r,8),X=Math.floor((s.x+d*Math.cos(a))/.25),Y=Math.floor((s.y+d*Math.sin(a))/.25);let u=x,v=y,dx=Math.abs(X-u),dy=-Math.abs(Y-v),sx=u<X?1:-1,sy=v<Y?1:-1,e=dx+dy;
 while(true){const k=u+","+v,last=u===X&&v===Y,hit=+(last&&r<8);if(hit||!obs.has(k))obs.set(k,hit);if(last)break;const ee=2*e;if(ee>=dy){e+=dy;u+=sx}if(ee<=dx){e+=dx;v+=sy}}}
 for(const [k,h] of obs){const z=m.get(k)||[0,0];z[h]++;m.set(k,z)}}return m}
 const cut=Math.floor(scans.length/2),p=map(scans.slice(0,cut)),l=map(scans.slice(cut));
 const enough=z=>z&&z[0]+z[1]>=3,prob=z=>(z[1]+1)/(z[0]+z[1]+2),free=[...p].filter(([k,z])=>enough(z)&&prob(z)<=.35).map(([k])=>k);
 const labels=new Map(free.map(k=>{const z=l.get(k);return [k,enough(z)&&prob(z)>=.65?"occupied":enough(z)&&prob(z)<=.35?"free":"unknown"]}));
 return {scans:scans.length,free,labels};
}
function evaluate(raw,source,old){
 const {scans,free,labels}=reconstruct(raw,source.format),partition={free:0,occupied:0,unknown:0};for(const l of labels.values())partition[l]++;
 if(scans!==old.scans||free.length!==old.prior_free||Object.keys(partition).some(k=>partition[k]!==old.partition[k]))throw Error("map parity");
 const g=graph(free),occupied=new Set(free.filter(k=>labels.get(k)==="occupied")),cache=new Map(),rows=[];
 for(const t of old.rows){
  const key=JSON.stringify([t.base,t.goal].sort());let r=cache.get(key);
  if(!r){
   const all=minInternalCut(g,t.base,t.goal),obs=minInternalCut(g,t.base,t.goal,occupied);
   if(all.status==="finite"&&obs.status==="finite"&&obs.minimum<all.minimum)throw Error("restricted cut bound");
   r={all,obs};cache.set(key,r);
  }
  if((r.all.status==="disconnected")!==(t.steps===null))throw Error("prior parity");
  if(t.steps!==null&&((r.all.minimum===1)!==(t.worst_steps===null)))throw Error("single deletion parity");
  const endpointsEligible=!occupied.has(t.base)&&!occupied.has(t.goal);
  if(endpointsEligible&&t.steps!==null&&((r.obs.status==="finite")!==(t.observed_block_steps===null)))throw Error("later connectivity parity");
  rows.push({base:t.base,goal:t.goal,prior_connected:t.steps!==null,minimum_internal_cut:r.all.minimum,cut_status:r.all.status,cut_witness:r.all.witness,observed_endpoints_eligible:endpointsEligible,observed_block_connected:t.observed_block_steps!==null,minimum_observed_occupied_internal_cut:r.obs.minimum,observed_cut_status:r.obs.status,observed_cut_witness:r.obs.witness});
 }
 const valid=rows.filter(r=>r.prior_connected),histogram={1:0,2:0,3:0,4:0,no_finite:0},obsHist={};for(const r of valid){const k=r.minimum_internal_cut??"no_finite";histogram[k]=(histogram[k]||0)+1;if(r.observed_endpoints_eligible&&r.observed_cut_status==="finite")obsHist[r.minimum_observed_occupied_internal_cut]=(obsHist[r.minimum_observed_occupied_internal_cut]||0)+1;}
 const robustness=[0,1,2,3,4].map(k=>({max_deletions:k,retained:valid.filter(r=>r.minimum_internal_cut===null||r.minimum_internal_cut>k).length}));
 return {site:source.site,scans,prior_free:free.length,partition,attempted:rows.length,reachable:valid.length,unique_unordered_pairs:cache.size,histogram,robustness,observed_block_disconnected:valid.filter(r=>!r.observed_block_connected).length,observed_internal_cut_histogram:obsHist,rows};
}
function checked(p,sha,bytes){const b=readFileSync(p);if((bytes!==undefined&&b.length!==bytes)||createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex")!==sha)throw Error("blob mismatch "+p);return b.toString("utf8")}
const archive=JSON.parse(checked("contributions/04_irreversibility_returnability/results/cross_site_replacement_distance_2026-12-14.json","d8e382170d120aee4e18169c294a9a0d288d038e"));const sites=archive.sources.map(s=>evaluate(checked(join(process.argv[2],basename(s.path)),s.sha,s.bytes),s,archive.sites.find(x=>x.site===s.site)));const out={scope:"Exact minimum number of internal vertex deletions disconnecting protected endpoints on static four-connected point-cell graphs; arbitrary simultaneous deletions, not physical obstacle geometry, hazard probabilities or causal closure. Restricted cuts among later-observed occupied cells are retrospective diagnostics only. Historical real processed LiDAR log replay, not independent validation.",source_revision:"1037b045baaf0e99fd9d95ed9da712d4a8ddad05",source_blob:"d8e382170d120aee4e18169c294a9a0d288d038e",sources:archive.sources,tests:controls(),sites};if(process.argv[3])writeFileSync(process.argv[3],JSON.stringify(out,null,2)+"\n");else console.log(JSON.stringify(out,null,2));
