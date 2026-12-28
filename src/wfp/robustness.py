"""Robustness checks that go beyond the pipeline's own evaluation.

    python -m wfp.robustness        # about 1 minute, after python -m wfp.pipeline

1. **Bootstrap**: how uncertain are the test metrics with only 35 retirements?
2. **Replication**: does the model ranking hold for other synthetic cities (other seeds)?
3. **Known future**: the data is synthetic, so the generator can simply keep running after the
   snapshot. Its simulated future is compared with the forecasts. The generator's rules are
   never used for training or tuning; this is a check that real data would not allow.

Writes reports/robustness.md and tables in reports/metrics/robustness_*.csv.
"""

from __future__ import annotations

import importlib.util
import json
import random
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.metrics import average_precision_score

from . import config, data, exit_model as em
from .report import _md

GENERATOR = config.ROOT / "data" / "generate_synthetic_hr_db.py"
REPLICATION_SEEDS = range(1, 13)
N_BOOTSTRAP = 1000
N_FUTURES = 40


def _generator():
    """A fresh copy of the generator module (its month constants are changed below)."""
    spec = importlib.util.spec_from_file_location("hr_generator", GENERATOR)
    module = importlib.util.module_from_spec(spec)
    sys.modules["hr_generator"] = module      # dataclasses look the module up by name
    spec.loader.exec_module(module)
    return module


def _use_database(path: Path) -> None:
    config.DB_PATH = Path(path)
    for fn in (data.load_table, data.planning_parameters, data.person_year_panel):
        fn.cache_clear()


def test_predictions(params: dict) -> tuple[pd.DataFrame, dict[str, np.ndarray]]:
    """Test years and retirement probabilities of every model for the current database."""
    panel, features = data.person_year_panel(), data.feature_columns(include_sensitive=False)
    first_test = min(config.EXIT_TEST_YEARS)
    train = panel[panel["year"] < first_test]
    test = panel[panel["year"].isin(config.EXIT_TEST_YEARS)].reset_index(drop=True)
    proba = {r: em.rule_based_proba(test, r)[:, config.CLASS_RETIRE] for r in em.RULE_MODELS}
    for name in em.ML_MODELS:
        model = em.make_model(name, features, **params[name]).fit(train[features], train["y"])
        proba[name] = em.predict_proba(model, test[features])[:, config.CLASS_RETIRE]
    return test, proba


def bootstrap(test: pd.DataFrame, proba: dict[str, np.ndarray]) -> pd.DataFrame:
    """Percentile intervals of PR-AUC; persons (not person-years) are resampled."""
    rng = np.random.default_rng(config.SEED)
    y = (test["y"] == config.CLASS_RETIRE).to_numpy(int)
    rows_of = list(test.groupby("employee_id").indices.values())
    draws = []
    for _ in range(N_BOOTSTRAP):
        ix = np.concatenate([rows_of[i] for i in rng.integers(0, len(rows_of), len(rows_of))])
        draws.append({n: average_precision_score(y[ix], p[ix]) for n, p in proba.items()})
    d = pd.DataFrame(draws)
    for other in ("logit", "lightgbm"):
        d[f"random_forest minus {other}"] = d["random_forest"] - d[other]
    point = {n: average_precision_score(y, p) for n, p in proba.items()}
    return pd.DataFrame([{
        "quantity": c,
        "pr_auc": point.get(c, point["random_forest"] - point.get(c.split()[-1], 0)),
        "ci95_low": d[c].quantile(0.025), "ci95_high": d[c].quantile(0.975)} for c in d])


def _replicate(seed: int, params: dict, folder: str) -> dict:
    g = _generator()
    path = Path(folder) / f"city_{seed}.db"
    sim = g.Sim(random.Random(seed))
    sim.run()
    cases, minutes = g.simulate_cases(sim, random.Random(seed + 1))
    g.write_db(sim, cases, minutes, g.build_skills(sim, random.Random(seed + 2)), path, seed)
    _use_database(path)
    test, proba = test_predictions(params)
    y = (test["y"] == config.CLASS_RETIRE).to_numpy(int)
    return {"seed": seed, "retirements": int(y.sum()),
            **{n: average_precision_score(y, p) for n, p in proba.items()},
            **{f"expected_{n}": float(p.sum()) for n, p in proba.items()}}


def _one_future(k: int, employees: pd.DataFrame, last_year: int) -> dict:
    """Continue the generator after the snapshot with fresh random numbers."""
    g = _generator()
    start = g.mi(2026, 12)
    g.SNAP_MI = g.mi(last_year, 12)
    offices = list(data.ORG_UNITS)
    capacity = np.zeros((len(offices), config.WORKLOAD_HORIZON))
    seen: set[int] = set()
    original = g.Sim.hazards

    def hazards(self, emp, month):
        if month >= start and month not in seen:      # first call of each future month
            seen.add(month)
            if month == start:
                self.rng.seed(1000 + k)
            i = month - start
            if i < capacity.shape[1]:
                for e in self.employees.values():
                    if (e.exit_mi is None or e.exit_mi == month) and g.d2mi(e.hire) <= month:
                        part = g.ONBOARDING_PRODUCTIVITY if month < e.onboarding_end_mi else 1.0
                        capacity[offices.index(self.positions[e.position].tpl.org), i] += e.fte * part
        return original(self, emp, month)

    g.Sim.hazards = hazards
    sim = g.Sim(random.Random(g.DEFAULT_SEED))
    sim.run()
    exits = {"retirement": 0, "all_exits": 0}
    for eid, birth in zip(employees["employee_id"], employees["birth_date"]):
        e = sim.employees[eid]
        assert e.birth == birth.date(), "the generator no longer reproduces the database"
        if e.exit_mi is not None and config.FORECAST_FIRST_YEAR <= e.exit_mi // 12 <= last_year:
            exits["all_exits"] += 1
            exits["retirement"] += e.exit_reason in config.RETIREMENT_REASONS
    return {"exits": exits, "capacity": capacity}


