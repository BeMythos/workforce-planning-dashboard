"""Shared layout pieces: CSS, colours, cards, chips and the Plotly style."""

from __future__ import annotations

import html

import plotly.graph_objects as go
import streamlit as st

# Colours: fixed order for series (never cycled), status colours only for status.
BLUE, ORANGE, AQUA, YELLOW, GREY, INK = "#257de0", "#f47230", "#00a888", "#d28e05", "#8c96a0", "#17212b"
BLUE_BAND, ORANGE_BAND = "rgba(37,125,224,0.16)", "rgba(244,114,48,0.16)"
SCENARIO_COLORS = {"baseline": BLUE, "early_retirement": ORANGE, "labour_shortage": AQUA,
                   "demand_surge": YELLOW}
STATUS_COLORS = {"crit": "#c4281c", "warn": "#b7791f", "ok": "#1f7a44"}
STATUS_BG = {"crit": "#fdecea", "warn": "#fdf3e1", "ok": "#e8f5ec"}

CSS = """
<style>
.block-container {padding-top: 4.2rem; padding-bottom: 3rem; max-width: 1280px;}
h1, h2, h3 {letter-spacing: -0.01em;}
.hero {background: linear-gradient(120deg, #0f2f57 0%, #1f5fbf 100%); color: #fff;
       border-radius: 14px; padding: 22px 26px 18px; margin-bottom: 18px;}
.hero h1 {color: #fff; font-size: 1.9rem; margin: 0 0 4px; padding: 0;}
.hero p {color: #dbe7f7; margin: 0 0 12px; font-size: 0.98rem;}
.hero .tags span {display: inline-block; background: rgba(255,255,255,0.14); color: #fff;
       border-radius: 999px; padding: 3px 11px; margin: 0 6px 4px 0; font-size: 0.82rem;}
.kpi {border: 1px solid #e3e8ee; border-radius: 12px; padding: 14px 16px 12px; background: #fff;
      border-left: 5px solid #1f5fbf; height: 100%;}
.kpi .label {color: #52606d; font-size: 0.86rem; margin-bottom: 2px;}
.kpi .value {font-size: 2.0rem; font-weight: 700; color: #17212b; line-height: 1.15;}
.kpi .sub {color: #52606d; font-size: 0.8rem; margin-top: 2px;}
.card {border: 1px solid #e3e8ee; border-radius: 12px; padding: 14px 16px; background: #fff;
       height: 100%;}
.card h4 {margin: 0 0 6px; font-size: 1.0rem;}
.card p {margin: 0; color: #3e4c59; font-size: 0.92rem;}
.chip {display: inline-block; border-radius: 999px; padding: 2px 10px; font-size: 0.8rem;
       font-weight: 600;}
.office {border: 1px solid #e3e8ee; border-radius: 12px; padding: 12px 14px; background: #fff;}
.office .name {font-weight: 600; font-size: 0.95rem; margin-bottom: 6px;}
.office .row {display: flex; justify-content: space-between; font-size: 0.84rem; color: #3e4c59;
       margin: 2px 0;}
.meter {position: relative; height: 8px; background: #eef2f6; border-radius: 4px; margin: 8px 0 4px;}
.meter i {position: absolute; left: 0; top: 0; bottom: 0; border-radius: 4px;}
.meter b {position: absolute; top: -3px; bottom: -3px; width: 2px; background: #17212b;}
.guide {background: #f3f6f9; border-radius: 10px; padding: 10px 14px; color: #3e4c59;
        font-size: 0.9rem; margin: 2px 0 14px;}
.flow {display: flex; gap: 8px; flex-wrap: wrap; margin: 6px 0 10px;}
.flow div {flex: 1 1 140px; background: #f3f6f9; border-radius: 10px; padding: 10px 12px;
           font-size: 0.86rem; color: #3e4c59;}
.flow b {display: block; color: #17212b; margin-bottom: 2px;}
.small {color: #52606d; font-size: 0.82rem;}
.scen {border: 1px solid #e3e8ee; border-radius: 12px; padding: 12px 14px; background: #fff; height: 100%;}
.scen .name {font-weight: 700; font-size: 1.0rem;}
.scen .desc {color: #52606d; font-size: 0.82rem; min-height: 2.6em; margin: 2px 0 8px;}
.scen .row {display: flex; justify-content: space-between; gap: 8px; font-size: 0.86rem; color: #3e4c59;
       padding: 3px 0; border-top: 1px solid #f0f3f6;}
.ethic {border-left: 4px solid #00a888; background: #f3faf8; border-radius: 8px; padding: 8px 12px;
        margin-bottom: 8px;}
.ethic b {display: block; color: #17212b; font-size: 0.93rem;}
.ethic span {color: #3e4c59; font-size: 0.88rem;}
[data-testid="stSidebar"] {background: #f7f9fb;}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def esc(x) -> str:
    return html.escape(str(x))


def hero(title: str, lead: str, tags: list[str]) -> None:
    chips = "".join(f"<span>{esc(t)}</span>" for t in tags)
    st.markdown(f'<div class="hero"><h1>{esc(title)}</h1><p>{esc(lead)}</p>'
                f'<div class="tags">{chips}</div></div>', unsafe_allow_html=True)


def kpi(label: str, value: str, sub: str = "", status: str | None = None) -> None:
    color = STATUS_COLORS.get(status, "#1f5fbf")
    st.markdown(f'<div class="kpi" style="border-left-color:{color}"><div class="label">{esc(label)}</div>'
                f'<div class="value">{esc(value)}</div><div class="sub">{esc(sub)}</div></div>',
                unsafe_allow_html=True)


def card(title: str, body: str, status: str | None = None) -> None:
    border = f"border-left:5px solid {STATUS_COLORS[status]};" if status else ""
    st.markdown(f'<div class="card" style="{border}"><h4>{esc(title)}</h4><p>{esc(body)}</p></div>',
                unsafe_allow_html=True)


def chip(text: str, status: str) -> str:
    return (f'<span class="chip" style="color:{STATUS_COLORS[status]};background:{STATUS_BG[status]}">'
            f'{esc(text)}</span>')


def guide(text: str) -> None:
    st.markdown(f'<div class="guide">💡 {esc(text)}</div>', unsafe_allow_html=True)


def office_card(name: str, rows: list[tuple[str, str]], util: float, status: str, status_text: str) -> None:
    """Office tile with a utilisation meter (marker at 100 %)."""
    width = max(0.0, min(util / 1.6, 1.0)) * 100
    marker = 1.0 / 1.6 * 100
    rows_html = "".join(f'<div class="row"><span>{esc(k)}</span><b>{esc(v)}</b></div>' for k, v in rows)
    st.markdown(
        f'<div class="office"><div class="name">{esc(name)}</div>{chip(status_text, status)}'
        f'<div class="meter"><i style="width:{width:.0f}%;background:{STATUS_COLORS[status]}"></i>'
        f'<b style="left:{marker:.0f}%"></b></div>{rows_html}</div>', unsafe_allow_html=True)


def style(fig: go.Figure, height: int = 380, ytitle: str | None = None, lang: str = "de",
          hovermode: str = "x unified") -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=36, b=8), hovermode=hovermode,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=12)),
        plot_bgcolor="white", paper_bgcolor="white", yaxis_title=ytitle,
        font=dict(size=13, color=INK), separators=",." if lang == "de" else ".,",
        hoverlabel=dict(bgcolor="white", font_size=13))
    fig.update_xaxes(showgrid=False, linecolor="#cfd9de", ticks="outside", tickcolor="#cfd9de")
    fig.update_yaxes(gridcolor="#edf1f4", zeroline=False, rangemode="tozero")
    return fig


def band(fig: go.Figure, x, lo, hi, color: str, name: str, showlegend: bool = True) -> None:
    x = list(x)
    fig.add_trace(go.Scatter(x=x + x[::-1], y=list(hi) + list(lo)[::-1], fill="toself", fillcolor=color,
                             line=dict(width=0), hoverinfo="skip", name=name, showlegend=showlegend))


PLOTLY_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}
