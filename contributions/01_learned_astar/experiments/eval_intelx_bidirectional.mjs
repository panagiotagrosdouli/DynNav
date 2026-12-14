import fs from 'node:fs';
import crypto from 'node:crypto';
function evaluate(bytes){
 const m=String.fromCharCode(...bytes.slice(0,40)).match(/^P5\n(\d+) (\d+)\n255\n/);if(!m)throw Error("header");const W=+m[1],H=+m[2],off=m[0].length;if(bytes.length!==off+W*H)throw Error("size");
 const stride=5,w=Math.floor(W/stride),h=Math.floor(H/stride),n=w*h,g=new Uint8Array(n);
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){let ok=1;for(let dy=0;dy<stride&&ok;dy++)for(let dx=0;dx<stride;dx++)if(bytes[off+(y*stride+dy)*W+x*stride+dx]!==254){ok=0;break;}g[y*w+x]=ok;}
 const mid=Math.floor(w/2),parts=[g.slice(),g.slice()];for(let i=0;i<n;i++){let x=i%w;if(x>=mid-2)parts[0][i]=0;if(x<mid+2)parts[1][i]=0;}
 function nb(u,a,fn){let x=u%w;if(x&&a[u-1])fn(u-1);if(x+1<w&&a[u+1])fn(u+1);if(u>=w&&a[u-w])fn(u-w);if(u+w<n&&a[u+w])fn(u+w);}
 function bfs(goal,a){let d=new Int32Array(n);d.fill(-1);let q=new Int32Array(n),end=1;d[goal]=0;q[0]=goal;for(let k=0;k<end;k++){let u=q[k];nb(u,a,v=>{if(d[v]<0){d[v]=d[u]+1;q[end++]=v;}});}return {d,c:q.slice(0,end)};}
 function largest(a){let seen=new Uint8Array(n),best=[];for(let i=0;i<n;i++)if(a[i]&&!seen[i]){let c=bfs(i,a).c;for(let u of c)seen[u]=1;if(c.length>best.length)best=c;}if(best.length<500)throw Error("component too small");return best;}
 const comps=parts.map(largest);const man=(u,v)=>Math.abs(u%w-v%w)+Math.abs(Math.floor(u/w)-Math.floor(v/w));
 function density(u,a){let x=u%w,y=Math.floor(u/w),c=0;for(let dy=-2;dy<=2;dy++)for(let dx=-2;dx<=2;dx++){let X=x+dx,Y=y+dy;if(X<0||Y<0||X>=w||Y>=h||!a[Y*w+X])c++;}return c/25;}
 const feature=(u,v,a)=>[1,Math.abs(u%w-v%w)/w,Math.abs(Math.floor(u/w)-Math.floor(v/w))/h,density(u,a),density(v,a)];
 const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
 function search(start,goal,a,mode,weights){let d=new Int32Array(n);d.fill(2147483647);d[start]=0;let heap=[],expanded=0,serial=0;const less=(a,b)=>a[0]<b[0]||(a[0]===b[0]&&(a[1]<b[1]||(a[1]===b[1]&&a[2]<b[2])));
 function push(v){heap.push(v);let i=heap.length-1;while(i){let j=(i-1)>>1;if(!less(v,heap[j]))break;heap[i]=heap[j];i=j;}heap[i]=v;}
 function pop(){let r=heap[0],v=heap.pop();if(heap.length){let i=0;while(2*i+1<heap.length){let j=2*i+1;if(j+1<heap.length&&less(heap[j+1],heap[j]))j++;if(!less(heap[j],v))break;heap[i]=heap[j];i=j;}heap[i]=v;}return r;}
 function offer(u,c){let mh=man(u,goal),sec=mode==="fifo"?0:mode==="learned"?mh+w*Math.max(0,dot(weights,feature(u,goal,a))):mh;push([c+mh,sec,mode==="fifo"?serial++:u,u,c]);}
 offer(start,0);while(heap.length){let [,, ,u,c]=pop();if(c!==d[u])continue;expanded++;if(u===goal)return {cost:c,expanded};nb(u,a,v=>{if(c+1<d[v]){d[v]=c+1;offer(v,c+1);}});}throw Error("unreachable");}
 const folds=[];
 for(let fold=0;fold<2;fold++){let seed=90210+fold;const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;},pick=a=>a[Math.floor(rnd()*a.length)];
 const train=parts[fold],test=parts[1-fold],trainComp=comps[fold],testComp=comps[1-fold];const training=[],trainGoals=new Set();
 while(trainGoals.size<16){let goal=pick(trainComp);if(trainGoals.has(goal))continue;trainGoals.add(goal);let d=bfs(goal,train);for(let k=0;k<96;k++){let a=pick(d.c);training.push([feature(a,goal,train),(d.d[a]-man(a,goal))/w]);}}
 let weights=[0,0,0,0,0];for(let ep=0;ep<500;ep++){let grad=[0,0,0,0,0];for(let [x,y] of training){let e=dot(weights,x)-y;for(let j=0;j<5;j++)grad[j]+=2*e*x[j]/training.length;}for(let j=0;j<5;j++)weights[j]-=.1*grad[j];}
 let trials=[],goals=new Set();while(goals.size<16){let goal=pick(testComp);if(goals.has(goal))continue;goals.add(goal);let dist=bfs(goal,test),starts=new Set();while(starts.size<4){let a=pick(dist.c);if(dist.d[a]<30||starts.has(a))continue;starts.add(a);let methods={};for(let mode of ["fifo","manhattan","learned"]){let z=search(a,goal,test,mode,weights);if(z.cost!==dist.d[a])throw Error("optimality");methods[mode]=z.expanded;}trials.push({start:[a%w,Math.floor(a/w)],goal:[goal%w,Math.floor(goal/w)],cost:dist.d[a],...methods});}}
 const avg=k=>trials.reduce((s,t)=>s+t[k],0)/trials.length;const wins=trials.filter(t=>t.learned<t.manhattan).length,losses=trials.filter(t=>t.learned>t.manhattan).length;folds.push({train_side:fold===0?"left":"right",test_side:fold===0?"right":"left",seed:90210+fold,training_rows:training.length,test_goals:goals.size,weights,queries:trials.length,mean_expansions:{fifo:avg("fifo"),manhattan:avg("manhattan"),learned:avg("learned")},learned_vs_manhattan_pct:100*(avg("learned")/avg("manhattan")-1),wins,losses,ties:trials.length-wins-losses,all_optimal:true,trials});}
 return {source_dimensions:[W,H],grid_dimensions:[w,h],stride,component_sizes:comps.map(x=>x.length),guard_cells:4,folds,physical_trials:0,limitations:["single site, reverse folds overlap in roles; not independent maps","generated planning queries and computed BFS targets, not measured robot trajectories","linear residual tie-break only, not original C01 neural checkpoint","no timing claim, no physical footprint or collision certification"]};
}
const bytes=fs.readFileSync(process.argv[2]);
const sha=crypto.createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');
if(sha!=='805a9ccd53cb18b564509ee41b0320d8b87f9b65')throw Error('map hash mismatch');
const result=evaluate(bytes);
result.source={"repo":"IRVLUTD/IntelX","path":"data/maps/real/ecss_corridor.pgm","commit":"a4ea8146328702782362e486c7f528e9c25fd8d7","git_blob":"805a9ccd53cb18b564509ee41b0320d8b87f9b65","bytes":8734652,"repository_license":"MIT; separate map rights not independently confirmed; raw map not redistributed"};
fs.writeFileSync(process.argv[3],JSON.stringify(result,null,2)+'\n');
