"""C24: actual small volumetric field training on one live RGB-D view."""
import hashlib
import importlib.util
import math
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
COLLECTOR = HERE.parents[1] / "23_gaussian_splatting_mapper/robot/research.py"
spec = importlib.util.spec_from_file_location("c23_rgbd_collector", COLLECTOR)
collector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collector)

SEEDS = (2026, 2027)
STEPS = 240


def split_rays(rgb, depth, cal):
    points, colors, _ = collector.colored_points(rgb, depth, cal)
    c = cal["rgb"]
    origin = np.asarray(c["position"], dtype=float)
    rel = points - origin
    z = rel[:, 0]
    uv = np.column_stack((np.rint(c["cx"] - c["fx"]*rel[:,1]/z),
                          np.rint(c["cy"] - c["fy"]*rel[:,2]/z))).astype(int)
    # Choose the closest point per RGB pixel, including exact visibility ties.
    ids = uv[:, 1]*c["width"] + uv[:, 0]
    order = np.lexsort((z, ids))
    _, first = np.unique(ids[order], return_index=True)
    keep = order[first]
    points, colors, uv, z, rel = (a[keep] for a in (points, colors, uv, z, rel))
    valid = np.isfinite(z) & (z > .15) & (z < 5.)
    points, colors, uv, z, rel = (a[valid] for a in (points, colors, uv, z, rel))
    train = np.flatnonzero(uv.sum(axis=1)%2 == 0)
    test = np.flatnonzero(uv.sum(axis=1)%2 == 1)
    if min(len(train), len(test)) < 64:
        raise ValueError("insufficient unique overlapping RGB rays")
    train = train[np.linspace(0,len(train)-1,min(2048,len(train)),dtype=int)]
    test = test[np.linspace(0,len(test)-1,min(1024,len(test)),dtype=int)]
    return dict(origin=origin, points=points, directions=rel/z[:,None], depth=z,
                rgb=colors, uv=uv, train=train, test=test)


def correlation(a, b):
    if len(a) < 3 or np.std(a) <= 1e-12 or np.std(b) <= 1e-12:
        return None
    return float(np.corrcoef(a,b)[0,1])


