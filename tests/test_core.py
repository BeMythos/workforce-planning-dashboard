import numpy as np
import pandas as pd

from wfp import config, data, exit_model as em, workload_model as wm
from wfp.uncertainty import SCENARIO_BY_NAME, conformal_margin, coverage, simulate_exits


def test_state_only_uses_information_up_to_the_origin():
    st = data.state_at("2018-01-01")
    assert (st["hire_date"] <= "2018-01-01").all()
    assert (st["exit_date"].isna() | (st["exit_date"] >= "2018-01-01")).all()


def test_panel_labels_match_exit_dates():
    p = data.person_year_panel()
    retire = p[p["y"] == config.CLASS_RETIRE]
    assert (retire["exit_date"].dt.year == retire["year"]).all()
    assert retire["exit_reason"].isin(config.RETIREMENT_REASONS).all()
    assert p[data.feature_columns()].notna().all().all()


def test_simulate_exits_extremes():
    n, k = 5, 4
    year, kind = simulate_exits(np.ones((n, k)), np.zeros((n, k)), n_sims=10)
    assert (year == 0).all() and (kind == 1).all()
    year, kind = simulate_exits(np.zeros((n, k)), np.zeros((n, k)), n_sims=10)
    assert (year == k).all() and (kind == 0).all()


def test_scenario_scales_hazard():
    p = np.full((2000, 1), 0.1)
    _, base = simulate_exits(p, np.zeros_like(p), n_sims=50)
    _, more = simulate_exits(p, np.zeros_like(p), n_sims=50, scenario=SCENARIO_BY_NAME["early_retirement"])
    assert (more == 1).mean() > (base == 1).mean()


def test_conformal_margin_and_coverage():
    scores = np.arange(1, 11, dtype=float)
    assert conformal_margin(scores, 0.2) == 9.0      # ceil(11 * 0.8) = 9th smallest
    assert coverage([1, 2, 3], [0, 0, 4], [2, 3, 5]) == 2 / 3


def test_seasonal_naive_repeats_last_year():
    idx = pd.date_range("2020-01-01", periods=36, freq="MS")
    y = pd.Series(np.tile(np.arange(1, 13) * 10.0, 3), index=idx)
    f = wm.seasonal_naive(y, 12)
    np.testing.assert_allclose(f["mean"].to_numpy(), np.arange(1, 13) * 10.0)


def test_aged_features_shift_time_dependent_columns():
    base = data.add_features(data.state_at("2020-01-01")).head(5)
    aged = em.aged_features(base, 3)
    np.testing.assert_allclose(aged["age"] - base["age"], 3)
    np.testing.assert_allclose(base["months_to_regular_age"] - aged["months_to_regular_age"], 36)
    assert (aged["org_unit"] == base["org_unit"]).all()
