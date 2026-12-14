import {readFileSync,writeFileSync} from "node:fs";
import {join,basename} from "node:path";
import {createHash} from "node:crypto";
import {graph,rootCuts,reachable} from "../code/single_cell_returnability.mjs";
function selftest(){
 const all=Array.from({length:9},(_,i)=>`${i%3},${Math.floor(i/3)}`);let pairs=0,deletions=0;
 for(let mask=1;mask<512;mask++){const g=graph(all.filter((_,i)=>mask&(1<<i)));
  for(let a=0;a<g.keys.length;a++){const model=rootCuts(g,g.keys[a]);for(let b=0;b<g.keys.length;b++){if(a===b)continue;const actual=model.separators(g.keys[b]);const connected=reachable(g,a,b);if((actual!==null)!==connected)throw Error("reachability mismatch");if(connected){const expected=[];for(let v=0;v<g.keys.length;v++)if(v!==a&&v!==b){deletions++;if(!reachable(g,a,b,v))expected.push(g.keys[v]);}if(JSON.stringify(actual.sort())!==JSON.stringify(expected.sort()))throw Error("separator mismatch");}pairs++;}}
 }
 return {grid_masks:511,ordered_pairs:pairs,vertex_deletion_checks:deletions};
}
function reconstruct(raw){
 const scans=Object.entries(JSON.parse(raw).map).map(([t,s])=>({...s,t:+t})).sort((a,b)=>a.t-b.t);
 if(scans.some(s=>![s.t,s.x,s.y,s.theta].every(Number.isFinite)||!Array.isArray(s.range)||s.range.length<2||s.range.some(r=>!Number.isFinite(r))))throw Error("bad scan");
 function map(rows){const m=new Map();for(const s of rows){const obs=new Map();const x=Math.floor(s.x/.25),y=Math.floor(s.y/.25);
 for(let i=0;i<s.range.length;i+=2){const r=s.range[i];if(r<=.05)continue;const a=s.theta-Math.PI/2+Math.PI*i/(s.range.length-1),d=Math.min(r,8),X=Math.floor((s.x+d*Math.cos(a))/.25),Y=Math.floor((s.y+d*Math.sin(a))/.25);let u=x,v=y,dx=Math.abs(X-u),dy=-Math.abs(Y-v),sx=u<X?1:-1,sy=v<Y?1:-1,e=dx+dy;
 while(true){const k=u+","+v,last=u===X&&v===Y,hit=+(last&&r<8);if(hit||!obs.has(k))obs.set(k,hit);if(last)break;const ee=2*e;if(ee>=dy){e+=dy;u+=sx}if(ee<=dx){e+=dx;v+=sy}}}
 for(const [k,h] of obs){const z=m.get(k)||[0,0];z[h]++;m.set(k,z)}}return m}
 const cut=Math.floor(scans.length/2),prior=map(scans.slice(0,cut)),later=map(scans.slice(cut));
 const enough=z=>z&&z[0]+z[1]>=3,prob=z=>(z[1]+1)/(z[0]+z[1]+2),free=[...prior].filter(([k,z])=>enough(z)&&prob(z)<=.35).map(([k])=>k);
 const labels=new Map(free.map(k=>{const z=later.get(k);return [k,enough(z)&&prob(z)>=.65?"occupied":enough(z)&&prob(z)<=.35?"free":"unknown"]}));
 return {scans:scans.length,free,labels};
}
function evaluate(raw,s){
 const {scans,free,labels}=reconstruct(raw),old=s.replay.find(r=>r.threshold===.35),counts={free:0,occupied:0,unknown:0};for(const l of labels.values())counts[l]++;
 if(scans!==s.scans||free.length!==old.prior_free||Object.keys(counts).some(k=>counts[k]!==old.later_status[k]))throw Error("map parity mismatch");
 const g=graph(free),optimistic=graph(free.filter(k=>labels.get(k)!=="occupied")),strict=graph(free.filter(k=>labels.get(k)==="free"));
 const roots=new Map(),rows=[];
 for(const t of s.trials){if(!roots.has(t.base))roots.set(t.base,rootCuts(g,t.base));const cuts=roots.get(t.base).separators(t.goal);if((cuts!==null)!==t.prior_connected)throw Error("prior parity");
 const connected=gg=>gg.ids.has(t.base)&&gg.ids.has(t.goal)&&reachable(gg,gg.ids.get(t.base),gg.ids.get(t.goal));
 if(connected(optimistic)!==t.observed_block_connected||connected(strict)!==t.common_free_connected)throw Error("later connectivity parity");
 if(cuts===null){rows.push({base:t.base,goal:t.goal,prior_connected:false});continue}
 const cutLabels={free:0,occupied:0,unknown:0};for(const k of cuts)cutLabels[labels.get(k)]++;
 if(cutLabels.occupied>0&&t.observed_block_connected)throw Error("blocked mandatory cut still connected");
 rows.push({base:t.base,goal:t.goal,prior_connected:true,single_internal_cell_robust:cuts.length===0,mandatory_cells:cuts,cut_labels:cutLabels,goal_degree:g.nb[g.ids.get(t.goal)].length,base_degree:g.nb[g.ids.get(t.base)].length,observed_block_connected:t.observed_block_connected,common_free_connected:t.common_free_connected,shortest_path_observed_occupied:t.shortest.later_occupied_cells>0,minimax_path_observed_occupied:t.minimax.later_occupied_cells>0});
 }
 const valid=rows.filter(r=>r.prior_connected),robust=valid.filter(r=>r.single_internal_cell_robust),fragile=valid.filter(r=>!r.single_internal_cell_robust),distinct=new Set(fragile.flatMap(r=>r.mandatory_cells));
 const group=rs=>({pairs:rs.length,shortest_later_occupied:rs.filter(r=>r.shortest_path_observed_occupied).length,minimax_later_occupied:rs.filter(r=>r.minimax_path_observed_occupied).length,observed_block_connected:rs.filter(r=>r.observed_block_connected).length});
 return {site:s.site,scans,prior_free:free.length,labels:counts,attempted:rows.length,reachable:valid.length,robust:group(robust),fragile:group(fragile),distinct_mandatory_cells:distinct.size,distinct_cut_labels:[...distinct].reduce((z,k)=>(z[labels.get(k)]++,z),{free:0,occupied:0,unknown:0}),fragile_with_both_endpoint_degrees_at_least_two:fragile.filter(r=>r.base_degree>=2&&r.goal_degree>=2).length,max_mandatory_cells:Math.max(0,...valid.map(r=>r.mandatory_cells.length)),rows};
}
function blob(b){return createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex")}
const bytes=readFileSync(process.argv[3]||"evidence/c04_two_site_route_minimax_2026-12-11.json");if(blob(bytes)!=="e3c82ccce7a3a482abe6ce1fd005e2c13afbfae6")throw Error("archive mismatch");const a=JSON.parse(bytes);const sites=a.sites.map(s=>{const b=readFileSync(join(process.argv[2],basename(s.path)));if(b.length!==s.bytes||blob(b)!==s.sha)throw Error("source mismatch");return evaluate(b.toString("utf8"),s)});const out={scope:"Exact connectivity under any single internal vertex deletion of prior four-connected point-cell graph, endpoints protected; no probabilistic closure, footprint, causal trigger or physical return claim. Exploratory replay of historical pinned preprocessed LiDAR mirrors and archived endpoints; later labels used only for evaluation.",source_blob:blob(bytes),tests:selftest(),sites};if(process.argv[4])writeFileSync(process.argv[4],JSON.stringify(out,null,2)+"\n");else console.log(JSON.stringify(out,null,2));
