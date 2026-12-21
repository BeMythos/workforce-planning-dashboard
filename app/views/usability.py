"""Usability test: six tasks with self-reported success and SEQ, then the SUS questionnaire."""

from __future__ import annotations

import csv
import sys
from datetime import datetime

import streamlit as st

import store
import ui

sys.path.insert(0, str(store.ROOT / "src"))
from wfp.usability import COLUMNS, N_SUS, N_TASKS, RESPONSES, SOLVED, load_responses, sus_score  # noqa: E402


def _save(row: dict) -> None:
    RESPONSES.parent.mkdir(parents=True, exist_ok=True)
    new = not RESPONSES.exists()
    with RESPONSES.open("a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        if new:
            w.writeheader()
        w.writerow(row)


def render(C) -> None:
    T = C.T
    ui.guide(T["us_intro"])
    done = load_responses()
    st.caption(T["us_count"].format(n=len(done)))

    if st.session_state.get("us_saved_score") is not None:
        st.success(T["us_saved"] + " " + T["us_score"].format(score=C.fmt(st.session_state["us_saved_score"], 1)))
        if st.button(T["us_next"], icon=":material/person_add:"):
            st.session_state["us_saved_score"] = None
            st.rerun()
        return

    with st.form("usability", clear_on_submit=True, enter_to_submit=False):
        c1, c2 = st.columns([1, 2])
        pid = c1.text_input(T["us_pid"], max_chars=12)
        role = c2.selectbox(T["us_role"], T["us_roles"], index=None, placeholder=T["us_choose"])

        st.markdown(f"### {T['us_tasks']}")
        st.caption(T["us_task_hint"])
        tasks = []
        for i, task in enumerate(T["tasks"], start=1):
            with st.container(border=True):
                st.markdown(f"**{T['us_task']} {i}.** {task}")
                a, b = st.columns([1.4, 1])
                answer = a.text_input(T["us_answer"], key=f"t{i}_a")
                solved = b.radio(T["us_done"], SOLVED, index=None, horizontal=True, key=f"t{i}_s",
                                 format_func=lambda s: T["us_done_opts"][SOLVED.index(s)])
                seq = st.radio(T["us_seq"], list(range(1, 8)), index=None, horizontal=True, key=f"t{i}_q")
                tasks.append((answer, solved, seq))

        st.markdown(f"### {T['us_sus']}")
        st.caption(T["us_sus_hint"])
        sus = []
        for i, item in enumerate(T["sus"], start=1):
            sus.append(st.radio(f"{i}. {item}", [1, 2, 3, 4, 5], index=None, horizontal=True, key=f"sus{i}"))
        comment = st.text_area(T["us_comment"])
        submitted = st.form_submit_button(T["us_submit"], type="primary", icon=":material/save:")

    if submitted:
        if not pid.strip() or any(x is None for x in sus):
            st.error(T["us_missing"])
            return
        score = sus_score(sus)
        row = {"timestamp": datetime.now().isoformat(timespec="seconds"), "participant": pid.strip(),
               "background": role or "", "lang": C.lang, "sus_score": score, "comment": comment.strip()}
        for i, (answer, solved, seq) in enumerate(tasks, start=1):
            row.update({f"t{i}_answer": answer.strip(), f"t{i}_solved": solved or "", f"t{i}_seq": seq or ""})
        row.update({f"sus{i}": v for i, v in enumerate(sus, start=1)})
        assert len(tasks) == N_TASKS and len(sus) == N_SUS
        _save(row)
        st.session_state["us_saved_score"] = score
        st.rerun()

    if len(done):
        with st.expander(T["us_admin"], icon=":material/download:"):
            st.caption(T["us_admin_hint"])
            st.download_button(T["us_download"], RESPONSES.read_bytes(), file_name="responses.csv",
                               mime="text/csv")
