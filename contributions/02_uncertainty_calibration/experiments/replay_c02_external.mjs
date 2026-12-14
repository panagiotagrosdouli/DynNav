// Reproduce one frozen external session using a local checkout of primary mirror.
import {readFileSync, writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {sha1ascii,parse,extract,replay,controls} from './c02_full_delayed_replay.mjs';
const [root, sessionArg, output] = process.argv.slice(2);
const session = Number(sessionArg);
if (!root || ![2,3].includes(session) || !output)
    throw Error('Usage: node replay_c02_external.mjs PRIMARY_MIRROR_ROOT 2|3 NEW_OUTPUT_JSON');
controls();
const R = new URL('../results/',import.meta.url);
const protocol = JSON.parse(readFileSync(new URL('c02_external_session_protocol_2026-12-13.json',R),'utf8'));
const modelText = readFileSync(new URL('c02_full_delayed_replay_2026-12-13.json',R),'utf8');
if (sha1ascii('blob '+modelText.length+'\0'+modelText)!==protocol.frozen_reference_blob)
    throw Error('Frozen reference identity mismatch');
const model = JSON.parse(modelText);
const results=[],diagnostics=[];
let future_mutation_checks=0;
for(let robot=1;robot<=5;robot++){
    const parsed=[];
    for(const src of protocol.sources.filter(x=>x.session===session&&x.robot===robot)){
        const bytes=readFileSync(resolve(root,src.paths[0])),s=bytes.toString('latin1');
        if(bytes.length!==src.ascii_bytes||sha1ascii('blob '+s.length+'\0'+s)!==src.git_blob)
            throw Error('Source identity mismatch: '+src.paths[0]);
        const p=parse(s,src.type==='Groundtruth'?4:3);
        parsed.push(p.rows); diagnostics.push({session,robot,type:src.type,git_blob:src.git_blob,...p.diagnostics});
    }
    for(const h of [1,3]){
        const rows=extract(...parsed,h);
        if (!rows.length) throw Error('No eligible windows');
        for(const level of [.9,.95,.99])for(const delay of [0,5,30]){
            const f=model.results.find(x=>x.horizon_s===h&&x.robot===robot&&x.level===level&&x.delay_s===delay).frozen_radius_m;
            const a=replay(rows,f,level,delay,h===1?.1:.25,.05);
            const mid=Math.floor(rows.length/2);
            const other=replay(rows.map((x,i)=>i>=mid?{...x,error:x.error+100}:x),f,level,delay,h===1?.1:.25,.05);
            if(JSON.stringify(a.decisions.slice(0,mid))!==JSON.stringify(other.decisions.slice(0,mid)))throw Error('Future leakage');
            future_mutation_checks++;
            results.push({session,robot,horizon_s:h,level,delay_s:delay,frozen_radius_m:f,metrics:a.stats});
        }
    }
}
const retained=JSON.parse(readFileSync(new URL('c02_external_dataset'+session+'_2026-12-13.json',R),'utf8'));
function compare(a,b) {
    if(typeof a==='number'&&typeof b==='number')return Math.abs(a-b)<=1e-10*Math.max(1,Math.abs(b));
    if(a===null||b===null||typeof a!=='object'||typeof b!=='object')return a===b;
    return Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>Object.hasOwn(b,k)&&compare(a[k],b[k]));
}
const retained_parity=retained.errors.length===0&&future_mutation_checks===retained.future_mutation_checks&&compare(results,retained.results)&&compare(diagnostics,retained.diagnostics);
writeFileSync(output,JSON.stringify({session,retained_parity,future_mutation_checks,diagnostics,results},null,2)+'\n',{flag:'wx'});
if(!retained_parity)process.exitCode=1;
