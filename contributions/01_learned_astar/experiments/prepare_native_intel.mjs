import fs from 'node:fs';
import crypto from 'node:crypto';
import {grid} from './plateau_search_core.mjs';
const b=fs.readFileSync(process.argv[2]);
if(crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!=='3017aff0d227860e611cff1370e3d43d3d2488be')throw Error('blob mismatch');
const m=grid(b.toString('utf8'));
console.error(JSON.stringify(m.summary));
process.stdout.write(m.w+' '+m.h+'\n');
process.stdout.write(Buffer.from(Array.from(m.g,x=>x?0:255)));
