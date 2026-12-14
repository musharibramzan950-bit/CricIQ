"""Walk-forward feature construction and frozen chronological evaluation."""

import os

for key in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
    os.environ[key] = "2"
import datetime
import json
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from lightgbm import LGBMClassifier
from sklearn import metrics as m
from sklearn.calibration import calibration_curve
from sklearn.ensemble import (
    ExtraTreesClassifier,
    GradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .features import FEATURES, LIVE, build

warnings.filterwarnings("ignore", message="X does not have valid feature names")


def candidates():
    trees = dict(
        n_estimators=90, min_samples_leaf=12, max_depth=8, random_state=12, n_jobs=2
    )
    yield (
        "Logistic regression",
        make_pipeline(StandardScaler(), LogisticRegression(C=0.3, max_iter=500)),
    )
    yield (
        "XGBoost",
        xgb.XGBClassifier(
            n_estimators=85,
            learning_rate=0.07,
            max_depth=3,
            subsample=0.86,
            n_jobs=2,
            random_state=12,
        ),
    )
    yield (
        "LightGBM",
        LGBMClassifier(
            n_estimators=85,
            num_leaves=10,
            learning_rate=0.06,
            n_jobs=2,
            verbosity=-1,
            random_state=12,
        ),
    )
    yield "Random forest", RandomForestClassifier(**trees)
    yield "Extra trees", ExtraTreesClassifier(**trees)
    yield (
        "Gradient boosting",
        GradientBoostingClassifier(
            n_estimators=60,
            max_depth=2,
            learning_rate=0.09,
            subsample=0.75,
            random_state=12,
        ),
    )
    yield (
        "Neural network",
        make_pipeline(
            StandardScaler(),
            MLPClassifier(
                hidden_layer_sizes=(32, 12),
                early_stopping=True,
                random_state=12,
                max_iter=200,
            ),
        ),
    )


def metrics(y, p):
    pred = p >= 0.5
    obs, probs = calibration_curve(y, p, n_bins=8, strategy="quantile")
    return dict(
        accuracy=m.accuracy_score(y, pred),
        precision=m.precision_score(y, pred, zero_division=0),
        recall=m.recall_score(y, pred, zero_division=0),
        f1=m.f1_score(y, pred, zero_division=0),
        auc=m.roc_auc_score(y, p),
        loss=m.log_loss(y, p),
        brier=m.brier_score_loss(y, p),
        matrix=m.confusion_matrix(y, pred, labels=[0, 1]).tolist(),
        calibration=[
            dict(predicted=float(p), observed=float(o)) for p, o in zip(probs, obs)
        ],
    )


def regress(X, y, train, val, test):
    valid = np.isfinite(y)
    model = xgb.XGBRegressor(
        n_estimators=90, learning_rate=0.08, max_depth=4, n_jobs=2, random_state=12
    )
    model.fit(X[train & valid], y[train & valid])
    residual = y[val & valid] - model.predict(X[val & valid])
    span = np.quantile(residual, [0.1, 0.9]).tolist()
    pred = model.predict(X[test & valid])
    real = y[test & valid]
    freq, edges = np.histogram(residual, bins=25)
    return model, dict(
        hist=freq.tolist(),
        edges=edges.tolist(),
        mae=m.mean_absolute_error(real, pred),
        rmse=m.root_mean_squared_error(real, pred),
        r2=m.r2_score(real, pred),
        span=span,
        n=len(pred),
        coverage=float(((real >= pred + span[0]) & (real <= pred + span[1])).mean()),
    )


def fit(rows, stage):
    dates = pd.Series([r[0] for r in rows])
    split = [dates.iloc[int(len(rows) * f)] for f in [0.65, 0.75, 0.85]]
    t, c, v = [int((dates < d).sum()) for d in split]
    idx = np.arange(len(rows))
    X = np.array([r[1] for r in rows], dtype=np.float32)
    y = np.array([r[2] for r in rows], dtype=float)
    info = dict(
        dates=[dates.iloc[0], *split, dates.iloc[-1]],
        sizes=[t, c - t, v - c, len(rows) - v],
        regression={},
    )
    pack = {}
    if stage == "Player":
        for j, label in enumerate(["Runs", "Wickets", "Strike rate"]):
            pack[label], info["regression"][label] = regress(
                X, y[:, j], idx < t, (idx >= t) & (idx < v), idx >= v
            )
        return pack, info
    pack["score"], info["regression"]["Runs"] = regress(
        X, np.array([r[3] for r in rows]), idx < t, (idx >= t) & (idx < v), idx >= v
    )
    names = FEATURES if stage == "Pre-match" else FEATURES + LIVE
    fitted = []
    preds = []
    reports = []
    for name, clf in [*candidates(), ("Ensemble", None)]:
        if clf is not None:
            clf.fit(X[:t], y[:t])
            p = clf.predict_proba(X[t:])[:, 1]
            fitted.append(clf)
            preds.append(p)
            if name == "XGBoost":
                # Native exact TreeSHAP, raw log-odds, validation observations only.
                from shap import TreeExplainer

                arr = TreeExplainer(clf).shap_values(X[c : min(c + 512, v)])
                info["shap"] = dict(
                    zip(names, np.abs(arr).mean(0).astype(float).tolist())
                )
        else:
            p = np.mean(preds, axis=0)
        cal = LogisticRegression(C=25).fit(p[: c - t, None], y[t:c])
        q = cal.predict_proba(p[:, None])[:, 1]
        loss = m.log_loss(y[c:v], q[c - t : v - t])
        row = dict(name=name, validation=loss, **metrics(y[v:], q[v - t :]))
        reports.append(row)
        if loss == min(r["validation"] for r in reports):
            pack.update(
                models=[clf] if clf is not None else fitted,
                cal=cal,
                reference=np.median(X[:t], axis=0),
            )
            info["winner"] = name
    info["reports"] = sorted(reports, key=lambda r: r["validation"])
    return pack, info


def train(progress=print):
    progress("Building point-in-time features")
    rows = build()
    packs = {}
    scores = {}
    for (f, stage), data in rows.items():
        key = f + " / " + stage
        progress(f"{key}  ({len(data)} observations)")
        packs[key], scores[key] = fit(data, stage)
        if "winner" in scores[key]:
            progress(str(scores[key]["reports"][0]))
    version = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    root = Path("models")
    root.mkdir(exist_ok=True)
    joblib.dump(packs, root / (version + ".joblib"), compress=3)
    (root / (version + ".json")).write_text(json.dumps(scores, indent=2, default=float))
    (root / "new.txt").write_text(version)
    (root / "new.txt").replace(root / "current.txt")
    return version


if __name__ == "__main__":
    train(lambda msg: print(msg, flush=True))
