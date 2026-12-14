// node eval_recorded_time_gap.mjs <input-dir> <prior-archive.json> <out.json>
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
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
function replay(trace){
 const modes=["q10","all_min","forward_min","q10_all_critical"],variants=["instant","hysteresis","watchdog_0.5","watchdog_1","watchdog_2"];
 const output={};for(const mode of modes)for(const variant of variants){
 let state="NORMAL",act=0,rec=0,cool=0,prev=null,prevState=null,transitions=0,timeoutEvents=0,startup=0,critical=0,criticalMiss=0,maskOverrides=0,lateRecovery=0,held={NORMAL:0,SAFE_MODE:0,EMERGENCY_STOP:0},samples={NORMAL:0,SAFE_MODE:0,EMERGENCY_STOP:0},events=[],rows=[];
 const timeout=variant.startsWith("watchdog_")?Number(variant.split("_")[1]):null;
 function update(x,t,kind){const before=state;if(cool>0)cool--;
  if(variant==="instant"){state=x>=.95?"EMERGENCY_STOP":x>=.70?"SAFE_MODE":"NORMAL";}
  else if(x>=.95){state="EMERGENCY_STOP";act=rec=0;}
  else if(state==="NORMAL"){rec=0;act=x>=.70&&cool===0?act+1:0;if(act>=2){state="SAFE_MODE";act=0;}}
  else{act=0;rec=x<=.45?rec+1:0;if(rec>=3){state=state==="EMERGENCY_STOP"?"SAFE_MODE":"NORMAL";rec=0;if(state==="NORMAL")cool=2;}}
  transitions+=+(before!==state);
  if(before!==state||kind!=="observation")events.push({t,kind,before,after:state});
 }
 for(const s of trace){
  if(prev!==null){let dt=s.t-prev;if(timeout!==null&&dt>=timeout){held[prevState]+=timeout;update(1,prev+timeout,"timeout");held[state]+=dt-timeout;timeoutEvents++;}else held[prevState]+=dt;}
  else if(timeout!==null){update(1,s.t,"startup");startup++;}
  let x=mode==="q10_all_critical"?(s.scores.all_min>=.95?1:s.scores.q10):s.scores[mode];
  if(mode==="q10_all_critical"&&s.scores.all_min>=.95&&s.scores.q10<.95)maskOverrides++;
  update(x,s.t,"observation");samples[state]++;critical+=+(x>=.95);criticalMiss+=+(x>=.95&&state!=="EMERGENCY_STOP");
  if(mode==="q10_all_critical"&&s.scores.all_min>=.95&&state!=="EMERGENCY_STOP")throw Error("override missed");
  if(timeout!==null&&prev!==null&&s.t-prev>=timeout&&state!=="EMERGENCY_STOP")lateRecovery++;
  rows.push(state);prev=s.t;prevState=state;
 }
 const span=trace.at(-1).t-trace[0].t;if(Math.abs(Object.values(held).reduce((a,b)=>a+b,0)-span)>1e-6||criticalMiss||lateRecovery||Object.values(samples).reduce((a,b)=>a+b,0)!==trace.length)throw Error("invariant");
 output[mode+"_"+variant]={samples,held_seconds:held,stop_sample_fraction:samples.EMERGENCY_STOP/trace.length,stop_time_fraction:held.EMERGENCY_STOP/span,mean_held_speed_scale:(held.NORMAL+.35*held.SAFE_MODE)/span,transitions,timeoutEvents,startup,critical,criticalMiss,maskOverrides,lateRecovery,events,states:rows};
 }
 return {span_s:trace.at(-1).t-trace[0].t,gaps:Object.fromEntries([.5,1,2].map(x=>[x,trace.filter(s=>s.dt_s!==null&&s.dt_s>=x).length])),variants:output};
}
const manifest=[{"site":"Intel Research Lab","path":"DataSet/intel.json","sha":"3017aff0d227860e611cff1370e3d43d3d2488be"},{"site":"MIT CSAIL","path":"DataSet/csail.json","sha":"70e4652a40b1f28e9f2f221b98655bdeafefc587"}];
const prior=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const sites=manifest.map(m=>{const b=fs.readFileSync(path.join(process.argv[2],path.basename(m.path)));if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==m.sha)throw Error('source identity');const a=evaluate(b.toString('utf8'));if(JSON.stringify(a.summary)!==JSON.stringify(prior.sites.find(s=>s.site===m.site).summary))throw Error('prior replay mismatch');return {...m,baseline:a.summary,...replay(a.trace)};});fs.writeFileSync(process.argv[4],JSON.stringify(sites,null,2)+'\n');
