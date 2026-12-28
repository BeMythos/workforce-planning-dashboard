"""Generate reports/results.md from the metric files so the report numbers stay in sync."""

from __future__ import annotations

import json

import pandas as pd

from . import config

M = config.METRICS_DIR


def _md(df: pd.DataFrame, floatfmt: str = ".3f") -> str:
    def fmt(v):
        if isinstance(v, float):
            return format(v, floatfmt)
        return str(v)
    head = "| " + " | ".join(df.columns) + " |"
    sep = "|" + "|".join("---" for _ in df.columns) + "|"
    rows = ["| " + " | ".join(fmt(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join([head, sep, *rows])


def write_results() -> None:
    ex = json.loads((M / "exit_metrics.json").read_text())
    wl = json.loads((M / "workload_metrics.json").read_text())
    sk = json.loads((M / "skill_metrics.json").read_text())

    test = pd.read_csv(M / "exit_test_metrics.csv")
    test_tbl = test[["model", "log_loss", "retirement_roc_auc", "retirement_pr_auc",
                     "retirement_brier", "retirement_expected", "retirement_events",
                     "other_exit_roc_auc", "other_exit_expected", "other_exit_events"]]
    bt = pd.read_csv(M / "exit_backtest_summary.csv")
    fair = pd.read_csv(M / "exit_fairness.csv")
    fair_tbl = fair[(fair["target"] == "retirement")][
        ["variant", "group_var", "group", "n", "events", "observed_rate", "mean_predicted",
         "calibration_ratio", "roc_auc", "tpr", "fpr"]]
    fair_o = fair[(fair["target"] == "other_exit") & (fair["variant"] == "without_gender")][
        ["group_var", "group", "n", "events", "observed_rate", "mean_predicted",
         "calibration_ratio", "roc_auc"]]
    shap = pd.read_csv(M / "exit_shap_importance.csv").groupby("target").head(6)

    wsum = pd.read_csv(M / "workload_backtest_summary.csv")[
        ["model", "wape", "mase", "coverage_80", "rel_width", "office_fte_wape",
         "office_fte_coverage_80", "precision", "recall", "f1", "recall_using_p90"]]
    worig = pd.read_csv(M / "workload_backtest_wape_by_origin.csv").pivot(
        index="origin", columns="model", values="wape").reset_index()
    ssum = pd.read_csv(M / "skill_backtest_summary.csv")
    rank = pd.read_csv(config.OUTPUT_DIR / "skill_risk_ranking.csv")[
        ["code", "is_critical", "required_posts", "current_holders", "holders_55_plus",
         "p_shortage", "expected_holders_with_replacement", "knowledge_loss_share", "risk_level"]]
    gap = pd.read_csv(config.OUTPUT_DIR / "capacity_gap_forecast.csv")
    gap_tbl = (gap.groupby(["scenario", "org_unit_id"])
               .agg(mean_utilisation=("utilisation_p50", "mean"),
                    months_p_overload_over_50=("p_overload", lambda s: int((s > 0.5).sum())),
                    max_gap_fte_p50=("gap_fte_p50", "max"))
               .reset_index())
    ef = pd.read_csv(config.OUTPUT_DIR / "exit_forecast.csv")
    ret = ef[(ef["org_unit"] == "all") & (ef["measure"] == "headcount") & (ef["kind"] == "retirement")
             & (ef["scenario"] == "baseline")]
    ret_tbl = ret.pivot_table(index="year", columns="method", values="mean").reset_index()
    ret_tbl = ret_tbl.merge(ret[ret["method"] == "ml"][["year", "p10", "p90"]], on="year")

    cum = pd.read_csv(config.OUTPUT_DIR / "exit_forecast_cumulative.csv")
    cum_tbl = cum[(cum["org_unit"] == "all") & (cum["measure"] == "headcount") & (cum["until_year"] == 2031)][
        ["scenario", "kind", "mean", "p10", "p50", "p90"]]

    text = f"""# Results (generated)

This file is written by `python -m wfp.pipeline`. Do not edit by hand; numbers change when
the pipeline or the data changes. Interpretation and decisions are in `docs/notes/`.

## 1 Retirements and other exits (person-year classifier)

Training years 2012-2022 ({ex['n_train']} person-years), test years 2023-2025
({ex['n_test']} person-years). Hyperparameters from expanding-window CV on the training
years; the model with the lowest CV log loss is used for the forecast:
**{ex['chosen_model']}** (CV log loss: {', '.join(f"{k} {v:.4f}" for k, v in ex['cv_log_loss'].items())}).

Best parameters: `{json.dumps(ex['best_params'])}`

### 1.1 Test set (one-year-ahead, 2023-2025)

{_md(test_tbl)}

### 1.2 Three-year backtest from January 2023 (Monte Carlo, per office and year)

`coverage_80` is the share of office-year cells whose actual count lies in the 80 % interval.

{_md(bt)}

### 1.3 Fairness check (retirement class, threshold 0.5)

{_md(fair_tbl)}

Other exits (threshold 0.1, production model without gender):

{_md(fair_o)}

### 1.4 SHAP: most important features (mean |SHAP|, test set)

{_md(shap, '.4f')}

### 1.5 Retirement forecast, all offices (headcount)

{_md(ret_tbl, '.1f')}

Total 2027-2031 with the 80 % interval of the simulated totals (not the sum of yearly quantiles):

{_md(cum_tbl, '.1f')}

## 2 Workload (cases received per month)

Rolling-origin backtest with origins {', '.join(config.BACKTEST_ORIGINS)} and a 12-month
horizon, 17 case types. WAPE = sum |error| / sum actual. Chosen model (lowest WAPE):
**{wl['chosen_model']}**. Peaks = office-months with FTE demand more than 10 % above the
12-month mean before the origin.

{_md(wsum)}

WAPE per origin:

{_md(worig)}

## 3 Staffing gap (24 months from December 2026)

Overload = demand FTE / effective FTE > {wl['overload_threshold']}.

{_md(gap_tbl, '.2f')}

## 4 Skills

Backtest: qualified holders on 1 January 2023 still employed on 1 January 2026.

{_md(ssum)}

Risk ranking for end of {sk['horizon_year']} (baseline scenario):

{_md(rank)}
"""
    (config.ROOT / "reports" / "results.md").write_text(text)
