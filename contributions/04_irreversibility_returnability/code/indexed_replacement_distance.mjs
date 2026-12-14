// Integer-index BFS and exact replacement distance.
function graph(keys){
 const ids=new Map(keys.map((k,i)=>[k,i]));
 if(ids.size!==keys.length)throw Error("duplicate vertex");
 const nb=keys.map(k=>{const [x,y]=k.split(",").map(Number);return [[x+1,y],[x-1,y],[x,y+1],[x,y-1]].map(p=>ids.get(p.join(","))).filter(i=>i!==undefined)});
 return {keys,ids,nb};
}
function search(g,s,t,removed=-1,wantPath=false){
 if(s===undefined||t===undefined||s===removed||t===removed)return {steps:null,path:null};
 const dist=new Int32Array(g.keys.length).fill(-1),q=new Int32Array(g.keys.length),par=wantPath?new Int32Array(g.keys.length).fill(-1):null;
 let head=0,tail=0;q[tail++]=s;dist[s]=0;
 while(head<tail){const u=q[head++];if(u===t){const path=[];if(wantPath){for(let v=t;v!==-1;v=par[v])path.push(v);path.reverse()}return {steps:dist[t],path:wantPath?path:null}}for(const v of g.nb[u])if(v!==removed&&dist[v]<0){dist[v]=dist[u]+1;if(par)par[v]=u;q[tail++]=v}}
 return {steps:null,path:null};
}
function replacement(g,a,b){
 const s=g.ids.get(a),t=g.ids.get(b),p=search(g,s,t,-1,true);
 if(p.steps===null)return {steps:null,worst_steps:null,mandatory:[],finite_worst_steps:null,witness:null};
 let worst=p.steps,witness=null,mandatory=[];
 for(const v of p.path.slice(1,-1)){const d=search(g,s,t,v).steps;if(d===null)mandatory.push(g.keys[v]);else if(d>worst){worst=d;witness=g.keys[v]}}
 return {steps:p.steps,worst_steps:mandatory.length?null:worst,finite_worst_steps:worst,mandatory,witness};
}
export {graph,search,replacement};
