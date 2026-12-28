# workforce-planning-dashboard

Prototype of an AI-supported predictive workforce planning system for a German municipal
administration (university project, ITSP WS 26/27).

## Dashboard starten (Mac, Schritt für Schritt)

Das Dashboard zeigt die fertigen Prognosen aus `outputs/`. Zum Ansehen muss nichts neu
berechnet werden.

**1. Python installieren (einmalig).** Auf <https://www.python.org/downloads/> die aktuelle
Version für macOS herunterladen und das Installationsprogramm durchklicken. Danach im
Programme-Ordner unter „Python 3.x" einmal `Install Certificates.command` doppelklicken.

**2. Projekt herunterladen.** Auf GitHub (eingeloggt) das Repository öffnen, oben links den
richtigen Branch wählen, dann **Code → Download ZIP**. Die ZIP-Datei im Finder doppelklicken,
sie wird zu einem Ordner entpackt. Wer Git nutzt, kann stattdessen klonen:
`git clone https://github.com/BeMythos/workforce-planning-dashboard.git`

**3. Dashboard starten.** Zwei Wege:

- *Einfach:* Terminal öffnen, `cd ` tippen, den Projektordner ins Fenster ziehen, Enter,
  dann `bash start_dashboard.command`. Der erste Start richtet alles ein (1–2 Minuten),
  danach öffnet sich der Browser. Ein Doppelklick auf `start_dashboard.command` blockiert
  macOS bei Dateien aus dem Internet („nicht geöffnet“): dann **Fertig** klicken (nicht
  Papierkorb) und einmalig unter **Systemeinstellungen → Datenschutz & Sicherheit →
  Trotzdem öffnen** erlauben.
