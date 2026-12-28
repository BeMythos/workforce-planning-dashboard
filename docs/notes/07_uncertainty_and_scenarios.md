# 07 Uncertainty and scenarios (chapter 6.4, background for 3.4)

Every forecast in the dashboard has an 80 % interval (P10-P90). Three techniques, chosen
by the type of forecast:

| Forecast | Technique | Source of uncertainty captured |
|---|---|---|
| Exits per office/year | Monte Carlo over individual hazard curves (competing risks, 2,000 runs) | who leaves and when (aleatoric) |
| Case volumes | SARIMA / Prophet model intervals; LightGBM quantile regression + split-conformal calibration (CQR) | random variation and model error |
| Gap, skills | Monte Carlo combining exits, time-to-fill, onboarding and demand draws | joint uncertainty |

## Why conformal prediction

Quantile regression alone gives intervals that are often too narrow out of sample.
Split-conformal prediction (Vovk et al., 2005; Angelopoulos & Bates, 2023) adds a margin
from held-out errors that guarantees the nominal coverage under exchangeability. Time
series are not exchangeable, so the guarantee is only approximate; the backtest shows
81 % coverage for 80 % nominal, i.e. it works here.

## Calibration of intervals (backtests)

- Exits per office and year: 94 % coverage (80 % nominal), slightly conservative.
- Case volumes: ensemble 88 %, LightGBM 81 %, SARIMA 86 %, Prophet 61 %.
- Skill holders after 3 years: 88 %.

- Multi-year totals (e.g. 2027-2031) use the quantiles of the simulated totals. Adding up yearly
  P10/P90 values, as an earlier version did, gives 40-74 instead of 53-60 retirements.
- The 53-60 interval contained 78 % of the generator's simulated futures, all exits 90 %.

## What is *not* captured

- Model (epistemic) uncertainty of the exit classifier: the Monte Carlo uses one fitted
  model. Bootstrapping the model would widen intervals; possible extension.
- Structural breaks (new laws, migration waves): handled by scenarios, not by intervals.

## Scenarios (`uncertainty.SCENARIOS`)

| Scenario | Change | Affects |
|---|---|---|
| Baseline | none | |
| More early retirement | retirement hazard x 1.25 | exits, gap, skills |
| Labour shortage | other exits x 1.3, time-to-fill + 4 months | exits, gap, skills |
| Demand surge | case volumes x 1.15 | gap |

The multipliers are planning assumptions, not estimates; in the dashboard they are
fixed presets. Sliders for own assumptions would be a useful extension (human-in-the-loop, 4.3).
