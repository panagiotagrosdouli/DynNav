import assert from 'node:assert/strict';
import {mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {createPersistentSession} from '../code/persistent_certified_session.mjs';
import {saveCheckpoint,loadCheckpoint,encodeCheckpoint,decodeCheckpoint} from '../code/checkpoint_file.mjs';
import {fileURLToPath} from 'node:url';
const opts={width:9,height:8,cells:Array(72).fill(1),calibration:[{s:0,t:71},{s:8,t:63}],landmarkCount:8,subsetSize:3,warmMask:7};
if(process.argv[2]==='--resume'){const s=createPersistentSession({...opts,checkpoint:loadCheckpoint(process.argv[3])});console.log(JSON.stringify(s.advance(1000)));}else{
 const dir=mkdtempSync(join(tmpdir(),'dynnav-checkpoint-'));try{
 const path=join(dir,'state.json'),s=createPersistentSession(opts);s.advance(19);saveCheckpoint(path,s.exportState());
 const child=spawnSync(process.execPath,[fileURLToPath(import.meta.url),'--resume',path],{encoding:'utf8'});assert.equal(child.status,0,child.stderr);assert.deepEqual(JSON.parse(child.stdout),s.advance(1000));
 const envelope=JSON.parse(encodeCheckpoint(s.exportState()));envelope.payload+=' ';assert.throws(()=>decodeCheckpoint(JSON.stringify(envelope)),/integrity/);
 console.log(JSON.stringify({status:'passed',crossProcess:true,checksumRejection:true}));
 }finally{rmSync(dir,{recursive:true,force:true});}}
