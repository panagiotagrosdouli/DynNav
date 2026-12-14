// Run from the repository root with a local pinned mirror, never publish raw rows.
import {readFileSync, writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {sha1ascii, parse, extract, run, controls} from './c02_full_delayed_replay.mjs';
const [root, output] = process.argv.slice(2);
if (!root || !output) throw Error('Usage: node replay_c02_full_delayed.mjs DATA_ROOT NEW_OUTPUT_JSON');
const manifest = JSON.parse(readFileSync(new URL('../results/mrclam_three_way_uncertainty.json', import.meta.url), 'utf8'));
const groups = {1:[],3:[]}, diagnostics = [];
const software_controls_passed = controls();
for (let i=0; i<5; i++) {
    const parsed=[];
    for (let j=0; j<2; j++) {
        const src=manifest.source_files[2*i+j];
        const bytes=readFileSync(resolve(root,src.path));
        const s=bytes.toString('latin1');
        if (bytes.length!==src.ascii_bytes || sha1ascii('blob '+s.length+'\0'+s)!==src.git_blob)
            throw Error('Source identity mismatch: '+src.path);
        const p=parse(s,j?3:4);
        parsed.push(p.rows); diagnostics.push({path:src.path,git_blob:src.git_blob,...p.diagnostics});
    }
    for (const h of [1,3]) groups[h].push(extract(...parsed,h));
}
const counts={1:groups[1].map(x=>x.length),3:groups[3].map(x=>x.length)};
if (JSON.stringify(counts)!==JSON.stringify({1:[1471,1484,1481,1433,1482],3:[484,492,491,470,491]}))
    throw Error('Window count mismatch');
const results=run(groups);
const retained=JSON.parse(readFileSync(new URL('../results/c02_full_delayed_replay_2026-12-13.json',import.meta.url),'utf8'));
function compare(a,b) {
    if (typeof a==='number' && typeof b==='number') return Math.abs(a-b)<=1e-10*Math.max(1,Math.abs(b));
    if (a===null || b===null || typeof a!=='object' || typeof b!=='object') return a===b;
    return Object.keys(a).length===Object.keys(b).length && Object.keys(a).every(k=>Object.hasOwn(b,k)&&compare(a[k],b[k]));
}
const retained_parity=compare(results,retained.results)&&compare(diagnostics,retained.diagnostics);
writeFileSync(output,JSON.stringify({source_commit:manifest.source_commit,counts,diagnostics,software_controls_passed,retained_parity,results},null,2)+'\n',{flag:'wx'});
if(!retained_parity) process.exitCode=1;
