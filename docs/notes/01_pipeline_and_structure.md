# 01 Pipeline and project structure

## Structure

```
data/                     synthetic SQLite database + generator (from the data PR)
src/wfp/
  config.py               paths, forecast horizon, test years, seeds
  data.py                 loading, employee state at a date, person-year panel, capacity
  exit_model.py           retirement / exit classifier and multi-year hazard curves
  workload_model.py       seasonal naive, SARIMA, Prophet, LightGBM, ensemble
  gap.py                  capacity projection and demand-vs-capacity simulation
  skill_model.py          skill inventory and Monte Carlo of qualified holders
  uncertainty.py          Monte Carlo exits, intervals, split-conformal margin, scenarios
  evaluation.py           metrics (log loss, AUC, Brier, WAPE, MASE, coverage, fairness)
  explain.py              SHAP for the tree models
  plots.py, report.py     figures and reports/results.md
  stages/                 exits.py -> workload.py -> skills.py (run order)
  pipeline.py             runs everything
outputs/                  forecast tables for the dashboard (CSV)
reports/figures/          PNG figures for the report
reports/metrics/          evaluation tables (CSV/JSON)
reports/results.md        generated summary of all results
app/app.py                Streamlit dashboard entry point (navigation, sidebar, header)
app/views/                one module per page (overview, retirements, workload, skills,
                          scenarios, model, usability)
app/ui.py, store.py, texts.py, flow.py
                          layout/CSS, data access, DE/EN texts, process diagram (SVG)
src/wfp/usability.py      SUS scoring, answer key and usability report (python -m wfp.usability)
usability/responses.csv   answers saved by the dashboard's usability page
reports/usability/        usability evaluation (generated)
tests/                    unit tests and dashboard smoke tests (pytest), tests/e2e/ browser test
```

Run: `pip install -e .` then `python -m wfp.pipeline` (about 4 minutes on 4 CPU cores).
Fixed seeds make the results reproducible.

## Process flow as implemented (input for the diagram in 4.2)

1. **Data**: HR master data, event history, vacancies, skills, monthly case volumes
   (SQLite export, pseudonymised).
2. **Models**
   - Exit model: per employee, probability of retirement / other exit in each of the next
     ten years (Random Forest).
   - Workload model: cases per case type and month for 24 months (SARIMA + LightGBM
     ensemble), converted to FTE demand with the standard minutes per case.
   - Skill model: qualified holders per skill per year (Monte Carlo over the exit model).
3. **Gap**: FTE demand minus projected effective capacity per office and month; probability
   of overload; skill coverage vs. posts requiring the skill.
4. **Scenarios**: baseline, more early retirement (+25 % retirement hazard), labour shortage
   (+30 % other exits, +4 months time-to-fill), demand surge (+15 % cases).
5. **Human decision**: dashboard shows forecasts with 80 % intervals, explanations (SHAP)
   and scenarios; HR decides on postings, succession, training, reallocation. The model only
   gives aggregated risk signals (see note 08 on individual-level outputs).
6. **Feedback**: each planning round adds a year of outcomes; backtests (one per model)
   show whether coverage and accuracy still hold, and the models are retrained.

## Outputs for the dashboard (`outputs/`)

| File | Content |
|---|---|
| `exit_forecast.csv` | Retirements / other exits / all exits per year (2027-2036), office, scenario; headcount and FTE; mean, P10, P50, P90; plus the rule-based projection |
| `exit_forecast_cumulative.csv` | Totals from 2027 up to each year with their own P10/P50/P90 |
| `key_position_risk.csv` | Key and leadership posts only: retirement and exit risk within five years as bands (high/medium/low), likely start year. No employee id, but each post has one holder, so treat it as personal data |
| `workload_forecast_case_types.csv` | 24-month forecasts for every case type and every model (dashboard can show the comparison) |
| `workload_forecast_offices.csv` | FTE demand per office and month from the chosen model |
| `workload_history_offices.csv` | History since 2012: cases, backlog, FTE demand, effective FTE, utilisation |
| `capacity_gap_forecast.csv` | Demand, capacity, gap and utilisation (P10/P50/P90) and P(overload) per office, month and scenario |
| `capacity_gap_total.csv` | The same for the whole administration, summed per simulation run |
| `skill_forecast.csv` | Qualified holders per skill and year (P10/P50/P90), coverage ratio, P(shortage), with and without replacement, per scenario |
| `skill_risk_ranking.csv` | One row per skill with risk level for the five-year view |
