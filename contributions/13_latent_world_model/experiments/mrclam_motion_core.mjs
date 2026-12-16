// Shared body-frame motion alignment and residual dynamics for C13.
export const wrap=x=>Math.atan2(Math.sin(x),Math.cos(x));
export function twist(v,w){return Math.abs(w)<1e-8?[v,0,w]:[v*Math.sin(w)/w,v*(1-Math.cos(w))/w,wrap(w)]}
export function compose(a,b){return [a[0]+Math.cos(a[2])*b[0]-Math.sin(a[2])*b[1],a[1]+Math.sin(a[2])*b[0]+Math.cos(a[2])*b[1],wrap(a[2]+b[2])]}

export function prepareMotionOrigins(data,horizons=[1,3,5],history=3){
 function parse(f){const rows=f.content.split(/\r?\n/).filter(s=>s.trim()&&!s.startsWith("#")).map(s=>s.trim().split(/\s+/).map(Number));const n=f.type==="Groundtruth"?4:3;if(rows.length<10000||rows.some((r,i)=>r.length!==n||r.some(x=>!Number.isFinite(x))||(i>0&&r[0]<rows[i-1][0])))throw Error("bad source "+f.path);return rows}
 function prior(a,t){let l=0,h=a.length;while(l<h){let m=(l+h)>>1;if(a[m][0]<=t)l=m+1;else h=m}return l?a[l-1]:null}
 function nearest(a,t){let l=0,h=a.length;while(l<h){let m=(l+h)>>1;if(a[m][0]<t)l=m+1;else h=m}return l===0?a[0]:l===a.length?a.at(-1):Math.abs(a[l][0]-t)<Math.abs(a[l-1][0]-t)?a[l]:a[l-1]}
 function delta(a,b){let x=b[1]-a[1],y=b[2]-a[2];return [x*Math.cos(a[3])+y*Math.sin(a[3]),-x*Math.sin(a[3])+y*Math.cos(a[3]),wrap(b[3]-a[3])]}
 const streams=Array.from({length:5},(_,i)=>({id:i+1,gt:parse(data.find(f=>f.robot===i+1&&f.type==="Groundtruth")),od:parse(data.find(f=>f.robot===i+1&&f.type==="Odometry"))}));
 const byRobot=streams.map(s=>{let rows=[],skips=0;const start=Math.ceil(Math.max(s.gt[0][0],s.od[0][0]))+history,end=Math.floor(s.gt.at(-1)[0])-Math.max(...horizons);
 for(let t=start;t<=end;t++){
  let poses=Array.from({length:history+1},(_,i)=>prior(s.gt,t-history+i)),cmd=prior(s.od,t),future=horizons.map(h=>nearest(s.gt,t+h));
  if(!cmd||t-cmd[0]>.1||poses.some((p,i)=>!p||t-history+i-p[0]>.05)||future.some((p,i)=>Math.abs(p[0]-t-horizons[i])>.05)){skips++;continue}
  const hist=poses.slice(1).map((p,i)=>delta(poses[i],p)),control=cmd.slice(1),y=delta(poses.at(-1),future[0]),truth=future.map(p=>delta(poses.at(-1),p));
  rows.push({t,hist,control,y,truth})
 }
 if(rows.length<1000)throw Error("too few valid origins");return {robot:s.id,rows,skips,groundtruth:s.gt.length,odometry:s.od.length}});

 return byRobot;
}
 function solve(A,b){let M=A.map((r,i)=>[...r,b[i]]),n=b.length;for(let i=0;i<n;i++){let p=i;for(let j=i+1;j<n;j++)if(Math.abs(M[j][i])>Math.abs(M[p][i]))p=j;[M[i],M[p]]=[M[p],M[i]];if(Math.abs(M[i][i])<1e-10)throw Error("singular");let s=M[i][i];for(let j=i;j<=n;j++)M[i][j]/=s;for(let k=0;k<n;k++)if(k!==i){let f=M[k][i];for(let j=i;j<=n;j++)M[k][j]-=f*M[i][j]}}return M.map(r=>r[n])}
 const features=(ctrl,hist,useHistory)=>[...ctrl,...(useHistory?hist.flat():[])];
export function fitResidual(rows,useHistory){
  const n=rows.length,X=rows.map(r=>features(r.control,r.hist,useHistory)),Y=rows.map(r=>{let a=twist(...r.control);return [r.y[0]-a[0],r.y[1]-a[1],wrap(r.y[2]-a[2])]});
  const d=X[0].length,mean=Array.from({length:d},(_,j)=>X.reduce((s,x)=>s+x[j],0)/n),sd=mean.map((m,j)=>Math.max(1e-6,Math.sqrt(X.reduce((s,x)=>s+(x[j]-m)**2,0)/n))),Z=X.map(x=>[1,...x.map((v,j)=>(v-mean[j])/sd[j])]),A=Array.from({length:d+1},()=>Array(d+1).fill(0)),B=Array.from({length:3},()=>Array(d+1).fill(0));
  for(let i=0;i<n;i++)for(let j=0;j<=d;j++){for(let k=0;k<=d;k++)A[j][k]+=Z[i][j]*Z[i][k];for(let k=0;k<3;k++)B[k][j]+=Z[i][j]*Y[i][k]}
  for(let j=1;j<=d;j++)A[j][j]+=.01*n;
  const W=B.map(b=>solve(A,b));
  return {mean,sd,W,predict:(ctrl,hist)=>{let z=[1,...features(ctrl,hist,useHistory).map((v,j)=>(v-mean[j])/sd[j])],a=twist(...ctrl),p=a.map((v,k)=>v+W[k].reduce((s,w,j)=>s+w*z[j],0));p[2]=wrap(p[2]);return p}};
 }
