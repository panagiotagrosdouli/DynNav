import fs from 'node:fs';
import crypto from 'node:crypto';
import {pathToFileURL} from 'node:url';
const metadata={
  "contribution": "C15",
  "source": "https://raw.githubusercontent.com/tub-rip/events_viz/dfc6fd27688c70f11e98b349111e35a5aad9a718/slider_depth/events_chunk.txt",
  "source_git_blob": "432a6d7972f8f6372e9e2ace965173753d804fd5",
  "source_bytes": 1053808,
  "original": "https://rpg.ifi.uzh.ch/davis_data.html",
  "source_provenance": "events_viz ex2_events_visualization.py documents first 50000 events from slider_depth/events.txt (IJRR 2017 dataset). Mirror identity versus original archive not verified.",
  "method": "10x10 pixel cells, first half complete time windows train, second half test, fixed window durations, Laplace-smoothed spatial and per-cell two-state Markov probabilities; persistence uses previous observed cell activity. One-step teacher-forced test.",
  "limits": [
    "One short real DAVIS excerpt; no independent sequence, no depth/obstacle labels, no SNN, no safety or hardware latency claim",
    "Git blob identity checked by CLI only; data not redistributed; original dataset license and identity pending",
    "JS evaluator executed in tool runtime; standalone CLI and CI pending"
  ]
};
export function evaluate(raw){
 const rows=raw.trim().split(/\r?\n/).map(s=>s.trim().split(/\s+/).map(Number));
 if(rows.length!==50000||rows.some((r,i)=>r.length!==4||r.some(x=>!Number.isFinite(x))||r[1]<0||r[1]>=240||r[2]<0||r[2]>=180||!Number.isInteger(r[1])||!Number.isInteger(r[2])||![0,1].includes(r[3])||(i&&r[0]<rows[i-1][0])))throw Error("unexpected event stream");
 const start=rows[0][0],duration=rows.at(-1)[0]-start,pol=rows.filter(r=>r[3]===1).length;
 // Bound allocation and require nonempty train and test for every window.
 if(!Number.isFinite(duration)||duration<0.020||duration>10)throw Error('event excerpt duration outside supported bounds');
 const out=[];
 for(const ms of [1,2,5,10]){
 const dt=ms/1000,n=Math.floor(duration/dt),w=24,h=18,d=w*h,bins=Array.from({length:n},()=>new Uint32Array(d));
 let discarded=0;
 for(const [t,x,y] of rows){let k=Math.floor((t-start)/dt);if(k>=n){discarded++;continue}bins[k][Math.floor(y/10)*w+Math.floor(x/10)]++}
 const split=Math.floor(n/2),base=new Float64Array(d),p01=new Float64Array(d),p11=new Float64Array(d),n0=new Float64Array(d),n1=new Float64Array(d);
 for(let i=0;i<split;i++)for(let j=0;j<d;j++){base[j]+=+(bins[i][j]>0);if(i){let prev=bins[i-1][j]>0;if(prev){n1[j]++;p11[j]+=+(bins[i][j]>0)}else{n0[j]++;p01[j]+=+(bins[i][j]>0)}}}
 for(let j=0;j<d;j++){base[j]=(base[j]+1)/(split+2);p01[j]=(p01[j]+1)/(n0[j]+2);p11[j]=(p11[j]+1)/(n1[j]+2)}
 const counts={spatial_prior:{sq:0,tp:0,fp:0,fn:0},persistence:{sq:0,tp:0,fp:0,fn:0},markov:{sq:0,tp:0,fp:0,fn:0}};let total=0,positive=0;
 for(let i=split;i<n;i++)for(let j=0;j<d;j++){let y=+(bins[i][j]>0),prev=+(bins[i-1][j]>0);total++;positive+=y;let pred={spatial_prior:base[j],persistence:prev,markov:prev?p11[j]:p01[j]};for(const [m,p] of Object.entries(pred)){let z=counts[m],q=p>=.5;z.sq+=(p-y)**2;z.tp+=+(q&&y);z.fp+=+(q&&!y);z.fn+=+(!q&&y)}}
 const metrics=Object.fromEntries(Object.entries(counts).map(([m,z])=>[m,{brier:z.sq/total,precision:z.tp+z.fp?z.tp/(z.tp+z.fp):null,recall:z.tp+z.fn?z.tp/(z.tp+z.fn):null,tp:z.tp,fp:z.fp,fn:z.fn}]));
 out.push({window_ms:ms,complete_windows:n,train_windows:split,test_windows:n-split,discarded_events:discarded,test_cell_windows:total,positive_fraction:positive/total,metrics})
 }
 return {events:rows.length,start_seconds:start,end_seconds:rows.at(-1)[0],duration_seconds:duration,positive_events:pol,negative_events:rows.length-pol,active_pixels:new Set(rows.map(r=>r[1]+240*r[2])).size,results:out};
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
const raw=process.argv[2]?fs.readFileSync(process.argv[2],'utf8'):await (async()=>{const r=await fetch(metadata.source);if(!r.ok)throw Error('download '+r.status);return r.text()})();
const b=Buffer.from(raw,'utf8');const sha=crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');if(b.length!==metadata.source_bytes||sha!==metadata.source_git_blob)throw Error('source identity mismatch');
console.log(JSON.stringify({...metadata,results:evaluate(raw)},null,2));
}
