"""Bounded algorithm-in-the-loop tests on the shared known Gazebo grid."""
import math
from pathlib import Path

import numpy as np


def calibration(load):
    c = load('contributions/02_uncertainty_calibration/code/uncertainty_calibrator.py','mission_scale')
    def read(topic):
        return np.loadtxt(Path(__file__).with_name('C02_'+topic+'.csv'),delimiter=',',skiprows=1)
    # Independent prior run 49292265965, artifact 16753839005.
    wheel,world = read('odometry'),read('ground_truth')
    wheel = wheel[(wheel[:,0]>=world[0,0])&(wheel[:,0]<=world[-1,0])]
    truth = np.interp(wheel[:,0],world[:,0],world[:,3])
    errors = abs(np.unwrap(wheel[:,3])-np.unwrap(truth))
    sigma = .01+.05*abs(wheel[:,3])
    return c.GlobalScaleCalibrator().fit(errors,sigma)


def extra(load,grid,start,step,ergo):
    result = {}
    cal = calibration(load)
    result['C02'] = dict(path=ergo.search(grid,start,(2,6)).path,
        details=dict(method='GlobalScaleCalibrator wheel yaw, IMU feedback speed modulation',
                     scale=cal.scale,calibration_run=49292265965))
    resources = load('contributions/06_energy_connectivity/code/resource_feasibility.py','mission_resources')
    reports,paths = [],{}
    for name,target in [('far',(6,2)),('near',(2,5)),('lateral',(0,2))]:
        route = ergo.search(grid,start,target).path
        paths[name] = route
        links = [1/(1+(step*math.dist(p,(2,5)))**2) for p in route]
        candidate = resources.CandidateRoute(name,step*(len(route)-1),min(links),np.mean(links))
        reports.append(resources.classify_route(candidate,resources.ResourceConfig(4.,2.,.35)))
    selected = resources.choose_best_feasible(reports)
    if selected is None:
        raise ValueError('no resource-feasible route')
    result['C06'] = dict(path=paths[selected.route_name],details=dict(
        method='resource feasibility with modeled relay and energy budget',chosen=selected.route_name,
        margins={r.route_name:[r.energy_margin,r.connectivity_margin] for r in reports}))
    team = load('contributions/09_multi_robot/code/decentralized_nav.py','mission_team')
    agents = [team.RobotAgent(0,start,(2,6)),team.RobotAgent(1,(1,4),(5,4))]
    trace = []
    summary = team.run_decentralized(grid,agents,trace=trace)
    if not summary.all_reached:
        raise RuntimeError('team scheduling failed')
    route = [start]
    for positions in trace:
        if positions[0]!=route[-1]:
            route.append(positions[0])
    result['C09'] = dict(path=route,details=dict(method='decentralized grid scheduling with one virtual peer; spatial path only',
        ticks=trace,blocked_intents=summary.collision_events))
    topo = load('contributions/17_topological_semantic_maps/topo_semantic_map.py','mission_topo')
    graph = topo.TopologicalSemanticMap()
    cells = [(x,y) for y,x in np.argwhere(grid==0).tolist()]
    ids = {}
    for p in cells:
        kind = 'dock' if p==(2,6) else 'aisle'
        ids[p] = graph.add_node(kind,p,np.array([kind=='dock',kind=='aisle'],float))
    for (x,y),i in ids.items():
        for q in [(x+1,y),(x,y+1)]:
            if q in ids:
                graph.add_edge(i,ids[q])
    target,label,score = graph.ground_query(np.array([1.,0.]),top_k=1)[0]
    route,cost = graph.plan(ids[start],target)
    inverse = {i:p for p,i in ids.items()}
    result['C17'] = dict(path=[inverse[i] for i in route],details=dict(
        method='known categorical map, semantic query and graph search',label=label,cost=cost,score=score))
    swarm = load('contributions/26_swarm_consensus/swarm_consensus.py','mission_swarm')
    coord = swarm.SwarmCoordinator(6,1)
    vote = coord.plan(grid,start[::-1],(6,2))
    if vote.n_participants<4:
        raise RuntimeError('insufficient votes')
    result['C26'] = dict(path=[p[::-1] for p in vote.agreed_path],
        details=dict(method='six software voters, one robot executing consensus',rounds=coord.history))
    return result
