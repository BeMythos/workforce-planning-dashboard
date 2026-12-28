"""Retirements and other exits per year, age structure and key posts."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import store
import ui
from views.common import risk_badge


def render(C) -> None:
    T, D = C.T, C.data
    ui.guide(T["ret_guide"])
    c1, c2 = st.columns([2, 1])
    kind = c1.segmented_control(T["kind"], list(T["kinds"]), default="retirement", key="ret_kind",
                                format_func=lambda k: T["kinds"][k]) or "retirement"
    measure = c2.segmented_control(T["unit"], list(T["units"]), default="headcount", key="ret_unit",
                                   format_func=lambda m: T["units"][m]) or "headcount"

    e = D["exit"]
    f = e[(e["scenario"] == store.exit_scenario(C.scen)) & (e["method"] == "ml") & (e["org_unit"] == C.org_key)
          & (e["kind"] == kind) & (e["measure"] == measure)]
    m5, lo5, hi5 = store.exits_total(D, C.scen, C.org_key, kind, measure)
    m10, lo10, hi10 = store.exits_total(D, C.scen, C.org_key, kind, measure, until=2036)
    k = st.columns(3)
    with k[0]:
        ui.kpi(f"{T['kinds'][kind]} 2027–2031", C.fmt(m5, 0 if measure == "headcount" else 1),
               f"{T['range']} {C.rng(lo5, hi5)}")
    with k[1]:
        ui.kpi(f"{T['kinds'][kind]} 2027–2036", C.fmt(m10, 0 if measure == "headcount" else 1),
               f"{T['range']} {C.rng(lo10, hi10)}")
    peak = f.loc[f["mean"].idxmax()]
    with k[2]:
        ui.kpi(T["peak_year"], str(int(peak["year"])), f"Ø {C.fmt(peak['mean'], 1)} {T['units'][measure]}")

    left, right = st.columns([1.7, 1], gap="large")
    with left:
        st.markdown(f"### {T['ret_chart']} · {C.org_label}")
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=f["year"], y=f["mean"], name=T["ml"], marker=dict(color=ui.BLUE, cornerradius=4),
            error_y=dict(type="data", symmetric=False, array=(f["p90"] - f["mean"]).clip(lower=0),
                         arrayminus=(f["mean"] - f["p10"]).clip(lower=0), color=ui.INK, thickness=1.2, width=5),
            customdata=f[["p10", "p90"]].values,
            hovertemplate="%{y:.1f} (" + T["range"] + " %{customdata[0]:.0f}–%{customdata[1]:.0f})<extra></extra>"))
        if kind == "retirement":
            rb = e[(e["method"] == "rule_based") & (e["org_unit"] == C.org_key) & (e["kind"] == "retirement")
                   & (e["measure"] == measure)]
            fig.add_trace(go.Scatter(x=rb["year"], y=rb["mean"], name=T["rule"], mode="lines+markers",
                                     line=dict(color=ui.GREY, width=2), marker=dict(size=8),
                                     hovertemplate="%{y:.1f}<extra></extra>"))
        fig.update_xaxes(dtick=1)
        st.plotly_chart(ui.style(fig, 400, T["units"][measure], C.lang), width="stretch",
                        config=ui.PLOTLY_CONFIG)
        st.caption(T["ret_note"])
    with right:
        st.markdown(f"### {T['age']}")
        a = D["active"] if C.org == "all" else D["active"][D["active"]["org_unit_id"] == C.org]
        bins = [0, 25, 30, 35, 40, 45, 50, 55, 60, 63, 80]
        labels = ["<25", "25–29", "30–34", "35–39", "40–44", "45–49", "50–54", "55–59", "60–62", "63+"]
        counts = pd.cut(a["age"], bins=bins, labels=labels, right=False).value_counts().reindex(labels)
        counts = counts.where(counts >= 5)
        old = ("55–59", "60–62", "63+")
        fig = go.Figure(go.Bar(x=counts.values, y=labels, orientation="h",
                               marker=dict(color=[ui.ORANGE if lb in old else ui.BLUE for lb in labels],
                                           cornerradius=4),
                               hovertemplate="%{y}: %{x} " + T["persons"] + "<extra></extra>"))
        fig = ui.style(fig, 400, None, C.lang, hovermode="closest")
        fig.update_xaxes(title=T["persons"], showgrid=True, gridcolor="#edf1f4")
        fig.update_yaxes(showgrid=False)
        st.plotly_chart(fig, width="stretch", config=ui.PLOTLY_CONFIG)
        st.caption(T["age_note"])

    st.markdown(f"### {T['key']}")
    ui.guide(T["key_guide"])
    kp = D["keypos"] if C.org == "all" else D["keypos"][D["keypos"]["org_unit"] == C.org]
    only = st.toggle(T["only_risky"], value=True, key="kp_only")
    if only:
        kp = kp[kp["retirement_risk_5y"] != "low"]
    kp = kp.assign(order=kp["retirement_risk_5y"].map({"high": 0, "medium": 1, "low": 2})).sort_values(
        ["order", "likely_from_year", "position_code"])
    title = kp["title_de"].fillna(kp["title"]) if C.lang == "de" else kp["title"]
    table = pd.DataFrame({
        T["c_post"]: kp["position_code"], T["c_title"]: title,
        T["c_office"]: kp["org_unit"].map(C.org_names),
        T["c_ret"]: [risk_badge(C, r) for r in kp["retirement_risk_5y"]],
        T["c_exit"]: [risk_badge(C, r) for r in kp["exit_risk_5y"]],
        T["c_from"]: kp["likely_from_year"].map(lambda y: "–" if pd.isna(y) else str(int(y))),
        T["c_action"]: kp["retirement_risk_5y"].map(T["action"])})
    if table.empty:
        st.success(T["kp_none"])
    else:
        st.dataframe(table, hide_index=True, width="stretch")
