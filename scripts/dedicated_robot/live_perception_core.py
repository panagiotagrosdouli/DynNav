"""Pure evaluation adapters for dedicated C15, C17, C18 simulation probes."""
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def native(directory):
    sys.path.insert(0, str(ROOT / "contributions" / directory))


def grayscale(data, height, width, step, encoding):
    channels = {"rgb8": 3, "bgr8": 3, "mono8": 1}.get(encoding)
    if channels is None or min(height, width) < 4 or step < width * channels:
        raise ValueError("unsupported RGB image geometry or encoding")
    raw = np.frombuffer(bytes(data), dtype=np.uint8)
    if raw.size != height * step:
        raise ValueError("invalid image byte count")
    pixels = raw.reshape(height, step)[:, :width * channels].reshape(height, width, channels)
    if channels == 1:
        return pixels[:, :, 0].astype(float) / 255.
    if encoding == "bgr8":
        pixels = pixels[:, :, ::-1]
    return (pixels @ np.array([.299, .587, .114])) / 255.


def event_diagnostic(frames, stamps):
    native("15_neuromorphic_sensing")
    from neuromorphic_sensing import DVSSimulator, DVSSimulatorConfig, SNNObstacleDetector, event_to_time_surface
    if len(frames) < 2 or len(frames) != len(stamps):
        raise ValueError("need a time-ordered image sequence")
    h, w = frames[0].shape
    if min(h, w) < 4 or any(f.shape != (h,w) or not np.isfinite(f).all() for f in frames):
        raise ValueError("inconsistent image frames")
    simulator = DVSSimulator(DVSSimulatorConfig(height=h, width=w, noise_rate=0.))
    detector = SNNObstacleDetector()
    trace = []
    for i, frame in enumerate(frames):
        dt = (stamps[i]-stamps[i-1])/1000. if i else 10000.
        if dt <= 0:
            raise ValueError("non-increasing image timestamp")
        events = simulator.process_frame(frame, dt_us=dt)
        surface = event_to_time_surface(events,h,w)
        detector.reset()
        scores = detector.detect(surface)
        if scores.shape != (4,4) or not np.isfinite(scores).all() or np.any((scores<0)|(scores>1)):
            raise ValueError("invalid SNN output")
        trace.append(dict(stamp_ns=int(stamps[i]), dt_us=dt, generated_events=len(events),
                          on_events=sum(e.polarity==1 for e in events),
                          off_events=sum(e.polarity==-1 for e in events), scores=scores.tolist()))
    return dict(passed=True, frames=len(frames), trace=trace,
                generated_events=sum(r["generated_events"] for r in trace),
                scope="live simulated RGB frames; frame-derived synthetic DVS events, random-weight SNN, no native event sensor or detection accuracy")


