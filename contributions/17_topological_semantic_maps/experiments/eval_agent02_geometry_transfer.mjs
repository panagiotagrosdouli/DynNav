// Standalone reproduction of the fixed C17 geometry transfer protocol.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {pathToFileURL} from 'node:url';
import {graph,fit,calibrate,score,summarize} from './agent02_geometry_graph_core.mjs';

export function verifySelection(source, inventory) {
  const ids=inventory.trim().split(/\r?\n/).sort();
  if(ids.length!==90||new Set(ids).size!==ids.length||ids.some(x=>!/^[A-Za-z0-9]+$/.test(x)))
    throw Error('invalid scan inventory');
  const historical=ids.filter((_,i)=>i%7===0);
  const heldout=ids.filter((_,i)=>i%7===1);
  const expected=[...historical,...heldout].map((id,i)=>({
    path:'connectivity/'+id+'_connectivity.json',split:i<6?'train':i<13?'calibration':'test'
  }));
  if(source.manifest.length!==expected.length||source.inventory_count!==90||
     source.manifest.some((v,i)=>v.path!==expected[i].path||v.split!==expected[i].split||
       !/^[0-9a-f]{40}$/.test(v.blob)||!Number.isSafeInteger(v.bytes)||v.bytes<=0))
    throw Error('invalid fixed source selection or identity');
  return expected;
}
export function readVerified(root, relative, bytes, blob) {
  if(!/^connectivity\/(?:scans\.txt|[A-Za-z0-9]+_connectivity\.json)$/.test(relative)||
     !Number.isSafeInteger(bytes)||bytes<=0||bytes>10000000||!(/^[0-9a-f]{40}$/.test(blob)))
    throw Error('invalid source descriptor');
  const p=path.join(root,relative);
  if(fs.statSync(p).size!==bytes)throw Error('source size mismatch: '+relative);
  const b=fs.readFileSync(p);
  const sha=crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
  if(b.length!==bytes||sha!==blob)throw Error('source identity mismatch: '+relative);
  return b.toString('utf8');
}
export function replay(source, root) {
  const inventory=readVerified(root,source.inventory_path,source.inventory_bytes,source.inventory_blob);
  verifySelection(source,inventory);
  const load=f=>graph({path:f.path,rows:JSON.parse(readVerified(root,f.path,f.bytes,f.blob))});
  const train=source.manifest.filter(f=>f.split==='train').map(load);
  const models={distance_logistic:fit(train,'distance'),geometry_logistic:fit(train,'geometry')};
  const training={protocol:'equal building weight; 160 full batch steps; learning rate .3; L2 .01; train only',models,
    training:train.map(g=>({path:g.path,viewpoints:g.n,reference_edges:g.positive,unordered_pairs:g.pairs.length}))};
  const calibration=calibrate(source.manifest.filter(f=>f.split==='calibration').map(load),models);
  const rows=source.manifest.filter(f=>f.split==='test').map(f=>score(load(f),models,calibration));
  return {training,calibration,test:{rows,summary:summarize(rows)}};
}

if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  if(process.argv.length!==4)throw Error('usage: node eval_agent02_geometry_transfer.mjs SOURCE_ROOT OUTPUT_JSON');
  const source=JSON.parse(fs.readFileSync(new URL('./agent02_topology_sources.json',import.meta.url),'utf8'));
  const result=replay(source,process.argv[2]);
  fs.writeFileSync(process.argv[3],JSON.stringify(result,null,2)+'\n');
}
