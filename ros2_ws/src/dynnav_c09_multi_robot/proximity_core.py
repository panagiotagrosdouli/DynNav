"""C09 recorded-pose proximity forecast: no collision or actuation claim."""
import math


def forecast(prev_a, prev_b, cur_a, cur_b, *, step_s=.5, horizon_s=1., threshold_m=1.):
    if (not all(math.isfinite(x) and x>0 for x in (step_s,horizon_s,threshold_m))
            or any(len(p)!=2 or not all(map(math.isfinite,p))
                   for p in (prev_a,prev_b,cur_a,cur_b))):
        raise ValueError("invalid pose or forecast configuration")
    k=horizon_s/step_s
    a=tuple(c+k*(c-p) for p,c in zip(prev_a,cur_a, strict=False))
    b=tuple(c+k*(c-p) for p,c in zip(prev_b,cur_b, strict=False))
    persistence=math.dist(cur_a,cur_b)
    velocity=math.dist(a,b)
    if not all(map(math.isfinite,(persistence,velocity))):
        raise ValueError("nonfinite prediction")
    return dict(persistence_m=persistence,velocity_m=velocity,
                persistence_below_threshold=persistence<threshold_m,
                velocity_below_threshold=velocity<threshold_m,
                threshold_m=threshold_m,horizon_s=horizon_s,
                actuation_commanded=False)


def latest_prior(samples, epoch, max_age=.05):
    """Samples are monotonically increasing (stamp,x,y), in a common frame."""
    for stamp,x,y in reversed(samples):
        if stamp<=epoch:
            if 0<=epoch-stamp<=max_age:
                return x,y
            return None
    return None
