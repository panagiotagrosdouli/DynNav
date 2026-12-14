import {readFileSync,writeFileSync} from "node:fs";
import {join,basename} from "node:path";
import {createHash} from "node:crypto";
import {policy,transition} from "../code/chronological_return_policy.mjs";
function controls(){
 let checks=0;
 for(const nominal of [1,4,10])for(const op of [null,nominal,nominal+1,nominal*2])for(const st of [null,nominal,nominal+1,nominal*2]){
  if(st!==null&&(op===null||st<op))continue;
  for(const budget of [1,1.25,2]){
   const p=policy(nominal,op,st,budget);const expected=op===null||op>nominal*budget?"HOLD":st===null||st>nominal*budget?"CAUTION":"NORMAL";if(p!==expected)throw Error("policy oracle");checks++;
  }
 }
 const states=["NORMAL","CAUTION","HOLD"],rank={NORMAL:0,CAUTION:1,HOLD:2};let sequences=0;
 for(let n=0;n<729;n++){let v=n,z={state:"HOLD",streak:0,target:null},history=[];for(let i=0;i<6;i++){const desired=states[v%3];v=Math.floor(v/3);const prev=z;z=transition(z,desired);history.push(desired);if(rank[z.state]<rank[desired]||(rank[desired]>=rank[prev.state]&&z.state!==desired)||(rank[z.state]<rank[prev.state]&&!(i>0&&history[i-1]===desired)))throw Error("transition oracle");checks++;}sequences++;}
 return {checks,sequences};
}
function parse(raw,format){
 if(format==="json")return Object.entries(JSON.parse(raw).map).map(([t,s])=>({...s,t:+t,r:s.range})).sort((a,b)=>a.t-b.t);
 const scans=[];for(const line of raw.split(/\r?\n/)){const a=line.trim().split(/\s+/);if(a[0]!=="FLASER")continue;const n=Number(a[1]);if(n!==181)throw Error("beam count");const r=a.slice(2,2+n).map(Number),[x,y,theta]=a.slice(2+n,5+n).map(Number),t=Number(a[8+n]);scans.push({x,y,theta,t,r})}return scans;
}
function addScan(m,s){
 const obs=new Map(),x=Math.floor(s.x/.25),y=Math.floor(s.y/.25);
 for(let i=0;i<s.r.length;i+=2){const r=s.r[i];if(r<=.05)continue;const a=s.theta-Math.PI/2+Math.PI*i/(s.r.length-1),d=Math.min(r,8),X=Math.floor((s.x+d*Math.cos(a))/.25),Y=Math.floor((s.y+d*Math.sin(a))/.25);let u=x,v=y,dx=Math.abs(X-u),dy=-Math.abs(Y-v),sx=u<X?1:-1,sy=v<Y?1:-1,e=dx+dy;
 while(true){const k=u+","+v,last=u===X&&v===Y,hit=+(last&&r<8);if(hit||!obs.has(k))obs.set(k,hit);if(last)break;const ee=2*e;if(ee>=dy){e+=dy;u+=sx}if(ee<=dx){e+=dx;v+=sy}}}
 for(const [k,h] of obs){const z=m.get(k)||[0,0];z[h]++;m.set(k,z)}
}
function distances(free,start){
 const dist=new Map();if(!free.has(start))return dist;
 dist.set(start,0);const q=[start];
 for(let i=0;i<q.length;i++){const k=q[i],[x,y]=k.split(",").map(Number);for(const n of [[x+1,y],[x-1,y],[x,y+1],[x,y-1]].map(p=>p.join(",")))if(free.has(n)&&!dist.has(n)){dist.set(n,dist.get(k)+1);q.push(n)}}return dist;
}
function evaluate(raw,s,old){
 const scans=parse(raw,s.format);if(scans.length!==old.scans||scans.some((x,i)=>![x.x,x.y,x.theta,x.t,...x.r].every(Number.isFinite)||x.r.length<2||(i&&x.t<scans[i-1].t)))throw Error("scan contract");
 const cut=Math.floor(scans.length/2),p=new Map(),later=new Map();for(const x of scans.slice(0,cut))addScan(p,x);
 const enough=z=>z&&z[0]+z[1]>=3,prob=z=>(z[1]+1)/(z[0]+z[1]+2),free=[...p].filter(([k,z])=>enough(z)&&prob(z)<=.35).map(([k])=>k);
 if(free.length!==old.prior_free)throw Error("prior parity");
 const pairs=old.rows.filter(r=>r.steps!==null&&r.steps>0),roots=[...new Set(pairs.map(r=>r.base))],prior=new Set(free),nominal=new Map(roots.map(a=>[a,distances(prior,a)]));for(const r of pairs)if(nominal.get(r.base).get(r.goal)!==r.steps)throw Error("nominal parity");
 const budgets=[1,1.25,2],states=new Map(),rows=[],snapshots=[];let consumed=cut;
 for(let k=1;k<=10;k++){
  const end=cut+Math.floor(k*(scans.length-cut)/10);if(end<=consumed)throw Error("empty block");for(;consumed<end;consumed++)addScan(later,scans[consumed]);
  const labels=new Map(free.map(k=>{const z=later.get(k);return [k,enough(z)&&prob(z)>=.65?"occupied":enough(z)&&prob(z)<=.35?"free":"unknown"]}));
  const partition={free:0,occupied:0,unknown:0};for(const l of labels.values())partition[l]++;
  const op=new Set(free.filter(k=>labels.get(k)!=="occupied")),st=new Set(free.filter(k=>labels.get(k)==="free"));
  const od=new Map(roots.map(a=>[a,distances(op,a)])),sd=new Map(roots.map(a=>[a,distances(st,a)]));
  snapshots.push({index:k,scans_consumed:end-cut,timestamp:scans[end-1].t,partition});
  if(k===10&&Object.keys(partition).some(x=>partition[x]!==old.partition[x]))throw Error("final labels parity");
  for(const r of pairs){const optimistic=od.get(r.base).get(r.goal)??null,strict=sd.get(r.base).get(r.goal)??null;
   if(k===10&&(optimistic!==r.observed_block_steps||strict!==r.common_free_steps))throw Error("final distances parity");
   for(const budget of budgets){const desired=policy(r.steps,optimistic,strict,budget),key=JSON.stringify([r.base,r.goal,budget]);const z=transition(states.get(key)??{state:"HOLD",streak:0,target:null},desired);states.set(key,z);
    rows.push({snapshot:k,base:r.base,goal:r.goal,budget,nominal:r.steps,optimistic,strict,baseline:optimistic!==null&&optimistic<=r.steps*budget?"NORMAL":"HOLD",coverage_gate:desired,persistent_gate:z.state});}
  }
 }
 const summaries=[];for(const budget of budgets){const all=rows.filter(r=>r.budget===budget),map=new Map(all.map(r=>[JSON.stringify([r.snapshot,r.base,r.goal]),r]));
 for(const method of ["baseline","coverage_gate","persistent_gate"]){
  const counts={NORMAL:0,CAUTION:0,HOLD:0};let transitions=0,normalNext=0,nextViolation=0,nextDisconnected=0,normalUnknown=0;
  for(const r of all){const v=r[method];counts[v]++;if(v==="NORMAL"&&(r.strict===null||r.strict>r.nominal*budget))normalUnknown++;const prev=map.get(JSON.stringify([r.snapshot-1,r.base,r.goal]));if(prev&&prev[method]!==v)transitions++;const next=map.get(JSON.stringify([r.snapshot+1,r.base,r.goal]));if(v==="NORMAL"&&next){normalNext++;if(next.optimistic===null||next.optimistic>next.nominal*budget)nextViolation++;if(next.optimistic===null)nextDisconnected++;}}
  summaries.push({budget,method,counts,transitions,normal_without_strict_budget:normalUnknown,normal_with_next_snapshot:normalNext,next_optimistic_budget_violation:nextViolation,next_optimistic_disconnection:nextDisconnected});
 }}
 return {site:s.site,scans:scans.length,prior_free:free.length,ordered_pairs:pairs.length,snapshots,summaries,rows};
}
function checked(p,sha,bytes){const b=readFileSync(p);if((bytes!==undefined&&b.length!==bytes)||createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex")!==sha)throw Error("blob mismatch "+p);return b.toString("utf8")}
const archive=JSON.parse(checked("contributions/04_irreversibility_returnability/results/cross_site_replacement_distance_2026-12-14.json","d8e382170d120aee4e18169c294a9a0d288d038e"));const sites=archive.sources.map(s=>evaluate(checked(join(process.argv[2],basename(s.path)),s.sha,s.bytes),s,archive.sites.find(x=>x.site===s.site)));const out={scope:"Chronological offline fixed-endpoint graph-query supervision on three previously inspected processed real laser-log mirrors. Cumulative later evidence only up to each snapshot; no future leakage into decision. Illustrative distance budget and recovery persistence; NORMAL/CAUTION/HOLD are diagnostic labels, not C05 actuator commands, braking claims or physical return. No independent new dataset.",source_revision:"04026521dc8639eefa4736a4afdc84b0a16256f5",source_blob:"d8e382170d120aee4e18169c294a9a0d288d038e",sources:archive.sources,tests:controls(),sites};if(process.argv[3])writeFileSync(process.argv[3],JSON.stringify(out,null,2)+"\n");else console.log(JSON.stringify(out,null,2));
