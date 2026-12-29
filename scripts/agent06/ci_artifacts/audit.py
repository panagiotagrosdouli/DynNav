"""Independent checks of retained exact-head CI output, not raw-source replay."""
import hashlib
import json
import math
import sys
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SOURCES = {
 'c11-real-photo': (16985715102, '5cb2428fd16a504ef2943e134269605348345cdca7580fc5159b3cf10f7a6d69'),
 'c27-session': (16982869964, '73a643d3450f7cd3d939935598fcb5e9c2004a0b3ebaf7b94af7fc2ce1e1738c'),
 'c19-qwen': (16985172107, '767e69d6d0caf40cd111d46f178309b4e9d09cc9014bcf125ab5029d6640bb36'),
 'c01-cross-site': (16985410502, 'b572893a9be8dafaa18d79a8429c0da578c2fa7e70f40e2e4130d238073f18f1'),
 'c18-c26-native': (16985445986, '00f58604e0c2a68d5ca52250f210bad8ade534d4c999bba0f7f4245da0039187'),
}

def require(ok, message):
    if not ok: raise ValueError(message)

def read(root, name):
    p = root / ('agent06-'+name+'.zip')
    require(hashlib.sha256(p.read_bytes()).hexdigest()==SOURCES[name][1], 'archive digest mismatch')
    with zipfile.ZipFile(p) as z:
        require(z.testzip() is None, 'CRC mismatch')
        return {n: json.loads(z.read(n)) for n in z.namelist() if n.endswith('.json')}

def wilson(k,n):
    z=1.959963984540054; p=k/n; d=1+z*z/n
    c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [c-h,c+h]

def c11(a):
    j=a['c11_coco.json']; m=a['selection.json']; rows=j['predictions']; classes=m['classes']
    require(m==j['source_manifest'] and rows==a['partial_predictions.json'], 'inconsistent artifact members')
    selection=m['selection']; ids=[r['image_id'] for r in rows]
    require(len(ids)==len(set(ids))==72 and len(selection)==72, 'image count/duplicate')
    require(len(classes)==6 and m['per_class']==12, 'class protocol')
    counts=Counter(r['category'] for r in rows); require(counts=={c:12 for c in classes}, 'class counts')
    matrix=[[0]*6 for _ in classes]; ranks=[]
    for r,s in zip(rows,selection, strict=False):
        require(r['image_id']==s['image_id'] and r['category']==s['category'] and s['license_id'] in (4,5), 'selection mismatch')
        require(len(r['source_sha256'])==64 and all(x in '0123456789abcdef' for x in r['source_sha256']), 'invalid image hash')
        logits=np.asarray(r['logits'],float); require(logits.shape==(6,) and np.isfinite(logits).all(), 'invalid logits')
        order=np.argsort(-logits,kind='stable'); c=classes.index(r['category']); rank=int(np.where(order==c)[0][0])+1
        require(rank==r['target_rank'] and classes[order[0]]==r['predicted'], 'rank mismatch')
        ranks.append(rank); matrix[c][int(order[0])]+=1
    k=sum(r==1 for r in ranks); k3=sum(r<=3 for r in ranks)
    require(math.isclose(k/72,j['top1_accuracy']) and math.isclose(k3/72,j['top3_accuracy']), 'aggregate mismatch')
    per={c:{'correct':matrix[i][i],'n':12,'wilson95':wilson(matrix[i][i],12)} for i,c in enumerate(classes)}
    require(all(j['per_class'][c]['n']==12 and math.isclose(j['per_class'][c]['top1'],v['correct']/12) for c,v in per.items()),'class metric mismatch')
    return {'n':72,'top1_correct':k,'top3_correct':k3,'top1_wilson95':wilson(k,72),'top3_wilson95':wilson(k3,72),'per_class':per,'confusion_matrix':matrix,'class_order':classes}

