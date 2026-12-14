import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
function stripBounds(k,ur,ud,epsilon){
 if(![k,ur,ud,epsilon].every(Number.isFinite)||ur<0||ud<0||ur>1||ud>1||epsilon<0||epsilon>1)throw Error("Invalid coefficients");
 const vertices=[[0,0],[1,1],[epsilon,0],[0,epsilon],[1,1-epsilon],[1-epsilon,1]];
 const v=vertices.map(([qr,qd])=>k+ur*qr-ud*qd);
 return [Math.min(...v),Math.max(...v)];
}
function analyze(data){
 return data.sites.map(s=>{
  const pairs=s.trials.filter(t=>t.distance&&t.risk);
  if(!pairs.length||pairs.length!==s.reachable||s.query_attempts<pairs.length)throw Error("Invalid paired denominator");
  const mean=m=>{
   let known=0,unknown=0,length=0;
   for(const t of pairs){
    const {steps:n,later_observed:o,later_occupied:y,later_unknown:u}=t[m];
    if(![n,o,y,u].every(Number.isSafeInteger)||n<=0||y<0||o<y||u<0||o+u!==n)throw Error("Invalid counts");
    known+=y/n;unknown+=u/n;length+=n;
   }
   return {known:known/pairs.length,unknown:unknown/pairs.length,steps:length/pairs.length};
  };
  const risk=mean("risk"),distance=mean("distance");
  const k=risk.known-distance.known,ur=risk.unknown,ud=distance.unknown,slope=ur-ud;
  const shared=stripBounds(k,ur,ud,0);
  const crossing=slope!==0?-k/slope:null;
  // max = shared upper + min(ur,ud)*epsilon; min analogous.
  const shrink=Math.min(ur,ud);
  const robustness=shared[1]<0&&shrink>0?Math.min(1,-shared[1]/shrink):shared[0]>0&&shrink>0?Math.min(1,shared[0]/shrink):null;
  return {site:s.site,attempted:s.query_attempts,valid:pairs.length,risk,distance,intercept:k,shared_slope:slope,shared_bounds:shared,shared_zero_crossing:crossing!==null&&crossing>=0&&crossing<=1?crossing:null,strict_sign_loss_epsilon:robustness,sensitivity:[0,.001,.005,.01,.05,.1,.25,.5,1].map(epsilon=>({epsilon,bounds:stripBounds(k,ur,ud,epsilon)}))};
 });
}
function selftest(){
 const approx=(a,b)=>{if(Math.abs(a-b)>1e-12)throw Error("Known answer mismatch")};
 const check=(a,b)=>{approx(a[0],b[0]);approx(a[1],b[1])};
 check(stripBounds(-.1,.4,.4,0),[-.1,-.1]);
 check(stripBounds(-.1,.4,.4,.25),[-.2,0]);
 check(stripBounds(.1,.2,.4,1),[-.3,.3]);
 check(stripBounds(.1,.2,.4,.5),[-.2,.2]);
 let rejected=false;try{stripBounds(0,.5,.5,2)}catch{rejected=true}if(!rejected)throw Error("Accepted invalid tolerance");
 return 5;
}
const source=process.argv[2]||"evidence/c03_two_site_lidar_risk_2026-12-10.json";
const bytes=readFileSync(source);
const result={source,source_sha256:createHash("sha256").update(bytes).digest("hex"),scope:"Secondary sensitivity analysis of archived recorded-LiDAR derived route counts. q_r and q_d are visit-weighted-within-route, equally weighted across matched queries via unknown-fraction weights, assumed unknown occupied rates, not estimated probabilities. Bounds are deterministic over a specified assumption strip, not confidence intervals. No independent ground truth or collision data.",self_checks:selftest(),sites:analyze(JSON.parse(bytes))};
if(process.argv[3])writeFileSync(process.argv[3],JSON.stringify(result,null,2)+"\n");else console.log(JSON.stringify(result,null,2));
