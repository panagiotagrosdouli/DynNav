"""Add an independent overhead Gazebo camera per robot and bridge its real pixels."""
import argparse
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/research_fleet"))
from fleet_common import bridge_config, registry, world


def build(ids, out):
    robots = registry(ids)
    root = ET.fromstring(world(robots, True))
    w = root.find("world")
    bridge = bridge_config(robots, True)
    for i, robot in enumerate(robots):
        x, y = 6 * (i % 4), 6 * (i // 4)
        ns = robot["namespace"]
        topic = f"/model/{ns}/scene_camera"
        # Overhead evaluation camera; never feeds the navigation policy.
        w.append(ET.fromstring(f"""<model name="observer_{ns}"><static>true</static>
          <pose>{x+.3} {y} 2.0 0 1.57079632679 0</pose><link name="camera_link">
          <sensor name="scene_camera" type="camera"><topic>{topic}</topic>
          <always_on>true</always_on><update_rate>5</update_rate>
          <camera><horizontal_fov>1.3</horizontal_fov><image><width>320</width><height>240</height><format>R8G8B8</format></image><clip><near>.05</near><far>8</far></clip></camera>
          </sensor></link></model>"""))
        bridge.append(dict(ros_topic_name=topic,gz_topic_name=topic,ros_type_name="sensor_msgs/msg/Image",gz_type_name="gz.msgs.Image",direction="GZ_TO_ROS"))
    ET.indent(root)
    out.mkdir(parents=True,exist_ok=True)
    (out/"world.sdf").write_text(ET.tostring(root,encoding="unicode")+"\n")
    (out/"bridge.yaml").write_text(json.dumps(bridge,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ids",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    build(a.ids,a.out)
