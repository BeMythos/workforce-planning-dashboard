"""Streamlit dashboard for predictive workforce planning (Stadtverwaltung Musterstadt).

Start with:  streamlit run app/app.py

The dashboard only reads the forecast tables in ``outputs/`` and the evaluation tables in
``reports/`` that ``python -m wfp.pipeline`` writes; it does not retrain any model. The only
thing it writes is the usability questionnaire (``usability/responses.csv``).
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))

import store  # noqa: E402
import ui  # noqa: E402
from ctx import Ctx  # noqa: E402
from texts import TEXT  # noqa: E402
from views import model, overview, retirements, scenarios, skills, usability, workload  # noqa: E402

st.set_page_config(page_title="Personalplanung Musterstadt", page_icon="📊", layout="wide",
                   initial_sidebar_state="expanded")
ui.inject_css()
D = store.load()

with st.sidebar:
    lang = st.segmented_control("Sprache / Language", ["de", "en"], default="de", key="lang",
                                format_func=lambda x: "Deutsch" if x == "de" else "English") or "de"
    T = TEXT[lang]
    st.markdown(f"#### {T['filters']}")
    probe = Ctx(lang, "all", "baseline", D)
    # Widget labels change with the language, which would reset the widgets; keep the values
    # in session state and give each language its own widget key.
    ss = st.session_state
    ss.setdefault("org_v", "all")
    ss.setdefault("scen_v", "baseline")
    org_opts, scen_opts = ["all", *store.ORDER], list(T["scen"])
    org = st.selectbox(T["org"], org_opts, index=org_opts.index(ss.org_v), key=f"org_{lang}",
                       format_func=lambda o: probe.T["all_org"] if o == "all" else probe.org_names[o])
    scen = st.radio(T["scenario"], scen_opts, index=scen_opts.index(ss.scen_v), key=f"scen_{lang}",
                    format_func=lambda s: T["scen"][s])
    ss.org_v, ss.scen_v = org, scen
    st.info(T["scen_help"][scen], icon="ℹ️")
    with st.expander(T["help_title"], icon="❓"):
        st.markdown(T["help_body"])
    st.caption(T["footer"])

C = Ctx(lang, org, scen, D)


def _page(module, key: str, icon: str) -> st.Page:
    def render():
        module.render(C)
    render.__name__ = f"page_{key}"
    return st.Page(render, title=T["nav"][key], icon=icon, url_path=key, default=key == "overview")


pages = [
    _page(overview, "overview", ":material/dashboard:"),
    _page(retirements, "retirements", ":material/groups:"),
    _page(workload, "workload", ":material/stacked_line_chart:"),
    _page(skills, "skills", ":material/school:"),
    _page(scenarios, "scenarios", ":material/compare_arrows:"),
    _page(model, "model", ":material/verified_user:"),
    _page(usability, "usability", ":material/fact_check:"),
]
nav = st.navigation(pages, position="top")
ui.hero(T["hero_title"], T["hero_lead"],
        [T["tag_data"], f"{T['org']}: {C.org_label}", f"{T['scenario']}: {T['scen'][scen]}", T["tag_synth"]])
nav.run()
