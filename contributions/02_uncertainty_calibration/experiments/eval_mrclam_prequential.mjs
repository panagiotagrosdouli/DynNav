// C02 causal prequential calibration, retrospective exploratory evaluation.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
function evaluate(graw,oraw,model){
 function parse(s,n){let out=[];for(let t of s.split(/\r?\n/)){t=t.trim();if(!t||t.startsWith("#"))continue;let a=t.split(/\s+/).map(Number);if(a.length!==n||!a.every(Number.isFinite)||out.length&&a[0]<out.at(-1)[0])throw Error("bad row");out.push(a)}return out}
 const g=parse(graw,4),o=parse(oraw,3);
 function windows(h){let out=[],gi=0,oi=0;const start=Math.ceil(Math.max(g[0][0],o[0][0])),end=Math.floor(Math.min(g.at(-1)[0],o.at(-1)[0]));function nearest(t){while(gi+1<g.length&&Math.abs(g[gi+1][0]-t)<=Math.abs(g[gi][0]-t))gi++;return g[gi]}let a=nearest(start);for(let t=start;t+h<=end;t+=h){let b=nearest(t+h);while(oi+1<o.length&&o[oi+1][0]<=a[0])oi++;let u=o[oi];if(Math.abs(a[0]-t)<=.05&&Math.abs(b[0]-(t+h))<=.05&&u[0]<=a[0]&&a[0]-u[0]<=.1){let dt=b[0]-a[0],v=u[1],w=u[2],th=a[3],dx,dy;if(Math.abs(w)<1e-8){dx=v*dt*Math.cos(th);dy=v*dt*Math.sin(th)}else{dx=v/w*(Math.sin(th+w*dt)-Math.sin(th));dy=v/w*(Math.cos(th)-Math.cos(th+w*dt))}out.push([Math.abs(v),Math.abs(w),Math.hypot(b[1]-a[1]-dx,b[2]-a[2]-dy),a[0],b[0]])}a=b}return out}
 const clamp=(v,l,h)=>Math.max(l,Math.min(h,v));
 function prediction(r,f){const {center,scale}=f.normalization,w=f.weights,x=[clamp((r[0]-center[0])/scale[0],-10,10),clamp((r[1]-center[1])/scale[1],-10,10),1],a=Array.from({length:8},(_,k)=>Math.max(0,x.reduce((s,t,l)=>s+t*w[3*k+l],0))),b=Array.from({length:8},(_,k)=>Math.max(0,w[24+9*k+8]+a.reduce((s,t,l)=>s+t*w[24+9*k+l],0))),mu=w[104]+b.reduce((s,t,l)=>s+t*w[96+l],0),ls=clamp(w[113]+b.reduce((s,t,l)=>s+t*w[105+l],0),-5,2);return [center[2]+scale[2]*mu,scale[2]*Math.exp(ls)]}
 const target=.05,buffer=128,gamma=.005,cut=(g[0][0]+g.at(-1)[0])/2;
 function quantile(a,alpha){let k=Math.ceil((a.length+1)*(1-alpha));if(k>a.length)return Infinity;if(k<1)return -Infinity;return [...a].sort((a,b)=>a-b)[k-1]}
 function statistics(rows,bounds){let covered=0,abstain=0,radii=[],empty=0;for(let i=0;i<rows.length;i++){let b=bounds[i];if(b===Infinity){abstain++;continue}if(b===-Infinity){empty++;continue}if(!Number.isFinite(b)||b<0)throw Error("invalid bound");radii.push(b);if(rows[i][2]<=b)covered++}radii.sort((a,b)=>a-b);return {n:rows.length,covered_finite:covered,abstain_unbounded:abstain,empty_set:empty,finite_coverage:covered/(rows.length-abstain),operational_coverage:covered/rows.length,mean_finite_radius_m:radii.reduce((a,b)=>a+b,0)/radii.length,p95_finite_radius_m:radii[Math.ceil(.95*radii.length)-1]}}
 let results=[];
 for(const h of [1,3]){
  const rows=windows(h),f=model.folds.find(f=>f.horizon_s===h&&f.test_robot===3),cal=rows.filter(r=>r[4]<cut),test=rows.filter(r=>r[3]>=cut),cp=cal.map(r=>prediction(r,f)),tp=test.map(r=>prediction(r,f));
  if(cal.length<buffer||!test.length)throw Error("insufficient data");
  const bounds={frozen_neural:tp.map(([m,s])=>Math.max(0,m+f.calibration_quantile*s)),frozen_fixed:tp.map(()=>f.fixed_bound_m),half_neural:tp.map(([m,s])=>Math.max(0,m+quantile(cal.map((r,i)=>(r[2]-cp[i][0])/cp[i][1]),target)*s)),half_fixed:tp.map(()=>quantile(cal.map(r=>r[2]),target))};
  for(const kind of ["neural","fixed"])for(const adaptive of [false,true]){
   const score=(r,p)=>kind==="neural"?(r[2]-p[0])/p[1]:r[2];
   const history=cal.map((r,i)=>score(r,cp[i])).slice(-buffer);let alpha=target,queue=[],out=[];
   for(let i=0;i<test.length;i++){
    const r=test[i],p=tp[i];
    while(queue.length&&queue[0].end<=r[3]){const q=queue.shift();history.push(q.score);if(history.length>buffer)history.shift();if(adaptive)alpha+=gamma*(target-q.miss)}
    const q=quantile(history,adaptive?alpha:target);
    const b=!Number.isFinite(q)?q:Math.max(0,kind==="neural"?p[0]+q*p[1]:q);
    out.push(b);
    // Queue the outcome; it cannot affect predictions until its end timestamp.
    queue.push({end:r[4],score:score(r,p),miss:+(r[2]>b)});
   }
   bounds[(adaptive?"adaptive_":"rolling_")+kind]=out;
  }
  results.push({horizon_s:h,calibration_n:cal.length,test_n:test.length,cut,stats:Object.fromEntries(Object.entries(bounds).map(([k,b])=>[k,statistics(test,b)]))});
 }
 return results;
}
const manifest=[{"session":"Dataset4 Robot3 (mirror attribution)","dir":"0.Dataset0","blobs":["0a58f51ae0b4dafbfaea747ea3563980993fec86","a06f50cb27783a9d6ee56de446a23662ff410c54"],"bytes":[4812695,3275871]},{"session":"Dataset9 Robot3 (mirror attribution)","dir":"0.Dataset1","blobs":["a3fee36036087ce31443ea1b530150176835d379","cdd1e34d7eb20bd08037fa1464485f6d1417e80d"],"bytes":[7206122,393408]}];
const model=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const results=manifest.map(s=>{const d=['Groundtruth.dat','Odometry.dat'].map((f,i)=>{const b=fs.readFileSync(path.join(process.argv[3],s.dir,f));if(b.length!==s.bytes[i]||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==s.blobs[i])throw Error('source identity mismatch');return b.toString('utf8')});return {...s,results:evaluate(...d,model)}});
console.log(JSON.stringify(results,null,2));
