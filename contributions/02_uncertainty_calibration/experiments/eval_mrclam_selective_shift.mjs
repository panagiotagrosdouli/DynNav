// Run: node eval_mrclam_selective_shift.mjs <pinned mirror root>
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
function parse(raw,n){const out=[];for(const line of raw.split(/\r?\n/)){const t=line.trim();if(!t||t.startsWith("#"))continue;const a=t.split(/\s+/).map(Number);if(a.length!==n||!a.every(Number.isFinite)||out.length&&a[0]<out.at(-1)[0])throw Error("Invalid source row");out.push(a);}if(out.length<2)throw Error("Empty recording");return out;}

function windows(g,o,h){let out=[],gi=0,oi=0,eligible=0;const start=Math.ceil(Math.max(g[0][0],o[0][0])),end=Math.floor(Math.min(g.at(-1)[0],o.at(-1)[0]));function nearest(t){while(gi+1<g.length&&Math.abs(g[gi+1][0]-t)<=Math.abs(g[gi][0]-t))gi++;return g[gi];}
let a=nearest(start);for(let t=start;t+h<=end;t+=h){eligible++;let b=nearest(t+h);while(oi+1<o.length&&o[oi+1][0]<=a[0])oi++;let u=o[oi];if(Math.abs(a[0]-t)<=.05&&Math.abs(b[0]-a[0]-h)<=.05&&b[0]>a[0]&&u[0]<=a[0]&&a[0]-u[0]<=.1){let v=u[1],w=u[2],th=a[3],dx,dy;if(Math.abs(w)<1e-8){dx=v*h*Math.cos(th);dy=v*h*Math.sin(th);}else{dx=v/w*(Math.sin(th+w*h)-Math.sin(th));dy=v/w*(Math.cos(th)-Math.cos(th+w*h));}out.push({t:a[0],end:b[0],v:Math.abs(v),w:Math.abs(w),err:Math.hypot(b[1]-a[1]-dx,b[2]-a[2]-dy)});}a=b;}return {rows:out,eligible};}

function replay(rows,fold,h,delay,cap){const q=.95,key=String(q),initial=fold.methods.learned_max_group[key].multiplier,fr=fold.constant_sigma_m*fold.methods.fixed_max_group[key].multiplier;const scale=r=>{const x=[r.v,r.w,r.v*r.w];let z=fold.beta[0];for(let k=0;k<3;k++)z+=fold.beta[k+1]*Math.max(-5,Math.min(5,(x[k]-fold.mu[k])/fold.sd[k]));return Math.exp(Math.max(-7,Math.min(2,z)));};const sig=rows.map(scale);let pos=0,history=[],records=[];for(let i=0;i<rows.length;i++){while(pos<i&&rows[pos].end+delay<=rows[i].t){history.push({score:rows[pos].err/sig[pos],err:rows[pos].err,frozen:records[pos].frozen,adaptive:records[pos].adaptive,available:rows[pos].end+delay});if(history.length>128)history.shift();pos++;}
const n=history.length,k=Math.ceil((n+1)*q),m=n>=32&&k<=n?history.map(x=>x.score).sort((a,b)=>a-b)[k-1]:initial;const frozen=initial*sig[i],adaptive=m*sig[i];const recent=history.slice(-32);const rate=name=>recent.length?recent.filter(x=>x.err>x[name]).length/recent.length:1;const fixedRate=recent.length?recent.filter(x=>x.err>fr).length/recent.length:1;let selected=null,mode="abstain";if(recent.length===32){if(rate("frozen")<=.10&&frozen<=cap){selected=frozen;mode="frozen";}else if(rate("adaptive")<=.10&&adaptive<=cap){selected=adaptive;mode="adaptive";}else if(fixedRate<=.10&&fr<=cap){selected=fr;mode="fixed";}}
if(selected!==null&&(!Number.isFinite(selected)||selected<0||selected>cap))throw Error("cap violation");if(history.some(x=>x.available>rows[i].t))throw Error("future feedback");records.push({frozen,adaptive,fixed:fr,selected,mode,err:rows[i].err,alarm:recent.length===32&&rate("frozen")>.10});}return records;}

function summarize(records,name){const accepted=records.filter(x=>x[name]!==null),covered=accepted.filter(x=>x.err<=x[name]).length,radii=accepted.map(x=>x[name]).sort((a,b)=>a-b);return {n:records.length,accepted:accepted.length,covered,acceptance:accepted.length/records.length,conditional_coverage:accepted.length?covered/accepted.length:null,covered_fraction_all:covered/records.length,mean_radius_m:accepted.length?radii.reduce((s,x)=>s+x,0)/radii.length:null,p95_radius_m:accepted.length?radii[Math.ceil(.95*radii.length)-1]:null};}

function evaluate(data,model){const results=[];let checks=0;for(const d of data)for(const h of [1,3]){const {rows,eligible}=windows(d.g,d.o,h),fold=model.results.find(x=>x.horizon_s===h).folds.find(f=>f.test_robot===3);for(const delay of [5,30])for(const cap of (h===1?[.25,.5]:[.75,1.5])){const rec=replay(rows,fold,h,delay,cap);for(const cut of [Math.floor(rows.length/3),Math.floor(rows.length*2/3)]){const other=replay(rows.map((x,i)=>i>=cut?{...x,err:x.err+100}:x),fold,h,delay,cap);for(let i=0;i<=cut;i++)for(const key of ["frozen","adaptive","selected","mode","alarm"])if(rec[i][key]!==other[i][key])throw Error("future mutation leakage");checks++;}
const firstAlarm=rec.findIndex(x=>x.alarm);results.push({session:d.session,horizon_s:h,delay_s:delay,cap_m:cap,eligible,accepted_windows:rows.length,first_alarm_elapsed_s:firstAlarm<0?null:rows[firstAlarm].t-rows[0].t,alarm_fraction:rec.filter(x=>x.alarm).length/rec.length,modes:Object.fromEntries(["frozen","adaptive","fixed","abstain"].map(m=>[m,rec.filter(x=>x.mode===m).length])),metrics:Object.fromEntries(["fixed","frozen","adaptive","selected"].map(m=>[m,summarize(rec,m)]))});}}return {results,future_mutation_checks:checks};}
const sources=[
  {
    "session": 4,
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
function blob(b){return crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');}
const modelBytes=fs.readFileSync(new URL('../results/mrclam_robust_group_2026-12-13.json',import.meta.url));
if(blob(modelBytes)!=='6af29b3ef28a2e048f7824d2984e07a2d36774af')throw Error('Frozen model mismatch');
const data=sources.map(s=>{const a=s.files.map((f,i)=>{const b=fs.readFileSync(path.join(process.argv[2],f.path));if(b.length!==f.bytes||blob(b)!==f.sha)throw Error('Source identity mismatch');return parse(b.toString('utf8'),i===0?4:3);});return {session:s.session,g:a[0],o:a[1]};});
console.log(JSON.stringify(evaluate(data,JSON.parse(modelBytes)),null,2));
