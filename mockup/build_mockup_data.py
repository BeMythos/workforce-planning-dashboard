"""Erzeugt die Daten für das Dashboard-Mock-up aus der synthetischen HR-Datenbank.

Die Prognosen hier sind bewusst einfache Platzhalter (regelbasierte Renteneintritte,
saisonales Trendmodell für Fallzahlen). Im Streamlit-Prototyp werden sie durch die
Modelle aus der Literatur ersetzt (z. B. Cox/Random Survival Forest, SARIMA/Prophet,
Markov-Manpower-Modell).

Aufruf:  python mockup/build_mockup_data.py data/musterstadt_hr.db
Schreibt mockup/mockup_data.js (window.MOCK = {...}).
"""
import json, math, sqlite3, sys, statistics as st
from collections import defaultdict
from datetime import date
from pathlib import Path

DB = sys.argv[1] if len(sys.argv) > 1 else "data/musterstadt_hr.db"
OUT = Path(__file__).with_name("mockup_data.js")
c = sqlite3.connect(DB)
c.row_factory = sqlite3.Row
P = {r["parameter"]: r["value"] for r in c.execute("select * from planning_parameters")}
SNAP = date.fromisoformat(P["snapshot_date"])
MIN_FTE = float(P["productive_minutes_per_fte_month"])
YEARS = list(range(2027, 2036))

SCEN = {  # Annahmen je Szenario (im Mock-up fest, im Prototyp per Regler)
    "opt":  {"label": "Optimistisch", "p_long": 0.15, "p_early": 0.05, "other_mult": 0.8,  "ttf": 4, "demand": 0.95},
    "base": {"label": "Basis",        "p_long": 0.30, "p_early": 0.10, "other_mult": 1.0,  "ttf": 6, "demand": 1.00},
    "pess": {"label": "Pessimistisch","p_long": 0.50, "p_early": 0.20, "other_mult": 1.25, "ttf": 9, "demand": 1.08},
}

def mi(d):  # Monatsindex
    return d.year * 12 + d.month - 1
def ym(i):
    return f"{i // 12}-{i % 12 + 1:02d}"
def add_age(bd, y, m):
    t = bd.year * 12 + bd.month - 1 + y * 12 + m
    return t  # Monatsindex des Renteneintritts

orgs = [dict(r) for r in c.execute("select org_unit_id id, code, name_de, name_en from org_units order by org_unit_id")]
rules = {r["birth_year"]: r for r in c.execute("select * from retirement_rules")}
act = [dict(r) for r in c.execute("select * from v_active_employees")]
for e in act:
    bd = date.fromisoformat(e["birth_date"]); r = rules[min(max(bd.year, min(rules)), max(rules))]
    e["m_reg"] = add_age(bd, r["regular_age_years"], r["regular_age_months"])
    e["m_long"] = add_age(bd, r["long_insured_age_years"], r["long_insured_age_months"])
    e["m_early"] = add_age(bd, r["earliest_early_age_years"], 0)

def ret_probs(e, s):
    """Wahrscheinlichkeiten für Renteneintrittsmonate einer Person im Szenario s."""
    d = defaultdict(float); now = mi(SNAP)
    for m, p in ((e["m_early"], s["p_early"]), (e["m_long"], s["p_long"]), (e["m_reg"], 1 - s["p_early"] - s["p_long"])):
        d[max(m, now + 1)] += p
    return d

# Sonstige Abgänge (Kündigung, Versetzung, Erwerbsminderung, Tod, Befristungsende) 2021-2026
hc_hist = {}
for o in orgs:
    n = c.execute("""select count(*) from employees where current_org_unit_id=? and hire_date<='2021-01-01'
                     and (exit_date is null or exit_date>='2021-01-01')""", (o["id"],)).fetchone()[0]
    x = c.execute("""select count(*) from employees where current_org_unit_id=? and exit_date>='2021-01-01'
                     and exit_reason not in ('RETIREMENT_REGULAR','RETIREMENT_EARLY')""", (o["id"],)).fetchone()[0]
    cur = sum(1 for e in act if e["current_org_unit_id"] == o["id"])
    hc_hist[o["id"]] = x / (((n + cur) / 2) * (71 / 12))  # Jahresrate
keys = ["ALL"] + [o["code"] for o in orgs]
code_of = {o["id"]: o["code"] for o in orgs}

