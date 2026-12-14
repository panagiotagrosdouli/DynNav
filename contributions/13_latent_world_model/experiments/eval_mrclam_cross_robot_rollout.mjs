import fs from 'node:fs';
import crypto from 'node:crypto';
import path from 'node:path';
function evaluate(data){
 const wrap=x=>Math.atan2(Math.sin(x),Math.cos(x)),horizons=[1,3,5],history=3;
 function parse(f){const rows=f.content.split(/\r?\n/).filter(s=>s.trim()&&!s.startsWith("#")).map(s=>s.trim().split(/\s+/).map(Number));const n=f.type==="Groundtruth"?4:3;if(rows.length<10000||rows.some((r,i)=>r.length!==n||r.some(x=>!Number.isFinite(x))||(i>0&&r[0]<rows[i-1][0])))throw Error("bad source "+f.path);return rows}
 function prior(a,t){let l=0,h=a.length;while(l<h){let m=(l+h)>>1;if(a[m][0]<=t)l=m+1;else h=m}return l?a[l-1]:null}
 function nearest(a,t){let l=0,h=a.length;while(l<h){let m=(l+h)>>1;if(a[m][0]<t)l=m+1;else h=m}return l===0?a[0]:l===a.length?a.at(-1):Math.abs(a[l][0]-t)<Math.abs(a[l-1][0]-t)?a[l]:a[l-1]}
 function delta(a,b){let x=b[1]-a[1],y=b[2]-a[2];return [x*Math.cos(a[3])+y*Math.sin(a[3]),-x*Math.sin(a[3])+y*Math.cos(a[3]),wrap(b[3]-a[3])]}
 function twist(v,w){return Math.abs(w)<1e-8?[v,0,w]:[v*Math.sin(w)/w,v*(1-Math.cos(w))/w,wrap(w)]}
 function compose(a,b){return [a[0]+Math.cos(a[2])*b[0]-Math.sin(a[2])*b[1],a[1]+Math.sin(a[2])*b[0]+Math.cos(a[2])*b[1],wrap(a[2]+b[2])]}
 const streams=Array.from({length:5},(_,i)=>({id:i+1,gt:parse(data.find(f=>f.robot===i+1&&f.type==="Groundtruth")),od:parse(data.find(f=>f.robot===i+1&&f.type==="Odometry"))}));
 const byRobot=streams.map(s=>{let rows=[],skips=0;const start=Math.ceil(Math.max(s.gt[0][0],s.od[0][0]))+history,end=Math.floor(s.gt.at(-1)[0])-5;
 for(let t=start;t<=end;t++){
  let poses=Array.from({length:history+1},(_,i)=>prior(s.gt,t-history+i)),cmd=prior(s.od,t),future=horizons.map(h=>nearest(s.gt,t+h));
  if(!cmd||t-cmd[0]>.1||poses.some((p,i)=>!p||t-history+i-p[0]>.05)||future.some((p,i)=>Math.abs(p[0]-t-horizons[i])>.05)){skips++;continue}
  const hist=poses.slice(1).map((p,i)=>delta(poses[i],p)),control=cmd.slice(1),y=delta(poses.at(-1),future[0]),truth=future.map(p=>delta(poses.at(-1),p));
  rows.push({t,hist,control,y,truth})
 }
 if(rows.length<1000)throw Error("too few valid origins");return {robot:s.id,rows,skips,groundtruth:s.gt.length,odometry:s.od.length}});
 function solve(A,b){let M=A.map((r,i)=>[...r,b[i]]),n=b.length;for(let i=0;i<n;i++){let p=i;for(let j=i+1;j<n;j++)if(Math.abs(M[j][i])>Math.abs(M[p][i]))p=j;[M[i],M[p]]=[M[p],M[i]];if(Math.abs(M[i][i])<1e-10)throw Error("singular");let s=M[i][i];for(let j=i;j<=n;j++)M[i][j]/=s;for(let k=0;k<n;k++)if(k!==i){let f=M[k][i];for(let j=i;j<=n;j++)M[k][j]-=f*M[i][j]}}return M.map(r=>r[n])}
 const features=(ctrl,hist,useHistory)=>[...ctrl,...(useHistory?hist.flat():[])];
 function fit(rows,useHistory){
  const n=rows.length,X=rows.map(r=>features(r.control,r.hist,useHistory)),Y=rows.map(r=>{let a=twist(...r.control);return [r.y[0]-a[0],r.y[1]-a[1],wrap(r.y[2]-a[2])]});
  const d=X[0].length,mean=Array.from({length:d},(_,j)=>X.reduce((s,x)=>s+x[j],0)/n),sd=mean.map((m,j)=>Math.max(1e-6,Math.sqrt(X.reduce((s,x)=>s+(x[j]-m)**2,0)/n))),Z=X.map(x=>[1,...x.map((v,j)=>(v-mean[j])/sd[j])]),A=Array.from({length:d+1},()=>Array(d+1).fill(0)),B=Array.from({length:3},()=>Array(d+1).fill(0));
  for(let i=0;i<n;i++)for(let j=0;j<=d;j++){for(let k=0;k<=d;k++)A[j][k]+=Z[i][j]*Z[i][k];for(let k=0;k<3;k++)B[k][j]+=Z[i][j]*Y[i][k]}
  for(let j=1;j<=d;j++)A[j][j]+=.01*n;
  const W=B.map(b=>solve(A,b));
  return {mean,sd,W,predict:(ctrl,hist)=>{let z=[1,...features(ctrl,hist,useHistory).map((v,j)=>(v-mean[j])/sd[j])],a=twist(...ctrl),p=a.map((v,k)=>v+W[k].reduce((s,w,j)=>s+w*z[j],0));p[2]=wrap(p[2]);return p}};
 }
 const names=["constant_twist","last_motion","instantaneous_residual","recurrent_history_residual"],blank=()=>({n:0,translation_sq:0,heading_sq:0,translation_abs:0,heading_abs:0}),pooled=Object.fromEntries(horizons.map(h=>[h,Object.fromEntries(names.map(m=>[m,blank()]))]));
 const summary=a=>({n:a.n,translation_rmse_m:Math.sqrt(a.translation_sq/a.n),heading_rmse_rad:Math.sqrt(a.heading_sq/a.n),translation_mean_error_m:a.translation_abs/a.n,heading_mae_rad:a.heading_abs/a.n});
 const folds=[];
 for(const test of byRobot){
  const train=byRobot.filter(s=>s.robot!==test.robot).flatMap(s=>s.rows),instant=fit(train,false),rec=fit(train,true),metrics=Object.fromEntries(horizons.map(h=>[h,Object.fromEntries(names.map(m=>[m,blank()]))]));
  for(let row of test.rows)for(const m of names){
   let p=[0,0,0],hist=row.hist.map(x=>x.slice());
   for(let h=1;h<=5;h++){
    let step=m==="constant_twist"?twist(...row.control):m==="last_motion"?row.hist.at(-1):m==="instantaneous_residual"?instant.predict(row.control,hist):rec.predict(row.control,hist);
    if(step.some(v=>!Number.isFinite(v)))throw Error("nonfinite prediction");
    p=compose(p,step);hist=[...hist.slice(1),step];let k=horizons.indexOf(h);
    if(k>=0){let a=row.truth[k],e=Math.hypot(p[0]-a[0],p[1]-a[1]),w=Math.abs(wrap(p[2]-a[2]));for(let z of [metrics[h][m],pooled[h][m]]){z.n++;z.translation_sq+=e*e;z.heading_sq+=w*w;z.translation_abs+=e;z.heading_abs+=w}}
   }
  }
  const clean=m=>({mean:m.mean,sd:m.sd,W:m.W});
  folds.push({test_robot:test.robot,train_robots:byRobot.filter(s=>s.robot!==test.robot).map(s=>s.robot),train_origins:train.length,test_origins:test.rows.length,metrics:Object.fromEntries(horizons.map(h=>[h,Object.fromEntries(names.map(m=>[m,summary(metrics[h][m])]))])),models:{instantaneous:clean(instant),recurrent_history:clean(rec)}});
 }
 return {robots:byRobot.map(({rows,...s})=>({...s,eligible_origins:rows.length})),folds,pooled:Object.fromEntries(horizons.map(h=>[h,Object.fromEntries(names.map(m=>[m,summary(pooled[h][m])]))]))};
}
const metadata={
  "contribution": "C13",
  "date": "2026-12-10",
  "evidence_class": "trained_cross_robot_recursive_body_frame_motion_prediction",
  "source": {
    "repository": "1988kramer/UTIAS-practice",
    "ref": "ed9ec8192b803c90aa0335b6c77850f17e5e8f4c",
    "original": "https://asrl.utias.utoronto.ca/datasets/mrclam/",
    "manifest": [
      {
        "robot": 1,
        "type": "Groundtruth",
        "path": "MRCLAM_Dataset1/Robot1_Groundtruth.dat",
        "sha": "637aaf3a208a87d7825ed56aa8ee67bd058e52ab",
        "ascii_bytes": 4582218
      },
      {
        "robot": 1,
        "type": "Odometry",
        "path": "MRCLAM_Dataset1/Robot1_Odometry.dat",
        "sha": "b81761b0665cd7ffc19e8fb2b925d8a3ff7711bd",
        "ascii_bytes": 3328485
      },
      {
        "robot": 2,
        "type": "Groundtruth",
        "path": "MRCLAM_Dataset1/Robot2_Groundtruth.dat",
        "sha": "9df50a46074d8dc541148fa4e40c8e4385a56bff",
        "ascii_bytes": 4877839
      },
      {
        "robot": 2,
        "type": "Odometry",
        "path": "MRCLAM_Dataset1/Robot2_Odometry.dat",
        "sha": "825c939aed1c6bc7a7860ea0775e4f2f5d4301db",
        "ascii_bytes": 3224309
      },
      {
        "robot": 3,
        "type": "Groundtruth",
        "path": "MRCLAM_Dataset1/Robot3_Groundtruth.dat",
        "sha": "f4ac198ed36495f26f5902ced5731d104eba4317",
        "ascii_bytes": 5000487
      },
      {
        "robot": 3,
        "type": "Odometry",
        "path": "MRCLAM_Dataset1/Robot3_Odometry.dat",
        "sha": "3bcd4bffdba80f19ba60188bfe069af70fef58ce",
        "ascii_bytes": 3310159
      },
      {
        "robot": 4,
        "type": "Groundtruth",
        "path": "MRCLAM_Dataset1/Robot4_Groundtruth.dat",
        "sha": "20777318eae36b45b5dce5fb9c2bc0c0878b47c8",
        "ascii_bytes": 5126974
      },
      {
        "robot": 4,
        "type": "Odometry",
        "path": "MRCLAM_Dataset1/Robot4_Odometry.dat",
        "sha": "f4453a1b6ff821856461b6d0ad49862792dcc7c5",
        "ascii_bytes": 3400633
      },
      {
        "robot": 5,
        "type": "Groundtruth",
        "path": "MRCLAM_Dataset1/Robot5_Groundtruth.dat",
        "sha": "105db567b2a40a6dfaadca537e02cf42915edee0",
        "ascii_bytes": 4801688
      },
      {
        "robot": 5,
        "type": "Odometry",
        "path": "MRCLAM_Dataset1/Robot5_Odometry.dat",
        "sha": "b9e1822a8632dab15c8b1a004a1fa9e01b39e305",
        "ascii_bytes": 3424909
      }
    ]
  },
  "protocol": {
    "split": "leave one physical robot out, same recorded session",
    "horizons_s": [
      1,
      3,
      5
    ],
    "history_steps": 3,
    "initial_pose_max_age_s": 0.05,
    "initial_velocity_max_age_s": 0.1,
    "target_alignment_tolerance_s": 0.05,
    "ridge": 0.01,
    "future_control": "hold last observed odometry velocity constant for all methods; no future velocities supplied"
  },
  "limitations": [
    "Five robots from one shared recording session, overlapping forecast origins and correlated folds; no independent sites or uncertainty intervals.",
    "Known groundtruth initial pose and past three motion increments. Odometry is observed velocity, not command or intervention; fixed future velocity is a counterfactual forecasting assumption, not true future control. Groundtruth target nearest nominal time. Body-frame increments ignore small timestamp jitter.",
    "Actual learned linear residual dynamics, recursively fed predicted motion; not original C13 GRU/RSSM, latent posterior, stochastic world model, or deployed planner. No onboard localization, hardware actuation, or safety guarantees.",
    "Pinned third-party source mirror, original archive and dataset terms not independently verified. CLI/CI pending; no raw data redistribution."
  ],
  "physical_robot_trials": 0
};
const data=metadata.source.manifest.map(f=>{let b=fs.readFileSync(path.join(process.argv[2],path.basename(f.path)));if(b.length!==f.ascii_bytes||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==f.sha)throw Error('source identity mismatch');return {...f,content:b.toString('utf8')};});
fs.writeFileSync(process.argv[3],JSON.stringify({...metadata,...evaluate(data)},null,2)+'\n');
