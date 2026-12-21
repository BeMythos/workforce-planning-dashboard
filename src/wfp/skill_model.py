"""Skill-shortage forecasting.

There is no history of "skill shortage" events to learn from directly, so the forecast is
built bottom-up: the skill inventory (who holds which skill at which level) is combined
with each holder's individual exit risk from the exit model (Random Forest / LightGBM).
A Monte Carlo simulation then yields, per skill and year, the distribution of qualified
holders and the probability that fewer qualified staff remain than posts require them.

Two replacement assumptions are reported:
* ``no_replacement``   knowledge-loss view: how many of today's holders are still here
* ``with_replacement`` a successor on a post that requires the skill becomes qualified after
                       time-to-fill plus the post's onboarding period
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config, data
from .gap import time_to_fill_samples
from .uncertainty import Scenario, interval, simulate_exits

# A skill counts as short when qualified holders cover less than this share of the posts
# that require it. Today most skills sit between 0.85 and 0.95 because of vacancies and
# staff still in onboarding, so "fewer holders than posts" would flag every skill.
SHORTAGE_COVERAGE = 0.85


def skill_inventory(date) -> pd.DataFrame:
    """Qualified holders per skill at ``date``: proficiency >= the lowest level any post requires."""
    req = data.load_table("position_skill_requirements")
    min_level = req.groupby("skill_id")["required_level"].min().rename("min_required_level")
    es = data.load_table("employee_skills")
    es = es[es["acquired_date"] <= pd.Timestamp(date)].merge(min_level, on="skill_id", how="left")
    es["min_required_level"] = es["min_required_level"].fillna(2)
    return es[es["proficiency_level"] >= es["min_required_level"]]


def holder_matrix(base: pd.DataFrame, date) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """Skills table and two (n_skills, n_persons) masks: holds the skill / post requires it."""
    skills = data.load_table("skills")[["skill_id", "code", "name", "category", "is_critical"]]
    inv = skill_inventory(date)
    req = data.load_table("position_skill_requirements")
    pid = {e: i for i, e in enumerate(base["employee_id"])}
    sid = {s: i for i, s in enumerate(skills["skill_id"])}
    holds = np.zeros((len(skills), len(base)), bool)
    inv = inv[inv["employee_id"].isin(pid)]
    holds[inv["skill_id"].map(sid).to_numpy(), inv["employee_id"].map(pid).to_numpy()] = True
    post_req = np.zeros_like(holds)
    r = req.merge(base[["employee_id", "position_id"]], on="position_id")
    post_req[r["skill_id"].map(sid).to_numpy(), r["employee_id"].map(pid).to_numpy()] = True
    return skills, holds, post_req


def simulate_holders(base: pd.DataFrame, hazards: np.ndarray, holds: np.ndarray,
                     post_req: np.ndarray, scenario: Scenario, n_sims: int = config.N_SIMULATIONS,
                     seed: int = config.SEED) -> dict[str, np.ndarray]:
    """Qualified holders per simulation, skill and year end: arrays (n_sims, n_skills, n_years)."""
    n_years = hazards.shape[1]
    year_idx, _ = simulate_exits(hazards[:, :, 1], hazards[:, :, 2], n_sims=n_sims, seed=seed,
                                 scenario=scenario)
    rng = np.random.default_rng(seed + 3)
    exit_month = year_idx * 12 + rng.integers(0, 12, size=year_idx.shape)   # months from origin
    ttf = time_to_fill_samples()
    org = base["org_unit"].to_numpy()
    delay = np.zeros_like(exit_month, dtype=float)
    for unit in data.ORG_UNITS:
        sel = org == unit
        pool = ttf[unit] if len(ttf[unit]) else np.array([6.0])
        delay[:, sel] = rng.choice(pool, size=(n_sims, sel.sum()))
    competent_at = exit_month + delay + scenario.extra_time_to_fill_months + \
        base["training_months"].fillna(6).to_numpy()[None, :]
    refill = (base["kw_flag"].fillna(0).to_numpy() == 0)[None, :]

    year_end = 12 * (np.arange(n_years) + 1)                                 # months from origin
    present = exit_month[:, :, None] >= year_end[None, None, :]              # (sims, persons, years)
    successor = (~present) & refill[:, :, None] & (competent_at[:, :, None] <= year_end[None, None, :])
    h = holds.astype(np.int32)
    no_rep = np.einsum("kp,spy->sky", h, present.astype(np.int32))
    succ = np.einsum("kp,spy->sky", (holds & post_req).astype(np.int32), successor.astype(np.int32))
    return {"no_replacement": no_rep, "with_replacement": no_rep + succ}


def summarise(skills: pd.DataFrame, holds: np.ndarray, sims: dict, demand: pd.DataFrame,
              base: pd.DataFrame, scenario: str, first_year: int) -> pd.DataFrame:
    skills = skills.merge(demand, on="skill_id", how="left").fillna({"required_posts": 0})
    age = base["age"].to_numpy()
    rows = []
    for i, s in skills.reset_index(drop=True).iterrows():
        h = holds[i]
        current = int(h.sum())
        base_info = {
            "scenario": scenario, "skill_id": int(s["skill_id"]), "code": s["code"],
            "name": s["name"], "category": s["category"], "is_critical": int(s["is_critical"]),
            "required_posts": int(s["required_posts"]), "current_holders": current,
            "current_coverage_ratio": round(current / s["required_posts"], 3) if s["required_posts"] else None,
            "holders_55_plus": int((h & (age >= 55)).sum()),
            "mean_holder_age": round(float(age[h].mean()), 1) if current else None,
        }
        for mode, arr in sims.items():
            iv = interval(arr[:, i, :])
            for k in range(arr.shape[2]):
                x = arr[:, i, k]
                need = s["required_posts"]
                rows.append({**base_info, "mode": mode, "year": first_year + k,
                             **{f"holders_{q}": round(float(v[k]), 2) for q, v in iv.items()},
                             "coverage_ratio_p50": round(float(np.median(x) / need), 3) if need else None,
                "p_shortage": round(float((x < SHORTAGE_COVERAGE * need).mean()), 3) if need else 0.0,
                             "p_at_most_one_holder": round(float((x <= 1).mean()), 3)})
    return pd.DataFrame(rows)


def risk_ranking(summary: pd.DataFrame, horizon_year: int) -> pd.DataFrame:
    """One row per skill: shortage probability and knowledge loss by ``horizon_year``."""
    s = summary[(summary["scenario"] == "baseline") & (summary["year"] == horizon_year)]
    wr = s[s["mode"] == "with_replacement"].set_index("code")
    nr = s[s["mode"] == "no_replacement"].set_index("code")
    out = wr[["name", "category", "is_critical", "required_posts", "current_holders",
              "current_coverage_ratio", "holders_55_plus", "mean_holder_age",
              "coverage_ratio_p50"]].copy()
    out["p_shortage"] = wr["p_shortage"]
    out["expected_holders_with_replacement"] = wr["holders_mean"]
    out["expected_holders_of_today_remaining"] = nr["holders_mean"]
    out["knowledge_loss_share"] = (1 - nr["holders_mean"] / out["current_holders"].clip(lower=1)).round(3)
    out["risk_level"] = np.select(
        [(out["p_shortage"] >= 0.5) | ((out["is_critical"] == 1) & (out["knowledge_loss_share"] >= 0.5)),
         (out["p_shortage"] >= 0.2) | (out["knowledge_loss_share"] >= 0.35)],
        ["high", "medium"], "low")
    return out.reset_index().sort_values(["p_shortage", "knowledge_loss_share"], ascending=False)
