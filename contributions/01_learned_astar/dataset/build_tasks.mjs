import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
function buildTasks(map,{seed=20261213,goals=20,starts=10,minDistance=10}={}){
 const {width:w,height:h,occupancy:g,resolution}=map,n=w*h;
 if(!Number.isSafeInteger(w)||!Number.isSafeInteger(h)||w<1||h<1||!Number.isSafeInteger(n)||n>10000000||!Array.isArray(g)||g.length!==n||g.some(v=>!Number.isInteger(v)||v< -1||v>100)||!Number.isFinite(resolution)||resolution<=0)throw Error('invalid grid');
 if(![goals,starts,minDistance].every(x=>Number.isSafeInteger(x)&&x>0)||!Number.isSafeInteger(seed)||seed<0||seed>4294967295)throw Error('invalid sampling parameters');
 let state=seed>>>0;
 const rand=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;};
 function shuffle(a){for(let i=a.length-1;i>0;i--){let j=Math.floor(rand()*(i+1));[a[i],a[j]]=[a[j],a[i]];}return a;}
 function nb(u){let x=u%w;return [x?u-1:-1,x<w-1?u+1:-1,u>=w?u-w:-1,u+w<n?u+w:-1].filter(v=>v>=0&&g[v]===0);}
 function bfs(t){let d=new Int32Array(n).fill(-1),q=[t];d[t]=0;for(let i=0;i<q.length;i++)for(let v of nb(q[i]))if(d[v]<0){d[v]=d[q[i]]+1;q.push(v);}return {d,q};}
 let free=shuffle(g.flatMap((v,i)=>v===0?[i]:[])),tasks=[],selected=0,rejected=0;
 for(let goal of free){if(selected===goals)break;const {d,q}=bfs(goal),eligible=q.filter(s=>d[s]>=minDistance);
  if(eligible.length<starts){rejected++;continue;}
  for(let start of shuffle(eligible).slice(0,starts))tasks.push({goal_cluster:selected,start_cell:start,goal_cell:goal,optimal_steps:d[start],optimal_grid_length_m:d[start]*resolution});
  selected++;
 }
 if(selected!==goals)throw Error('insufficient eligible goal clusters');
 return {evidence:'computed_task_labels_not_executed_paths',graph:'four_neighbor_unit_cost_only_zero_free_unknown_blocked',width:w,height:h,resolution,seed,goal_clusters:selected,starts_per_goal:starts,min_distance_steps:minDistance,rejected_goal_candidates:rejected,tasks};
}
function selfTest(){
 const map={width:10,height:10,resolution:.05,occupancy:Array(100).fill(0)};map.occupancy[55]=-1;
 const opts={goals:4,starts:5,minDistance:3},r=buildTasks(map,opts);
 if(r.tasks.length!==20||JSON.stringify(r)!==JSON.stringify(buildTasks(map,opts)))throw Error('sampling regression');
 for(const q of r.tasks){
  const frontier=[q.start_cell],d=new Map([[q.start_cell,0]]);
  for(let i=0;i<frontier.length;i++){let u=frontier[i];for(const v of [u-1,u+1,u-10,u+10]){
   if(v>=0&&v<100&&map.occupancy[v]===0&&Math.abs(u%10-v%10)+Math.abs(Math.floor(u/10)-Math.floor(v/10))===1&&!d.has(v)){d.set(v,d.get(u)+1);frontier.push(v);}
  }}
  if(d.get(q.goal_cell)!==q.optimal_steps)throw Error('independent BFS mismatch');
 }
 return '20 synthetic task-label checks passed; no physical evidence';
}
if(process.argv[2]==='--self-test')console.log(selfTest());else{const raw=readFileSync(process.argv[2]),map=JSON.parse(raw);if(!map.site_id||!map.split||!map.evidence_class)throw Error('map provenance required');console.log(JSON.stringify({...buildTasks(map),site_id:map.site_id,split:map.split,map_evidence_class:map.evidence_class,map_sha256:createHash('sha256').update(raw).digest('hex')},null,2));}
