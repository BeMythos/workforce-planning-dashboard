"""Stage 3: skill-shortage forecast and its backtest."""

from __future__ import annotations

import json
import time

import numpy as np
import pandas as pd

from .. import config, data, exit_model as em, plots, skill_model as sm
from ..uncertainty import SCENARIOS, coverage, interval, simulate_exits


def _log(msg: str) -> None:
    print(f"[skills] {msg}", flush=True)


def backtest(exit_result, origin_year: int = 2023, years: int = 3) -> pd.DataFrame:
    """How many of the skill holders on 1 Jan ``origin_year`` are still employed ``years`` later?

    Compares the Monte Carlo interval of the chosen exit model (trained only on earlier
    years) and the rule-based projection with what actually happened.
    """
    panel = data.person_year_panel()
    features = exit_result.features
    chosen = exit_result.chosen_model
    params = exit_result.metrics["best_params"][chosen]
    train = panel[panel["year"] < origin_year]
    model = em.make_model(chosen, features, **params).fit(train[features], train["y"])
    base = panel[panel["year"] == origin_year].reset_index(drop=True)
    skills, holds, _ = sm.holder_matrix(base, f"{origin_year}-01-01")
    end = pd.Timestamp(f"{origin_year + years}-01-01")
    still = (base["exit_date"].isna() | (base["exit_date"] >= end)).to_numpy()
    rows = []
    for name, m in ((chosen, model), *((r, r) for r in em.RULE_MODELS)):
        hz = em.hazard_curves(m, base, features, years)
        year_idx, _ = simulate_exits(hz[:, :, 1], hz[:, :, 2])
        present = (year_idx >= years).astype(np.int32)        # still employed after `years`
        remaining = present @ holds.T.astype(np.int32)        # (sims, skills)
        iv = interval(remaining)
        for i, s in skills.reset_index(drop=True).iterrows():
            if holds[i].sum() == 0:
                continue
            rows.append({"model": name, "code": s["code"], "holders_at_origin": int(holds[i].sum()),
                         "actual_remaining": int((holds[i] & still).sum()),
                         **{k: float(v[i]) for k, v in iv.items()}})
    return pd.DataFrame(rows)


def run(exit_result) -> dict:
    t0 = time.time()
    base = exit_result.base
    snap = data.snapshot_date()
    skills, holds, post_req = sm.holder_matrix(base, snap)
    demand = data.skill_demand_at(snap)

    frames = []
    for sc in SCENARIOS:
        if sc.name == "demand_surge":
            continue  # case demand does not change the skill inventory
        sims = sm.simulate_holders(base, exit_result.hazards, holds, post_req, skills, sc)
        frames.append(sm.summarise(skills, holds, sims, demand, base, sc.name, config.FORECAST_FIRST_YEAR))
    summary = pd.concat(frames, ignore_index=True)
    summary.to_csv(config.OUTPUT_DIR / "skill_forecast.csv", index=False)
    horizon = config.FORECAST_FIRST_YEAR + 4                   # end of 2031: five-year view
    ranking = sm.risk_ranking(summary, horizon)
    ranking.to_csv(config.OUTPUT_DIR / "skill_risk_ranking.csv", index=False)
    _log(f"top risks by {horizon}:\n{ranking.head(10).to_string()}")

    bt = backtest(exit_result)
    bt.to_csv(config.METRICS_DIR / "skill_backtest_2023_2026.csv", index=False)
    bt_summary = bt.groupby("model").apply(lambda g: pd.Series({
        "skills": len(g),
        "mae": float((g["mean"] - g["actual_remaining"]).abs().mean()),
        "bias": float((g["mean"] - g["actual_remaining"]).mean()),
        "coverage_80": coverage(g["actual_remaining"], g["p10"], g["p90"]),
        "actual_total": int(g["actual_remaining"].sum()), "forecast_total": float(g["mean"].sum()),
    }), include_groups=False).reset_index()
    bt_summary.to_csv(config.METRICS_DIR / "skill_backtest_summary.csv", index=False)
    _log(f"backtest:\n{bt_summary.round(3).to_string()}")
    _plot(ranking, summary)

    metrics = {"horizon_year": horizon, "backtest": bt_summary.to_dict(orient="records"),
               "high_risk_skills": ranking.loc[ranking["risk_level"] == "high", "code"].tolist(),
               "runtime_s": round(time.time() - t0, 1)}
    (config.METRICS_DIR / "skill_metrics.json").write_text(json.dumps(metrics, indent=2, default=float))
    _log(f"done in {metrics['runtime_s']} s")
    return metrics


def _plot(ranking: pd.DataFrame, summary: pd.DataFrame) -> None:
    import matplotlib.pyplot as plt

    r = ranking.sort_values("current_holders")
    r = r[r["required_posts"] > 0].tail(26)
    fig, ax = plt.subplots(figsize=(8, 0.3 * len(r) + 1.5))
    y = np.arange(len(r))
    ax.barh(y + 0.2, r["current_holders"], 0.38, color=plots.GREY, label="Qualified holders today")
    ax.barh(y - 0.2, r["expected_holders_with_replacement"], 0.38, color=plots.BLUE,
            label="Expected end of 2031 (with replacement)")
    ax.scatter(r["required_posts"], y, marker="|", s=160, color=plots.TEXT, zorder=3,
               label="Posts requiring the skill")
    ax.set_yticks(y, r["code"].str.replace("_", " ").str.lower(), fontsize=8)
    ax.grid(axis="y", visible=False)
    ax.set(xlabel="Employees / posts", title="Skill supply vs. demand (baseline scenario)")
    ax.legend(loc="lower right", fontsize=8)
    plots.save(fig, "skill_supply_vs_demand")
