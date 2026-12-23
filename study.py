"""Rank customers under a limited outreach budget using the UCI Iranian Churn data."""

import csv
import hashlib
import io
import json
import math
import random
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

FEATURES = [
    "Call Failure",
    "Complains",
    "Subscription Length",
    "Charge Amount",
    "Seconds of Use",
    "Frequency of use",
    "Frequency of SMS",
    "Distinct Called Numbers",
    "Tariff Plan",
]
SEED = 1967


def read_customers(content):
    reader = csv.DictReader(io.StringIO(content))
    fields = [" ".join(x.split()) for x in reader.fieldnames]
    raw = [{" ".join(k.split()): float(v) for k, v in row.items()} for row in reader]
    required = {*FEATURES, "Churn", "Status"}
    if len(fields) != len(set(fields)) or not required.issubset(fields):
        raise ValueError("Unexpected schema")
    if not raw or not all(
        r["Churn"] in (0, 1) and all(math.isfinite(v) for v in r.values()) for r in raw
    ):
        raise ValueError("Invalid input row")
    return raw


def partitions(rows):
    """Shuffle unique nine-feature profiles, ignoring labels and row order."""
    keys = [tuple(r[f] for f in FEATURES) for r in rows]
    unique = sorted(set(keys))
    random.Random(SEED).shuffle(unique)
    n = len(unique)
    split = {
        key: (
            "train" if i < int(0.60 * n) else "valid" if i < int(0.80 * n) else "test"
        )
        for i, key in enumerate(unique)
    }
    return {
        tag: np.array([i for i, key in enumerate(keys) if split[key] == tag], dtype=int)
        for tag in ("train", "valid", "test")
    }


def estimators():
    return {
        "linear": make_pipeline(
            StandardScaler(), LogisticRegression(max_iter=1000, random_state=SEED)
        ),
        "trees": HistGradientBoostingClassifier(
            max_iter=110,
            learning_rate=0.06,
            max_leaf_nodes=12,
            min_samples_leaf=25,
            l2_regularization=2,
            early_stopping=False,
            random_state=SEED,
        ),
    }


def fit(rows, parts, features=FEATURES):
    x = np.asarray([[r[name] for name in features] for r in rows], dtype=float)
    y = np.asarray([int(r["Churn"]) for r in rows])
    trained = estimators()
    with threadpool_limits(limits=1):
        for model in trained.values():
            model.fit(x[parts["train"]], y[parts["train"]])
        return {
            part: (
                y[idx],
                {
                    name: model.predict_proba(x[idx])[:, 1]
                    for name, model in trained.items()
                },
            )
            for part, idx in parts.items()
            if part != "train"
        }


def summarize(labels, scores):
    if (
        len(labels) != len(scores)
        or len(set(labels)) != 2
        or not np.isfinite(scores).all()
    ):
        raise ValueError("Both classes and finite scores are required")
    # A repeatable random tiebreak is independent of both row order trends and outcomes.
    ties = np.random.default_rng(SEED).random(len(scores))
    order = np.lexsort((ties, -np.asarray(scores)))
    curve = np.r_[0, np.cumsum(np.asarray(labels)[order])].tolist()
    return {
        "roc_auc": round(float(roc_auc_score(labels, scores)), 6),
        "ap": round(float(average_precision_score(labels, scores)), 6),
        "brier": round(float(brier_score_loss(labels, scores)), 6),
        "hits": curve,
    }


def at_budget(series, n, positive, k):
    if not 1 <= k <= n or positive <= 0 or len(series["hits"]) != n + 1:
        raise ValueError("Invalid review budget")
    hits = series["hits"][k]
    return {
        "found": hits,
        "precision": hits / k,
        "recall": hits / positive,
        "lift": hits / k / (positive / n),
    }


def evaluate(rows):
    parts = partitions(rows)
    evaluated = fit(rows, parts)
    # Lock the recommendation on validation precision at 10% before testing.
    vy, vs = evaluated["valid"]
    budget = math.ceil(0.10 * len(vy))
    got = {name: summarize(vy, s)["hits"][budget] for name, s in vs.items()}
    chosen = max(got, key=got.get)
    # Validation-only sensitivity check. Account status is absent from the primary models.
    sy, ss = fit(
        rows, {"train": parts["train"], "valid": parts["valid"]}, FEATURES + ["Status"]
    )["valid"]
    status_sensitivity = {k: summarize(sy, p)["ap"] for k, p in ss.items()}
    ty, ts = evaluated["test"]
    return {
        "rows": len(rows),
        "duplicates": len(rows) - len({tuple(r.values()) for r in rows}),
        "profileCount": len({tuple(r[k] for k in FEATURES) for r in rows}),
        "sizes": {k: len(ids) for k, ids in parts.items()},
        "rates": {
            k: sum(int(rows[i]["Churn"]) for i in ids) for k, ids in parts.items()
        },
        "validation": {
            "budget": budget,
            "found": got,
            "ap": {k: summarize(vy, p)["ap"] for k, p in vs.items()},
            "apWithStatus": status_sensitivity,
        },
        "chosen": chosen,
        "models": {k: summarize(ty, p) for k, p in ts.items()},
    }


if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    content = (base / "customers.csv").read_text(encoding="utf-8-sig")
    raw = read_customers(content)
    result = evaluate(raw)
    result["source"] = hashlib.sha256(content.encode()).hexdigest()
    (base / "data.js").write_text(
        "window.STUDY = " + json.dumps(result, allow_nan=False) + ";\n",
        encoding="utf-8",
    )
    for name, series in result["models"].items():
        n = result["sizes"]["test"]
        print(
            name,
            {k: v for k, v in series.items() if k != "hits"},
            at_budget(series, n, result["rates"]["test"], math.ceil(0.1 * n)),
        )
    print({k: v for k, v in result.items() if k != "models"})
