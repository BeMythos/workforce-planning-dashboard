"""Smoke tests for the Streamlit dashboard: every page renders without an exception."""

import csv
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from wfp import usability

ROOT = Path(__file__).resolve().parents[1]
PAGES = ["overview", "retirements", "workload", "skills", "scenarios", "model", "usability"]


def _page_script(app_dir: str, page: str, lang: str, scen: str, org) -> None:
    import importlib
    import sys

    sys.path.insert(0, app_dir)
    import store
    import ui
    from ctx import Ctx

    ui.inject_css()
    module = importlib.import_module(f"views.{page}")
    module.render(Ctx(lang, org, scen, store.load()))


@pytest.mark.parametrize("page", PAGES)
@pytest.mark.parametrize("lang,scen,org", [("de", "baseline", "all"), ("en", "labour_shortage", 50),
                                           ("de", "demand_surge", 63), ("de", "early_retirement", 34)])
def test_page_renders(page, lang, scen, org):
    at = AppTest.from_function(_page_script, args=(str(ROOT / "app"), page, lang, scen, org), default_timeout=60).run()
    assert not at.exception, [e.message for e in at.exception]


def test_entry_point_renders():
    at = AppTest.from_file(str(ROOT / "app" / "app.py"), default_timeout=60).run()
    assert not at.exception, [e.message for e in at.exception]
    assert at.sidebar.radio[0].value == "baseline"


def test_texts_have_the_same_keys():
    import sys
    sys.path.insert(0, str(ROOT / "app"))
    from texts import TEXT
    assert set(TEXT["de"]) == set(TEXT["en"])
    assert len(TEXT["de"]["tasks"]) == usability.N_TASKS and len(TEXT["de"]["sus"]) == usability.N_SUS


def test_sus_score_extremes_and_known_value():
    assert usability.sus_score([5, 1] * 5) == 100
    assert usability.sus_score([1, 5] * 5) == 0
    assert usability.sus_score([3] * 10) == 50
    assert usability.sus_score([4, 2, 4, 2, 4, 2, 4, 2, 4, 2]) == 75
    with pytest.raises(ValueError):
        usability.sus_score([6] * 10)
    assert usability.grade(85) == "A+" and usability.grade(50) == "F"


def test_usability_report(tmp_path):
    path = tmp_path / "responses.csv"
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=usability.COLUMNS)
        w.writeheader()
        for pid, items in (("P01", [4, 2] * 5), ("P02", [5, 1] * 5)):
            row = {"participant": pid, **{f"sus{i + 1}": v for i, v in enumerate(items)}}
            row.update({f"t{i}_solved": "yes" for i in range(1, 7)})
            row.update({f"t{i}_seq": 6 for i in range(1, 7)})
            w.writerow(row)
    out = usability.report(path, tmp_path / "out")
    text = out.read_text()
    assert "87.5" in text and "Lösungsschlüssel" in text
    assert (tmp_path / "out" / "sus_scores.png").exists()
