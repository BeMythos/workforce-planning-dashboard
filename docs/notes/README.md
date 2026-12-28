# Modelling notes (for writing the report)

These notes are kept while building. They record what was built, why, with which
parameters, what went wrong and what the results mean, so chapters 3.3-3.5 and 5-8 can be
written from them later. All numbers come from `reports/results.md` and `reports/robustness.md`, which the pipeline
regenerates; if a number here and there differ, `results.md` is right.

| Note | Report chapter |
|---|---|
| [01 Pipeline and project structure](01_pipeline_and_structure.md) | 4.2 process flow, 7.3 implementation |
| [02 Data preparation](02_data_preparation.md) | 5.2, 5.3 |
| [03 Retirement and exit model](03_exit_model.md) | 6.1, 3.3 |
| [04 Workload model](04_workload_model.md) | 6.2, 3.3 |
| [05 Staffing gap](05_staffing_gap.md) | 4.2 ("gap" step), 6.2 |
| [06 Skill shortages](06_skill_model.md) | 6.3 |
| [07 Uncertainty and scenarios](07_uncertainty_and_scenarios.md) | 6.4, 3.4 |
| [08 Evaluation, fairness, explainability](08_evaluation_fairness_explainability.md) | 6.5, 9.2, 10.1 |
| [09 Decision and issue log](09_decision_log.md) | 3.5 (rejected alternatives), 10.4 (limitations) |
| [10 Dashboard and usability test](10_dashboard_and_usability.md) | 4.2 (process diagram), 7 (dashboard), 8 (usability evaluation) |
| [References](references.md) | bibliography for chapters 3 and 6 |

## Changes against the outline (v2)

The supervisor's requirement is "algorithms available in the literature" and the team
decided to use machine-learning methods rather than plain regression. The outline headings
in chapter 6 should therefore change:

| Outline v2 | Implemented | Suggested heading |
|---|---|---|
| 6.1 Logistic Regression | Random Forest and LightGBM, logistic regression and statutory-age rule as baselines | 6.1 Forecasting retirements and exits: tree ensembles vs. logistic regression |
| 6.2 Linear Regression? | SARIMA, Prophet, global LightGBM and a SARIMA + LightGBM ensemble, seasonal naive as benchmark | 6.2 Forecasting workload peaks: statistical vs. machine-learning time-series models |
| 6.3 Decision Trees | Monte Carlo over skill holders using the Random Forest exit risks | 6.3 Forecasting skill shortages |
| 6.4 Monte Carlo | Monte Carlo + conformalised quantile regression + scenarios | 6.4 Uncertainty and scenarios |
| 6.5 Evaluation | Temporal hold-out, rolling-origin backtests, interval coverage, group fairness, SHAP | unchanged |