def c27(j):
    require(j['protocol_revision']=='raw_gap_integrity_v2' and j['protocol']==dict(past_s=10,future_s=30,stride_s=40,radius_m=.3,max_gap_s=.25), 'protocol mismatch')
    require([s['session'] for s in j['sources']]==[4,9] and [s['split'] for s in j['sources']]==['fit','test'],'split mismatch')
    for rows,d in zip(j['cases'],j['case_diagnostics'], strict=False):
        require(d['candidate_windows']==d['excluded_gap']+d['excluded_already_home']+d['retained'] and d['retained']==len(rows),'exclusion mismatch')
        times=[r['time_s'] for r in rows]; require(all(b-a>=40 and (b-a)%40==0 for a,b in zip(times,times[1:], strict=False)),'time mismatch')
        for r in rows:
            require(len(r['features'])==4 and all(math.isfinite(x) for x in r['features']) and r['features'][0]>.3,'feature mismatch')
            require(math.isfinite(r['observed_min_return_distance_m']) and r['label']==int(r['observed_min_return_distance_m']<=.3),'label mismatch')
    fit,test=j['cases']; x=np.array([r['features'] for r in fit]); xt=np.array([r['features'] for r in test]); y=np.array([r['label'] for r in fit]); yt=np.array([r['label'] for r in test])
    support=dict(fit=len(y),fit_positive=int(y.sum()),test=len(yt),test_positive=int(yt.sum())); require(support==j['class_support'],'class support mismatch')
    predictions={'fit_prevalence':np.full(len(yt),y.mean())}
    for name,cols in [('distance_only',[0]),('motion_history',[0,1,2,3])]:
        model=make_pipeline(StandardScaler(),LogisticRegression(C=1.,max_iter=1000,random_state=2026)); model.fit(x[:,cols],y)
        predictions[name]=model.predict_proba(xt[:,cols])[:,1]
    out={}
    for name,p in predictions.items():
        m=j['metrics'][name]; vals=dict(brier=float(brier_score_loss(yt,p)),roc_auc=float(roc_auc_score(yt,p)),average_precision=float(average_precision_score(yt,p)))
        require(all(math.isclose(v,m[k],abs_tol=1e-8,rel_tol=1e-8) for k,v in vals.items()),'metric mismatch '+name)
        if 'probabilities' in m:
            delta=float(np.max(np.abs(p-np.array(m['probabilities'])))); require(delta<1e-7,'prediction mismatch'); vals['max_probability_delta']=delta
        out[name]=vals
    # Conditional on the fixed held-out cases and fitted models: no session-level generalization CI.
    positive=np.flatnonzero(yt==1); negative=np.flatnonzero(yt==0); rng=np.random.default_rng(20261216)
    loss=(yt-predictions['motion_history'])**2-(yt-predictions['distance_only'])**2
    idx=np.concatenate([rng.choice(positive,(20000,len(positive))),rng.choice(negative,(20000,len(negative)))],axis=1)
    ci=np.quantile(loss[idx].mean(axis=1),[.025,.975]).tolist()
    return {'support':support,'diagnostics':j['case_diagnostics'],'refit_metrics':out,'conditional_stratified_case_bootstrap_brier_delta95':ci,'brier_delta_history_minus_distance':float(loss.mean()),'fit_without_single_positive_has_two_classes':bool(len(set(y[y==0]))==2),'scope':'Exploratory conditional case bootstrap, not independent session interval; only one positive fit window.'}

def c19(j):
    rows=j['rows']; require(len(rows)==22 and len({(r['scan'],r['path_id']) for r in rows})==22,'query identities')
    for k in ('accepted','correct','baseline_correct'): require(sum(r[k] for r in rows)==j[k],'count mismatch '+k)
    require(len(Counter(r['scan'] for r in rows))==11 and all(v==2 for v in Counter(r['scan'] for r in rows).values()),'building counts')
    # Diagnose schema failure without relaxing original acceptance or treating alternate fields as valid missions.
    raw=[json.loads(r['raw_response']) for r in rows]
    require(all(isinstance(v,dict) for v in raw),'non-object response')
    fields=Counter('waypoint' if 'waypoint' in v else 'label' if 'label' in v else 'other' for v in raw)
    missing=sum('waypoints' not in v for v in raw)
    return {'queries':22,'accepted':j['accepted'],'correct':j['correct'],'baseline_correct':j['baseline_correct'],'buildings':11,'valid_json_objects':len(raw),'missing_required_waypoints_array':missing,'alternate_field_counts':dict(fields),'diagnostic_only':True}

def main(root):
    data={name:read(root,name) for name in SOURCES}
    return {'head':'2672d0ac6dce2c9a69933fb78b4e80754d94a861','archives':{k:{'artifact_id':v[0],'sha256':v[1],'crc_ok':True} for k,v in SOURCES.items()},'c11':c11(data['c11-real-photo']),'c27':c27(data['c27-session']['c27_session_revisit.json']),'c19':c19(data['c19-qwen']['qwen_r2r.json']),'scope':'Retained artifact checks and C27 feature-level refit; no raw source download or new CLIP/Qwen inference. C01 and C18/C26 archive integrity only. No physical trials.'}
if __name__=='__main__':
    print(json.dumps(main(Path(sys.argv[1])),indent=2,allow_nan=False))
