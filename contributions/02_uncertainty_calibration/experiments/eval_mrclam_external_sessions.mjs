// Evaluate frozen C02 MLP on two real MR.CLAM external sessions.
import fs from 'node:fs';
import crypto from 'node:crypto';
import path from 'node:path';
function evaluate(graw,oraw,model){
 function parse(s,n){let out=[];for(let t of s.split(/\r?\n/)){t=t.trim();if(!t||t.startsWith("#"))continue;let a=t.split(/\s+/).map(Number);if(a.length!==n||!a.every(Number.isFinite)||out.length&&a[0]<out.at(-1)[0])throw Error("bad row");out.push(a)}return out}
 const g=parse(graw,4),o=parse(oraw,3);
 function windows(h){let out=[],gi=0,oi=0;const start=Math.ceil(Math.max(g[0][0],o[0][0])),end=Math.floor(Math.min(g.at(-1)[0],o.at(-1)[0]));function nearest(t){while(gi+1<g.length&&Math.abs(g[gi+1][0]-t)<=Math.abs(g[gi][0]-t))gi++;return g[gi]}let a=nearest(start);for(let t=start;t+h<=end;t+=h){let b=nearest(t+h);while(oi+1<o.length&&o[oi+1][0]<=a[0])oi++;let u=o[oi];if(Math.abs(a[0]-t)<=.05&&Math.abs(b[0]-(t+h))<=.05&&u[0]<=a[0]&&a[0]-u[0]<=.1){let dt=b[0]-a[0],v=u[1],w=u[2],th=a[3],dx,dy;if(Math.abs(w)<1e-8){dx=v*dt*Math.cos(th);dy=v*dt*Math.sin(th)}else{dx=v/w*(Math.sin(th+w*dt)-Math.sin(th));dy=v/w*(Math.cos(th)-Math.cos(th+w*dt))}out.push([Math.abs(v),Math.abs(w),Math.hypot(b[1]-a[1]-dx,b[2]-a[2]-dy)])}a=b}return out}
 const clamp=(v,l,h)=>Math.max(l,Math.min(h,v));
 function bound(r,f){const {center,scale}=f.normalization,w=f.weights,x=[clamp((r[0]-center[0])/scale[0],-10,10),clamp((r[1]-center[1])/scale[1],-10,10),1],a=Array.from({length:8},(_,k)=>Math.max(0,x.reduce((s,t,l)=>s+t*w[3*k+l],0))),b=Array.from({length:8},(_,k)=>Math.max(0,w[24+9*k+8]+a.reduce((s,t,l)=>s+t*w[24+9*k+l],0))),mu=w[104]+b.reduce((s,t,l)=>s+t*w[96+l],0),ls=clamp(w[113]+b.reduce((s,t,l)=>s+t*w[105+l],0),-5,2);return Math.max(0,center[2]+scale[2]*mu+f.calibration_quantile*scale[2]*Math.exp(ls))}
 const results=[];for(const h of [1,3]){const rows=windows(h),f=model.folds.find(f=>f.horizon_s===h&&f.test_robot===3);if(!f||!rows.length)throw Error("missing rows/model");let covered=0,fixed=0,sum=0;for(const r of rows){let b=bound(r,f);if(!Number.isFinite(b))throw Error("nonfinite");covered+=+(r[2]<=b);fixed+=+(r[2]<=f.fixed_bound_m);sum+=b}results.push({horizon_s:h,n:rows.length,neural_covered:covered,neural_coverage:covered/rows.length,fixed_covered:fixed,fixed_coverage:fixed/rows.length,neural_mean_upper_m:sum/rows.length,fixed_mean_upper_m:f.fixed_bound_m,train_robots:f.train_robots,cal_robot:f.cal_robot,original_test_robot:f.test_robot})}
 return {groundtruth_rows:g.length,odometry_rows:o.length,start_timestamp:g[0][0],end_timestamp:g.at(-1)[0],results};
}
const manifest=[{"session":"Dataset4 Robot3 (mirror attribution)","dir":"0.Dataset0","blobs":["0a58f51ae0b4dafbfaea747ea3563980993fec86","a06f50cb27783a9d6ee56de446a23662ff410c54"],"bytes":[4812695,3275871]},{"session":"Dataset9 Robot3 (mirror attribution)","dir":"0.Dataset1","blobs":["a3fee36036087ce31443ea1b530150176835d379","cdd1e34d7eb20bd08037fa1464485f6d1417e80d"],"bytes":[7206122,393408]}];
const model=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const root=process.argv[3];
const results=manifest.map(s=>{const d=['Groundtruth.dat','Odometry.dat'].map((f,i)=>{const b=fs.readFileSync(path.join(root,s.dir,f));if(b.length!==s.bytes[i]||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==s.blobs[i])throw Error('source identity mismatch');return b.toString('utf8')});return {...s,...evaluate(...d,model)}});
console.log(JSON.stringify(results,null,2));
