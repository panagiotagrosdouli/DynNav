// C01 authentic-map spatial-holdout study; Node.js CLI, no dependencies.
import fs from 'node:fs';
import crypto from 'node:crypto';
function experiment(bytes){
 const match=String.fromCharCode(...bytes.slice(0,40)).match(/^P5\n(\d+) (\d+)\n255\n/);if(!match)throw Error("PGM header");const W=+match[1],H=+match[2],off=match[0].length;if(bytes.length!==off+W*H)throw Error("PGM size");
 const stride=5,w=Math.floor(W/stride),h=Math.floor(H/stride),n=w*h,free=new Uint8Array(n);let rawFree=0;for(let i=off;i<bytes.length;i++)if(bytes[i]===254)rawFree++;
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){let ok=true;for(let dy=0;dy<stride&&ok;dy++)for(let dx=0;dx<stride;dx++)if(bytes[off+(y*stride+dy)*W+x*stride+dx]!==254){ok=false;break;}free[y*w+x]=+ok;}
 // A guard strip prevents shared source pixels. Each search stays inside its split.
 const mid=Math.floor(w/2),parts=[free.slice(),free.slice()];for(let i=0;i<n;i++){let x=i%w;if(x>=mid-2)parts[0][i]=0;if(x<mid+2)parts[1][i]=0;}
 function neighbors(i,g,fn){let x=i%w;if(x>0&&g[i-1])fn(i-1);if(x+1<w&&g[i+1])fn(i+1);if(i>=w&&g[i-w])fn(i-w);if(i+w<n&&g[i+w])fn(i+w);}
 function bfs(goal,g){let dist=new Int32Array(n);dist.fill(-1);let q=new Int32Array(n),end=1;dist[goal]=0;q[0]=goal;for(let k=0;k<end;k++){let u=q[k];neighbors(u,g,v=>{if(dist[v]<0){dist[v]=dist[u]+1;q[end++]=v;}});}return {dist,cells:q.slice(0,end)};}
 function largest(g){const seen=new Uint8Array(n);let best=[];for(let i=0;i<n;i++){if(g[i]&&!seen[i]){let a=bfs(i,g).cells;for(const j of a)seen[j]=1;if(a.length>best.length)best=a;}}if(best.length<500)throw Error("Too few connected cells");return best;}
 const comps=parts.map(largest);let seed=2026;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}function select(a){return a[Math.floor(rnd()*a.length)];}
 function man(a,b){return Math.abs(a%w-b%w)+Math.abs(Math.floor(a/w)-Math.floor(b/w));}
 function density(a,g){let x=a%w,y=Math.floor(a/w),c=0;for(let dy=-2;dy<=2;dy++)for(let dx=-2;dx<=2;dx++){let X=x+dx,Y=y+dy;if(X<0||Y<0||X>=w||Y>=h||!g[Y*w+X])c++;}return c/25;}
 function feat(a,b,g){return [1,Math.abs(a%w-b%w)/w,Math.abs(Math.floor(a/w)-Math.floor(b/w))/h,density(a,g),density(b,g)];}
 const rows=[],goals=new Set();for(let j=0;j<12;j++){let goal=select(comps[0]);while(goals.has(goal))goal=select(comps[0]);goals.add(goal);let d=bfs(goal,parts[0]);for(let k=0;k<128;k++){let a=select(d.cells);while(a===goal)a=select(d.cells);rows.push([feat(a,goal,parts[0]),(d.dist[a]-man(a,goal))/w]);}}
 let weights=[0,0,0,0,0];for(let ep=0;ep<500;ep++){let grad=[0,0,0,0,0];for(let [x,y] of rows){let e=weights.reduce((s,v,i)=>s+v*x[i],0)-y;for(let i=0;i<5;i++)grad[i]+=2*e*x[i]/rows.length;}for(let i=0;i<5;i++)weights[i]-=.1*grad[i];}
 function pred(a,b,g){return man(a,b)+w*Math.max(0,weights.reduce((s,v,i)=>s+v*feat(a,b,g)[i],0));}
 function astar(start,goal,g,learned){let d=new Int32Array(n);d.fill(2147483647);d[start]=0;let heap=[],expanded=0;const less=(a,b)=>a[0]<b[0]||(a[0]===b[0]&&(a[1]<b[1]||(a[1]===b[1]&&a[2]<b[2])));function push(v){heap.push(v);let i=heap.length-1;while(i){let j=(i-1)>>1;if(!less(v,heap[j]))break;heap[i]=heap[j];i=j;}heap[i]=v;}function pop(){let r=heap[0],v=heap.pop();if(heap.length){let i=0;while(2*i+1<heap.length){let j=2*i+1;if(j+1<heap.length&&less(heap[j+1],heap[j]))j++;if(!less(heap[j],v))break;heap[i]=heap[j];i=j;}heap[i]=v;}return r;}
 function offer(a,cost){let mh=man(a,goal);push([cost+mh,learned?pred(a,goal,g):mh,a,cost]);}offer(start,0);while(heap.length){let [_,__,u,c]=pop();if(c!==d[u])continue;expanded++;if(u===goal)return {cost:c,expanded};neighbors(u,g,v=>{if(c+1<d[v]){d[v]=c+1;offer(v,c+1);}});}throw Error("Unreachable");}
 const trials=[],testGoals=new Set();for(let j=0;j<12;j++){let goal=select(comps[1]);while(testGoals.has(goal))goal=select(comps[1]);testGoals.add(goal);const dd=bfs(goal,parts[1]);const starts=new Set();for(let k=0;k<3;k++){let a=select(dd.cells);while(dd.dist[a]<30||starts.has(a))a=select(dd.cells);starts.add(a);let base=astar(a,goal,parts[1],false),learn=astar(a,goal,parts[1],true);if(base.cost!==dd.dist[a]||learn.cost!==dd.dist[a])throw Error("Optimality discrepancy");trials.push({start:[a%w,Math.floor(a/w)],goal:[goal%w,Math.floor(goal/w)],bfs_cost:dd.dist[a],manhattan_expanded:base.expanded,learned_expanded:learn.expanded,manhattan:man(a,goal),predicted:pred(a,goal,parts[1])});}}
 const avg=k=>trials.reduce((s,t)=>s+t[k],0)/trials.length;const mae=k=>trials.reduce((s,t)=>s+Math.abs(t[k]-t.bfs_cost),0)/trials.length;
 return {source_dimensions:[W,H],raw_free_pixels:rawFree,grid_dimensions:[w,h],stride,split:{mid,guard_cells:4,train_largest_component:comps[0].length,test_largest_component:comps[1].length},training_rows:rows.length,train_goals:goals.size,test_goals:testGoals.size,weights,epochs:500,seed:2026,queries:trials.length,optimal_cost_matches:trials.length,mean_manhattan_expanded:avg("manhattan_expanded"),mean_learned_expanded:avg("learned_expanded"),manhattan_mae_cells:mae("manhattan"),learned_mae_cells:mae("predicted"),trials,physical_robot_trials:0};
}
const raw=fs.readFileSync(process.argv[2]);
const blob=crypto.createHash('sha1').update('blob '+raw.length+'\0').update(raw).digest('hex');
if(blob!=='805a9ccd53cb18b564509ee41b0320d8b87f9b65')throw Error('Source Git blob mismatch');
const result=experiment(raw);
fs.writeFileSync(process.argv[3],JSON.stringify(result,null,2)+'\n');
