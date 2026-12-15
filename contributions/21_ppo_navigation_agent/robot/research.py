"""C21: bounded on-policy PPO pilot on the isolated dedicated Gazebo robot."""
import argparse
import copy
from dataclasses import asdict
import hashlib
import json
import math
import os
from pathlib import Path
import signal
import sys
import time

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from ppo_nav_agent import PPOAgent, PPOConfig

TOPIC = "/c21/ppo_cmd_vel"
STEPS = 16
DT_NS = 400_000_000


def observation(pose, goal, nearest):
    x, y, yaw, speed = pose
    dx, dy = goal[0] - x, goal[1] - y
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([c*dx+s*dy, c*dy-s*dx, math.hypot(dx, dy), speed, min(nearest, 3.)/3.])


def bounded_command(action):
    a = np.asarray(action, dtype=float)
    if a.shape != (2,) or not np.isfinite(a).all():
        raise ValueError("invalid PPO action")
    return np.array([.12*np.tanh(a[0]), .35*np.tanh(a[1])])


def scan_min(ranges, lo, hi):
    a = np.asarray(ranges, dtype=float)
    if a.shape != (1080,) or not math.isfinite(lo) or not math.isfinite(hi) or not 0 <= lo < hi:
        raise ValueError("invalid scan geometry")
    valid = np.isfinite(a) & (a >= lo) & (a <= hi)
    if not valid.any() or np.any(np.isnan(a)) or np.any(np.isneginf(a)) or np.any(np.isfinite(a) & ~valid):
        raise ValueError("unusable scan")
    return float(a[valid].min())


def reward(before, after, command, nearest, clearance):
    return float(10*(before[2]-after[2]) - .01*abs(command[1])
                 - max(0., clearance+.35-nearest))


