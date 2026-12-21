# Results (generated)

This file is written by `python -m wfp.pipeline`. Do not edit by hand; numbers change when
the pipeline or the data changes. Interpretation and decisions are in `docs/notes/`.

## 1 Retirements and other exits (person-year classifier)

Training years 2012-2022 (4236 person-years), test years 2023-2025
(1252 person-years). Hyperparameters from expanding-window CV on the training
years; the model with the lowest CV log loss is used for the forecast:
**random_forest** (CV log loss: logit 0.2047, random_forest 0.2021, lightgbm 0.2082).

Best parameters: `{"logit": {"C": 1.0}, "random_forest": {"min_samples_leaf": 10, "max_features": "sqrt"}, "lightgbm": {"num_leaves": 7, "n_estimators": 150, "min_child_samples": 10}}`

### 1.1 Test set (one-year-ahead, 2023-2025)

| model | log_loss | retirement_roc_auc | retirement_pr_auc | retirement_brier | retirement_expected | retirement_events | other_exit_roc_auc | other_exit_expected | other_exit_events |
|---|---|---|---|---|---|---|---|---|---|
| logit | 0.217 | 0.988 | 0.758 | 0.013 | 33.656 | 35.000 | 0.697 | 47.215 | 55.000 |
| random_forest | 0.209 | 0.994 | 0.882 | 0.008 | 36.161 | 35.000 | 0.632 | 52.427 | 55.000 |
| lightgbm | 0.206 | 0.994 | 0.888 | 0.008 | 34.828 | 35.000 | 0.691 | 49.834 | 55.000 |
| rule_based | 0.717 | 0.857 | 0.722 | 0.008 | 25.000 | 35.000 | 0.500 | 0.000 | 55.000 |

### 1.2 Three-year backtest from January 2023 (Monte Carlo, per office and year)

`coverage_80` is the share of office-year cells whose actual count lies in the 80 % interval.

| model | kind | mae_per_unit_year | coverage_80 | cells | actual_total | forecast_total |
|---|---|---|---|---|---|---|
| lightgbm | other_exit | 0.924 | 0.944 | 18 | 43 | 39.508 |
| lightgbm | retirement | 0.731 | 0.944 | 18 | 35 | 35.745 |
| logit | other_exit | 1.029 | 0.944 | 18 | 43 | 38.061 |
| logit | retirement | 1.009 | 0.944 | 18 | 35 | 37.028 |
| random_forest | other_exit | 0.890 | 0.944 | 18 | 43 | 41.201 |
| random_forest | retirement | 0.790 | 0.944 | 18 | 35 | 37.093 |
| rule_based | retirement | 0.611 | 0.500 | 18 | 35 | 30.000 |

### 1.3 Fairness check (retirement class, threshold 0.5)

| variant | group_var | group | n | events | observed_rate | mean_predicted | calibration_ratio | roc_auc | tpr | fpr |
|---|---|---|---|---|---|---|---|---|---|---|
| with_gender | gender | f | 803 | 18 | 0.022 | 0.027 | 1.191 | 0.993 | 0.722 | 0.000 |
| with_gender | gender | m | 449 | 17 | 0.038 | 0.033 | 0.867 | 0.995 | 0.706 | 0.000 |
| with_gender | status | civil_servant | 301 | 11 | 0.037 | 0.044 | 1.204 | 0.990 | 0.818 | 0.000 |
| with_gender | status | public_employee | 951 | 24 | 0.025 | 0.024 | 0.955 | 0.995 | 0.667 | 0.000 |
| with_gender | contract | full_time | 963 | 30 | 0.031 | 0.032 | 1.025 | 0.994 | 0.733 | 0.000 |
| with_gender | contract | part_time | 289 | 5 | 0.017 | 0.019 | 1.082 | 0.989 | 0.600 | 0.000 |
| without_gender | gender | f | 803 | 18 | 0.022 | 0.027 | 1.193 | 0.993 | 0.722 | 0.000 |
| without_gender | gender | m | 449 | 17 | 0.038 | 0.033 | 0.873 | 0.995 | 0.706 | 0.000 |
| without_gender | status | civil_servant | 301 | 11 | 0.037 | 0.044 | 1.203 | 0.989 | 0.818 | 0.000 |
| without_gender | status | public_employee | 951 | 24 | 0.025 | 0.024 | 0.962 | 0.995 | 0.667 | 0.000 |
| without_gender | contract | full_time | 963 | 30 | 0.031 | 0.032 | 1.028 | 0.995 | 0.733 | 0.000 |
| without_gender | contract | part_time | 289 | 5 | 0.017 | 0.019 | 1.096 | 0.988 | 0.600 | 0.000 |

