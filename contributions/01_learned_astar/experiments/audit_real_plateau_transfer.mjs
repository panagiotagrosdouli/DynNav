import fs from 'node:fs';
function analyze(report){
 const goals=[...new Set(report.rows.map(r=>r.t))],groups=goals.map(t=>report.rows.filter(r=>r.t===t));
 if(groups.length!==12||groups.some(g=>g.length!==8))throw Error('cluster design mismatch');
 let state=20261217;const rand=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;};
 const draws=Array.from({length:20000},()=>groups.map(()=>Math.floor(rand()*groups.length)));
 return ['classic','linear','mlp8'].map(name=>{
  const pairs=groups.map(g=>g.reduce(([a,b],r)=>[a+r.methods[name].expanded,b+r.methods.euclidean.expanded],[0,0]));
  const values=draws.map(d=>{let a=0,b=0;for(const i of d){a+=pairs[i][0];b+=pairs[i][1];}return 100*(1-a/b);}).sort((a,b)=>a-b);
  return {method:name,saving_pct:100*(1-pairs.reduce((s,p)=>s+p[0],0)/pairs.reduce((s,p)=>s+p[1],0)),percentile_95_ci:[values[499],values[19499]],wins:report.rows.filter(r=>r.methods[name].expanded<r.methods.euclidean.expanded).length,ties:report.rows.filter(r=>r.methods[name].expanded===r.methods.euclidean.expanded).length,losses:report.rows.filter(r=>r.methods[name].expanded>r.methods.euclidean.expanded).length};
 });
}
const report=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
console.log(JSON.stringify({evidence:'exploratory_within_map_goal_cluster_bootstrap',draws:20000,seed:20261217,effects:analyze(report)},null,2));