out = {"snapshot": P["snapshot_date"], "orgs": orgs, "scenarios": {k: {kk: v for kk, v in s.items()} for k, s in SCEN.items()},
       "years": YEARS, "kpi": {}, "ret": {}, "hist_ret": {}, "work": {}, "skills": [], "keypos": [], "ages": {}, "backtest": {}}

def sel(k):
    return act if k == "ALL" else [e for e in act if code_of[e["current_org_unit_id"]] == k]

# KPIs und Altersstruktur
vac = defaultdict(int)
for r in c.execute("""select p.org_unit_id o from recruitments r join positions p using(position_id) where r.status='OPEN'"""):
    vac[code_of[r["o"]]] += 1; vac["ALL"] += 1
for k in keys:
    es = sel(k)
    r30 = sum(sum(p for m, p in ret_probs(e, SCEN["base"]).items() if m <= 2030 * 12 + 11) for e in es)
    r35 = sum(sum(p for m, p in ret_probs(e, SCEN["base"]).items() if m <= 2035 * 12 + 11) for e in es)
    keyrisk = sum(1 for e in es if (e["is_key_position"] or e["is_leadership"]) and e["m_reg"] <= 2031 * 12 + 11)
    out["kpi"][k] = {"hc": len(es), "fte": round(sum(e["current_fte"] for e in es), 1),
                     "age": round(st.mean(e["age_at_snapshot"] for e in es), 1),
                     "s55": round(100 * sum(e["age_at_snapshot"] >= 55 for e in es) / len(es)),
                     "vac": vac[k], "r30": round(r30), "r35": round(r35), "keyrisk": keyrisk,
                     "r30pct": round(100 * r30 / len(es))}
    bands = list(range(20, 70, 5))
    out["ages"][k] = [sum(1 for e in es if b <= e["age_at_snapshot"] < b + 5) for b in bands]

# Renteneintritte je Jahr und Szenario mit 90%-Intervall (Poisson-Binomial-Näherung)
for k in keys:
    es = sel(k); out["ret"][k] = {}
    rate = (st.mean(hc_hist.values()) if k == "ALL" else hc_hist[next(o["id"] for o in orgs if o["code"] == k)])
    for sk, s in SCEN.items():
        mean, var, other = [], [], []
        remaining = len(es)
        for y in YEARS:
            ps = [sum(p for m, p in ret_probs(e, s).items() if y * 12 <= m <= y * 12 + 11) for e in es]
            mu = sum(ps); mean.append(round(mu, 1)); var.append(sum(p * (1 - p) for p in ps))
            oth = rate * s["other_mult"] * len(es); other.append(round(oth, 1))  # Annahme: Abgänge werden nachbesetzt
        out["ret"][k][sk] = {"mean": mean, "lo": [round(max(0, m - 1.645 * math.sqrt(v)), 1) for m, v in zip(mean, var)],
                             "hi": [round(m + 1.645 * math.sqrt(v), 1) for m, v in zip(mean, var)], "other": other}
    q = "select substr(exit_date,1,4) y, count(*) n from employees where exit_reason like 'RETIREMENT_%' and exit_reason!='RETIREMENT_DISABILITY' and exit_date>='2015'"
    args = ()
    if k != "ALL":
        q += " and current_org_unit_id=?"; args = (next(o["id"] for o in orgs if o["code"] == k),)
    h = {r["y"]: r["n"] for r in c.execute(q + " group by 1", args)}
    out["hist_ret"][k] = [h.get(str(y), 0) for y in range(2015, 2027)]

# Arbeitslast: Personalbedarf (VZÄ) aus Fallzahlen, Prognose 24 Monate, Kapazität je Szenario
vol = defaultdict(lambda: defaultdict(float))
for r in c.execute("""select t.org_unit_id o, v.month, v.cases_received*t.standard_minutes_per_case m
                      from case_volumes_monthly v join case_types t using(case_type_id)"""):
    i = mi(date.fromisoformat(r["month"]))
    vol[code_of[r["o"]]][i] += r["m"] / MIN_FTE; vol["ALL"][i] += r["m"] / MIN_FTE
last = mi(SNAP); H = 24

