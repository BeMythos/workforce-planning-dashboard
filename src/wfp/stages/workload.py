"""Stage 2: workload forecasting (backtest, model choice, final forecast) and staffing gap."""

from __future__ import annotations

import json
import time

import numpy as np
import pandas as pd

from .. import config, data, gap, plots, workload_model as wm
from ..evaluation import mase
from ..uncertainty import SCENARIOS, coverage



def _log(msg: str) -> None:
    print(f"[workload] {msg}", flush=True)


def _office_demand(fc: pd.DataFrame, cases: pd.DataFrame, cols=("mean", "p10", "p90")) -> pd.DataFrame:
    """FTE demand per office: cases x standard minutes / productive minutes per FTE-month.

    Case-type quantiles are summed (comonotonic assumption): conservative, because it treats
    all case types of an office as perfectly correlated.
    """
    minutes = float(data.planning_parameters()["productive_minutes_per_fte_month"])
    meta = cases.drop_duplicates("code")[["code", "org_unit_id", "standard_minutes_per_case"]]
    f = fc.merge(meta, on="code")
    for c in cols:
        f[c] = f[c] * f["standard_minutes_per_case"] / minutes
    keys = [k for k in ("model", "origin", "month", "h") if k in f.columns]
    return f.groupby(keys + ["org_unit_id"], as_index=False)[list(cols)].sum()


def backtest(wide: pd.DataFrame, cases: pd.DataFrame) -> pd.DataFrame:
    frames = []
    for origin in config.BACKTEST_ORIGINS:
        o = pd.Timestamp(origin)
        done = {}
        for model in wm.MODELS:
            t = time.time()
            if model == "ensemble":
                f = wm.combine([done[m] for m in wm.ENSEMBLE_MEMBERS])
            else:
                f = wm.forecast_all(model, wide, o, config.BACKTEST_HORIZON)
            done[model] = f
            frames.append(f.assign(model=model, origin=o))
            _log(f"backtest {origin} {model}: {time.time() - t:.1f} s")
    bt = pd.concat(frames, ignore_index=True)
    actual = wide.stack().rename("actual").reset_index().rename(columns={"level_1": "code"})
    bt = bt.merge(actual, on=["month", "code"], how="left").dropna(subset=["actual"])
    return bt


