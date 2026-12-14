import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
function parse(raw){
 const scans=[];for(const line of raw.split(/\r?\n/)){if(!line.startsWith("FLASER "))continue;const a=line.trim().split(/\s+/),n=Number(a[1]);if(n!==360||a.length!==n+11)throw Error("FLASER schema");const ranges=a.slice(2,2+n).map(Number),pose=a.slice(2+n,8+n).map(Number),ipc=Number(a[8+n]),t=Number(a[10+n]);if(![...ranges,...pose,ipc,t].every(Number.isFinite)||t<0)throw Error("invalid record");if(scans.length&&t<=scans.at(-1).t)throw Error("nonmonotonic log time");scans.push({t,ipc,ranges});}if(!scans.length)throw Error("no scans");return scans;
}
function risk(d){return d===null?1:Math.max(0,Math.min(1,(2-d)/1.5))}
function features(ranges){
 const all=[],forward=[];let invalid=0,censored=0,forwardExpected=0;
 for(let j=0;j<ranges.length;j++){const v=ranges[j],front=Math.abs(-90+.5*j)<=15;if(front)forwardExpected++;if(!Number.isFinite(v)||v<.05){invalid++;continue}if(v>8)censored++;const d=Math.min(8,v);all.push(d);if(front)forward.push(d)}
 all.sort((a,b)=>a-b);forward.sort((a,b)=>a-b);const p=(all.length-1)*.1,i=Math.floor(p),q=all.length?all[i]+(all[Math.ceil(p)]-all[i])*(p-i):null;
 return {q10:q,all_min:all[0]??null,forward_min:forward[0]??null,invalid,censored,coverage:all.length/ranges.length,forward_coverage:forward.length/forwardExpected};
}
function initial(){return {state:"NORMAL",act:0,rec:0,cool:0}}
function update(z,x){
 if(z.cool>0)z.cool--;if(!Number.isFinite(x)||x<0||x>1||x>=.95){z.state="EMERGENCY_STOP";z.act=0;z.rec=0}
 else if(z.state==="NORMAL"){z.rec=0;z.act=x>=.70&&z.cool===0?z.act+1:0;if(z.act>=2){z.state="SAFE_MODE";z.act=0}}
 else {z.act=0;z.rec=x<=.45?z.rec+1:0;if(z.rec>=3){z.state=z.state==="EMERGENCY_STOP"?"SAFE_MODE":"NORMAL";z.rec=0;if(z.state==="NORMAL")z.cool=2}}
 return z.state;
}
function evaluate(raw){
 const scans=parse(raw),deadlines=[.25,.5,1],names=["q10_instant","q10_hysteresis","forward_hysteresis","fused_hysteresis",...deadlines.map(d=>`fused_watchdog_${d}`)],states=Object.fromEntries(names.map(n=>[n,initial()])),metrics=Object.fromEntries(names.map(n=>[n,{NORMAL:0,SAFE_MODE:0,EMERGENCY_STOP:0,scan_transitions:0,reference_critical_not_stopped:0,gap_events:0,virtual_deadline_stops:0,coverage_faults:0}]));
 let gaps=[],trace=[],invalid=0,censored=0,refCritical=0,forwardCritical=0,qCritical=0,missQ=0,missForward=0,coverageFaults=0;
 for(let i=0;i<scans.length;i++){
  const s=scans[i],dt=i?s.t-scans[i-1].t:null,f=features(s.ranges);if(dt!==null)gaps.push(dt);invalid+=f.invalid;censored+=f.censored;
  const q=risk(f.q10),front=risk(f.forward_min),all=risk(f.all_min),coverageFault=f.coverage<.9||f.forward_coverage<.9,fused=coverageFault?1:Math.max(q,front,all);
  refCritical+=Number(all>=.95);forwardCritical+=Number(front>=.95);qCritical+=Number(q>=.95);missQ+=Number(all>=.95&&q<.95);missForward+=Number(all>=.95&&front<.95);coverageFaults+=Number(coverageFault);
  const row={index:i,t:s.t,dt,distances:{q10:f.q10,forward_min:f.forward_min,all_min:f.all_min},coverage:f.coverage,forward_coverage:f.forward_coverage,states:{}};
  for(const name of names){const z=states[name],m=metrics[name],before=z.state;
   if(name==="q10_instant")z.state=q>=.95?"EMERGENCY_STOP":q>=.70?"SAFE_MODE":"NORMAL";
   else{const d=name.startsWith("fused_watchdog_")?Number(name.slice("fused_watchdog_".length)):null;
    if(d!==null&&dt!==null&&dt>d){m.gap_events++;if(z.state!=="EMERGENCY_STOP")m.virtual_deadline_stops++;update(z,1)}
    if(name.startsWith("fused")&&coverageFault)m.coverage_faults++;
    update(z,name==="q10_hysteresis"?q:name==="forward_hysteresis"?front:fused);
   }
   m[z.state]++;m.scan_transitions+=Number(before!==z.state);m.reference_critical_not_stopped+=Number(all>=.95&&z.state!=="EMERGENCY_STOP");row.states[name]=z.state;
   if(name.startsWith("fused")&&(all>=.95||coverageFault)&&z.state!=="EMERGENCY_STOP")throw Error("fused critical invariant");
  }trace.push(row);
 }
 const sorted=[...gaps].sort((a,b)=>a-b),quant=p=>sorted[Math.floor((sorted.length-1)*p)];
 for(const m of Object.values(metrics))if(m.NORMAL+m.SAFE_MODE+m.EMERGENCY_STOP!==scans.length)throw Error("state count invariant");
 return {summary:{scans:scans.length,beams:scans.reduce((a,s)=>a+s.ranges.length,0),duration_s:scans.at(-1).t-scans[0].t,first_t:scans[0].t,last_t:scans.at(-1).t,gaps:{min:sorted[0],median:quant(.5),p95:quant(.95),max:sorted.at(-1),counts:Object.fromEntries(deadlines.map(d=>[d,gaps.filter(g=>g>d).length]))},invalid,censored,coverageFaults,refCritical,forwardCritical,qCritical,missQ,missForward,metrics},trace};
}
function controls(){
 let checks=0;for(let i=0;i<1000;i++){const z=initial();for(const x of [0,.8,.8,1,.1,.1,.1,.1,.1,.1]){update(z,x);if(x===1&&z.state!=="EMERGENCY_STOP")throw Error("critical");checks++}if(z.state!=="NORMAL")throw Error("recovery");checks++}
 const z=initial();update(z,1);update(z,.1);update(z,.1);if(z.state!=="EMERGENCY_STOP")throw Error("persistence");update(z,.1);if(z.state!=="SAFE_MODE")throw Error("recovery stage");checks+=2;
 const a=Array(360).fill(3);a[180]=.2;const f=features(a);if(f.q10!==3||f.forward_min!==.2||f.all_min!==.2)throw Error("beam oracle");checks++;return {checks,repeated_trace_controls:1000,distinct_control_types:3};
}
const source={"repo":"xiaofeng419/SLAM-2D-LIDAR-SCAN","ref":"d469252f5b33e574bd239ad2625779497ac1d4cc","path":"DataSet/RawData/fr079.clf","sha":"623a2c6ded99c1fb4c0b1ef7697547bec08cf32d","bytes":10293242,"catalog":"https://www.ipb.uni-bonn.de/datasets/","archive":"https://hdl.handle.net/1721.1/62290"};const b=readFileSync(process.argv[2]);if(b.length!==source.bytes||createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex")!==source.sha)throw Error("source mismatch");const result=evaluate(b.toString("utf8"));const out={scope:"New C05 external-site replay of complete pinned Freiburg FR079 CARMEN FLASER mirror. Real recorded ranges and logger timestamps; diagnostic standalone state machine transcription, not native ROS actuation, calibrated risk or collision ground truth. Fixed thresholds and virtual deadline sensitivity; no actual arrival-time watchdog measurement.",source,source_revision:"3febc521a434e5cd475bcde4f36b8ecbbb561016",tests:controls(),summary:result.summary};if(process.argv[3])writeFileSync(process.argv[3],JSON.stringify(out,null,2)+"\n");else console.log(JSON.stringify(out,null,2));if(process.argv[4])writeFileSync(process.argv[4],result.trace.map(x=>JSON.stringify(x)).join("\n")+"\n");
