// Run from repository root: node contributions/02_uncertainty_calibration/experiments/eval_mrclam_data_quality.mjs /path/to/pinned/mirror
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
function parse(raw,n){const out=[];for(const line of raw.split(/\r?\n/)){const t=line.trim();if(!t||t.startsWith("#"))continue;const a=t.split(/\s+/).map(Number);if(a.length!==n||!a.every(Number.isFinite)||out.length&&a[0]<out.at(-1)[0])throw Error("Invalid source row");out.push(a);}if(out.length<2)throw Error("Empty recording");return out;}

function quality(o,t){let lo=0,hi=o.length;while(lo<hi){const m=(lo+hi)>>1;if(o[m][0]<=t)lo=m+1;else hi=m;}const i=lo-1;if(i<32)return null;const gaps=[];for(let j=i-31;j<=i;j++)gaps.push(o[j][0]-o[j-1][0]);gaps.sort((a,b)=>a-b);return {age:t-o[i][0],median:(gaps[15]+gaps[16])/2,max:gaps[31],latest:o[i][0]};}

function pass(q,p){return q!==null&&q.age<=p.age&&q.median<=p.median&&q.max<=p.max;}

function windows(g,o,h){let out=[],gi=0,oi=0,eligible=0;const start=Math.ceil(Math.max(g[0][0],o[0][0])),end=Math.floor(Math.min(g.at(-1)[0],o.at(-1)[0]));function nearest(t){while(gi+1<g.length&&Math.abs(g[gi+1][0]-t)<=Math.abs(g[gi][0]-t))gi++;return g[gi];}
let a=nearest(start);for(let t=start;t+h<=end;t+=h){eligible++;let b=nearest(t+h);while(oi+1<o.length&&o[oi+1][0]<=a[0])oi++;let u=o[oi];if(Math.abs(a[0]-t)<=.05&&Math.abs(b[0]-a[0]-h)<=.05&&b[0]>a[0]&&u[0]<=a[0]&&a[0]-u[0]<=.1){let v=u[1],w=u[2],th=a[3],dx,dy;if(Math.abs(w)<1e-8){dx=v*h*Math.cos(th);dy=v*h*Math.sin(th);}else{dx=v/w*(Math.sin(th+w*h)-Math.sin(th));dy=v/w*(Math.cos(th)-Math.cos(th+w*h));}out.push({t:a[0],end:b[0],v:Math.abs(v),w:Math.abs(w),err:Math.hypot(b[1]-a[1]-dx,b[2]-a[2]-dy),quality:quality(o,a[0])});}a=b;}return {rows:out,eligible};}

function replay(rows,fold,delay,cap){const q=.95,key=String(q),initial=fold.methods.learned_max_group[key].multiplier,fr=fold.constant_sigma_m*fold.methods.fixed_max_group[key].multiplier;const scale=r=>{const x=[r.v,r.w,r.v*r.w];let z=fold.beta[0];for(let k=0;k<3;k++)z+=fold.beta[k+1]*Math.max(-5,Math.min(5,(x[k]-fold.mu[k])/fold.sd[k]));return Math.exp(Math.max(-7,Math.min(2,z)));};const sig=rows.map(scale);let pos=0,history=[],records=[];for(let i=0;i<rows.length;i++){while(pos<i&&rows[pos].end+delay<=rows[i].t){history.push({score:rows[pos].err/sig[pos],err:rows[pos].err,frozen:records[pos].frozen,adaptive:records[pos].adaptive,available:rows[pos].end+delay});if(history.length>128)history.shift();pos++;}
const n=history.length,k=Math.ceil((n+1)*q),m=n>=32&&k<=n?history.map(x=>x.score).sort((a,b)=>a-b)[k-1]:initial;const frozen=initial*sig[i],adaptive=m*sig[i];const recent=history.slice(-32);const rate=name=>recent.filter(x=>x.err>x[name]).length/recent.length;const fixedRate=recent.filter(x=>x.err>fr).length/recent.length;let selected=null;if(recent.length===32){if(rate("frozen")<=.10&&frozen<=cap)selected=frozen;else if(rate("adaptive")<=.10&&adaptive<=cap)selected=adaptive;else if(fixedRate<=.10&&fr<=cap)selected=fr;}if(selected!==null&&(!Number.isFinite(selected)||selected<0||selected>cap))throw Error("cap violation");if(history.some(x=>x.available>rows[i].t))throw Error("future feedback");records.push({frozen,adaptive,fixed:fr,selected,err:rows[i].err});}return records;}

function metric(rec,radii){const a=radii.map((r,i)=>({r,e:rec[i].err})).filter(x=>x.r!==null);const n=rec.length,c=a.filter(x=>x.e<=x.r).length,s=a.map(x=>x.r).sort((a,b)=>a-b);return {n,issued:a.length,covered:c,acceptance:n?a.length/n:null,conditional_coverage:a.length?c/a.length:null,covered_all:n?c/n:null,mean_radius_m:a.length?s.reduce((x,y)=>x+y,0)/a.length:null,p95_radius_m:a.length?s[Math.ceil(.95*s.length)-1]:null};}

function thin(o,interval){const out=[];for(const x of o)if(!out.length||x[0]-out.at(-1)[0]>=interval-1e-7)out.push(x);return out;}

