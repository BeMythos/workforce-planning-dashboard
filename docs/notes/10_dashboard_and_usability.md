# 10 Dashboard and usability test

For report chapters 4.2 (process diagram), 7 (dashboard) and 8 (usability evaluation).

## Process diagram (4.2)

`reports/figures/process_flow_de.png` / `_en.png` (also shown on the page "Modell und Ethik"):
Daten → Aufbereitung → KI-Modelle → Unsicherheit → Prüfung → Dashboard → Mensch entscheidet,
with a dashed loop "jährlich mit neuen Daten neu trainieren und prüfen". Point for the text:
the model never decides; the loop back is the governance step (monitoring, retraining).

## Dashboard design (7)

Design principles, each with where it shows up:

| Principle | Implementation |
|---|---|
| Overview first, details on demand (Shneiderman 1996) | Übersicht with 5 KPIs, 3 key points, office tiles; details on separate pages |
| One set of filters for everything | sidebar: language, organisational unit, scenario; header chips repeat the current selection |
| Uncertainty always visible | every number has a "Spanne" (80 % interval); charts show bands or whiskers |
| Plain language for non-experts | guide box (💡) at the top of every page, "So lesen Sie das Dashboard" glossary, help tooltips in tables |
| Traffic lights only for status | red/amber/green reserved for status (critical/watch/stable); series colours fixed blue/orange/aqua/yellow |
| Comparison with the classic method | grey line "Regelaltersgrenze" in the retirement chart; model comparison on "Modell und Ethik" |
| Privacy by design | totals only; key posts get a risk band (personal data, restricted access), age groups < 5 suppressed |
| Bilingual | German default, English switch; selection kept when switching |

Pages: Übersicht, Renteneintritte, Arbeitslast, Kompetenzen, Szenarien vergleichen, Modell und
Ethik, Usability-Test. Screenshots: `reports/dashboard_screenshots/{de,en}_*.png`.

Status rule for an office (tile colour): critical if P(overload) > 50 % in at least 12 of the
next 24 months; watch if in at least 3 months or median utilisation 2027 > 95 %; otherwise stable.

Skill risk (2031): high if P(shortage) ≥ 50 % or (critical skill and ≥ 50 % of today's holders
gone without replacement); medium if P(shortage) ≥ 20 % or knowledge loss ≥ 35 %.

## Usability test (8)

- Instrument: 6 realistic tasks (one per planning question), Single Ease Question after each,
  SUS questionnaire (10 items), free comment. Built into the dashboard so every participant gets
  the same wording; answers go to `usability/responses.csv` with a participant code only.
- Protocol and answer key: `docs/usability/moderator_guide.md`.
- Evaluation: `python -m wfp.usability` → `reports/usability/results.md`, `sus_scores.png`,
  `task_success.png`. SUS per person: odd items x − 1, even items 5 − x, sum × 2.5; mean with
  t-based 95 % CI; grade after Sauro & Lewis (2016), adjective after Bangor et al. (2009).
- **Status:** the instrument and evaluation are finished and tested (unit test with synthetic
  answers, browser test saves a response). The real sessions with 5–8 people still have to be
  run; until then `reports/usability/results.md` contains only the answer key. Do not report
  SUS numbers before the sessions took place.

## Technical quality

- `pytest`: 12 model tests + 32 dashboard tests (every page in DE/EN and four scenario/office
  combinations renders without an exception; SUS scoring; report generation).
- `tests/e2e/dashboard.e2e.js` (Playwright): fills and saves the questionnaire, switches
  scenario and language, opens every page and checks that no error is shown.
