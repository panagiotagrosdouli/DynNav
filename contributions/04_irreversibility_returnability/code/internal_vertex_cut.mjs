// C04 exact internal vertex cut using split nodes and integral augmenting paths.
function graph(keys){
 const ids=new Map(keys.map((k,i)=>[k,i]));
 if(ids.size!==keys.length)throw Error("duplicate vertex");
 const nb=keys.map(k=>{const [x,y]=k.split(",").map(Number);if(![x,y].every(Number.isSafeInteger)||`${x},${y}`!==k)throw Error("invalid coordinate");return [[x+1,y],[x-1,y],[x,y+1],[x,y-1]].map(p=>ids.get(p.join(","))).filter(i=>i!==undefined)});
 return {keys,ids,nb};
}
function connected(g,s,t,removed=new Set()){
 if(s===undefined||t===undefined||removed.has(s)||removed.has(t))return false;
 const seen=new Uint8Array(g.keys.length),q=[s];seen[s]=1;
 for(let i=0;i<q.length;i++){const u=q[i];if(u===t)return true;for(const v of g.nb[u])if(!seen[v]&&!removed.has(v)){seen[v]=1;q.push(v)}}
 return false;
}
function minInternalCut(g,a,b,allowed=null){
 const s=g.ids.get(a),t=g.ids.get(b),n=g.keys.length;
 if(s===undefined||t===undefined||s===t)throw Error("distinct valid endpoints required");
 if(!connected(g,s,t))return {status:"disconnected",minimum:0,witness:[]};
 const eligible=new Set();for(let i=0;i<n;i++)if(i!==s&&i!==t&&(allowed===null||allowed.has(g.keys[i])))eligible.add(i);
 if(connected(g,s,t,eligible))return {status:"no_finite_internal_cut",minimum:null,witness:[]};
 const inf=n+1,N=2*n,adj=Array.from({length:N},()=>[]);
 function edge(u,v,c){adj[u].push({to:v,rev:adj[v].length,c});adj[v].push({to:u,rev:adj[u].length-1,c:0})}
 for(let i=0;i<n;i++){edge(2*i,2*i+1,eligible.has(i)?1:inf);for(const j of g.nb[i])edge(2*i+1,2*j,inf)}
 const start=2*s+1,end=2*t,prev=new Int32Array(N),pe=new Int32Array(N);let flow=0;
 while(true){prev.fill(-1);prev[start]=start;const q=[start];
  for(let i=0;i<q.length&&prev[end]===-1;i++){const u=q[i];for(let j=0;j<adj[u].length;j++){const e=adj[u][j];if(e.c>0&&prev[e.to]===-1){prev[e.to]=u;pe[e.to]=j;q.push(e.to);if(e.to===end)break}}}
  if(prev[end]===-1)break;
  let push=inf;for(let v=end;v!==start;v=prev[v])push=Math.min(push,adj[prev[v]][pe[v]].c);
  for(let v=end;v!==start;v=prev[v]){const e=adj[prev[v]][pe[v]];e.c-=push;adj[v][e.rev].c+=push}flow+=push;if(flow>=inf)throw Error("finite cut bound violated");
 }
 const cut=[...eligible].filter(i=>prev[2*i]!==-1&&prev[2*i+1]===-1);
 if(cut.length!==flow||connected(g,s,t,new Set(cut)))throw Error("cut certificate invalid");
 return {status:"finite",minimum:flow,witness:cut.map(i=>g.keys[i])};
}
export {graph,connected,minInternalCut};
