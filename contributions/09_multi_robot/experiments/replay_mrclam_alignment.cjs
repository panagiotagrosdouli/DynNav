// Reproduce from five full pinned MR.CLAM groundtruth files, in robot order.
// node replay_mrclam_alignment.cjs /path/to/MRCLAM_Dataset1
const fs=require('node:fs');const path=require('node:path');
function evaluate(texts) {
 const tracks=texts.map(s=>s.trim().split(/\r?\n/).map(x=>x.trim().split(/\s+/).map(Number)));
 for(const a of tracks){if(a.length!==5000||a.some((r,i)=>r.length!==4||r.some(x=>!Number.isFinite(x))||(i>0&&r[0]<=a[i-1][0])))throw Error("bad data");}
 const quant=(a,p)=>{if(!a.length)return null;const b=[...a].sort((x,y)=>x-y);return b[Math.floor((b.length-1)*p)];};
 const nearest=(a,t,tol)=>{let l=0,h=a.length;while(l<h){const m=(l+h)>>1;if(a[m][0]<t)l=m+1;else h=m;}const r=[a[l-1],a[l]].filter(Boolean).sort((x,y)=>Math.abs(x[0]-t)-Math.abs(y[0]-t))[0];return Math.abs(r[0]-t)<=tol?r:null;};
 const lo=Math.ceil(Math.max(...tracks.map(a=>a[0][0]))*10)/10,hi=Math.min(...tracks.map(a=>a.at(-1)[0]));
 const proximity=[.01,.025,.05].map(tol=>{let accepted=0,attempted=0;let pairs=Array.from({length:5},(_,i)=>Array.from({length:5-i-1},(_,k)=>({pair:`${i+1}-${i+k+2}`,i,j:i+k+1,dist:[]}))).flat();for(let n=0;lo+n/10<=hi;n++){const t=lo+n/10;attempted++;const a=tracks.map(x=>nearest(x,t,tol));if(a.some(x=>!x))continue;accepted++;for(const p of pairs)p.dist.push(Math.hypot(a[p.i][1]-a[p.j][1],a[p.i][2]-a[p.j][2]));}return {tolerance_s:tol,attempted,accepted,pairs:pairs.map(p=>({pair:p.pair,min_center_distance_m:quant(p.dist,0),p05_center_distance_m:quant(p.dist,.05),below_0_5m_samples:p.dist.filter(x=>x<.5).length}))};});
 const prediction=tracks.map((a,i)=>{const errors=[[],[]];let n=0;for(let t=Math.ceil(a[0][0])+1;t+1<=a.at(-1)[0];t+=2){const p=nearest(a,t-1,.05),q=nearest(a,t,.05),r=nearest(a,t+1,.05);if(!p||!q||!r)continue;const dt=q[0]-p[0],h=r[0]-q[0];if(dt<=0||h<=0)continue;errors[0].push(Math.hypot(r[1]-q[1],r[2]-q[2]));errors[1].push(Math.hypot(r[1]-q[1]-(q[1]-p[1])*h/dt,r[2]-q[2]-(q[2]-p[2])*h/dt));n++;}const rmse=x=>Math.sqrt(x.reduce((s,v)=>s+v*v,0)/x.length);return {robot:i+1,windows:n,persistence_rmse_m:n?rmse(errors[0]):null,constant_velocity_rmse_m:n?rmse(errors[1]):null};});
 return {rows:tracks.reduce((s,a)=>s+a.length,0),track_summary:tracks.map((a,i)=>({robot:i+1,rows:a.length,start_s:a[0][0],end_s:a.at(-1)[0],duration_s:a.at(-1)[0]-a[0][0],median_sample_gap_s:quant(a.slice(1).map((r,k)=>r[0]-a[k][0]),.5)})),overlap_s:Math.max(0,hi-lo),proximity,prediction};
}
const root=process.argv[2];if(!root)throw Error('dataset directory required');
const texts=Array.from({length:5},(_,i)=>fs.readFileSync(path.join(root,`Robot${i+1}_Groundtruth.dat`),'utf8').split(/\r?\n/).slice(20004,25004).join('\n'));
console.log(JSON.stringify(evaluate(texts),null,2));