def forecast(series, end, h):
    """Saisonales Trendmodell: Niveau = letzte 12 Monate, gedämpfter Trend, Saisonfaktoren der letzten 3 Jahre."""
    y = [series[i] for i in range(end - 35, end + 1)]
    lvl = st.mean(y[-12:]); prev = st.mean(y[-24:-12])
    tr = (lvl - prev) / 12 * 0.5
    seas = {}
    for k in range(12):
        idx = [j for j in range(36) if (end - 35 + j) % 12 == k]
        seas[k] = st.mean(y[j] / st.mean(y[max(0, j - 6):j + 6]) for j in idx)
    resid = [y[j] - st.mean(y[max(0, j - 6):j + 6]) * seas[(end - 35 + j) % 12] for j in range(36)]
    sd = st.pstdev(resid)
    f = [(lvl + tr * (i + 6.5)) * seas[(end + i + 1) % 12] for i in range(h)]
    return f, [sd * math.sqrt(1 + (i + 1) / 6) for i in range(h)]

for k in keys:
    s_ = vol[k]; es = sel(k)
    hist_start = mi(date(2021, 1, 1))
    f, sd = forecast(s_, last, H)
    bt_f, _ = forecast(s_, last - 12, 12)
    act12 = [s_[i] for i in range(last - 11, last + 1)]
    out["backtest"][k] = round(100 * st.mean(abs(a - b) / a for a, b in zip(act12, bt_f)), 1)
    w = {"months": [ym(i) for i in range(hist_start, last + H + 1)], "nhist": last - hist_start + 1,
         "hist": [round(s_[i], 1) for i in range(hist_start, last + 1)], "scen": {}}
    fte0 = sum(e["current_fte"] for e in es)
    rate = (st.mean(hc_hist.values()) if k == "ALL" else hc_hist[next(o["id"] for o in orgs if o["code"] == k)])
    vac_fte = sum(r[0] for r in c.execute("""select p.fte_budget from recruitments r join positions p using(position_id)
                  where r.status='OPEN' """ + ("" if k == "ALL" else f"and p.org_unit_id={next(o['id'] for o in orgs if o['code']==k)}")))
    for sk, s in SCEN.items():
        ramp = [1 + (s["demand"] - 1) * min(1, (i + 1) / 12) for i in range(H)]
        dem = [round(v * r, 1) for v, r in zip(f, ramp)]
        exits = [0.0] * H
        for e in es:
            for m, p in ret_probs(e, s).items():
                if last < m <= last + H: exits[m - last - 1] += p * e["current_fte"]
        cap_no, cap_re, lost, gain = [], [], 0.0, [0.0] * (H + 60)
        for i in range(H):
            cur = fte0 - lost
            oth = rate * s["other_mult"] / 12 * cur
            out_i = exits[i] + oth; lost += out_i
            for j in range(12): gain[i + s["ttf"] + j] += out_i * 0.5  # Einarbeitung 50 %
            for j in range(12, 40): gain[i + s["ttf"] + j] += out_i
            cap_no.append(round(fte0 - lost, 1))
        vg = [0.0] * H
        for i in range(H):
            t = i - s["ttf"] // 2
            vg[i] = 0 if t < 0 else (vac_fte * 0.5 if t < 12 else vac_fte)
        cap_re = [round(cap_no[i] + min(gain[i], fte0) + vg[i], 1) for i in range(H)]
        w["scen"][sk] = {"dem": dem, "lo": [round(max(0, d - 1.645 * x), 1) for d, x in zip(dem, sd)],
                         "hi": [round(d + 1.645 * x, 1) for d, x in zip(dem, sd)], "cap_no": cap_no, "cap_re": cap_re}
    w["fte_hist"] = round(fte0, 1)
    out["work"][k] = w

