// C04 exact rooted internal single-vertex cut profile.
function graph(cells){
 const keys=[...cells];if(keys.some(k=>typeof k!=="string"||!/^(-?\d+),(-?\d+)$/.test(k))||new Set(keys).size!==keys.length)throw Error("invalid cells");
 const ids=new Map(keys.map((k,i)=>[k,i]));
 const nb=keys.map(k=>{const [x,y]=k.split(",").map(Number);if(![x,y].every(Number.isSafeInteger)||`${x},${y}`!==k)throw Error("invalid coordinate");return [[x+1,y],[x-1,y],[x,y+1],[x,y-1]].map(p=>ids.get(p.join(","))).filter(i=>i!==undefined)});
 return {keys,ids,nb};
}
function rootCuts(g,base){
 const root=g.ids.get(base);if(root===undefined)throw Error("base absent");
 const n=g.keys.length,disc=new Int32Array(n).fill(-1),low=new Int32Array(n),parent=new Int32Array(n).fill(-1),next=new Int32Array(n),children=Array.from({length:n},()=>[]);let clock=0;
 disc[root]=low[root]=clock++;const stack=[root];
 while(stack.length){const u=stack.at(-1);if(next[u]<g.nb[u].length){const v=g.nb[u][next[u]++];if(disc[v]<0){parent[v]=u;children[u].push(v);disc[v]=low[v]=clock++;stack.push(v)}else if(v!==parent[u])low[u]=Math.min(low[u],disc[v]);}else{stack.pop();if(parent[u]>=0)low[parent[u]]=Math.min(low[parent[u]],low[u]);}}
 const count=new Int32Array(n).fill(-1);count[root]=0;const q=[root];
 for(let i=0;i<q.length;i++){const u=q[i];for(const v of children[u]){count[v]=count[u]+Number(u!==root&&low[v]>=disc[u]);q.push(v)}}
 function separators(goal){const v=g.ids.get(goal);if(v===undefined||disc[v]<0)return null;const out=[];for(let x=v;parent[x]>=0;x=parent[x]){const p=parent[x];if(p!==root&&low[x]>=disc[p])out.push(g.keys[p]);}if(out.length!==count[v])throw Error("inconsistent cut count");return out;}
 return {count,separators};
}
function reachable(g,a,b,deleted=-1){if(a===deleted||b===deleted)return false;const seen=new Set([a]),q=[a];for(let i=0;i<q.length;i++){const u=q[i];if(u===b)return true;for(const v of g.nb[u])if(v!==deleted&&!seen.has(v)){seen.add(v);q.push(v)}}return false}
export {graph,rootCuts,reachable};
