"""Evaluation metrics: accuracy, calibration, interval coverage and group fairness."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score

from . import config


def _safe(fn, *args, **kw):
    try:
        return float(fn(*args, **kw))
    except ValueError:  # only one class present
        return float("nan")


def classification_metrics(y: np.ndarray, proba: np.ndarray) -> dict:
    """Multiclass log loss and Brier score plus one-vs-rest metrics per exit class."""
    y = np.asarray(y)
    onehot = np.eye(3)[y]
    out = {
        "n": int(len(y)),
        "log_loss": _safe(log_loss, y, np.clip(proba, 1e-6, 1), labels=[0, 1, 2]),
        "brier_multiclass": float(np.mean(np.sum((proba - onehot) ** 2, axis=1))),
    }
    for c in (config.CLASS_RETIRE, config.CLASS_OTHER):
        name = config.CLASS_NAMES[c]
        yc, pc = (y == c).astype(int), proba[:, c]
        out[f"{name}_events"] = int(yc.sum())
        out[f"{name}_roc_auc"] = _safe(roc_auc_score, yc, pc)
        out[f"{name}_pr_auc"] = _safe(average_precision_score, yc, pc)
        out[f"{name}_brier"] = float(brier_score_loss(yc, pc))
        out[f"{name}_expected"] = float(pc.sum())
    return out


def calibration_table(y_binary: np.ndarray, p: np.ndarray, bins=(0, .02, .05, .1, .2, .4, .6, .8, 1.0001)):
    df = pd.DataFrame({"y": y_binary, "p": p})
    df["bin"] = pd.cut(df["p"], bins=bins, right=False)
    return (df.groupby("bin", observed=True)
              .agg(n=("y", "size"), mean_predicted=("p", "mean"), observed_rate=("y", "mean"))
              .reset_index())


def forecast_errors(actual, point) -> dict:
    actual, point = np.asarray(actual, float), np.asarray(point, float)
    err = point - actual
    return {
        "mae": float(np.mean(np.abs(err))),
        "bias": float(np.mean(err)),
        "wape": float(np.sum(np.abs(err)) / max(np.sum(np.abs(actual)), 1e-9)),
    }


def mase(actual, point, scale: float) -> float:
    return float(np.mean(np.abs(np.asarray(point) - np.asarray(actual))) / max(scale, 1e-9))


def group_fairness(df: pd.DataFrame, group_col: str, y_col: str, p_col: str,
                   threshold: float) -> pd.DataFrame:
    """Per-group discrimination, calibration-in-the-large and error rates at a threshold.

    Calibration-in-the-large compares the mean predicted probability with the observed rate:
    a model that systematically over- or under-predicts exits for one group would steer
    succession and hiring decisions towards or away from that group.
    """
    rows = []
    for g, d in df.groupby(group_col):
        y, p = d[y_col].to_numpy(), d[p_col].to_numpy()
        pred = p >= threshold
        pos, neg = y == 1, y == 0
        rows.append({
            "group_var": group_col, "group": g, "n": len(d), "events": int(y.sum()),
            "observed_rate": float(y.mean()), "mean_predicted": float(p.mean()),
            "calibration_ratio": float(p.mean() / y.mean()) if y.mean() > 0 else float("nan"),
            "roc_auc": _safe(roc_auc_score, y, p),
            "brier": float(np.mean((p - y) ** 2)),
            "tpr": float(pred[pos].mean()) if pos.any() else float("nan"),
            "fpr": float(pred[neg].mean()) if neg.any() else float("nan"),
            "selection_rate": float(pred.mean()),
        })
    return pd.DataFrame(rows)
