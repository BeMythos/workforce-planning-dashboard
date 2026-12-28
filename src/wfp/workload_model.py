"""Workload forecasting: monthly cases received per case type.

Models compared (RQ1):
* ``seasonal_naive``  same month last year (benchmark every model has to beat)
* ``sarima``          SARIMA(0,1,1)(0,1,1)_12 "airline" model on log volumes (Box & Jenkins)
* ``prophet``         additive trend + yearly seasonality on log volumes (Taylor & Letham, 2018)
* ``ensemble``        equal-weight combination of SARIMA and LightGBM (point forecasts and
                      quantiles averaged), following the forecast-combination evidence of
                      the M4 competition (Makridakis et al., 2020)
* ``lightgbm``        one global gradient-boosting model across all case types with lag
                      features and direct multi-horizon targets; 80 % intervals from quantile
                      regression, calibrated with split conformal prediction (CQR, Romano et
                      al., 2019)

All models work on log1p(volumes) so that seasonal effects are multiplicative and
forecasts stay positive.
"""

from __future__ import annotations

import logging
import warnings

import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor

from . import config
from .uncertainty import conformal_margin

logging.getLogger("prophet").setLevel(logging.ERROR)
logging.getLogger("cmdstanpy").setLevel(logging.ERROR)

MODELS = ("seasonal_naive", "sarima", "prophet", "lightgbm", "ensemble")
ENSEMBLE_MEMBERS = ("sarima", "lightgbm")
ALPHA = config.INTERVAL[0] * 2          # 80 % interval -> alpha = 0.2
N_LAGS = 12


def wide_volumes(cases: pd.DataFrame) -> pd.DataFrame:
    """Months x case types matrix of cases received."""
    return cases.pivot(index="month", columns="code", values="cases_received").sort_index().astype(float)


def _future_index(last: pd.Timestamp, h: int) -> pd.DatetimeIndex:
    return pd.date_range(last + pd.offsets.MonthBegin(1), periods=h, freq="MS")


def _frame(idx, mean, lo, hi) -> pd.DataFrame:
    return pd.DataFrame({"mean": np.maximum(mean, 0), "p10": np.maximum(lo, 0),
                         "p90": np.maximum(hi, 0)}, index=idx)


# --------------------------------------------------------------------------------------
# Single-series models
# --------------------------------------------------------------------------------------

def seasonal_naive(y: pd.Series, h: int) -> pd.DataFrame:
    """y[t+h] = y[t+h-12k]; interval from the empirical distribution of seasonal log changes."""
    ly = np.log1p(y.to_numpy())
    idx = _future_index(y.index[-1], h)
    steps = np.arange(1, h + 1)
    k = np.ceil(steps / 12).astype(int)
    mean_log = ly[len(ly) - 12 * k + steps - 1]
    diffs = ly[12:] - ly[:-12]
    diffs = diffs - diffs.mean()
    q_lo, q_hi = np.quantile(diffs, [config.INTERVAL[0], config.INTERVAL[1]])
    return _frame(idx, np.expm1(mean_log), np.expm1(mean_log + q_lo * np.sqrt(k)),
                  np.expm1(mean_log + q_hi * np.sqrt(k)))


def sarima(y: pd.Series, h: int) -> pd.DataFrame:
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    ly = np.log1p(y)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = SARIMAX(ly, order=(0, 1, 1), seasonal_order=(0, 1, 1, 12),
                      enforce_stationarity=False, enforce_invertibility=False).fit(disp=False)
        fc = res.get_forecast(h)
    ci = fc.conf_int(alpha=ALPHA).to_numpy()
    idx = _future_index(y.index[-1], h)
    return _frame(idx, np.expm1(fc.predicted_mean.to_numpy()), np.expm1(ci[:, 0]), np.expm1(ci[:, 1]))


