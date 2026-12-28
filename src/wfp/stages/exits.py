"""Stage 1: retirement and attrition models (tuning, evaluation, fairness, SHAP, forecast)."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass

import joblib
import numpy as np
import pandas as pd

from .. import config, data, evaluation as ev, exit_model as em, explain, plots
from ..uncertainty import SCENARIOS, interval, simulate_exits


@dataclass
class ExitStageResult:
    chosen_model: str
    final_model: object
    features: list[str]
    base: pd.DataFrame            # current staff with features at the forecast origin
    hazards: np.ndarray           # (n_persons, n_years, 3)
    metrics: dict


def _log(msg: str) -> None:
    print(f"[exits] {msg}", flush=True)


def multi_year_backtest(models: dict, panel: pd.DataFrame, features: list[str],
                        origin_year: int = 2023, n_years: int = 3) -> pd.DataFrame:
    """Forecast exits of the staff active at ``origin_year``-01-01 over ``n_years`` years.

    Only years before the origin are used for training, so this mimics a planning round
    in January 2023 and checks the forecast distribution against what actually happened.
    """
    base = panel[panel["year"] == origin_year].reset_index(drop=True)
    exit_year = base["exit_date"].dt.year
    rows = []
    for name, model in models.items():
        hz = em.hazard_curves(model, base, features, n_years)
        year_idx, kind = simulate_exits(hz[:, :, 1], hz[:, :, 2])
        for k in range(n_years):
            year = origin_year + k
            for org in data.ORG_UNITS + ("all",):
                m = np.ones(len(base), bool) if org == "all" else (base["org_unit"] == org).to_numpy()
                for c, cname in ((1, "retirement"), (2, "other_exit")):
                    if name in em.RULE_MODELS and c == 2:
                        continue
                    sims = ((year_idx[:, m] == k) & (kind[:, m] == c)).sum(axis=1)
                    reasons = config.RETIREMENT_REASONS
                    is_c = base["exit_reason"].isin(reasons) if c == 1 else (
                        base["exit_reason"].notna() & ~base["exit_reason"].isin(reasons))
                    actual = int(((exit_year == year) & is_c & m).sum())
                    iv = interval(sims)
                    rows.append({"model": name, "year": year, "org_unit": str(org), "kind": cname,
                                 "actual": actual, **{k_: float(v) for k_, v in iv.items()}})
    return pd.DataFrame(rows)


def run(verbose: bool = True) -> ExitStageResult:
    t0 = time.time()
    panel = data.person_year_panel()
    # Production models do not see gender (fairness through unawareness); a model with
    # gender is only trained for the fairness comparison below.
    features = data.feature_columns(include_sensitive=False)
    train = panel[panel["year"] < min(config.EXIT_TEST_YEARS)]
    test = panel[panel["year"].isin(config.EXIT_TEST_YEARS)]
    _log(f"panel {panel.shape}, train {len(train)}, test {len(test)}")

    # 1. tuning with expanding-window CV inside the training years
    tuning, fitted = {}, {}
    for name in em.ML_MODELS:
        tu = em.tune(name, train, features)
        tuning[name] = tu
        tu.table.assign(model=name).to_csv(config.METRICS_DIR / f"exit_tuning_{name}.csv", index=False)
        fitted[name] = em.make_model(name, features, **tu.best_params).fit(train[features], train["y"])
        _log(f"tuned {name}: {tu.best_params} cv_log_loss={tu.table['cv_log_loss'].iloc[0]:.4f}")
    # model selection on the CV score, not on the test set
    chosen = min(em.ML_MODELS, key=lambda n: tuning[n].table["cv_log_loss"].iloc[0])
    _log(f"chosen model: {chosen}")

    # 2. test-set metrics
    y_test = test["y"].to_numpy()
    probas = {n: em.predict_proba(m, test[features]) for n, m in fitted.items()}
    probas.update({r: em.rule_based_proba(test, r) for r in em.RULE_MODELS})
    test_metrics = pd.DataFrame({n: ev.classification_metrics(y_test, p) for n, p in probas.items()}).T
    test_metrics.index.name = "model"
    test_metrics.to_csv(config.METRICS_DIR / "exit_test_metrics.csv")

    cal = {n: ev.calibration_table((y_test == 1).astype(int), probas[n][:, 1])
           for n in ("logit", "random_forest", "lightgbm")}
    pd.concat([t.assign(model=n) for n, t in cal.items()]).to_csv(
        config.METRICS_DIR / "exit_calibration_retirement.csv", index=False)
    plots.calibration_plot(cal, "exit_calibration_retirement",
                           "Retirement within 12 months: calibration (test 2023-2025)")
    plots.grouped_bars(
        test_metrics.loc[[*em.RULE_MODELS, "logit", "random_forest", "lightgbm"],
                         ["retirement_roc_auc", "retirement_pr_auc"]].T.rename(
            index={"retirement_roc_auc": "ROC-AUC", "retirement_pr_auc": "PR-AUC"}),
        "exit_model_comparison", "Retirement within 12 months (test 2023-2025)", "Score")

    # 3. multi-year backtest from January 2023 with Monte Carlo intervals
    bt_models = {**{r: r for r in em.RULE_MODELS}, **fitted}
    bt = multi_year_backtest(bt_models, panel[panel["year"] <= 2025], features)
    bt.to_csv(config.METRICS_DIR / "exit_backtest_2023.csv", index=False)
    cells = bt[bt["org_unit"] != "all"]
    bt_summary = (cells.assign(abs_err=(cells["mean"] - cells["actual"]).abs(),
                               covered=(cells["actual"] >= cells["p10"]) & (cells["actual"] <= cells["p90"]))
                  .groupby(["model", "kind"]).agg(mae_per_unit_year=("abs_err", "mean"),
                                                  coverage_80=("covered", "mean"),
                                                  cells=("covered", "size")).reset_index())
    totals = bt[bt["org_unit"] == "all"].groupby(["model", "kind"]).agg(
        actual_total=("actual", "sum"), forecast_total=("mean", "sum")).reset_index()
    bt_summary = bt_summary.merge(totals, on=["model", "kind"])
    bt_summary.to_csv(config.METRICS_DIR / "exit_backtest_summary.csv", index=False)

    # 4. fairness check for the chosen model, with and without the gender feature
    features_g = data.feature_columns(include_sensitive=True)
    model_g = em.make_model(chosen, features_g, **tuning[chosen].best_params).fit(
        train[features_g], train["y"])
    fair_rows = []
    for variant, m, f in (("without_gender", fitted[chosen], features),
                          ("with_gender", model_g, features_g)):
        p = em.predict_proba(m, test[f])
        df = test.assign(p_retire=p[:, 1], p_other=p[:, 2], y_retire=(test["y"] == 1).astype(int),
                         y_other=(test["y"] == 2).astype(int),
                         status=test["employment_status"], gender=test["gender"],
                         contract=np.where(test["part_time"] == 1, "part_time", "full_time"))
        for g in ("gender", "status", "contract"):
            for target, yc, pc, thr in (("retirement", "y_retire", "p_retire", 0.5),
                                        ("other_exit", "y_other", "p_other", 0.1)):
                fair_rows.append(ev.group_fairness(df, g, yc, pc, thr).assign(
                    variant=variant, target=target, threshold=thr))
    fairness = pd.concat(fair_rows, ignore_index=True)
    fairness.to_csv(config.METRICS_DIR / "exit_fairness.csv", index=False)
    g_metrics = ev.classification_metrics(y_test, em.predict_proba(model_g, test[features_g]))

    # 5. explainability (SHAP) for the chosen model on the test set
    shap_imp = explain.shap_importance(fitted[chosen], test[features], "exit", chosen)

    # 6. final model on all years, hazard curves for the current staff, scenarios
    final = em.make_model(chosen, features, **tuning[chosen].best_params).fit(panel[features], panel["y"])
    config.MODEL_DIR.mkdir(exist_ok=True, parents=True)
    joblib.dump(final, config.MODEL_DIR / f"exit_{chosen}.joblib")
    origin = pd.Timestamp(f"{config.FORECAST_FIRST_YEAR}-01-01")
    base = em.forecast_base(origin)
    hazards = em.hazard_curves(final, base, features, config.FORECAST_YEARS)
    rule_hz = em.hazard_curves("rule_based", base, features, config.FORECAST_YEARS)
    write_forecasts(base, hazards, rule_hz)

    metrics = {
        "chosen_model": chosen,
        "best_params": {n: t.best_params for n, t in tuning.items()},
        "cv_log_loss": {n: float(t.table["cv_log_loss"].iloc[0]) for n, t in tuning.items()},
        "test": test_metrics.reset_index().to_dict(orient="records"),
        "test_with_gender": g_metrics,
        "backtest_summary": bt_summary.to_dict(orient="records"),
        "shap_top": shap_imp.head(8).to_dict(orient="records"),
        "n_train": int(len(train)), "n_test": int(len(test)),
        "runtime_s": round(time.time() - t0, 1),
    }
    (config.METRICS_DIR / "exit_metrics.json").write_text(json.dumps(metrics, indent=2, default=float))
    _log(f"done in {metrics['runtime_s']} s")
    return ExitStageResult(chosen, final, features, base, hazards, metrics)


def write_forecasts(base: pd.DataFrame, hazards: np.ndarray, rule_hz: np.ndarray) -> None:
    years = np.arange(config.FORECAST_FIRST_YEAR, config.FORECAST_FIRST_YEAR + config.FORECAST_YEARS)
    org = base["org_unit"].to_numpy()
    fte = base["fte"].to_numpy()
    rows, cumulative = [], []
    for sc in SCENARIOS:
        if sc.retire_factor == 1.0 and sc.other_exit_factor == 1.0 and sc.name != "baseline":
            continue  # scenario does not change exits
        year_idx, kind = simulate_exits(hazards[:, :, 1], hazards[:, :, 2], scenario=sc)
        for unit in data.ORG_UNITS + ("all",):
            m = np.ones(len(base), bool) if unit == "all" else org == unit
            for c, cname in ((1, "retirement"), (2, "other_exit"), (0, "all_exits")):
                of_kind = (kind[:, m] == c) if c else (kind[:, m] > 0)
                for measure, w in (("headcount", None), ("fte", fte[m])):
                    total = np.zeros(len(year_idx))
                    for k, year in enumerate(years):
                        hit = (year_idx[:, m] == k) & of_kind
                        sims = hit.sum(axis=1) if w is None else (hit * w).sum(axis=1)
                        total = total + sims
                        key = {"scenario": sc.name, "method": "ml", "year": int(year),
                               "org_unit": str(unit), "kind": cname, "measure": measure}
                        rows.append({**key, **{k_: round(float(v), 3) for k_, v in interval(sims).items()}})
                        # Quantiles of a multi-year total must come from the simulated totals:
                        # adding up yearly P10/P90 would assume every year is extreme at once.
                        cumulative.append({**key, **{k_: round(float(v), 3)
                                                     for k_, v in interval(total).items()}})
    pd.DataFrame(cumulative).drop(columns="method").rename(columns={"year": "until_year"}).to_csv(
        config.OUTPUT_DIR / "exit_forecast_cumulative.csv", index=False)
    # deterministic rule-based projection for comparison
    retire_year = rule_hz[:, :, 1].argmax(axis=1)
    has = rule_hz[:, :, 1].max(axis=1) > 0
    for k, year in enumerate(years):
        for unit in data.ORG_UNITS + ("all",):
            m = (np.ones(len(base), bool) if unit == "all" else org == unit) & has & (retire_year == k)
            for measure, v in (("headcount", float(m.sum())), ("fte", float(fte[m].sum()))):
                rows.append({"scenario": "baseline", "method": "rule_based", "year": int(year),
                             "org_unit": str(unit), "kind": "retirement", "measure": measure,
                             "mean": v, "p10": v, "p50": v, "p90": v})
    pd.DataFrame(rows).to_csv(config.OUTPUT_DIR / "exit_forecast.csv", index=False)

    # Retirement windows of key and leadership posts for succession planning. No employee id
    # or age is written and probabilities are banded. Each post has one holder, though, so the
    # table can still be linked to a person and needs restricted access.
    year_idx, kind = simulate_exits(hazards[:, :, 1], hazards[:, :, 2])
    p_ret_5 = ((year_idx < 5) & (kind == 1)).mean(axis=0)
    p_exit_5 = (year_idx < 5).mean(axis=0)
    sel = ((base["is_key_position"] == 1) | (base["is_leadership"] == 1)).to_numpy()
    band = lambda p: np.select([p >= 0.6, p >= 0.25], ["high", "medium"], "low")  # noqa: E731
    first_year = np.where((year_idx < config.FORECAST_YEARS).mean(axis=0) >= 0.5,
                          config.FORECAST_FIRST_YEAR + np.quantile(year_idx, 0.25, axis=0).astype(int),
                          np.nan)
    kp = base.loc[sel, ["position_code", "title", "org_unit", "is_key_position", "is_leadership"]].copy()
    kp["retirement_risk_5y"] = band(p_ret_5[sel])
    kp["exit_risk_5y"] = band(p_exit_5[sel])
    kp["likely_from_year"] = first_year[sel]
    kp.sort_values(["retirement_risk_5y", "position_code"]).to_csv(
        config.OUTPUT_DIR / "key_position_risk.csv", index=False)
