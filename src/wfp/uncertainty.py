"""Uncertainty tools: Monte Carlo simulation of exits, prediction intervals, conformal calibration."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import config


@dataclass(frozen=True)
class Scenario:
    """Multipliers applied to the model's hazards and to demand.

    ``retire_factor`` and ``other_exit_factor`` scale the annual exit probabilities,
    ``demand_factor`` scales forecast case volumes and ``extra_time_to_fill_months`` delays
    replacements (skill model).
    """

    name: str
    label_de: str
    label_en: str
    retire_factor: float = 1.0
    other_exit_factor: float = 1.0
    demand_factor: float = 1.0
    extra_time_to_fill_months: float = 0.0


SCENARIOS = [
    Scenario("baseline", "Basisszenario", "Baseline"),
    Scenario("early_retirement", "Mehr Frühverrentung", "More early retirement",
             retire_factor=1.25),
    Scenario("labour_shortage", "Fachkräftemangel", "Labour shortage",
             other_exit_factor=1.3, extra_time_to_fill_months=4),
    Scenario("demand_surge", "Nachfrageschub", "Demand surge", demand_factor=1.15),
]
SCENARIO_BY_NAME = {s.name: s for s in SCENARIOS}


def simulate_exits(p_retire: np.ndarray, p_other: np.ndarray, n_sims: int = config.N_SIMULATIONS,
                   seed: int = config.SEED, scenario: Scenario | None = None):
    """Monte Carlo simulation of a discrete-time competing-risk process.

    ``p_retire`` and ``p_other`` have shape (n_persons, n_years): the conditional probability
    of leaving in year k given the person is still employed at its start. Returns two
    integer arrays of shape (n_sims, n_persons): the year index of the exit (``n_years`` if
    the person stays through the horizon) and the exit class (0 none, 1 retirement, 2 other).
    """
    s = scenario or SCENARIOS[0]
    pr = np.clip(p_retire * s.retire_factor, 0, 1)
    po = np.clip(p_other * s.other_exit_factor, 0, 1)
    total = np.clip(pr + po, 0, 1)
    share_retire = np.divide(pr, pr + po, out=np.zeros_like(pr), where=(pr + po) > 0)

    rng = np.random.default_rng(seed)
    n, k = pr.shape
    u = rng.random((n_sims, n, k))
    event = u < total[None, :, :]
    any_event = event.any(axis=2)
    year = np.where(any_event, event.argmax(axis=2), k)
    # the exit type is drawn from the cause-specific share in the exit year
    yi = np.minimum(year, k - 1)
    share = share_retire[np.arange(n)[None, :], yi]
    kind = np.where(any_event, np.where(rng.random((n_sims, n)) < share, 1, 2), 0)
    return year, kind


def interval(samples: np.ndarray, axis: int = 0, q=config.INTERVAL) -> dict[str, np.ndarray]:
    return {
        "mean": samples.mean(axis=axis),
        "p10": np.quantile(samples, q[0], axis=axis),
        "p50": np.quantile(samples, 0.5, axis=axis),
        "p90": np.quantile(samples, q[1], axis=axis),
    }


def poisson_binomial_interval(p: np.ndarray, groups: np.ndarray, n_sims: int = config.N_SIMULATIONS,
                              seed: int = config.SEED) -> pd.DataFrame:
    """Interval for the number of events per group when each unit has probability ``p``."""
    rng = np.random.default_rng(seed)
    draws = rng.random((n_sims, len(p))) < p[None, :]
    out = []
    for g in pd.unique(groups):
        m = groups == g
        counts = draws[:, m].sum(axis=1)
        iv = interval(counts)
        out.append({"group": g, **{k: float(v) for k, v in iv.items()}})
    return pd.DataFrame(out)


def coverage(actual, lower, upper) -> float:
    actual, lower, upper = map(np.asarray, (actual, lower, upper))
    return float(np.mean((actual >= lower) & (actual <= upper)))


def conformal_margin(scores: np.ndarray, alpha: float) -> float:
    """Finite-sample corrected (1 - alpha) quantile of conformity scores (split conformal)."""
    scores = np.sort(np.asarray(scores))
    n = len(scores)
    if n == 0:
        return 0.0
    k = int(np.ceil((n + 1) * (1 - alpha)))
    return float(scores[min(k, n) - 1])