def prophet(y: pd.Series, h: int) -> pd.DataFrame:
    from prophet import Prophet

    df = pd.DataFrame({"ds": y.index, "y": np.log1p(y.to_numpy())})
    m = Prophet(yearly_seasonality=True, weekly_seasonality=False, daily_seasonality=False,
                interval_width=1 - ALPHA, changepoint_prior_scale=0.05, uncertainty_samples=500)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m.fit(df)
    fut = pd.DataFrame({"ds": _future_index(y.index[-1], h)})
    fc = m.predict(fut)
    return _frame(fut["ds"], np.expm1(fc["yhat"].to_numpy()), np.expm1(fc["yhat_lower"].to_numpy()),
                  np.expm1(fc["yhat_upper"].to_numpy()))


# --------------------------------------------------------------------------------------
# Global LightGBM model (direct multi-horizon)
# --------------------------------------------------------------------------------------

def _origin_features(ly: np.ndarray, t: int) -> dict:
    """Features known at origin index ``t`` (last observed month) of one log series."""
    level = np.log1p(np.mean(np.expm1(ly[t - 11:t + 1])))
    feats = {f"lag_{j}": ly[t - j] - level for j in range(N_LAGS)}
    prev_level = np.log1p(np.mean(np.expm1(ly[t - 23:t - 11])))
    feats["yoy_growth"] = level - prev_level
    feats["mean_3"] = np.log1p(np.mean(np.expm1(ly[t - 2:t + 1]))) - level
    feats["volatility"] = float(np.std(np.diff(ly[t - 11:t + 1])))
    return level, feats


def make_samples(wide: pd.DataFrame, last_target: int, horizons: int, origins=None) -> pd.DataFrame:
    """Training/prediction rows: one per (series, origin, horizon).

    ``last_target`` is the last month index whose value may be used as a label; pass
    ``origins`` to build prediction rows (labels then may be missing).
    """
    rows = []
    months = wide.index
    for sid, code in enumerate(wide.columns):
        ly = np.log1p(wide[code].to_numpy())
        os_ = origins if origins is not None else range(23, last_target)
        for t in os_:
            level, feats = _origin_features(ly, t)
            for h in range(1, horizons + 1):
                target_idx = t + h
                if origins is None and target_idx > last_target:
                    break
                target_month = months[t] + pd.DateOffset(months=h)
                seas = target_idx - 12 * int(np.ceil(h / 12))
                row = {"series": sid, "code": code, "origin_idx": t, "h": h,
                       "target_month_num": target_month.month, "seasonal_lag": ly[seas] - level,
                       "level": level, "target_month": target_month, **feats}
                row["y"] = (ly[target_idx] - level) if target_idx < len(ly) else np.nan
                rows.append(row)
    return pd.DataFrame(rows)


FEATURES = (["series", "h", "target_month_num", "seasonal_lag", "yoy_growth", "mean_3",
             "volatility"] + [f"lag_{j}" for j in range(N_LAGS)])


LGBM_PARAMS = dict(n_estimators=600, learning_rate=0.03, num_leaves=31, min_child_samples=30,
                   subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0)
# The median (L1) objective on the log ratio was more robust to the migration and reform
# shocks than squared error (see docs/notes/04_workload_model.md).
POINT_OBJECTIVE = "l1"


def _lgbm(objective: str, alpha: float | None = None) -> LGBMRegressor:
    kw = dict(LGBM_PARAMS, random_state=config.SEED, verbose=-1, n_jobs=2)
    if objective == "quantile":
        return LGBMRegressor(objective="quantile", alpha=alpha, **kw)
    return LGBMRegressor(objective=objective, **kw)


def _fit_set(samples: pd.DataFrame):
    X = samples[FEATURES].copy()
    X["series"] = X["series"].astype("category")
    models = {"mean": _lgbm(POINT_OBJECTIVE), "lo": _lgbm("quantile", config.INTERVAL[0]),
              "hi": _lgbm("quantile", config.INTERVAL[1])}
    for m in models.values():
        m.fit(X, samples["y"], categorical_feature=["series"])
    return models


