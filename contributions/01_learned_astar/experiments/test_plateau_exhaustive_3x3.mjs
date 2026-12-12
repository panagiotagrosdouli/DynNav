import { grid, predict, landmarks, alt, search, rankFeatures, searchLazy } from './plateau_search_core.mjs';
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
