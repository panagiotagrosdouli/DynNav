import {createHash} from 'node:crypto';
import {writeFileSync,readFileSync,renameSync,openSync,fsyncSync,closeSync,unlinkSync} from 'node:fs';
import {randomUUID} from 'node:crypto';
function encodeCheckpoint(state){const payload=JSON.stringify(state);return JSON.stringify({format:'dynnav-checkpoint-v1',sha256:createHash('sha256').update(payload).digest('hex'),payload});}
function decodeCheckpoint(raw){const e=JSON.parse(raw);if(e.format!=='dynnav-checkpoint-v1'||typeof e.payload!=='string'||e.sha256!==createHash('sha256').update(e.payload).digest('hex'))throw Error('checkpoint integrity failure');return JSON.parse(e.payload);}
function saveCheckpoint(path,state){const tmp=path+'.'+randomUUID()+'.tmp';let fd;try{fd=openSync(tmp,'wx',0o600);writeFileSync(fd,encodeCheckpoint(state),'utf8');fsyncSync(fd);closeSync(fd);fd=undefined;renameSync(tmp,path);}catch(e){if(fd!==undefined)closeSync(fd);try{unlinkSync(tmp);}catch{}throw e;}}
function loadCheckpoint(path){return decodeCheckpoint(readFileSync(path,'utf8'));}
export {encodeCheckpoint,decodeCheckpoint,saveCheckpoint,loadCheckpoint};
