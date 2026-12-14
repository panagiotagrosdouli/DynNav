// Run with five local pinned MR.CLAM groundtruth files.
const fs=require('node:fs');const path=require('node:path');
function evaluate(texts) {
 const tracks=texts.map(s=>s.trim().split(/\r?\n/).map(x=>x.trim().split(/\s+/).map(Number)));
 for(const a of tracks)if(a.length!==5000||a.some((r,i)=>r.length!==4||r.some(x=>!Number.isFinite(x))||(i>0&&r[0]<=a[i-1][0])))throw Error("bad data");
 function nearest(a,t){let l=0,h=a.length;while(l<h){const m=(l+h)>>1;if(a[m][0]<t)l=m+1;else h=m;}const r=[a[l-1],a[l]].filter(Boolean).sort((x,y)=>Math.abs(x[0]-t)-Math.abs(y[0]-t))[0];return Math.abs(r[0]-t)<=.05?r:null;}
 const lo=Math.ceil(Math.max(...tracks.map(a=>a[0][0]))+.5),hi=Math.min(...tracks.map(a=>a.at(-1)[0]));
 const dot=(a,b)=>a[0]*b[0]+a[1]*b[1],norm=a=>Math.hypot(...a);
 function project(u,constraints){
  const feasible=x=>constraints.every(c=>dot(c.a,x)>=c.b-1e-8),candidates=[u];
  for(const c of constraints){const n=dot(c.a,c.a);if(n>1e-12){const f=Math.max(0,(c.b-dot(c.a,u))/n);candidates.push(u.map((v,i)=>v+f*c.a[i]));}}
  for(let i=0;i<constraints.length;i++)for(let j=i+1;j<constraints.length;j++){let p=constraints[i],q=constraints[j],det=p.a[0]*q.a[1]-p.a[1]*q.a[0];if(Math.abs(det)>1e-10)candidates.push([(p.b*q.a[1]-p.a[1]*q.b)/det,(p.a[0]*q.b-p.b*q.a[0])/det]);}
  const eligible=candidates.filter(feasible).sort((a,b)=>norm(a.map((x,i)=>x-u[i]))-norm(b.map((x,i)=>x-u[i])));return eligible[0]??null;
 }
 const alpha=1.5,radii=[.3,.4,.5],byRadius=radii.map(radius=>({radius,rows:[]}));
 let snapshots=0;
 for(let t=lo;t<=hi;t++){const now=tracks.map(a=>nearest(a,t)),past=tracks.map(a=>nearest(a,t-.5));if(now.some(x=>!x)||past.some(x=>!x))continue;snapshots++;
  for(let i=0;i<5;i++){const p=now[i],q=past[i],dt=p[0]-q[0];if(dt<=0)throw Error("nonpositive dt");const u=[(p[1]-q[1])/dt,(p[2]-q[2])/dt];
   for(const set of byRadius){const constraints=now.filter((_,j)=>j!==i).map(o=>{const delta=[p[1]-o[1],p[2]-o[2]],d=norm(delta);return {a:delta.map(x=>x/(d+1e-8)),b:-alpha*(d-set.radius),d};});const h=Math.min(...constraints.map(c=>c.d-set.radius));const x=project(u,constraints);const margin=x?Math.min(...constraints.map(c=>dot(c.a,x)-c.b)):null;const rawMargin=Math.min(...constraints.map(c=>dot(c.a,u)-c.b));if(x&&margin< -1.01e-8)throw Error("invalid projection");
    set.rows.push({time_s:t,robot:i+1,min_center_margin_m:h,raw_constraint_margin_m_s:rawMargin,projected_feasible:!!x,projected_constraint_margin_m_s:margin,velocity_correction_m_s:x?norm(x.map((v,k)=>v-u[k])):null});
   }
  }
 }
 if(!snapshots)throw Error("no sync");
 return {rows:tracks.reduce((s,a)=>s+a.length,0),snapshots,alpha,results:byRadius.map(s=>({radius_m:s.radius,robot_snapshots:s.rows.length,initial_center_margin_negative:s.rows.filter(x=>x.min_center_margin_m<0).length,observed_velocity_proxy_violations:s.rows.filter(x=>x.raw_constraint_margin_m_s< -1e-8).length,projection_feasible:s.rows.filter(x=>x.projected_feasible).length,corrections:s.rows.filter(x=>x.velocity_correction_m_s!==null&&x.velocity_correction_m_s>1e-8).length,max_correction_m_s:Math.max(0,...s.rows.map(x=>x.velocity_correction_m_s??0)),min_observed_center_margin_m:Math.min(...s.rows.map(x=>x.min_center_margin_m)),rows:s.rows}))};
}
if(!process.argv[2])throw Error('dataset directory required');const texts=Array.from({length:5},(_,i)=>fs.readFileSync(path.join(process.argv[2],`Robot${i+1}_Groundtruth.dat`),'utf8').split(/\r?\n/).slice(20004,25004).join('\n'));
console.log(JSON.stringify(evaluate(texts),null,2));
