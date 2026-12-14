import { createPlanner } from '../code/optimal_grid_planner.mjs';

// Synthetic deterministic regression; not recorded-data efficacy.
let seed=314159;
const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
function assert(ok,msg){if(!ok)throw Error(msg);}
function bfs(g,w,h,s,t){
 if(!g[s]||!g[t])return null;
 const d=new Int32Array(g.length).fill(-1),q=[s];d[s]=0;
 for(let i=0;i<q.length;i++){
  const u=q[i],x=u%w,y=Math.floor(u/w);
  for(const [X,Y] of [[x-1,y],[x+1,y],[x,y-1],[x,y+1]]){
   if(X<0||X>=w||Y<0||Y>=h)continue;
   const v=Y*w+X;if(g[v]&&d[v]<0){d[v]=d[u]+1;q.push(v);}
  }
 }
 return d[t];
}
let searches=0;
for(const k of [0,1,4,8,16])for(let q=0;q<20;q++){
 const w=2+Math.floor(rand()*16),h=2+Math.floor(rand()*16),g=Array.from({length:w*h},()=>+(rand()>.35));
 const p=createPlanner(w,h,g,{landmarkCount:k});
 for(let j=0;j<20;j++){
  const s=Math.floor(rand()*g.length),t=Math.floor(rand()*g.length),expected=bfs(g,w,h,s,t);
  const modes=['classic','euclidean','eager','lazy'];
  const r=modes.map(mode=>{
   const a=p.plan(s,t,{mode,predict:f=>Math.sin(f[0]*2+f[5]*3+f[10]*7)});searches++;
   if(expected===null||expected<0){
    assert(a.status===(expected===null?'invalid_endpoint':'unreachable')&&a.cost===null&&a.path.length===0,'failure contract');
   }else{
    assert(a.status==='found'&&a.cost===expected&&a.path.length===expected+1&&a.path[0]===s&&a.path.at(-1)===t,'cost or endpoints');
    for(let i=0;i<a.path.length;i++){
     const v=a.path[i],u=a.path[i-1];
     assert(g[v]&&(!i||Math.abs(v%w-u%w)+Math.abs(Math.floor(v/w)-Math.floor(u/w))===1),'invalid path');
    }
   }
   return a;
  });
  assert(JSON.stringify(r[2].path)===JSON.stringify(r[3].path)&&r[2].expanded===r[3].expanded&&r[3].calls<=r[2].calls,'lazy divergence');
 }
}
for(const n of [32,64,96,128]){
 const g=Array.from({length:n*n},(_,i)=>+((i%n+Math.floor(i/n))%2===0));
 const p=createPlanner(n,n,g);
 assert(p.metadata.freeCells===n*n/2&&p.landmarkIds.length===1&&p.landmarkIds[0]===0,'fragmented component contract');
 assert(p.plan(0,0).cost===0&&p.plan(0,2).status==='unreachable','fragmented endpoints');
}
const tied=createPlanner(5,1,[1,1,0,1,1],{landmarkCount:2});
assert(JSON.stringify(tied.landmarkIds)==='[0,1]','first largest component tie policy');
console.log(JSON.stringify({status:'passed',synthetic_rectangular_searches:searches,checkerboard_sizes:[32,64,96,128],landmark_budgets:[0,1,4,8,16]},null,2));
