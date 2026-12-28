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
  0.87 (men) to 1.19 (women); with 17-18 events per group this is within sampling noise. A test with so few events cannot prove
  fairness; it only shows no large difference.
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
  termination or task allocation based on personal traits is high-risk (Annex III, point 4). A
  planning tool that only shows totals is arguably outside that, but **this must be argued, not
  assumed**: the model computes exit probabilities per person internally, and Annex III systems
  that profile natural persons always count as high-risk (Art. 6(3)). The duties for Annex III
  systems apply from 2 December 2027 (moved from August 2026 by Regulation (EU) 2026/1744).
- Staff council: LPVG NRW section 72(3) no. 1 (automated processing of employee data) and no. 2
  (technical systems suited to monitoring) give a right of co-determination.

## Explainability

- The dashboard shows totals. **Exception: key and leadership posts** get a risk band and a likely
  year (`outputs/key_position_risk.csv`, no employee id, no age). Each such post has exactly one
  holder, so "Head of Social Services, high, from 2029" is personal data and a statement about an
  individual. Do not write "no individual-level output"; discuss it as a deliberate trade-off
  (succession planning vs. privacy) with restricted access.
- SHAP (Lundberg & Lee, 2017) for the exit model: global importance and beeswarm plots in
  `reports/figures/`. The dashboard can show "why" for an office forecast (e.g. "11 staff
  reach the statutory age in 2030").
- Workload models are explainable by construction (trend + season for SARIMA; lags and
  season for LightGBM). The ensemble is shown together with its members.
- Model card information (data, period, metrics, limitations) is in these notes and in
  `reports/results.md`, which can feed the dashboard's "Model & ethics" page.
