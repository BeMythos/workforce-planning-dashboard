"""Retirement and attrition forecasting with a discrete-time competing-risk classifier.

Each row of the person-year panel is an employee active on 1 January; the label is what
happens in the following twelve months (stay, retirement, other exit). Repeating the
one-year prediction with deterministically aged features gives a multi-year hazard
curve per person, which the Monte Carlo simulation turns into forecast distributions.

Models compared (RQ1):
* ``rule_based``     statutory retirement age only (classic HR projection, retirement only)
* ``rule_extended``  same, but people hired by age 22 leave at the "45 contribution years" age
* ``logit``          multinomial logistic regression (statistical baseline)
* ``random_forest``  Random Forest (Breiman, 2001)
* ``lightgbm``       gradient-boosted trees (Ke et al., 2017)
"""

from __future__ import annotations

import inspect
import itertools
from dataclasses import dataclass

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from . import config, data

ML_MODELS = ("logit", "random_forest", "lightgbm")
RULE_MODELS = ("rule_based", "rule_extended")
# Assumption of the extended rule: contribution years are not in the HR data. Whoever was hired
# by this age is assumed to reach 45 years (vocational training counts) at the long-insured age.
EARLY_CAREER_HIRE_AGE = 22

_LOGIT_PARAMS = inspect.signature(LogisticRegression).parameters

PARAM_GRIDS = {
    "logit": {"C": [0.1, 1.0, 10.0]},
    "random_forest": {"min_samples_leaf": [3, 10, 25], "max_features": ["sqrt", 0.5]},
    "lightgbm": {"num_leaves": [7, 15], "n_estimators": [150, 400],
                 "min_child_samples": [10, 40]},
}


def _preprocessor(features: list[str], scale: bool) -> ColumnTransformer:
    num = [c for c in features if c not in data.CATEGORICAL_FEATURES]
    cat = [c for c in features if c in data.CATEGORICAL_FEATURES]
    return ColumnTransformer(
        [("num", StandardScaler() if scale else "passthrough", num),
         ("cat", OneHotEncoder(categories=[list(data.ORG_UNITS)], handle_unknown="ignore",
                               sparse_output=False), cat)],
        verbose_feature_names_out=False)


def make_model(name: str, features: list[str], **params) -> Pipeline:
    if name == "logit":
        c = params.get("C", 1.0)
        # scikit-learn >= 1.10 renames the inverse regularisation C to alpha = 1 / C
        reg = {"alpha": 1.0 / c} if "alpha" in _LOGIT_PARAMS else {"C": c}
        clf = LogisticRegression(max_iter=5000, **reg)
        return Pipeline([("prep", _preprocessor(features, scale=True)), ("clf", clf)])
    if name == "random_forest":
        clf = RandomForestClassifier(
            n_estimators=params.get("n_estimators", 500),
            min_samples_leaf=params.get("min_samples_leaf", 10),
            max_features=params.get("max_features", "sqrt"),
            n_jobs=-1, random_state=config.SEED)
        return Pipeline([("prep", _preprocessor(features, scale=False)), ("clf", clf)])
    if name == "lightgbm":
        clf = LGBMClassifier(
            objective="multiclass", learning_rate=params.get("learning_rate", 0.03),
            n_estimators=params.get("n_estimators", 300), num_leaves=params.get("num_leaves", 15),
            min_child_samples=params.get("min_child_samples", 20), subsample=0.8,
            subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0,
            random_state=config.SEED, verbose=-1, n_jobs=2)
        return Pipeline([("prep", _preprocessor(features, scale=False)), ("clf", clf)])
    raise ValueError(name)


def predict_proba(model: Pipeline, X: pd.DataFrame) -> np.ndarray:
    """Class probabilities as an (n, 3) array, also when a class was absent in training."""
    p = model.predict_proba(X)
    out = np.zeros((len(X), 3))
    out[:, model.classes_.astype(int)] = p
    return out / out.sum(axis=1, keepdims=True)


def rule_based_proba(df: pd.DataFrame, variant: str = "rule_based") -> np.ndarray:
    """Deterministic retirement at a rule age; other exits not modelled.

    ``rule_based`` uses the statutory regular age for everybody. ``rule_extended`` is the
    fairer benchmark an HR office could build without machine learning: early-career hires
    leave at the long-insured age (45 contribution years) instead.
    """
    months = df["months_to_regular_age"]
    if variant == "rule_extended":
        months = months.where(df["age_at_hire"] > EARLY_CAREER_HIRE_AGE,
                              df["months_to_long_insured_age"])
    p = np.zeros((len(df), 3))
    p[:, config.CLASS_RETIRE] = (months <= 12).astype(float).to_numpy()
    p[:, config.CLASS_STAY] = 1 - p[:, config.CLASS_RETIRE]
    return p


@dataclass
class TuningResult:
    name: str
    best_params: dict
    table: pd.DataFrame


def tune(name: str, panel: pd.DataFrame, features: list[str],
         val_years=range(2017, 2023)) -> TuningResult:
    """Expanding-window time-series CV: train on years < t, validate on year t."""
    grid = PARAM_GRIDS[name]
    rows = []
    for combo in itertools.product(*grid.values()):
        params = dict(zip(grid.keys(), combo))
        losses = []
        for t in val_years:
            tr, va = panel[panel["year"] < t], panel[panel["year"] == t]
            m = make_model(name, features, **params).fit(tr[features], tr["y"])
            losses.append(log_loss(va["y"], predict_proba(m, va[features]), labels=[0, 1, 2]))
        rows.append({**params, "cv_log_loss": float(np.mean(losses))})
    table = pd.DataFrame(rows).sort_values("cv_log_loss")
    best = table.iloc[0].drop("cv_log_loss").to_dict()
    best = {k: (int(v) if isinstance(v, float) and float(v).is_integer() and k != "C" else v)
            for k, v in best.items()}
    return TuningResult(name, best, table)


# --------------------------------------------------------------------------------------
# Multi-year projection
# --------------------------------------------------------------------------------------

def aged_features(base: pd.DataFrame, years_ahead: int) -> pd.DataFrame:
    """Shift time-dependent features ``years_ahead`` years forward (everything else fixed)."""
    f = base.copy()
    f["age"] += years_ahead
    f["tenure"] += years_ahead
    f["months_to_regular_age"] -= 12 * years_ahead
    f["months_to_long_insured_age"] -= 12 * years_ahead
    return f


def hazard_curves(model, base: pd.DataFrame, features: list[str], n_years: int) -> np.ndarray:
    """Conditional annual exit probabilities, shape (n_persons, n_years, 3)."""
    out = np.zeros((len(base), n_years, 3))
    for k in range(n_years):
        f = aged_features(base, k)
        out[:, k, :] = (rule_based_proba(f, model) if isinstance(model, str)
                        else predict_proba(model, f[features]))
    return out


def forecast_base(origin) -> pd.DataFrame:
    """Current staff (state at the snapshot) with features evaluated at ``origin``."""
    st = data.state_at(data.snapshot_date())
    st = st[st["exit_date"].isna()]          # people leaving on the snapshot day are gone
    return data.add_features(st, date=origin).reset_index(drop=True)
