"""Artifact-specific offline MCAP/CDR reproduction for dedicated C03 run 49755347497.
Usage: python tools/agent11_c03_artifact_check.py ARCHIVE.zip
Requires PyYAML. Not a generic MCAP reader; only this hash-pinned uncompressed artifact.
Run without -O: assertions enforce scope and checks. No simulator or physical truth.
"""
import bisect
import collections
import hashlib
import json
import math
import struct
import sys
import zipfile
import zlib
from pathlib import Path

import yaml

archive=Path(sys.argv[1]); assert hashlib.file_digest(archive.open('rb'),'sha256').hexdigest()=='c5a23cd7ea53e116a6657bbbba4696eb2839f18c45d3a371919212d1457f3980'
z=zipfile.ZipFile(archive); assert z.testzip() is None; b=z.read('bag/bag_0.mcap'); assert b[:8]==b[-8:]==b'\x89MCAP0\r\n'
def rec(b):
 i=0
 while i<len(b):
  op,n=struct.unpack_from('<BQ',b,i);p=b[i+9:i+9+n];assert len(p)==n;yield op,p;i+=9+n
 assert i==len(b)
def string(p,o):
 n=struct.unpack_from('<I',p,o)[0];return p[o+4:o+4+n].decode(),o+4+n
schemas={};ch={};msgs=collections.defaultdict(list); chunks=0
for op,p in rec(b[8:-8]):
 if op==3:
  id=struct.unpack_from('<H',p)[0];name,o=string(p,2);enc,o=string(p,o);schemas[id]=(name,enc)
 if op==4:
  id,sid=struct.unpack_from('<HH',p);topic,o=string(p,4);enc,o=string(p,o);ch[id]=(topic,sid,enc)
 if op==6:
  st,en,size,crc=struct.unpack_from('<QQQI',p);comp,o=string(p,28);length=struct.unpack_from('<Q',p,o)[0];chunk=p[o+8:];assert not comp and len(chunk)==length==size;chunks+=1
  if crc: assert zlib.crc32(chunk)==crc
  for op,q in rec(chunk):
   if op==3:
    id=struct.unpack_from('<H',q)[0];name,o=string(q,2);enc,o=string(q,o);schemas[id]=(name,enc)
   if op==4:
    id,sid=struct.unpack_from('<HH',q);topic,o=string(q,4);enc,o=string(q,o);ch[id]=(topic,sid,enc)
   if op==5:
    id,seq,log,pub=struct.unpack_from('<HIQQ',q);msgs[id].append((log,pub,q[22:]))
by_topic={ch[i][0]:ms for i,ms in msgs.items()};counts={k:len(v) for k,v in by_topic.items()};r=json.loads(z.read('recording.json'));m=json.loads(z.read('mission/mission.json'));l=m['legs'][0];meta=yaml.safe_load(z.read('bag/metadata.yaml'))['rosbag2_bagfile_information'];assert counts==r['bag']['topic_counts'];assert counts=={x['topic_metadata']['name']:x['message_count'] for x in meta['topics_with_message_count']}
class CDR:
 def __init__(self,b): assert b[:4]==b'\x00\x01\x00\x00';self.b=b[4:];self.i=0
 def get(self,f):
  n=struct.calcsize('<'+f);self.i=(self.i+n-1)//n*n;v=struct.unpack_from('<'+f,self.b,self.i)[0];self.i+=n;return v
 def s(self):
  n=self.get('I');v=self.b[self.i:self.i+n];self.i+=n;assert v[-1]==0;return v[:-1].decode()
 def stamp(self):return self.get('i')+self.get('I')*1e-9
 def vec(self,n):return [self.get('d') for _ in range(n)]
 def header(self):return self.stamp(),self.s()
def yaw(q): x,y,z,w=q;return math.atan2(2*(w*z+x*y),1-2*(y*y+z*z))
od=[]; tf=[]; cmd=[]
for log,pub,p in by_topic['/odom']:
 c=CDR(p);t,f=c.header();child=c.s();pos=c.vec(3);q=c.vec(4);assert (f,child)==('odom','base_footprint');od.append((t,*pos[:2],yaw(q)))
for log,pub,p in by_topic['/tf']:
 c=CDR(p);n=c.get('I')
 for _ in range(n):
  t,f=c.header();child=c.s();pos=c.vec(3);q=c.vec(4)
  if (f,child)==('map','odom'):tf.append((t,*pos[:2],yaw(q)))
for log,pub,p in by_topic['/cmd_vel']:
 c=CDR(p);v=c.vec(3);w=c.vec(3);assert c.i==len(c.b);cmd.append((log,v[0],w[2]))
# Only prior transform, bounded age, no world truth. Same simulated clock stamps.
tf.sort(); ts=[x[0] for x in tf]; mapped=[];ages=[]
for t,x,y,_a in od:
 k=bisect.bisect_right(ts,t)-1
 if k<0 or t-ts[k]>.2:continue
 tt,tx,ty,theta=tf[k];ages.append(t-tt);mapped.append((t,tx+math.cos(theta)*x-math.sin(theta)*y,ty+math.sin(theta)*x+math.cos(theta)*y))
def dist(a,b):return math.dist(a,b)
end=cmd[-1][0]; last=[x for x in cmd if end-x[0]<=5e9];goal=l['goal_map_xy'];d=lambda x:dist(x[1:3],goal)
res={'counts':counts,'chunks':chunks,'odom_first':od[0],'odom_last':od[-1],'odom_net_m':dist(od[0][1:3],od[-1][1:3]),'odom_path_m':sum(dist(a[1:3],b[1:3]) for a,b in zip(od,od[1:], strict=False)),'tf_map_odom_count':len(tf),'map_matches':len(mapped),'max_tf_age_s':max(ages),'map_first':mapped[0],'map_last':mapped[-1],'map_last_error_m':d(mapped[-1]),'map_min_goal_error_m':min(map(d,mapped)),'map_min_goal_error_time_s':min(mapped,key=d)[0],'reported_error_recomputed_m':dist(l['final_map_xy'],goal),'last_5_wall_seconds_commands':len(last),'last_5_wall_seconds_max_abs_linear_m_s':max(abs(x[1]) for x in last),'last_5_wall_seconds_max_abs_angular_rad_s':max(abs(x[2]) for x in last),'last_5_wall_seconds_mean_abs_linear_m_s':sum(abs(x[1]) for x in last)/len(last),'last_5_wall_seconds_mean_abs_angular_rad_s':sum(abs(x[2]) for x in last)/len(last),'last_cmd':cmd[-1]}
print(json.dumps(res,indent=2,allow_nan=False))
