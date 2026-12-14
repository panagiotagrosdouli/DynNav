"""Episode-level manipulation failure classification with exact logit contrasts."""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler
from common import source, save


def parse(text):
    episodes, labels = [], []
    for line in text.splitlines():
        fields = line.split()
        if len(fields) == 1:
            labels.append(fields[0])
            episodes.append([])
        elif fields:
            if len(fields) != 6 or not episodes:
                raise ValueError('malformed wrench sample')
            episodes[-1].append(list(map(float,fields)))
    x = np.asarray(episodes)
    if x.shape != (len(labels),15,6) or not np.isfinite(x).all():
        raise ValueError('invalid episode')
    return np.hstack([x.mean(1),x.std(1),np.ptp(x,axis=1)]), np.array(labels)


def fit(x,y,seed):
    _,groups = np.unique(x,axis=0,return_inverse=True)
    train,test = next(StratifiedGroupKFold(3,shuffle=True,random_state=seed).split(x,y,groups))
    assert not set(groups[train]).intersection(groups[test])
    assert set(y[train]) == set(y)
    scaler = StandardScaler().fit(x[train])
    model = LogisticRegression(class_weight='balanced',max_iter=1000)
    model.fit(scaler.transform(x[train]),y[train])
    z = scaler.transform(x[test])
    prob = model.predict_proba(z)
    best,second = prob.argsort(axis=1)[:,::-1][:,:2].T
    pred = model.classes_[best]
    accept = prob.max(1)>=.8
    delta = z*(model.coef_[best]-model.coef_[second])
    bias = model.intercept_[best]-model.intercept_[second]
    residual = abs(delta.sum(1)+bias-np.log(prob.max(1)/prob[np.arange(len(test)),second]))
    values,counts = np.unique(y[train],return_counts=True)
    return dict(seed=seed,n=len(test),correct=int(sum(pred==y[test])),
                majority_correct=int(sum(y[test]==values[counts.argmax()])),
                balanced_accuracy=float(balanced_accuracy_score(y[test],pred)),
                accepted=int(accept.sum()),accepted_correct=int(sum(accept & (pred==y[test]))),
                max_margin_error=float(residual.max()),test=test.tolist(),
                truth=y[test].tolist(),pred=pred.tolist(),confidence=prob.max(1).tolist(),
                runner=model.classes_[second].tolist(),top_feature=delta.argmax(1).tolist(),
                top_margin_term=delta.max(1).tolist(),classes=model.classes_.tolist(),
                mean=scaler.mean_.tolist(),scale=scaler.scale_.tolist(),
                coef=model.coef_.tolist(),intercept=model.intercept_.tolist(),iterations=model.n_iter_.tolist())


if __name__ == '__main__':
    archive,meta = source('https://archive.ics.uci.edu/static/public/138/robot+execution+failures.zip',
                          'cdfbe0b260f4a21c5249fe0da4b1baf4041959663a9182253885ee1f41a4568e')
    runs = []
    for i in range(1,6):
        x,y = parse(archive.read(f'lp{i}.data').decode())
        for seed in [11,22,33]:
            runs.append(dict(task=i,unique_features=len(set(map(tuple,x))),episodes=len(y),**fit(x,y,seed)))
    save('clarity',meta,runs)
