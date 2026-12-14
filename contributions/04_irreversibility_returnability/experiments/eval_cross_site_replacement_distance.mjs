import {readFileSync,writeFileSync} from "node:fs";
import {join,basename} from "node:path";
import {createHash} from "node:crypto";
import {graph,search,replacement} from "../code/indexed_replacement_distance.mjs";
function controls(){
 let pairs=0,deletions=0;
 const cells=Array.from({length:9},(_,i)=>`${i%3},${Math.floor(i/3)}`);
 for(let mask=1;mask<512;mask++){const g=graph(cells.filter((_,i)=>mask&(1<<i)));
 for(let a=0;a<g.keys.length;a++)for(let b=0;b<g.keys.length;b++){if(a===b)continue;pairs++;const r=replacement(g,g.keys[a],g.keys[b]);const d=search(g,a,b).steps;if(d!==r.steps)throw Error("nominal mismatch");if(d===null)continue;let w=d,cut=[];for(let v=0;v<g.keys.length;v++){if(v===a||v===b)continue;deletions++;const z=search(g,a,b,v).steps;if(z===null)cut.push(g.keys[v]);else w=Math.max(w,z)}
 if(r.worst_steps!==(cut.length?null:w)||r.finite_worst_steps!==w||JSON.stringify(r.mandatory.sort())!==JSON.stringify(cut.sort()))throw Error("oracle mismatch")}}
 return {masks:511,pairs,deletions};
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
function evaluate(raw,source,archive){
 const {scans,free,labels}=reconstruct(raw,source.format),partition={free:0,occupied:0,unknown:0};for(const l of labels.values())partition[l]++;
 const old=archive.result??archive,oldLabels=old.later_partition??old.labels;
 if(scans!==old.scans||free.length!==old.prior_free||Object.keys(partition).some(k=>partition[k]!==oldLabels[k]))throw Error("map parity");
 const g=graph(free),op=graph(free.filter(k=>labels.get(k)!=="occupied")),st=graph(free.filter(k=>labels.get(k)==="free"));
 const rows=old.rows.map(t=>{
 const r=replacement(g,t.base,t.goal),d=search(op,op.ids.get(t.base),op.ids.get(t.goal)).steps,e=search(st,st.ids.get(t.base),st.ids.get(t.goal)).steps;
 if(source.format==="flaser"){if(r.steps!==t.steps||r.worst_steps!==t.worst_steps||r.finite_worst_steps!==t.finite_worst_steps||d!==t.observed_block_steps||e!==t.common_free_steps||JSON.stringify([...r.mandatory].sort())!==JSON.stringify([...t.mandatory].sort()))throw Error("Orebro parity")}
 else {if((r.steps!==null)!==t.prior_connected||(d!==null)!==t.observed_block_connected||(e!==null)!==t.common_free_connected||JSON.stringify([...r.mandatory].sort())!==JSON.stringify([...t.mandatory_cells].sort()))throw Error("cut parity")}
 return {base:t.base,goal:t.goal,...r,observed_block_steps:d,common_free_steps:e};
 });
 const byKey=new Map(rows.map(r=>[JSON.stringify([r.base,r.goal]),r]));for(const r of rows){const v=byKey.get(JSON.stringify([r.goal,r.base]));if(!v||r.steps!==v.steps||r.worst_steps!==v.worst_steps||r.finite_worst_steps!==v.finite_worst_steps||r.observed_block_steps!==v.observed_block_steps||r.common_free_steps!==v.common_free_steps)throw Error("reverse symmetry")}
 const valid=rows.filter(r=>r.steps!==null&&r.steps>0),finite=valid.filter(r=>r.worst_steps!==null);
 const budgets=[1,1.25,1.5,2,3,5,8].map(factor=>({factor,nominal:valid.length,robust:finite.filter(r=>r.worst_steps<=factor*r.steps+1e-10).length,observed_block:valid.filter(r=>r.observed_block_steps!==null&&r.observed_block_steps<=factor*r.steps+1e-10).length,common_free:valid.filter(r=>r.common_free_steps!==null&&r.common_free_steps<=factor*r.steps+1e-10).length}));
 const ratios=finite.map(r=>r.worst_steps/r.steps).sort((a,b)=>a-b);
 return {site:source.site,scans,prior_free:free.length,partition,attempted:rows.length,reachable:valid.length,finite:finite.length,disconnectable:valid.length-finite.length,observed_block_connected:valid.filter(r=>r.observed_block_steps!==null).length,common_free_connected:valid.filter(r=>r.common_free_steps!==null).length,mean_ratio:ratios.length?ratios.reduce((a,b)=>a+b,0)/ratios.length:null,max_ratio:ratios.at(-1)??null,budgets,rows};
}
const manifest=[{"path":"contributions/04_irreversibility_returnability/results/single_cell_returnability_2026-12-14.json","sha":"4c53791433ebe46e5c8243134380683e356cdfd9"},{"path":"contributions/04_irreversibility_returnability/results/orebro_replacement_distance_2026-12-14.json","sha":"8e24aea9a4a86f3800a397e13afdff084be9982d"}],sources=[{"site":"Intel Research Lab","repo":"YoloPopo/SLAM-Scan-Matching","ref":"5a09426d33afbf64db3a18c85d98af24d18ae11c","path":"DataSet/intel.json","sha":"3017aff0d227860e611cff1370e3d43d3d2488be","bytes":3738613,"format":"json"},{"site":"MIT CSAIL","repo":"YoloPopo/SLAM-Scan-Matching","ref":"5a09426d33afbf64db3a18c85d98af24d18ae11c","path":"DataSet/csail.json","sha":"70e4652a40b1f28e9f2f221b98655bdeafefc587","bytes":3293303,"format":"json"},{"site":"Örebro","repo":"Swepz/occupancy-grid-lidar","ref":"aa660985d01f4ec3ebb9405a328950db4f3ad533","path":"data/input/orebro.gfs.log","sha":"377161a5cec7cdb59786646d859eb4b49c02c2fa","bytes":291105,"format":"flaser"}];
function checked(path,sha,bytes){const b=readFileSync(path);if((bytes!==undefined&&b.length!==bytes)||createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex")!==sha)throw Error("blob mismatch "+path);return b.toString("utf8")}
const archives=manifest.map(x=>JSON.parse(checked(x.path,x.sha)));const sites=sources.map((s,i)=>evaluate(checked(join(process.argv[2],basename(s.path)),s.sha,s.bytes),s,i<2?archives[0].sites[i]:archives[1]));const out={scope:"Harmonized exploratory cross-site replay of three previously used processed real laser-log mirrors, with identical 25 cm grid and prior/later labels. Exact single internal vertex deletion stress model, protected endpoints, no physical closure, independent ground truth or collision probability. Ordered pairs are dependent; no pooled significance test.",source_revision:"939e0a512f93363c41c2331c0d8254f1daac7eda",manifest,sources,tests:controls(),sites};if(process.argv[3])writeFileSync(process.argv[3],JSON.stringify(out,null,2)+"\n");else console.log(JSON.stringify(out,null,2));
