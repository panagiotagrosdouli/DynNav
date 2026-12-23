import {readFileSync} from 'node:fs';
const j=JSON.parse(readFileSync(process.argv[2] ?? new URL('../results/mit_third_floor_2026-12-13.json',import.meta.url),'utf8'));
const names=['ALT16_euclidean','learned_Intel Research Lab','learned_MIT CSAIL'];
const rows=j.rows;
for(const r of rows)for(const n of [...names,'oracle']){const m=r.methods[n];if(m.cost!==r.cost||!Number.isSafeInteger(m.expanded)||m.expanded<1)throw Error('invalid evidence');}
const sums=names.map(n=>rows.reduce((s,r)=>s+r.methods[n].expanded,0));
const best=rows.reduce((s,r)=>s+Math.min(...names.map(n=>r.methods[n].expanded)),0);
console.log(JSON.stringify({scope:'retrospective recorded-map results; oracle selector is not deployable; no timing claim',queries:rows.length,sums:Object.fromEntries(names.map((n,i)=>[n,sums[i]])),oracle_selector_expansions:best,saving_pct:100*(sums[0]-best)/sums[0],paired:names.slice(1).map(n=>{const d=rows.map(r=>r.methods[n].expanded-r.methods[names[0]].expanded);return {name:n,wins:d.filter(x=>x<0).length,ties:d.filter(x=>x===0).length,losses:d.filter(x=>x>0).length};})},null,2));