def topology_diagnostic(grid, resolution, tile=12):
    from scipy.ndimage import label
    native("17_topological_semantic_maps")
    from topo_semantic_map import TopologicalSemanticMap
    grid = np.asarray(grid)
    if grid.ndim != 2 or not np.isfinite(resolution) or resolution <= 0 or tile < 3:
        raise ValueError("invalid map")
    structure = np.array([[0,1,0],[1,1,1],[0,1,0]], dtype=int)
    h,w = grid.shape
    free = grid == 0
    full_labels, count = label(free, structure=structure)
    if count == 0:
        raise ValueError("no observed free cells")
    graph = TopologicalSemanticMap()
    region = np.full((h,w),-1,dtype=int)
    owner = {}
    for y0 in range(0,h,tile):
        for x0 in range(0,w,tile):
            local,n = label(free[y0:y0+tile,x0:x0+tile],structure=structure)
            for i in range(1,n+1):
                ys,xs = np.nonzero(local==i)
                ys,xs = ys+y0,xs+x0
                y,x = int(ys[0]),int(xs[0])
                nid=graph.add_node(f"geometric_{y}_{x}",((x+.5)*resolution,(y+.5)*resolution),
                                   source="grid_local_geometric_component")
                region[ys,xs]=nid
                owner[nid]=int(full_labels[y,x])
    pairs=set()
    for a,b in ((region[:,:-1],region[:,1:]),(region[:-1,:],region[1:,:])):
        mask=(a>=0)&(b>=0)&(a!=b)
        pairs.update(tuple(sorted((int(u),int(v)))) for u,v in zip(a[mask],b[mask], strict=False))
    for u,v in sorted(pairs):
        graph.add_edge(u,v,transition_type="observed_free_grid_adjacency")
    restored=TopologicalSemanticMap.from_dict(graph.to_dict())
    components={}
    for nid,cid in owner.items():
        components.setdefault(cid,[]).append(nid)
    queries=[]
    # Every region must connect to its independently labeled component root.
    # No graph edge may bridge separate independent free components.
    if any(owner[e.src]!=owner[e.dst] for e in restored.edges):
        raise AssertionError("edge crosses disconnected free components")
    for nodes in components.values():
        for dst in nodes:
            path,cost=restored.plan(nodes[0],dst)
            if not path or path[0]!=nodes[0] or path[-1]!=dst or cost!=len(path)-1:
                raise AssertionError("lost independent grid connectivity")
            queries.append(dict(start=nodes[0],goal=dst,abstract_cost=cost,path=path))
    if not np.array_equal(region>=0,free):
        raise AssertionError("unknown or occupied cell misclassified")
    return dict(passed=True,shape=[h,w],resolution_m=resolution,free_cells=int(free.sum()),
                unknown_cells=int((grid<0).sum()),components=int(count),graph=graph.to_dict(),
                queries=queries,scope="geometric topology from live SLAM, not semantic recognition or footprint-feasible navigation")


def cbf_diagnostic(ranges, angle_min, increment, range_min, range_max, translation, yaw, radius):
    native("18_formal_safety_shields")
    from formal_safety_shields import CBFConfig, CBFSafetyFilter
    ranges=np.asarray(ranges,dtype=float)
    if ranges.shape!=(1080,) or not np.isfinite([angle_min,increment,range_min,range_max,yaw,radius]).all() or increment<=0 or not 0<=range_min<range_max or radius<=0:
        raise ValueError("invalid scan or radius")
    translation=np.asarray(translation,dtype=float)
    if translation.shape!=(2,) or not np.isfinite(translation).all():
        raise ValueError("invalid scan translation")
    angles=angle_min+np.arange(len(ranges))*increment
    valid=np.isfinite(ranges)&(ranges>=range_min)&(ranges<=range_max)
    points=[]
    for sector in np.array_split(np.flatnonzero(valid),16):
        if not len(sector):
            continue
        k=sector[np.argmin(ranges[sector])]
        points.append(translation+ranges[k]*np.array([math.cos(angles[k]+yaw),math.sin(angles[k]+yaw)]))
    if not points:
        raise ValueError("no measured obstacle returns")
    filt=CBFSafetyFilter(CBFConfig(safety_radius=radius))
    pos=np.zeros(2)
    rows=[]
    for command in ([.2,0.],[-.15,0.],[0.,0.]):
        u=np.asarray(command)
        candidate,info=filt.filter_verified(u,pos,points)
        if not np.isfinite(candidate).all():
            raise AssertionError("non-finite CBF output")
        # Independent arithmetic reproduces the declared instantaneous inequalities.
        margins=[]
        for p in points:
            dist=float(np.linalg.norm(p))
            grad=-p/(dist+1e-8)
            margins.append(float(grad@candidate+filt.cfg.alpha*(dist-radius)))
        if info["constraint_feasible"] and min(margins)<-1.1e-8:
            raise AssertionError("claimed feasibility contradicts constraints")
        if not info["constraint_feasible"] and np.any(candidate!=0):
            raise AssertionError("infeasible candidate must not be used")
        rows.append(dict(hypothetical_desired=u.tolist(),candidate=candidate.tolist(),
                         independent_min_margin=min(margins),**info))
    return dict(passed=True, obstacle_points_base_xy=[p.tolist() for p in points],
                safety_radius_m=radius, rows=rows,
                scope="read-only point-velocity CBF on reduced scan points; not full-footprint, unicycle or multi-step safety")
