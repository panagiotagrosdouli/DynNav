import fs from 'node:fs';
function audit(report){
 let seed=34127;const rng=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
 const effects=[];
 for(const s of report.sites){const groups=[...new Set(s.rows.map(q=>q.t))].map(t=>s.rows.filter(q=>q.t===t)),draws=Array.from({length:10000},()=>groups.map(()=>Math.floor(rng()*groups.length)));
  for(const k of [4,8])for(const method of ["attention","direct"])for(const baseline of ["fps","gap","search","geodesic","mean",...(method==="direct"?["attention"]:["direct"])]){
   const sums=groups.map(g=>g.reduce(([a,b],q)=>[a+q.expanded[method+k],b+q.expanded[baseline+k]],[0,0]));
   const total=sums.reduce(([a,b],[x,y])=>[a+x,b+y],[0,0]);
   const vals=draws.map(draw=>{let a=0,b=0;for(const j of draw){a+=sums[j][0];b+=sums[j][1];}return 100*(1-a/b)}).sort((a,b)=>a-b);
   effects.push({site:s.site,k,method,baseline,saving_pct:100*(1-total[0]/total[1]),ci95:[vals[249],vals[9749]],goalClusters:groups.length});
  }
 }
 return {seed:34127,resamples:10000,effects,limitations:"Exploratory paired within-map cluster bootstrap, no multiplicity correction, not independent-site inference. Older baseline rows retained from #346."};
}
console.log(JSON.stringify(audit(JSON.parse(fs.readFileSync(process.argv[2],'utf8'))),null,2));