by_id = {e["employee_id"]: e for e in act}
# Kompetenzen: Inhaber (Stufe >= 3) heute vs. 2030 (Basis), Bedarf laut Stellen
DE = {"REG_LAW": "Melde-, Pass- und Ausweisrecht", "CIVIL_STATUS": "Personenstandsrecht", "RESIDENCE_LAW": "Aufenthaltsrecht",
      "NATIONALITY_LAW": "Staatsangehörigkeitsrecht und Einbürgerung", "ADMIN_OFFENCES": "Ordnungswidrigkeitenrecht",
      "TRADE_LAW": "Gewerberecht", "POLICE_ORDER_LAW": "Ordnungsrecht (OBG NRW)", "SOCIAL_LAW_SGB12": "Sozialhilferecht (SGB XII)",
      "ASYLUM_BENEFITS_LAW": "Asylbewerberleistungsrecht", "HOUSING_BENEFIT_LAW": "Wohngeldrecht", "BUILDING_LAW": "Bauordnungs- und Bauplanungsrecht",
      "STRUCTURAL_REVIEW": "Statik- und Brandschutzprüfung", "PAYROLL_TVOD": "Entgelt- und Besoldungsrecht",
      "SAP_HCM": "SAP-HCM-Administration", "IT_NETWORK": "Netzwerk- und Serveradministration", "IT_SECURITY": "Informationssicherheit (BSI)",
      "SPECIALIST_SOFTWARE": "Fachverfahren (VOIS, ADVIS)", "PUBLIC_PROCUREMENT": "Vergaberecht", "E_FILE": "E-Akte",
      "PROJECT_MGMT": "Projekt- und Changemanagement", "LEADERSHIP": "Führung", "DEESCALATION": "Deeskalation",
      "LANG_ENGLISH": "Englisch", "LANG_TURKISH": "Türkisch", "LANG_ARABIC": "Arabisch", "LANG_UKRAINIAN_RUSSIAN": "Ukrainisch/Russisch"}
for sk in c.execute("select * from skills order by is_critical desc, skill_id").fetchall():
    lv = c.execute("select min(required_level) from position_skill_requirements where skill_id=?", (sk["skill_id"],)).fetchone()[0] or 3
    holders = [by_id[r["employee_id"]] for r in c.execute("""select a.employee_id from employee_skills s join v_active_employees a using(employee_id)
                                              where s.skill_id=? and s.proficiency_level>=?""", (sk["skill_id"], lv))]
    need = c.execute("""select count(*) from position_skill_requirements r join positions p using(position_id)
                        where r.skill_id=? and p.valid_to is null""", (sk["skill_id"],)).fetchone()[0]
    leave = sum(sum(p for m, p in ret_probs(e, SCEN["base"]).items() if m <= 2030 * 12 + 11) for e in holders)
    orgs_ = sorted({code_of[h["current_org_unit_id"]] for h in holders})
    out["skills"].append({"code": sk["code"], "name": DE.get(sk["code"], sk["name"]), "name_en": sk["name"], "level": lv, "cat": sk["category"], "crit": sk["is_critical"],
                          "now": len(holders), "y2030": round(len(holders) - leave, 1), "need": need,
                          "avg_age": round(st.mean(h["age_at_snapshot"] for h in holders), 0) if holders else None,
                          "orgs": orgs_})

# Schlüssel- und Führungsstellen mit Rentenfenster bis 2031 (stellenbezogen, ohne Personenbezug)
for e in sorted(act, key=lambda e: e["m_reg"]):
    if (e["is_key_position"] or e["is_leadership"]) and e["m_reg"] <= 2031 * 12 + 11:
        sks = [r[0] for r in c.execute("""select s.code from position_skill_requirements r join skills s using(skill_id)
                                           where r.position_id=? and s.is_critical=1""", (e["current_position_id"],))]
        out["keypos"].append({"pos": e["position_code"], "title": c.execute("select title_de from positions where position_id=?",
                              (e["current_position_id"],)).fetchone()[0], "org": e["org_unit_code"],
                              "from": ym(max(e["m_long"], last + 1)), "to": ym(e["m_reg"]), "lead": e["is_leadership"], "crit": sks})

OUT.write_text("window.MOCK = " + json.dumps(out, ensure_ascii=False) + ";\n", encoding="utf-8")
print("wrote", OUT, OUT.stat().st_size, "bytes")
print(json.dumps(out["kpi"], indent=0)[:1500]); print("backtest MAPE", out["backtest"])
print("keypos", len(out["keypos"])); print([(s["code"], s["now"], s["y2030"], s["need"]) for s in out["skills"][:10]])
print("ret ALL base", out["ret"]["ALL"]["base"]); print("hist", out["hist_ret"]["ALL"])
w = out["work"]["ALL"]; print("dem last hist", w["hist"][-12:], "fte", w["fte_hist"]); print(w["scen"]["base"]["dem"][:12], w["scen"]["base"]["cap_no"][::6], w["scen"]["base"]["cap_re"][::6])
