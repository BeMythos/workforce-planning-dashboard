# 02 Data preparation

Source: `data/musterstadt_hr.db` (see the main README for how the data is generated).
Snapshot 30 Nov 2026, event history since 1 Jan 2012.

## Person-year panel (exit model)

- One row per employee who is active on 1 January of a year, years 2012-2025
  (5,488 person-years). 2026 is not used as a label year because it is not complete.
- **State at the origin** is rebuilt from `employment_events` (last event on or before
  1 January): office, post, pay grade, FTE, contract type. This avoids look-ahead: the
  `employees` table only holds the *current/last* state.
- **Label**: what happens in the following 12 months: 0 stay, 1 retirement (regular or
  early), 2 other exit (resignation, transfer, end of fixed term, disability retirement,
  death). Disability retirement is put into "other" because it is a health hazard, not a
  planned age-based retirement.
- Class counts per year: about 4-17 retirements and 5-22 other exits a year, so the
  classes are imbalanced (retirement about 2 % of rows). No resampling was used because
  the forecasts need calibrated probabilities, not a balanced classifier.

### Features (all known at the origin)

| Feature | Why |
|---|---|
| age, tenure, age at hire | life-cycle and career stage |
| months to statutory retirement age | from `retirement_rules` by birth year (65 -> 67 step-up) |
| months to "long-insured" age | 45 contribution years rule (63 -> 65); age at hire approximates contribution years |
| career track (eD/mD/gD/hD, ordinal), civil servant | different pension systems and exit behaviour |
| FTE, part-time, fixed-term contract | contract situation |
| leadership post, key position, temporary surge post | post characteristics |
| promotions since 2012 | career progress (only visible since 2012) |
| office (one-hot) | organisational differences |
| female | **sensitive attribute**, not used by the production models; only in a comparison model for the fairness check (note 08) |

Birth years after 1995 are outside the rule table and get the latest rule (67 / 65).

## Workload series

- `case_volumes_monthly.cases_received` for 17 case types, Jan 2012 - Nov 2026 (179
  months). Models use log1p(volumes).
- `SKILLED_WORKER_ENTRY` is zero before 2020 (new law), which is why logs are taken with
  log1p.
- FTE demand per office = cases x standard minutes / 7,950 productive minutes per FTE-month
  (formula from the data README).

## Capacity

- Effective FTE per office and month from `assignments` and the FTE history in
  `employment_events`; people in onboarding count with 50 % productivity
  (`planning_parameters.onboarding_productivity`).
- Utilisation (demand FTE / effective FTE) was about 0.8 in 2012-2014, which corresponds
  to the generator's calibration of 92 % because the README formula ignores holidays and
  the productivity gains since 2016. **Use 0.8 as "normal" and 1.0 as "overloaded"** when
  interpreting it in the report.

## Skills

- `employee_skills` stores one proficiency level per person (at exit or snapshot); for
  past dates the skill counts as held from `acquired_date` with that stored level. This
  slightly overstates historical proficiency (limitation for 5.3).
- A holder is "qualified" when the level is at least the lowest level any post requires for
  that skill. Demand = number of posts valid at the date that require the skill (vacant
  posts included).

## Things to mention in 5.3 (limitations / data protection)

- Synthetic data: the models can only rediscover rules the generator contains (statutory
  ages, hazards). Accuracy on real data would be lower, especially for resignations.
- No names; personnel numbers are pseudonymous; the models never use the personnel number.
- Small data: about 35 retirements in the three test years. Metrics have wide sampling
  error; differences of a few points in AUC are not meaningful.
- Careers before 2012 are only visible through the hire date (left truncation).
