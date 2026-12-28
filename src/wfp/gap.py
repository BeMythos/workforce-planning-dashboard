"""Staffing gap: forecast FTE demand versus projected effective capacity per office.

Capacity starts from the staff at the snapshot. People still in onboarding become fully
productive when their onboarding ends, and vacancies already open at the snapshot are filled
after the rest of their time-to-fill. Simulated exits (from the exit model) remove the leaver's FTE; the post is refilled after a time-to-fill drawn from the
office's recent vacancies, and the new hire works at reduced productivity during the
post's onboarding period. Posts flagged ``kw`` (abolished when vacated) are not refilled.
Demand comes from the workload forecast. Both are combined per simulation run, so the
probability of overload reflects uncertainty on both sides.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config, data
from .uncertainty import Scenario, interval, simulate_exits

OVERLOAD_THRESHOLD = 1.0   # demand FTE / effective FTE above which an office is overloaded
Z90 = 1.2815515655446004


def time_to_fill_samples() -> dict[int, np.ndarray]:
    """Empirical time-to-fill (months) per office from vacancies filled since 2021."""
    rec = data.load_table("recruitments")
    pos = data.load_table("positions")[["position_id", "org_unit_id"]]
    rec = rec[(rec["status"] == "FILLED") & (rec["vacancy_date"] >= "2021-01-01")].merge(pos, on="position_id")
    ttf = ((rec["filled_date"] - rec["vacancy_date"]).dt.days / 30.44).round()
    return {org: ttf[rec["org_unit_id"] == org].to_numpy() for org in data.ORG_UNITS}


def month_offset(dates, first_month: pd.Timestamp) -> np.ndarray:
    """Whole months between ``first_month`` and each date (negative for the past)."""
    d = pd.DatetimeIndex(pd.to_datetime(dates))
    return ((d.year - first_month.year) * 12 + d.month - first_month.month).to_numpy()


def open_vacancies() -> pd.DataFrame:
    """Posts vacant at the snapshot with office, vacancy date and onboarding months."""
    rec = data.load_table("recruitments")
    pos = data.load_table("positions")[["position_id", "org_unit_id", "training_months"]]
    return (rec.loc[rec["status"] == "OPEN", ["position_id", "vacancy_date"]]
            .merge(pos, on="position_id").reset_index(drop=True))


def simulate_vacancy_arrivals(vac: pd.DataFrame, first_month: pd.Timestamp, n_sims: int,
                              rng: np.random.Generator, extra_months: float = 0.0) -> np.ndarray:
    """Month offset at which each open vacancy is filled, shape (n_sims, n_vacancies).

    Time-to-fill is drawn from the office's past vacancies, given that it already exceeds the
    months the post has been vacant. Posts vacant for longer than any past case are assumed
    to be filled within the next three months.
    """
    pool = time_to_fill_samples()
    start = month_offset(vac["vacancy_date"], first_month)
    out = np.zeros((n_sims, len(vac)))
    for j, (unit, s) in enumerate(zip(vac["org_unit_id"], start)):
        possible = pool[unit][pool[unit] + s >= 0]
        out[:, j] = s + rng.choice(possible, n_sims) if len(possible) else rng.integers(0, 3, n_sims)
    return out + extra_months


def onboarding_end(base: pd.DataFrame) -> pd.Series:
    """End of onboarding on the current post for each person in ``base``."""
    asg = data.load_table("assignments")
    current = asg[asg["end_date"].isna()].set_index("employee_id")["onboarding_end_date"]
    return base["employee_id"].map(current)


def simulate_capacity(base: pd.DataFrame, hazards: np.ndarray, months: pd.DatetimeIndex, scenario: Scenario,
                      n_sims: int = 1000, seed: int = config.SEED) -> dict[int, np.ndarray]:
    """Effective FTE per office and month, shape (n_sims, n_months) per office."""
    rng = np.random.default_rng(seed + 1)
    onboarding = float(data.planning_parameters()["onboarding_productivity"])
    ttf = time_to_fill_samples()
    year_idx, _kind = simulate_exits(hazards[:, :, 1], hazards[:, :, 2], n_sims=n_sims,
                                     seed=seed, scenario=scenario)
    first = pd.Timestamp(f"{config.FORECAST_FIRST_YEAR}-01-01")
    # month offset of each exit relative to the first forecast month
    exit_m = year_idx * 12 + rng.integers(0, 12, size=year_idx.shape)
    offset0 = (first.year - months[0].year) * 12 + first.month - months[0].month
    exit_m = exit_m + offset0
    stays = year_idx >= hazards.shape[1]

    org = base["org_unit"].to_numpy()
    fte = base["fte"].to_numpy()
    train = base["training_months"].fillna(6).to_numpy()
    refill = base["kw_flag"].fillna(0).to_numpy() == 0
    n_m = len(months)
    m_idx = np.arange(n_m)[None, None, :]
    # productivity of today's staff while they are employed (onboarding ends on a known date)
    ob_end = month_offset(onboarding_end(base), months[0])
    own = np.where(np.arange(n_m)[None, :] >= ob_end[:, None], 1.0, onboarding)
    vac = open_vacancies()
    vac_arrive = simulate_vacancy_arrivals(vac, months[0], n_sims, rng,
                                           scenario.extra_time_to_fill_months)
    vac_ramp = vac_arrive + vac["training_months"].to_numpy()[None, :]
    out = {}
    for unit in data.ORG_UNITS:
        sel = org == unit
        e = exit_m[:, sel][:, :, None]
        gone = (~stays[:, sel])[:, :, None] & (m_idx > e)
        staff = (~gone * own[sel][None, :, :] * fte[sel][None, :, None]).sum(axis=1)
        pool = ttf[unit] if len(ttf[unit]) else np.array([6.0])
        delay = rng.choice(pool, size=(n_sims, sel.sum())) + scenario.extra_time_to_fill_months
        arrive = e[:, :, 0] + 1 + delay
        ramp_end = arrive + train[sel][None, :]
        a, r_ = arrive[:, :, None], ramp_end[:, :, None]
        productivity = np.where(m_idx >= r_, 1.0, np.where(m_idx >= a, onboarding, 0.0))
        gained = (gone * productivity * (fte[sel] * refill[sel])[None, :, None]).sum(axis=1)
        v = (vac["org_unit_id"] == unit).to_numpy()
        va, vr = vac_arrive[:, v, None], vac_ramp[:, v, None]
        filled = np.where(m_idx >= vr, 1.0, np.where(m_idx >= va, onboarding, 0.0)).sum(axis=1)
        out[unit] = staff + gained + filled * fte[sel].mean()   # new hires: average FTE of the office
    return out


def demand_samples(office_fc: pd.DataFrame, n_sims: int, scenario: Scenario,
                   seed: int = config.SEED) -> dict[int, np.ndarray]:
    """Log-normal draws per office and month matching the forecast median and 80 % interval.

    One common standard-normal shock per run and office keeps months within a run
    correlated (a busy year is busy in every month), which is closer to reality than
    independent monthly draws.
    """
    rng = np.random.default_rng(seed + 2)
    out = {}
    for unit, g in office_fc.groupby("org_unit_id"):
        g = g.sort_values("month")
        lo, hi = np.log(g["p10"].to_numpy()), np.log(g["p90"].to_numpy())
        mu = np.log(g["mean"].to_numpy())
        sigma = np.maximum((hi - lo) / (2 * Z90), 1e-6)
        z = rng.standard_normal((n_sims, 1))
        out[int(unit)] = np.exp(mu[None, :] + sigma[None, :] * z) * scenario.demand_factor
    return out


def add_total(samples: dict[int, np.ndarray]) -> dict:
    """Add the whole administration ("all") as the run-wise sum over the offices."""
    return {**samples, "all": sum(samples[u] for u in data.ORG_UNITS)}


def gap_table(capacity: dict, demand: dict, months: pd.DatetimeIndex, scenario: str,
              units=data.ORG_UNITS) -> pd.DataFrame:
    rows = []
    for unit in units:
        cap, dem = capacity[unit], demand[unit]
        util = dem / np.maximum(cap, 1e-6)
        ivc, ivd, ivg, ivu = interval(cap), interval(dem), interval(dem - cap), interval(util)
        p_over = (util > OVERLOAD_THRESHOLD).mean(axis=0)
        for i, m in enumerate(months):
            rows.append({
                "scenario": scenario, "org_unit_id": unit, "month": m.date().isoformat(),
                **{f"demand_fte_{k}": round(float(v[i]), 2) for k, v in ivd.items()},
                **{f"capacity_fte_{k}": round(float(v[i]), 2) for k, v in ivc.items()},
                **{f"gap_fte_{k}": round(float(v[i]), 2) for k, v in ivg.items()},
                **{f"utilisation_{k}": round(float(v[i]), 3) for k, v in ivu.items()},
                "p_overload": round(float(p_over[i]), 3),
            })
    return pd.DataFrame(rows)
