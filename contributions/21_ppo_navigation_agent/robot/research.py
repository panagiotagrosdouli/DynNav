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


def feedback_snapshot(state, now, subscriptions, publishers, clearance):
    """Expose the exact existing guard predicates without relaxing acceptance."""
    required = ("odom", "scan", "truth")
    present = {key: key in state for key in required}
    age = {key: float(now-state[key][2]) if present[key] else None for key in required}
    stamps = {key: int(state[key][0]) if present[key] else None for key in required}
    skew = max(x[0] for x in state.values())-min(x[0] for x in state.values()) if state else None
    nearest = state["scan"][1] if present["scan"] else None
    checks = dict(all_streams_present=all(present.values()),
                  fresh_wall_receipt=all(v is not None and math.isfinite(v) and 0 <= v < 2 for v in age.values()),
                  stamp_skew_within_limit=skew is not None and skew <= 350_000_000,
                  exclusive_subscriber=subscriptions == 1,
                  exclusive_publisher=publishers == 1,
                  usable_scan=nearest is not None,
                  conservative_clearance=nearest is not None and nearest > clearance+.20)
    return dict(checks=checks, receipt_age_s=age, stamps_ns=stamps, stamp_skew_ns=skew,
                command_subscriptions=subscriptions, command_publishers=publishers,
                nearest_scan_return_m=nearest, required_clearance_m=clearance+.20,
                max_wall_receipt_age_s=2., max_stamp_skew_ns=350_000_000)


def fresh_after_boundary(state, previous_stamps, receipt_boundary):
    """Require each stream to advance and be received after the zero-command boundary."""
    return all(key in state and state[key][0] > previous_stamps[key]
               and state[key][2] >= receipt_boundary for key in ("odom", "scan", "truth"))


def weights(agent):
    result = {}
    for family, network in (("actor", agent.actor), ("critic", agent.critic)):
        for name in ("l1", "l2", "out"):
            layer = getattr(network, name)
            for key in ("W", "b"):
                result[family+"_"+name+"_"+key] = getattr(layer, key).copy()
    result["actor_log_std"] = agent.actor.log_std.copy()
    return result


