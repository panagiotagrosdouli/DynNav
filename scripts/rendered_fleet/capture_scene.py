"""Retain unmodified ROS Image pixels from independent Gazebo scene cameras."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts/research_fleet"))
from fleet_common import registry
from commission import png_from_rgb, stamp
import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ids",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    robots=registry(a.ids)
    a.out.mkdir(parents=True,exist_ok=True)
    rclpy.init()
    node=rclpy.create_node("dynnav_scene_capture")
    entries={r["id"]:[] for r in robots}
    latest={}
    subs=[]
    def receive(msg,rid):
        if msg.width<1 or msg.height<1 or msg.encoding.lower() not in ("rgb8","bgr8","rgba8","bgra8","mono8"):
            return
        latest[rid]=msg
        records=entries[rid]
        if len(records)>=4 or (records and stamp(msg)-records[-1]["sim_time_s"]<1.0):
            return
        path=a.out/f"{rid}_scene_{len(records)}.png"
        if png_from_rgb(msg,path):
            records.append(dict(path=path.name,sim_time_s=stamp(msg),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),width=msg.width,height=msg.height,encoding=msg.encoding))
    for r in robots:
        subs.append(node.create_subscription(Image,f"/model/{r['namespace']}/scene_camera",lambda m,i=r["id"]:receive(m,i),qos_profile_sensor_data))
    # The independent camera is captured throughout the run. The completion
    # marker is created by the shell only when the ROS commissioning driver exits.
    deadline=time.monotonic()+210
    while time.monotonic()<deadline and not (a.out/"commission_finished").exists():
        rclpy.spin_once(node,timeout_sec=.1)
    for rid,msg in latest.items():
        path=a.out/f"{rid}_scene_final.png"
        if png_from_rgb(msg,path):
            raw=path.read_bytes()
            row=dict(path=path.name,sim_time_s=stamp(msg),sha256=hashlib.sha256(raw).hexdigest(),width=msg.width,height=msg.height,encoding=msg.encoding)
            entries[rid].append(row)
            # Bounded transport of actual PNG bytes for evidence retention, no generated images.
            if len(raw)<=100_000:
                payload=base64.b64encode(raw).decode()
                for i in range(0,len(payload),4096):
                    print("SCENE_PNG_CHUNK "+json.dumps(dict(id=rid,index=i//4096,data=payload[i:i+4096])),flush=True)
                print("SCENE_PNG_META "+json.dumps(dict(id=rid,bytes=len(raw),chunks=(len(payload)+4095)//4096,**row)),flush=True)
    report=dict(evidence="Gazebo-rendered overhead observation camera via ROS2 image bridge",robots=entries)
    (a.out/"scene_report.json").write_text(json.dumps(report,indent=2)+"\n")
    node.destroy_node()
    rclpy.shutdown()
    if any(len(rows)<2 or not rows[-1]["path"].endswith("_final.png") for rows in entries.values()):
        raise SystemExit("Missing independent Gazebo scene images")


if __name__=="__main__":
    main()