function evaluate(data,model,profiles){const results=[],ablation=[];let prefix_checks=0,residual_checks=0;for(const d of data)for(const h of [1,3]){const {rows,eligible}=windows(d.g,d.o,h),fold=model.results.find(x=>x.horizon_s===h).folds.find(f=>f.test_robot===3);const cap=h===1?.25:.75;for(const frac of [.1,.33,.66,.9]){const r=rows[Math.floor(rows.length*frac)],trunc=d.o.filter(x=>x[0]<=r.t);if(JSON.stringify(quality(trunc,r.t))!==JSON.stringify(r.quality))throw Error("future command leakage");prefix_checks++;}
for(const delay of [5,30]){const rec=replay(rows,fold,delay,cap);for(const frac of [1/3,2/3]){const cut=Math.floor(rows.length*frac),alt=replay(rows.map((r,i)=>i>=cut?{...r,err:r.err+100}:r),fold,delay,cap);for(let i=0;i<=cut;i++)for(const k of ["frozen","adaptive","fixed","selected"])if(rec[i][k]!==alt[i][k])throw Error("future residual leakage");residual_checks++;}
const baseline=Object.fromEntries(["fixed","frozen","adaptive","selected"].map(k=>[k,metric(rec,rec.map(x=>x[k]))]));const gates=profiles.map(p=>{const good=rows.map(r=>pass(r.quality,p));const failed=rows.filter((r,i)=>!good[i]);const counts={cold:failed.filter(r=>!r.quality).length,age:failed.filter(r=>r.quality&&r.quality.age>p.age).length,median:failed.filter(r=>r.quality&&r.quality.median>p.median).length,max:failed.filter(r=>r.quality&&r.quality.max>p.max).length};return {profile:p.name,quality_pass:good.filter(Boolean).length,reason_counts_nonexclusive:counts,adaptive_quality:metric(rec,rec.map((x,i)=>good[i]?x.adaptive:null)),selective_quality:metric(rec,rec.map((x,i)=>good[i]?x.selected:null)),frozen_quality:metric(rec,rec.map((x,i)=>good[i]?x.frozen:null))};});results.push({session:d.session,horizon_s:h,delay_s:delay,cap_m:cap,eligible,windows:rows.length,baseline,gates});}
if(d.session===4){const sparse=thin(d.o,.12),w=windows(d.g,sparse,h),map=new Map(w.rows.map(r=>[r.t,r]));const orig=rows.filter(r=>map.has(r.t)),alt=orig.map(r=>map.get(r.t));if(!orig.length)throw Error("no matched windows");const a=replay(orig,fold,5,cap),b=replay(alt,fold,5,cap);const e=x=>x.reduce((s,r)=>s+r.err,0)/x.length;ablation.push({horizon_s:h,original_command_rows:d.o.length,thinned_command_rows:sparse.length,original_windows:rows.length,thinned_windows:w.rows.length,matched_windows:orig.length,mean_error_original_m:e(orig),mean_error_thinned_m:e(alt),original:Object.fromEntries(["fixed","frozen","adaptive","selected"].map(k=>[k,metric(a,a.map(x=>x[k]))])),thinned:Object.fromEntries(["fixed","frozen","adaptive","selected"].map(k=>[k,metric(b,b.map(x=>x[k]))]))});}}
return {results,ablation,prefix_checks,residual_checks};}
const sources=[
  {
    "session": 4,
    "files": [
      {
        "path": "0.Dataset0/Groundtruth.dat",
        "sha": "0a58f51ae0b4dafbfaea747ea3563980993fec86",
        "bytes": 4812695,
        "n": 87676
      },
      {
        "path": "0.Dataset0/Odometry.dat",
        "sha": "a06f50cb27783a9d6ee56de446a23662ff410c54",
        "bytes": 3275871,
        "n": 95818
      }
    ]
  },
  {
    "session": 9,
    "files": [
      {
        "path": "0.Dataset1/Groundtruth.dat",
        "sha": "a3fee36036087ce31443ea1b530150176835d379",
        "bytes": 7206122,
        "n": 125925
      },
      {
        "path": "0.Dataset1/Odometry.dat",
        "sha": "cdd1e34d7eb20bd08037fa1464485f6d1417e80d",
        "bytes": 393408,
        "n": 11524
      }
    ]
  }
];
const profiles=[
  {
    "name": "dense",
    "age": 0.05,
    "median": 0.025,
    "max": 0.15
  },
  {
    "name": "sparse_tolerant",
    "age": 0.1,
    "median": 0.15,
    "max": 0.35
  }
];
function blob(b){return crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');}
const m=fs.readFileSync(new URL('../results/mrclam_robust_group_2026-12-13.json',import.meta.url));
if(blob(m)!=='6af29b3ef28a2e048f7824d2984e07a2d36774af')throw Error('Frozen model mismatch');
if(!process.argv[2])throw Error('Pinned mirror root required');
const data=sources.map(s=>{const a=s.files.map((f,i)=>{const b=fs.readFileSync(path.join(process.argv[2],f.path));if(b.length!==f.bytes||blob(b)!==f.sha)throw Error('Source identity mismatch');const rows=parse(b.toString('utf8'),i===0?4:3);if(rows.length!==f.n)throw Error('Row count mismatch');return rows;});return {session:s.session,g:a[0],o:a[1]};});
console.log(JSON.stringify(evaluate(data,JSON.parse(m),profiles),null,2));