Other exits (threshold 0.1, model with gender):

| group_var | group | n | events | observed_rate | mean_predicted | calibration_ratio | roc_auc |
|---|---|---|---|---|---|---|---|
| gender | f | 803 | 29 | 0.036 | 0.044 | 1.206 | 0.596 |
| gender | m | 449 | 26 | 0.058 | 0.039 | 0.672 | 0.683 |
| status | civil_servant | 301 | 2 | 0.007 | 0.029 | 4.291 | 0.831 |
| status | public_employee | 951 | 53 | 0.056 | 0.046 | 0.827 | 0.591 |
| contract | full_time | 963 | 44 | 0.046 | 0.042 | 0.914 | 0.644 |
| contract | part_time | 289 | 11 | 0.038 | 0.042 | 1.109 | 0.583 |

### 1.4 SHAP: most important features (mean |SHAP|, test set)

| feature | mean_abs_shap | target |
|---|---|---|
| Tenure (years) | 0.0067 | other_exit |
| Age | 0.0052 | other_exit |
| Months to statutory retirement age | 0.0051 | other_exit |
| Fixed-term contract | 0.0041 | other_exit |
| Months to 'long-insured' age (45 years) | 0.0038 | other_exit |
| Civil servant | 0.0033 | other_exit |
| Months to statutory retirement age | 0.0151 | retirement |
| Age | 0.0128 | retirement |
| Months to 'long-insured' age (45 years) | 0.0126 | retirement |
| Tenure (years) | 0.0050 | retirement |
| Age at hire | 0.0011 | retirement |
| Civil servant | 0.0006 | retirement |

### 1.5 Retirement forecast, all offices (headcount)

| year | ml | rule_based | p10 | p90 |
|---|---|---|---|---|
| 2027 | 10.5 | 7.0 | 8.0 | 13.0 |
| 2028 | 10.2 | 7.0 | 7.0 | 14.0 |
| 2029 | 10.6 | 5.0 | 7.0 | 14.0 |
| 2030 | 13.3 | 14.0 | 9.0 | 17.0 |
| 2031 | 11.8 | 15.0 | 8.0 | 16.0 |
| 2032 | 10.8 | 14.0 | 7.0 | 15.0 |
| 2033 | 7.6 | 7.0 | 5.0 | 11.0 |
| 2034 | 8.7 | 15.0 | 5.0 | 12.0 |
| 2035 | 6.5 | 9.0 | 4.0 | 9.0 |
| 2036 | 5.3 | 8.0 | 3.0 | 8.0 |

## 2 Workload (cases received per month)

Rolling-origin backtest with origins 2021-11-01, 2022-11-01, 2023-11-01, 2024-11-01, 2025-11-01 and a 12-month
horizon, 17 case types. WAPE = sum |error| / sum actual. Chosen model (lowest WAPE):
**ensemble**. Peaks = office-months with FTE demand more than 10 % above the
12-month mean before the origin.

| model | wape | mase | coverage_80 | rel_width | office_fte_wape | office_fte_coverage_80 | precision | recall | f1 | recall_using_p90 |
|---|---|---|---|---|---|---|---|---|---|---|
| ensemble | 0.059 | 1.090 | 0.884 | 0.434 | 0.062 | 0.903 | 0.712 | 0.462 | 0.560 | 1.000 |
| lightgbm | 0.064 | 1.144 | 0.809 | 0.312 | 0.065 | 0.875 | 0.588 | 0.330 | 0.423 | 1.000 |
| prophet | 0.100 | 2.434 | 0.621 | 0.460 | 0.091 | 0.719 | 0.417 | 0.527 | 0.466 | 0.857 |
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
| baseline | 10 | 1.17 | 24 | 20.70 |
| baseline | 32 | 1.09 | 18 | 20.74 |
| baseline | 33 | 0.86 | 0 | -3.09 |
| baseline | 34 | 1.37 | 24 | 32.46 |
| baseline | 50 | 1.36 | 24 | 41.38 |
| baseline | 63 | 0.86 | 1 | 0.32 |
| demand_surge | 10 | 1.34 | 24 | 31.94 |
| demand_surge | 32 | 1.25 | 24 | 35.41 |
| demand_surge | 33 | 0.99 | 14 | 4.47 |
| demand_surge | 34 | 1.58 | 24 | 45.39 |
| demand_surge | 50 | 1.56 | 24 | 59.51 |
| demand_surge | 63 | 0.98 | 13 | 6.52 |
| early_retirement | 10 | 1.17 | 24 | 20.72 |
| early_retirement | 32 | 1.09 | 18 | 21.00 |
| early_retirement | 33 | 0.87 | 0 | -2.84 |
| early_retirement | 34 | 1.37 | 24 | 32.53 |
| early_retirement | 50 | 1.36 | 24 | 41.58 |
| early_retirement | 63 | 0.86 | 1 | 0.37 |
| labour_shortage | 10 | 1.19 | 24 | 21.70 |
| labour_shortage | 32 | 1.11 | 19 | 23.27 |
| labour_shortage | 33 | 0.88 | 0 | -1.68 |
| labour_shortage | 34 | 1.40 | 24 | 34.40 |
| labour_shortage | 50 | 1.39 | 24 | 43.07 |
| labour_shortage | 63 | 0.88 | 2 | 1.63 |

