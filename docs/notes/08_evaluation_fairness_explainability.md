# 08 Evaluation, fairness and explainability (chapters 6.5, 9.2)

## Evaluation principles

1. **Temporal validation only**: no random train/test splits; models are trained on the
   past and tested on later years (person-years 2023-2025, rolling origins for workload).
2. **Every ML model has a simple baseline** (rule-based retirement, logistic regression,
   seasonal naive, SARIMA). This directly answers RQ1 ("how accurately ...") and shows
   whether ML is worth its complexity.
3. **Point accuracy and calibration of uncertainty**: log loss, Brier, ROC/PR-AUC,
   WAPE/MASE, and interval coverage.

## Fairness check (exit model, test years)

Groups: gender, civil servant vs. public employee, full-time vs. part-time. Per group:
observed rate, mean predicted probability (calibration-in-the-large), ROC-AUC, true- and
false-positive rate at a threshold. The production model does **not** use gender; a
comparison model with gender shows whether "fairness through unawareness" costs anything.

Results (results.md 1.3):

- Retirement: discrimination is equally high in all groups (AUC 0.99). Calibration ratios
  0.87 (men) to 1.19 (women); with 17-18 events per group this is within sampling noise.
  Adding gender changes nothing; the model uses age and pension rules.
- Other exits: the model **over-predicts exits of civil servants (only 2 events in the
  test years)** and under-predicts men (see results.md 1.3 for the current ratios). Group differences in base rates are real in the
  data (civil servants rarely resign), but the small numbers make this the area where a
  fairness review is most needed.
- Discussion for chapter 9: predictions about individuals' exits could influence
  decisions about them (e.g. training investment, promotion), which would be algorithmic
  management in the sense of Yeung (2018). Recommendation: show exit risks only aggregated
  per office/skill in the dashboard; individual risks only for succession planning of key
  posts, with access control, information to staff (GDPR Art. 13/14) and no automated
  decisions (Art. 22 GDPR). Under the EU AI Act, AI used for decisions on promotion,
  termination or task allocation of workers is high-risk (Annex III, point 4); a planning
  tool that only aggregates is arguably outside that, which is a design argument for
  aggregation.

## Explainability

- The dashboard follows this: no per-person output exists any more. For key and leadership
  posts the pipeline writes only post-level risk bands (`outputs/key_position_risk.csv`:
  high / medium / low, no employee id, no age).
- SHAP (Lundberg & Lee, 2017) for the exit model: global importance and beeswarm plots in
  `reports/figures/`. The dashboard can show "why" for an office forecast (e.g. "11 staff
  reach the statutory age in 2030").
- Workload models are explainable by construction (trend + season for SARIMA; lags and
  season for LightGBM). The ensemble is shown together with its members.
- Model card information (data, period, metrics, limitations) is in these notes and in
  `reports/results.md`, which can feed the dashboard's "Model & ethics" page.
