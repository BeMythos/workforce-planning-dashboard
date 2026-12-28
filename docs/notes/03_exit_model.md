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
| Extended rule | fairer benchmark: people hired by age 22 leave at the 45-year pension age, all others at the statutory age | no fitting; the age limit is an assumption because contribution years are not in the data |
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
  rule 25 vs. 35 observed. The statutory-age rule misses about a third of retirements
  because it ignores early retirement. **This is a weakness of that simple rule, not proof that
  ML is needed:** the extended rule also expects 35.0 (27 of its 35 persons are correct).
- **What ML adds is ranking and probabilities.** The extended rule has the right total but a PR-AUC
  of only 0.60, because it cannot say who is likely and who is not. Note that PR-AUC treats rules
  harshly: a yes/no rule has only one operating point.
- **Sampling error** (reports/robustness.md): with 35 events the 95 % bootstrap interval of the RF
  PR-AUC is 0.81-0.96. RF minus logit is +0.11 (0.04 to 0.21), so that difference is real. RF minus
  LightGBM is 0.00 (-0.02 to 0.02): **the two are equally good**, do not claim RF is better.
- **Replication** in 12 other synthetic cities: mean PR-AUC RF 0.81, LightGBM 0.82, logit 0.73,
  rule 0.62. RF beats logit in 12 of 12 cities, LightGBM only in 2 of 12. The 0.89 of our city is at
  the upper end; quote 0.81 as the typical value.
- Other exits (resignation etc.) are much harder: ROC-AUC 0.62-0.69 for all models. The
  logit is on par here; resignations in the generator are mostly random hazards that depend
  smoothly on age, so there is little nonlinearity to learn. This is an honest finding for
  10.1: ML helps most where rules create nonlinearity.
- Three-year backtest from January 2023 (forecast per office and year, Monte Carlo): mean
  absolute error per office-year 0.79 retirements (RF), 0.73 (LightGBM), 0.99 (logit);
  80 % intervals covered 94 % of office-year cells (nominally 80 %; with small integer counts
  the intervals are conservative). **Both rules have a smaller MAE per cell** (statutory
  age 0.61, extended rule 0.56). The statutory rule underestimates the total (30 vs. 35), the
  extended rule hits it (35). Conclusion for RQ1: for plain head counts per office a good rule is
  as accurate as ML; the ML model is needed for probabilities, intervals, other exits and skills.
  The extended rule was added in the final review by someone who knew the data generator, so its
  result is an optimistic benchmark.
- Forecast 2027-2036 (all offices, baseline): about 10-13 retirements a year until 2032,
  then falling; 56 retirements (80 % interval 53-60) and 124
  exits (114-133) expected within five years (2027-2031) among today's staff. Letting the data
  generator run on gives 54 retirements and 125 exits on average (reports/robustness.md).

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
