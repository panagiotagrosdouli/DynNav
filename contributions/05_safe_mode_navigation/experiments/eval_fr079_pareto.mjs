import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
function analyze(raw, prior, provenance) {
 const scans=[];
 if(raw.length!==prior.source.bytes)throw Error("length mismatch");
 for(const line of raw.split(/\r?\n/)){if(!line.startsWith("FLASER "))continue;const a=line.trim().split(/\s+/),n=Number(a[1]),t=Number(a[n+10]),r=a.slice(2,n+2).map(Number);if(n!==360||a.length!==n+11||!a.slice(2,n+9).every(x=>Number.isFinite(Number(x)))||!Number.isFinite(t)||t<0||(scans.length&&t<=scans.at(-1).t))throw Error("schema or timestamp");const valid=r.filter(x=>x>=.05),front=r.filter((x,j)=>Math.abs(-90+.5*j)<=15&&x>=.05);const risk=valid.length?Math.max(0,Math.min(1,(2-Math.min(8,...valid))/1.5)):1;const fault=valid.length/360<.9||front.length/61<.9;scans.push({t,risk,critical:risk>=.95,fault})}
 if(scans.length!==4934)throw Error("scan count");
 const cut=Math.floor(.6*scans.length),keys=["noncritical_stops","transitions"];
 function simulate(p,end){let state="NORMAL",act=0,rec=0,cool=0,lastChange=null,lastStopExit=null;const parts=[{},{}].map(()=>({n:0,critical:0,coverage_fault:0,NORMAL:0,SAFE_MODE:0,EMERGENCY_STOP:0,critical_missed:0,noncritical_stops:0,transitions:0,stop_entries:0,rapid_transitions:{0.5:0,1:0,2:0},rapid_stop_reentries:{0.5:0,1:0,2:0}}));for(let i=0;i<end;i++){const s=scans[i],m=parts[Number(i>=cut)],before=state,x=s.fault?1:s.risk;if(cool>0)cool--;if(x>=.95){state="EMERGENCY_STOP";act=rec=0}else if(state==="NORMAL"){rec=0;act=x>=.70&&cool===0?act+1:0;if(act>=2){state="SAFE_MODE";act=0}}else{act=0;const emergency=state==="EMERGENCY_STOP";rec=x<=(emergency?p.emergency_exit_risk:.45)?rec+1:0;if(rec>=(emergency?p.emergency_exit_count:3)){state=emergency?"SAFE_MODE":"NORMAL";rec=0;if(state==="NORMAL")cool=2}}
 m.n++;m.critical+=Number(s.critical);m.coverage_fault+=Number(s.fault);m[state]++;m.critical_missed+=Number(s.critical&&state!=="EMERGENCY_STOP");m.noncritical_stops+=Number(!s.critical&&state==="EMERGENCY_STOP");if(before!==state){m.transitions++;for(const w of [.5,1,2])if(lastChange!==null&&s.t-lastChange<=w)m.rapid_transitions[w]++;lastChange=s.t;}if(before==="EMERGENCY_STOP"&&state!=="EMERGENCY_STOP")lastStopExit=s.t;if(before!=="EMERGENCY_STOP"&&state==="EMERGENCY_STOP"){m.stop_entries++;for(const w of [.5,1,2])if(lastStopExit!==null&&s.t-lastStopExit<=w)m.rapid_stop_reentries[w]++;lastStopExit=null;}if((s.critical||s.fault)&&state!=="EMERGENCY_STOP")throw Error("critical invariant");}
 for(const m of parts)if(m.n!==m.NORMAL+m.SAFE_MODE+m.EMERGENCY_STOP)throw Error("state count");return {train:parts[0],holdout:parts[1]}}
 const grid=prior.training_grid.map(a=>{const train=simulate(a.parameters,cut).train;for(const k of Object.keys(a.train))if(train[k]!==a.train[k])throw Error("training reproduction "+k);return {parameters:a.parameters,train}});
 const eligible=grid.filter(a=>a.train.critical_missed===0);
 const dominates=(a,b)=>keys.every(k=>a.train[k]<=b.train[k])&&keys.some(k=>a.train[k]<b.train[k]);
 const front=eligible.filter(a=>!eligible.some(b=>dominates(b,a)));
 const bounds=keys.map(k=>[Math.min(...front.map(a=>a.train[k])),Math.max(...front.map(a=>a.train[k]))]);
 const ranked=front.map(a=>({...a,distance:Math.hypot(...keys.map((k,i)=>bounds[i][1]===bounds[i][0]?0:(a.train[k]-bounds[i][0])/(bounds[i][1]-bounds[i][0])))})).sort((a,b)=>a.distance-b.distance||a.parameters.emergency_exit_risk-b.parameters.emergency_exit_risk||b.parameters.emergency_exit_count-a.parameters.emergency_exit_count);
 const chosen=ranked[0].parameters;
 const evaluate=(parameters)=>({parameters,...simulate(parameters,scans.length)});
 const baseline=evaluate(prior.baseline.parameters),availability=evaluate(prior.selected.parameters),compromise=evaluate(chosen);
 for(const [a,b] of [[baseline,prior.baseline],[availability,prior.selected]])for(const part of ["train","holdout"])for(const k of Object.keys(b[part]))if(a[part][k]!==b[part][k])throw Error("prior reproduction "+k);
 return {source:prior.source,provenance,scope:"Offline retrospective same-site study; prior holdout aggregate exposure; shared critical proxy, no independent safety evidence.",split:prior.split,selection:{objectives:keys,constraint:"zero shared-proxy critical misses",normalization:"min-max over training Pareto frontier, equal-weight Euclidean distance to ideal; ties lower exit risk then longer recovery count",bounds},grid,frontier:ranked,baseline,availability,compromise,rapid_metric:"Recorded logger timestamp differences in seconds; count later transition or STOP reentry within inclusive window, carry history across split; descriptive not independently validated."};
}
const raw=readFileSync(process.argv[2]);
const priorRaw=readFileSync(process.argv[3]);
const prior=JSON.parse(priorRaw.toString("utf8"));
const blob=b=>createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");
if(raw.length!==prior.source.bytes||blob(raw)!==prior.source.git_blob_sha1||blob(priorRaw)!=="33472fbdfff512b94e83b1862619aa227099bc6c")throw Error("pinned input mismatch");
const result=analyze(raw.toString("utf8"),prior,{git_blob_sha1_recomputed:blob(raw),prior_result_blob_sha:blob(priorRaw),execution:"Standalone Node CLI"});
const out=JSON.stringify(result,null,2)+"\n";
if(process.argv[4])writeFileSync(process.argv[4],out);else console.log(out);
