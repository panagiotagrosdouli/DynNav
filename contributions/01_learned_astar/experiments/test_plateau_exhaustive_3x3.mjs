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


function test(){
 let masks=0,reachable=0,unreachable=0,checks=0,executions=0,identity=0;
 for(let mask=0;mask<512;mask++){masks++;const w=3,h=3,n=9,g=Uint8Array.from({length:n},(_,i)=>(mask>>i)&1);
 function nb(u){let x=u%w;return [x?u-1:-1,x<w-1?u+1:-1,u>=w?u-w:-1,u+w<n?u+w:-1].filter(v=>v>=0&&g[v]);}
 function bfs(s){let d=new Int32Array(n).fill(-1),q=[s];d[s]=0;for(let i=0;i<q.length;i++)for(let v of nb(q[i]))if(d[v]<0){d[v]=d[q[i]]+1;q.push(v);}return {d,q};}
 function man(a,b){return Math.abs(a%w-b%w)+Math.abs(Math.floor(a/w)-Math.floor(b/w));}
 function feat(u,t){let dx=t%w-u%w,dy=Math.floor(t/w)-Math.floor(u/w);return [dx/100,dy/100,Math.hypot(dx,dy)/100,man(u,t)/100,Math.max(Math.abs(dx),Math.abs(dy))/100,nb(u).length/4,1-nb(u).length/4,0,0,u%w/2,Math.floor(u/w)/2];}
 const m={w,h,n,g,nb,bfs,man,feat},predict=x=>Math.sin(201*x[0]+103*x[1]+4*x[5]+77*x[10]);
 for(let s=0;s<n;s++)if(g[s]){let sd=bfs(s);let ds=[bfs(Math.min(...sd.q)).d];for(let t=0;t<n;t++)if(g[t]){let C=sd.d[t];if(C<0){unreachable++;continue;}reachable++;if(s===t)identity++;
 const gd=bfs(t).d;
 for(let k of [0,1]){let mandatory=0,max=-1;for(let u of sd.q){let f=sd.d[u]+alt(m,u,t,ds,k);if(f<C){mandatory++;if(sd.d[u]+gd[u]===C)max=Math.max(max,sd.d[u]);}}
 let floor=mandatory+C-max;
 let classic=search(m,s,t,k,"classic",null,ds,gd,C),oracle=search(m,s,t,k,"oracle",null,ds,gd,C),eager=search(m,s,t,k,"rank",{alpha:.25,predict},ds,gd,C),lazy=searchLazy(m,s,t,k,ds,predict,C);
 for(let z of [classic,oracle,eager,lazy])if(z.cost!==C||!z.path_valid||z.below!==mandatory||z.expanded<floor)throw Error("control violation mask "+mask);
 if(oracle.expanded!==floor||eager.expanded!==lazy.expanded||eager.neural_calls!==lazy.offers||lazy.calls>lazy.offers)throw Error("equivalence violation");
 checks++;executions+=4;
 }}}
 }
 return {status:"executed_exhaustive_synthetic_3x3_controls",masks,reachable_ordered_pairs:reachable,identity_pairs:identity,unreachable_ordered_pairs_detected_by_BFS:unreachable,query_heuristic_combinations:checks,search_executions:executions,scope:"All 512 masks, all ordered free endpoints, reachable including start=goal, Manhattan and one component landmark. Unreachable pairs classified by BFS and not passed to reachable-only search. Fixed deterministic synthetic score; not real-data evaluation. Cost, path, exact expansion floor and eager/lazy count agreement checked."};
}

console.log(JSON.stringify(test(),null,2));
