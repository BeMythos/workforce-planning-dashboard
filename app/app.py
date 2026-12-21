"""Streamlit dashboard for predictive workforce planning (Stadtverwaltung Musterstadt).

Start with:  streamlit run app/app.py

The dashboard only reads the forecast tables in ``outputs/`` and the evaluation tables in
``reports/`` that ``python -m wfp.pipeline`` writes; it does not retrain any model.
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
from texts import CASE_DE, SKILL_DE, TEXT  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT, MET, FIG = ROOT / "outputs", ROOT / "reports" / "metrics", ROOT / "reports" / "figures"
DB = ROOT / "data" / "musterstadt_hr.db"

# fixed categorical order (never cycled); status colours reserved for status
BLUE, ORANGE, AQUA, GREY, INK = "#257de0", "#f47230", "#00b894", "#8c8c8c", "#191919"
BLUE_BAND, ORANGE_BAND = "rgba(37,125,224,0.18)", "rgba(244,114,48,0.18)"
STATUS = {"crit": "#c4281c", "warn": "#9a6a00", "ok": "#1f7a44"}
ORDER = (10, 32, 33, 34, 50, 63)
GROUPS = {
    "de": {"f": "Frauen", "m": "Männer", "civil_servant": "Beamtinnen und Beamte",
           "public_employee": "Tarifbeschäftigte", "full_time": "Vollzeit", "part_time": "Teilzeit"},
    "en": {"f": "Women", "m": "Men", "civil_servant": "Civil servants",
           "public_employee": "Public employees", "full_time": "Full-time", "part_time": "Part-time"},
}

st.set_page_config(page_title="Personalplanung Musterstadt", page_icon="📊", layout="wide")


# --------------------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------------------

@st.cache_data
def load():
    d = {
        "exit": pd.read_csv(OUT / "exit_forecast.csv"),
        "keypos": pd.read_csv(OUT / "key_position_risk.csv"),
        "gap": pd.read_csv(OUT / "capacity_gap_forecast.csv", parse_dates=["month"]),
        "hist": pd.read_csv(OUT / "workload_history_offices.csv", parse_dates=["month"]),
        "cases_fc": pd.read_csv(OUT / "workload_forecast_case_types.csv", parse_dates=["month"]),
        "skills": pd.read_csv(OUT / "skill_forecast.csv"),
        "skill_rank": pd.read_csv(OUT / "skill_risk_ranking.csv"),
        "exit_test": pd.read_csv(MET / "exit_test_metrics.csv"),
        "exit_bt": pd.read_csv(MET / "exit_backtest_summary.csv"),
        "fair": pd.read_csv(MET / "exit_fairness.csv"),
        "wl_bt": pd.read_csv(MET / "workload_backtest_summary.csv"),
        "skill_bt": pd.read_csv(MET / "skill_backtest_summary.csv"),
    }
    with sqlite3.connect(DB) as con:
        d["orgs"] = pd.read_sql("SELECT org_unit_id, code, name_de, name_en FROM org_units", con)
        d["active"] = pd.read_sql(
            "SELECT current_org_unit_id AS org_unit_id, age_at_snapshot AS age, current_fte AS fte "
            "FROM v_active_employees", con)
        d["case_types"] = pd.read_sql("SELECT code, org_unit_id, name FROM case_types", con)
        cv = pd.read_sql("SELECT ct.code, cv.month, cv.cases_received FROM case_volumes_monthly cv "
                         "JOIN case_types ct USING(case_type_id)", con, parse_dates=["month"])
        d["cases_hist"] = cv
    return d


D = load()

# --------------------------------------------------------------------------------------
# Controls
# --------------------------------------------------------------------------------------

with st.sidebar:
    lang = st.radio("Sprache / Language", ["de", "en"], format_func=lambda x: "Deutsch" if x == "de" else "English",
                    horizontal=True)
    T = TEXT[lang]
    name_col = "name_de" if lang == "de" else "name_en"
    org_names = {int(r.org_unit_id): f"{r.org_unit_id} {getattr(r, name_col).split(' (')[0]}"
                 for r in D["orgs"].itertuples()}
    org = st.selectbox(T["org"], ["all", *ORDER],
                       format_func=lambda o: T["all_org"] if o == "all" else org_names[o])
    scen = st.radio(T["scenario"], list(T["scen"]), format_func=lambda s: T["scen"][s])
    st.caption(T["scen_help"][scen])
    st.divider()
    st.caption(T["badge"])

exit_scen = scen if scen in ("early_retirement", "labour_shortage") else "baseline"
skill_scen = exit_scen
org_key = "all" if org == "all" else str(org)
offices = list(ORDER) if org == "all" else [org]


def fmt(v, d=0):
    s = f"{v:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if lang == "de" else s


def layout(fig, height=380, ytitle=None):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), hovermode="x unified",
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                      plot_bgcolor="white", yaxis_title=ytitle, font=dict(size=13))
    fig.update_xaxes(showgrid=False, linecolor="#cfd9de")
    fig.update_yaxes(gridcolor="#e6e6e6", zeroline=False, rangemode="tozero")
    return fig


def band(fig, x, lo, hi, color, name, showlegend=True):
    fig.add_trace(go.Scatter(x=list(x) + list(x)[::-1], y=list(hi) + list(lo)[::-1], fill="toself",
                             fillcolor=color, line=dict(width=0), hoverinfo="skip", name=name,
                             showlegend=showlegend))


def skill_name(code, fallback):
    return SKILL_DE.get(code, fallback) if lang == "de" else fallback


def case_name(code, fallback):
    return CASE_DE.get(code, fallback) if lang == "de" else fallback


def gap_for(offs, scenario):
    g = D["gap"][(D["gap"]["scenario"] == scenario) & D["gap"]["org_unit_id"].isin(offs)]
    cols = [c for c in g.columns if c.startswith(("demand_fte", "capacity_fte"))]
    # summing office quantiles assumes perfectly correlated offices: a conservative band
    agg = g.groupby("month")[cols].sum().reset_index()
    return g, agg


# --------------------------------------------------------------------------------------
# Header
# --------------------------------------------------------------------------------------

st.title(T["title"])
st.caption(T["lead"])
tabs = st.tabs(T["tabs"])

ex = D["exit"]
ex_sel = ex[(ex["scenario"] == exit_scen) & (ex["org_unit"] == org_key) & (ex["method"] == "ml")]


def five_year(kind, measure="headcount", frame=ex_sel):
    f = frame[(frame["kind"] == kind) & (frame["measure"] == measure) & (frame["year"] <= 2031)]
    return f["mean"].sum(), f["p10"].sum(), f["p90"].sum()


# --------------------------------------------------------------------------------------
# 1 Overview
# --------------------------------------------------------------------------------------

with tabs[0]:
    act = D["active"] if org == "all" else D["active"][D["active"]["org_unit_id"] == org]
    gap_rows, gap_agg = gap_for(offices, scen)
    over = (D["gap"][D["gap"]["scenario"] == scen].groupby("org_unit_id")["p_overload"]
            .apply(lambda s: (s > 0.5).sum()))
    rank = D["skills"][(D["skills"]["scenario"] == skill_scen) & (D["skills"]["mode"] == "with_replacement")
                       & (D["skills"]["year"] == 2031)]
    r_mean, r_lo, r_hi = five_year("retirement")
    e_mean, e_lo, e_hi = five_year("all_exits")
    c = st.columns(3) + st.columns(3)
    c[0].metric(T["kpi_staff"], fmt(len(act)))
    c[1].metric(T["kpi_fte"], fmt(act["fte"].sum()))
    c[2].metric(T["kpi_ret"], fmt(r_mean), help=f"{T['interval']}: {fmt(r_lo)}–{fmt(r_hi)}")
    c[3].metric(T["kpi_exit"], fmt(e_mean), help=f"{T['interval']}: {fmt(e_lo)}–{fmt(e_hi)}")
    c[4].metric(T["kpi_over"], f"{int((over.reindex(offices) >= 12).sum())} / {len(offices)}")
    c[5].metric(T["kpi_skills"], str(int((D["skill_rank"]["risk_level"] == "high").sum())))
    st.caption(f"{T['kpi_ret']}: {T['interval']} {fmt(r_lo)}–{fmt(r_hi)} · "
               f"{T['kpi_exit']}: {fmt(e_lo)}–{fmt(e_hi)}")

    left, right = st.columns([1.35, 1])
    with left:
        st.subheader(T["ov_chart"])
        h = D["hist"][D["hist"]["org_unit_id"].isin(offices) & (D["hist"]["month"] >= "2022-01-01")]
        h = h.groupby("month")[["demand_fte", "effective_fte"]].sum().reset_index()
        fig = go.Figure()
        band(fig, gap_agg["month"], gap_agg["demand_fte_p10"], gap_agg["demand_fte_p90"], BLUE_BAND,
             f"{T['demand_fc']} · {T['interval']}")
        band(fig, gap_agg["month"], gap_agg["capacity_fte_p10"], gap_agg["capacity_fte_p90"], ORANGE_BAND,
             f"{T['cap_fc']} · {T['interval']}")
        fig.add_trace(go.Scatter(x=h["month"], y=h["demand_fte"], name=T["demand_hist"],
                                 line=dict(color=BLUE, width=1.5, dash="dot")))
        fig.add_trace(go.Scatter(x=h["month"], y=h["effective_fte"], name=T["cap_hist"],
                                 line=dict(color=ORANGE, width=1.5, dash="dot")))
        fig.add_trace(go.Scatter(x=gap_agg["month"], y=gap_agg["demand_fte_p50"], name=T["demand_fc"],
                                 line=dict(color=BLUE, width=2.5)))
        fig.add_trace(go.Scatter(x=gap_agg["month"], y=gap_agg["capacity_fte_p50"], name=T["cap_fc"],
                                 line=dict(color=ORANGE, width=2.5)))
        st.plotly_chart(layout(fig, 420, "VZÄ" if lang == "de" else "FTE"), width="stretch")
        st.caption(T["ov_note"])
    rows = []
    exs = ex[(ex["scenario"] == exit_scen) & (ex["method"] == "ml")]
    for o in ORDER:
        m5, _, _ = five_year("retirement", frame=exs[exs["org_unit"] == str(o)])
        g = D["gap"][(D["gap"]["scenario"] == scen) & (D["gap"]["org_unit_id"] == o)]
        util = g[g["month"].dt.year == 2027]["utilisation_p50"].median()
        n_over = int((g["p_overload"] > 0.5).sum())
        status = "crit" if n_over >= 12 else "warn" if n_over >= 3 or util > 0.95 else "ok"
        rows.append({T["office"]: org_names[o], T["ret_5y"]: round(m5, 1),
                     T["util"]: round(util, 2), T["p_over"]: f"{n_over} / 24",
                     T["status"]: {"crit": "🔴 ", "warn": "🟡 ", "ok": "🟢 "}[status] + T[f"st_{status}"]})
    with right:
        top = D["skill_rank"][D["skill_rank"]["risk_level"] == "high"].head(4)
        st.subheader(T["hints"])
        crit_offices = [r[T["office"]] for r in rows if r[T["status"]].startswith("🔴")]
        if lang == "de":
            st.markdown(f"- **Überlastung wahrscheinlich:** {', '.join(crit_offices) or 'keine'}.\n"
                        f"- **Kompetenzen mit hohem Risiko bis 2031:** "
                        f"{', '.join(skill_name(c_, n) for c_, n in zip(top['code'], top['name']))}.\n"
                        f"- Die Spannen zeigen Unsicherheit. Werte am Rand sind möglich, aber seltener.\n"
                        f"- Alle Zahlen sind Planungshinweise. Entscheidungen treffen Personalamt und Ämter.")
        else:
            st.markdown(f"- **Overload likely:** {', '.join(crit_offices) or 'none'}.\n"
                        f"- **High-risk skills by 2031:** {', '.join(top['name'])}.\n"
                        f"- Ranges show uncertainty; values near the edges are possible but less likely.\n"
                        f"- All figures are planning signals. HR and the offices make the decisions.")
    st.subheader(T["status_table"])
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

# --------------------------------------------------------------------------------------
# 2 Retirements
# --------------------------------------------------------------------------------------

with tabs[1]:
    c1, c2 = st.columns(2)
    kind = c1.radio(T["kind"], list(T["kinds"]), format_func=lambda k: T["kinds"][k], horizontal=True)
    measure = c2.radio(T["measure"], list(T["measures"]), format_func=lambda m: T["measures"][m],
                       horizontal=True)
    left, right = st.columns([1.7, 1])
    with left:
        st.subheader(T["ret_chart"])
        f = ex_sel[(ex_sel["kind"] == kind) & (ex_sel["measure"] == measure)]
        fig = go.Figure()
        fig.add_trace(go.Bar(x=f["year"], y=f["p50"], name=T["ml"], marker_color=BLUE,
                             error_y=dict(type="data", symmetric=False, array=f["p90"] - f["p50"],
                                          arrayminus=f["p50"] - f["p10"], color=INK, thickness=1.2),
                             hovertemplate="%{y} (" + T["interval"] + ")"))
        if kind == "retirement":
            rb = ex[(ex["method"] == "rule_based") & (ex["org_unit"] == org_key) & (ex["measure"] == measure)]
            fig.add_trace(go.Scatter(x=rb["year"], y=rb["mean"], name=T["rule"], mode="lines+markers",
                                     line=dict(color=GREY, width=2), marker=dict(size=8)))
        fig.update_xaxes(dtick=1)
        st.plotly_chart(layout(fig, 400, T["measures"][measure]), width="stretch")
        st.caption(T["ret_note"] + " " + ("Striche: " if lang == "de" else "Whiskers: ") + T["interval"] + ".")
    with right:
        st.subheader(T["age_chart"])
        a = D["active"] if org == "all" else D["active"][D["active"]["org_unit_id"] == org]
        bins = [0, 25, 30, 35, 40, 45, 50, 55, 60, 63, 70]
        labels = ["<25", "25–29", "30–34", "35–39", "40–44", "45–49", "50–54", "55–59", "60–62", "63+"]
        counts = pd.cut(a["age"], bins=bins, labels=labels, right=False).value_counts().reindex(labels)
        counts = counts.where(counts >= 5)
        fig = go.Figure(go.Bar(x=counts.values, y=labels, orientation="h",
                               marker_color=[ORANGE if l_ in ("55–59", "60–62", "63+") else BLUE for l_ in labels]))
        st.plotly_chart(layout(fig, 360), width="stretch")
        st.caption(T["age_note"])

    st.subheader(T["key_table"])
    kp = D["keypos"] if org == "all" else D["keypos"][D["keypos"]["org_unit"] == org]
    kp = kp.assign(order=kp["retirement_risk_5y"].map({"high": 0, "medium": 1, "low": 2})).sort_values(
        ["order", "position_code"])
    rec = {"high": T["rec_high"], "medium": T["rec_med"], "low": T["rec_low"]}
    icon = {"high": "🔴 ", "medium": "🟡 ", "low": "🟢 "}
    st.dataframe(pd.DataFrame({
        T["position"]: kp["position_code"], T["post_title"]: kp["title"],
        T["office"]: kp["org_unit"].map(org_names),
        T["risk"]: [icon[r] + T["risk_lvl"][r] for r in kp["retirement_risk_5y"]],
        T["exit_risk"]: [T["risk_lvl"][r] for r in kp["exit_risk_5y"]],
        T["from_year"]: kp["likely_from_year"].map(lambda y: "" if pd.isna(y) else str(int(y))),
        T["recommend"]: kp["retirement_risk_5y"].map(rec)}), hide_index=True, width="stretch")
    st.caption(T["key_note"])

# --------------------------------------------------------------------------------------
# 3 Workload
# --------------------------------------------------------------------------------------

with tabs[2]:
    st.subheader(T["wl_chart"])
    g_rows, g_agg = gap_for(offices, scen)
    h = D["hist"][D["hist"]["org_unit_id"].isin(offices) & (D["hist"]["month"] >= "2019-01-01")]
    h = h.groupby("month")[["demand_fte", "effective_fte"]].sum().reset_index()
    fig = go.Figure()
    band(fig, g_agg["month"], g_agg["demand_fte_p10"], g_agg["demand_fte_p90"], BLUE_BAND,
         f"{T['demand_fc']} · {T['interval']}")
    band(fig, g_agg["month"], g_agg["capacity_fte_p10"], g_agg["capacity_fte_p90"], ORANGE_BAND,
         f"{T['cap_fc']} · {T['interval']}")
    fig.add_trace(go.Scatter(x=h["month"], y=h["demand_fte"], name=T["demand_hist"],
                             line=dict(color=BLUE, width=1.5, dash="dot")))
    fig.add_trace(go.Scatter(x=h["month"], y=h["effective_fte"], name=T["cap_hist"],
                             line=dict(color=ORANGE, width=1.5, dash="dot")))
    fig.add_trace(go.Scatter(x=g_agg["month"], y=g_agg["demand_fte_p50"], name=T["demand_fc"],
                             line=dict(color=BLUE, width=2.5)))
    fig.add_trace(go.Scatter(x=g_agg["month"], y=g_agg["capacity_fte_p50"], name=T["cap_fc"],
                             line=dict(color=ORANGE, width=2.5)))
    st.plotly_chart(layout(fig, 420, "VZÄ" if lang == "de" else "FTE"), width="stretch")

    st.subheader(T["p_over_chart"])
    po = g_rows.pivot_table(index="month", columns="org_unit_id", values="p_overload")
    fig = go.Figure(go.Heatmap(z=po.T.values * 100, x=po.index, y=[org_names[o] for o in po.columns],
                               colorscale=[[0, "#f3f6f8"], [1, "#c4281c"]], zmin=0, zmax=100,
                               colorbar=dict(title="%"),
                               hovertemplate="%{y}<br>%{x|%m/%Y}: %{z:.0f} %<extra></extra>"))
    fig.update_layout(height=90 + 40 * len(po.columns), margin=dict(l=10, r=10, t=10, b=10))
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig, width="stretch")
    st.caption(T["p_over_note"])

    st.subheader(T["wl_case_chart"])
    ct = D["case_types"] if org == "all" else D["case_types"][D["case_types"]["org_unit_id"] == org]
    c1, c2 = st.columns([2, 1])
    code = c1.selectbox(T["case_type"], ct["code"], format_func=lambda c_: case_name(
        c_, ct.set_index("code").loc[c_, "name"]))
    model = c2.selectbox(T["model"], list(T["models"]), format_func=lambda m: T["models"][m])
    hist = D["cases_hist"][(D["cases_hist"]["code"] == code) & (D["cases_hist"]["month"] >= "2019-01-01")]
    fc = D["cases_fc"][(D["cases_fc"]["code"] == code) & (D["cases_fc"]["model"] == model)]
    factor = 1.15 if scen == "demand_surge" else 1.0
    fig = go.Figure()
    band(fig, fc["month"], fc["p10"] * factor, fc["p90"] * factor, BLUE_BAND, T["interval"])
    fig.add_trace(go.Scatter(x=hist["month"], y=hist["cases_received"], name=T["actual"],
                             line=dict(color=INK, width=1.5)))
    fig.add_trace(go.Scatter(x=fc["month"], y=fc["mean"] * factor, name=T["models"][model],
                             line=dict(color=BLUE, width=2.5)))
    st.plotly_chart(layout(fig, 360, T["cases"]), width="stretch")
    st.caption(T["wl_note"])

    st.markdown(f"**{T['backtest_table']}**")
    wb = D["wl_bt"].set_index("model").loc[list(T["models"])]
    st.dataframe(pd.DataFrame({
        T["model"]: [T["models"][m] for m in wb.index],
        "WAPE": (wb["wape"] * 100).round(1).astype(str) + " %",
        "MASE": wb["mase"].round(2),
        ("Abdeckung 80-%-Intervall" if lang == "de" else "80 % interval coverage"):
            (wb["coverage_80"] * 100).round(0).astype(int).astype(str) + " %",
        ("Spitzen erkannt (P90)" if lang == "de" else "Peaks detected (P90)"):
            (wb["recall_using_p90"] * 100).round(0).astype(int).astype(str) + " %",
    }), hide_index=True, width="stretch")

# --------------------------------------------------------------------------------------
# 4 Skills
# --------------------------------------------------------------------------------------

with tabs[3]:
    st.subheader(T["skills_chart"])
    c1, c2 = st.columns(2)
    year = c1.slider(T["year"], 2027, 2036, 2031)
    mode = c2.radio(T["mode"], list(T["modes"]), format_func=lambda m: T["modes"][m], horizontal=True)
    s = D["skills"][(D["skills"]["scenario"] == skill_scen) & (D["skills"]["mode"] == mode)
                    & (D["skills"]["year"] == year)].copy()
    risk = D["skill_rank"].set_index("code")["risk_level"]
    s["label"] = [skill_name(c_, n) for c_, n in zip(s["code"], s["name"])]
    s = s.sort_values(["p_shortage", "current_holders"], ascending=[True, True])
    fig = go.Figure()
    fig.add_trace(go.Bar(y=s["label"], x=s["current_holders"], orientation="h", name=T["today"],
                         marker_color=GREY))
    fig.add_trace(go.Bar(y=s["label"], x=s["holders_p50"], orientation="h", name=f"{T['expected']} {year}",
                         marker_color=BLUE,
                         error_x=dict(type="data", symmetric=False, array=s["holders_p90"] - s["holders_p50"],
                                      arrayminus=s["holders_p50"] - s["holders_p10"], color=INK,
                                      thickness=1.2)))
    req = s[s["required_posts"] > 0]
    fig.add_trace(go.Scatter(y=req["label"], x=req["required_posts"], mode="markers", name=T["posts"],
                             marker=dict(symbol="line-ns", size=16, line=dict(width=3, color=INK))))
    fig.update_layout(barmode="group", bargap=0.25)
    fig = layout(fig, 820)
    fig.update_layout(hovermode="y unified")
    st.plotly_chart(fig, width="stretch")
    st.caption(T["skills_note"])

    tbl = s.sort_values("p_shortage", ascending=False)
    icon = {"high": "🔴 ", "medium": "🟡 ", "low": "🟢 "}
    st.dataframe(pd.DataFrame({
        T["skill"]: tbl["label"] + np.where(tbl["is_critical"] == 1, f" ({T['critical']})", ""),
        T["today"]: tbl["current_holders"],
        f"{T['expected']} {year}": [f"{fmt(m)} ({fmt(lo)}–{fmt(hi)})" for m, lo, hi in
                                    zip(tbl["holders_p50"], tbl["holders_p10"], tbl["holders_p90"])],
        T["posts"]: tbl["required_posts"],
        T["p_short"]: (tbl["p_shortage"] * 100).round(0).astype(int).astype(str) + " %",
        T["risk_level"] + " 2031": [icon[risk[c_]] + T["risk_lvl"][risk[c_]] for c_ in tbl["code"]],
    }), hide_index=True, width="stretch")

    st.subheader(T["skill_detail"])
    pick = st.selectbox(T["skill"], D["skill_rank"]["code"],
                        format_func=lambda c_: skill_name(c_, D["skill_rank"].set_index("code").loc[c_, "name"]))
    sd = D["skills"][(D["skills"]["scenario"] == skill_scen) & (D["skills"]["code"] == pick)]
    fig = go.Figure()
    for m_, color, bcolor in (("with_replacement", BLUE, BLUE_BAND), ("no_replacement", ORANGE, ORANGE_BAND)):
        x = sd[sd["mode"] == m_]
        band(fig, x["year"], x["holders_p10"], x["holders_p90"], bcolor, f"{T['modes'][m_]} · {T['interval']}")
        fig.add_trace(go.Scatter(x=x["year"], y=x["holders_p50"], name=T["modes"][m_], line=dict(color=color)))
    need = int(sd["required_posts"].iloc[0])
    if need:
        fig.add_hline(y=need, line=dict(color=INK, dash="dash"), annotation_text=T["posts"])
    st.plotly_chart(layout(fig, 340), width="stretch")

# --------------------------------------------------------------------------------------
# 5 Model and ethics
# --------------------------------------------------------------------------------------

with tabs[4]:
    st.subheader(T["flow_title"])
    cols = st.columns(len(T["flow"]))
    for col, (head, body) in zip(cols, T["flow"]):
        col.markdown(f"**{head}**  \n{body}")
    st.divider()
    left, right = st.columns([1.2, 1])
    with left:
        st.subheader(T["card"])
        et = D["exit_test"].set_index("model")
        eb = D["exit_bt"]
        wb = D["wl_bt"].set_index("model")
        sb = D["skill_bt"].set_index("model")
        cov_rf = eb[(eb["model"] == "random_forest") & (eb["kind"] == "retirement")]["coverage_80"].iloc[0]
        if lang == "de":
            card = [
                ("Renteneintritte und Abgänge", "Random Forest (500 Bäume) auf 5.488 Personenjahren 2012–2025; "
                 "Vergleich: logistische Regression, LightGBM, Regelaltersgrenze"),
                ("Prognosegüte Rente (Test 2023–2025)",
                 f"PR-AUC {et.loc['random_forest', 'retirement_pr_auc']:.2f} (logistische Regression "
                 f"{et.loc['logit', 'retirement_pr_auc']:.2f}, Regel {et.loc['rule_based', 'retirement_pr_auc']:.2f}); "
                 f"erwartet {et.loc['random_forest', 'retirement_expected']:.0f} vs. "
                 f"{et.loc['random_forest', 'retirement_events']:.0f} tatsächlich"),
                ("Intervalle Abgänge", f"{cov_rf * 100:.0f} % der Amt-Jahre im 80-%-Intervall (Rückblick ab 2023)"),
                ("Arbeitslast", "Ensemble aus SARIMA und LightGBM; Vergleich: Prophet, saisonal naiv"),
                ("Prognosegüte Arbeitslast", f"WAPE {wb.loc['ensemble', 'wape'] * 100:.1f} % "
                 f"(SARIMA {wb.loc['sarima', 'wape'] * 100:.1f} %, Prophet {wb.loc['prophet', 'wape'] * 100:.1f} %)"),
                ("Kompetenzen", f"Monte-Carlo über Abgangsrisiken; Rückblick 2023→2026: Fehler "
                 f"{sb.loc['random_forest', 'mae']:.1f} Personen je Kompetenz, "
                 f"{sb.loc['random_forest', 'coverage_80'] * 100:.0f} % im 80-%-Intervall"),
                ("Daten", "Synthetischer HR-Export, Stand 30.11.2026; keine echten Personen"),
                ("Grenzen", "Strukturbrüche (neue Gesetze, Migration) sind nur über Szenarien abbildbar; "
                 "kleine Fallzahlen je Amt"),
            ]
        else:
            card = [
                ("Retirements and exits", "Random Forest (500 trees) on 5,488 person-years 2012–2025; "
                 "compared with logistic regression, LightGBM, statutory age rule"),
                ("Retirement accuracy (test 2023–2025)",
                 f"PR-AUC {et.loc['random_forest', 'retirement_pr_auc']:.2f} (logistic regression "
                 f"{et.loc['logit', 'retirement_pr_auc']:.2f}, rule {et.loc['rule_based', 'retirement_pr_auc']:.2f}); "
                 f"expected {et.loc['random_forest', 'retirement_expected']:.0f} vs. "
                 f"{et.loc['random_forest', 'retirement_events']:.0f} actual"),
                ("Exit intervals", f"{cov_rf * 100:.0f} % of office-years inside the 80 % interval (backtest from 2023)"),
                ("Workload", "Ensemble of SARIMA and LightGBM; compared with Prophet, seasonal naive"),
                ("Workload accuracy", f"WAPE {wb.loc['ensemble', 'wape'] * 100:.1f} % "
                 f"(SARIMA {wb.loc['sarima', 'wape'] * 100:.1f} %, Prophet {wb.loc['prophet', 'wape'] * 100:.1f} %)"),
                ("Skills", f"Monte Carlo over exit risks; backtest 2023→2026: error "
                 f"{sb.loc['random_forest', 'mae']:.1f} people per skill, "
                 f"{sb.loc['random_forest', 'coverage_80'] * 100:.0f} % inside the 80 % interval"),
                ("Data", "Synthetic HR export as of 30 Nov 2026; no real persons"),
                ("Limits", "Structural breaks (new laws, migration) only via scenarios; small numbers per office"),
            ]
        st.markdown("\n".join(f"- **{k}:** {v}" for k, v in card))

        st.subheader(T["fair"])
        fr = D["fair"][(D["fair"]["target"] == "retirement") & (D["fair"]["variant"] == "without_gender")]
        st.dataframe(pd.DataFrame({
            ("Gruppe" if lang == "de" else "Group"): fr["group"].map(GROUPS[lang]),
            "n": fr["n"],
            ("Beobachtet" if lang == "de" else "Observed"): (fr["observed_rate"] * 100).round(1).astype(str) + " %",
            ("Prognose" if lang == "de" else "Predicted"): (fr["mean_predicted"] * 100).round(1).astype(str) + " %",
            ("Kalibrierung" if lang == "de" else "Calibration"): fr["calibration_ratio"].round(2),
            "AUC": fr["roc_auc"].round(3),
        }), hide_index=True, width="stretch")
        st.caption(T["fair_note"])
    with right:
        st.subheader(T["ethics"])
        for head, body in T["ethics_items"]:
            st.markdown(f"**{head}**  \n{body}")
        st.subheader(T["assumptions"])
        st.dataframe(pd.DataFrame({T["scenario"]: [T["scen"][k] for k in T["scen"]],
                                   ("Annahme" if lang == "de" else "Assumption"): [T["scen_help"][k] for k in T["scen"]]}),
                     hide_index=True, width="stretch")
    st.subheader(T["shap"])
    shap_png = FIG / "exit_shap_beeswarm_retirement.png"
    if shap_png.exists():
        st.image(str(shap_png), width=720)
