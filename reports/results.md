# Results (generated)

This file is written by `python -m wfp.pipeline`. Do not edit by hand; numbers change when
the pipeline or the data changes. Interpretation and decisions are in `docs/notes/`.

## 1 Retirements and other exits (person-year classifier)

Training years 2012-2022 (4236 person-years), test years 2023-2025
(1252 person-years). Hyperparameters from expanding-window CV on the training
years; the model with the lowest CV log loss is used for the forecast:
**random_forest** (CV log loss: logit 0.2043, random_forest 0.2038, lightgbm 0.2075).

Best parameters: `{"logit": {"C": 1.0}, "random_forest": {"min_samples_leaf": 10, "max_features": "sqrt"}, "lightgbm": {"num_leaves": 7, "n_estimators": 150, "min_child_samples": 10}}`

### 1.1 Test set (one-year-ahead, 2023-2025)

| model | log_loss | retirement_roc_auc | retirement_pr_auc | retirement_brier | retirement_expected | retirement_events | other_exit_roc_auc | other_exit_expected | other_exit_events |
|---|---|---|---|---|---|---|---|---|---|
| logit | 0.215 | 0.989 | 0.779 | 0.013 | 33.408 | 35.000 | 0.692 | 47.549 | 55.000 |
| random_forest | 0.211 | 0.994 | 0.890 | 0.008 | 36.318 | 35.000 | 0.624 | 52.290 | 55.000 |
| lightgbm | 0.206 | 0.994 | 0.888 | 0.008 | 34.885 | 35.000 | 0.686 | 50.346 | 55.000 |
| rule_based | 0.717 | 0.857 | 0.722 | 0.008 | 25.000 | 35.000 | 0.500 | 0.000 | 55.000 |
| rule_extended | 0.783 | 0.882 | 0.601 | 0.013 | 35.000 | 35.000 | 0.500 | 0.000 | 55.000 |

### 1.2 Three-year backtest from January 2023 (Monte Carlo, per office and year)

`coverage_80` is the share of office-year cells whose actual count lies in the 80 % interval.

| model | kind | mae_per_unit_year | coverage_80 | cells | actual_total | forecast_total |
|---|---|---|---|---|---|---|
| lightgbm | other_exit | 0.921 | 0.944 | 18 | 43 | 39.848 |
| lightgbm | retirement | 0.734 | 0.944 | 18 | 35 | 35.764 |
| logit | other_exit | 1.037 | 0.944 | 18 | 43 | 38.257 |
| logit | retirement | 0.986 | 0.944 | 18 | 35 | 36.725 |
| random_forest | other_exit | 0.926 | 0.944 | 18 | 43 | 41.013 |
| random_forest | retirement | 0.787 | 0.944 | 18 | 35 | 37.147 |
| rule_based | retirement | 0.611 | 0.500 | 18 | 35 | 30.000 |
| rule_extended | retirement | 0.556 | 0.556 | 18 | 35 | 35.000 |

### 1.3 Fairness check (retirement class, threshold 0.5)

| variant | group_var | group | n | events | observed_rate | mean_predicted | calibration_ratio | roc_auc | tpr | fpr |
|---|---|---|---|---|---|---|---|---|---|---|
| without_gender | gender | f | 803 | 18 | 0.022 | 0.027 | 1.193 | 0.993 | 0.722 | 0.000 |
| without_gender | gender | m | 449 | 17 | 0.038 | 0.033 | 0.873 | 0.995 | 0.706 | 0.000 |
| without_gender | status | civil_servant | 301 | 11 | 0.037 | 0.044 | 1.203 | 0.989 | 0.818 | 0.000 |
| without_gender | status | public_employee | 951 | 24 | 0.025 | 0.024 | 0.962 | 0.995 | 0.667 | 0.000 |
| without_gender | contract | full_time | 963 | 30 | 0.031 | 0.032 | 1.028 | 0.995 | 0.733 | 0.000 |
| without_gender | contract | part_time | 289 | 5 | 0.017 | 0.019 | 1.096 | 0.988 | 0.600 | 0.000 |
| with_gender | gender | f | 803 | 18 | 0.022 | 0.027 | 1.191 | 0.993 | 0.722 | 0.000 |
| with_gender | gender | m | 449 | 17 | 0.038 | 0.033 | 0.867 | 0.995 | 0.706 | 0.000 |
| with_gender | status | civil_servant | 301 | 11 | 0.037 | 0.044 | 1.204 | 0.990 | 0.818 | 0.000 |
| with_gender | status | public_employee | 951 | 24 | 0.025 | 0.024 | 0.955 | 0.995 | 0.667 | 0.000 |
| with_gender | contract | full_time | 963 | 30 | 0.031 | 0.032 | 1.025 | 0.994 | 0.733 | 0.000 |
| with_gender | contract | part_time | 289 | 5 | 0.017 | 0.019 | 1.082 | 0.989 | 0.600 | 0.000 |

