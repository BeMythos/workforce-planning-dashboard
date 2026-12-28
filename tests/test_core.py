import numpy as np
import pandas as pd

from wfp import config, data, exit_model as em, gap, workload_model as wm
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


def _capacity(hazard: float, months=24):
    base = em.forecast_base("2027-01-01")
    hz = np.zeros((len(base), config.FORECAST_YEARS, 3))
    hz[:, :, 2] = hazard
    idx = pd.date_range("2026-12-01", periods=months, freq="MS")
    return base, gap.simulate_capacity(base, hz, idx, SCENARIO_BY_NAME["baseline"], n_sims=200)


def test_capacity_without_exits_grows_to_all_filled_posts():
    base, cap = _capacity(0.0, months=48)
    vac = gap.open_vacancies()
    for unit in data.ORG_UNITS:
        fte = base.loc[base["org_unit"] == unit, "fte"]
        full = fte.sum() + (vac["org_unit_id"] == unit).sum() * fte.mean()
        assert (np.diff(cap[unit], axis=1) >= -1e-9).all()
        np.testing.assert_allclose(cap[unit][:, -1], full)


def test_capacity_starts_near_the_observed_effective_fte():
    _, cap = _capacity(0.0)
    eff = data.effective_fte_monthly()
    now = eff[eff["month"] == eff["month"].max()].set_index("org_unit_id")["effective_fte"]
    for unit in data.ORG_UNITS:
        assert abs(cap[unit][:, 0].mean() - now[unit]) < 0.05 * now[unit]


def test_open_vacancies_are_not_filled_in_the_past():
    vac = gap.open_vacancies()
    first = pd.Timestamp("2026-12-01")
    arrive = gap.simulate_vacancy_arrivals(vac, first, 200, np.random.default_rng(0))
    assert (arrive >= 0).all()


def test_cumulative_interval_is_narrower_than_the_sum_of_yearly_quantiles():
    year = pd.read_csv(config.OUTPUT_DIR / "exit_forecast.csv")
    cum = pd.read_csv(config.OUTPUT_DIR / "exit_forecast_cumulative.csv")
    sel = lambda d: d[(d["scenario"] == "baseline") & (d["org_unit"] == "all")  # noqa: E731
                      & (d["kind"] == "retirement") & (d["measure"] == "headcount")]
    y = sel(year[year["method"] == "ml"])
    y, c = y[y["year"] <= 2031], sel(cum[cum["until_year"] == 2031]).iloc[0]
    np.testing.assert_allclose(c["mean"], y["mean"].sum(), atol=0.01)
    assert c["p90"] - c["p10"] < y["p90"].sum() - y["p10"].sum()


def test_extended_rule_lets_early_career_hires_leave_earlier():
    df = pd.DataFrame({"months_to_regular_age": [30, 30], "months_to_long_insured_age": [6, 6],
                       "age_at_hire": [18.0, 40.0]})
    assert em.rule_based_proba(df)[:, 1].tolist() == [0, 0]
    assert em.rule_based_proba(df, "rule_extended")[:, 1].tolist() == [1, 0]
