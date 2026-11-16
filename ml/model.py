import numpy as np
import lightgbm as lgb
from sklearn.model_selection import TimeSeriesSplit
from ml.features import make_features, triple_barrier


def train_predict(df, mtf=None):
    d, cols = make_features(df, mtf=mtf)
    y = triple_barrier(d)
    X = d[cols].values
    mask = ~np.isnan(X).any(1) & (np.arange(len(d)) < len(d) - 16)
    X, y = X[mask], y[mask]
    if len(X) < 300:
        return 0.5, 0.5, {}

    tscv = TimeSeriesSplit(n_splits=4)
    oos_hit = []
    for tr, te in tscv.split(X):
        m = lgb.LGBMClassifier(n_estimators=250, learning_rate=0.05,
                               max_depth=5, num_leaves=31, verbosity=-1)
        m.fit(X[tr], (y[tr] == 1).astype(int))
        p = m.predict_proba(X[te])[:, 1]
        real = (y[te] == 1)
        sel = (p >= 0.6).sum()
        oos_hit.append(((p >= 0.6) & real).sum() / max(sel, 1))

    m = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.05,
                           max_depth=5, num_leaves=31, verbosity=-1)
    m.fit(X, (y == 1).astype(int))
    last = d[cols].iloc[[-1]].values
    if np.isnan(last).any():
        return 0.5, 0.5, {}
    p_long = float(m.predict_proba(last)[0, 1])

    ms = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.05,
                            max_depth=5, num_leaves=31, verbosity=-1)
    ms.fit(X, (y == -1).astype(int))
    p_short = float(ms.predict_proba(last)[0, 1])

    metrics = {"oos_precision_avg": round(float(np.mean(oos_hit)), 3)}
    return p_long, p_short, metrics