Other exits (threshold 0.1, production model without gender):

| group_var | group | n | events | observed_rate | mean_predicted | calibration_ratio | roc_auc |
|---|---|---|---|---|---|---|---|
| gender | f | 803 | 29 | 0.036 | 0.043 | 1.198 | 0.583 |
| gender | m | 449 | 26 | 0.058 | 0.039 | 0.675 | 0.680 |
| status | civil_servant | 301 | 2 | 0.007 | 0.029 | 4.315 | 0.751 |
| status | public_employee | 951 | 53 | 0.056 | 0.046 | 0.824 | 0.589 |
| contract | full_time | 963 | 44 | 0.046 | 0.042 | 0.912 | 0.632 |
| contract | part_time | 289 | 11 | 0.038 | 0.042 | 1.104 | 0.586 |

### 1.4 SHAP: most important features (mean |SHAP|, test set)

| feature | mean_abs_shap | target |
|---|---|---|
| Tenure (years) | 0.0067 | other_exit |
| Age | 0.0052 | other_exit |
| Months to statutory retirement age | 0.0051 | other_exit |
| Fixed-term contract | 0.0043 | other_exit |
| Months to 'long-insured' age (45 years) | 0.0043 | other_exit |
| Civil servant | 0.0035 | other_exit |
| Months to statutory retirement age | 0.0157 | retirement |
| Months to 'long-insured' age (45 years) | 0.0125 | retirement |
| Age | 0.0124 | retirement |
| Tenure (years) | 0.0052 | retirement |
| Age at hire | 0.0011 | retirement |
| Civil servant | 0.0007 | retirement |

### 1.5 Retirement forecast, all offices (headcount)

| year | ml | rule_based | p10 | p90 |
|---|---|---|---|---|
| 2027 | 10.4 | 7.0 | 8.0 | 13.0 |
| 2028 | 10.3 | 7.0 | 7.0 | 14.0 |
| 2029 | 10.5 | 5.0 | 7.0 | 14.0 |
| 2030 | 13.4 | 14.0 | 10.0 | 17.0 |
| 2031 | 11.8 | 15.0 | 8.0 | 16.0 |
| 2032 | 10.9 | 14.0 | 7.0 | 15.0 |
| 2033 | 7.6 | 7.0 | 5.0 | 11.0 |
| 2034 | 8.8 | 15.0 | 5.0 | 12.0 |
| 2035 | 6.5 | 9.0 | 4.0 | 9.0 |
| 2036 | 5.5 | 8.0 | 3.0 | 8.0 |

Total 2027-2031 with the 80 % interval of the simulated totals (not the sum of yearly quantiles):

| scenario | kind | mean | p10 | p50 | p90 |
|---|---|---|---|---|---|
| baseline | retirement | 56.5 | 53.0 | 56.0 | 60.0 |
| baseline | other_exit | 67.5 | 58.0 | 67.0 | 77.0 |
| baseline | all_exits | 123.9 | 114.0 | 124.0 | 133.0 |
| early_retirement | retirement | 59.4 | 56.0 | 59.0 | 63.0 |
| early_retirement | other_exit | 67.4 | 58.0 | 67.0 | 77.0 |
| early_retirement | all_exits | 126.8 | 118.0 | 127.0 | 136.0 |
| labour_shortage | retirement | 55.6 | 52.0 | 56.0 | 60.0 |
| labour_shortage | other_exit | 84.9 | 75.0 | 85.0 | 95.0 |
| labour_shortage | all_exits | 140.5 | 131.0 | 140.0 | 151.0 |

