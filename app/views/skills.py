"""Skills: expected qualified staff per skill against the posts that need it."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import store
import ui
from views.common import risk_badge


def render(C) -> None:
    T, D = C.T, C.data
    ui.guide(T["sk_guide"])
    st.caption(T["sk_scope"])
    c1, c2 = st.columns([1, 1.3])
    year = c1.slider(T["year"], 2027, 2036, store.FIVE_YEAR_END, key="sk_year")
    mode = c2.segmented_control(T["assumption"], list(T["modes"]), default="with_replacement", key="sk_mode",
                                format_func=lambda m: T["modes"][m]) or "with_replacement"

    s = store.skills_view(D, C.scen, mode, year)
    risk = store.skill_risk(D, C.scen).set_index("code")
    s["label"] = [C.skill(c_, n) + (" ★" if crit else "") for c_, n, crit in
                  zip(s["code"], s["name"], s["is_critical"])]
    s["risk"] = s["code"].map(risk["risk"])
    s["coverage"] = np.where(s["required_posts"] > 0, s["holders_p50"] / s["required_posts"].clip(lower=1), np.nan)

    k = st.columns(3)
    counts = risk["risk"].value_counts()
    with k[0]:
        ui.kpi(T["sk_k_high"], str(int(counts.get("high", 0))), T["of_skills"].format(n=len(risk)), "crit")
    with k[1]:
        ui.kpi(T["sk_k_med"], str(int(counts.get("medium", 0))), T["of_skills"].format(n=len(risk)), "warn")
    with k[2]:
        loss = risk["knowledge_loss"].mean()
        ui.kpi(T["sk_k_loss"], C.pct(loss), T["sk_k_loss_sub"])

    st.markdown(f"### {T['sk_chart']} {year}")
    order = s.assign(o=s["risk"].map({"high": 0, "medium": 1, "low": 2})).sort_values(
        ["o", "p_shortage"], ascending=[False, True])
    fig = go.Figure()
    fig.add_trace(go.Bar(y=order["label"], x=order["current_holders"], orientation="h", name=T["c_today"],
                         marker=dict(color="#c5ccd3", cornerradius=3), hovertemplate="%{x:.0f}"))
    fig.add_trace(go.Bar(
        y=order["label"], x=order["holders_p50"], orientation="h", name=f"{T['c_exp']} {year}",
        marker=dict(color=ui.BLUE, cornerradius=3), hovertemplate="%{x:.0f}",
        error_x=dict(type="data", symmetric=False, array=order["holders_p90"] - order["holders_p50"],
                     arrayminus=order["holders_p50"] - order["holders_p10"], color=ui.INK, thickness=1.1, width=3)))
    req = order[order["required_posts"] > 0]
    fig.add_trace(go.Scatter(y=req["label"], x=req["required_posts"], mode="markers", name=T["need"],
                             marker=dict(symbol="line-ns", size=18, line=dict(width=3, color=ui.ORANGE)),
                             hovertemplate="%{x:.0f}"))
    fig.update_layout(barmode="group", bargap=0.28, bargroupgap=0.08)
    fig = ui.style(fig, 860, None, C.lang, hovermode="y unified")
    fig.update_xaxes(title=T["persons"], showgrid=True, gridcolor="#edf1f4")
    fig.update_yaxes(showgrid=False)
    st.plotly_chart(fig, width="stretch", config=ui.PLOTLY_CONFIG)
    st.caption(T["sk_note"])

    st.markdown(f"### {T['sk_table']}")
    tbl = s.assign(o=s["risk"].map({"high": 0, "medium": 1, "low": 2})).sort_values(
        ["o", "p_shortage"], ascending=[True, False])
    table = pd.DataFrame({
        T["c_risk"]: [risk_badge(C, r) for r in tbl["risk"]],
        T["c_skill"]: tbl["label"],
        T["c_today"]: tbl["current_holders"].astype(int),
        f"{T['c_exp']} {year}": [f"{C.fmt(m)} ({C.rng(lo, hi)})" for m, lo, hi in
                                 zip(tbl["holders_p50"], tbl["holders_p10"], tbl["holders_p90"])],
        T["c_need"]: tbl["required_posts"].astype(int),
        T["c_cover"]: (tbl["coverage"] * 100).clip(upper=150),
        # without a post that requires the skill there is no demand to fall short of
        T["c_short"]: (tbl["p_shortage"] * 100).where(tbl["required_posts"] > 0),
    })
    st.dataframe(table, hide_index=True, width="stretch", height=420, column_config={
        T["c_cover"]: st.column_config.ProgressColumn(format="%.0f %%", min_value=0, max_value=150,
                                                       help=T["c_cover_help"]),
        T["c_short"]: st.column_config.NumberColumn(format="%.0f %%", help=T["c_short_help"]),
    })
    st.caption(T["sk_star"])

    st.markdown(f"### {T['sk_detail']}")
    labels = {c_: C.skill(c_, n) for c_, n in zip(risk.index, risk["name"])}
    default = list(risk.sort_values("p_shortage", ascending=False).index)
    pick = st.selectbox(T["sk_pick"], default, key="sk_pick", format_func=lambda c_: labels[c_])
    sd = D["skills"][(D["skills"]["scenario"] == store.exit_scenario(C.scen)) & (D["skills"]["code"] == pick)]
    fig = go.Figure()
    for m_, color, bcolor in (("with_replacement", ui.BLUE, ui.BLUE_BAND),
                              ("no_replacement", ui.ORANGE, ui.ORANGE_BAND)):
        x = sd[sd["mode"] == m_]
        ui.band(fig, x["year"], x["holders_p10"], x["holders_p90"], bcolor, f"{T['modes'][m_]} · {T['interval']}")
        fig.add_trace(go.Scatter(x=x["year"], y=x["holders_p50"], name=T["modes"][m_],
                                 line=dict(color=color, width=2.5), hovertemplate="%{y:.0f}"))
    need = int(sd["required_posts"].iloc[0])
    if need:
        fig.add_hline(y=need, line=dict(color=ui.INK, dash="dash", width=1.5),
                      annotation_text=f"{T['need']}: {need}", annotation_position="top left")
    fig.update_xaxes(dtick=1)
    st.plotly_chart(ui.style(fig, 360, T["persons"], C.lang), width="stretch", config=ui.PLOTLY_CONFIG)
