# 04 Workload model (chapter 6.2)

## Task

Forecast monthly cases received for 17 case types (6 offices) for 24 months, convert them
into FTE demand and detect months with workload peaks.

## Models

| Model | Literature | Settings |
|---|---|---|
| Seasonal naive | Hyndman & Athanasopoulos (2021) benchmark | value of the same month last year; interval from empirical seasonal log changes |
| SARIMA | Box & Jenkins; "airline model" | (0,1,1)(0,1,1)12 on log1p volumes, native 80 % intervals |
| Prophet | Taylor & Letham (2018) | additive trend + yearly seasonality on log1p volumes, changepoint prior 0.05, 80 % intervals |
| LightGBM (global) | Ke et al. (2017); gradient boosting won the M5 accuracy competition (Makridakis et al., 2022) | one model for all case types, direct multi-horizon (horizon is a feature), features: 12 lags, seasonal lag, year-on-year growth, 3-month mean, volatility, month, series id; target = log ratio to the last 12-month level; median (L1) objective, 600 trees, 31 leaves |
| Ensemble | forecast combination, M4 (Makridakis et al., 2020) | equal-weight average of SARIMA and LightGBM point forecasts and quantiles |

LightGBM intervals: quantile regression (10 % and 90 %) made valid with split-conformal
calibration (conformalised quantile regression, Romano et al., 2019): an inner model
trained on data up to 12 months before the origin predicts the last 12 months; the
conformity scores give a margin per horizon bucket (1-3, 4-6, 7+ months).

## Evaluation design

Rolling-origin backtest (Tashman, 2000): origins Nov 2021, 2022, 2023, 2024, 2025, horizon
12 months, each model refitted at each origin with data up to the origin only.
Metrics: WAPE (sum |error| / sum actual), MASE (Hyndman & Koehler, 2006), 80 % interval
coverage and relative width, WAPE of office FTE demand, peak detection
(peak = office-month with FTE demand > 110 % of the 12-month mean before the origin).

## Results (results.md section 2)

| | WAPE | MASE | 80 % coverage | rel. width |
|---|---|---|---|---|
| Ensemble | **0.059** | **1.09** | 0.88 | 0.43 |
| LightGBM | 0.064 | 1.14 | **0.81** | **0.31** |
| SARIMA | 0.065 | 1.17 | 0.86 | 0.56 |
| Seasonal naive | 0.077 | 1.39 | 0.78 | 0.46 |
| Prophet | 0.100 | 2.43 | 0.61 | 0.46 |

- **The ensemble is the most accurate** and is used for the dashboard and the gap model.
- LightGBM alone is about as accurate as SARIMA but has **much sharper intervals** (width
  0.31 vs. 0.56) with almost exactly nominal coverage (81 %): this is where conformal
  calibration pays off.
- Prophet (default settings, only one changepoint prior tried) is worst here and its intervals are too narrow (61 % coverage). It reacts too
  strongly to level shifts (e.g. Skilled Worker Entry, naturalisations after the 2024
  reform). Mention in 3.5 as tried and rejected.
- 2021 and 2022 origins are hardest for every model (Ukraine 2022, Wohngeld-Plus reform
  2023): structural breaks that no univariate model can foresee. Housing benefit has
  MASE > 3 for all models. Discussion point: such shocks need human input (scenarios).
- **Why MASE is above 1:** MASE divides by the average seasonal-naive error of the *whole* history,
  which is mostly calm. In the same test years the seasonal naive itself scores 1.39, so the
  ensemble (1.09) beats it. Say "about 23 % lower error than last year's value" (WAPE 0.059
  vs. 0.077), not "MASE below 1".
- Compared with the generator's noise-free demand for the next 24 months, office demand is within
  about 3 % except offices 34 (+7 %) and 50 (+5 %). The largest single error is skilled worker
  entry (+47 %): the models continue a steep trend that the generator stops at the end of 2026.
- Peaks: the ensemble flags peaks with precision 0.71 and recall 0.46 using the point
  forecast; using the upper bound (P90) as the alarm rule catches all peaks (recall 1.0)
  at the price of more false alarms. Suggest in the dashboard: "peak warning when P90
  exceeds the threshold".

## Development note (honesty for 10.4)

The first LightGBM version used a squared-error objective (WAPE 0.073, worse than SARIMA).
Switching to a median (L1) objective, which is robust to the shock months, brought it to
0.064. The ensemble was added after seeing that SARIMA and LightGBM make different errors.
Both choices were made on the same backtest that is reported, so the reported numbers are
slightly optimistic; a fresh hold-out (e.g. the next 12 months) would be the clean test.

## Figures

- `workload_model_comparison.png`: WAPE and coverage by model
- `workload_backtest_examples.png`: backtest forecasts with intervals for three case types