## 2 Workload (cases received per month)

Rolling-origin backtest with origins 2021-11-01, 2022-11-01, 2023-11-01, 2024-11-01, 2025-11-01 and a 12-month
horizon, 17 case types. WAPE = sum |error| / sum actual. Chosen model (lowest WAPE):
**ensemble**. Peaks = office-months with FTE demand more than 10 % above the
12-month mean before the origin.

| model | wape | mase | coverage_80 | rel_width | office_fte_wape | office_fte_coverage_80 | precision | recall | f1 | recall_using_p90 |
|---|---|---|---|---|---|---|---|---|---|---|
| ensemble | 0.059 | 1.090 | 0.884 | 0.434 | 0.062 | 0.903 | 0.712 | 0.462 | 0.560 | 1.000 |
| lightgbm | 0.064 | 1.144 | 0.809 | 0.312 | 0.065 | 0.875 | 0.588 | 0.330 | 0.423 | 1.000 |
| prophet | 0.100 | 2.434 | 0.614 | 0.459 | 0.091 | 0.722 | 0.417 | 0.527 | 0.466 | 0.868 |
| sarima | 0.065 | 1.172 | 0.859 | 0.557 | 0.065 | 0.911 | 0.627 | 0.571 | 0.598 | 0.989 |
| seasonal_naive | 0.077 | 1.390 | 0.776 | 0.456 | 0.078 | 0.892 | 0.538 | 0.308 | 0.392 | 0.989 |

WAPE per origin:

| origin | ensemble | lightgbm | prophet | sarima | seasonal_naive |
|---|---|---|---|---|---|
| 2021-11-01 | 0.085 | 0.097 | 0.137 | 0.095 | 0.118 |
| 2022-11-01 | 0.066 | 0.080 | 0.132 | 0.071 | 0.095 |
| 2023-11-01 | 0.054 | 0.056 | 0.100 | 0.060 | 0.058 |
| 2024-11-01 | 0.043 | 0.044 | 0.071 | 0.046 | 0.059 |
| 2025-11-01 | 0.047 | 0.046 | 0.065 | 0.053 | 0.055 |

## 3 Staffing gap (24 months from December 2026)

Overload = demand FTE / effective FTE > 1.0.

| scenario | org_unit_id | mean_utilisation | months_p_overload_over_50 | max_gap_fte_p50 |
|---|---|---|---|---|
| baseline | 10 | 1.05 | 19 | 14.19 |
| baseline | 32 | 0.99 | 10 | 9.74 |
| baseline | 33 | 0.79 | 0 | -9.68 |
| baseline | 34 | 1.34 | 24 | 31.17 |
| baseline | 50 | 1.32 | 24 | 38.01 |
| baseline | 63 | 0.80 | 0 | -3.94 |
| demand_surge | 10 | 1.20 | 24 | 25.06 |
| demand_surge | 32 | 1.13 | 21 | 24.57 |
| demand_surge | 33 | 0.90 | 0 | -2.23 |
| demand_surge | 34 | 1.54 | 24 | 44.16 |
| demand_surge | 50 | 1.52 | 24 | 56.15 |
| demand_surge | 63 | 0.91 | 3 | 2.21 |
| early_retirement | 10 | 1.05 | 20 | 14.19 |
| early_retirement | 32 | 0.99 | 10 | 9.88 |
| early_retirement | 33 | 0.79 | 0 | -9.57 |
| early_retirement | 34 | 1.34 | 24 | 31.11 |
| early_retirement | 50 | 1.32 | 24 | 38.41 |
| early_retirement | 63 | 0.80 | 0 | -3.93 |
| labour_shortage | 10 | 1.08 | 23 | 15.52 |
| labour_shortage | 32 | 1.02 | 13 | 13.01 |
| labour_shortage | 33 | 0.81 | 0 | -8.02 |
| labour_shortage | 34 | 1.37 | 24 | 32.93 |
| labour_shortage | 50 | 1.36 | 24 | 40.39 |
| labour_shortage | 63 | 0.82 | 0 | -2.17 |

