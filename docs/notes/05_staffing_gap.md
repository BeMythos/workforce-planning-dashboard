# 05 Staffing gap (demand vs. capacity)

Implements the "gap" step of the process flow. Module `gap.py`, output
`outputs/capacity_gap_forecast.csv`, figure `capacity_gap_offices.png`.

## Method

For each office and month (Dec 2026 - Nov 2028), 1,000 simulation runs:

- **Capacity** starts from the staff of 30 November 2026. People in onboarding count 50 % until
  their known onboarding end. The 28 vacancies open at the snapshot are filled after the rest of
  their time-to-fill (drawn from the office's vacancies filled since 2021, given how long the post
  is already vacant). Exits come from the exit-model Monte Carlo (month drawn uniformly within the
  year); leavers are replaced after a drawn time-to-fill, and new staff work at 50 % during the
  post's onboarding. Posts flagged "kw" (abolished when vacated) are not refilled.
- **Demand** is drawn from a log-normal per office and month that matches the forecast
  median and 80 % interval. One common shock per run keeps months correlated.
- Utilisation = demand / capacity; P(overload) = share of runs with utilisation > 1.0.

## Results (baseline)

- Immigration Office (34) and Social Services (50) are overloaded in all 24 months (mean
  utilisation 1.34 and 1.32). This continues the trend since 2022 and is driven by demand.
- Central Services (10) is slightly above 1 (1.05; P(overload) > 50 % in 19 months). Public Order
  (32) is at the limit (0.99; 10 months).
- Citizens' Services (33, 0.79) and Building Control (63, 0.80) have reserves in every scenario
  except single months of the demand surge in 63.
- Scenarios: "demand surge" (+15 %) makes 10 and 32 overloaded as well (24 and 21 months);
  "labour shortage" adds roughly 1-3 FTE to the largest gap of an office; "more early
  retirement" changes almost nothing within two years.

## Correction in the final review

The first version started from the effective FTE of November 2026 and never filled the 28 open
vacancies nor let people finish their onboarding. It underestimated capacity by up to 11 % in
the second year and reported Public Order as critical (18 instead of 10 months). The corrected
projection matches the generator's own future within about 2 % (reports/robustness.md).

## How far does "overload" depend on the threshold?

The standard minutes per case were calibrated for 2012-2014; productivity gains since then are not
in the formula, so utilisation is somewhat too high in later years. The backlog is an independent
check: it grew strongly in 34 and 50 in 2022-2025 and stayed low in the other offices. With a
stricter threshold of 1.15, offices 34 (23 of 24 months) and 50 (24) stay overloaded, 10 drops to
2 months and 32 to none. **Robust statement for the report: 34 and 50 are overloaded; 10 and 32 are
borderline.** In 2026 the backlog of 34 and 50 stopped growing (closed = received), partly through the
overtime built into the data, so write "sustained high load", not "collapse".

## Simplifications (for 10.4)

- New posts and reorganisations are not modelled; replacements have the leaver's FTE.
- Office demand sums case-type quantiles (perfect correlation assumption, conservative).
- The utilisation scale is relative: about 0.8 was "normal" in 2012-2014 (note 02).
- The interval contains no model uncertainty: it covers 55-79 % of the generator's simulated
  office-months instead of 80 %, so it is somewhat too narrow.
- Successors who leave again within the 24 months and exits in December 2026 are ignored.
