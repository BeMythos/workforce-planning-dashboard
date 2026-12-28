"""German and English interface texts."""

TEXT = {
    "de": {
        "app_title": "Personalplanung Musterstadt",
        "hero_title": "Vorausschauende Personalplanung",
        "hero_lead": "Stadtverwaltung Musterstadt · KI-gestützte Prognosen für Renteneintritte, "
                     "Arbeitslast und Kompetenzen, jeweils mit Unsicherheit.",
        "tag_data": "Datenstand 30.11.2026", "tag_synth": "Synthetische Daten", "tag_proto": "Prototyp",
        "nav": {"overview": "Übersicht", "retirements": "Renteneintritte", "workload": "Arbeitslast",
                "skills": "Kompetenzen", "scenarios": "Szenarien vergleichen",
                "model": "Modell und Ethik", "usability": "Usability-Test"},
        "filters": "Auswahl", "org": "Organisationseinheit", "all_org": "Gesamtverwaltung",
        "scenario": "Szenario", "language": "Sprache",
        "scen": {"baseline": "Basisszenario", "early_retirement": "Mehr Frühverrentung",
                 "labour_shortage": "Fachkräftemangel", "demand_surge": "Nachfrageschub"},
        "scen_help": {
            "baseline": "Die bisherige Entwicklung setzt sich fort.",
            "early_retirement": "Die Wahrscheinlichkeit, in Rente zu gehen, ist in jedem Jahr 25 % höher.",
            "labour_shortage": "30 % mehr Kündigungen und Wechsel, Stellen sind 4 Monate länger unbesetzt.",
            "demand_surge": "15 % mehr Fälle in allen Ämtern."},
        "help_title": "So lesen Sie das Dashboard",
        "help_body": (
            "**Spanne / 80-%-Intervall:** Mit 80 % Wahrscheinlichkeit liegt der echte Wert in diesem "
            "Bereich. Voraussetzung: Die Zusammenhänge der letzten Jahre gelten weiter. Die Linie oder Zahl in der "
            "Mitte ist der erwartete (mittlere) Wert.\n\n"
            "**VZÄ:** Vollzeitäquivalente. Zwei Halbtagskräfte sind 1 VZÄ.\n\n"
            "**Auslastung:** Personalbedarf aus den Fallzahlen geteilt durch die verfügbare Kapazität. "
            "Über 100 % heißt: mehr Arbeit als Personal.\n\n"
            "**Szenario:** Eine Annahme über die Zukunft. Wechseln Sie links, um zu sehen, wie "
            "sich die Zahlen ändern.\n\n"
            "Alle Werte sind Planungshinweise und ersetzen keine Entscheidung."),
        "footer": "Prototyp für die Lehrveranstaltung ITSP WS 26/27 · synthetische Daten, keine echten Personen",
        "ov_guide": "Hier sehen Sie auf einen Blick, wo in den nächsten Jahren Personal fehlt. "
                    "Details stehen in den Bereichen im Menü oben.",
        "kpi_ret": "Renteneintritte 2027–2031", "kpi_exit": "Abgänge gesamt 2027–2031",
        "kpi_over": "Ämter mit Überlastungsrisiko", "kpi_skills": "Kompetenzen mit hohem Risiko",
        "kpi_staff": "Beschäftigte heute", "range": "Spanne",
        "of_offices": "von {n} Ämtern", "of_skills": "von {n} Kompetenzen",
        "fte_today": "{fte} VZÄ",
        "insights": "Das Wichtigste in Kürze",
        "ins_ret": "Rentenwelle", "ins_ret_body": "Bis 2031 gehen voraussichtlich {n} Beschäftigte in Rente, "
                   "am meisten im Jahr {peak}. Das klassische Verfahren (Rente genau mit der "
                   "Regelaltersgrenze) würde für 2027–2029 nur {rule} statt {ml} erwarten.",
        "ins_load": "Arbeitslast", "ins_load_body": "{offices}: In den nächsten 24 Monaten voraussichtlich "
                    "mehr Arbeit als Personal.",
        "ins_load_none": "Kein Amt ist in den nächsten 24 Monaten voraussichtlich überlastet.",
        "ins_skill": "Kompetenzen", "ins_skill_body": "Höchstes Risiko bis 2031: {skills}.",
        "ov_chart": "Personalbedarf und Kapazität", "fte": "VZÄ",
        "demand_hist": "Bedarf (Ist)", "cap_hist": "Kapazität (Ist)",
        "demand_fc": "Bedarf (Prognose)", "cap_fc": "Kapazität (Prognose)", "interval": "80-%-Spanne",
        "ov_chart_note": "Bedarf = Fallzahlen × Bearbeitungszeit je Fall. Kapazität = verfügbare VZÄ "
                         "(neue Beschäftigte in der Einarbeitung zählen zur Hälfte), fortgeschrieben mit "
                         "erwarteten Abgängen und Nachbesetzungen.",
        "offices": "Lage in den Ämtern",
        "st": {"crit": "kritisch", "warn": "beobachten", "ok": "stabil"},
        "o_util": "Auslastung 2027", "o_ret": "Renten bis 2031", "o_months": "Monate mit Risiko",
        "o_gap": "Fehlende VZÄ (Ø)",
        "ret_guide": "Wie viele Beschäftigte gehen wann? Die Balken zeigen den erwarteten Wert, "
                     "die Striche die Spanne. Die graue Linie zeigt das klassische Verfahren zum Vergleich.",
        "kind": "Art des Abgangs",
        "kinds": {"retirement": "Renteneintritte", "other_exit": "Sonstige Abgänge", "all_exits": "Alle Abgänge"},
        "unit": "Einheit", "units": {"headcount": "Personen", "fte": "VZÄ"},
        "ret_chart": "Abgänge je Jahr", "ml": "KI-Prognose (erwarteter Wert)",
        "rule": "Klassisch: Rente mit Regelaltersgrenze",
        "ret_note": "KI-Modell: Random Forest, gelernt aus den Personaldaten 2012–2025. Die Spanne stammt "
                    "aus 2.000 simulierten Verläufen. Das klassische Verfahren kennt keine Frührente und "
                    "keine Unsicherheit.",
        "age": "Altersstruktur heute", "persons": "Personen",
        "age_note": "Orange: 55 Jahre und älter. Gruppen unter 5 Personen werden nicht gezeigt.",
        "key": "Schlüssel- und Führungsstellen", "key_guide":
            "Für diese Stellen lohnt sich frühe Nachfolgeplanung. Gezeigt wird eine "
            "Risikostufe je Stelle. Weil jede dieser Stellen nur eine Person innehat, ist der Bezug zu ihr "
            "herstellbar: Diese Tabelle gehört nur in die Hände der Personalplanung.",
        "c_post": "Stelle", "c_title": "Bezeichnung", "c_office": "Amt", "c_ret": "Rentenrisiko (5 Jahre)",
        "c_exit": "Abgangsrisiko (5 Jahre)", "c_from": "Wahrscheinlich ab", "c_action": "Empfehlung",
        "risk": {"high": "hoch", "medium": "mittel", "low": "niedrig"},
        "action": {"high": "Nachfolge jetzt planen, Wissen übergeben",
                   "medium": "Nachfolge vorbereiten", "low": "Kein Handlungsbedarf"},
        "only_risky": "Nur Stellen mit erhöhtem Risiko zeigen",
        "wl_guide": "Reicht das Personal für die Arbeit? Liegt die blaue Linie (Bedarf) über der orangen "
                    "(Kapazität), fehlt Personal.",
        "wl_chart": "Bedarf und Kapazität (VZÄ)",
        "heat": "Wie wahrscheinlich ist eine Überlastung?",
        "heat_note": "Je dunkler, desto wahrscheinlicher übersteigt der Bedarf die Kapazität in diesem Monat.",
        "cases": "Fallzahlen je Fallart", "case_type": "Fallart", "model": "Prognosemodell",
        "models": {"ensemble": "Ensemble (SARIMA + LightGBM), empfohlen", "lightgbm": "LightGBM",
                   "sarima": "SARIMA", "prophet": "Prophet", "seasonal_naive": "Vorjahreswert"},
        "cases_y": "Fälle je Monat", "actual": "Ist",
        "quality": "Wie genau sind die Prognosen?",
        "quality_note": "Rückblick-Test: Die Modelle haben fünfmal (2021–2025) ein Jahr vorhergesagt, "
                        "ohne die echten Werte zu kennen. Fehler = mittlere Abweichung in Prozent.",
        "q_err": "Fehler", "q_cov": "Treffer in der Spanne", "q_peaks": "Spitzen erkannt",
        "sk_guide": "Haben wir in Zukunft genug Beschäftigte mit den nötigen Fachkenntnissen? "
                    "Rot heißt: wahrscheinlich zu wenige.",
        "year": "Jahr", "assumption": "Annahme",
        "modes": {"with_replacement": "Stellen werden nachbesetzt",
                  "no_replacement": "Ohne Nachbesetzung (Wissensverlust)"},
        "sk_table": "Kompetenzen nach Risiko",
        "c_skill": "Kompetenz", "c_today": "Heute", "c_exp": "Erwartet", "c_need": "Benötigt (Stellen)",
        "c_cover": "Deckung", "c_short": "Engpass-Wahrscheinlichkeit", "c_risk": "Risiko",
        "critical": "kritisch", "sk_note": "Qualifiziert = erreicht die verlangte Stufe. Engpass = weniger "
                    "als 85 % der Stellen mit dieser Anforderung sind besetzt. Offene und frei werdende Stellen "
                    "zählen wieder, sobald sie besetzt sind und die Einarbeitung abgeschlossen ist.",
        "sk_detail": "Verlauf einer Kompetenz", "sk_pick": "Kompetenz auswählen",
        "need": "Benötigt",
        "sc_guide": "Wie robust ist die Planung? Hier stehen alle Szenarien nebeneinander.",
        "sc_table": "Szenarien im Vergleich", "sc_gap": "Fehlende VZÄ in allen Ämtern",
        "sc_c_ret": "Renten 2027–2031", "sc_c_exit": "Abgänge 2027–2031", "sc_c_over": "Ämter überlastet",
        "sc_c_gap": "Fehlende VZÄ (Ø 2027–28)", "sc_c_skills": "Kompetenzen hohes Risiko",
        "sc_note": "Die Szenarien sind Annahmen, keine Vorhersagen. Sie zeigen, wie stark das Ergebnis von "
                   "Entwicklungen abhängt, die niemand sicher kennt.",
        "flow": "So entsteht die Prognose",
        "card": "Steckbrief der Modelle", "fair": "Fairness-Prüfung",
        "fair_note": "Bekommen alle Gruppen gleich gute Prognosen? Kalibrierung 1,0 = Prognose und "
                     "Wirklichkeit stimmen überein. Das Geschlecht ist kein Merkmal im Modell.",
        "g": {"f": "Frauen", "m": "Männer", "civil_servant": "Beamtinnen und Beamte",
              "public_employee": "Tarifbeschäftigte", "full_time": "Vollzeit", "part_time": "Teilzeit"},
        "f_group": "Gruppe", "f_obs": "Tatsächlich", "f_pred": "Vorhergesagt", "f_cal": "Kalibrierung",
        "shap": "Was beeinflusst die Rentenprognose?",
        "shap_note": "SHAP-Werte: Je weiter rechts ein Punkt, desto stärker erhöht das Merkmal die "
                     "Wahrscheinlichkeit eines Renteneintritts. Entscheidend sind Alter und Rentenregeln.",
        "ethics": "Ethik und Vertrauen",
        "ethics_items": [
            ("Sparsamer Umgang mit Personenbezug", "Das Modell schätzt intern Risiken je Person, gezeigt werden "
             "aber nur Summen. Ausnahme sind Schlüsselstellen: Ihre Risikostufe ist personenbeziehbar und "
             "braucht beschränkten Zugriff."),
            ("Menschen entscheiden", "Das Dashboard gibt Hinweise. Entscheidungen treffen Personalamt und "
             "Amtsleitungen (DSGVO Art. 22)."),
            ("Transparenz", "Annahmen, Datenstand, Unsicherheit und Genauigkeit stehen bei jedem Ergebnis."),
            ("Fairness", "Das Geschlecht ist kein Modellmerkmal; die Ergebnisse werden je Gruppe geprüft."),
            ("Mitbestimmung", "Einführung nur mit Dienstvereinbarung und Personalrat (LPVG NRW) und nach "
             "Prüfung gemäß EU-KI-Verordnung. Deren Pflichten für Hochrisiko-Systeme im Personalbereich "
             "gelten ab 2. Dezember 2027."),
        ],
        "us_intro": "Dieser Bereich ist für den Usability-Test. Bitte bearbeiten Sie die Aufgaben der Reihe "
                    "nach im Dashboard und füllen Sie danach den Fragebogen aus. Es gibt keine falschen "
                    "Antworten: Getestet wird das Dashboard, nicht Sie.",
        "us_pid": "Teilnehmer-Kürzel (z. B. P01)", "us_role": "Hintergrund",
        "us_roles": ["Studium Verwaltung / Public Management", "Studium Informatik / Wirtschaftsinformatik",
                     "Studium anderes Fach", "Beschäftigt im öffentlichen Dienst", "Sonstiges"],
        "us_tasks": "Teil 1: Aufgaben",
        "us_task_hint": "Lösen Sie die Aufgabe im Dashboard (Menü oben). Tragen Sie dann Ihre Antwort ein.",
        "us_answer": "Ihre Antwort", "us_done": "Gelöst?", "us_done_opts": ["Ja", "Teilweise", "Nein / aufgegeben"],
        "us_seq": "Wie leicht war die Aufgabe? (1 = sehr schwer, 7 = sehr leicht)",
        "us_sus": "Teil 2: Fragebogen (System Usability Scale)",
        "us_sus_hint": "1 = stimme überhaupt nicht zu, 5 = stimme voll zu",
        "us_comment": "Was hat Ihnen gefallen, was war schwierig? (optional)",
        "us_submit": "Antworten speichern", "us_saved": "Vielen Dank! Ihre Antworten wurden gespeichert.",
        "us_missing": "Bitte geben Sie ein Kürzel ein und beantworten Sie alle Fragen des Fragebogens.",
        "us_count": "Bisher gespeicherte Testpersonen: {n}",
        "tasks": [
            "Wie viele Renteneintritte werden für die Gesamtverwaltung von 2027 bis 2031 erwartet, und wie groß ist die Spanne?",
            "Welches Amt hat im Basisszenario die höchste Auslastung im Jahr 2027?",
            "Wechseln Sie ins Szenario „Fachkräftemangel“. Wie viele Abgänge werden dann bis 2031 erwartet?",
            "Wie viele Beschäftigte mit Baurecht-Kenntnissen werden 2031 erwartet, und wie viele werden gebraucht?",
            "Ab welchem Jahr wird die Leitung des Amts für Soziales (50) voraussichtlich frei?",
            "Wie groß ist der Fehler der empfohlenen Arbeitslastprognose im Rückblick-Test?",
        ],
        "sus": [
            "Ich denke, dass ich das System gerne häufig benutzen würde.",
            "Ich fand das System unnötig komplex.",
            "Ich fand das System einfach zu benutzen.",
            "Ich glaube, ich würde die Hilfe einer technisch versierten Person benötigen, um das System benutzen zu können.",
            "Ich fand, die verschiedenen Funktionen in diesem System waren gut integriert.",
            "Ich denke, das System enthielt zu viele Inkonsistenzen.",
            "Ich kann mir vorstellen, dass die meisten Menschen den Umgang mit diesem System sehr schnell lernen.",
            "Ich fand das System sehr umständlich zu nutzen.",
            "Ich fühlte mich bei der Benutzung des Systems sehr sicher.",
            "Ich musste eine Menge lernen, bevor ich anfangen konnte, mit dem System zu arbeiten.",
        ],
    },
    "en": {
        "app_title": "Workforce planning Musterstadt",
        "hero_title": "Predictive workforce planning",
        "hero_lead": "City of Musterstadt · AI-supported forecasts of retirements, workload and skills, "
                     "each with its uncertainty.",
        "tag_data": "Data as of 30 Nov 2026", "tag_synth": "Synthetic data", "tag_proto": "Prototype",
        "nav": {"overview": "Overview", "retirements": "Retirements", "workload": "Workload",
                "skills": "Skills", "scenarios": "Compare scenarios",
                "model": "Model and ethics", "usability": "Usability test"},
        "filters": "Selection", "org": "Organisational unit", "all_org": "Whole administration",
        "scenario": "Scenario", "language": "Language",
        "scen": {"baseline": "Baseline", "early_retirement": "More early retirement",
                 "labour_shortage": "Labour shortage", "demand_surge": "Demand surge"},
        "scen_help": {
            "baseline": "Current trends continue.",
            "early_retirement": "The probability of retiring is 25 % higher in every year.",
            "labour_shortage": "30 % more resignations and transfers; posts stay vacant 4 months longer.",
            "demand_surge": "15 % more cases in all offices."},
        "help_title": "How to read the dashboard",
        "help_body": (
            "**Range / 80 % interval:** with 80 % probability the true value lies in this range. This assumes "
            "that past patterns continue. The line or number in the middle is the expected (average) value.\n\n"
            "**FTE:** full-time equivalents. Two half-time staff are 1 FTE.\n\n"
            "**Utilisation:** staffing demand from case volumes divided by available capacity. Above 100 % "
            "means more work than staff.\n\n"
            "**Scenario:** an assumption about the future. Switch it on the left to see how the numbers "
            "change.\n\n"
            "All values are planning signals and do not replace a decision."),
        "footer": "Prototype for the course ITSP WS 26/27 · synthetic data, no real persons",
        "ov_guide": "See at a glance where staff will be missing in the coming years. Details are in the "
                    "sections in the menu at the top.",
        "kpi_ret": "Retirements 2027–2031", "kpi_exit": "All exits 2027–2031",
        "kpi_over": "Offices at risk of overload", "kpi_skills": "High-risk skills",
        "kpi_staff": "Employees today", "range": "range",
        "of_offices": "of {n} offices", "of_skills": "of {n} skills", "fte_today": "{fte} FTE",
        "insights": "Key points",
        "ins_ret": "Retirement wave", "ins_ret_body": "About {n} employees are expected to retire by 2031, "
                   "most of them in {peak}. The classic method (retirement exactly at the statutory age) "
                   "would expect only {rule} instead of {ml} for 2027–2029.",
        "ins_load": "Workload", "ins_load_body": "{offices}: likely more work than staff in the next 24 months.",
        "ins_load_none": "No office is likely to be overloaded in the next 24 months.",
        "ins_skill": "Skills", "ins_skill_body": "Highest risk by 2031: {skills}.",
        "ov_chart": "Staffing demand and capacity", "fte": "FTE",
        "demand_hist": "Demand (actual)", "cap_hist": "Capacity (actual)",
        "demand_fc": "Demand (forecast)", "cap_fc": "Capacity (forecast)", "interval": "80 % range",
        "ov_chart_note": "Demand = cases × processing time per case. Capacity = available FTE (new staff in "
                         "onboarding count half), projected with expected exits and replacements.",
        "offices": "Status of the offices",
        "st": {"crit": "critical", "warn": "watch", "ok": "stable"},
        "o_util": "Utilisation 2027", "o_ret": "Retirements to 2031", "o_months": "Months at risk",
        "o_gap": "Missing FTE (avg.)",
        "ret_guide": "How many employees leave, and when? Bars show the expected value, whiskers the "
                     "range. The grey line shows the classic method for comparison.",
        "kind": "Type of exit",
        "kinds": {"retirement": "Retirements", "other_exit": "Other exits", "all_exits": "All exits"},
        "unit": "Unit", "units": {"headcount": "Persons", "fte": "FTE"},
        "ret_chart": "Exits per year", "ml": "AI forecast (expected value)",
        "rule": "Classic: retirement at statutory age",
        "ret_note": "AI model: Random Forest trained on HR data 2012–2025. The range comes from 2,000 "
                    "simulated paths. The classic method knows neither early retirement nor uncertainty.",
        "age": "Age structure today", "persons": "Persons",
        "age_note": "Orange: 55 and older. Groups with fewer than 5 people are not shown.",
        "key": "Key and leadership posts", "key_guide":
            "Early succession planning pays off for these posts. The table shows a risk band per post. "
            "Each of these posts is held by one person, who can therefore be identified: access should be "
            "limited to HR planning.",
        "c_post": "Post", "c_title": "Title", "c_office": "Office", "c_ret": "Retirement risk (5 years)",
        "c_exit": "Exit risk (5 years)", "c_from": "Likely from", "c_action": "Recommendation",
        "risk": {"high": "high", "medium": "medium", "low": "low"},
        "action": {"high": "Plan succession now, transfer knowledge", "medium": "Prepare succession",
                   "low": "No action needed"},
        "only_risky": "Only show posts with elevated risk",
        "wl_guide": "Is there enough staff for the work? If the blue line (demand) is above the orange one "
                    "(capacity), staff is missing.",
        "wl_chart": "Demand and capacity (FTE)",
        "heat": "How likely is an overload?",
        "heat_note": "The darker, the more likely demand exceeds capacity in that month.",
        "cases": "Case volumes by case type", "case_type": "Case type", "model": "Forecast model",
        "models": {"ensemble": "Ensemble (SARIMA + LightGBM), recommended", "lightgbm": "LightGBM",
                   "sarima": "SARIMA", "prophet": "Prophet", "seasonal_naive": "Last year's value"},
        "cases_y": "Cases per month", "actual": "Actual",
        "quality": "How accurate are the forecasts?",
        "quality_note": "Backtest: the models forecast one year five times (2021–2025) without seeing the "
                        "actual values. Error = average deviation in percent.",
        "q_err": "Error", "q_cov": "Hits inside the range", "q_peaks": "Peaks detected",
        "sk_guide": "Will there be enough staff with the required expertise? Red means: probably too few.",
        "year": "Year", "assumption": "Assumption",
        "modes": {"with_replacement": "Posts are refilled", "no_replacement": "No refill (knowledge loss)"},
        "sk_table": "Skills by risk",
        "c_skill": "Skill", "c_today": "Today", "c_exp": "Expected", "c_need": "Required (posts)",
        "c_cover": "Coverage", "c_short": "Shortage probability", "c_risk": "Risk",
        "critical": "critical", "sk_note": "Qualified = reaches the required level. Shortage = fewer than "
                    "85 % of posts requiring the skill are covered. Open and vacated posts count again once "
                    "they are filled and onboarding is complete.",
        "sk_detail": "Trend for one skill", "sk_pick": "Choose a skill", "need": "Required",
        "sc_guide": "How robust is the plan? All scenarios side by side.",
        "sc_table": "Scenarios compared", "sc_gap": "Missing FTE across all offices",
        "sc_c_ret": "Retirements 2027–2031", "sc_c_exit": "Exits 2027–2031", "sc_c_over": "Offices overloaded",
        "sc_c_gap": "Missing FTE (avg. 2027–28)", "sc_c_skills": "High-risk skills",
        "sc_note": "Scenarios are assumptions, not predictions. They show how much the result depends on "
                   "developments nobody knows for sure.",
        "flow": "How the forecast is made",
        "card": "Model card", "fair": "Fairness check",
        "fair_note": "Do all groups get equally good forecasts? Calibration 1.0 = forecast and reality "
                     "match. Gender is not a model feature.",
        "g": {"f": "Women", "m": "Men", "civil_servant": "Civil servants", "public_employee": "Public employees",
              "full_time": "Full-time", "part_time": "Part-time"},
        "f_group": "Group", "f_obs": "Actual", "f_pred": "Predicted", "f_cal": "Calibration",
        "shap": "What drives the retirement forecast?",
        "shap_note": "SHAP values: the further right a dot, the more the feature raises the probability of "
                     "retirement. Age and pension rules dominate.",
        "ethics": "Ethics and trust",
        "ethics_items": [
            ("Minimal use of personal data", "Internally the model estimates risks per person, but only totals are "
             "shown. Key posts are the exception: their risk band can be linked to one person and needs "
             "restricted access."),
            ("Humans decide", "The dashboard gives signals. HR and office heads decide (GDPR Art. 22)."),
            ("Transparency", "Assumptions, data date, uncertainty and accuracy are shown with every result."),
            ("Fairness", "Gender is not a model feature; results are checked per group."),
            ("Co-determination", "Introduction only with a service agreement and the staff council "
             "(LPVG NRW), after assessment under the EU AI Act. Its duties for high-risk HR systems apply "
             "from 2 December 2027."),
        ],
        "us_intro": "This section is for the usability test. Please work through the tasks in order using "
                    "the dashboard, then fill in the questionnaire. There are no wrong answers: we test the "
                    "dashboard, not you.",
        "us_pid": "Participant code (e.g. P01)", "us_role": "Background",
        "us_roles": ["Studying public administration", "Studying computer science / information systems",
                     "Studying another subject", "Working in the public sector", "Other"],
        "us_tasks": "Part 1: Tasks",
        "us_task_hint": "Solve the task in the dashboard (menu at the top). Then enter your answer.",
        "us_answer": "Your answer", "us_done": "Solved?", "us_done_opts": ["Yes", "Partly", "No / gave up"],
        "us_seq": "How easy was the task? (1 = very difficult, 7 = very easy)",
        "us_sus": "Part 2: Questionnaire (System Usability Scale)",
        "us_sus_hint": "1 = strongly disagree, 5 = strongly agree",
        "us_comment": "What did you like, what was difficult? (optional)",
        "us_submit": "Save answers", "us_saved": "Thank you! Your answers have been saved.",
        "us_missing": "Please enter a code and answer every questionnaire item.",
        "us_count": "Participants saved so far: {n}",
        "tasks": [
            "How many retirements are expected for the whole administration from 2027 to 2031, and what is the range?",
            "Which office has the highest utilisation in 2027 in the baseline scenario?",
            "Switch to the 'Labour shortage' scenario. How many exits are expected by 2031?",
            "How many employees with building law expertise are expected in 2031, and how many are needed?",
            "From which year is the head of the Social Services Office (office 50) likely to leave?",
            "How large is the error of the recommended workload forecast in the backtest?",
        ],
        "sus": [
            "I think that I would like to use this system frequently.",
            "I found the system unnecessarily complex.",
            "I thought the system was easy to use.",
            "I think that I would need the support of a technical person to be able to use this system.",
            "I found the various functions in this system were well integrated.",
            "I thought there was too much inconsistency in this system.",
            "I would imagine that most people would learn to use this system very quickly.",
            "I found the system very cumbersome to use.",
            "I felt very confident using the system.",
            "I needed to learn a lot of things before I could get going with this system.",
        ],
    },
}