## 4 Skills

Backtest: qualified holders on 1 January 2023 still employed on 1 January 2026.

| model | skills | mae | bias | coverage_80 | actual_total | forecast_total |
|---|---|---|---|---|---|---|
| random_forest | 26.000 | 1.092 | -0.097 | 0.885 | 540.000 | 537.490 |
| rule_based | 26.000 | 2.846 | 2.846 | 0.308 | 540.000 | 614.000 |
| rule_extended | 26.000 | 2.615 | 2.615 | 0.308 | 540.000 | 608.000 |

Risk ranking for end of 2031 (baseline scenario):

| code | is_critical | required_posts | current_holders | holders_55_plus | p_shortage | expected_holders_with_replacement | knowledge_loss_share | risk_level |
|---|---|---|---|---|---|---|---|---|
| BUILDING_LAW | 0 | 38 | 34 | 10 | 0.232 | 33.850 | 0.334 | medium |
| NATIONALITY_LAW | 1 | 10 | 9 | 2 | 0.201 | 9.130 | 0.303 | medium |
| STRUCTURAL_REVIEW | 1 | 3 | 2 | 0 | 0.190 | 3.200 | 0.205 | low |
| LEADERSHIP | 0 | 24 | 21 | 11 | 0.158 | 21.760 | 0.423 | medium |
| E_FILE | 0 | 7 | 6 | 0 | 0.154 | 6.250 | 0.117 | low |
| RESIDENCE_LAW | 0 | 45 | 43 | 7 | 0.073 | 41.330 | 0.278 | low |
| IT_NETWORK | 0 | 28 | 23 | 2 | 0.061 | 25.760 | 0.242 | low |
| CIVIL_STATUS | 1 | 6 | 7 | 3 | 0.059 | 6.650 | 0.234 | low |
| REG_LAW | 0 | 66 | 58 | 22 | 0.043 | 60.280 | 0.303 | low |
| SOCIAL_LAW_SGB12 | 0 | 55 | 50 | 17 | 0.040 | 50.240 | 0.344 | low |
| PROJECT_MGMT | 0 | 7 | 6 | 0 | 0.033 | 6.690 | 0.117 | low |
| ASYLUM_BENEFITS_LAW | 0 | 8 | 10 | 3 | 0.023 | 8.700 | 0.251 | low |
| PAYROLL_TVOD | 0 | 26 | 24 | 9 | 0.022 | 25.890 | 0.244 | low |
| ADMIN_OFFENCES | 0 | 42 | 38 | 15 | 0.009 | 39.900 | 0.235 | low |
| TRADE_LAW | 0 | 16 | 15 | 5 | 0.005 | 17.260 | 0.284 | low |
| HOUSING_BENEFIT_LAW | 0 | 20 | 22 | 3 | 0.005 | 20.260 | 0.177 | low |
| DEESCALATION | 0 | 40 | 37 | 14 | 0.003 | 39.150 | 0.308 | low |
| POLICE_ORDER_LAW | 0 | 60 | 54 | 20 | 0.001 | 58.150 | 0.309 | low |
| PUBLIC_PROCUREMENT | 1 | 0 | 3 | 3 | 0.000 | 0.400 | 0.867 | high |
| SAP_HCM | 1 | 0 | 2 | 2 | 0.000 | 1.110 | 0.445 | medium |
| SPECIALIST_SOFTWARE | 1 | 0 | 4 | 3 | 0.000 | 2.490 | 0.377 | medium |
| LANG_TURKISH | 0 | 0 | 17 | 6 | 0.000 | 10.660 | 0.373 | medium |
| LANG_ENGLISH | 0 | 0 | 146 | 43 | 0.000 | 98.820 | 0.323 | low |
| LANG_ARABIC | 0 | 0 | 26 | 5 | 0.000 | 19.320 | 0.257 | low |
| LANG_UKRAINIAN_RUSSIAN | 0 | 0 | 17 | 4 | 0.000 | 13.230 | 0.222 | low |
| IT_SECURITY | 1 | 0 | 2 | 1 | 0.000 | 1.600 | 0.200 | low |
