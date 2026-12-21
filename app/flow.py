"""Process diagram of predictive workforce planning as an SVG (dashboard and report figure)."""

from __future__ import annotations

from html import escape

STEPS = {
    "de": [
        ("1", "Daten", ["HR-Datenbank:", "Personal, Stellen,", "Fallzahlen,", "Kompetenzen"], "#0f2f57"),
        ("2", "Aufbereitung", ["Personenjahre", "2012–2025, Merkmale", "(Alter, Rentenregeln),",
                               "Monatsreihen"], "#16457f"),
        ("3", "KI-Modelle", ["Abgänge: Random Forest", "Arbeitslast: SARIMA", "+ LightGBM",
                             "Kompetenzen: Simulation"], "#1f5fbf"),
        ("4", "Unsicherheit", ["2.000 Monte-Carlo-", "Läufe, 80-%-Spannen,", "4 Szenarien"], "#257de0"),
        ("5", "Prüfung", ["Rückblick-Tests,", "Vergleich mit", "Basisverfahren,", "Fairness, SHAP"], "#00a888"),
        ("6", "Dashboard", ["Ampeln, Spannen,", "Szenarien für", "Personalamt und", "Amtsleitungen"], "#f47230"),
    ],
    "en": [
        ("1", "Data", ["HR database:", "staff, posts,", "case volumes,", "skills"], "#0f2f57"),
        ("2", "Preparation", ["person-years", "2012–2025, features", "(age, pension rules),",
                              "monthly series"], "#16457f"),
        ("3", "AI models", ["Exits: Random Forest", "Workload: SARIMA", "+ LightGBM", "Skills: simulation"],
         "#1f5fbf"),
        ("4", "Uncertainty", ["2,000 Monte Carlo", "runs, 80 % ranges,", "4 scenarios"], "#257de0"),
        ("5", "Validation", ["backtests,", "comparison with", "baselines,", "fairness, SHAP"], "#00a888"),
        ("6", "Dashboard", ["traffic lights, ranges,", "scenarios for HR", "and heads of", "office"], "#f47230"),
    ],
}
DECIDE = {
    "de": ("Mensch entscheidet", "Maßnahmen: Nachfolge, Ausschreibung, Qualifizierung, Umverteilung"),
    "en": ("Humans decide", "Actions: succession, recruiting, training, redeployment"),
}
LOOP = {"de": "Jährlich mit neuen Daten neu trainieren und prüfen",
        "en": "Retrain and re-check every year with new data"}


def svg(lang: str = "de") -> str:
    w, gap, box_h, top = 1200, 24, 150, 20
    box_w = (w - 5 * gap) / 6
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 268" width="100%" '
             f'font-family="Source Sans Pro, Helvetica, Arial, sans-serif" role="img">',
             '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
             'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#8c96a0"/></marker></defs>']
    for i, (num, head, lines, color) in enumerate(STEPS[lang]):
        x = i * (box_w + gap)
        parts.append(f'<rect x="{x}" y="{top}" width="{box_w}" height="{box_h}" rx="12" fill="#fff" '
                     f'stroke="#dfe5eb" stroke-width="1.5"/>')
        parts.append(f'<rect x="{x}" y="{top}" width="{box_w}" height="40" rx="12" fill="{color}"/>')
        parts.append(f'<rect x="{x}" y="{top + 28}" width="{box_w}" height="12" fill="{color}"/>')
        parts.append(f'<circle cx="{x + 22}" cy="{top + 20}" r="12" fill="rgba(255,255,255,0.22)"/>')
        parts.append(f'<text x="{x + 22}" y="{top + 25}" text-anchor="middle" font-size="14" font-weight="700" '
                     f'fill="#fff">{num}</text>')
        parts.append(f'<text x="{x + 42}" y="{top + 26}" font-size="16" font-weight="700" fill="#fff">'
                     f'{escape(head)}</text>')
        for j, line in enumerate(lines):
            parts.append(f'<text x="{x + 12}" y="{top + 64 + j * 21}" font-size="13" fill="#3e4c59">'
                         f'{escape(line)}</text>')
        if i < len(STEPS[lang]) - 1:
            parts.append(f'<line x1="{x + box_w + 3}" y1="{top + box_h / 2}" x2="{x + box_w + gap - 3}" '
                         f'y2="{top + box_h / 2}" stroke="#8c96a0" stroke-width="2" marker-end="url(#arr)"/>')
    # decision box under the dashboard step, loop back to the data step
    last_x = 5 * (box_w + gap)
    head, body = DECIDE[lang]
    parts.append(f'<line x1="{last_x + box_w / 2}" y1="{top + box_h + 2}" x2="{last_x + box_w / 2}" '
                 f'y2="{top + box_h + 28}" stroke="#8c96a0" stroke-width="2" marker-end="url(#arr)"/>')
    dy, dw = top + box_h + 30, 3 * box_w + 2 * gap
    dx = last_x + box_w - dw
    parts.append(f'<rect x="{dx}" y="{dy}" width="{dw}" height="64" rx="12" fill="#fdf0e9" stroke="#f47230" '
                 f'stroke-width="1.5"/>')
    parts.append(f'<text x="{dx + 16}" y="{dy + 26}" font-size="16" font-weight="700" fill="#17212b">'
                 f'👤 {escape(head)}</text>')
    parts.append(f'<text x="{dx + 16}" y="{dy + 48}" font-size="14" fill="#3e4c59">{escape(body)}</text>')
    # feedback loop
    ly = dy + 32
    parts.append(f'<path d="M{dx - 2},{ly} L{box_w / 2},{ly} L{box_w / 2},{top + box_h + 4}" fill="none" '
                 f'stroke="#8c96a0" stroke-width="2" stroke-dasharray="6 5" marker-end="url(#arr)"/>')
    parts.append(f'<text x="{box_w / 2 + 14}" y="{ly - 8}" font-size="13" font-style="italic" fill="#52606d">'
                 f'↻ {escape(LOOP[lang])}</text>')
    parts.append("</svg>")
    return "".join(parts)


def html_page(lang: str = "de") -> str:
    return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>body{{margin:0;background:#fff}}'
            f'div{{width:1200px;padding:16px}}</style></head><body><div>{svg(lang)}</div></body></html>')
