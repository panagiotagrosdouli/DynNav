// Reproduce numerical computation from ten local MRCLAM_Dataset1 .dat files.
import fs from 'node:fs';
import crypto from 'node:crypto';
import path from 'node:path';
const manifest=[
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
];
function experiment(data){
 const wrap=x=>Math.atan2(Math.sin(x),Math.cos(x));
 function parse(f){const rows=f.content.split(/\r?\n/).filter(s=>s.trim()&&!s.startsWith("#")).map(s=>s.trim().split(/\s+/).map(Number));const n=f.type==="Groundtruth"?4:3;if(rows.length<10000||rows.some((r,i)=>r.length!==n||r.some(x=>!Number.isFinite(x))||(i>0&&r[0]<rows[i-1][0])))throw Error("Invalid source "+f.path);return rows;}
 const streams=[];for(let i=1;i<=5;i++){const gt=parse(data.find(f=>f.robot===i&&f.type==="Groundtruth")),od=parse(data.find(f=>f.robot===i&&f.type==="Odometry"));streams.push({i,gt,od});}
 function nearest(a,t){let l=0,h=a.length;while(l<h){let m=(l+h)>>1;if(a[m][0]<t)l=m+1;else h=m;}return l===0?a[0]:l===a.length?a.at(-1):Math.abs(a[l][0]-t)<Math.abs(a[l-1][0]-t)?a[l]:a[l-1];}
 function prior(a,t){let l=0,h=a.length;while(l<h){let m=(l+h)>>1;if(a[m][0]<=t)l=m+1;else h=m;}return l?a[l-1]:null;}
 const byRobot=streams.map(({i,gt,od})=>{let rows=[];for(let t=Math.ceil(Math.max(gt[0][0],od[0][0]));t+1<=Math.min(gt.at(-1)[0],od.at(-1)[0]);t++){
 let a=nearest(gt,t),b=nearest(gt,t+1),o=prior(od,a[0]);if(Math.abs(a[0]-t)>.05||Math.abs(b[0]-t-1)>.05||!o||a[0]-o[0]>.1)continue;
 let dt=b[0]-a[0],x=b[1]-a[1],y=b[2]-a[2],v=o[1],w=o[2],rot=w*dt;let px=Math.abs(w)<1e-8?v*dt:v*Math.sin(rot)/w,py=Math.abs(w)<1e-8?0:v*(1-Math.cos(rot))/w;
 rows.push({f:[1,v*dt,w*dt,dt],y:[x*Math.cos(a[3])+y*Math.sin(a[3]),-x*Math.sin(a[3])+y*Math.cos(a[3]),wrap(b[3]-a[3])],baseline:[px,py,wrap(rot)]});}
 if(rows.length<1000)throw Error("Insufficient aligned samples");return rows;});
 const all=byRobot.slice(0,3).flat(),cal=byRobot[3],test=byRobot[4];
 // Learn residual of constant-twist baseline with linear regression. Standardize feature values using training only; keep intercept explicit.
 const mean=[0,1,2,3].map(j=>j===0?0:all.reduce((a,r)=>a+r.f[j],0)/all.length);
 const sd=mean.map((m,j)=>j===0?1:Math.max(1e-6,Math.sqrt(all.reduce((a,r)=>a+(r.f[j]-m)**2,0)/all.length)));
 const X=r=>r.f.map((v,j)=>(v-mean[j])/sd[j]);
 const zeros=()=>Array.from({length:3},()=>Array(4).fill(0));
 function local(W,rows,steps){W=W.map(r=>r.slice());for(let s=0;s<steps;s++){let g=zeros();for(let r of rows){let x=X(r);for(let k=0;k<3;k++){let e=W[k].reduce((z,v,j)=>z+v*x[j],0)-(k===2?wrap(r.y[k]-r.baseline[k]):r.y[k]-r.baseline[k]);for(let j=0;j<4;j++)g[k][j]+=2*e*x[j]/rows.length;}}for(let k=0;k<3;k++)for(let j=0;j<4;j++)W[k][j]-=.025*g[k][j];}return W;}
 let central=zeros(),weighted=zeros(),uniform=zeros();for(let round=0;round<60;round++){central=local(central,all,3);for(let method of ["weighted","uniform"]){let m=method==="weighted"?weighted:uniform;let updates=byRobot.slice(0,3).map(r=>local(m,r,3));let out=zeros();for(let i=0;i<3;i++){let w=method==="weighted"?byRobot[i].length/all.length:1/3;for(let k=0;k<3;k++)for(let j=0;j<4;j++)out[k][j]+=w*updates[i][k][j];}if(method==="weighted")weighted=out;else uniform=out;}}
 function predict(r,W){if(!W)return r.baseline;let x=X(r);return r.baseline.map((b,k)=>b+W[k].reduce((s,v,j)=>s+v*x[j],0));}
 function errors(r,W){let p=predict(r,W);return [Math.hypot(p[0]-r.y[0],p[1]-r.y[1]),Math.abs(wrap(p[2]-r.y[2]))];}
 function metrics(rows,W){let es=rows.map(r=>errors(r,W));return {translation_rmse_m:Math.sqrt(es.reduce((s,e)=>s+e[0]**2,0)/es.length),heading_rmse_rad:Math.sqrt(es.reduce((s,e)=>s+e[1]**2,0)/es.length)};}
 const calibration={};for(const [name,W] of [["constant_twist",null],["centralized",central],["weighted",weighted]]){let e=cal.map(r=>errors(r,W)[0]).sort((a,b)=>a-b),k=Math.min(e.length,Math.ceil((e.length+1)*.95));let radius=e[k-1],hit=test.filter(r=>errors(r,W)[0]<=radius).length;calibration[name]={nominal:.95,calibration_robot:4,test_robot:5,radius_m:radius,test_covered:hit,test_total:test.length,coverage:hit/test.length};}
 const pairStats={};let samples=0;const start=Math.ceil(Math.max(...streams.map(s=>s.gt[0][0]))),end=Math.floor(Math.min(...streams.map(s=>s.gt.at(-1)[0])));let allmin=Infinity;
 for(let t=start;t<=end;t++){let p=streams.map(s=>nearest(s.gt,t));if(p.some(r=>Math.abs(r[0]-t)>.05))continue;samples++;for(let i=0;i<5;i++)for(let j=i+1;j<5;j++){let d=Math.hypot(p[i][1]-p[j][1],p[i][2]-p[j][2]),k=`${i+1}-${j+1}`;let z=pairStats[k]??={minimum_m:Infinity,below_0_5m_samples:0,count:0};z.minimum_m=Math.min(z.minimum_m,d);z.below_0_5m_samples+=+(d<.5);z.count++;allmin=Math.min(allmin,d);}}
 return {source_rows:streams.map((s,i)=>({robot:s.i,groundtruth:s.gt.length,velocity:s.od.length,aligned_windows:byRobot[i].length})),alignment:"1 s nominal non-overlapping intervals; nearest groundtruth within 50 ms, last velocity at or before initial pose within 100 ms",train_robots:[1,2,3],calibration_robot:4,test_robot:5,training_windows:all.length,test_windows:test.length,calibration_windows:cal.length,rounds:60,local_steps:3,lr:.025,models:{centralized:central,weighted,uniform},normalization:{mean,sd},heldout_metrics:{constant_twist:metrics(test,null),centralized:metrics(test,central),weighted_fedavg:metrics(test,weighted),uniform_fedavg:metrics(test,uniform)},calibration,multi_robot:{synchronized_1s_samples:samples,robot_pairs:10,minimum_center_distance_m:allmin,pair_stats:pairStats},physical_trials_executed_by_dynnav:0,network_traffic_measured:false,privacy_guarantee:false};
}
const data=manifest.map(f=>{let raw=fs.readFileSync(path.join(process.argv[2],path.basename(f.path)));let sha=crypto.createHash('sha1').update('blob '+raw.length+'\0').update(raw).digest('hex');if(sha!==f.sha)throw Error('Source hash mismatch '+f.path);return {...f,content:raw.toString('utf8')};});
fs.writeFileSync(process.argv[3],JSON.stringify(experiment(data),null,2)+'\n');
