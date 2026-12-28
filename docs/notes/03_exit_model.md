# 03 Retirement and exit model (chapter 6.1)

## Approach

Discrete-time competing-risk model (Allison, 1982; Singer & Willett, 2003) estimated as a
multiclass classifier on the person-year panel: for each person and year, P(stay),
P(retirement), P(other exit). To forecast several years, the one-year model is applied
repeatedly with features aged by one year at a time (age +1, tenure +1, months to
retirement age -12); the result is a hazard curve per person. A Monte Carlo simulation
over these curves gives distributions of exits per office and year (note 07).

Why this design:
- It uses standard classifiers from the literature, so ML models and the logistic baseline
  can be compared on equal terms.
- It handles two exit types at once (retirement vs. resignation/other), which the skill
  and capacity models need.
- Turnover / attrition prediction with tree ensembles is the most common method in
  predictive HR analytics (e.g. Zhao et al., 2018; Punnoose & Ajit, 2016), and Random Forest
  is the standard well-calibrated ensemble (Breiman, 2001).

## Models compared

| Model | Role | Settings |
|---|---|---|
| Rule-based | classic HR practice: everybody retires at the statutory age | no fitting |
| Multinomial logistic regression | statistical baseline (outline v2) | standardised features, L2, C tuned |
| Random Forest | ML model | 500 trees, `min_samples_leaf` and `max_features` tuned |
| LightGBM | ML model (gradient boosting) | learning rate 0.03, subsampling 0.8, `num_leaves`, `n_estimators`, `min_child_samples` tuned |

**Tuning**: expanding-window time-series CV inside the training years (train on years < t,
validate on t, t = 2017-2022), criterion mean multiclass log loss. Grids in
`exit_model.PARAM_GRIDS`, full tables in `reports/metrics/exit_tuning_*.csv`.

**Model selection**: lowest CV log loss, decided *before* looking at the test years. This
picked **Random Forest** (CV log loss 0.2038 vs. logit 0.2043 and LightGBM 0.2075; the differences are small).

**Test**: temporal hold-out 2023-2025 (1,252 person-years, 35 retirements, 55 other exits).

## Results (see results.md 1.1-1.5)

- Retirement within 12 months: ROC-AUC 0.994 (RF) and 0.994 (LightGBM) vs. 0.989 (logit)
  and 0.857 (rule). The bigger difference is in **PR-AUC 0.89 (RF/LightGBM) vs. 0.78
  (logit) and 0.72 (rule)** and in the Brier score (0.008 vs. 0.013): the tree models
  capture the thresholds of the pension rules (eligible at 63 with 45 contribution years,
  at the statutory age otherwise), which a logistic model with linear terms cannot.
- Expected number of retirements in the test years: RF 36.3, LightGBM 34.9, logit 33.4,
  rule 25 vs. 35 observed. **The rule-based projection misses about a third of retirements
  because it ignores early retirement.**
- Other exits (resignation etc.) are much harder: ROC-AUC 0.62-0.69 for all models. The
  logit is on par here; resignations in the generator are mostly random hazards that depend
  smoothly on age, so there is little nonlinearity to learn. This is an honest finding for
  10.1: ML helps most where rules create nonlinearity.
- Three-year backtest from January 2023 (forecast per office and year, Monte Carlo): mean
  absolute error per office-year 0.79 retirements (RF), 0.73 (LightGBM), 0.99 (logit);
  80 % intervals covered 94 % of office-year cells (nominally 80 %; with small integer counts
  the intervals are conservative). The rule projection has a smaller MAE per cell (0.61)
  but no uncertainty information (coverage 50 %) and underestimates the total (30 vs. 35).
  Worth discussing: at office level with only 0-5 retirements per year, deterministic
  rules are competitive on point accuracy; the value of the ML model lies in calibrated
  probabilities, intervals and early retirement.
- Forecast 2027-2036 (all offices, baseline): about 10-13 retirements a year until 2032,
  then falling; 56 retirements and 124 exits in total expected within five years
  (2027-2031) among today's staff.

## Gender is not a model feature

The production models are trained without gender ("fairness through unawareness"). A
comparison model with gender is trained only for the fairness check; it gives practically
the same results (note 08), so leaving gender out costs no accuracy.

## Explainability (SHAP)

TreeSHAP (Lundberg & Lee, 2017; Lundberg et al., 2020) on the Random Forest, test set.
For retirement the top features are months to statutory retirement age, age and months to
the long-insured age, then tenure. Office and contract hardly matter. That is the
desired behaviour: the model reasons like the pension rules. For other exits tenure, age and
fixed-term contracts dominate. Figures: `exit_shap_beeswarm_*.png`,
`exit_shap_importance_*.png`. SHAP values of the Random Forest are on the probability
scale.

## Figures

- `exit_model_comparison.png`: ROC-AUC and PR-AUC by model
- `exit_calibration_retirement.png`: calibration curves (test years)
- `exit_shap_*`: SHAP plots
