// C04 raw replay and paired route diagnostic. Run with Node 18+:
// node eval_two_site_route_minimax.mjs <input-dir> <archive.json> <output.json>
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
const manifest=[{"site":"Intel Research Lab","path":"DataSet/intel.json","sha":"3017aff0d227860e611cff1370e3d43d3d2488be"},{"site":"MIT CSAIL","path":"DataSet/csail.json","sha":"70e4652a40b1f28e9f2f221b98655bdeafefc587"}];
function evaluate(raw, archived){
const scans=Object.entries(JSON.parse(raw).map).map(([t,s])=>({...s,t:+t})).sort((a,b)=>a.t-b.t);
if(scans.length<100||scans.some(s=>![s.t,s.x,s.y,s.theta].every(Number.isFinite)||!Array.isArray(s.range)||s.range.length<2||s.range.some(r=>!Number.isFinite(r))))throw Error("bad scan format");
const resolution=.25,cap=8,beamStride=2,key=(x,y)=>`${x},${y}`,cell=(x,y)=>[Math.floor(x/resolution),Math.floor(y/resolution)];
function trace(x,y,X,Y){let pts=[],dx=Math.abs(X-x),dy=-Math.abs(Y-y),sx=x<X?1:-1,sy=y<Y?1:-1,err=dx+dy;while(true){pts.push(key(x,y));if(x===X&&y===Y)return pts;let e=2*err;if(e>=dy){err+=dy;x+=sx;}if(e<=dx){err+=dx;y+=sy;}}}
function map(rows){let m=new Map(),beams=0;for(let s of rows){let obs=new Map(),[x,y]=cell(s.x,s.y);for(let i=0;i<s.range.length;i+=beamStride){let r=s.range[i];if(r<=.05)continue;let angle=s.theta-Math.PI/2+Math.PI*i/(s.range.length-1),d=Math.min(r,cap),[X,Y]=cell(s.x+d*Math.cos(angle),s.y+d*Math.sin(angle)),path=trace(x,y,X,Y);beams++;for(let j=0;j<path.length;j++){let hit=+(j===path.length-1&&r<cap);if(hit||!obs.has(path[j]))obs.set(path[j],hit);}}for(let [k,v] of obs){let z=m.get(k)||[0,0];z[v]++;m.set(k,z);}}return {m,beams};}
const cutoff=Math.floor(scans.length/2),prior=map(scans.slice(0,cutoff)),later=map(scans.slice(cutoff));
const prob=z=>(z[1]+1)/(z[0]+z[1]+2),enough=z=>z&&z[0]+z[1]>=3;
function neighbors(k){let [x,y]=k.split(",").map(Number);return [key(x+1,y),key(x-1,y),key(x,y+1),key(x,y-1)];}
function bfs(start,g,allowed=()=>true){let d=new Map(),parent=new Map();if(!g.has(start)||!allowed(start))return{d,parent};let q=[start];d.set(start,0);for(let i=0;i<q.length;i++){for(let n of neighbors(q[i]))if(g.has(n)&&allowed(n)&&!d.has(n)){d.set(n,d.get(q[i])+1);parent.set(n,q[i]);q.push(n);}}return{d,parent};}
function pathTo(parent,start,goal){let a=[goal];while(a[a.length-1]!==start){let p=parent.get(a[a.length-1]);if(p===undefined)throw Error("broken parent");a.push(p);}return a.reverse();}
const replay=[],trials=[];
for(let threshold of [.25,.35,.45]){
const free=new Set([...prior.m].filter(([k,z])=>enough(z)&&prob(z)<=threshold).map(([k])=>k));
const status={free:0,occupied:0,unknown:0},optimistic=new Set(),strict=new Set(),labels=new Map();
for(let k of free){let z=later.m.get(k);if(enough(z)&&prob(z)>=1-threshold){status.occupied++;labels.set(k,"occupied");}else if(enough(z)&&prob(z)<=threshold){status.free++;optimistic.add(k);strict.add(k);labels.set(k,"free");}else{status.unknown++;optimistic.add(k);labels.set(k,"unknown");}}
const candidates=[...new Set(scans.slice(0,cutoff).map(s=>key(...cell(s.x,s.y))).filter(k=>free.has(k)))];
const anchors=[];for(let i=0;i<Math.min(10,candidates.length);i++){let idx=Math.floor(i*(candidates.length-1)/Math.max(1,Math.min(10,candidates.length)-1));anchors.push(candidates[idx]);}
const rows=anchors.map(anchor=>{let a=bfs(anchor,free).d,b=bfs(anchor,optimistic).d,c=bfs(anchor,strict).d;return{anchor,prior:a.size,observed_block_only:b.size,common_free_only:c.size,observed_block_anchor_admissible:optimistic.has(anchor),common_free_anchor_admissible:strict.has(anchor),observed_block_loss_fraction:1-b.size/a.size,common_free_loss_fraction:1-c.size/a.size};});
const old=archived.results.find(x=>x.threshold===threshold);
if(old.prior_free!==free.size||JSON.stringify(old.later_status)!==JSON.stringify(status)||JSON.stringify(old.anchors)!==JSON.stringify(rows))throw Error("archive mismatch "+threshold);
replay.push({threshold,prior_free:free.size,later_status:status,anchors:rows.length,exact_archive_rows_match:true});
if(threshold!==.35)continue;
const coords=[...free].map(k=>k.split(",").map(Number)),xs=coords.map(c=>c[0]),ys=coords.map(c=>c[1]),scale=Math.max(...xs)-Math.min(...xs)+Math.max(...ys)-Math.min(...ys)+2;
for(const base of anchors){let orig=bfs(base,free),ob=bfs(base,optimistic).d,st=bfs(base,strict).d;
const score=new Map([...orig.d].map(([k,d])=>[k,.5*Math.min(d/scale,1)+.3*(1-neighbors(k).filter(n=>free.has(n)).length/4)+.2*prob(prior.m.get(k))]));
const thresholds=[...new Set(score.values())].sort((a,b)=>a-b);
for(const goal of anchors){if(goal===base)continue;
const row={base,goal,prior_connected:orig.d.has(goal),observed_block_endpoints_eligible:optimistic.has(base)&&optimistic.has(goal),common_free_endpoints_eligible:strict.has(base)&&strict.has(goal),observed_block_connected:ob.has(goal),common_free_connected:st.has(goal)};
if(!row.prior_connected){trials.push(row);continue;}
let lo=0,hi=thresholds.length-1,best=null,bt=null;while(lo<=hi){let mid=(lo+hi)>>1,t=thresholds[mid],res=bfs(base,free,k=>score.has(k)&&score.get(k)<=t);if(res.d.has(goal)){best=res;bt=t;hi=mid-1;}else lo=mid+1;}
if(!best)throw Error("minimax failed");
const metrics=(p)=>({steps:p.length-1,max_I:Math.max(...p.map(k=>score.get(k))),later_occupied_cells:p.filter(k=>labels.get(k)==="occupied").length,later_unknown_cells:p.filter(k=>labels.get(k)==="unknown").length,all_later_observed_free:p.every(k=>labels.get(k)==="free")});
row.shortest=metrics(pathTo(orig.parent,base,goal));row.minimax=metrics(pathTo(best.parent,base,goal));row.tau_star=bt;
if(row.minimax.max_I!==bt||row.minimax.steps<row.shortest.steps||row.minimax.max_I>row.shortest.max_I)throw Error("certificate invariant");
trials.push(row);
}}
}
const eligible=trials.filter(t=>t.prior_connected),avg=f=>eligible.length?eligible.reduce((s,t)=>s+f(t),0)/eligible.length:null;
const summary={queries:trials.length,prior_connected:eligible.length,prior_disconnected:trials.length-eligible.length,strict_endpoints_eligible:eligible.filter(t=>t.common_free_endpoints_eligible).length,observed_block_endpoints_eligible:eligible.filter(t=>t.observed_block_endpoints_eligible).length,observed_block_connected:eligible.filter(t=>t.observed_block_connected).length,common_free_connected:eligible.filter(t=>t.common_free_connected).length,mean_steps_shortest:avg(t=>t.shortest.steps),mean_steps_minimax:avg(t=>t.minimax.steps),mean_peak_shortest:avg(t=>t.shortest.max_I),mean_peak_minimax:avg(t=>t.minimax.max_I),strictly_reduced_peak:eligible.filter(t=>t.minimax.max_I<t.shortest.max_I).length,shortest_path_observed_occupied:eligible.filter(t=>t.shortest.later_occupied_cells>0).length,minimax_path_observed_occupied:eligible.filter(t=>t.minimax.later_occupied_cells>0).length,more_occupied_minimax:eligible.filter(t=>t.minimax.later_occupied_cells>t.shortest.later_occupied_cells).length,less_occupied_minimax:eligible.filter(t=>t.minimax.later_occupied_cells<t.shortest.later_occupied_cells).length,mean_unknown_fraction_shortest:avg(t=>t.shortest.later_unknown_cells/(t.shortest.steps+1)),mean_unknown_fraction_minimax:avg(t=>t.minimax.later_unknown_cells/(t.minimax.steps+1))};
return {scans:scans.length,scan_counts:[cutoff,scans.length-cutoff],beams:[prior.beams,later.beams],replay,summary,trials};
}
const archived=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const sites=manifest.map(m=>{const b=fs.readFileSync(path.join(process.argv[2],path.basename(m.path)));const sha=crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');if(sha!==m.sha)throw Error('source identity mismatch');return {...m,bytes:b.length,...evaluate(b.toString('utf8'),archived.sites.find(s=>s.site===m.site))};});
fs.writeFileSync(process.argv[4],JSON.stringify(sites,null,2)+'\n');