SKILL_DE = {
    "REG_LAW": "Melde-, Pass- und Ausweisrecht", "CIVIL_STATUS": "Personenstandsrecht",
    "RESIDENCE_LAW": "Aufenthaltsrecht", "NATIONALITY_LAW": "Staatsangehörigkeitsrecht",
    "ADMIN_OFFENCES": "Ordnungswidrigkeitenrecht", "TRADE_LAW": "Gewerberecht",
    "POLICE_ORDER_LAW": "Ordnungsbehördenrecht", "SOCIAL_LAW_SGB12": "Sozialhilferecht (SGB XII)",
    "ASYLUM_BENEFITS_LAW": "Asylbewerberleistungsrecht", "HOUSING_BENEFIT_LAW": "Wohngeldrecht",
    "BUILDING_LAW": "Baurecht", "STRUCTURAL_REVIEW": "Statik- und Brandschutzprüfung",
    "PAYROLL_TVOD": "Entgelt- und Besoldungsrecht", "SAP_HCM": "SAP HCM",
    "IT_NETWORK": "Netzwerk- und Serveradministration", "IT_SECURITY": "IT-Sicherheit",
    "SPECIALIST_SOFTWARE": "Fachverfahren", "PUBLIC_PROCUREMENT": "Vergaberecht",
    "E_FILE": "E-Akte", "PROJECT_MGMT": "Projektmanagement", "LEADERSHIP": "Führung",
    "DEESCALATION": "Deeskalation", "LANG_ENGLISH": "Englisch", "LANG_TURKISH": "Türkisch",
    "LANG_ARABIC": "Arabisch", "LANG_UKRAINIAN_RUSSIAN": "Ukrainisch/Russisch",
}

