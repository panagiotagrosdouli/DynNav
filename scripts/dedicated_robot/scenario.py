"""Load checked per-contribution static Gazebo scene overlays."""
import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET


def append_scenario(world, robot, source):
    raw = source.read_bytes()
    data = json.loads(raw)
    if (data.get("schema_version") != 1 or data.get("id") != robot["id"]
            or data.get("robot") != robot["name"] or data.get("scenario") != robot["scenario"]):
        raise ValueError("scenario/robot identity mismatch")
    name = data["world_name"]
    if not re.fullmatch(robot["namespace"] + r"_[a-z0-9_]+", name):
        raise ValueError("invalid scenario world name")
    fixtures = data["fixtures"]
    if not isinstance(fixtures, list) or not 1 <= len(fixtures) <= 16:
        raise ValueError("invalid fixture count")
    existing = {m.get("name") for m in world.findall("model")}
    boxes = []
    for f in fixtures:
        n = f["name"]
        if n in existing or not re.fullmatch(robot["namespace"] + r"_[a-z0-9_]+", n):
            raise ValueError("duplicate or invalid fixture name")
        existing.add(n)
        x,y = map(float, f["center_xy_m"])
        sx,sy,sz = map(float, f["size_xyz_m"])
        rgba = list(map(float, f["rgba"]))
        if (len(rgba)!=4 or not all(math.isfinite(v) for v in [x,y,sx,sy,sz,*rgba])
                or min(sx,sy,sz)<=0 or not all(0<=v<=1 for v in rgba)
                or abs(x)+sx/2>=2.85 or abs(y)+sy/2>=2.85):
            raise ValueError("invalid fixture dimensions or color")
        # Keep a generous spawn exclusion around the primary robot.
        if math.hypot(max(0.,abs(x)-sx/2),max(0.,abs(y)-sy/2))<.8:
            raise ValueError("fixture intersects spawn exclusion")
        # All overlay fixtures are in the southern half, away from the
        # common marker, partition, C09 passive peer and C10 person proxy.
        if y+sy/2>-.5:
            raise ValueError("fixture intersects reserved northern course")
        box=(x-sx/2,y-sy/2,x+sx/2,y+sy/2)
        if any(box[0]<b[2] and box[2]>b[0] and box[1]<b[3] and box[3]>b[1] for b in boxes):
            raise ValueError("overlapping scene fixtures")
        boxes.append(box)
        model=ET.SubElement(world,"model",name=n)
        ET.SubElement(model,"static").text="true"
        ET.SubElement(model,"pose").text=f"{x} {y} {sz/2} 0 0 0"
        link=ET.SubElement(model,"link",name="fixture")
        for tag in ("collision","visual"):
            item=ET.SubElement(link,tag,name=tag)
            geom=ET.SubElement(ET.SubElement(item,"geometry"),"box")
            ET.SubElement(geom,"size").text=f"{sx} {sy} {sz}"
            if tag=="visual":
                material=ET.SubElement(item,"material")
                for field in ("ambient","diffuse"):
                    ET.SubElement(material,field).text=" ".join(map(str,rgba))
    world.set("name",name)
    return {"world_variant":"research_scene","world_name":name,
            "scenario_sha256":hashlib.sha256(raw).hexdigest(),
            "scenario_fixture_count":len(fixtures),"scenario_scope":data["scope"]}
