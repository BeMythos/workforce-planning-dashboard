"""How the forecasts are made, how good they are, fairness and ethics."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import flow
import store
import ui


def render(C) -> None:
    T, D = C.T, C.data
    ui.guide(T["md_guide"])

    st.markdown(f"### {T['flow']}")
    st.markdown(f'<div class="card" style="padding:10px 12px">{flow.svg(C.lang)}</div>', unsafe_allow_html=True)

    et = D["exit_test"].set_index("model")
    eb = D["exit_bt"]
    wb = D["wl_bt"].set_index("model")
    sb = D["skill_bt"].set_index("model")
    cov = eb[(eb["model"] == "random_forest") & (eb["kind"] == "retirement")]["coverage_80"].iloc[0]

    st.markdown(f"### {T['md_quality']}")
    k = st.columns(4)
    with k[0]:
        ui.kpi(T["md_k_ret"], f"{C.fmt(et.loc['random_forest', 'retirement_pr_auc'], 2)}",
               T["md_k_ret_sub"].format(rule=C.fmt(et.loc["rule_based", "retirement_pr_auc"], 2),
                                        logit=C.fmt(et.loc["logit", "retirement_pr_auc"], 2)))
    with k[1]:
        ui.kpi(T["md_k_cnt"], f"{C.fmt(et.loc['random_forest', 'retirement_expected'])} / "
               f"{C.fmt(et.loc['random_forest', 'retirement_events'])}", T["md_k_cnt_sub"])
    with k[2]:
        ui.kpi(T["md_k_wl"], C.pct(wb.loc["ensemble", "wape"], 1),
               T["md_k_wl_sub"].format(naive=C.pct(wb.loc["seasonal_naive", "wape"], 1)))
    with k[3]:
        ui.kpi(T["md_k_cov"], C.pct(cov), T["md_k_cov_sub"])

    left, right = st.columns([1.15, 1], gap="large")
    with left:
        st.markdown(f"### {T['md_compare']}")
        models = ["rule_based", "rule_extended", "logit", "lightgbm", "random_forest"]
        vals = [et.loc[m, "retirement_pr_auc"] for m in models]
        fig = go.Figure(go.Bar(
            x=vals, y=[T["md_models"][m] for m in models], orientation="h",
            marker=dict(color=[ui.GREY, ui.GREY, ui.GREY, ui.BLUE, ui.BLUE], cornerradius=4),
            text=[C.fmt(v, 2) for v in vals], textposition="outside",
            hovertemplate="PR-AUC %{x:.2f}<extra></extra>"))
        fig = ui.style(fig, 300, None, C.lang, hovermode="closest")
        fig.update_xaxes(range=[0, 1.05], title="PR-AUC", showgrid=True, gridcolor="#edf1f4")
        fig.update_yaxes(showgrid=False)
        st.plotly_chart(fig, width="stretch", config=ui.PLOTLY_CONFIG)
        st.caption(T["md_compare_note"])
    with right:
        st.markdown(f"### {T['card']}")
        items = T["md_card"]
        values = {
            "rf_pr": C.fmt(et.loc["random_forest", "retirement_pr_auc"], 2),
            "wape": C.pct(wb.loc["ensemble", "wape"], 1),
            "sk_mae": C.fmt(sb.loc["random_forest", "mae"], 1),
            "sk_cov": C.pct(sb.loc["random_forest", "coverage_80"]),
        }
        st.markdown("\n".join(f"- **{k_}:** {v.format(**values)}" for k_, v in items))

    st.markdown(f"### {T['fair']}")
    st.caption(T["fair_note"])
    fr = D["fair"][(D["fair"]["target"] == "retirement") & (D["fair"]["variant"] == "without_gender")]
    table = pd.DataFrame({
        T["f_group"]: fr["group"].map(T["g"]), "n": fr["n"].astype(int),
        T["f_obs"]: [C.pct(v, 1) for v in fr["observed_rate"]],
        T["f_pred"]: [C.pct(v, 1) for v in fr["mean_predicted"]],
        T["f_cal"]: [C.fmt(v, 2) for v in fr["calibration_ratio"]],
        "AUC": [C.fmt(v, 3) for v in fr["roc_auc"]],
    })
    st.dataframe(table, hide_index=True, width="stretch", column_config={
        T["f_cal"]: st.column_config.TextColumn(help=T["f_cal_help"])})

    left, right = st.columns([1, 1], gap="large")
    with left:
        st.markdown(f"### {T['shap']}")
        png = store.FIG / "exit_shap_importance_retirement.png"
        if png.exists():
            st.image(str(png), width="stretch")
        st.caption(T["shap_note"])
    with right:
        st.markdown(f"### {T['ethics']}")
        for head, body in T["ethics_items"]:
            st.markdown(f'<div class="ethic"><b>✔ {ui.esc(head)}</b><span>{ui.esc(body)}</span></div>',
                        unsafe_allow_html=True)
