"""Skill-shortage forecasting.

There is no history of "skill shortage" events to learn from directly, so the forecast is
built bottom-up: the skill inventory (who holds which skill at which level) is combined
with each holder's individual exit risk from the exit model (Random Forest / LightGBM).
A Monte Carlo simulation then yields, per skill and year, the distribution of qualified
holders and the probability that fewer qualified staff remain than posts require them.

Two replacement assumptions are reported:
* ``no_replacement``   knowledge-loss view: how many of today's holders are still here
* ``with_replacement`` a successor on a post that requires the skill becomes qualified after
                       time-to-fill plus a learning period. The same holds for vacancies already
                       open today, and staff still learning today qualify when theirs ends
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config, data
from .gap import month_offset, open_vacancies, simulate_vacancy_arrivals, time_to_fill_samples
from .uncertainty import Scenario, interval, simulate_exits

# A skill counts as short when qualified holders cover less than this share of the posts
# that require it. Today most skills sit between 0.85 and 0.95 because of vacancies and
# staff still in onboarding, so "fewer holders than posts" would flag every skill.
SHORTAGE_COVERAGE = 0.85
# Level 2 is reached with the end of onboarding; in the skill table nobody holds level 3 on the
# post's own skill with less than 36 months of experience.
LEVEL_3_MONTHS = 36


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


def min_required_level(skills: pd.DataFrame) -> np.ndarray:
    req = data.load_table("position_skill_requirements")
    return skills["skill_id"].map(req.groupby("skill_id")["required_level"].min()).fillna(2).to_numpy()


def learning_months(training: np.ndarray, level: int) -> np.ndarray:
    return np.maximum(training, LEVEL_3_MONTHS) if level >= 3 else training


def new_staff_exit_rate(max_tenure: float = 5.0) -> float:
    """Observed annual exit probability of staff in their first years (person-year panel)."""
    panel = data.person_year_panel()
    return float((panel.loc[panel["tenure"] < max_tenure, "y"] != config.CLASS_STAY).mean())


def availability(learn, exit_rate: float, time_to_fill: float):
    """Long-run share of time a refilled post has a qualified holder (renewal argument).

    Successors leave as well: each departure costs the time-to-fill plus the learning period.
    """
    return 1.0 / (1.0 + exit_rate * (time_to_fill + learn) / 12)


def simulate_holders(base: pd.DataFrame, hazards: np.ndarray, holds: np.ndarray,
                     post_req: np.ndarray, skills: pd.DataFrame, scenario: Scenario, n_sims: int = config.N_SIMULATIONS,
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
    training = base["training_months"].fillna(6).to_numpy(float)
    arrive = exit_month + delay + scenario.extra_time_to_fill_months
    refill = (base["kw_flag"].fillna(0).to_numpy() == 0)[None, :]

    year_end = 12 * (np.arange(n_years) + 1)                                 # months from origin
    present = exit_month[:, :, None] >= year_end[None, None, :]              # (sims, persons, years)
    h = holds.astype(np.int32)
    no_rep = np.einsum("kp,spy->sky", h, present.astype(np.int32))

    origin = pd.Timestamp(f"{config.FORECAST_FIRST_YEAR}-01-01")
    asg = data.load_table("assignments")
    since = month_offset(base["employee_id"].map(
        asg[asg["end_date"].isna()].set_index("employee_id")["start_date"]), origin)
    vac = open_vacancies()
    vac_arrive = simulate_vacancy_arrivals(vac, origin, n_sims, rng, scenario.extra_time_to_fill_months)
    req = data.load_table("position_skill_requirements")
    with_rep = no_rep.copy()
    exit_rate = new_staff_exit_rate()
    mean_ttf = float(np.mean(np.concatenate(list(ttf.values())))) + scenario.extra_time_to_fill_months
    for i, (sid, level) in enumerate(zip(skills["skill_id"], min_required_level(skills))):
        on_post = post_req[i]
        if not on_post.any():
            continue
        learn = learning_months(training, level)
        # successors of everybody whose post requires the skill
        ok = refill & (arrive + learn[None, :] <= year_end[:, None, None])       # (years, sims, persons)
        new = (ok & ~present.transpose(2, 0, 1))[:, :, on_post].sum(axis=2).T
        # today's staff on such a post who have not reached the level yet
        learner = on_post & ~holds[i]
        ready = (since + learn)[None, None, :] <= year_end[:, None, None]
        with_rep[:, i, :] += (ready & present.transpose(2, 0, 1))[:, :, learner].sum(axis=2).T
        # vacancies already open at the snapshot
        v = vac["position_id"].isin(req.loc[req["skill_id"] == sid, "position_id"]).to_numpy()
        v_learn = learning_months(vac["training_months"].to_numpy(float), level)
        v_ok = vac_arrive + v_learn[None, :] <= year_end[:, None, None]
        new += v_ok[:, :, v].sum(axis=2).T
        # some of the new holders have left again and are being replaced themselves
        with_rep[:, i, :] += rng.binomial(new, availability(learn[on_post].mean(), exit_rate, mean_ttf))
    return {"no_replacement": no_rep, "with_replacement": with_rep}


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
