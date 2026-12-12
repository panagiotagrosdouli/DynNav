import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
function evaluate(inputs,hist,prior,models,reference,clock=()=>Date.now()){
 function grid(raw){
 const scans=Object.entries(JSON.parse(raw).map).map(([t,s])=>({...s,t:+t})).sort((a,b)=>a.t-b.t);
 if(scans.some(s=>![s.t,s.x,s.y,s.theta].every(Number.isFinite)||!Array.isArray(s.range)||s.range.length<2||s.range.some(r=>!Number.isFinite(r))))throw Error("bad scan");
 const res=.25,cap=8,key=(x,y)=>x+","+y,cell=(x,y)=>[Math.floor(x/res),Math.floor(y/res)],m=new Map();let beams=0;
 function trace(x,y,X,Y){let pts=[],dx=Math.abs(X-x),dy=-Math.abs(Y-y),sx=x<X?1:-1,sy=y<Y?1:-1,err=dx+dy;while(true){pts.push(key(x,y));if(x===X&&y===Y)return pts;let e=2*err;if(e>=dy){err+=dy;x+=sx;}if(e<=dx){err+=dx;y+=sy;}}}
 for(let s of scans){let obs=new Map(),[x,y]=cell(s.x,s.y);for(let i=0;i<s.range.length;i+=2){let r=s.range[i];if(r<=.05)continue;let a=s.theta-Math.PI/2+Math.PI*i/(s.range.length-1),d=Math.min(r,cap),[X,Y]=cell(s.x+d*Math.cos(a),s.y+d*Math.sin(a)),path=trace(x,y,X,Y);beams++;for(let j=0;j<path.length;j++){let hit=+(j===path.length-1&&r<cap);if(hit||!obs.has(path[j]))obs.set(path[j],hit);}}for(let [k,v] of obs){let z=m.get(k)||[0,0];z[v]++;m.set(k,z);}}
 const pts=[...m].filter(([k,z])=>z[0]+z[1]>=3&&(z[1]+1)/(z[0]+z[1]+2)<=.35).map(([k])=>k.split(",").map(Number));
 const xmin=Math.min(...pts.map(x=>x[0]))-1,ymin=Math.min(...pts.map(x=>x[1]))-1,w=Math.max(...pts.map(x=>x[0]))-xmin+2,h=Math.max(...pts.map(x=>x[1]))-ymin+2,n=w*h,g=new Uint8Array(n);for(let [x,y] of pts)g[(y-ymin)*w+x-xmin]=1;
 function nb(u){let x=u%w;return [x?u-1:-1,x<w-1?u+1:-1,u>=w?u-w:-1,u+w<n?u+w:-1].filter(v=>v>=0&&g[v]);}
 function bfs(goal){let d=new Int32Array(n).fill(-1),q=[goal];d[goal]=0;for(let i=0;i<q.length;i++)for(let v of nb(q[i]))if(d[v]<0){d[v]=d[q[i]]+1;q.push(v);}return {d,q};}
 let seen=new Uint8Array(n),largest=[];for(let i=0;i<n;i++)if(g[i]&&!seen[i]){let q=bfs(i).q;for(let j of q)seen[j]=1;if(q.length>largest.length)largest=q;}
 function man(a,b){return Math.abs(a%w-b%w)+Math.abs(Math.floor(a/w)-Math.floor(b/w));}
 function feat(u,v){let x=u%w,y=Math.floor(u/w),dx=v%w-x,dy=Math.floor(v/w)-y,free=nb(u).length,occ=0,count=0;for(let Y=Math.max(0,y-1);Y<=Math.min(h-1,y+1);Y++)for(let X=Math.max(0,x-1);X<=Math.min(w-1,x+1);X++){count++;occ+=1-g[Y*w+X];}return [dx/100,dy/100,Math.hypot(dx,dy)/100,(Math.abs(dx)+Math.abs(dy))/100,Math.max(Math.abs(dx),Math.abs(dy))/100,free/4,(4-free)/4,occ/count,+(occ>0),x/(w-1),y/(h-1)];}
 return {g,w,h,n,xmin,ymin,largest,bfs,nb,man,feat,summary:{scans:scans.length,beams,grid:[w,h],free_cells:pts.length,largest_component:largest.length,origin_cells:[xmin,ymin]}};
 }
 function predict(weights,x){let {A,B,C}=weights,D=11,H=16,a=A.map(r=>Math.max(0,r[D]+x.reduce((s,v,j)=>s+v*r[j],0))),b=B.map(r=>Math.max(0,r[H]+a.reduce((s,v,j)=>s+v*r[j],0)));return Math.max(0,100*(C[H]+b.reduce((s,v,j)=>s+v*C[j],0)));}
 function landmarks(m){let ids=[],ds=[],nearest=new Int32Array(m.n).fill(2147483647),candidate=m.largest.reduce((a,b)=>Math.min(a,b));for(let k=0;k<16;k++){ids.push(candidate);let d=m.bfs(candidate).d;ds.push(d);let next=-1,max=-1;for(let u of m.largest){nearest[u]=Math.min(nearest[u],d[u]);if(nearest[u]>max||(nearest[u]===max&&u<next)){max=nearest[u];next=u;}}candidate=next;}return {ids,ds};}
 function alt(m,u,t,ds,k=8){let h=m.man(u,t);for(let i=0;i<k;i++)h=Math.max(h,Math.abs(ds[i][u]-ds[i][t]));return h;}
 function search(m,s,t,k,mode,weights,ds,goalD,C){let d=new Int32Array(m.n).fill(2147483647),closed=new Uint8Array(m.n),parent=new Int32Array(m.n).fill(-1),heap=[],serial=0,expanded=0,calls=0,below=0,plateau=0;const less=(a,b)=>a[0]<b[0]||(a[0]===b[0]&&(a[1]<b[1]||(a[1]===b[1]&&a[2]<b[2])));
 function push(v){let i=heap.length;heap.push(v);while(i){let j=(i-1)>>1;if(!less(v,heap[j]))break;heap[i]=heap[j];i=j;}heap[i]=v;}
 function pop(){let r=heap[0],v=heap.pop();if(heap.length){let i=0;while(2*i+1<heap.length){let j=2*i+1;if(j+1<heap.length&&less(heap[j+1],heap[j]))j++;if(!less(heap[j],v))break;heap[i]=heap[j];i=j;}heap[i]=v;}return r;}
 function offer(u,c){let mh=m.man(u,t),h=mh;for(let i=0;i<k;i++){if(ds[i][u]<0||ds[i][t]<0)throw Error("landmark component");h=Math.max(h,Math.abs(ds[i][u]-ds[i][t]));}let sec=mode==='oracle'?(c+goalD[u])*(m.n+1)+goalD[u]:mode==='neural'?(calls++,predict(weights,m.feat(u,t))):mode==='rank'?(calls++,h+weights.alpha*Math.tanh(weights.predict(rankFeatures(m,u,t,c,h)))):mode==='fifo'?0:h;push([c+h,sec,serial++,u,c]);}
 d[s]=0;offer(s,0);while(heap.length){let [f,,,u,c]=pop();if(c!==d[u]||closed[u])continue;closed[u]=1;expanded++;if(f<C)below++;else if(f===C)plateau++;else throw Error('expanded above optimum');if(u===t){let path=[u];while(path.at(-1)!==s){let q=parent[path.at(-1)];if(q<0||path.length>m.n)throw Error('parent chain');path.push(q);}path.reverse();if(path.length!==c+1||path[0]!==s||path.at(-1)!==t||path.some((v,i)=>!m.g[v]||(i>0&&!m.nb(path[i-1]).includes(v))))throw Error('invalid path');return {cost:c,expanded,below,plateau,neural_calls:calls,path_valid:true};}for(let v of m.nb(u))if(!closed[v]&&c+1<d[v]){d[v]=c+1;parent[v]=u;offer(v,c+1);}}throw Error("unreachable");}


 function rankFeatures(m,u,t,c,h){let x=m.feat(u,t);return [...x.slice(0,9),h/100,c/100,(h-m.man(u,t))/100];}

 // Heap of (f,h) buckets. Score only if multiple live nodes compete in the best bucket.
 function searchLazy(m,s,t,k,ds,predict,C){
 const d=new Int32Array(m.n).fill(2147483647),closed=new Uint8Array(m.n),parent=new Int32Array(m.n).fill(-1),groups=new Map(),heap=[];
 let serial=0,expanded=0,calls=0,offers=0,below=0,plateau=0,unscoredSingletons=0;
 function less(a,b){return a.f<b.f||(a.f===b.f&&a.h<b.h);}
 function push(v){let i=heap.length;heap.push(v);while(i){let j=(i-1)>>1;if(!less(v,heap[j]))break;heap[i]=heap[j];i=j;}heap[i]=v;}
 function pop(){let r=heap[0],v=heap.pop();if(heap.length){let i=0;while(2*i+1<heap.length){let j=2*i+1;if(j+1<heap.length&&less(heap[j+1],heap[j]))j++;if(!less(heap[j],v))break;heap[i]=heap[j];i=j;}heap[i]=v;}return r;}
 function offer(u,c){let h=alt(m,u,t,ds,k),f=c+h,key=f+":"+h,b=groups.get(key);if(!b){b={f,h,key,entries:[]};groups.set(key,b);push(b);}b.entries.push({u,c,id:serial++,score:null});offers++;}
 d[s]=0;offer(s,0);
 while(heap.length){let b=heap[0];b.entries=b.entries.filter(e=>!closed[e.u]&&d[e.u]===e.c);
 if(!b.entries.length){pop();groups.delete(b.key);continue;}
 let best=0;if(b.entries.length===1){if(b.entries[0].score===null)unscoredSingletons++;}
 else {for(let j=0;j<b.entries.length;j++){let e=b.entries[j];if(e.score===null){e.score=b.h+.25*Math.tanh(predict(rankFeatures(m,e.u,t,e.c,b.h)));if(!Number.isFinite(e.score))throw Error("nonfinite rank");calls++;}let z=b.entries[best];if(e.score<z.score||(e.score===z.score&&e.id<z.id))best=j;}}
 let {u,c}=b.entries[best];b.entries.splice(best,1);if(!b.entries.length){pop();groups.delete(b.key);}
 closed[u]=1;expanded++;if(b.f<C)below++;else if(b.f===C)plateau++;else throw Error("expanded above optimum");
 if(u===t){let p=[u];while(p.at(-1)!==s){let q=parent[p.at(-1)];if(q<0||p.length>m.n)throw Error("invalid parent");p.push(q);}p.reverse();if(p.length!==c+1||p.some((v,i)=>!m.g[v]||(i>0&&!m.nb(p[i-1]).includes(v))))throw Error("invalid path");return {cost:c,expanded,below,plateau,calls,offers,unscoredSingletons,path_valid:true};}
 for(let v of m.nb(u))if(!closed[v]&&c+1<d[v]){d[v]=c+1;parent[v]=u;offer(v,c+1);}
 }throw Error("unreachable");}

 const reconstructionStart=clock(),maps=inputs.map(x=>grid(x.raw)),reconstruction_ms=clock()-reconstructionStart;
 for(let i=0;i<maps.length;i++)if(JSON.stringify(maps[i].summary)!==JSON.stringify(hist.maps[i]))throw Error("reconstruction mismatch");
 const allDS=maps.map(m=>{let start=clock(),a=landmarks(m);return {ds:a.ds,ms:clock()-start};});
 const folds=prior.folds.map((f,i)=>{const m=maps[1-i],ds=allDS[1-i].ds,idx=([x,y])=>(y-m.ymin)*m.w+x-m.xmin;
 // BFS labels for correctness are precomputed outside timed batches. Search only reads the scalar C (assertions).
 const tasks=f.trials.map(t=>{let s=idx(t.start),g=idx(t.goal),gd=m.bfs(g).d,C=gd[s];if(C!==t.oracle)throw Error("oracle mismatch");return {s,g,C,gd,t};});
 const budgets=[4,8,16].map(k=>{const b=models.folds[i].budgets.find(b=>b.k===k),ref=reference.folds[i].budgets.find(b=>b.k===k),{A,B}=b.model,predict=x=>A.reduce((s,a,j)=>s+B[j]*Math.tanh(a[12]+x.reduce((t,v,l)=>t+v*a[l],0)),0);
 function batch(mode){let total=0;for(let j=0;j<tasks.length;j++){let {s,g,C,gd,t}=tasks[j],q=mode==="lazy"?searchLazy(m,s,g,k,ds,predict,C):search(m,s,g,k,mode==="classic"?"classic":"rank",{alpha:.25,predict},ds,gd,C);if(q.cost!==C||!q.path_valid||q.expanded!==(mode==="classic"?t["alt"+k].expanded:ref.trials[j].expanded))throw Error("timed result mismatch");total+=q.expanded;}return total;}
 const methods=["classic","eager","lazy"];for(let mode of methods)batch(mode);
 const orders=[],runs=[];let seed=20261212+i*100+k;
 for(let round=0;round<6;round++){let order=[...methods];for(let j=order.length-1;j>0;j--){seed=(Math.imul(seed,1664525)+1013904223)>>>0;let l=Math.floor(seed/4294967296*(j+1));[order[j],order[l]]=[order[l],order[j]];}orders.push(order);let row={};for(let mode of order){let start=clock();let checksum=batch(mode);let ms=clock()-start;if(!(ms>0))throw Error("timer resolution");row[mode]={batch_ms:ms,expansion_checksum:checksum};}runs.push(row);}
 const summary=Object.fromEntries(methods.map(mode=>{let a=runs.map(r=>r[mode].batch_ms).sort((a,b)=>a-b),med=(a[2]+a[3])/2;return [mode,{median_batch_ms:med,median_ms_per_query:med/tasks.length,range_batch_ms:[a[0],a.at(-1)]}];}));
 return {k,queries:tasks.length,warmup_batches:3,measured_rounds:6,orders,runs,summary};});return {site:f.test,landmark16_preprocess_ms:allDS[1-i].ms,budgets};});
 return {status:"executed_exploratory_warm_wall_clock_benchmark",scope:"Six randomized-order warm batches of 72 queries per method/site/budget, one warmup each. Date.now coarse wall-clock in isolated JS with unknown hardware/load; no CPU time, cold-start, p95 per query or amortized production claim. BFS oracle outside timed batches; path validation and consistency checks inside all methods; maps and 16 landmark tables prepared separately. Source CLI supports Node timing but was not run independently. Exposed development queries only.",clock:"Date.now milliseconds",reconstruction_ms,folds,physical_trials:0};
}

const historical=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const prior=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const inputs=historical.source_files.map(f=>{const b=fs.readFileSync(path.join(process.argv[4],f.path));if(b.length!==f.bytes||crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==f.sha)throw Error('source identity mismatch');return {...f,raw:b.toString('utf8')};});
const models=JSON.parse(fs.readFileSync(process.argv[5],'utf8'));
const reference=JSON.parse(fs.readFileSync(process.argv[6],'utf8'));
const result=evaluate(inputs,historical,prior,models,reference);
result.environment={node:process.version,platform:process.platform,arch:process.arch};
console.log(JSON.stringify(result,null,2));
