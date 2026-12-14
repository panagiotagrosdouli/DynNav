// Run with local pinned R2R seen and unseen JSON files.
const fs=require('node:fs');
function evaluate(dev,test){
 const tokens=s=>s.toLowerCase().match(/[a-z0-9]+/g)||[];
 const tf=s=>{const a=new Map();for(const t of tokens(s))a.set(t,(a.get(t)||0)+1);return a;};
 const valid=r=>r.scan&&Array.isArray(r.path)&&r.path.length>=2&&Array.isArray(r.instructions)&&r.instructions.length===3&&r.instructions.every(s=>typeof s==="string"&&s.trim());
 for(const a of [dev,test])if(!Array.isArray(a)||new Set(a.map(r=>r.path_id)).size!==a.length)throw Error("unexpected R2R schema");
 if(!test.every(valid))throw Error("invalid test rows");
 const testScans=new Set(test.map(x=>x.scan));const fit=dev.filter(x=>valid(x)&&!testScans.has(x.scan));if(!fit.length||!test.length)throw Error("empty split");
 const df=new Map();let n=0;for(const r of fit)for(const s of r.instructions){n++;for(const w of new Set(tokens(s)))df.set(w,(df.get(w)||0)+1);}
 const weight=w=>Math.log((1+n)/(1+(df.get(w)||0)))+1;
 function cosine(a,b){let dot=0,na=0,nb=0;for(const [w,c] of a){let v=c*weight(w);na+=v*v;dot+=v*(b.get(w)||0)*weight(w);}for(const [w,c] of b)nb+=(c*weight(w))**2;return na&&nb?dot/Math.sqrt(na*nb):0;}
 function jaccard(a,b){let i=0;for(const w of a.keys())i+=+b.has(w);return i/(a.size+b.size-i||1);}
 const results=[];for(const scan of [...testScans].sort()){const group=test.filter(x=>x.scan===scan);if(group.length<2)continue;
 for(let refIndex=0;refIndex<3;refIndex++){const docs=group.map(r=>({id:r.path_id,tf:tf(r.instructions[refIndex])}));for(const r of group)for(let k=0;k<3;k++){if(k===refIndex)continue;const q=tf(r.instructions[k]);for(const [name,fn] of [["jaccard",jaccard],["tfidf",cosine]]){const scored=docs.map(d=>({id:d.id,score:fn(q,d.tf)})).sort((a,b)=>b.score-a.score||a.id-b.id);const rank=scored.findIndex(x=>x.id===r.path_id)+1;results.push({scan,method:name,candidates:docs.length,rank});}}}}
 const metric=rows=>({queries:rows.length,top1:rows.filter(x=>x.rank===1).length/rows.length,top5:rows.filter(x=>x.rank<=5).length/rows.length,mrr:rows.reduce((s,x)=>s+1/x.rank,0)/rows.length,random_top1:rows.reduce((s,x)=>s+1/x.candidates,0)/rows.length});
 return {dev_routes:dev.length,fit_routes:fit.length,test_routes:test.length,test_scans:testScans.size,fit_scans:new Set(fit.map(x=>x.scan)).size,excluded_dev_routes:dev.length-fit.length,invalid_dev_routes:dev.filter(x=>!valid(x)).map(x=>x.path_id),metrics:Object.fromEntries(["jaccard","tfidf"].map(m=>[m,metric(results.filter(r=>r.method===m))])),per_scan:[...testScans].sort().map(scan=>({scan,metrics:Object.fromEntries(["jaccard","tfidf"].map(m=>[m,metric(results.filter(r=>r.method===m&&r.scan===scan))]))}))};
}
if(process.argv.length!==4)throw Error('Usage: node eval_recorded_route_catalog.cjs seen.json unseen.json');
console.log(JSON.stringify(evaluate(...process.argv.slice(2).map(p=>JSON.parse(fs.readFileSync(p,'utf8')))),null,2));
