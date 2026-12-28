"""Workload: demand vs. capacity, overload probability, case forecasts and their accuracy."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from views.common import demand_capacity_chart, gap_rows


def render(C) -> None:
    T, D = C.T, C.data
    ui.guide(T["wl_guide"])

    st.markdown(f"### {T['wl_chart']} · {C.org_label}")
    demand_capacity_chart(C, since="2019-01-01")
    st.caption(T["ov_chart_note"])

    st.markdown(f"### {T['heat']}")
    rows = gap_rows(C)
    po = rows.pivot_table(index="month", columns="org_unit_id", values="p_overload")
    fig = go.Figure(go.Heatmap(
        z=po.T.values * 100, x=po.index, y=[C.org_names[o] for o in po.columns],
        colorscale=[[0, "#f3f6f9"], [0.5, "#f6b9a8"], [1, "#c4281c"]], zmin=0, zmax=100, xgap=2, ygap=2,
        colorbar=dict(title="%", thickness=12, len=0.9),
        hovertemplate="%{y}<br>%{x|%m/%Y}: %{z:.0f} %<extra></extra>"))
    fig.update_layout(height=110 + 42 * len(po.columns), margin=dict(l=8, r=8, t=10, b=8),
                      plot_bgcolor="white", font=dict(size=13, color=ui.INK),
                      separators=",." if C.lang == "de" else ".,")
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(dtick="M3", tickformat="%m/%y")
    st.plotly_chart(fig, width="stretch", config=ui.PLOTLY_CONFIG)
    st.caption(T["heat_note"])

    st.markdown(f"### {T['cases']}")
    ct = D["case_types"] if C.org == "all" else D["case_types"][D["case_types"]["org_unit_id"] == C.org]
    names = ct.set_index("code")["name"]
    c1, c2 = st.columns([2, 1])
    code = c1.selectbox(T["case_type"], list(ct["code"]), key=f"case_{C.org_key}",
                        format_func=lambda c_: C.case(c_, names[c_]))
    model = c2.selectbox(T["model"], list(T["models"]), key="case_model", format_func=lambda m: T["models"][m])
    hist = D["cases_hist"][(D["cases_hist"]["code"] == code) & (D["cases_hist"]["month"] >= "2019-01-01")]
    fc = D["cases_fc"][(D["cases_fc"]["code"] == code) & (D["cases_fc"]["model"] == model)]
    factor = 1.15 if C.scen == "demand_surge" else 1.0
    fig = go.Figure()
    ui.band(fig, fc["month"], fc["p10"] * factor, fc["p90"] * factor, ui.BLUE_BAND, T["interval"])
    fig.add_trace(go.Scatter(x=hist["month"], y=hist["cases_received"], name=T["actual"],
                             line=dict(color=ui.INK, width=1.5), hovertemplate="%{y:.0f}"))
    fig.add_trace(go.Scatter(x=fc["month"], y=fc["mean"] * factor, name=T["models"][model],
                             line=dict(color=ui.BLUE, width=2.5), hovertemplate="%{y:.0f}"))
    fig.update_xaxes(hoverformat="%m/%Y", tickformat="%m/%Y")
    st.plotly_chart(ui.style(fig, 360, T["cases_y"], C.lang), width="stretch", config=ui.PLOTLY_CONFIG)
    if factor != 1.0:
        st.caption(T["surge_note"])

    st.markdown(f"### {T['quality']}")
    st.caption(T["quality_note"])
    wb = D["wl_bt"].set_index("model").loc[list(T["models"])]
    best = wb["wape"].idxmin()
    table = pd.DataFrame({
        T["model"]: [("⭐ " if m == best else "") + T["models"][m] for m in wb.index],
        T["q_err"]: [C.pct(v, 1) for v in wb["wape"]],
        T["q_cov"]: wb["coverage_80"].values * 100,
        T["q_peaks"]: wb["recall_using_p90"].values * 100,
    })
    st.dataframe(table, hide_index=True, width="stretch", column_config={
        T["q_err"]: st.column_config.TextColumn(help=T["q_err_help"]),
        T["q_cov"]: st.column_config.ProgressColumn(format="%.0f %%", min_value=0, max_value=100,
                                                     help=T["q_cov_help"]),
        T["q_peaks"]: st.column_config.ProgressColumn(format="%.0f %%", min_value=0, max_value=100,
                                                       help=T["q_peaks_help"]),
    })
