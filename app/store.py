"""Loading the pipeline outputs and deriving the figures the pages show."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
OUT, MET, FIG = ROOT / "outputs", ROOT / "reports" / "metrics", ROOT / "reports" / "figures"
DB = ROOT / "data" / "musterstadt_hr.db"
USABILITY_DIR = ROOT / "usability"
ORDER = (10, 32, 33, 34, 50, 63)
EXIT_SCENARIOS = ("baseline", "early_retirement", "labour_shortage")
FIVE_YEAR_END = 2031


@st.cache_data
def load() -> dict:
    d = {
        "exit": pd.read_csv(OUT / "exit_forecast.csv"),
        "exit_cum": pd.read_csv(OUT / "exit_forecast_cumulative.csv"),
        "gap_total": pd.read_csv(OUT / "capacity_gap_total.csv", parse_dates=["month"]),
        "keypos": pd.read_csv(OUT / "key_position_risk.csv"),
        "gap": pd.read_csv(OUT / "capacity_gap_forecast.csv", parse_dates=["month"]),
        "hist": pd.read_csv(OUT / "workload_history_offices.csv", parse_dates=["month"]),
        "cases_fc": pd.read_csv(OUT / "workload_forecast_case_types.csv", parse_dates=["month"]),
        "skills": pd.read_csv(OUT / "skill_forecast.csv"),
        "skill_rank": pd.read_csv(OUT / "skill_risk_ranking.csv"),
        "exit_test": pd.read_csv(MET / "exit_test_metrics.csv"),
        "exit_bt": pd.read_csv(MET / "exit_backtest_summary.csv"),
        "fair": pd.read_csv(MET / "exit_fairness.csv"),
        "wl_bt": pd.read_csv(MET / "workload_backtest_summary.csv"),
        "skill_bt": pd.read_csv(MET / "skill_backtest_summary.csv"),
    }
    with sqlite3.connect(DB) as con:
        d["orgs"] = pd.read_sql("SELECT org_unit_id, code, name_de, name_en FROM org_units", con)
        d["active"] = pd.read_sql(
            "SELECT current_org_unit_id AS org_unit_id, age_at_snapshot AS age, current_fte AS fte "
            "FROM v_active_employees", con)
        d["case_types"] = pd.read_sql("SELECT code, org_unit_id, name FROM case_types", con)
        d["cases_hist"] = pd.read_sql(
            "SELECT ct.code, cv.month, cv.cases_received FROM case_volumes_monthly cv "
            "JOIN case_types ct USING(case_type_id)", con, parse_dates=["month"])
        titles = pd.read_sql("SELECT position_code, title_de FROM positions", con)
    d["keypos"] = d["keypos"].merge(titles, on="position_code", how="left")
    return d


def exit_scenario(scen: str) -> str:
    """Case demand scenarios do not change exits; they use the baseline exit forecast."""
    return scen if scen in EXIT_SCENARIOS else "baseline"


def exits_total(d: dict, scen: str, org_key: str, kind: str, measure: str = "headcount",
                until: int = FIVE_YEAR_END) -> tuple[float, float, float]:
    """Expected total from 2027 to ``until`` and its 80 % interval over the simulation runs."""
    e = d["exit_cum"]
    f = e[(e["scenario"] == exit_scenario(scen)) & (e["org_unit"] == org_key) & (e["kind"] == kind)
          & (e["measure"] == measure) & (e["until_year"] == until)].iloc[0]
    return float(f["mean"]), float(f["p10"]), float(f["p90"])


def office_status(d: dict, scen: str) -> pd.DataFrame:
    """One row per office: retirements to 2031, utilisation, months at risk and a status."""
    rows = []
    for o in ORDER:
        g = d["gap"][(d["gap"]["scenario"] == scen) & (d["gap"]["org_unit_id"] == o)]
        util = float(g[g["month"].dt.year == 2027]["utilisation_p50"].median())
        n_over = int((g["p_overload"] > 0.5).sum())
        ret, _, _ = exits_total(d, scen, str(o), "retirement")
        ex, _, _ = exits_total(d, scen, str(o), "all_exits")
        gap_fte = float(g["gap_fte_p50"].mean())
        status = "crit" if n_over >= 12 else "warn" if n_over >= 3 or util > 0.95 else "ok"
        rows.append({"org_unit_id": o, "retirements": ret, "exits": ex, "utilisation": util,
                     "months_at_risk": n_over, "mean_gap_fte": gap_fte, "status": status})
    return pd.DataFrame(rows)


def skills_view(d: dict, scen: str, mode: str, year: int) -> pd.DataFrame:
    s = d["skills"]
    return s[(s["scenario"] == exit_scenario(scen)) & (s["mode"] == mode) & (s["year"] == year)].copy()


def skill_risk(d: dict, scen: str) -> pd.DataFrame:
    """Risk level per skill for the end of 2031 under the chosen scenario."""
    s = skills_view(d, scen, "with_replacement", FIVE_YEAR_END).set_index("code")
    nr = skills_view(d, scen, "no_replacement", FIVE_YEAR_END).set_index("code")
    loss = 1 - nr["holders_mean"] / s["current_holders"].clip(lower=1)
    high = (s["p_shortage"] >= 0.5) | ((s["is_critical"] == 1) & (loss >= 0.5))
    med = (s["p_shortage"] >= 0.2) | (loss >= 0.35)
    out = s[["name", "category", "is_critical", "required_posts", "current_holders", "holders_p10",
             "holders_p50", "holders_p90", "p_shortage"]].copy()
    out["knowledge_loss"] = loss
    out["risk"] = ["high" if h else "medium" if m else "low" for h, m in zip(high, med)]
    return out.reset_index()
