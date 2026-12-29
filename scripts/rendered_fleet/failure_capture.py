"""C20 controlled navigation outcome recordings from real Gazebo ROS messages."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/research_fleet"))
from fleet_common import bridge_config, registry, world

BATCHES = 6
HORIZON = 10.
TOLERANCE = .12


def scenarios(batch):
    if not 0 <= batch < BATCHES:
        raise ValueError("invalid batch")
    return [dict(id=f"c20_b{batch}_e{i}", batch=batch,
                 goal=.76+.025*batch+.02*(i//2),
                 obstacle_x=.64+.028*batch+.02*(i//2) if i%2 else 3.,
                 obstacle_width=.18+.025*batch, y=6.*i)
            for i in range(4)]


def build(batch, out):
    out.mkdir(parents=True, exist_ok=True)
    robot = registry("C20")[0]
    root = ET.fromstring(world([robot], True))
    w = root.find("world")
    original = w.find("model[@name='c20']")
    w.remove(original)
    w.remove(w.find("model[@name='marker_c20']"))
    robots = []
    for s in scenarios(batch):
        ns = s["id"]
        clone = ET.fromstring(ET.tostring(original, encoding="unicode").replace("c20", ns))
        clone.find("pose").text = f"0 {s['y']} .015 0 0 0"
        w.append(clone)
        rgb = f"{.25+.08*batch} {.36+.05*(len(robots)//2)} {.75-.07*batch}"
        w.append(ET.fromstring(f"""<model name="obstacle_{ns}"><static>true</static>
          <pose>{s['obstacle_x']} {s['y']} .35 0 0 0</pose><link name="box">
          <collision name="collision"><geometry><box><size>{s['obstacle_width']} .85 .7</size></box></geometry></collision>
          <visual name="box"><geometry><box><size>{s['obstacle_width']} .85 .7</size></box></geometry>
          <material><ambient>{rgb} 1</ambient><diffuse>{rgb} 1</diffuse></material>
          </visual></link></model>"""))
        robots.append(dict(robot, namespace=ns))
    ET.indent(root)
    (out/"world.sdf").write_text(ET.tostring(root, encoding="unicode")+"\n")
    (out/"bridge.yaml").write_text(json.dumps(bridge_config(robots, True), indent=2))
    (out/"scenarios.json").write_text(json.dumps(scenarios(batch), indent=2))


def front_clearance(msg):
    if not msg.ranges:
        raise ValueError("empty scan")
    good = [float(r) for i,r in enumerate(msg.ranges)
            if abs(msg.angle_min+i*msg.angle_increment)<=.35
            and math.isfinite(r) and msg.range_min<=r<=msg.range_max]
    return min(good, default=float(msg.range_max))


def command(remaining, clearance):
    if not math.isfinite(remaining) or not math.isfinite(clearance):
        raise ValueError("nonfinite controller input")
    return 0. if remaining<=.035 or clearance<=.32 else min(.18, remaining)


def capture(batch, out):
    import rclpy
    from commission import png_from_rgb, pose, stamp
    from geometry_msgs.msg import Twist
    from nav_msgs.msg import Odometry
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import Image, LaserScan

    specs = scenarios(batch)
    rclpy.init()
    node = rclpy.create_node("dynnav_c20_failure_capture")
    latest, pubs, initial = {}, {}, {}
    subs, done = [], set()
    traces = {s["id"]:[] for s in specs}
    images = {s["id"]:[] for s in specs}

    def send(rid,v=0.):
        msg = Twist()
        msg.linear.x = float(v)
        pubs[rid].publish(msg)

    for s in specs:
        rid = s["id"]
        prefix = f"/model/{rid}/"
        pubs[rid] = node.create_publisher(Twist,prefix+"cmd_vel",10)
        for topic,kind in (("odometry",Odometry),("ground_truth",Odometry),
                           ("scan",LaserScan),("rgb",Image)):
            subs.append(node.create_subscription(kind,prefix+topic,
                lambda m,key=(rid,topic):latest.__setitem__(key,m),qos_profile_sensor_data))
        (out/rid).mkdir(exist_ok=True)

    try:
        until = time.monotonic()+180
        while len(done)<len(specs) and time.monotonic()<until:
            rclpy.spin_once(node,timeout_sec=.02)
            for s in specs:
                rid=s["id"]
                if rid in done:
                    send(rid)
                    continue
                if any((rid,k) not in latest for k in ("odometry","ground_truth","scan","rgb")) or not pubs[rid].get_subscription_count():
                    continue
                od=pose(latest[rid,"odometry"])
                truth=pose(latest[rid,"ground_truth"])
                scan,rgb=latest[rid,"scan"],latest[rid,"rgb"]
                if not all(math.isfinite(v) for v in od+truth):
                    send(rid)
                    continue
                if abs(stamp(scan)-od[0])>.45 or abs(stamp(rgb)-od[0])>.55 or abs(truth[0]-od[0])>.25:
                    send(rid)
                    continue
                initial.setdefault(rid,(od,truth))
                elapsed=od[0]-initial[rid][0][0]
                rows=traces[rid]
                if rows and od[0]-rows[-1]["odom"][0]<.095:
                    continue
                remaining=s["goal"]-(od[1]-initial[rid][0][1])
                clearance=front_clearance(scan)
                # Independent world pose never enters the command decision.
                v=command(remaining,clearance) if elapsed<HORIZON-.75 else 0.
                send(rid,v)
                row=dict(odom=od,world=truth,elapsed_s=elapsed,
                         scan_time_s=stamp(scan),rgb_time_s=stamp(rgb),
                         front_clearance_m=clearance,command_m_s=v,
                         scan_ranges=[float(r) if math.isfinite(r) else None for r in scan.ranges],
                         scan_angle_min=float(scan.angle_min),scan_angle_increment=float(scan.angle_increment))
                rows.append(row)
                frames=images[rid]
                if not frames or stamp(rgb)>frames[-1]["rgb_time_s"]:
                    path=out/rid/f"rgb_{len(frames):04}.png"
                    if not png_from_rgb(rgb,path):
                        raise RuntimeError("invalid RGB message")
                    frames.append(dict(row,path=str(path.relative_to(out)),
                                       sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
                if elapsed>=HORIZON:
                    done.add(rid)
        if len(done)!=len(specs):
            raise RuntimeError("simulation clock or synchronized sensors incomplete")
    finally:
        for _ in range(10):
            for rid in pubs:
                send(rid)
            rclpy.spin_once(node,timeout_sec=.02)
        node.destroy_node()
        rclpy.shutdown()
        (out/"telemetry.json").write_text(json.dumps(traces,allow_nan=False))
        (out/"frames.json").write_text(json.dumps(images,allow_nan=False))

    outcomes=[]
    for s in specs:
        rid=s["id"]
        rows=traces[rid]
        if len(rows)<30 or len(images[rid])<8:
            raise RuntimeError("insufficient measured observations")
        origin,end=initial[rid][1],rows[-1]["world"]
        error=math.hypot(end[1]-origin[1]-s["goal"],end[2]-origin[2])
        outcomes.append(dict(id=rid,batch=batch,goal_m=s["goal"],
                             world_terminal_error_m=error,failed=error>TOLERANCE,
                             label_source="independent Gazebo world pose at fixed horizon",
                             cause_review=None,frames=len(images[rid]),telemetry_rows=len(rows)))
    (out/"outcomes.json").write_text(json.dumps(outcomes,indent=2,allow_nan=False))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","capture"))
    p.add_argument("--batch",type=int,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    (build if a.action=="build" else capture)(a.batch,a.out)
