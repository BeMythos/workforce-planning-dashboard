# 06 Skill-shortage model (chapter 6.3)

## Why not a decision tree on "shortage" labels

The outline planned decision trees. A supervised model needs historical examples of
shortages; with 26 skills and 14 years there would be only about 360 skill-years, and the
label would depend on vacancies more than on the skill itself. Instead the skill forecast
is built bottom-up from the individual exit risk of the **Random Forest exit model**, which
is trained on about 5,500 person-years. This uses the ML model where there is enough data
and keeps the skill forecast explainable (which people hold the skill, how old they are).
Similar bottom-up "skills inventory + attrition" logic is common in strategic workforce
planning (e.g. OECD 2021 on strategic workforce planning in the public service; KGSt
reports on demographic risk analysis).

## Method

1. Skill inventory at the snapshot: active employees with proficiency >= the lowest
   required level of that skill ("qualified holders").
2. Demand: number of valid posts that require the skill.
3. Monte Carlo (2,000 runs) over the exit-model hazard curves: who is still employed at the
   end of each year 2027-2036.
4. Two views: **no replacement** (knowledge loss: how many of today's holders remain) and
   **with replacement** (a successor on a post that requires the skill becomes qualified after
   time-to-fill + learning period). Vacancies open at the snapshot and staff still
   learning on such a post count in the same way. Level 2 takes the onboarding months, level 3
   36 months (nobody in the data has it earlier). Because successors leave as well (8 % a year in
   the first five years), only the share 1 / (1 + rate x replacement time) of them is counted.
5. Shortage = qualified holders cover less than 85 % of the posts requiring the skill
   (today most skills are at 85-95 % coverage because of vacancies and onboarding, so
   "fewer holders than posts" would flag every skill).
6. Risk level (five-year view, end of 2031): high if P(shortage) >= 0.5 or a critical skill
   loses half of today's holders; medium if P(shortage) >= 0.2 or knowledge loss >= 35 %.

## Results

- **Backtest** (holders on 1 Jan 2023 still employed on 1 Jan 2026, 26 skills): Random
  Forest MAE 1.09 holders per skill, bias -0.1, 80 % interval coverage 88 %; rule-based
  projection MAE 2.85, extended rule 2.62, both with systematic overestimation (they ignore
  resignations). This is where the ML exit model clearly pays off.
- **Risk by 2031** (baseline, posts are refilled): no skill has a shortage probability above 25 %.
  High: public procurement (critical, 87 % of today's knowledge lost, no post formally requires
  it). Medium: building law (23 %), nationality law (20 %, critical), leadership (16 %, but 42 % of
  today's holders leave, 11 of 21 are 55+), SAP HCM, specialist software, Turkish. Structural and
  fire safety review (19 %, only 2 holders for 3 posts today) is just below the limit.
- Without refilling, 20-42 % of the holders of most required skills are gone by 2031. The main
  message is therefore **knowledge transfer and timely refilling**, not a general shortage.
- Full ranking: `outputs/skill_risk_ranking.csv`; figure `skill_supply_vs_demand.png`.

## Correction in the final review

The first version treated today's vacancies as empty forever and staff in onboarding as never
qualified. Skills with several vacant posts (IT network 23 holders for 28 posts) therefore got a
shortage probability of 100 % by construction, and nine skills were "high risk". **Do not use
those earlier numbers.** Against the generator's own future to 2031 the corrected model is off by
0.8 holders per skill on average (one-off check in the review, not part of robustness.md). It is too optimistic for leadership (21.8 vs. 20.2 holders),
because internal promotions and moves are not modelled: mention leadership as a risk.

## Limitations

- Proficiency levels are only stored once per person (note 02).
- Successors are assumed to reach the required level; training capacity is not limited.
- Skills not required by any post (languages, procurement) only get the knowledge-loss view.
