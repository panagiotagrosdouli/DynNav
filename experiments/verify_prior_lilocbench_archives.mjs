// Run from repository root: node experiments/verify_prior_lilocbench_archives.mjs
import fs from 'node:fs';
import crypto from 'node:crypto';
const paths=["evidence/c01_real_map_verified_2026-12-10.json","evidence/c02_real_dingo_intervals_2026-12-10.json","evidence/c04_real_recorded_changes_2026-12-10.json"];
for(const p of paths){const j=JSON.parse(fs.readFileSync(p,'utf8'));const b=Buffer.from(j.archive_base64_chunks.join(''),'base64');const sha=crypto.createHash('sha256').update(b).digest('hex');if(sha!==j.archive.sha256||b.length!==j.archive.bytes||b.readUInt32LE(b.length-22)!==0x06054b50||b.readUInt16LE(b.length-12)!==j.archive.files)throw Error('archive mismatch '+p);console.log(JSON.stringify({path:p,sha256:sha,bytes:b.length,files:j.archive.files}));}
