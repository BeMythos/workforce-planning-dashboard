#!/bin/bash
# Doppelklick (macOS): richtet beim ersten Start eine Python-Umgebung ein und öffnet das Dashboard.
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 fehlt. Bitte zuerst von https://www.python.org/downloads/ installieren."
  read -r -p "Enter zum Schließen"; exit 1
fi
if [ ! -d .venv ]; then
  echo "Erster Start: Python-Umgebung wird eingerichtet (1-2 Minuten) ..."
  python3 -m venv .venv || exit 1
  .venv/bin/pip install --upgrade pip >/dev/null
  .venv/bin/pip install -r requirements-app.txt || exit 1
fi
echo "Dashboard startet unter http://localhost:8501 (Fenster offen lassen, Strg+C beendet)."
.venv/bin/streamlit run app/app.py --browser.gatherUsageStats false
