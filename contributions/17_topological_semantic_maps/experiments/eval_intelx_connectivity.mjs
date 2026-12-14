import fs from 'node:fs';
import crypto from 'node:crypto';
function run(bytes){
 const match=String.fromCharCode(...bytes.slice(0,40)).match(/^P5\n(\d+) (\d+)\n255\n/);if(!match)throw Error("PGM header");const W=+match[1],H=+match[2],off=match[0].length;if(bytes.length!==off+W*H)throw Error("PGM size");
 const stride=5,w=Math.floor(W/stride),h=Math.floor(H/stride),n=w*h,free=new Uint8Array(n);
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){let ok=true;for(let dy=0;dy<stride&&ok;dy++)for(let dx=0;dx<stride;dx++)if(bytes[off+(y*stride+dy)*W+x*stride+dx]!==254){ok=false;break;}free[y*w+x]=+ok;}
 function neighbors(i,fn){let x=i%w;if(x>0&&free[i-1])fn(i-1);if(x+1<w&&free[i+1])fn(i+1);if(i>=w&&free[i-w])fn(i-w);if(i+w<n&&free[i+w])fn(i+w);}
 function label(tile){const ids=new Int32Array(n);ids.fill(-1);let sizes=[];let queue=new Int32Array(n);
 for(let i=0;i<n;i++){if(!free[i]||ids[i]>=0)continue;let id=sizes.length,end=1;queue[0]=i;ids[i]=id;let tx=Math.floor((i%w)/tile),ty=Math.floor(Math.floor(i/w)/tile);
 for(let k=0;k<end;k++)neighbors(queue[k],j=>{if(ids[j]<0&&Math.floor((j%w)/tile)===tx&&Math.floor(Math.floor(j/w)/tile)===ty){ids[j]=id;queue[end++]=j;}});
 sizes.push(end);}return {ids,sizes};}
 const dense=label(Math.max(w,h)),N=dense.sizes.reduce((a,b)=>a+b,0),choose=x=>x*(x-1)/2,sumPairs=a=>a.reduce((s,v)=>s+choose(v),0),total=choose(N),positive=sumPairs(dense.sizes);
 const cases=[];
 for(let tile of [25,50,100]){const r=label(tile),edges=new Set();for(let i=0;i<n;i++)if(free[i]){for(let j of [i%w<w-1?i+1:-1,i+w<n?i+w:-1])if(j>=0&&free[j]&&r.ids[i]!==r.ids[j]){let a=Math.min(r.ids[i],r.ids[j]),b=Math.max(r.ids[i],r.ids[j]);edges.add(a+","+b);}}
 const graph={nodes:r.sizes.map((size,id)=>({id,size})),edges:[...edges].map(s=>s.split(",").map(Number))};
 function compare(g){const adj=g.nodes.map(()=>[]);for(let [u,v] of g.edges){adj[u].push(v);adj[v].push(u);}const group=new Int32Array(adj.length);group.fill(-1);let count=0;for(let i=0;i<group.length;i++){if(group[i]>=0)continue;let q=[i];group[i]=count;for(let k=0;k<q.length;k++)for(let j of adj[q[k]])if(group[j]<0){group[j]=count;q.push(j);}count++;}
 let intersections=new Map(),groups=Array(count).fill(0);for(let i=0;i<n;i++)if(free[i]){let a=dense.ids[i],b=group[r.ids[i]],key=a+","+b;groups[b]++;intersections.set(key,(intersections.get(key)||0)+1);}
 const tp=sumPairs([...intersections.values()]),fp=sumPairs(groups)-tp,fn=positive-tp;return {graph_components:count,true_positive:tp,false_positive:fp,false_negative:fn,true_negative:total-tp-fp-fn};}
 const original=compare(graph),restored=compare(JSON.parse(JSON.stringify(graph)));if(original.false_positive||original.false_negative||JSON.stringify(original)!==JSON.stringify(restored))throw Error("Topology mismatch");
 cases.push({tile_cells:tile,nodes:graph.nodes.length,undirected_edges:graph.edges.length,original,reloaded:restored});}
 return {source_dimensions:[W,H],coarse_dimensions:[w,h],stride,free_cells:N,dense_components:dense.sizes.length,unordered_distinct_pairs:total,cases,physical_robot_trials:0,semantic_labels_evaluated:false,method:"independent JS geometric quotient and component intersection audit; not existing Python C17 evaluator"};
}
const raw=fs.readFileSync(process.argv[2]);
if(crypto.createHash('sha1').update('blob '+raw.length+'\0').update(raw).digest('hex')!=='805a9ccd53cb18b564509ee41b0320d8b87f9b65')throw Error('Source Git blob mismatch');
fs.writeFileSync(process.argv[3],JSON.stringify(run(raw),null,2)+'\n');
