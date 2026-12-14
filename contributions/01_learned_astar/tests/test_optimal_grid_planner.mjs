import { createPlanner } from '../code/optimal_grid_planner.mjs';

function exhaustive(createPlanner){
 let cases=0,searches=0,unreachable=0,invalid=0,identity=0,reachable=0;
 const widths=[3],modes=['classic','euclidean','eager','lazy'],predict=x=>Math.sin(201*x[0]+103*x[1]+4*x[5]+77*x[10]);
 function reference(g,w,h,s,t){if(!g[s]||!g[t])return null;const d=Array(g.length).fill(-1),q=[s];d[s]=0;for(let i=0;i<q.length;i++){const u=q[i],x=u%w,y=Math.floor(u/w);for(let [X,Y] of [[x-1,y],[x+1,y],[x,y-1],[x,y+1]])if(X>=0&&Y>=0&&X<w&&Y<h){let v=Y*w+X;if(g[v]&&d[v]<0){d[v]=d[u]+1;q.push(v);}}}return d[t];}
 for(const w of widths){const h=w,n=w*h;for(let mask=0;mask<2**n;mask++){const g=Uint8Array.from({length:n},(_,i)=>(mask>>i)&1);
 for(const landmarkCount of [0,1]){const planner=createPlanner(w,h,g,{landmarkCount});for(let s=0;s<n;s++)for(let t=0;t<n;t++){
 const expected=reference(g,w,h,s,t);cases++;if(expected===null)invalid++;else if(expected<0)unreachable++;else{reachable++;if(s===t)identity++;}
 const outcomes=modes.map(mode=>{searches++;const q=planner.plan(s,t,{mode,predict});if(expected===null||expected<0){if(q.status!==(expected===null?'invalid_endpoint':'unreachable')||q.cost!==null||q.path.length)throw Error('failure contract');}
 else {if(q.status!=='found'||q.cost!==expected||q.path.length!==q.cost+1||q.path[0]!==s||q.path.at(-1)!==t)throw Error('cost or endpoints');for(let i=0;i<q.path.length;i++){const v=q.path[i],u=q.path[i-1];if(!g[v]||(i&&Math.abs(v%w-u%w)+Math.abs(Math.floor(v/w)-Math.floor(u/w))!==1))throw Error('path certificate');}}return q;});
 if(JSON.stringify(outcomes[2].path)!==JSON.stringify(outcomes[3].path)||outcomes[2].expanded!==outcomes[3].expanded||outcomes[3].calls>outcomes[2].calls)throw Error('eager/lazy divergence');
 }} }}
 return {status:'executed_oracle_free_exhaustive_contract',masks:512,landmark_budgets:[0,1],cases,searches,reachable,unreachable,invalid,identity,scope:'All ordered endpoint pairs including blocked endpoints, all 3x3 masks, four search modes. Independent BFS and path certificate in test only.'};
}

console.log(JSON.stringify(exhaustive(createPlanner),null,2));
