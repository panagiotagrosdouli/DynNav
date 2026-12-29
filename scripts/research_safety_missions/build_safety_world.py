"""Static wall approach scenario, true Gazebo GPU LiDAR, independent pose scoring."""
import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts/research_fleet"))
from fleet_common import bridge_config, registry, world

IDS="C05,C18"
WALLS={"C05":2.25,"C18":1.65}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    robots=registry(IDS)
    root=ET.fromstring(world(robots,True));w=root.find("world")
    for marker in list(w.findall("model")):
        if marker.get("name","").startswith("marker_"):w.remove(marker)
    for i,r in enumerate(robots):
        x,y=6*(i%4),6*(i//4)
        face=WALLS[r["id"]]
        w.append(ET.fromstring(f"""<model name="wall_{r['namespace']}"><static>true</static><pose>{x+face+.10} {y} .5 0 0 0</pose><link name="wall"><collision name="collision"><geometry><box><size>.20 3.8 1.0</size></box></geometry></collision><visual name="wall"><geometry><box><size>.20 3.8 1.0</size></box></geometry><material><ambient>.65 .25 .10 1</ambient><diffuse>.65 .25 .10 1</diffuse></material></visual></link></model>"""))
    ET.indent(root);a.out.mkdir(parents=True,exist_ok=True)
    (a.out/"world.sdf").write_text(ET.tostring(root,encoding="unicode")+"\n")
    (a.out/"bridge.yaml").write_text(json.dumps(bridge_config(robots,True),indent=2)+"\n")

if __name__=="__main__":main()