CASE_DE = {
    "ID_DOCUMENTS": "Personalausweise und Pässe", "RESIDENCE_REGISTRATION": "Meldeangelegenheiten",
    "CERTIFICATES": "Bescheinigungen und Beglaubigungen", "RESIDENCE_PERMITS": "Aufenthaltstitel",
    "NATURALISATIONS": "Einbürgerungen", "SKILLED_WORKER_ENTRY": "Fachkräfteeinwanderung",
    "TRAFFIC_OFFENCES": "Verkehrsordnungswidrigkeiten", "TRADE_NOTIFICATIONS": "Gewerbeanzeigen",
    "PUBLIC_ORDER_COMPLAINTS": "Ordnungsbeschwerden und Kontrollen",
    "SOCIAL_ASSISTANCE": "Sozialhilfe und Grundsicherung (SGB XII)",
    "ASYLUM_BENEFITS": "Asylbewerberleistungen", "HOUSING_BENEFIT": "Wohngeld",
    "BUILDING_PERMITS": "Bauanträge", "SITE_INSPECTIONS": "Bauüberwachung und Abnahmen",
    "PRE_APPLICATION_ADVICE": "Bauberatung", "IT_SERVICE_TICKETS": "IT-Servicetickets",
    "HR_CASES": "Personalsachbearbeitung",
}