def _predict_set(models, rows: pd.DataFrame) -> pd.DataFrame:
    X = rows[FEATURES].copy()
    X["series"] = pd.Categorical(X["series"], categories=range(int(rows["series"].max()) + 1))
    out = rows[["code", "h", "target_month", "level"]].copy()
    for k, m in models.items():
        out[k] = m.predict(X)
    out["lo"] = np.minimum(out["lo"], out["mean"])
    out["hi"] = np.maximum(out["hi"], out["mean"])
    return out


def _h_bucket(h):
    return np.select([h <= 3, h <= 6], ["1-3", "4-6"], "7+")


def lightgbm_forecast(wide: pd.DataFrame, origin_idx: int, h: int) -> tuple[pd.DataFrame, dict]:
    """Forecast all series from ``origin_idx`` with conformalised quantile intervals.

    Conformal step (CQR): an inner model trained on labels up to ``origin_idx - 12`` predicts
    the twelve months up to the origin; the conformity score max(lo - y, y - hi) per horizon
    bucket gives the margin that is added to the final model's quantiles.
    """
    inner_last = origin_idx - 12
    inner = _fit_set(make_samples(wide, inner_last, h))
    calib_rows = make_samples(wide, origin_idx, min(h, 12), origins=range(inner_last, origin_idx))
    calib_rows = calib_rows[calib_rows["origin_idx"] + calib_rows["h"] <= origin_idx]
    cp = _predict_set(inner, calib_rows)
    y = calib_rows["y"].to_numpy()
    scores = np.maximum(cp["lo"] - y, y - cp["hi"])
    buckets = _h_bucket(calib_rows["h"].to_numpy())
    margins = {b: conformal_margin(scores[buckets == b], ALPHA) for b in ("1-3", "4-6", "7+")}

    final = _fit_set(make_samples(wide, origin_idx, h))
    pred = _predict_set(final, make_samples(wide, origin_idx, h, origins=[origin_idx]))
    margin = pd.Series(_h_bucket(pred["h"].to_numpy())).map(margins).to_numpy()
    pred["mean_v"] = np.expm1(pred["level"] + pred["mean"])
    pred["p10_v"] = np.expm1(pred["level"] + pred["lo"] - margin)
    pred["p90_v"] = np.expm1(pred["level"] + pred["hi"] + margin)
    pred["p10_raw"] = np.expm1(pred["level"] + pred["lo"])
    pred["p90_raw"] = np.expm1(pred["level"] + pred["hi"])
    out = pred.rename(columns={"target_month": "month"})[
        ["code", "month", "h", "mean_v", "p10_v", "p90_v", "p10_raw", "p90_raw"]]
    out.columns = ["code", "month", "h", "mean", "p10", "p90", "p10_uncalibrated", "p90_uncalibrated"]
    return out, {"conformal_margins_log": margins, "final_models": final}


def combine(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """Equal-weight ensemble: average of point forecasts and of quantiles (Vincentisation)."""
    keys = ["code", "month", "h"]
    cat = pd.concat([f[keys + ["mean", "p10", "p90"]] for f in frames])
    return cat.groupby(keys, as_index=False)[["mean", "p10", "p90"]].mean()


def forecast_all(model: str, wide: pd.DataFrame, origin: pd.Timestamp, h: int) -> pd.DataFrame:
    """Long table code, month, h, mean, p10, p90 for one model and origin (last observed month)."""
    if model == "ensemble":
        return combine([forecast_all(m, wide, origin, h) for m in ENSEMBLE_MEMBERS])
    origin_idx = int(np.where(wide.index == origin)[0][0])
    if model == "lightgbm":
        return lightgbm_forecast(wide, origin_idx, h)[0]
    fn = {"seasonal_naive": seasonal_naive, "sarima": sarima, "prophet": prophet}[model]
    frames = []
    for code in wide.columns:
        y = wide[code].iloc[:origin_idx + 1]
        f = fn(y, h)
        f = f.rename_axis("month").reset_index()
        f["code"], f["h"] = code, np.arange(1, h + 1)
        frames.append(f)
    return pd.concat(frames, ignore_index=True)