def backtest_metrics(bt: pd.DataFrame, wide: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (model, origin, code), g in bt.groupby(["model", "origin", "code"]):
        hist = wide[code][wide.index <= origin].to_numpy()
        scale = np.mean(np.abs(hist[12:] - hist[:-12]))
        rows.append({"model": model, "origin": origin, "code": code,
                     "mase": mase(g["actual"], g["mean"], scale),
                     "abs_err": float(np.abs(g["mean"] - g["actual"]).sum()),
                     "actual_sum": float(g["actual"].sum()),
                     "coverage_80": coverage(g["actual"], g["p10"], g["p90"]),
                     "rel_width": float(((g["p90"] - g["p10"]) / g["actual"].clip(lower=1)).mean())})
    return pd.DataFrame(rows)


def peak_detection(bt: pd.DataFrame, wide: pd.DataFrame, cases: pd.DataFrame,
                   threshold: float = 1.10) -> pd.DataFrame:
    """Can the model flag months whose FTE demand exceeds the pre-origin 12-month mean by 10 %?"""
    off_fc = _office_demand(bt, cases)
    off_act = _office_demand(bt.assign(mean=bt["actual"], p10=bt["actual"], p90=bt["actual"]), cases)
    off = off_fc.merge(off_act[["model", "origin", "month", "org_unit_id", "mean"]],
                       on=["model", "origin", "month", "org_unit_id"], suffixes=("", "_actual"))
    hist = wide.stack().rename("cases").reset_index().rename(columns={"level_1": "code"})
    hist = _office_demand(hist.assign(mean=hist["cases"], p10=0.0, p90=0.0), cases)
    rows = []
    for (model, origin), g in off.groupby(["model", "origin"]):
        ref = hist[(hist["month"] <= origin) & (hist["month"] > origin - pd.DateOffset(months=12))]
        ref = ref.groupby("org_unit_id")["mean"].mean()
        thr = g["org_unit_id"].map(ref) * threshold
        rows.append(pd.DataFrame({"model": model, "origin": origin,
                                  "actual_peak": g["mean_actual"] > thr,
                                  "predicted_peak": g["mean"] > thr,
                                  "p90_peak": g["p90"] > thr}))
    d = pd.concat(rows)
    out = []
    for model, g in d.groupby("model"):
        tp = (g["actual_peak"] & g["predicted_peak"]).sum()
        fp = (~g["actual_peak"] & g["predicted_peak"]).sum()
        fn = (g["actual_peak"] & ~g["predicted_peak"]).sum()
        prec = tp / max(tp + fp, 1)
        rec = tp / max(tp + fn, 1)
        rec90 = (g["actual_peak"] & g["p90_peak"]).sum() / max(g["actual_peak"].sum(), 1)
        out.append({"model": model, "actual_peaks": int(g["actual_peak"].sum()),
                    "office_months": len(g), "precision": prec, "recall": rec,
                    "f1": 2 * prec * rec / max(prec + rec, 1e-9), "recall_using_p90": rec90})
    return pd.DataFrame(out)


def office_history(cases: pd.DataFrame) -> pd.DataFrame:
    minutes = float(data.planning_parameters()["productive_minutes_per_fte_month"])
    c = cases.assign(demand_fte=cases["cases_received"] * cases["standard_minutes_per_case"] / minutes)
    h = c.groupby(["org_unit_id", "month"], as_index=False).agg(
        cases_received=("cases_received", "sum"), cases_closed=("cases_closed", "sum"),
        backlog=("backlog_end_of_month", "sum"), demand_fte=("demand_fte", "sum"))
    cap = data.effective_fte_monthly()
    h = h.merge(cap, on=["org_unit_id", "month"])
    h["utilisation"] = (h["demand_fte"] / h["effective_fte"]).round(3)
    return h


def run(exit_result) -> dict:
    t0 = time.time()
    cases = data.case_series()
    wide = wm.wide_volumes(cases)

    # 1. rolling-origin backtest
    bt = backtest(wide, cases)
    bt.to_csv(config.METRICS_DIR / "workload_backtest_forecasts.csv", index=False)
    m = backtest_metrics(bt, wide)
    m.to_csv(config.METRICS_DIR / "workload_backtest_metrics_by_series.csv", index=False)
    summary = m.groupby("model").agg(mase=("mase", "mean"), coverage_80=("coverage_80", "mean"),
                                     rel_width=("rel_width", "mean")).reset_index()
    wape = m.groupby("model").apply(lambda g: g["abs_err"].sum() / g["actual_sum"].sum(),
                                    include_groups=False).rename("wape")
    summary = summary.merge(wape.reset_index(), on="model")
    by_origin = (m.groupby(["model", "origin"]).apply(
        lambda g: g["abs_err"].sum() / g["actual_sum"].sum(), include_groups=False)
        .rename("wape").reset_index())
    by_origin.to_csv(config.METRICS_DIR / "workload_backtest_wape_by_origin.csv", index=False)
    by_h = bt.assign(ae=(bt["mean"] - bt["actual"]).abs()).groupby(["model", "h"]).apply(
        lambda g: g["ae"].sum() / g["actual"].sum(), include_groups=False).rename("wape").reset_index()
    by_h.to_csv(config.METRICS_DIR / "workload_backtest_wape_by_horizon.csv", index=False)

    # office-level FTE demand accuracy
    off_fc = _office_demand(bt, cases)
    off_act = _office_demand(bt.assign(mean=bt["actual"], p10=bt["actual"], p90=bt["actual"]), cases)
    off = off_fc.merge(off_act[["model", "origin", "month", "org_unit_id", "mean"]],
                       on=["model", "origin", "month", "org_unit_id"], suffixes=("", "_actual"))
    off_summary = off.groupby("model").apply(lambda g: pd.Series({
        "office_fte_wape": float((g["mean"] - g["mean_actual"]).abs().sum() / g["mean_actual"].sum()),
        "office_fte_coverage_80": coverage(g["mean_actual"], g["p10"], g["p90"])}),
        include_groups=False).reset_index()
    summary = summary.merge(off_summary, on="model")
    peaks = peak_detection(bt, wide, cases)
    summary = summary.merge(peaks, on="model")
    summary.to_csv(config.METRICS_DIR / "workload_backtest_summary.csv", index=False)
    chosen = summary.sort_values("wape")["model"].iloc[0]
    _log(f"backtest summary:\n{summary.round(3).to_string()}\nchosen: {chosen}")

    plots.grouped_bars(summary.set_index("model").loc[["seasonal_naive", "sarima", "prophet", "lightgbm", "ensemble"], ["wape", "coverage_80"]].T
                       .rename(index={"wape": "WAPE", "coverage_80": "80 % interval coverage"}),
                       "workload_model_comparison", "Case volume forecasts, rolling-origin backtest",
                       "Value")
    _plot_backtest_example(bt, wide, chosen)

    # 2. final forecast from the snapshot month with every model (dashboard can compare)
    last = wide.index[-1]
    finals, done = [], {}
    for model in wm.MODELS:
        if model == "ensemble":
            f = wm.combine([done[m] for m in wm.ENSEMBLE_MEMBERS])
        else:
            f = wm.forecast_all(model, wide, last, config.WORKLOAD_HORIZON)
        done[model] = f
        finals.append(f.assign(model=model))
    final = pd.concat(finals, ignore_index=True)
    final["chosen"] = final["model"] == chosen
    final.round(1).to_csv(config.OUTPUT_DIR / "workload_forecast_case_types.csv", index=False)
    office_fc = _office_demand(final[final["model"] == chosen].drop(columns="model"), cases)
    office_fc.round(2).to_csv(config.OUTPUT_DIR / "workload_forecast_offices.csv", index=False)
    hist = office_history(cases)
    hist.to_csv(config.OUTPUT_DIR / "workload_history_offices.csv", index=False)

    # 3. staffing gap per scenario
    months = pd.DatetimeIndex(sorted(office_fc["month"].unique()))
    gaps, totals = [], []
    for sc in SCENARIOS:
        cap = gap.simulate_capacity(exit_result.base, exit_result.hazards, months, sc)
        dem = gap.demand_samples(office_fc, n_sims=1000, scenario=sc)
        gaps.append(gap.gap_table(cap, dem, months, sc.name))
        totals.append(gap.gap_table(gap.add_total(cap), gap.add_total(dem), months, sc.name, ("all",)))
    pd.concat(totals, ignore_index=True).to_csv(config.OUTPUT_DIR / "capacity_gap_total.csv", index=False)
    gap_df = pd.concat(gaps, ignore_index=True)
    gap_df.to_csv(config.OUTPUT_DIR / "capacity_gap_forecast.csv", index=False)
    _plot_gap(gap_df, hist)

    metrics = {"chosen_model": chosen, "summary": summary.to_dict(orient="records"),
               "wape_by_origin": by_origin.to_dict(orient="records"),
               "overload_threshold": gap.OVERLOAD_THRESHOLD,
               "runtime_s": round(time.time() - t0, 1)}
    (config.METRICS_DIR / "workload_metrics.json").write_text(json.dumps(metrics, indent=2, default=str))
    _log(f"done in {metrics['runtime_s']} s")
    return metrics


def _plot_backtest_example(bt, wide, chosen):
    import matplotlib.pyplot as plt

    codes = ["RESIDENCE_PERMITS", "HOUSING_BENEFIT", "ID_DOCUMENTS"]
    fig, axes = plt.subplots(len(codes), 1, figsize=(8, 7.5), sharex=True)
    for ax, code in zip(axes, codes):
        y = wide[code][wide.index >= "2020-01-01"]
        ax.plot(y.index, y.values, color=plots.TEXT, lw=1.2, label="Actual")
        for i, origin in enumerate(config.BACKTEST_ORIGINS):
            g = bt[(bt["model"] == chosen) & (bt["code"] == code) & (bt["origin"] == origin)]
            ax.fill_between(g["month"], g["p10"], g["p90"], color=plots.BLUE, alpha=0.18, lw=0,
                            label="80 % interval" if i == 0 else None)
            ax.plot(g["month"], g["mean"], color=plots.BLUE, label="Forecast" if i == 0 else None)
        ax.set_title(code.replace("_", " ").capitalize(), loc="left")
        ax.set_ylabel("Cases / month")
    axes[0].legend(loc="upper left", ncols=3)
    fig.suptitle(f"Rolling-origin backtest, {plots.MODEL_LABELS.get(chosen, chosen)} (12-month horizon)",
                 fontweight="bold")
    plots.save(fig, "workload_backtest_examples")


def _plot_gap(gap_df, hist):
    import matplotlib.pyplot as plt

    names = data.load_table("org_units").set_index("org_unit_id")["name_en"].to_dict()
    g = gap_df[gap_df["scenario"] == "baseline"].copy()
    g["month"] = pd.to_datetime(g["month"])
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.5), sharex=True)
    for ax, unit in zip(axes.ravel(), data.ORG_UNITS):
        h = hist[(hist["org_unit_id"] == unit) & (hist["month"] >= "2023-01-01")]
        d = g[g["org_unit_id"] == unit]
        ax.plot(h["month"], h["demand_fte"], color=plots.TEXT, lw=1.2, label="Demand (actual)")
        ax.plot(h["month"], h["effective_fte"], color=plots.GREY, lw=1.2, label="Capacity (actual)")
        plots.fan_chart(ax, d["month"], d["demand_fte_p50"], d["demand_fte_p10"], d["demand_fte_p90"],
                        color=plots.BLUE, label="Demand forecast")
        ax.fill_between(d["month"], d["capacity_fte_p10"], d["capacity_fte_p90"], color=plots.ORANGE,
                        alpha=0.18, lw=0)
        ax.plot(d["month"], d["capacity_fte_p50"], color=plots.ORANGE, label="Capacity projection")
        ax.set_title(f"{unit} {names[unit]}", loc="left", fontsize=9.5)
        ax.set_ylabel("FTE")
        ax.tick_params(axis="x", labelrotation=30)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncols=6, fontsize=8.5)
    fig.suptitle("FTE demand vs. effective capacity per office (baseline scenario, 80 % intervals)",
                 fontweight="bold")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(config.FIGURE_DIR / "capacity_gap_offices.png", dpi=200, facecolor="white")
    plt.close(fig)