def main(robot_id="C21", scheduler_factory=None):
    if robot_id not in ("C21", "C22") or (robot_id == "C22") != (scheduler_factory is not None):
        raise ValueError("invalid pilot identity")
    topic = f"/{robot_id.lower()}/ppo_cmd_vel"
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--clearance", type=float, required=True)
    p.add_argument("--bundle", type=Path, required=True)
    if scheduler_factory is not None:
        p.add_argument("--strategy", choices=("curriculum", "fixed_target"), default="curriculum")
    args = p.parse_args()
    strategy = getattr(args, "strategy", "single")
    scheduler = scheduler_factory(strategy) if scheduler_factory else None
    train_blocks = 3 if scheduler else 1
    block_steps = 8 if scheduler else STEPS
    if (os.environ.get("ROS_DOMAIN_ID") != "76" or
            os.environ.get("ROS_AUTOMATIC_DISCOVERY_RANGE") != "LOCALHOST" or
            os.environ.get("ROS_DISTRO") != "jazzy"):
        p.error("isolated Gazebo only")
    if not math.isfinite(args.clearance) or args.clearance <= 0:
        p.error("invalid clearance")
    manifest = json.loads((args.bundle/"manifest.json").read_text())
    bridge_bytes = (args.bundle/"bridge.yaml").read_bytes()
    world_bytes = (args.bundle/"world.sdf").read_bytes()
    import xml.etree.ElementTree as ET
    world = ET.fromstring(world_bytes)
    sensor = world.find(f"world/model[@name='{robot_id.lower()}']/link/sensor[@name='scan']")
    if sensor is None or float(sensor.findtext("update_rate")) != 10.0:
        p.error("matched 10 Hz simulation LiDAR protocol required")
    bridge = json.loads(bridge_bytes)
    command_bridges = [b for b in bridge if b["direction"] == "ROS_TO_GZ"]
    if (manifest.get("id") != robot_id or manifest.get("world_variant") != "commissioning" or
            manifest.get("ppo_control") is not True or
            manifest.get("simulation_lidar_rate_hz") != 10.0 or
            manifest.get("bounding_radius_m") != args.clearance or
            hashlib.sha256(bridge_bytes).hexdigest() != manifest["bundle_sha256"]["bridge.yaml"] or
            hashlib.sha256(world_bytes).hexdigest() != manifest["bundle_sha256"]["world.sdf"] or
            len(command_bridges) != 1 or command_bridges[0]["ros_topic_name"] != topic or
            command_bridges[0]["gz_topic_name"] != f"/model/{robot_id.lower()}/cmd_vel"):
        p.error("verified exclusive robot command bridge required")

    import torch
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    from geometry_msgs.msg import Twist
    from nav_msgs.msg import Odometry
    from sensor_msgs.msg import LaserScan

    args.out.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(1)
    torch.manual_seed(42)
    cfg = PPOConfig(obs_dim=5, hidden_dim=32, rollout_len=block_steps, batch_size=8)
    agent = PPOAgent(cfg)
    initial = copy.deepcopy(agent.actor)
    before_weights = weights(agent)
    np.savez(args.out/"initial.npz", **before_weights)
    report = dict(id=robot_id, strategy=strategy, passed=False, physical_robot_trials=0, actuation_commanded=False,
                  configuration=asdict(cfg), seed=42, steps=[], blocks=[], scope="Single commissioning-world on-policy pilot; no reset, held-out evaluation, physical trial or Nav2 superiority claim.")
    report["feedback_protocol"] = dict(id="matched_10hz_lidar_v2", lidar_rate_hz=10.,
        max_stamp_skew_ns=350_000_000, max_wall_receipt_age_s=2.,
        transition_duration_ns=DT_NS, world_sha256=hashlib.sha256(world_bytes).hexdigest())
    if scheduler:
        report["scope"] = "Matched-budget single-world goal-distance curriculum pilot; no world resets within an arm or held-out worlds."
    state = {}
    rclpy.init()
    node = rclpy.create_node(f"dedicated_{robot_id.lower()}_ppo")
    pub = node.create_publisher(Twist, topic, 10)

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
        if msg.header.frame_id == "world" and msg.child_frame_id == f"{robot_id.lower()}/truth" and np.isfinite([pos.x,pos.y]).all():
            put("truth", msg, [pos.x,pos.y])

    subs = [node.create_subscription(t, name, cb, qos_profile_sensor_data) for t,name,cb in
            ((Odometry,"/odom",odom),(LaserScan,"/scan",scan),(Odometry,f"/{robot_id.lower()}/ground_truth",truth))]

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
                and pub.get_subscription_count() == 1 and node.count_publishers(topic) == 1)

    context = dict(phase="startup", block=None, step=None)

    def guard():
        snap = feedback_snapshot(state, time.monotonic(), pub.get_subscription_count(),
                                 node.count_publishers(topic), args.clearance)
        failed = [name for name, ok in snap["checks"].items() if not ok]
        if failed:
            report["guard_failure"] = dict(context, **snap, failed_checks=failed)
            raise RuntimeError("feedback guard failed: "+", ".join(failed))
        if "origin" in report and math.dist(state["odom"][1][:2], report["origin"]) > (1.5 if scheduler else 1.0):
            report["guard_failure"] = dict(context, **snap, failed_checks=["odometry_travel_bound"],
                                           displacement_m=math.dist(state["odom"][1][:2], report["origin"]),
                                           travel_bound_m=1.5 if scheduler else 1.0)
            raise RuntimeError("odometry travel bound exceeded")

    def refresh_stopped_feedback():
        # No nonzero command is issued during this bounded resynchronization.
        # The same guard must pass before training resumes.
        previous = {key: state[key][0] for key in ("odom", "scan", "truth")}
        boundary = time.monotonic()
        deadline = boundary + 4.
        publish()
        while rclpy.ok() and time.monotonic() < deadline:
            if fresh_after_boundary(state, previous, boundary) and ready():
                guard()
                report.setdefault("stopped_feedback_refresh", []).append(
                    dict(context, wait_wall_s=time.monotonic()-boundary,
                         previous_stamps_ns=previous,
                         new_stamps_ns={key:state[key][0] for key in previous}))
                return
            publish()
            rclpy.spin_once(node, timeout_sec=.05)
        report["guard_failure"] = dict(context, **feedback_snapshot(
            state, time.monotonic(), pub.get_subscription_count(),
            node.count_publishers(topic), args.clearance),
            failed_checks=["post_optimizer_fresh_feedback"])
        raise RuntimeError("fresh synchronized feedback unavailable after optimizer")

    try:
        until = time.monotonic()+30
        while rclpy.ok() and time.monotonic()<until and not ready():
            rclpy.spin_once(node, timeout_sec=.05)
        guard()
        origin = state["odom"][1][:2]
        report.update(origin=origin, world_start=state["truth"][1])
        all_adv, all_ret = [], []
        losses = {}
        bootstrap = None
        for block in range(train_blocks + int(scheduler is not None)):
            context.update(phase="block_start", block=block, step=None)
            training = block < train_blocks
            if scheduler and training:
                stage = scheduler.current.name
                distance = scheduler.current.goal_dist_range[0]
                angle_offset = 0.
            elif scheduler:
                stage, distance, angle_offset = "evaluation_target", .54, .45
            else:
                stage, distance, angle_offset = "single", .6, 0.
            # Goal relative to the measured pose at block start. No teleport/reset.
            block_origin = state["odom"][1][:2]
            yaw = state["odom"][1][2] + angle_offset
            goal = [block_origin[0]+distance*math.cos(yaw), block_origin[1]+distance*math.sin(yaw)]
            report["goal"] = goal
            agent.buffer.clear()
            first = len(report["steps"])
            for k in range(block_steps):
                context.update(phase="before_command", step=k)
                guard()
                obs = observation(state["odom"][1], goal, state["scan"][1])
                if training:
                    action, lp, value = agent.select_action(obs)
                else:
                    action, lp, value = agent.actor.forward(obs)[0], None, agent.critic.forward(obs)
                cmd = bounded_command(action)
                start = max(x[0] for x in state.values())
                until = time.monotonic()+4
                report["actuation_commanded"] = True
                context["phase"] = "command_transition"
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
                context["phase"] = "after_zero_command"
                guard()
                nxt = observation(state["odom"][1], goal, state["scan"][1])
                rew = reward(obs, nxt, cmd, state["scan"][1], args.clearance)
                if training:
                    agent.buffer.add(obs, action, lp, rew, value, 0.)
                report["steps"].append(dict(step=len(report["steps"]), block=block, training=training,
                    stage=stage, start_stamp_ns=start, end_stamps_ns={key:x[0] for key,x in state.items()},
                    observation=obs.tolist(), next_observation=nxt.tolist(), latent_action=action.tolist(),
                    command=cmd.tolist(), log_prob=lp, value=value, reward=rew,
                    odometry=state["odom"][1], world_xy=state["truth"][1],
                    nearest_scan_return_m=state["scan"][1]))
            publish()
            entry = dict(block=block, training=training, stage=stage, goal_distance_m=distance,
                         goal_angle_offset_rad=angle_offset, goal=goal, start_odom_xy=block_origin,
                         final_goal_distance_m=float(nxt[2]), progress_m=distance-float(nxt[2]),
                         steps=block_steps, return_sum=sum(x["reward"] for x in report["steps"][first:]))
            if training:
                # A fixed-length truncation is NOT a terminal state.
                bootstrap = agent.critic.forward(nxt)
                adv, ret = agent.buffer.compute_gae(bootstrap,cfg.gamma,cfg.gae_lambda)
                previous = weights(agent)
                context["phase"] = "optimizer_update"
                update_started = time.monotonic()
                losses = agent.update(adv,ret)
                entry["optimizer_wall_s"] = time.monotonic()-update_started
                after = weights(agent)
                if not all(np.isfinite(a).all() for a in after.values()):
                    raise RuntimeError("nonfinite updated weights")
                delta = {key:float(np.linalg.norm(after[key]-v)) for key,v in previous.items()}
                if not any(v>0 for k,v in delta.items() if k.startswith("actor_")) or not any(v>0 for k,v in delta.items() if k.startswith("critic_")):
                    raise RuntimeError("missing actor or critic update")
                all_adv.extend(adv.tolist())
                all_ret.extend(ret.tolist())
                entry.update(losses=losses, bootstrap=bootstrap, weight_delta_l2=delta)
                if scheduler:
                    scheduler.record_episode(bool(nxt[2] <= .08))
            report["blocks"].append(entry)
            context["phase"] = "block_completed"
            if training and block + 1 < train_blocks + int(scheduler is not None):
                context["phase"] = "post_optimizer_stopped_refresh"
                refresh_stopped_feedback()
        after = weights(agent)
        delta = {key:float(np.linalg.norm(after[key]-v)) for key,v in before_weights.items()}
        np.savez(args.out/"checkpoint.npz", **after)
        np.savez(args.out/"rollout.npz", advantages=all_adv, returns=all_ret)
        for row in report["steps"]:
            o = np.asarray(row["observation"])
            row["initial_mean_command"] = bounded_command(initial.forward(o)[0]).tolist()
            row["trained_mean_command"] = bounded_command(agent.actor.forward(o)[0]).tolist()
            row["heuristic_command"] = [float(.12*max(0.,math.cos(math.atan2(o[1],o[0])))),
                                         float(np.clip(math.atan2(o[1],o[0]),-.35,.35))]
        report.update(passed=True, losses=losses, weight_delta_l2=delta, bootstrap=bootstrap,
                      total_reward=sum(x["reward"] for x in report["steps"] if x["training"]),
                      training_steps=train_blocks*block_steps, optimizer_updates=train_blocks,
                      evaluation_steps=block_steps if scheduler else 0,
                      scheduler=scheduler.summary() if scheduler else None,
                      world_displacement_m=math.dist(report["world_start"],state["truth"][1]),
                      comparison_scope="Same-world evaluation goal with unseen heading, no reset or paired state." if scheduler else "Shadow commands on training observations only; no Nav2 or held-out rollout comparison.",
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
