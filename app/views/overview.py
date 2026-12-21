"""Overview: KPIs, the key points in plain words, demand vs. capacity and the office tiles."""

from __future__ import annotations

import streamlit as st

import store
import ui
from views.common import demand_capacity_chart


def render(C) -> None:
    T, D = C.T, C.data
    ui.guide(T["ov_guide"])

    status = store.office_status(D, C.scen)
    status_sel = status[status["org_unit_id"].isin(C.offices)]
    risk = store.skill_risk(D, C.scen)
    act = D["active"] if C.org == "all" else D["active"][D["active"]["org_unit_id"] == C.org]
    r_mean, r_lo, r_hi = store.exits_total(D, C.scen, C.org_key, "retirement")
    e_mean, e_lo, e_hi = store.exits_total(D, C.scen, C.org_key, "all_exits")
    n_crit = int((status_sel["status"] == "crit").sum())
    n_high = int((risk["risk"] == "high").sum())

    k = st.columns(5)
    with k[0]:
        ui.kpi(T["kpi_staff"], C.fmt(len(act)), T["fte_today"].format(fte=C.fmt(act["fte"].sum())))
    with k[1]:
        ui.kpi(T["kpi_ret"], C.fmt(r_mean), f"{T['range']} {C.rng(r_lo, r_hi)}")
    with k[2]:
        ui.kpi(T["kpi_exit"], C.fmt(e_mean), f"{T['range']} {C.rng(e_lo, e_hi)}")
    with k[3]:
        ui.kpi(T["kpi_over"], str(n_crit), T["of_offices"].format(n=len(C.offices)),
               "crit" if n_crit else "ok")
    with k[4]:
        ui.kpi(T["kpi_skills"], str(n_high), T["of_skills"].format(n=len(risk)), "crit" if n_high else "ok")

    st.markdown(f"### {T['insights']}")
    c = st.columns(3)
    e = D["exit"]
    ml = e[(e["scenario"] == store.exit_scenario(C.scen)) & (e["method"] == "ml") & (e["org_unit"] == C.org_key)
           & (e["kind"] == "retirement") & (e["measure"] == "headcount") & (e["year"] <= store.FIVE_YEAR_END)]
    peak = int(ml.loc[ml["mean"].idxmax(), "year"])
    rb = e[(e["method"] == "rule_based") & (e["org_unit"] == C.org_key) & (e["kind"] == "retirement")
           & (e["measure"] == "headcount") & (e["year"] <= 2029)]["mean"].sum()
    ml3 = ml[ml["year"] <= 2029]["mean"].sum()
    with c[0]:
        ui.card(T["ins_ret"], T["ins_ret_body"].format(n=C.fmt(r_mean), peak=peak, rule=C.fmt(rb), ml=C.fmt(ml3)),
                "warn")
    crit = [C.org_names[o] for o in status_sel[status_sel["status"] == "crit"]["org_unit_id"]]
    with c[1]:
        if crit:
            ui.card(T["ins_load"], T["ins_load_body"].format(offices=", ".join(crit)), "crit")
        else:
            ui.card(T["ins_load"], T["ins_load_none"], "ok")
    top = risk[risk["risk"] == "high"].sort_values(["p_shortage", "knowledge_loss"], ascending=False).head(3)
    names = ", ".join(C.skill(code, name) for code, name in zip(top["code"], top["name"]))
    with c[2]:
        ui.card(T["ins_skill"], T["ins_skill_body"].format(skills=names or "–"), "crit" if len(top) else "ok")

    st.markdown(f"### {T['ov_chart']} · {C.org_label}")
    demand_capacity_chart(C)
    st.caption(T["ov_chart_note"])

    st.markdown(f"### {T['offices']}")
    st.caption(T["offices_note"])
    cols = st.columns(3)
    for i, r in enumerate(status.itertuples()):
        with cols[i % 3]:
            ui.office_card(
                C.org_names[r.org_unit_id],
                [(T["o_util"], C.pct(r.utilisation)), (T["o_months"], f"{r.months_at_risk} / 24"),
                 (T["o_gap"], C.fmt(max(r.mean_gap_fte, 0), 1)), (T["o_ret"], C.fmt(r.retirements))],
                r.utilisation, r.status, T["st"][r.status])
            st.write("")