def weights(agent):
    result = {}
    for family, network in (("actor", agent.actor), ("critic", agent.critic)):
        for name in ("l1", "l2", "out"):
            layer = getattr(network, name)
            for key in ("W", "b"):
                result[family+"_"+name+"_"+key] = getattr(layer, key).copy()
    result["actor_log_std"] = agent.actor.log_std.copy()
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--clearance", type=float, required=True)
    p.add_argument("--bundle", type=Path, required=True)
    args = p.parse_args()
    if (os.environ.get("ROS_DOMAIN_ID") != "76" or
            os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE") != "LOCALHOST" or
            os.environ.get("ROS_DISTRO") != "jazzy"):
        p.error("isolated Gazebo only")
    if not math.isfinite(args.clearance) or args.clearance <= 0:
        p.error("invalid clearance")
    manifest = json.loads((args.bundle/"manifest.json").read_text())
    bridge_bytes = (args.bundle/"bridge.yaml").read_bytes()
    bridge = json.loads(bridge_bytes)
    command_bridges = [b for b in bridge if b["direction"] == "ROS_TO_GZ"]
    if (manifest.get("id") != "C21" or manifest.get("world_variant") != "commissioning" or
            manifest.get("ppo_control") is not True or
            manifest.get("bounding_radius_m") != args.clearance or
            hashlib.sha256(bridge_bytes).hexdigest() != manifest["bundle_sha256"]["bridge.yaml"] or
            len(command_bridges) != 1 or command_bridges[0]["ros_topic_name"] != TOPIC or
            command_bridges[0]["gz_topic_name"] != "/model/c21/cmd_vel"):
        p.error("verified exclusive C21 command bridge required")

    import torch
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    from geometry_msgs.msg import Twist
    from nav_msgs.msg import Odometry
    from sensor_msgs.msg import LaserScan

    args.out.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(1)
    torch.manual_seed(42)
    cfg = PPOConfig(obs_dim=5, hidden_dim=32, rollout_len=STEPS, batch_size=8)
    agent = PPOAgent(cfg)
    initial = copy.deepcopy(agent.actor)
    before_weights = weights(agent)
    np.savez(args.out/"initial.npz", **before_weights)
    report = dict(id="C21", passed=False, physical_robot_trials=0, actuation_commanded=False,
                  configuration=asdict(cfg), seed=42, steps=[], scope="Single commissioning-world on-policy pilot; no reset, held-out evaluation, physical trial or Nav2 superiority claim.")
    state = {}
    rclpy.init()
    node = rclpy.create_node("dedicated_c21_ppo")
    pub = node.create_publisher(Twist, TOPIC, 10)

    def stamp(msg):
        return msg.header.stamp.sec*10**9 + msg.header.stamp.nanosec

    def put(key, msg, value):
        t = stamp(msg)
        if t > 0 and (key not in state or t > state[key][0]):
            state[key] = (t, value, time.monotonic())

    def odom(msg):
        if msg.header.frame_id != "odom" or msg.child_frame_id != "base_footprint":
            return
        pos, q = msg.pose.pose.position, msg.pose.pose.orientation
        speed = msg.twist.twist.linear.x
        raw = [pos.x, pos.y, q.x, q.y, q.z, q.w, speed]
        if not np.isfinite(raw).all() or abs(sum(x*x for x in raw[2:6])-1.) > .001:
            return
        yaw = math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))
        put("odom", msg, [pos.x, pos.y, yaw, speed])

    def scan(msg):
        if msg.header.frame_id != "scan_link":
            return
        try:
            nearest = scan_min(msg.ranges, msg.range_min, msg.range_max)
        except ValueError:
            put("scan", msg, None)
        else:
            put("scan", msg, nearest)

    def truth(msg):
        pos = msg.pose.pose.position
        if msg.header.frame_id == "world" and msg.child_frame_id == "c21/truth" and np.isfinite([pos.x,pos.y]).all():
            put("truth", msg, [pos.x,pos.y])

    subs = [node.create_subscription(t, name, cb, qos_profile_sensor_data) for t,name,cb in
            ((Odometry,"/odom",odom),(LaserScan,"/scan",scan),(Odometry,"/c21/ground_truth",truth))]

    def publish(command=(0.,0.)):
        msg = Twist()
        msg.linear.x, msg.angular.z = map(float, command)
        pub.publish(msg)

    def interrupt(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupt)

    def ready():
        now = time.monotonic()
        return (all(k in state and now-state[k][2] < 2 for k in ("odom","scan","truth"))
                and max(x[0] for x in state.values())-min(x[0] for x in state.values()) <= 350_000_000
                and pub.get_subscription_count() == 1 and node.count_publishers(TOPIC) == 1)

    def guard():
        if not ready() or state["scan"][1] is None or state["scan"][1] <= args.clearance+.20:
            raise RuntimeError("feedback, exclusive command route or conservative clearance gate failed")
        if "origin" in report and math.dist(state["odom"][1][:2], report["origin"]) > 1.0:
            raise RuntimeError("odometry travel bound exceeded")

    try:
        until = time.monotonic()+30
        while rclpy.ok() and time.monotonic()<until and not ready():
            rclpy.spin_once(node, timeout_sec=.05)
        guard()
        origin = state["odom"][1][:2]
        yaw = state["odom"][1][2]
        goal = [origin[0]+.6*math.cos(yaw), origin[1]+.6*math.sin(yaw)]
        report.update(origin=origin, goal=goal, world_start=state["truth"][1])
        for k in range(STEPS):
            guard()
            obs = observation(state["odom"][1], goal, state["scan"][1])
            action, lp, value = agent.select_action(obs)
            cmd = bounded_command(action)
            start = max(x[0] for x in state.values())
            until = time.monotonic()+4
            report["actuation_commanded"] = True
            try:
                while rclpy.ok() and time.monotonic()<until:
                    guard()
                    if min(x[0] for x in state.values()) >= start+DT_NS:
                        break
                    publish(cmd)
                    rclpy.spin_once(node, timeout_sec=.05)
                else:
                    raise RuntimeError("bounded transition feedback timeout")
            finally:
                publish()
            guard()
            nxt = observation(state["odom"][1], goal, state["scan"][1])
            rew = reward(obs, nxt, cmd, state["scan"][1], args.clearance)
            agent.buffer.add(obs, action, lp, rew, value, 0.)
            report["steps"].append(dict(step=k, start_stamp_ns=start,
                end_stamps_ns={key:x[0] for key,x in state.items()}, observation=obs.tolist(),
                next_observation=nxt.tolist(), latent_action=action.tolist(), command=cmd.tolist(),
                log_prob=lp, value=value, reward=rew, odometry=state["odom"][1],
                world_xy=state["truth"][1], nearest_scan_return_m=state["scan"][1]))
        publish()
        # A fixed-length truncation is NOT a terminal state.
        bootstrap = agent.critic.forward(nxt)
        adv, ret = agent.buffer.compute_gae(bootstrap,cfg.gamma,cfg.gae_lambda)
        losses = agent.update(adv,ret)
        after = weights(agent)
        if not all(np.isfinite(a).all() for a in after.values()):
            raise RuntimeError("nonfinite updated weights")
        delta = {key:float(np.linalg.norm(after[key]-v)) for key,v in before_weights.items()}
        if not any(v>0 for k,v in delta.items() if k.startswith("actor_")) or not any(v>0 for k,v in delta.items() if k.startswith("critic_")):
            raise RuntimeError("missing actor or critic update")
        np.savez(args.out/"checkpoint.npz", **after)
        np.savez(args.out/"rollout.npz", advantages=adv, returns=ret)
        # Compare on the SAME captured observations, not separate navigation trials.
        for row in report["steps"]:
            o = np.asarray(row["observation"])
            row["initial_mean_command"] = bounded_command(initial.forward(o)[0]).tolist()
            row["trained_mean_command"] = bounded_command(agent.actor.forward(o)[0]).tolist()
            row["heuristic_command"] = [float(.12*max(0.,math.cos(math.atan2(o[1],o[0])))),
                                         float(np.clip(math.atan2(o[1],o[0]),-.35,.35))]
        report.update(passed=True, losses=losses, weight_delta_l2=delta, bootstrap=bootstrap,
                      total_reward=sum(x["reward"] for x in report["steps"]),
                      world_displacement_m=math.dist(report["world_start"],state["truth"][1]),
                      comparison_scope="Shadow commands on training observations only; no Nav2 or held-out rollout comparison.",
                      checkpoint_sha256=hashlib.sha256((args.out/"checkpoint.npz").read_bytes()).hexdigest())
        json.dumps(report, allow_nan=False)
    except (Exception, KeyboardInterrupt) as exc:
        report.update(passed=False, failure=f"{type(exc).__name__}: {exc}")
    finally:
        try:
            for _ in range(5):
                publish()
                if rclpy.ok():
                    rclpy.spin_once(node, timeout_sec=.05)
        finally:
            (args.out/"research.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
            node.destroy_node()
            rclpy.try_shutdown()
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
