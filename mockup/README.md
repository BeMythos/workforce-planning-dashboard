# Dashboard-Mock-up

Klickbares HTML-Mock-up (englische Fassung: `index_en.html`, Screenshots in `screenshots_en/`) des Personalplanungs-Dashboards (MUST-Anforderung: Prognoseergebnisse und
Unsicherheitsszenarien). `index.html` im Browser öffnen; die Daten liegen in `mockup_data.js`.

Ansichten: Übersicht (Kennzahlen, Bedarf gegen Kapazität, Lage je Amt), Renteneintritte (Prognose mit
90-%-Intervall, Altersstruktur, Schlüsselstellen), Arbeitslast (Fallzahlprognose in VZÄ gegen Kapazität),
Kompetenzen (Deckung 2030), Modell und Ethik (Prozessfluss, Modellsteckbrief, Szenarioannahmen, Ethik).
Filter: Organisationseinheit und Szenario (optimistisch, Basis, pessimistisch).

Die Daten erzeugt `build_mockup_data.py` aus der synthetischen Datenbank:

```bash
python mockup/build_mockup_data.py data/musterstadt_hr.db
```

Die Prognosen sind vereinfachte Platzhalter (regelbasierte Renteneintritte, saisonales Trendmodell).
Im Streamlit-Prototyp werden sie durch Verfahren aus der Literatur ersetzt.

Screenshots für die Ausarbeitung liegen in `screenshots/`.
