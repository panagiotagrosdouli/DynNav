// Agent 07 independent reproduction of retained C19 aggregate statistics.
// No raw dataset retrieval, physical experiment, or new confirmatory analysis.
// Usage: node scripts/agent07/verify_c19_reanalysis.mjs INPUT_JSON REPORT_JSON
import fs from 'node:fs';

function verify(j, report) {
    const a=report.analysis, rows=j.results.C19.per_building;
    const names=["raw_term_frequency","development_fitted_tfidf"], keys=["top1","top5","reciprocal_rank"];
    const ids=[...new Set(rows.map(x=>x.scan))].sort();
    const pairs=ids.map(id=>names.map(name=>{
        const matches=rows.filter(x=>x.scan===id&&x.method===name);
        if(matches.length!==1)throw Error("bad pair");
        return matches[0];
    }));
    if(rows.length!==pairs.length*2||pairs.some(([x,y])=>x.queries!==y.queries))throw Error("pair denominator or row count");
    const n=pairs.reduce((s,[x])=>s+x.queries,0);
    let checks=0, failed=[];
    function compare(label,x,y,tol=1e-12){
        checks++;
        if(typeof x!=="number"||typeof y!=="number"||!Number.isFinite(x)||!Number.isFinite(y)||Math.abs(x-y)>tol)
            failed.push({label,actual:x,expected:y});
    }
    function sum(xs){return xs.reduce((a,b)=>a+b,0);}
    function avg(xs){return sum(xs)/xs.length;}
    function signp(xs){
        const target=Math.abs(sum(xs));let leaves=0,tail=0;
        function recurse(i,s){
            if(i===xs.length){leaves++;if(Math.abs(s)+1e-12>=target)tail++;return;}
            recurse(i+1,s-xs[i]);recurse(i+1,s+xs[i]);
        }
        recurse(0,0);return {p:tail/leaves,leaves,tail};
    }
    function interval(xs){
        let state=20261216n,mod=2n**32n;
        let out=Array.from({length:20000},()=>{
            let picked=[];
            for(let i=0;i<xs.length;i++){
                state=(1664525n*state+1013904223n)%mod;
                picked.push(xs[Number(state*BigInt(xs.length)/mod)]);
            }
            return avg(picked);
        });
        out.sort((x,y)=>x-y);return [out[499],out[19500]];
    }
    compare("building count",ids.length,a.buildings);
    compare("query count",n,a.queries);
    compare("declared test buildings",ids.length,j.results.C19.test_buildings);
    const endpoints=keys.map((key,i)=>{
        const x=pairs.map(([x])=>x[key]/x.queries),y=pairs.map(([,y])=>y[key]/y.queries);
        const d=y.map((v,k)=>v-x[k]), p=signp(d), ci=interval(d);
        const z={metric:a.endpoints[i].metric,baseline_macro:avg(x),tfidf_macro:avg(y),
            macro_difference:avg(d),micro_difference:sum(pairs.map(([x,y])=>y[key]-x[key]))/n,
            signflip_p:p.p,positive_buildings:d.filter(v=>v>1e-12).length,
            negative_buildings:d.filter(v=>v< -1e-12).length,
            tied_buildings:d.filter(v=>Math.abs(v)<=1e-12).length,cluster_bootstrap_95:ci,
            sign_configurations:p.leaves,tail:p.tail};
        for(const k of ["baseline_macro","tfidf_macro","macro_difference","micro_difference","signflip_p","positive_buildings","negative_buildings","tied_buildings"])
            compare(z.metric+" "+k,z[k],a.endpoints[i][k]);
        ci.forEach((v,k)=>compare(z.metric+" CI "+k,v,a.endpoints[i].cluster_bootstrap_95[k]));
        for(let k=0;k<2;k++)
            compare(names[k]+" "+key,sum(pairs.map(pair=>pair[k][key]))/n,j.results.C19.metrics[names[k]][z.metric]);
        return z;
    });
    for(let i=0;i<endpoints.length;i++){
        const p=endpoints[i].signflip_p;
        const sorted=endpoints.map(x=>x.signflip_p).sort((a,b)=>a-b);
        const adjusted=Math.min(1,Math.max(...sorted.map((q,k)=>q<=p?q*(sorted.length-k):0)));
        endpoints[i].holm_p=adjusted;compare(endpoints[i].metric+" holm",adjusted,a.endpoints[i].holm_p);
    }
    for(let k=0;k<2;k++)compare(names[k]+" queries",n,j.results.C19.metrics[names[k]].queries);
    for(const k of ["train_cases","train_positives","test_cases","test_positives"])
        compare("C27 "+k,j.results.C27[k],a.c27_support[k]);
    return {buildings:ids.length,queries:n,checks,failed,endpoints};
}

if(process.argv.length!==4)throw Error("Expected input and report JSON paths");
const result=verify(JSON.parse(fs.readFileSync(process.argv[2],"utf8")),
                    JSON.parse(fs.readFileSync(process.argv[3],"utf8")));
console.log(JSON.stringify(result,null,2));
process.exitCode=Number(result.failed.length>0);
