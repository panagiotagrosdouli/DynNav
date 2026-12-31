"""Run contribution-native plans on a live SLAM grid through Nav2 FollowPath.

Simulation only. TurtleBot3 is a shared integration platform, not the dedicated
fleet SDF. No fallback to a baseline path if a contribution planner fails.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import os
import signal
import subprocess
import sys
import time
from collections import deque
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ros2_ws/src/dynnav_bringup/scripts'))
sys.path.insert(0, str(ROOT / 'scripts/research_missions'))
import rclpy
from action_msgs.msg import GoalStatus
from atlas_checkpoint import plan as atlas_plan
from clock_epoch import require_epoch
from clock_epoch import wait_until as wait_with_epoch
from controller_path import adapt as adapt_controller_path
from geometry_msgs.msg import PoseStamped
from nav2_msgs.action import FollowPath
from nav_msgs.msg import Odometry
from nav_msgs.msg import Path as NavPath
from occupancy_export import validate_grid
from probe_live_slam import Probe
from rcl_interfaces.msg import ParameterType
from rcl_interfaces.srv import GetParameters
from rclpy.action import ActionClient
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from rclpy.time import Time


def load(relative, name):
    file = ROOT / relative
    sys.path.insert(0, str(file.parent))
    spec = importlib.util.spec_from_file_location(name, file)
    obj = importlib.util.module_from_spec(spec)
    sys.modules[name] = obj
    spec.loader.exec_module(obj)
    return obj


class Grid:
    def __init__(self, msg, clearance=.25):
        validate_grid(msg)
        info = msg.info
        self.raw = np.asarray(msg.data, dtype=np.int16).reshape(info.height, info.width)
        self.res = float(info.resolution)
        p, q = info.origin.position, info.origin.orientation
        self.origin = np.array([p.x, p.y])
        yaw = math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))
        self.rot = np.array([[math.cos(yaw), -math.sin(yaw)],
                             [math.sin(yaw), math.cos(yaw)]])
        # Unknown and occupied cells are blocked. Account for the cell extent
        # and the swept disk along adjacent cell-center edges conservatively.
        padded = np.pad(self.raw == 0, 1, constant_values=False)
        distances, self.nearest_blocked = distance_transform_edt(padded, return_indices=True)
        self.clear = distances[1:-1,1:-1]*self.res
        self.required_clearance = float(clearance + math.sqrt(2)*self.res)
        self.blocked = (self.clear <= self.required_clearance).astype(np.int32)
        self.hash = hashlib.sha256(self.raw.tobytes()).hexdigest()
        geometry=dict(frame='map',shape=list(self.raw.shape),resolution_m=self.res,
                      origin_xyz=[p.x,p.y,p.z],origin_quaternion=[q.x,q.y,q.z,q.w],yaw_rad=yaw)
        self.geometry=geometry
        self.geometry_hash=hashlib.sha256(json.dumps(geometry,sort_keys=True,allow_nan=False).encode()).hexdigest()

    def cell(self, xy):
        return tuple(int(v) for v in np.floor(self.rot.T @ (np.array(xy)-self.origin)/self.res))

    def point(self, c):
        return tuple(self.origin + self.rot @ ((np.array(c)+.5)*self.res))

    def free(self, c):
        x,y = c
        return 0 <= y < self.blocked.shape[0] and 0 <= x < self.blocked.shape[1] and self.blocked[y,x] == 0

    def describe(self, xy):
        x,y=self.cell(xy)
        inside=0<=y<self.raw.shape[0] and 0<=x<self.raw.shape[1]
        nearest = None
        if inside:
            by,bx = (int(v)-1 for v in self.nearest_blocked[:,y+1,x+1])
            value = int(self.raw[by,bx]) if 0<=by<self.raw.shape[0] and 0<=bx<self.raw.shape[1] else None
            nearest = dict(cell_xy=[bx,by], occupancy=value,
                           kind='map_boundary' if value is None else 'unknown' if value<0 else 'nonfree')
        return dict(map_xy=[float(v) for v in xy],cell_xy=[x,y],inside=inside,
                    nearest_blocked=nearest,
                    occupancy=int(self.raw[y,x]) if inside else None,
                    center_clearance_m=float(self.clear[y,x]) if inside else None,
                    required_center_clearance_m=self.required_clearance,
                    conservative_free=bool(self.free((x,y))))

    def reachable(self, start):
        if not self.free(start):
            raise RuntimeError('start has no conservative observed-free clearance')
        costs = {start: 0}
        queue = deque([start])
        while queue:
            x,y = queue.popleft()
            for c in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                if self.free(c) and c not in costs:
                    costs[c] = costs[x,y]+1
                    queue.append(c)
        return costs


def eligible_goals(rid, grid, start, outbound=True):
    """Return (path costs, goal cells) that satisfy every gate for this mission."""
    costs = grid.reachable(grid.cell(start))
    options = [c for c,n in costs.items() if .42 <= math.dist(start,grid.point(c)) <= .85 and n*grid.res <= 1.3]
    # Keep C03's live evidence route in the bounded local target band used by
    # the verified repeat. The belief planner still selects the native route;
    # this avoids turning the dedicated straight-route check into an
    # unreported long-path controller-stall test.
    if rid == 'C03':
        options = [c for c in options if math.dist(start, grid.point(c)) <= .60]
    # C04 must leave enough conservative clearance for the robot to settle
    # after the outbound action result before the return handoff is planned.
    # Require one additional map cell of clearance for the outbound target;
    # never lower the base clearance gate or accept an unsafe fallback.
    if rid == 'C04' and outbound:
        options = [c for c in options if grid.clear[c[1], c[0]] >= grid.required_clearance + grid.res]
    return costs, options


def plans(rid, grid, start, target=None, base=None, policy='experimental'):
    if policy not in ('experimental', 'baseline') or (policy == 'baseline' and rid != 'C03'):
        raise ValueError('baseline currently supported only for C03')
    s = grid.cell(start)
    costs, options = eligible_goals(rid, grid, start, outbound=target is None)
    if not options and rid == 'C03':
        raise RuntimeError('no eligible C03 target within bounded local distance band')
    handoff_margin = grid.res if rid == 'C04' and target is None else 0.0
    if handoff_margin and not options:
        raise RuntimeError('no eligible C04 goal with conservative handoff clearance margin')
    options.sort(key=lambda c:(-math.dist(start,grid.point(c)),costs[c],c))
    if target is not None:
        goal = grid.cell(target)
        if goal not in costs:
            raise RuntimeError('return target no longer reachable on observed-free map')
    elif options:
        goal = options[0]
    else:
        raise RuntimeError('no eligible observed-free goal')
    ergo = load('contributions/01_learned_astar/code/ergo_optimal.py', 'live_ergo')
    if rid == 'C01':
        r = atlas_plan(ergo, grid.blocked, s, goal)
        route,details = r['path'],r['details']
    elif rid == 'C03':
        model = load('contributions/03_belief_risk_planning/code/belief_space_planner.py','live_belief')
        weight = 0. if policy == 'baseline' else 2.
        r = model.belief_astar(grid.blocked,s,goal,lambda_uncert=weight)
        if not r['found']:
            raise RuntimeError('belief planner failed')
        route = r['path']
        details = {k:r[k] for k in ('cost','expansions','final_uncertainty')}
        details['policy'] = policy
        details['lambda_uncert'] = weight
        details['covariance_scope'] = 'declared additive model; not measured calibration'
    elif rid == 'C04':
        m = load('contributions/04_irreversibility_returnability/code/returnability_map.py','live_return_map')
        p = load('contributions/04_irreversibility_returnability/code/returnability_planner.py','live_return_plan')
        free = grid.blocked == 0
        risk = np.zeros_like(grid.raw,dtype=float)
        home = grid.cell(base if base is not None else start)
        rc = m.compute_return_cost_grid(free,risk,home[::-1],m.ReturnabilityConfig(tau=.85))
        R = m.normalize_returnability(rc)
        if rc[goal[::-1]] >= 1e9:
            raise RuntimeError('goal not returnable')
        r = p.astar_soft_I_R(free,risk,R,s[::-1],goal[::-1],tau_cap=.85)
        if not r.success:
            raise RuntimeError(r.reason)
        route = [c[::-1] for c in r.path]
        details = dict(cost=r.cost,expansions=r.expansions,return_cost=float(rc[goal[::-1]]),
                       risk_scope='zero declared additional irreversibility risk; static observed map')
    elif rid == 'C07':
        nbv = load('contributions/07_next_best_view/code/nbv_scoring.py','live_nbv')
        # Candidate score is unknown-cell proximity, not ray-cast visibility.
        choices = options[::max(1,len(options)//12)][:12]
        candidates=[]
        for i,c in enumerate(choices):
            x,y=c
            r=max(1,round(.6/grid.res))
            unknown=int(np.sum(grid.raw[max(0,y-r):y+r+1,max(0,x-r):x+r+1]==-1))
            candidates.append(nbv.ViewCandidate(str(i),unknown,costs[c]*grid.res,0.,1/(1+costs[c]*grid.res),1.))
        scores=nbv.score_candidates(candidates)
        selected=next(s for s in scores if s.selected_by_safe)
        goal=choices[int(selected.name)]
        r=ergo.search(grid.blocked,s,goal)
        route=r.path
        details=dict(scores=[x.to_dict() for x in scores],selected=selected.name,
                     information_scope='unknown-cell neighborhood count; not measured visibility')
    else:
        raise ValueError(rid)
    if not route or route[0]!=s or route[-1]!=goal or any(not grid.free(c) for c in route) or any(abs(a[0]-b[0])+abs(a[1]-b[1])!=1 for a,b in zip(route,route[1:], strict=False)):
        raise RuntimeError('invalid native grid path')
    points=[tuple(float(v) for v in grid.point(c)) for c in route]
    # C01/C03/C04 retain their native grid-search results. A separately
    # validated geometric controller representation removes grid staircases
    # only inside the one-cell corridor, with the same endpoints.
    if rid in ('C01', 'C03', 'C04') and len(route)>=2:
        native_points=points
        points,anchors=adapt_controller_path(route,grid)
        details.update(controller_path_protocol='conservative_native_corridor_v1',
                       native_cells=[[int(v) for v in c] for c in route],native_points=native_points,
                       controller_anchor_cells=[[int(v) for v in c] for c in anchors],
                       native_length_m=sum(math.dist(a,b) for a,b in zip(native_points,native_points[1:], strict=False)),
                       controller_length_m=sum(math.dist(a,b) for a,b in zip(points,points[1:], strict=False)),
                       controller_scope=('geometric adaptation only; reported belief cost is native grid cost' if rid == 'C03'
                                          else 'geometric adaptation only; reported returnability cost is native grid cost' if rid == 'C04'
                                          else 'geometric adaptation only; reported ERGO cost is native grid cost'))
    if rid == 'C04' and target is None:
        details['handoff_clearance_margin_m'] = handoff_margin
        details['handoff_candidate_count'] = len(options)
    return points,details


class Live(Probe):
    def __init__(self, base_frame="base_link"):
        super().__init__(base_frame=base_frame)
        self.grid = None
        self.odom_xy = None
        self.odom_motion = None
        qos = QoSProfile(depth=1,reliability=ReliabilityPolicy.RELIABLE,
                         durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.plan_pub = self.create_publisher(NavPath,'/dynnav/research_path',qos)
        self.follow = ActionClient(self,FollowPath,'/follow_path')
        self.truth = None

    def evaluate_against(self, topic):
        """Record simulator truth to judge the result; planning and control never see it."""
        self.create_subscription(Odometry, topic, self.on_truth, 10)

    def on_truth(self, msg):
        p, q = msg.pose.pose.position, msg.pose.pose.orientation
        self.truth = (p.x, p.y, math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z)))

    def on_clock(self,msg):
        super().on_clock(msg)
        self.grid=self.accepted_grid
        if self.odom_time is None:
            self.odom_xy=None

    def on_map(self,msg):
        super().on_map(msg)
        self.grid=self.accepted_grid

    def on_odom(self,msg):
        super().on_odom(msg)
        p=msg.pose.pose.position
        self.odom_xy=(p.x,p.y) if self.odom_time is not None else None
        q=msg.pose.pose.orientation
        t=msg.twist.twist
        motion=dict(yaw_rad=math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z)),
                    linear_x_mps=t.linear.x,linear_y_mps=t.linear.y,angular_z_radps=t.angular.z)
        self.odom_motion=motion if self.odom_time is not None and all(math.isfinite(v) for v in motion.values()) else None

    def xy(self):
        if not self.tf.can_transform('map',self.base_frame,Time()):
            return None
        t=self.tf.lookup_transform('map',self.base_frame,Time())
        stamp=t.header.stamp.sec*10**9+t.header.stamp.nanosec
        if self.last_clock is None or not 0<=self.last_clock-stamp<=2*10**9:
            return None
        p=t.transform.translation
        return (p.x,p.y) if math.isfinite(p.x) and math.isfinite(p.y) else None


def localization_error(map_start, truth_start, map_now, truth_now):
    """Distance between mapped and simulated displacement since the mission start.

    The dedicated robots start at the map origin with zero yaw, so both
    displacements are expressed along the same axes.
    """
    if None in (map_start, truth_start, map_now, truth_now):
        return None
    return math.hypot((map_now[0]-map_start[0])-(truth_now[0]-truth_start[0]),
                      (map_now[1]-map_start[1])-(truth_now[1]-truth_start[1]))


def start_truth_bridge(gz_topic, ros_topic, folder):
    config = folder/'evaluation_bridge.json'
    config.write_text(json.dumps([dict(
        ros_topic_name=ros_topic, gz_topic_name=gz_topic,
        ros_type_name='nav_msgs/msg/Odometry', gz_type_name='gz.msgs.Odometry',
        direction='GZ_TO_ROS')], indent=2))
    with (folder/'evaluation_bridge.log').open('w') as log:
        return subprocess.Popen(
            ['ros2','run','ros_gz_bridge','parameter_bridge','--ros-args',
             '-p',f'config_file:={config.resolve()}'],
            stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
            start_new_session=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--id',required=True,choices=('C01','C03','C04','C07'))
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--policy', choices=('experimental','baseline'), default='experimental')
    parser.add_argument('--clearance',type=float,default=.25)
    parser.add_argument('--base-frame',default='base_link',choices=('base_link','base_footprint'))
    parser.add_argument('--platform',default='shared TurtleBot3 simulation')
    parser.add_argument('--evaluation-truth', metavar='GZ_TOPIC',
                        help='simulator odometry topic; the final SLAM pose must agree with it within the goal limit')
    args=parser.parse_args()
    if os.environ.get('ROS_DOMAIN_ID')!='76' or os.environ.get('ROS_AUTOMATIC_DISCOVERY_RANGE')!='LOCALHOST':
        parser.error('isolated simulation domain required')
    if not math.isfinite(args.clearance) or args.clearance < .25:
        parser.error('clearance must be finite and at least 0.25 m')
    if args.policy == 'baseline' and args.id != 'C03':
        parser.error('baseline currently supported only for C03')
    args.out.mkdir(parents=True,exist_ok=True)
    rclpy.init()
    node=Live(args.base_frame)
    report={'id':args.id,'policy':args.policy,'passed':False,'platform':args.platform+' / ROS 2 Jazzy / Gazebo Harmonic / live SLAM Toolbox / Nav2 FollowPath','clearance_m':args.clearance,'base_frame':args.base_frame,'physical_robot_trials':0,'legs':[],'planning_attempts':[]}
    handle=None
    future=None
    result=None
    bridge=None
    if args.evaluation_truth:
        ros_topic=f'/{args.id.lower()}/evaluation/world_pose'
        node.evaluate_against(ros_topic)
        bridge=start_truth_bridge(args.evaluation_truth,ros_topic,args.out)
        report['evaluation_truth']={'gz_topic':args.evaluation_truth,'used_for_navigation':False,
                                    'used_for_acceptance':True}

    def wait(pred,timeout,expected_epoch=None):
        return wait_with_epoch(pred,timeout,
                               spin=lambda: rclpy.spin_once(node,timeout_sec=.1),
                               running=rclpy.ok,monotonic=time.monotonic,
                               epoch=lambda: node.clock_epoch,expected=expected_epoch)

    def ready():
        return (all(node.snapshot()['checks'].values()) and node.grid is not None
                and node.xy() is not None and node.odom_xy is not None and node.follow.server_is_ready())

    try:
        if not wait(ready,180):
            raise RuntimeError('live map, TF or Nav2 lifecycle/action not ready')
        epoch=node.clock_epoch
        report['clock_epoch_start']=epoch
        report['readiness']=node.snapshot()
        # Verify the active controller, not merely the generated YAML. The
        # previous archived run used the default 0.5 m / 10 s progress checker.
        # This is a simulation-only commissioning configuration.
        expected = {
            'progress_checker.required_movement_radius': .10,
            'progress_checker.movement_time_allowance': 20.,
            'general_goal_checker.xy_goal_tolerance': .10,
            'general_goal_checker.yaw_goal_tolerance': .25,
        }
        client = node.create_client(GetParameters, '/controller_server/get_parameters')
        if not client.wait_for_service(timeout_sec=10.):
            raise RuntimeError('controller parameter readback unavailable')
        request = GetParameters.Request()
        request.names = list(expected)
        response = client.call_async(request)
        if not wait(response.done, 10., epoch):
            raise RuntimeError('controller parameter readback timed out')
        values = response.result().values
        if len(values) != len(expected):
            raise RuntimeError('controller parameter readback incomplete')
        actual = {
            name: value.double_value if value.type == ParameterType.PARAMETER_DOUBLE else None
            for name, value in zip(expected, values, strict=False)
        }
        report['controller_parameter_readback'] = actual
        # Capture active plugin and terminal tracking configuration for diagnosis.
        diagnostic_names = [
            'FollowPath.plugin', 'FollowPath.motion_model',
            'FollowPath.vx_max', 'FollowPath.vx_min', 'FollowPath.wz_max',
            'FollowPath.time_steps', 'FollowPath.model_dt',
            'FollowPath.GoalCritic.threshold_to_consider',
            'FollowPath.GoalAngleCritic.threshold_to_consider',
            'FollowPath.PathFollowCritic.threshold_to_consider',
            'FollowPath.PathAlignCritic.threshold_to_consider',
            'FollowPath.PathAngleCritic.threshold_to_consider',
        ]
        diagnostic_request = GetParameters.Request()
        diagnostic_request.names = diagnostic_names
        diagnostic_response = client.call_async(diagnostic_request)
        if wait(diagnostic_response.done, 10, epoch):
            response_value = diagnostic_response.result()
            if response_value is not None:
                report['active_controller_diagnostics'] = {
                    name: (value.string_value if value.type == ParameterType.PARAMETER_STRING
                           else value.integer_value if value.type == ParameterType.PARAMETER_INTEGER
                           else value.double_value if value.type == ParameterType.PARAMETER_DOUBLE
                           and math.isfinite(value.double_value) else None)
                    for name, value in zip(diagnostic_names, response_value.values, strict=False)
                }
        else:
            report['active_controller_diagnostics_timeout'] = True
        report['expected_controller_parameters'] = expected
        if any(actual[name] is None or not math.isclose(actual[name], target, abs_tol=1e-9)
               for name, target in expected.items()):
            raise RuntimeError('active controller configuration differs from short-path protocol')
        # Allow a bounded stationary SLAM observation window before planning.
        # Never relax the conservative clearance gate or command motion here.
        clearance_wait = {'timeout_s': 30.0, 'first': None, 'last': None}
        report['initial_clearance_wait'] = clearance_wait
        def start_clearance_ready():
            if not ready():
                return False
            observed = Grid(node.grid, args.clearance).describe(node.xy())
            if clearance_wait['first'] is None:
                clearance_wait['first'] = observed
            clearance_wait['last'] = observed
            return bool(observed['conservative_free'])
        clearance_wait['passed'] = wait(start_clearance_ready, 30.0, epoch)
        # Keep the existing planning attempt and failure evidence on timeout.
        from occupancy_export import save
        save(node.grid,args.out)
        base=node.xy()
        for leg in range(2 if args.id=='C04' else 1):
            # Preserve independently observed poses across the inter-leg gap.
            if leg:
                transition = dict(outbound_final_map_xy=report['legs'][-1]['final_map_xy'], samples=[])
                report['interleg_transition'] = transition
                def transition_ready():
                    xy = node.xy()
                    motion = node.odom_motion
                    now = node.last_clock
                    age = None if node.odom_time is None else time.monotonic()-node.odom_time
                    checks = dict(
                        ready=bool(ready()),
                        map_pose_valid=xy is not None,
                        fresh_odom=age is not None and 0 <= age < .5,
                        linear_stationary=motion is not None and math.hypot(
                            motion['linear_x_mps'], motion['linear_y_mps']) <= .01,
                        angular_stationary=motion is not None and abs(
                            motion['angular_z_radps']) <= .02)
                    # A transient TF/map-pose gap must not erase a valid
                    # stationary odometry interval. The handoff still requires
                    # a current map pose, while the navigation stack and
                    # odometry predicates remain continuously healthy.
                    navigation_ready = (
                        all(node.snapshot()['checks'].values())
                        and node.grid is not None
                        and node.follow.server_is_ready())
                    stationary = bool(
                        navigation_ready
                        and checks['fresh_odom']
                        and checks['linear_stationary']
                        and checks['angular_stationary'])
                    sample = dict(clock_ns=now, map_xy=xy, odom_xy=node.odom_xy,
                                  odom_motion=motion, odom_age_s=age, checks=checks,
                                  navigation_ready=navigation_ready)
                    transition['last_sample'] = sample
                    wall = time.monotonic()
                    if wall >= transition.get('next_sample_wall',0):
                        transition['samples'].append(sample)
                        transition['next_sample_wall'] = wall + .1
                    if not stationary or now is None:
                        transition.pop('stationary_since_ns',None)
                        return False
                    since = transition.setdefault('stationary_since_ns',now)
                    if now < since:
                        transition['stationary_since_ns'] = now
                        return False
                    # Keep the timer across a transient map-pose gap, but only
                    # release the next leg once a current pose is available.
                    return xy is not None and now-since >= 500_000_000
                readiness = wait(transition_ready,10,epoch)
                transition['stationary_gate_passed'] = readiness
                transition.pop('next_sample_wall',None)
            else:
                readiness = wait(ready,10,epoch)
            if not readiness:
                raise RuntimeError('interleg stationary readiness timeout' if leg else 'live readiness lost before mission leg')
            if not leg:
                # The live SLAM map can briefly have a valid start pose but no
                # eligible observed-free target. Wait for a bounded map update
                # window before failing; never relax the start/goal safety gate.
                goal_wait = {'timeout_s': 30.0, 'attempts': 0, 'last': None}
                def goal_ready():
                    xy = node.xy()
                    raw = node.grid
                    goal_wait['attempts'] += 1
                    if xy is None or raw is None:
                        goal_wait['last'] = {'reason': 'missing_pose_or_map'}
                        return False
                    try:
                        candidate = Grid(raw, args.clearance)
                        count = len(eligible_goals(args.id, candidate, xy)[1])
                        goal_wait['last'] = {
                            'map_sha256': candidate.hash,
                            'start': candidate.describe(xy),
                            'candidate_count': count,
                        }
                        return count > 0
                    except Exception as exc:
                        goal_wait['last'] = {
                            'reason': f'{type(exc).__name__}: {exc}'}
                        return False
                goal_wait['passed'] = wait(goal_ready, 30.0, epoch)
                report['goal_wait'] = goal_wait
            handle=future=result=None
            start=node.xy()
            if leg:
                transition['return_start_map_xy'] = start
                transition['map_gap_m'] = math.dist(transition['outbound_final_map_xy'],start)
            if args.id == 'C04' and leg == 0:
                base = start  # Bind home to the outbound planning pose.
            odom_start=node.odom_xy
            if args.evaluation_truth and leg == 0:
                report['evaluation_truth'].update(received=wait(lambda: node.truth is not None,20,epoch),
                                                  start_map_xy=start,start_truth_xy_yaw=node.truth)
            snapshot=node.grid
            grid=Grid(snapshot,args.clearance)
            folder=args.out/f'leg_{leg}_before'
            folder.mkdir(exist_ok=True)
            save(snapshot,folder)
            attempt=dict(leg=leg,map_sha256=grid.hash,map_geometry_sha256=grid.geometry_hash,
                         geometry=grid.geometry,map_artifacts=folder.name,
                         map_stamp_ns=snapshot.header.stamp.sec*10**9+snapshot.header.stamp.nanosec,
                         clock_ns=node.last_clock,start=grid.describe(start),
                         home=grid.describe(base),target=grid.describe(base) if leg else None,
                         native_path_validated=False)
            report['planning_attempts'].append(attempt)
            try:
                points,details=plans(args.id,grid,start,target=base if leg else None,base=base,policy=args.policy)
            except Exception as exc:
                attempt['planning_failure']=f'{type(exc).__name__}: {exc}'
                raise
            if len(points)<2:
                raise RuntimeError('native path has no motion segment')
            attempt['native_path_validated']=True
            msg=NavPath()
            msg.header.frame_id='map'
            msg.header.stamp.sec,msg.header.stamp.nanosec=divmod(node.last_clock,10**9)
            for i,(x,y) in enumerate(points):
                pose=PoseStamped()
                pose.header=msg.header
                pose.pose.position.x,pose.pose.position.y=x,y
                a,b=(points[i],points[i+1]) if i+1<len(points) else (points[i-1],points[i])
                yaw=math.atan2(b[1]-a[1],b[0]-a[0])
                pose.pose.orientation.z,pose.pose.orientation.w=math.sin(yaw/2),math.cos(yaw/2)
                msg.poses.append(pose)
            require_epoch(epoch,node.clock_epoch)
            node.plan_pub.publish(msg)
            row=dict(leg=leg,start_map_xy=start,goal_map_xy=points[-1],points=points,
                     map_sha256=grid.hash,map_geometry_sha256=grid.geometry_hash,
                     map_resolution_m=grid.res,details=details,passed=False)
            report['legs'].append(row)
            (args.out/'mission.json').write_text(json.dumps(report,indent=2,allow_nan=False))
            goal=FollowPath.Goal()
            goal.path=msg
            goal.controller_id='FollowPath'
            goal.goal_checker_id='general_goal_checker'
            require_epoch(epoch,node.clock_epoch)
            future=node.follow.send_goal_async(goal)
            if not wait(future.done,10,epoch):
                raise RuntimeError('FollowPath response timeout')
            handle=future.result()
            if handle is None or not handle.accepted:
                raise RuntimeError('FollowPath rejected native path')
            result=handle.get_result_async()
            # Record passive, bounded pose evidence while the controller runs.
            # Do not change goal tolerances, progress thresholds or commands.
            trace = []
            row['controller_pose_trace'] = trace
            next_sample = 0.0
            def observe_result():
                nonlocal next_sample
                now = time.monotonic()
                if now >= next_sample and len(trace) < 650:
                    next_sample = now + .2
                    xy = node.xy()
                    if xy is not None:
                        trace.append(dict(wall_elapsed_s=now-trace_start,
                                          map_xy=xy, odom_xy=node.odom_xy,
                                          odom_motion=node.odom_motion if node.odom_xy is not None else None,
                                          **({'truth_xy_yaw':node.truth} if args.evaluation_truth else {}),
                                          goal_error_m=math.dist(xy,points[-1])))
                return result.done()
            trace_start = time.monotonic()
            if not wait(observe_result,120,epoch):
                raise RuntimeError('FollowPath timeout')
            answer=result.result()
            if not wait(lambda: node.xy() is not None and node.odom_xy is not None and node.odom_time is not None and time.monotonic()-node.odom_time<2,5,epoch):
                raise RuntimeError('missing final pose')
            final=node.xy()
            row.update(status=int(answer.status),error_code=int(answer.result.error_code),
                       error_msg=str(getattr(answer.result,'error_msg','')),final_map_xy=final,final_error_m=math.dist(final,points[-1]),
                       odom_displacement_m=math.dist(node.odom_xy,odom_start))
            if args.evaluation_truth:
                origin=report['evaluation_truth']
                row.update(final_truth_xy_yaw=node.truth,
                           final_localization_error_m=localization_error(
                               origin['start_map_xy'],origin['start_truth_xy_yaw'],final,node.truth))
            if node.grid is not None:
                after=Grid(node.grid,args.clearance)
                folder=args.out/f'leg_{leg}_after'
                folder.mkdir(exist_ok=True)
                save(node.grid,folder)
                row['final_map_snapshot']=dict(map_sha256=after.hash,map_geometry_sha256=after.geometry_hash,
                    geometry=after.geometry,map_artifacts=folder.name,final=after.describe(final),
                    home=after.describe(base),goal=after.describe(points[-1]))
            row['passed']=(answer.status==GoalStatus.STATUS_SUCCEEDED and row['error_code']==0 and row['final_error_m']<=.15 and row['odom_displacement_m']>=.30)
            if args.evaluation_truth:
                # A pose that only SLAM believes is not an arrival.
                error=row['final_localization_error_m']
                if error is None or error>.15:
                    row['passed']=False
                    raise RuntimeError(f'SLAM pose disagrees with the simulator: error_m={error}')
            if not row['passed']:
                raise RuntimeError(f"strict independent localization/odometry gate failed: status={row['status']}, code={row['error_code']}, message={row['error_msg']}")
        report['passed']=all(r['passed'] for r in report['legs'])
    except Exception as exc:
        report['failure']=str(exc)
        report['readiness']=node.snapshot()
    finally:
        try:
            if handle is None and future is not None:
                if wait(future.done,5):
                    handle=future.result()
                else:
                    report['goal_response_unresolved']=True
            if handle is not None and handle.accepted and (result is None or not result.done()):
                cancel=handle.cancel_goal_async()
                report['cancel_acknowledged']=bool(wait(cancel.done,5) and cancel.result().goals_canceling)
                if result is None:
                    result=handle.get_result_async()
                if wait(result.done,5):
                    report['cancel_terminal_status']=int(result.result().status)
        except Exception as exc:
            report['cancel_error']=str(exc)
        report['clock_epoch_end']=node.clock_epoch
        (args.out/'mission.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
        print(json.dumps(report,allow_nan=False),flush=True)
        if bridge is not None:
            for sig in (signal.SIGINT, signal.SIGKILL):
                try:
                    os.killpg(bridge.pid, sig)
                    bridge.wait(timeout=5)
                    break
                except (ProcessLookupError, subprocess.TimeoutExpired):
                    continue
        node.destroy_node()
        rclpy.try_shutdown()
    return 0 if report['passed'] else 1


if __name__=='__main__':
    raise SystemExit(main())
