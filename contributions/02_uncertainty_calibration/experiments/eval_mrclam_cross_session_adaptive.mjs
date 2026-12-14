// Run: node eval_mrclam_cross_session_adaptive.mjs <mirror root>
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
function parse(raw,n){const out=[];for(const line of raw.split(/\r?\n/)){const t=line.trim();if(!t||t.startsWith("#"))continue;const a=t.split(/\s+/).map(Number);if(a.length!==n||!a.every(Number.isFinite)||out.length&&a[0]<out.at(-1)[0])throw Error("Invalid source row");out.push(a);}if(out.length<2)throw Error("Empty recording");return out;}
function windows(g,o,h){let out=[],gi=0,oi=0,eligible=0;const start=Math.ceil(Math.max(g[0][0],o[0][0])),end=Math.floor(Math.min(g.at(-1)[0],o.at(-1)[0]));function nearest(t){while(gi+1<g.length&&Math.abs(g[gi+1][0]-t)<=Math.abs(g[gi][0]-t))gi++;return g[gi];}
let a=nearest(start);for(let t=start;t+h<=end;t+=h){eligible++;let b=nearest(t+h);while(oi+1<o.length&&o[oi+1][0]<=a[0])oi++;let u=o[oi];if(Math.abs(a[0]-t)<=.05&&Math.abs(b[0]-a[0]-h)<=.05&&b[0]>a[0]&&u[0]<=a[0]&&a[0]-u[0]<=.1){let v=u[1],w=u[2],th=a[3],dx,dy;if(Math.abs(w)<1e-8){dx=v*h*Math.cos(th);dy=v*h*Math.sin(th);}else{dx=v/w*(Math.sin(th+w*h)-Math.sin(th));dy=v/w*(Math.cos(th)-Math.cos(th+w*h));}out.push({t:a[0],end:b[0],v:Math.abs(v),w:Math.abs(w),err:Math.hypot(b[1]-a[1]-dx,b[2]-a[2]-dy)});}a=b;}return {rows:out,eligible};}
function replay(rows,fold,q,method,delay=0){const avg=a=>a.reduce((s,x)=>s+x,0)/a.length;const scale=r=>{const x=[r.v,r.w,r.v*r.w];let z=fold.beta[0];for(let k=0;k<3;k++)z+=fold.beta[k+1]*Math.max(-5,Math.min(5,(x[k]-fold.mu[k])/fold.sd[k]));return Math.exp(Math.max(-7,Math.min(2,z)));};
const sig=rows.map(scale),scores=rows.map((r,i)=>r.err/sig[i]);const key=String(q),initial=fold.methods.learned_max_group[key].multiplier;let pos=0,history=[],records=[];
for(let i=0;i<rows.length;i++){let mult=initial,used=0,last=null;while(method==="adaptive"&&pos<i&&rows[pos].end+delay<=rows[i].t){history.push({score:scores[pos],available:rows[pos].end+delay});if(history.length>128)history.shift();pos++;}
if(method==="fixed")mult=fold.methods.fixed_max_group[key].multiplier;
if(method==="pooled")mult=fold.methods.learned_pooled[key].multiplier;
if(method==="adaptive"){const k=Math.ceil((history.length+1)*q);if(history.length>=32&&k<=history.length){mult=history.map(x=>x.score).sort((a,b)=>a-b)[k-1];used=history.length;last=history.at(-1).available;if(last>rows[i].t)throw Error("Future label");}}
const radius=mult*(method==="fixed"?fold.constant_sigma_m:sig[i]);if(!Number.isFinite(radius)||radius<0)throw Error("Invalid radius");records.push({radius,hit:rows[i].err<=radius,used,last});}
const radii=records.map(r=>r.radius),sorted=[...radii].sort((a,b)=>a-b);return {records,summary:{n:rows.length,covered:records.filter(r=>r.hit).length,coverage:avg(records.map(r=>+r.hit)),mean_radius_m:avg(radii),p95_radius_m:sorted[Math.ceil(.95*rows.length)-1],adaptive_predictions:records.filter(r=>r.used>0).length,chronological_quarters:Array.from({length:4},(_,j)=>{const a=records.slice(Math.floor(j*records.length/4),Math.floor((j+1)*records.length/4));return {n:a.length,coverage:avg(a.map(r=>+r.hit)),mean_radius_m:avg(a.map(r=>r.radius))};})}};}
function evaluate(data,model){let results=[],checks=0;for(const d of data)for(const h of [1,3]){const {rows,eligible}=windows(d.g,d.o,h);if(rows.length<100)throw Error("Insufficient test rows");const fold=model.results.find(x=>x.horizon_s===h).folds.find(f=>f.test_robot===3);const summary=[];for(const q of [.9,.95,.99])for(const [method,delay] of [["fixed",0],["pooled",0],["robust",0],["adaptive",5],["adaptive",30]]){const run=replay(rows,fold,q,method,delay);if(method==="adaptive"){const mid=Math.floor(rows.length/2),mutated=rows.map((r,i)=>i>=mid?{...r,err:r.err+100}:r),other=replay(mutated,fold,q,method,delay);for(let i=0;i<mid;i++)if(other.records[i].radius!==run.records[i].radius)throw Error("Future mutation leakage");checks++;}summary.push({method,delay_s:method==="adaptive"?delay:null,nominal:q,...run.summary});}results.push({session:d.session,robot:3,horizon_s:h,eligible_nominal_windows:eligible,accepted_windows:rows.length,first_prediction:rows[0].t,last_prediction:rows.at(-1).t,summary});}return {results,future_mutation_checks:checks};}
const sources=[
  {
    "session": 4,
    "robot": 3,
    "files": [
      {
        "path": "0.Dataset0/Groundtruth.dat",
        "sha": "0a58f51ae0b4dafbfaea747ea3563980993fec86",
        "bytes": 4812695
      },
      {
        "path": "0.Dataset0/Odometry.dat",
        "sha": "a06f50cb27783a9d6ee56de446a23662ff410c54",
        "bytes": 3275871
      }
    ]
  },
  {
    "session": 9,
    "robot": 3,
    "files": [
      {
        "path": "0.Dataset1/Groundtruth.dat",
        "sha": "a3fee36036087ce31443ea1b530150176835d379",
        "bytes": 7206122
      },
      {
        "path": "0.Dataset1/Odometry.dat",
        "sha": "cdd1e34d7eb20bd08037fa1464485f6d1417e80d",
        "bytes": 393408
      }
    ]
  }
];
const modelBytes=fs.readFileSync(new URL('../results/mrclam_robust_group_2026-12-13.json',import.meta.url));
function blob(b){return crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');}
if(blob(modelBytes)!=='6af29b3ef28a2e048f7824d2984e07a2d36774af')throw Error('Frozen model mismatch');
const model=JSON.parse(modelBytes);
const data=sources.map(s=>{const a=s.files.map((f,i)=>{const b=fs.readFileSync(path.join(process.argv[2],f.path));if(b.length!==f.bytes||blob(b)!==f.sha)throw Error('Source identity mismatch');return parse(b.toString('utf8'),i===0?4:3);});return {session:s.session,g:a[0],o:a[1]};});
console.log(JSON.stringify(evaluate(data,model),null,2));
