"""Charts used on more than one page."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

import ui


def gap_rows(C, scen: str | None = None):
    g = C.data["gap"]
    return g[(g["scenario"] == (scen or C.scen)) & g["org_unit_id"].isin(C.offices)]


def demand_capacity_chart(C, since: str = "2022-01-01", height: int = 420) -> None:
    """Actual and forecast demand vs. capacity (FTE) with 80 % bands, summed over the chosen offices.

    Summing office quantiles assumes perfectly correlated offices, so the band is conservative.
    """
    T = C.T
    rows = gap_rows(C)
    cols = [c for c in rows.columns if c.startswith(("demand_fte", "capacity_fte"))]
    agg = rows.groupby("month")[cols].sum().reset_index()
    h = C.data["hist"]
    h = h[h["org_unit_id"].isin(C.offices) & (h["month"] >= since)]
    h = h.groupby("month")[["demand_fte", "effective_fte"]].sum().reset_index()

    fig = go.Figure()
    ui.band(fig, agg["month"], agg["demand_fte_p10"], agg["demand_fte_p90"], ui.BLUE_BAND,
            f"{T['demand_fc']} · {T['interval']}")
    ui.band(fig, agg["month"], agg["capacity_fte_p10"], agg["capacity_fte_p90"], ui.ORANGE_BAND,
            f"{T['cap_fc']} · {T['interval']}")
    fig.add_trace(go.Scatter(x=h["month"], y=h["demand_fte"], name=T["demand_hist"],
                             line=dict(color=ui.BLUE, width=1.5, dash="dot"),
                             hovertemplate="%{y:.1f}"))
    fig.add_trace(go.Scatter(x=h["month"], y=h["effective_fte"], name=T["cap_hist"],
                             line=dict(color=ui.ORANGE, width=1.5, dash="dot"),
                             hovertemplate="%{y:.1f}"))
    fig.add_trace(go.Scatter(x=agg["month"], y=agg["demand_fte_p50"], name=T["demand_fc"],
                             line=dict(color=ui.BLUE, width=2.5), hovertemplate="%{y:.1f}"))
    fig.add_trace(go.Scatter(x=agg["month"], y=agg["capacity_fte_p50"], name=T["cap_fc"],
                             line=dict(color=ui.ORANGE, width=2.5), hovertemplate="%{y:.1f}"))
    if len(agg):
        fig.add_vline(x=agg["month"].min(), line=dict(color="#9aa5b1", width=1, dash="dash"))
        fig.add_annotation(x=agg["month"].min(), y=1, yref="paper", text=T["forecast_start"],
                           showarrow=False, xanchor="left", yanchor="top", font=dict(size=11, color="#52606d"))
    fig.update_xaxes(hoverformat="%m/%Y", tickformat="%m/%Y")
    fig = ui.style(fig, height, C.fte, C.lang)
    fig.update_yaxes(rangemode="normal")
    st.plotly_chart(fig, width="stretch", config=ui.PLOTLY_CONFIG)


def risk_badge(C, level: str) -> str:
    return {"high": "🔴 ", "medium": "🟡 ", "low": "🟢 "}[level] + C.T["risk"][level]
