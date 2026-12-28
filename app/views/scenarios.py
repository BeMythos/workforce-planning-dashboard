"""All scenarios side by side, for the chosen organisational unit."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import store
import ui


def render(C) -> None:
    T, D = C.T, C.data
    ui.guide(T["sc_guide"])

    rows = []
    for sc in T["scen"]:
        r, r_lo, r_hi = store.exits_total(D, sc, C.org_key, "retirement")
        e, e_lo, e_hi = store.exits_total(D, sc, C.org_key, "all_exits")
        status = store.office_status(D, sc)
        status = status[status["org_unit_id"].isin(C.offices)]
        g = D["gap"][(D["gap"]["scenario"] == sc) & D["gap"]["org_unit_id"].isin(C.offices)]
        # spare capacity in one office does not fill a gap in another, so clip before summing
        gap = g["gap_fte_p50"].clip(lower=0).groupby(g["month"]).sum().mean()
        skills = int((store.skill_risk(D, sc)["risk"] == "high").sum())
        rows.append({"scen": sc, "ret": r, "ret_rng": C.rng(r_lo, r_hi), "exit": e, "exit_rng": C.rng(e_lo, e_hi),
                     "over": int((status["status"] == "crit").sum()), "gap": gap, "skills": skills})
    df = pd.DataFrame(rows)

    cols = st.columns(4)
    for col, r in zip(cols, df.itertuples()):
        with col:
            active = " ✓" if r.scen == C.scen else ""
            st.markdown(
                f'<div class="scen" style="border-top:5px solid {ui.SCENARIO_COLORS[r.scen]}">'
                f'<div class="name">{ui.esc(T["scen"][r.scen])}{active}</div>'
                f'<div class="desc">{ui.esc(T["scen_help"][r.scen])}</div>'
                f'<div class="row"><span>{ui.esc(T["sc_c_ret"])}</span><b>{C.fmt(r.ret)}</b></div>'
                f'<div class="row"><span>{ui.esc(T["sc_c_exit"])}</span><b>{C.fmt(r.exit)}</b></div>'
                f'<div class="row"><span>{ui.esc(T["sc_c_over"])}</span><b>{r.over} / {len(C.offices)}</b></div>'
                f'<div class="row"><span>{ui.esc(T["sc_c_gap"])}</span><b>{C.fmt(r.gap, 1)}</b></div>'
                f'<div class="row"><span>{ui.esc(T["sc_c_skills"])}</span><b>{r.skills}</b></div></div>',
                unsafe_allow_html=True)

    st.markdown(f"### {T['sc_gap']} · {C.org_label}")
    fig = go.Figure()
    for sc in T["scen"]:
        g = D["gap"][(D["gap"]["scenario"] == sc) & D["gap"]["org_unit_id"].isin(C.offices)]
        s = g.groupby("month")["gap_fte_p50"].sum()
        fig.add_trace(go.Scatter(x=s.index, y=s.values, name=T["scen"][sc], hovertemplate="%{y:.1f}",
                                 line=dict(color=ui.SCENARIO_COLORS[sc], width=3 if sc == C.scen else 2,
                                           dash="solid" if sc == C.scen else "dot")))
    fig.add_hline(y=0, line=dict(color=ui.INK, width=1))
    fig.update_xaxes(hoverformat="%m/%Y", tickformat="%m/%Y")
    fig = ui.style(fig, 400, T["sc_gap_y"], C.lang)
    fig.update_yaxes(rangemode="normal")
    st.plotly_chart(fig, width="stretch", config=ui.PLOTLY_CONFIG)
    st.caption(T["sc_gap_note"])

    st.markdown(f"### {T['sc_ret']}")
    fig = go.Figure()
    e = D["exit"]
    for sc in store.EXIT_SCENARIOS:
        f = e[(e["scenario"] == sc) & (e["method"] == "ml") & (e["org_unit"] == C.org_key)
              & (e["kind"] == "all_exits") & (e["measure"] == "headcount")]
        fig.add_trace(go.Bar(x=f["year"], y=f["mean"], name=T["scen"][sc], hovertemplate="%{y:.1f}",
                             marker=dict(color=ui.SCENARIO_COLORS[sc], cornerradius=3)))
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.06)
    fig.update_xaxes(dtick=1)
    st.plotly_chart(ui.style(fig, 340, T["persons"], C.lang), width="stretch", config=ui.PLOTLY_CONFIG)
    st.caption(T["sc_note"])