def evaluate(rgb, depth, cal, out, steps=STEPS):
    import torch
    import torch.nn.functional as F
    sys.path.insert(0,str(ROOT/"scripts/authentic_late"))
    from rgbd_mapping import Field

    if steps < 1:
        raise ValueError("positive training budget required")
    torch.set_num_threads(2)
    rays = split_rays(rgb, depth, cal)
    train, test = rays["train"], rays["test"]
    tensor = lambda a: torch.as_tensor(a, dtype=torch.float32)
    center = tensor(rays["points"][train].mean(axis=0))
    origin = tensor(rays["origin"])
    dirs, target_z, target_rgb = (tensor(rays[k]) for k in ("directions","depth","rgb"))
    bins = torch.linspace(.1,5.,48)

    def render(model, d):
        p = (origin[None,None,:]+d[:,None,:]*bins[None,:,None]-center)/2.
        rgb_sample, sigma = model(p)
        ds = (bins[1]-bins[0])*torch.linalg.vector_norm(d,dim=-1)
        alpha = 1-torch.exp(-sigma*ds[:,None])
        trans = torch.cumprod(torch.cat([torch.ones_like(alpha[:,:1]),1-alpha+1e-8],1),1)[:,:-1]
        weights = alpha*trans
        return (weights[:,:,None]*rgb_sample).sum(1), (weights*bins).sum(1)+(1-weights.sum(1))*bins[-1]

    arrays = {k:v for k,v in rays.items()}
    reports = []
    baseline_rgb = rays["rgb"][train].mean(axis=0)
    baseline_depth = float(rays["depth"][train].mean())
    truth_rgb, truth_depth = rays["rgb"][test], rays["depth"][test]
    for seed in SEEDS:
        torch.manual_seed(seed)
        rng = np.random.default_rng(seed)
        model = Field()
        initial = [p.detach().clone() for p in model.parameters()]
        opt = torch.optim.Adam(model.parameters(),lr=.002)
        history = []
        model.train()
        for step in range(steps):
            ix = rng.choice(train,64,replace=False)
            pr,pz = render(model,dirs[ix])
            loss = (pr-target_rgb[ix]).square().mean()+.25*F.smooth_l1_loss(pz,target_z[ix])
            if not torch.isfinite(loss):
                raise ValueError("nonfinite training loss")
            opt.zero_grad()
            loss.backward()
            opt.step()
            history.append(float(loss.detach()))
        changed = sum(float((p.detach()-old).square().sum()) for p,old in zip(model.parameters(),initial))
        if not math.isfinite(changed) or changed <= 0:
            raise ValueError("field weights did not change")
        predictions, depths, dispersion = [], [], []
        with torch.no_grad():
            for start in range(0,len(test),64):
                d = dirs[test[start:start+64]]
                model.eval()
                pr,pz = render(model,d)
                model.train()
                draws = torch.stack([render(model,d)[0] for _ in range(8)])
                predictions.append(pr.numpy())
                depths.append(pz.numpy())
                dispersion.append(draws.std(0,unbiased=False).mean(1).numpy())
            model.eval()
        pred, pred_z, unc = map(np.concatenate,(predictions,depths,dispersion))
        err = ((pred-truth_rgb)**2).mean(axis=1)
        if not all(np.isfinite(a).all() for a in (pred,pred_z,unc,err)):
            raise ValueError("nonfinite evaluation")
        mse = float(err.mean())
        uv = rays["uv"][test]
        shape = (cal["rgb"]["height"],cal["rgb"]["width"])
        unc_image = np.full(shape,np.nan,dtype=np.float32)
        err_image = unc_image.copy()
        unc_image[uv[:,1],uv[:,0]] = unc
        err_image[uv[:,1],uv[:,0]] = err
        checkpoint = out/f"c24_field_{seed}.pt"
        torch.save(dict(state_dict=model.state_dict(),center=center,bins=bins,seed=seed,
                        origin=origin,coordinate_frame="base_link"),checkpoint)
        arrays.update({f"{name}_{seed}":value for name,value in
                       (("rgb_prediction",pred),("depth_prediction",pred_z),("dropout_std",unc),
                        ("rgb_error",err),("dropout_image",unc_image),("error_image",err_image),
                        ("training_loss",np.asarray(history)))})
        reports.append(dict(seed=seed,optimizer_steps=steps,initial_loss=history[0],final_loss=history[-1],
                            parameter_delta_l2=math.sqrt(changed),rgb_mse=mse,
                            psnr_db=-10*math.log10(max(mse,1e-12)),
                            depth_rmse_m=float(np.sqrt(((pred_z-truth_depth)**2).mean())),
                            constant_color_mse=float(((truth_rgb-baseline_rgb)**2).mean()),
                            constant_depth_rmse_m=float(np.sqrt(((truth_depth-baseline_depth)**2).mean())),
                            dropout_error_correlation=correlation(unc,err),
                            checkpoint=checkpoint.name,checkpoint_sha256=hashlib.sha256(checkpoint.read_bytes()).hexdigest()))
    return dict(passed=True, nominal_calibration=cal, coordinate_frame="base_link",
                train_rays=len(train),test_rays=len(test),seeds=reports,mc_draws=8,
                trained_field=True, novel_view_validation=False, uncertainty_calibrated=False,
                physical_robot_trials=0, scope="Two fresh small depth-supervised volumetric fields on one synchronized simulated RGB-D pair; same-view disjoint RGB pixel holdout, descriptive MC dropout dispersion, not calibrated spatial uncertainty, multiview NeRF SLAM, TUM transfer or navigation efficacy."),arrays


if __name__ == "__main__":
    raise SystemExit(collector.main("C24",evaluate,HERE/"model.sdf","radiance_rays.npz"))