## 4 Skills

Backtest: qualified holders on 1 January 2023 still employed on 1 January 2026.

| model | skills | mae | bias | coverage_80 | actual_total | forecast_total |
|---|---|---|---|---|---|---|
| random_forest | 26.000 | 1.061 | -0.114 | 0.923 | 540.000 | 537.034 |
| rule_based | 26.000 | 2.846 | 2.846 | 0.308 | 540.000 | 614.000 |

Risk ranking for end of 2031 (baseline scenario):

| code | is_critical | required_posts | current_holders | holders_55_plus | p_shortage | expected_holders_with_replacement | knowledge_loss_share | risk_level |
|---|---|---|---|---|---|---|---|---|
| IT_NETWORK | 0 | 28 | 23 | 2 | 1.000 | 21.620 | 0.246 | high |
| STRUCTURAL_REVIEW | 1 | 3 | 2 | 0 | 1.000 | 1.770 | 0.180 | high |
| BUILDING_LAW | 0 | 38 | 34 | 10 | 0.940 | 30.100 | 0.341 | high |
| REG_LAW | 0 | 66 | 58 | 22 | 0.928 | 53.970 | 0.304 | high |
| POLICE_ORDER_LAW | 0 | 60 | 54 | 20 | 0.776 | 49.170 | 0.314 | high |
| LEADERSHIP | 0 | 24 | 21 | 11 | 0.683 | 19.980 | 0.420 | high |
| ADMIN_OFFENCES | 0 | 42 | 38 | 15 | 0.649 | 34.860 | 0.237 | high |
| PAYROLL_TVOD | 0 | 26 | 24 | 9 | 0.619 | 22.000 | 0.238 | high |
| SOCIAL_LAW_SGB12 | 0 | 55 | 50 | 17 | 0.523 | 46.240 | 0.346 | high |
| DEESCALATION | 0 | 40 | 37 | 14 | 0.500 | 33.380 | 0.315 | high |
| NATIONALITY_LAW | 1 | 10 | 9 | 2 | 0.476 | 8.420 | 0.301 | medium |
| TRADE_LAW | 0 | 16 | 15 | 5 | 0.251 | 14.040 | 0.285 | medium |
| RESIDENCE_LAW | 0 | 45 | 43 | 7 | 0.248 | 39.580 | 0.274 | medium |
| CIVIL_STATUS | 1 | 6 | 7 | 3 | 0.215 | 5.820 | 0.239 | medium |
| E_FILE | 0 | 7 | 6 | 0 | 0.141 | 5.850 | 0.108 | low |
| PROJECT_MGMT | 0 | 7 | 6 | 0 | 0.141 | 5.850 | 0.108 | low |
| ASYLUM_BENEFITS_LAW | 0 | 8 | 10 | 3 | 0.016 | 8.810 | 0.256 | low |
| HOUSING_BENEFIT_LAW | 0 | 20 | 22 | 3 | 0.003 | 20.520 | 0.189 | low |
| PUBLIC_PROCUREMENT | 1 | 0 | 3 | 3 | 0.000 | 0.370 | 0.877 | high |
| SAP_HCM | 1 | 0 | 2 | 2 | 0.000 | 1.110 | 0.445 | medium |
| SPECIALIST_SOFTWARE | 1 | 0 | 4 | 3 | 0.000 | 2.440 | 0.390 | medium |
| LANG_TURKISH | 0 | 0 | 17 | 6 | 0.000 | 10.740 | 0.368 | medium |
| LANG_ENGLISH | 0 | 0 | 146 | 43 | 0.000 | 98.620 | 0.325 | low |
| LANG_ARABIC | 0 | 0 | 26 | 5 | 0.000 | 19.290 | 0.258 | low |
| LANG_UKRAINIAN_RUSSIAN | 0 | 0 | 17 | 4 | 0.000 | 13.200 | 0.224 | low |
| IT_SECURITY | 1 | 0 | 2 | 1 | 0.000 | 1.580 | 0.210 | low |