- *Im Terminal:* Programm **Terminal** öffnen (Spotlight: `Cmd + Leertaste`, „Terminal").
  `cd ` tippen (mit Leerzeichen), den Projektordner aus dem Finder ins Terminal-Fenster
  ziehen und Enter drücken. Dann nacheinander:

  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  pip install -r requirements-app.txt
  streamlit run app/app.py
  ```

Der Browser öffnet sich unter <http://localhost:8501>. Das Terminal-Fenster offen lassen;
`Ctrl + C` beendet das Dashboard. Beim nächsten Mal reichen
`source .venv/bin/activate` und `streamlit run app/app.py` (oder wieder der Doppelklick).

**Falls nur eine leere Seite erscheint:** im Terminal prüfen, ob eine rote Fehlermeldung steht,
und die Adresse <http://localhost:8501> in Chrome oder Firefox öffnen. Safari zeigt Streamlit
gelegentlich erst nach einem Neuladen (`Cmd + R`) an.

**Aufbau.** Links wählt man Sprache (Deutsch/Englisch), Organisationseinheit und Szenario; die
Auswahl gilt für alle Seiten. Oben stehen die Seiten:

| Seite | Inhalt |
|---|---|
| Übersicht | Kennzahlen, „Das Wichtigste in Kürze“, Bedarf vs. Kapazität, Ampel je Amt |
| Renteneintritte | Abgänge je Jahr mit Spanne vs. klassischem Verfahren, Altersstruktur, Schlüsselstellen |
| Arbeitslast | Bedarf vs. Kapazität, Überlastungswahrscheinlichkeit je Monat, Fallzahlprognosen, Genauigkeit |
| Kompetenzen | Qualifizierte Beschäftigte je Kompetenz vs. Bedarf, Risikotabelle, Verlauf |
| Szenarien vergleichen | Alle vier Szenarien nebeneinander |
| Modell und Ethik | Prozessdiagramm, Modellgüte, Steckbrief, Fairness, SHAP, Ethik-Grundsätze |
| Usability-Test | Sechs Testaufgaben und SUS-Fragebogen; speichert in `usability/responses.csv` |

Screenshots aller Seiten (Deutsch und Englisch) liegen in `reports/dashboard_screenshots/`.

## Usability-Test durchführen

1. Ablauf und Lösungsschlüssel: [`docs/usability/moderator_guide.md`](docs/usability/moderator_guide.md).
2. Jede Testperson bearbeitet im Dashboard die Seite **Usability-Test** und speichert.
3. Auswertung (SUS-Score, Konfidenzintervall, Note, Aufgabenerfolg, Grafiken):

   ```bash
   pip install -e .
   python -m wfp.usability     # schreibt reports/usability/results.md und PNGs
   ```

**Optional: Modelle neu berechnen** (z. B. nach Änderungen an Daten oder Code, dauert
etwa 4 Minuten):

```bash
pip install -e ".[dev]"
python -m wfp.pipeline
```

## Forecasting models

The package in `src/wfp` implements the forecasting pipeline on top of the database:

| Task | Models compared | Chosen | Uncertainty |
|---|---|---|---|
| Retirements and other exits (per person and year) | statutory-age rule, extended rule (45-year pension), logistic regression, **Random Forest**, LightGBM | Random Forest (lowest CV log loss) | Monte Carlo over individual hazard curves |
| Workload (cases per case type and month) | seasonal naive, SARIMA, Prophet, global LightGBM, **SARIMA + LightGBM ensemble** | ensemble (lowest backtest WAPE) | model intervals, conformalised quantile regression |
| Staffing gap per office | demand forecast vs. simulated capacity (exits, time-to-fill, onboarding) | | Monte Carlo, P(overload) |
| Skill shortages | skill inventory x exit-model Monte Carlo, with and without replacement | | Monte Carlo, P(shortage) |

Evaluation uses temporal hold-outs and rolling-origin backtests, interval coverage, a
group fairness check and SHAP explanations. Four scenarios (baseline, more early retirement,
labour shortage, demand surge) are computed for the dashboard.

```bash
pip install -e ".[dev]"
python -m wfp.pipeline     # about 4 minutes; writes outputs/, reports/figures/, reports/metrics/
pip install -e ".[dev,app]"
pytest                     # model tests and dashboard smoke tests (every page, DE/EN, all scenarios)
# optional browser test with Playwright while the dashboard runs:
node tests/e2e/dashboard.e2e.js
```

- `app/app.py`: Streamlit dashboard entry point; pages in `app/views/`, layout in `app/ui.py`,
  data access in `app/store.py`, texts (DE/EN) in `app/texts.py`, process diagram in `app/flow.py`
- `src/wfp/usability.py`: SUS scoring and the usability evaluation report
- `outputs/`: forecast tables for the dashboard
- `reports/results.md`: all results (generated)
- `reports/robustness.md`: bootstrap intervals, replication in 12 other synthetic cities and comparison
  with the generator's own future (`python -m wfp.robustness`, under 1 minute)
- `docs/notes/`: modelling notes, decisions and limitations for writing the report

## Synthetic HR database

`data/musterstadt_hr.db` is a SQLite database with fully synthetic data for the fictional
**Stadtverwaltung Musterstadt**, a "kreisfreie Stadt" in North Rhine-Westphalia with about
250,000 inhabitants. It covers six offices and looks like a pseudonymised export from an HR
system (SAP HCM / LOGA) plus a case-management reporting system. No real persons are included,
and employees are identified only by a personnel number.

Regenerate it (Python 3.10+, standard library only; the fixed seed makes it reproducible):

```bash
python data/generate_synthetic_hr_db.py            # writes data/musterstadt_hr.db
python data/generate_synthetic_hr_db.py --seed 42  # a different but equally plausible city
```

### Key figures (snapshot 2026-11-30)

| Metric | Value |
|---|---|
| Active employees | 425 (about 395 FTE) |
| Employees incl. former (since 2012) | 800 |
| Positions (Stellen), incl. abolished | 471 |
| Average age / share aged 55+ | 43.9 years / 27% |
| Women / part-time / civil servants | 65% / 24% / 24% |
| Open vacancies | 28 |
| Monthly case series | 17 case types, 2012-01 to 2026-11 |

### How the data is generated

A monthly agent-based simulation runs from 2012-01 (HR system migration, start of the event
history) to 2026-11:

- **Starting population** with a baby-boomer heavy age structure, so the large retirement wave
  falls into the forecast horizon up to about 2035.
- **Retirement** follows the German rules: the regular retirement age rises stepwise from 65 to
  67 (SGB VI, same limits for NRW civil servants), early retirement for people with 45
  contribution years (63 rising to 65), early retirement with deductions from 63, and deferred
  retirement for some civil servants. All rules are stored in `retirement_rules`.
- **Other exits** come from age- and tenure-dependent hazards: disability, resignation (higher
  for young staff, IT, engineers and the Immigration Office, and higher since 2019), transfer to
  another public employer (mainly civil servants), end of fixed-term contracts and death.
- **Vacancies** are filled after a log-normal time-to-fill (median between 3 and 10 months depending
  on the job, longer since 2021, about 6 months on average). Some planned retirements are posted
  six months in advance, and some posts are filled internally, which opens a chain vacancy. New
  staff need 3 to 12 months of onboarding at 50% productivity.
- **Organisational changes** reflect real events: surge posts for the refugee migration in
  2015/16 and for Ukraine in 2022 (fixed-term funding, abolished when vacated), more enforcement
  staff in 2017 and 2020, IT and digitalisation posts from 2019, the Wohngeld-Plus reform in 2023
  and the nationality law reform in 2024.
- **Case numbers** have seasonality, trends and shocks (COVID-19, ID card renewal waves,
  2015/16 and 2022 migration, Wohngeld-Plus, building slump since 2022). Cases closed depend on
  the simulated effective staff capacity, so backlogs and processing times rise when offices
  are understaffed. The standard minutes per case are calibrated so that 2012 to 2014 run at
  about 92% utilisation.

### Schema

| Table | Content | Main use in the models |
|---|---|---|
| `org_units` | 6 offices (KGSt numbers 10, 32, 33, 34, 50, 63) with German and English names | Grouping |
| `positions` | Posts (Stellen) with career track (eD/mD/gD/hD), civil servant or TVöD designation, A- and E-grade, leadership/key flag, kw flag, onboarding months, validity period | Capacity, Markov states, key-position risk |
| `employees` | One row per person: gender, birth date, hire date, status (civil servant / public employee), contract type, exit date and exit reason, current or last position, grade and FTE | Survival analysis (Cox, Random Survival Forest), retirement projection |
| `assignments` | Who held which position when, including the end of onboarding | Headcount and effective FTE at any date |
| `employment_events` | Event history since 2012 (`INITIAL_STATE`, `HIRE`, `PROMOTION`, `INTERNAL_TRANSFER`, `FTE_CHANGE`, `CONTRACT_CONVERSION`, `EXIT`) with the state after the event | Markov manpower model (transition rates) |
| `recruitments` | Every vacancy: trigger, vacancy, posting and fill date, internal or external fill, number of applicants, status | Time-to-fill distribution, vacancy simulation |
| `skills`, `employee_skills`, `position_skill_requirements` | 26 skills with proficiency 1 to 4; critical skills held by very few, mostly older employees | Skill-shortage and knowledge-loss risk |
| `case_types`, `case_volumes_monthly` | Received and closed cases, backlog and average processing days per month, standard minutes per case | SARIMA/Prophet workload forecast, FTE demand |
| `retirement_rules` | Retirement ages by birth year (1940 to 1995) | Rule-based retirement projection |
| `planning_parameters` | Snapshot date, time-to-fill and training assumptions, productive minutes per FTE | Dashboard defaults |
| `v_active_employees` (view) | Active staff at the snapshot with age, position and office | Dashboard |

Notes for modelling:

- People hired before 2012 appear with an `INITIAL_STATE` event on 2012-01-01. Their careers
  before that are only visible through `hire_date`, so survival models should treat them as
  left-truncated.
- Dates are ISO strings (`YYYY-MM-DD`). Exits happen at the end of a month and hires on the
  first of a month.
- The FTE demand of an office per month is
  `cases_received × standard_minutes_per_case / productive_minutes_per_fte_month`.
