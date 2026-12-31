"""Generate isolated dedicated-model ROS/Gazebo bundles from the existing SDFs."""
import argparse
import copy
import hashlib
import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts/research_fleet"))
from fleet_common import registry, world  # noqa: E402
from scenario import append_scenario
from stack_config import read_stack


def pose(e):
    v=[float(x) for x in e.findtext("pose","0 0 0 0 0 0").split()]
    if len(v)!=6 or not all(math.isfinite(x) for x in v):
        raise ValueError("unsupported SDF pose")
    return v


def origin(e,p):
    ET.SubElement(e,"origin",xyz=" ".join(map(str,p[:3])),rpy=" ".join(map(str,p[3:])))


def joint(root,name,parent,child,p,axis=None):
    j=ET.SubElement(root,"joint",name=name,type="continuous" if axis else "fixed")
    ET.SubElement(j,"parent",link=parent)
    ET.SubElement(j,"child",link=child)
    origin(j,p)
    if axis:
        ET.SubElement(j,"axis",xyz=axis)


def make_urdf(model):
    root=ET.Element("robot",name=model.get("name"))
    ET.SubElement(root,"link",name="base_footprint")
    links={l.get("name"):l for l in model.findall("link")}
    positions={n:pose(l) for n,l in links.items()}
    for n,l in links.items():
        u=ET.SubElement(root,"link",name=n)
        for tag in ("visual","collision"):
            for item in l.findall(tag):
                v=ET.SubElement(u,tag,name=item.get("name"))
                origin(v,pose(item))
                geom=ET.SubElement(v,"geometry")
                s=item.find("geometry")[0]
                attrs={"box":["size"],"cylinder":["radius","length"],"sphere":["radius"]}[s.tag]
                ET.SubElement(geom,s.tag,**{a:s.findtext(a) for a in attrs})
                if tag=="visual":
                    mat=ET.SubElement(v,"material",name=n+"_"+item.get("name"))
                    ET.SubElement(mat,"color",rgba=item.findtext("material/diffuse","0.5 0.5 0.5 1"))
        for sensor in l.findall("sensor"):
            name=sensor.get("name")+"_link"
            ET.SubElement(root,"link",name=name)
            joint(root,name+"_fixed",n,name,pose(sensor))
            if sensor.get("type") in ("camera","depth_camera"):
                optical=sensor.get("name")+"_optical_frame"
                ET.SubElement(root,"link",name=optical)
                joint(root,optical+"_fixed",name,optical,[0,0,0,-math.pi/2,0,-math.pi/2])
    joint(root,"footprint_fixed","base_footprint","base_link",positions["base_link"])
    for j in model.findall("joint"):
        p,c=j.findtext("parent"),j.findtext("child")
        if any(abs(v)>1e-9 for v in positions[p][3:]+positions[c][3:]):
            raise ValueError("unsupported rotated link pose")
        joint(root,j.get("name"),p,c,[a-b for a,b in zip(positions[c],positions[p], strict=False)],
              j.findtext("axis/xyz") if j.get("type")=="revolute" else None)
    ET.indent(root)
    return ET.tostring(root,encoding="unicode")


