# Robustness checks (generated)

Written by `python -m wfp.robustness`. Do not edit by hand.

## 1 Sampling error of the test result

PR-AUC for retirement within 12 months, test years 2023-2025, 95 % bootstrap intervals
(1000 resamples of persons).

| quantity | pr_auc | ci95_low | ci95_high |
|---|---|---|---|
| rule_based | 0.722 | 0.560 | 0.859 |
| rule_extended | 0.601 | 0.423 | 0.777 |
| logit | 0.779 | 0.642 | 0.882 |
| random_forest | 0.890 | 0.812 | 0.961 |
| lightgbm | 0.888 | 0.807 | 0.957 |
| random_forest minus logit | 0.111 | 0.039 | 0.210 |
| random_forest minus lightgbm | 0.002 | -0.017 | 0.022 |

## 2 Replication in 12 other synthetic cities

Same generator, other random seeds, same hyperparameters, same test years.

| model | mean_pr_auc | min | max | mean_expected_retirements | mean_actual_retirements | cities_where_random_forest_is_better |
|---|---|---|---|---|---|---|
| rule_based | 0.615 | 0.467 | 0.796 | 20.750 | 31.167 | 12 of 12 |
| rule_extended | 0.578 | 0.493 | 0.642 | 29.417 | 31.167 | 12 of 12 |
| logit | 0.725 | 0.607 | 0.830 | 32.079 | 31.167 | 12 of 12 |
| random_forest | 0.808 | 0.702 | 0.898 | 32.787 | 31.167 |  |
| lightgbm | 0.819 | 0.703 | 0.901 | 30.754 | 31.167 | 2 of 12 |

## 3 Forecast vs. the generator's own future

The generator keeps running after the snapshot (40 random continuations). Only possible
because the data is synthetic; not used for training or tuning.

Exits of today's staff:

| quantity | forecast | p10 | p90 | generator_mean | generator_p10 | generator_p90 | share_inside_80 |
|---|---|---|---|---|---|---|---|
| retirement 2027-2031 | 56.46 | 53.00 | 60.00 | 53.60 | 51.00 | 56.00 | 0.78 |
| all_exits 2027-2031 | 123.94 | 114.00 | 133.00 | 124.75 | 118.90 | 132.10 | 0.90 |

Offices, average of the 24 months from December 2026 (FTE; demand without random noise):

| org_unit_id | demand_forecast | demand_generator | capacity_forecast | capacity_generator | capacity_inside_80 | utilisation_forecast | utilisation_generator |
|---|---|---|---|---|---|---|---|
| 10 | 63.35 | 62.63 | 60.64 | 59.33 | 0.57 | 1.05 | 1.06 |
| 32 | 87.33 | 86.41 | 88.91 | 88.34 | 0.71 | 0.99 | 0.98 |
| 33 | 47.30 | 48.81 | 60.08 | 59.05 | 0.66 | 0.79 | 0.83 |
| 34 | 74.66 | 69.69 | 56.19 | 55.49 | 0.68 | 1.34 | 1.26 |
| 50 | 109.65 | 104.70 | 83.29 | 82.18 | 0.55 | 1.32 | 1.27 |
| 63 | 36.13 | 36.26 | 45.71 | 45.64 | 0.79 | 0.80 | 0.79 |
