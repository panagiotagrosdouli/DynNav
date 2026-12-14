import fs from 'node:fs';
import crypto from 'node:crypto';
import path from 'node:path';
function evaluate(raw){
 const scans=Object.entries(JSON.parse(raw).map).map(([t,s])=>({...s,t:Number(t)})).sort((a,b)=>a.t-b.t);
 if(!scans.length||scans.some((s,i)=>![s.t,s.x,s.y,s.theta].every(Number.isFinite)||!Array.isArray(s.range)||s.range.length<2||(i>0&&s.t<=scans[i-1].t)))throw Error("invalid scan data");
 const modes=["q10","all_min","forward_min"], names=modes.flatMap(m=>[m+"_instant",m+"_hysteresis"]);
 const metrics=Object.fromEntries(names.map(n=>[n,{NORMAL:0,SAFE_MODE:0,EMERGENCY_STOP:0,transitions:0,critical_input_steps:0,critical_not_stopped:0,mean_speed_scale:0}]));
 const states=Object.fromEntries(names.map(n=>[n,{state:"NORMAL",act:0,rec:0,cool:0}]));
 const risk=d=>d===null?1:Math.max(0,Math.min(1,(2-d)/1.5));
 const q10=a=>{if(!a.length)return null;const p=(a.length-1)*.1,i=Math.floor(p);return a[i]+(a[Math.ceil(p)]-a[i])*(p-i)};
 const trace=[];let totalBeams=0,invalidBeams=0,censoredBeams=0,missingAll=0,missingForward=0,criticalForwardNotQ10=0,criticalAllNotQ10=0,forwardNotQ10Moving=0,motionPairs=0,maxGap=0,disagreements=0;
 for(let i=0;i<scans.length;i++){
  const s=scans[i],prior=scans[i-1],dt=prior?s.t-prior.t:null;
  if(dt!==null)maxGap=Math.max(maxGap,dt);
  const motion=dt!==null&&dt>=.05&&dt<=2?Math.hypot(s.x-prior.x,s.y-prior.y)/dt:null;
  if(motion!==null)motionPairs++;
  let all=[],forward=[];
  s.range.forEach((v,j)=>{totalBeams++;if(!Number.isFinite(v)||v<.05){invalidBeams++;return}if(v>8)censoredBeams++;const d=Math.min(v,8);all.push(d);const angle=-90+180*j/(s.range.length-1);if(Math.abs(angle)<=15)forward.push(d)});
  all.sort((a,b)=>a-b);forward.sort((a,b)=>a-b);
  const distances={q10:q10(all),all_min:all[0]??null,forward_min:forward[0]??null};
  if(!all.length)missingAll++;if(!forward.length)missingForward++;
  const scores=Object.fromEntries(modes.map(m=>[m,risk(distances[m])]));
  if(distances.forward_min!==null&&scores.forward_min>=.95&&scores.q10<.95){criticalForwardNotQ10++;if(motion!==null&&motion>.05)forwardNotQ10Moving++}
  if(distances.all_min!==null&&scores.all_min>=.95&&scores.q10<.95)criticalAllNotQ10++;
  const row={t:s.t,dt_s:dt,pose_displacement_speed_proxy_mps:motion,valid_beams:all.length,forward_valid_beams:forward.length,distances_m:distances,scores,states:{}};
  for(const name of names){
   const m=name.replace(/_(instant|hysteresis)$/,""),x=scores[m],z=states[name],old=z.state;
   if(name.endsWith("_instant")){z.state=x>=.95?"EMERGENCY_STOP":x>=.70?"SAFE_MODE":"NORMAL";}
   else{
    if(z.cool>0)z.cool--;
    if(x>=.95){z.state="EMERGENCY_STOP";z.act=0;z.rec=0}
    else if(z.state==="NORMAL"){z.rec=0;z.act=x>=.70&&z.cool===0?z.act+1:0;if(z.act>=2){z.state="SAFE_MODE";z.act=0}}
    else{z.act=0;z.rec=x<=.45?z.rec+1:0;if(z.rec>=3){z.state=old==="EMERGENCY_STOP"?"SAFE_MODE":"NORMAL";z.rec=0;if(z.state==="NORMAL")z.cool=2}}
   }
   let a=metrics[name];a[z.state]++;a.transitions+=Number(old!==z.state);a.critical_input_steps+=Number(x>=.95);a.critical_not_stopped+=Number(x>=.95&&z.state!=="EMERGENCY_STOP");a.mean_speed_scale+=z.state==="NORMAL"?1:z.state==="SAFE_MODE"?.35:0;row.states[name]=z.state;
  }
  if(row.states.q10_hysteresis!==row.states.forward_min_hysteresis)disagreements++;
  trace.push(row);
 }
 for(const a of Object.values(metrics)){if(a.NORMAL+a.SAFE_MODE+a.EMERGENCY_STOP!==scans.length||a.critical_not_stopped!==0)throw Error("state invariant failed");a.mean_speed_scale/=scans.length}
 return {summary:{scans:scans.length,totalBeams,invalidBeams,censoredBeams,missingAll,missingForward,criticalForwardNotQ10,criticalAllNotQ10,forwardNotQ10Moving,motionPairs,maxGap,disagreements,metrics},trace};
}
const manifest=[{"site":"Intel Research Lab","path":"DataSet/intel.json","sha":"3017aff0d227860e611cff1370e3d43d3d2488be"},{"site":"MIT CSAIL","path":"DataSet/csail.json","sha":"70e4652a40b1f28e9f2f221b98655bdeafefc587"}];
const metadata={
  "contribution": "C05",
  "date": "2026-12-10",
  "evidence_class": "recorded_lidar_offline_diagnostic",
  "source": {
    "mirror": "YoloPopo/SLAM-Scan-Matching",
    "ref": "5a09426d33afbf64db3a18c85d98af24d18ae11c",
    "original_catalog": "https://www.ipb.uni-bonn.de/datasets/"
  },
  "parameters": {
    "range_min_m": 0.05,
    "range_cap_m": 8,
    "assumed_fov_deg": 180,
    "forward_half_angle_deg": 15,
    "risk_on": 0.7,
    "risk_off": 0.45,
    "critical": 0.95,
    "activation": 2,
    "recovery": 3,
    "cooldown": 2
  },
  "limitations": [
    "Preprocessed mirror; original dataset terms, scanner axis, FOV, pose provenance and calibration not independently verified. Positive ranges above 8 m treated as right-censored at 8 m.",
    "Site recordings shared with C03 and C04; no independent collision labels.",
    "Hysteresis state logic is a standalone JS transcription of C05 default controller, not an execution of the original Python controller or ROS watchdog. Instant threshold comparator has no persistence.",
    "State outputs and speed scales are counterfactual diagnostics; no measured braking, commanded motion, time-to-collision, safety guarantee or physical deployment. Pose displacement is a descriptive proxy only. Scan timestamps are not bag arrival times."
  ],
  "physical_robot_trials": 0
};
const outputs=manifest.map(f=>{const b=fs.readFileSync(path.join(process.argv[2],path.basename(f.path)));if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==f.sha)throw Error('source blob mismatch');return {...f,...evaluate(b.toString('utf8'))};});
fs.writeFileSync(process.argv[3],JSON.stringify({...metadata,sites:outputs.map(({trace,...s})=>s)},null,2)+'\n');
if(process.argv[4])fs.writeFileSync(process.argv[4],outputs.map(s=>s.trace.map(row=>JSON.stringify({site:s.site,...row})).join('\n')).join('\n')+'\n');