def generate(r, research_scene=False,ppo_control=False):
    if ppo_control and (r["id"] not in {"C21","C22"} or research_scene):
        raise ValueError("PPO control is restricted to C21/C22 commissioning missions")
    source=ROOT/r["directory"]/"robot/model.sdf"
    cfg,stack_hash=read_stack(r,source.with_name("stack.json"))
    root=ET.fromstring(world([r],True))
    w=root.find("world")
    model=w.find("model[@name='"+r["namespace"]+"']")
    base=model.find("link[@name='base_link']")
    original=base.find("sensor[@name='scan']") is not None
    prefix="/model/"+r["namespace"]+"/"
    if not original:
        base.append(ET.fromstring(f"""<sensor name="scan" type="gpu_lidar">
          <pose>0.09 0 0.13 0 0 0</pose><topic>{prefix}scan</topic>
          <always_on>true</always_on><update_rate>5</update_rate>
          <lidar><scan><horizontal><samples>180</samples><resolution>1</resolution>
          <min_angle>-3.14159265</min_angle><max_angle>3.14159265</max_angle>
          </horizontal></scan><range><min>0.08</min><max>8</max><resolution>0.01</resolution></range></lidar>
        </sensor>"""))
    # The original 180-beam sensor yielded a sparsely observed SLAM grid.
    # This is an explicit simulation sensor variant, not fabricated hardware data.
    scan=base.find("sensor[@name='scan']")
    horizontal=scan.find("lidar/scan/horizontal")
    source_scan_samples=int(horizontal.findtext("samples")) if original else None
    horizontal.find("samples").text="1080"
    # The 5 Hz pilot loses its 350 ms skew margin after one dropped scan.
    # Matched new C21/C22 simulation protocol: 10 Hz, same clearance and timing gates.
    source_scan_rate=float(scan.findtext("update_rate"))
    if ppo_control:
        scan.find("update_rate").text="10"
    simulation_scan_rate=float(scan.findtext("update_rate"))
    model.append(ET.fromstring(f"""<plugin filename="gz-sim-joint-state-publisher-system"
      name="gz::sim::systems::JointStatePublisher"><topic>{prefix}joint_state</topic>
      <joint_name>left_joint</joint_name><joint_name>right_joint</joint_name></plugin>"""))
    drive=model.find("plugin[@name='gz::sim::systems::DiffDrive']")
    drive.find("frame_id").text="odom"
    drive.find("child_frame_id").text="base_footprint"
    for name,x,y,sx,sy in (("north",0,3,6,.1),("south",0,-3,6,.1),
                          ("east",3,0,.1,6),("west",-3,0,.1,6),
                          ("partition",1.3,1.1,.12,1.6)):
        w.append(ET.fromstring(f"""<model name="{name}"><static>true</static><pose>{x} {y} .5 0 0 0</pose>
          <link name="wall"><collision name="collision"><geometry><box><size>{sx} {sy} 1</size></box></geometry></collision>
          <visual name="visual"><geometry><box><size>{sx} {sy} 1</size></box></geometry></visual></link></model>"""))
    if r["id"]=="C09":
        # Separate physical simulation instance. The peer has no ROS command
        # bridge and its world pose is exposed only by the evaluation probe.
        peer=copy.deepcopy(model)
        peer.set("name","c09_peer")
        peer.find("pose").text="-1.5 1.5 0.015 0 0 0"
        for link in peer.findall("link"):
            for sensor in link.findall("sensor"):
                link.remove(sensor)
        for e in peer.iter():
            if e.text:
                e.text=e.text.replace("/model/c09/","/model/c09_peer/").replace("c09/","c09_peer/")
        peer_drive=peer.find("plugin[@name='gz::sim::systems::DiffDrive']")
        peer_drive.find("frame_id").text="c09_peer/odom"
        peer_drive.find("child_frame_id").text="c09_peer/base_footprint"
        w.append(peer)
    if r["id"]=="C26" and not research_scene:
        # Distinct passive model instances. Evaluation-only bridge is started
        # by the C26 probe, not the Nav2 stack. No peer command topics bridged.
        for i,(x,y) in enumerate(((-1.5,1.5),(-1.5,-1.5),(1.5,-1.5)),1):
            name=f"c26_peer{i}"
            peer=copy.deepcopy(model)
            peer.set("name",name)
            peer.find("pose").text=f"{x} {y} 0.015 0 0 0"
            for link in peer.findall("link"):
                for sensor in link.findall("sensor"):
                    link.remove(sensor)
            for e in peer.iter():
                if e.text:
                    e.text=e.text.replace("/model/c26/","/model/"+name+"/").replace("c26/",name+"/")
            peer_drive=peer.find("plugin[@name='gz::sim::systems::DiffDrive']")
            peer_drive.find("frame_id").text=name+"/odom"
            peer_drive.find("child_frame_id").text=name+"/base_footprint"
            w.append(peer)
    if r["id"]=="C10":
        # Person-sized static proxy; its identity is a scenario label, not a
        # perception result. Front LiDAR observes the actual cylinder surface.
        w.append(ET.fromstring("""<model name="declared_person_proxy"><static>true</static>
          <pose>1.15 0 .85 0 0 0</pose><link name="body">
          <collision name="collision"><geometry><cylinder><radius>.22</radius><length>1.7</length></cylinder></geometry></collision>
          <visual name="visual"><geometry><cylinder><radius>.22</radius><length>1.7</length></cylinder></geometry>
          <material><ambient>.65 .35 .25 1</ambient><diffuse>.65 .35 .25 1</diffuse></material></visual>
          </link></model>"""))
    bridge=[]
    def add(ros,gz,rt,gt,direction="GZ_TO_ROS"):
        bridge.append(dict(ros_topic_name=ros,gz_topic_name=gz,ros_type_name=rt,gz_type_name=gt,direction=direction))
    add("/clock","/clock","rosgraph_msgs/msg/Clock","gz.msgs.Clock")
    add(f"/{r['id'].lower()}/ppo_cmd_vel" if ppo_control else "/cmd_vel",prefix+"cmd_vel","geometry_msgs/msg/Twist","gz.msgs.Twist","ROS_TO_GZ")
    if ppo_control:
        add(f"/{r['id'].lower()}/ground_truth",prefix+"ground_truth","nav_msgs/msg/Odometry","gz.msgs.Odometry")
    add("/sim/odom",prefix+"odometry","nav_msgs/msg/Odometry","gz.msgs.Odometry")
    add("/sim/scan",prefix+"scan","sensor_msgs/msg/LaserScan","gz.msgs.LaserScan")
    add("/sim/imu",prefix+"imu","sensor_msgs/msg/Imu","gz.msgs.IMU")
    add("/joint_states",prefix+"joint_state","sensor_msgs/msg/JointState","gz.msgs.Model")
    for n in ("rgb","depth"):
        if base.find("sensor[@name='"+n+"']") is not None:
            add("/sim/"+n,prefix+n,"sensor_msgs/msg/Image","gz.msgs.Image")
    half_track=float(drive.findtext("wheel_separation"))/2
    radius=math.hypot(r["length_m"]/2+.04,max(r["width_m"]/2,half_track+.0225))
    manifest=dict(id=r["id"],name=r["name"],source=str(source.relative_to(ROOT)),
                  source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                  sensors=r["sensors"],added_simulation_lidar=not original,
                  original_lidar_samples=source_scan_samples, simulation_lidar_samples=1080,
                  original_lidar_rate_hz=source_scan_rate if original else None,
                  simulation_lidar_rate_hz=simulation_scan_rate,
                  bounding_radius_m=radius,planner="c01_ergo" if r["id"]=="C01" else "baseline",
                  contribution_algorithm_selected=r["id"]=="C01",
                  scope="dedicated simulation base-stack candidate; no physical trials",physical_robot_trials=0)
    manifest.update(world_variant="commissioning",world_name=w.get("name"),stack_sha256=stack_hash,
                    mission_mode=cfg["mission"]["mode"],ppo_control=bool(ppo_control))
    if research_scene:
        scene=source.with_name("scenario.json")
        manifest.update(append_scenario(w,r,scene))
    ET.indent(root)
    return ET.tostring(root,encoding="unicode"),make_urdf(model),bridge,manifest


