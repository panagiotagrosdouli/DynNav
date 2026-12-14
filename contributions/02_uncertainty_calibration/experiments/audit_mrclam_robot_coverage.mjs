// Audit retained MR.CLAM fold summaries; no raw data access.
import { readFileSync } from "node:fs";
function audit(data) {
  function check(ok,msg){if(!ok)throw new Error(msg);}
  const rows=[];
  check(data.results.length===2 && data.results.map(h=>h.horizon_s).sort().join(",")==="1,3","Unexpected horizons");
  for(const h of data.results){
    const fs=h.folds;
    check(fs.length===5 && new Set(fs.map(f=>f.test_robot)).size===5,"Expected five test robots");
    for(const f of fs){
      const ids=[...f.train_robots,f.cal_robot,f.test_robot];
      check(f.train_robots.length===3 && ids.slice().sort().join(",")==="1,2,3,4,5","Overlapping or missing robot partitions");
      check(f.test_rows===h.robot_windows[f.test_robot-1] && f.calibration_rows===h.robot_windows[f.cal_robot-1] && f.training_rows===f.train_robots.reduce((s,id)=>s+h.robot_windows[id-1],0),"Partition count mismatch");
      check(Number.isInteger(f.test_rows)&&f.test_rows>0,"Invalid test count");
      for(const method of ["fixed","learned"]){
        let prior=-1;
        for(const level of ["0.9","0.95","0.99"]){
          const a=f.methods[method].levels[level].calibrated;
          check(Number.isInteger(a.covered)&&a.covered>=0&&a.covered<=f.test_rows,"Invalid coverage count");
          check(Math.abs(a.coverage-a.covered/f.test_rows)<1e-10,"Coverage mismatch");
          check(Number.isFinite(a.mean_radius_m)&&a.mean_radius_m>=0,"Invalid radius");
          check(a.covered>=prior,"Nonmonotonic nested coverage");prior=a.covered;
        }
      }
    }
    for(const method of ["fixed","learned"])for(const level of ["0.9","0.95","0.99"]){
      const nominal=Number(level);
      const robots=fs.map(f=>({robot:f.test_robot,n:f.test_rows,covered:f.methods[method].levels[level].calibrated.covered,radius_m:f.methods[method].levels[level].calibrated.mean_radius_m})).map(r=>({...r,coverage:r.covered/r.n}));
      const n=robots.reduce((s,r)=>s+r.n,0), covered=robots.reduce((s,r)=>s+r.covered,0);
      const worst=robots.reduce((a,b)=>a.coverage<=b.coverage?a:b);
      rows.push({horizon_s:h.horizon_s,method,nominal,n,covered,pooled_coverage:covered/n,macro_coverage:robots.reduce((s,r)=>s+r.coverage,0)/robots.length,worst_robot:worst.robot,worst_coverage:worst.coverage,robots_below_nominal:robots.filter(r=>r.coverage<nominal).length,mean_radius_m:robots.reduce((s,r)=>s+r.radius_m*r.n,0)/n,robots});
    }
  }
  return {scope:"Retrospective audit of archived summary counts; no new raw-data execution, independent sessions, or coverage guarantee.",rows};
}
const source = process.argv[2] ?? new URL("../results/mrclam_three_way_uncertainty.json", import.meta.url);
console.log(JSON.stringify(audit(JSON.parse(readFileSync(source, "utf8"))), null, 2));