TEXT["de"].update({
    "forecast_start": "Prognose ab hier",
    "offices_note": "Der Balken zeigt die erwartete Auslastung 2027, der schwarze Strich markiert 100 %. "
                    "Kritisch: in mindestens 12 der nächsten 24 Monate wahrscheinlich überlastet.",
    "peak_year": "Jahr mit den meisten Abgängen",
    "kp_none": "Keine Schlüssel- oder Führungsstelle mit erhöhtem Risiko in dieser Auswahl.",
    "surge_note": "Szenario Nachfrageschub: Prognose um 15 % erhöht.",
    "q_err_help": "WAPE: mittlere absolute Abweichung im Verhältnis zu den echten Fallzahlen. Kleiner ist besser.",
    "q_cov_help": "Anteil der Monate, in denen der echte Wert in der 80-%-Spanne lag. Ideal sind etwa 80 %.",
    "q_peaks_help": "Anteil der echten Spitzenmonate, die die obere Spanne vorher angezeigt hat.",
    "sk_scope": "Kompetenzen werden für die gesamte Verwaltung betrachtet, weil Fachwissen ämterübergreifend "
                "eingesetzt werden kann. Die Auswahl der Organisationseinheit gilt hier nicht.",
    "sk_k_high": "Kompetenzen mit hohem Risiko", "sk_k_med": "Kompetenzen mit mittlerem Risiko",
    "sk_k_loss": "Wissensverlust bis 2031 (Ø)",
    "sk_k_loss_sub": "Anteil heutiger Wissensträger, die bis 2031 gehen",
    "sk_chart": "Qualifizierte Beschäftigte je Kompetenz",
    "c_cover_help": "Erwartete qualifizierte Beschäftigte geteilt durch die Stellen, die die Kompetenz verlangen.",
    "c_short_help": "Wahrscheinlichkeit, dass weniger als 85 % der Stellen abgedeckt sind.",
    "sk_star": "★ = als kritisch eingestufte Kompetenz. Das Risiko bezieht sich auf das Jahr 2031. Verlangt keine "
               "Stelle die Kompetenz, zählt allein der Wissensverlust.",
    "sc_gap_y": "Fehlende VZÄ (über 0 = Personal fehlt)",
    "sc_gap_note": "Werte über der Nulllinie: Der Bedarf übersteigt die Kapazität. Werte darunter: Reserve. "
                   "Das gewählte Szenario ist hervorgehoben.",
    "sc_ret": "Abgänge je Jahr nach Szenario",
    "md_guide": "Wie kommen die Zahlen zustande, wie gut sind sie, und welche Regeln gelten für den Einsatz?",
    "md_quality": "Wie gut sind die Modelle?",
    "md_k_ret": "Treffsicherheit Rentenprognose (PR-AUC)",
    "md_k_ret_sub": "Klassisch {rule}, logistische Regression {logit}; 1,0 = perfekt",
    "md_k_cnt": "Renteneintritte 2023–2025: erwartet / tatsächlich",
    "md_k_cnt_sub": "Test an Jahren, die das Modell nicht kannte",
    "md_k_wl": "Fehler Arbeitslastprognose",
    "md_k_wl_sub": "Vorjahreswert als Vergleich: {naive}",
    "md_k_cov": "Treffer in der 80-%-Spanne (Abgänge)",
    "md_k_cov_sub": "Amt-Jahre im Rückblick-Test; Ziel etwa 80 %",
    "md_compare": "KI-Modelle im Vergleich zum klassischen Verfahren",
    "md_models": {"rule_based": "Klassisch (Regelaltersgrenze)",
                  "rule_extended": "Erweiterte Regel (mit 45-Jahre-Rente)", "logit": "Logistische Regression",
                  "lightgbm": "LightGBM", "random_forest": "Random Forest (gewählt)"},
    "md_compare_note": "PR-AUC für Renteneintritte im Testzeitraum 2023–2025. Höher ist besser. Gewählt wurde "
                       "das Modell mit dem kleinsten Fehler in der Kreuzvalidierung 2017–2022. Bei nur 35 "
                       "Renteneintritten ist der Unterschied zwischen Random Forest und LightGBM Zufall.",
    "md_card": [
        ("Abgänge", "Random Forest (500 Bäume) auf 5.488 Personenjahren 2012–2025; PR-AUC {rf_pr}"),
        ("Arbeitslast", "Ensemble aus SARIMA und LightGBM mit kalibrierten Spannen; Fehler {wape}"),
        ("Kompetenzen", "Simulation aus Abgangsrisiken; Rückblick-Fehler {sk_mae} Personen je Kompetenz, "
                        "{sk_cov} in der Spanne"),
        ("Unsicherheit", "2.000 Monte-Carlo-Läufe je Szenario, gezeigt als 80-%-Spanne"),
        ("Daten", "Synthetischer HR-Export der Stadtverwaltung Musterstadt, Stand 30.11.2026"),
        ("Grenzen", "Neue Gesetze oder Krisen bildet das Modell nur über Szenarien ab; kleine Ämter haben "
                    "breite Spannen"),
    ],
    "f_cal_help": "Vorhergesagte geteilt durch tatsächliche Rate. 1,0 = passt genau, unter 1 = unterschätzt.",
    "shap_note": "SHAP zeigt, welche Merkmale die Prognose am stärksten beeinflussen. Entscheidend sind Alter "
                 "und Rentenregeln, nicht persönliche Merkmale wie das Geschlecht.",
    "us_score": "Ihr SUS-Wert: {score} von 100.", "us_next": "Nächste Testperson",
    "us_choose": "Bitte wählen", "us_task": "Aufgabe",
    "us_admin": "Für die Testleitung: Antworten herunterladen",
    "us_admin_hint": "Die Antworten liegen in usability/responses.csv. Auswertung mit: python -m wfp.usability",
    "us_download": "responses.csv herunterladen",
})

