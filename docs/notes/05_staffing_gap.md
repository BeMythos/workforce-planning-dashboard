# 05 Staffing gap (demand vs. capacity)

Implements the "gap" step of the process flow. Module `gap.py`, output
`outputs/capacity_gap_forecast.csv`, figure `capacity_gap_offices.png`.

## Method

For each office and month (Dec 2026 - Nov 2028), 1,000 simulation runs:

- **Capacity** starts at the effective FTE of November 2026. Exits come from the exit-model
  Monte Carlo (exit month drawn uniformly within the year). The leaver's FTE is lost from the
  following month. Posts are refilled after a time-to-fill drawn from the office's vacancies
  filled since 2021 (empirical distribution); the new hire works at 50 % during the post's
  onboarding months. Posts flagged "kw" (abolished when vacated) are not refilled.
- **Demand** is drawn from a log-normal per office and month that matches the forecast
  median and 80 % interval. One common shock per run keeps months correlated.
- Utilisation = demand / capacity; P(overload) = share of runs with utilisation > 1.0.

## Results (baseline)

- Immigration Office (34) and Social Services (50) are overloaded in every month (median
  utilisation about 1.37); this continues the trend since 2022 (utilisation 1.2-1.4) and is
  driven by demand, not only by exits.
- Central Services (10) and Public Order (32) are above 1 in most months.
- Citizens' Services (33) and Building Control (63) stay below 1.
- Scenarios: "demand surge" (+15 %) pushes 33 and 63 into overload in 12-15 of 24
  months; "labour shortage" adds 1-2 FTE of gap per office; "more early retirement" changes
  little within two years because most retirements in that window are already near the
  statutory age.

## Simplifications (for 10.4)

- New posts and reorganisations are not modelled; replacements have the leaver's FTE.
- Office demand sums case-type quantiles (perfect correlation assumption, conservative).
- The utilisation scale is relative: about 0.8 was "normal" in 2012-2014 (note 02).