def known_future(last_year: int = 2031) -> tuple[pd.DataFrame, pd.DataFrame]:
    employees = data.load_table("employees")
    employees = employees[employees["exit_date"].isna()]
    runs = Parallel(4)(delayed(_one_future)(k, employees, last_year) for k in range(N_FUTURES))

    cum = pd.read_csv(config.OUTPUT_DIR / "exit_forecast_cumulative.csv")
    cum = cum[(cum["scenario"] == "baseline") & (cum["org_unit"] == "all")
              & (cum["measure"] == "headcount") & (cum["until_year"] == last_year)].set_index("kind")
    rows = []
    for kind in ("retirement", "all_exits"):
        x = np.array([r["exits"][kind] for r in runs])
        f = cum.loc[kind]
        rows.append({"quantity": f"{kind} 2027-{last_year}", "forecast": f["mean"], "p10": f["p10"],
                     "p90": f["p90"], "generator_mean": x.mean(), "generator_p10": np.quantile(x, 0.1),
                     "generator_p90": np.quantile(x, 0.9),
                     "share_inside_80": float(((x >= f["p10"]) & (x <= f["p90"])).mean())})

    g = _generator()
    minutes = data.load_table("case_types").set_index("code")["standard_minutes_per_case"]
    per_fte = float(data.planning_parameters()["productive_minutes_per_fte_month"])
    first = g.mi(2026, 12)
    gap = pd.read_csv(config.OUTPUT_DIR / "capacity_gap_forecast.csv")
    gap = gap[gap["scenario"] == "baseline"]
    capacity = np.stack([r["capacity"] for r in runs])
    offices = []
    for i, unit in enumerate(data.ORG_UNITS):
        demand = sum(np.array([c[6](first + m) for m in range(config.WORKLOAD_HORIZON)])
                     * minutes[c[0]] / per_fte for c in g.CASE_TYPES if c[1] == unit)
        f, cap = gap[gap["org_unit_id"] == unit], capacity[:, i]
        lo, hi = f["capacity_fte_p10"].to_numpy(), f["capacity_fte_p90"].to_numpy()
        offices.append({
            "org_unit_id": unit,
            "demand_forecast": f["demand_fte_p50"].mean(), "demand_generator": demand.mean(),
            "capacity_forecast": f["capacity_fte_p50"].mean(), "capacity_generator": cap.mean(),
            "capacity_inside_80": float(((cap >= lo) & (cap <= hi)).mean()),
            "utilisation_forecast": f["utilisation_p50"].mean(),
            "utilisation_generator": float((demand[None, :] / cap).mean())})
    return pd.DataFrame(rows), pd.DataFrame(offices)


def run() -> Path:
    params = json.loads((config.METRICS_DIR / "exit_metrics.json").read_text())["best_params"]
    boot = bootstrap(*test_predictions(params))
    exits, offices = known_future()
    with tempfile.TemporaryDirectory() as folder:
        rep = pd.DataFrame(Parallel(4)(delayed(_replicate)(s, params, folder) for s in REPLICATION_SEEDS))
    for name, df in (("bootstrap", boot), ("replication", rep), ("future_exits", exits),
                     ("future_offices", offices)):
        df.round(4).to_csv(config.METRICS_DIR / f"robustness_{name}.csv", index=False)

    models = [*em.RULE_MODELS, *em.ML_MODELS]
    summary = pd.DataFrame([{
        "model": m, "mean_pr_auc": rep[m].mean(), "min": rep[m].min(), "max": rep[m].max(),
        "mean_expected_retirements": rep[f"expected_{m}"].mean(),
        "mean_actual_retirements": rep["retirements"].mean(),
        "cities_where_random_forest_is_better": "" if m == "random_forest"
        else f"{int((rep['random_forest'] > rep[m]).sum())} of {len(rep)}"} for m in models])
    out = config.ROOT / "reports" / "robustness.md"
    out.write_text(f"""# Robustness checks (generated)

Written by `python -m wfp.robustness`. Do not edit by hand.

## 1 Sampling error of the test result

PR-AUC for retirement within 12 months, test years 2023-2025, 95 % bootstrap intervals
({N_BOOTSTRAP} resamples of persons).

{_md(boot)}

## 2 Replication in {len(rep)} other synthetic cities

Same generator, other random seeds, same hyperparameters, same test years.

{_md(summary)}

## 3 Forecast vs. the generator's own future

The generator keeps running after the snapshot ({N_FUTURES} random continuations). Only possible
because the data is synthetic; not used for training or tuning.

Exits of today's staff:

{_md(exits, '.2f')}

Offices, average of the 24 months from December 2026 (FTE; demand without random noise):

{_md(offices, '.2f')}
""")
    return out


if __name__ == "__main__":
    print(f"written: {run()}")