TEXT["en"].update({
    "forecast_start": "Forecast from here",
    "offices_note": "The bar shows expected utilisation in 2027; the black tick marks 100 %. Critical: likely "
                    "overloaded in at least 12 of the next 24 months.",
    "peak_year": "Year with most exits",
    "kp_none": "No key or leadership post with elevated risk in this selection.",
    "surge_note": "Demand surge scenario: forecast raised by 15 %.",
    "q_err_help": "WAPE: mean absolute deviation relative to actual case volumes. Lower is better.",
    "q_cov_help": "Share of months where the actual value fell inside the 80 % range. Ideally about 80 %.",
    "q_peaks_help": "Share of actual peak months that the upper range flagged in advance.",
    "sk_scope": "Skills are assessed for the whole administration because expertise can be used across "
                "offices. The organisational unit filter does not apply here.",
    "sk_k_high": "High-risk skills", "sk_k_med": "Medium-risk skills",
    "sk_k_loss": "Knowledge loss by 2031 (avg.)",
    "sk_k_loss_sub": "Share of today's holders leaving by 2031",
    "sk_chart": "Qualified employees per skill",
    "c_cover_help": "Expected qualified employees divided by the posts that require the skill.",
    "c_short_help": "Probability that fewer than 85 % of posts are covered.",
    "sk_star": "★ = skill rated critical. The risk refers to 2031. If no post requires the skill, only the "
               "knowledge loss counts.",
    "sc_gap_y": "Missing FTE (above 0 = staff missing)",
    "sc_gap_note": "Values above zero: demand exceeds capacity. Below zero: reserve. The selected scenario is "
                   "highlighted.",
    "sc_ret": "Exits per year by scenario",
    "md_guide": "How are the numbers produced, how good are they, and what rules apply to their use?",
    "md_quality": "How good are the models?",
    "md_k_ret": "Retirement forecast accuracy (PR-AUC)",
    "md_k_ret_sub": "Classic {rule}, logistic regression {logit}; 1.0 = perfect",
    "md_k_cnt": "Retirements 2023–2025: expected / actual",
    "md_k_cnt_sub": "Tested on years the model had not seen",
    "md_k_wl": "Workload forecast error",
    "md_k_wl_sub": "Last year's value for comparison: {naive}",
    "md_k_cov": "Hits inside the 80 % range (exits)",
    "md_k_cov_sub": "Office-years in the backtest; target about 80 %",
    "md_compare": "AI models compared with the classic method",
    "md_models": {"rule_based": "Classic (statutory age)",
                  "rule_extended": "Extended rule (with 45-year pension)", "logit": "Logistic regression",
                  "lightgbm": "LightGBM", "random_forest": "Random Forest (chosen)"},
    "md_compare_note": "PR-AUC for retirements in the test period 2023–2025. Higher is better. The model with "
                       "the lowest cross-validation error 2017–2022 was chosen. With only 35 retirements the "
                       "difference between Random Forest and LightGBM is chance.",
    "md_card": [
        ("Exits", "Random Forest (500 trees) on 5,488 person-years 2012–2025; PR-AUC {rf_pr}"),
        ("Workload", "Ensemble of SARIMA and LightGBM with calibrated ranges; error {wape}"),
        ("Skills", "Simulation from exit risks; backtest error {sk_mae} people per skill, {sk_cov} inside the range"),
        ("Uncertainty", "2,000 Monte Carlo runs per scenario, shown as an 80 % range"),
        ("Data", "Synthetic HR export of the City of Musterstadt, as of 30 Nov 2026"),
        ("Limits", "New laws or crises enter only through scenarios; small offices have wide ranges"),
    ],
    "f_cal_help": "Predicted divided by actual rate. 1.0 = exact, below 1 = underestimated.",
    "shap_note": "SHAP shows which features drive the forecast most. Age and pension rules dominate, not "
                 "personal traits such as gender.",
    "us_score": "Your SUS score: {score} out of 100.", "us_next": "Next participant",
    "us_choose": "Please choose", "us_task": "Task",
    "us_admin": "For the test lead: download answers",
    "us_admin_hint": "Answers are stored in usability/responses.csv. Evaluate with: python -m wfp.usability",
    "us_download": "Download responses.csv",
})
