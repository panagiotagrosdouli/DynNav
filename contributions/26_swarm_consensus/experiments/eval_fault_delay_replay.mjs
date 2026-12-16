// Offline C26 fault-injection benchmark, no live communications.
import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
export function faultReplay(initial){
  const n=initial.length;
  if(n!==4||initial.some(p=>p.length!==2||!p.every(Number.isFinite)))throw Error("four finite 2D initial states required");
  const rng=seed=>{let s=seed>>>0;return ()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s/2**32;}};
  const diameter=points=>Math.max(...points.flatMap(a=>points.map(b=>Math.hypot(a[0]-b[0],a[1]-b[1]))));
  const results=[];
  for(const faults of [0,1,2])for(const mode of ["bounded_delay","deadline_loss"])for(const injection of ["alternating","coordinated_bias"])for(const seed of Array.from({length:12},(_,i)=>202600+i)){
    const bad=Array.from({length:faults},(_,i)=>(seed+i)%n),honest=[0,1,2,3].filter(i=>!bad.includes(i));
    const lo=[0,1].map(j=>Math.min(...honest.map(i=>initial[i][j]))),hi=[0,1].map(j=>Math.max(...honest.map(i=>initial[i][j])));
    // A pre-generated delivery schedule gives both methods identical delays and injections.
    const u=rng(seed),schedule=Array.from({length:20},(_,round)=>Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>({delay:j===i?0:Math.floor(u()*12)+(mode==="deadline_loss"&&u()<.12?20:0),offset:injection==="coordinated_bias"?10:((i+j+round)%2?1:-1)*10}))));
    for(const method of ["untrimmed_mean","coordinate_trimmed_mean"]){
      let states=initial.map(p=>[...p]),updates=0,abstentions=0,violations=0,trajectory=[diameter(honest.map(i=>states[i]))],delivered=0;
      for(let k=0;k<20;k++){
        // Complete-round gate: no partial update or stale reuse. Simulation only.
        if(honest.some(i=>schedule[k][i].some(m=>m.delay>12))){abstentions++;trajectory.push(trajectory.at(-1));continue;}
        const next=states.map(p=>[...p]);
        for(const i of honest){
          const messages=states.map((p,j)=>bad.includes(j)?p.map((x,d)=>x+(d? -1:1)*schedule[k][i][j].offset):p);
          delivered+=n-1;
          next[i]=[0,1].map(d=>{const a=messages.map(p=>p[d]).sort((a,b)=>a-b);const b=method==="coordinate_trimmed_mean"?a.slice(1,-1):a;return b.reduce((s,x)=>s+x,0)/b.length;});
          if(next[i].some((v,j)=>v<lo[j]-1e-10||v>hi[j]+1e-10))violations++;
        }
        states=next;updates++;trajectory.push(diameter(honest.map(i=>states[i])));
      }
      results.push({faults,mode,injection,seed,faulty_ids:bad,method,updates,abstentions,delivered_peer_messages:delivered,honest_range_violation_updates:violations,final_honest_diameter_m:trajectory.at(-1),converged:trajectory.at(-1)<=1e-4,diameter_trajectory_m:trajectory});
    }
  }
  const summary=[];
  for(const faults of [0,1,2])for(const mode of ["bounded_delay","deadline_loss"])for(const injection of ["alternating","coordinated_bias"])for(const method of ["untrimmed_mean","coordinate_trimmed_mean"]){
    const rows=results.filter(x=>x.faults===faults&&x.mode===mode&&x.injection===injection&&x.method===method);
    summary.push({faults,mode,injection,method,trials:rows.length,converged_trials:rows.filter(x=>x.converged).length,range_violation_trials:rows.filter(x=>x.honest_range_violation_updates>0).length,mean_final_diameter_m:rows.reduce((s,x)=>s+x.final_honest_diameter_m,0)/rows.length,abstained_rounds:rows.reduce((s,x)=>s+x.abstentions,0)});
  }
  return {results,summary,scope:"Offline deterministic message-delay and injected-fault simulation, initialized from prior passive Gazebo pose artifact. Complete graph and globally synchronized all-honest receipt barrier, not actual network transport or asynchronous BFT. Trim one low and one high per coordinate; no centroid preservation guarantee. Injected fault IDs are synthetic labels."};
}
export const source={
  "artifact_id": 16973389803,
  "artifact_sha256": "f2c43a93ea3af26ac8a5e887eee18cdf2ba72618dde765e9f780d71cfd517dca",
  "workflow_run": 49737213475,
  "initial_pose_stamp_ns": 24180000000,
  "initial_poses_m": [
    [
      1.2733442078527446e-10,
      2.3634920448150947e-18
    ],
    [
      -1.4999999998726663,
      1.499999999999973
    ],
    [
      -1.4999999998726663,
      -1.500000000000027
    ],
    [
      1.5000000001273337,
      -1.500000000000027
    ]
  ],
  "source_class": "passive Gazebo simulated poses; verified ZIP CRC and SHA-256"
};
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){fs.writeFileSync(process.argv[2],JSON.stringify({source,...faultReplay(source.initial_poses_m)},null,2)+'\n');}
