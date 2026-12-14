// Exact worst-case single internal vertex replacement distance.
function neighbors(k){const [x,y]=k.split(",").map(Number);return [[x+1,y],[x-1,y],[x,y+1],[x,y-1]].map(p=>p.join(","))}
function bfs(free,start,goal,removed=null){
 if(!free.has(start)||!free.has(goal)||start===removed||goal===removed)return null;
 const q=[start],parent=new Map([[start,null]]);
 for(let i=0;i<q.length;i++){const u=q[i];if(u===goal){const p=[];for(let v=u;v!==null;v=parent.get(v))p.push(v);return p.reverse()}for(const v of neighbors(u))if(v!==removed&&free.has(v)&&!parent.has(v)){parent.set(v,u);q.push(v)}}
 return null;
}
function replacement(free,start,goal){
 const p=bfs(free,start,goal);if(!p)return {status:"unreachable",steps:null,worst_steps:null};
 let worst=p.length-1,mandatory=[],witness=null;
 for(const v of p.slice(1,-1)){const q=bfs(free,start,goal,v);if(!q)mandatory.push(v);else if(q.length-1>worst){worst=q.length-1;witness=v}}
 return {status:mandatory.length?"disconnectable":"finite",steps:p.length-1,worst_steps:mandatory.length?null:worst,finite_worst_steps:worst,mandatory,witness,path:p};
}
export {neighbors,bfs,replacement};