def parameters(r,m,nav2,slam):
    cfg,_=read_stack(r,ROOT/r["directory"]/"robot/stack.json")
    n=cfg["nav2"]
    p=copy.deepcopy(nav2)
    for name in ("global_costmap","local_costmap"):
        v=p[name][name]["ros__parameters"]
        v["robot_base_frame"]=n["base_frame"]
        v.pop("footprint",None)
        v["robot_radius"]=m["bounding_radius_m"]
        v["track_unknown_space"]=n["track_unknown_space"] and name=="global_costmap"
    p["bt_navigator"]["ros__parameters"]["robot_base_frame"]=n["base_frame"]
    for name in ("behavior_server","collision_monitor","docking_server"):
        if name in p:
            v=p[name]["ros__parameters"]
            for key in ("robot_base_frame","base_frame_id","base_frame"):
                if key in v:
                    v[key]=n["base_frame"]
    if n["planner"]=="c01_ergo":
        v=p["planner_server"]["ros__parameters"]
        v["planner_plugins"]=["GridBased"]
        v["GridBased"]={"plugin":"dynnav_nav2_cpp::C01ErgoPlanner","learned":True}
    controller=p["controller_server"]["ros__parameters"]
    checker=controller["general_goal_checker"]
    checker.update(xy_goal_tolerance=n["goal_xy_tolerance_m"],yaw_goal_tolerance=n["goal_yaw_tolerance_rad"])
    for name in controller.get("progress_checker_plugins",["progress_checker"]):
        cfg=controller[name]
        if cfg.get("plugin","").endswith("SimpleProgressChecker"):
            cfg.update(required_movement_radius=n["progress_radius_m"],movement_time_allowance=float(n["progress_timeout_s"]))
    v=p["velocity_smoother"]["ros__parameters"]
    v["max_velocity"]=[float(x) for x in n["max_velocity"]]
    v["min_velocity"]=[float(x) for x in n["min_velocity"]]
    # MPPI must predict velocities the downstream smoother can actually deliver.
    # Preserve the frozen goal/progress gates and all obstacle critics.
    for plugin_id in controller.get("controller_plugins", []):
        plugin = controller[plugin_id]
        if plugin.get("plugin") != "nav2_mppi_controller::MPPIController":
            continue
        if plugin.get("motion_model") != "DiffDrive":
            raise ValueError("dedicated differential-drive model requires MPPI DiffDrive")
        lo, hi = v["min_velocity"], v["max_velocity"]
        if lo[1] != 0. or hi[1] != 0. or lo[2] != -hi[2]:
            raise ValueError("unexpected dedicated differential-drive velocity contract")
        plugin.update(vx_min=lo[0], vx_max=hi[0], vy_max=0., wz_max=hi[2])
        # The defaults drop the path critics and align to the goal yaw 0.5 m to
        # 1.4 m before the goal. Over these sub-metre missions the robot then
        # leaves the path and stalls beside the goal, just outside its tolerance.
        for critic in ("PathAlignCritic", "PathFollowCritic", "PathAngleCritic", "GoalAngleCritic"):
            if critic in plugin:
                plugin[critic]["threshold_to_consider"]=.15
        # Do not increase acceleration capability above the supplied smoother.
        if "max_accel" in v and "max_decel" in v:
            plugin["ax_max"] = min(float(plugin["ax_max"]), float(v["max_accel"][0]))
            plugin["ax_min"] = max(float(plugin["ax_min"]), float(v["max_decel"][0]))
            plugin["az_max"] = min(float(plugin["az_max"]), float(v["max_accel"][2]), -float(v["max_decel"][2]))
    s=copy.deepcopy(slam)
    stack,_=read_stack(r,ROOT/r["directory"]/"robot/stack.json")
    slam_values=dict(stack["slam"])
    for key in ("min_laser_range","max_laser_range"):
        slam_values[key]=float(slam_values[key])
    # By default SLAM Toolbox takes a new scan only after 0.45 m of travel, so an
    # odometry error in a turn on the spot is never corrected. Take a scan after
    # 0.5 rad of rotation as well. (Until 2026-12-31 the wheels touched the floor
    # on their inner edge and odometry under-reported turns by about 12%;
    # odometry_check.py now guards against that.)
    slam_values["check_min_dist_and_heading_precisely"]=True
    s["slam_toolbox"]["ros__parameters"].update(slam_values)
    p.update(s)
    return p


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id",required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--scenario",action="store_true",help="use the individual static research scene")
    parser.add_argument("--ppo-control",action="store_true",help="exclusive C21/C22 commissioning command bridge")
    parser.add_argument("--nav2-params",type=Path,required=True)
    parser.add_argument("--slam-params",type=Path,required=True)
    args=parser.parse_args(argv)
    import yaml
    robots=registry(args.id)
    if len(robots)!=1:
        parser.error("one robot per isolated graph")
    r=robots[0]
    sdf,description,bridge,m=generate(r,research_scene=args.scenario,ppo_control=args.ppo_control)
    p=parameters(r,m,yaml.safe_load(args.nav2_params.read_text()),yaml.safe_load(args.slam_params.read_text()))
    args.out.mkdir(parents=True,exist_ok=False)
    files=dict([("world.sdf",sdf),("robot.urdf",description),("bridge.yaml",json.dumps(bridge,indent=2)),
                ("nav2.yaml",yaml.safe_dump(p,sort_keys=False))])
    for name,data in files.items():
        (args.out/name).write_text(data+"\n")
    m["bundle_sha256"]={name:hashlib.sha256((args.out/name).read_bytes()).hexdigest() for name in files}
    (args.out/"manifest.json").write_text(json.dumps(m,indent=2)+"\n")


if __name__=="__main__":
    main()
