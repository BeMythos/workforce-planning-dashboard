"""Loading the synthetic HR database and building model-ready tables.

All feature construction uses only information that was known at the forecast origin
(no look-ahead): the employee's state is reconstructed from ``employment_events`` as of the
origin date, and the label is the exit (if any) in the twelve months after it.
"""

from __future__ import annotations

import sqlite3
from functools import lru_cache

import numpy as np
import pandas as pd

from . import config

TRACK_RANK = {"eD": 0, "mD": 1, "gD": 2, "hD": 3}
ORG_UNITS = (10, 32, 33, 34, 50, 63)

NUMERIC_FEATURES = [
    "age", "tenure", "age_at_hire", "months_to_regular_age", "months_to_long_insured_age",
    "career_track", "fte", "n_promotions",
]
BINARY_FEATURES = [
    "civil_servant", "female", "fixed_term", "part_time", "is_leadership", "is_key_position",
    "surge_post",
]
CATEGORICAL_FEATURES = ["org_unit"]
SENSITIVE_FEATURES = ["female"]


# --------------------------------------------------------------------------------------
# Raw tables
# --------------------------------------------------------------------------------------

def connect(db_path=None) -> sqlite3.Connection:
    return sqlite3.connect(db_path or config.DB_PATH)


@lru_cache(maxsize=None)
def load_table(name: str) -> pd.DataFrame:
    with connect() as con:
        df = pd.read_sql(f"SELECT * FROM {name}", con)
    for col in df.columns:
        if col.endswith("_date") or col in ("month", "valid_from", "valid_to"):
            df[col] = pd.to_datetime(df[col])
    return df


@lru_cache(maxsize=None)
def planning_parameters() -> dict[str, str]:
    df = load_table("planning_parameters")
    return dict(zip(df["parameter"], df["value"]))


def snapshot_date() -> pd.Timestamp:
    return pd.Timestamp(planning_parameters()["snapshot_date"])


# --------------------------------------------------------------------------------------
# Employee state at a date
# --------------------------------------------------------------------------------------

def _retirement_ages() -> pd.DataFrame:
    r = load_table("retirement_rules").copy()
    r["regular_age_m"] = r["regular_age_years"] * 12 + r["regular_age_months"]
    r["long_insured_age_m"] = r["long_insured_age_years"] * 12 + r["long_insured_age_months"]
    return r[["birth_year", "regular_age_m", "long_insured_age_m"]]


def state_at(date) -> pd.DataFrame:
    """Employees active on ``date`` with their HR state (position, FTE, contract) on that day."""
    date = pd.Timestamp(date)
    emp = load_table("employees")
    active = emp[(emp["hire_date"] <= date) & (emp["exit_date"].isna() | (emp["exit_date"] >= date))]

    ev = load_table("employment_events")
    ev = ev[(ev["event_date"] <= date) & (ev["event_type"] != "EXIT")
            & ev["employee_id"].isin(active["employee_id"])]
    last = ev.sort_values(["employee_id", "event_date", "event_id"]).groupby("employee_id").tail(1)
    promos = (ev[ev["event_type"] == "PROMOTION"].groupby("employee_id").size()
              .rename("n_promotions"))

    st = active[["employee_id", "personnel_number", "gender", "birth_date", "hire_date",
                 "employment_status", "career_track", "exit_date", "exit_reason"]].merge(
        last[["employee_id", "org_unit_id", "position_id", "pay_grade", "fte", "contract_type"]],
        on="employee_id", how="inner")
    st = st.merge(promos, on="employee_id", how="left").fillna({"n_promotions": 0})
    pos = load_table("positions")[["position_id", "position_code", "title", "is_leadership",
                                   "is_key_position", "is_fixed_term_funding", "kw_flag",
                                   "training_months"]]
    st = st.merge(pos, on="position_id", how="left")
    st["origin"] = date
    return st


def add_features(st: pd.DataFrame, date=None) -> pd.DataFrame:
    """Model features for a state table. ``date`` defaults to the ``origin`` column."""
    st = st.copy()
    d = pd.to_datetime(st["origin"]) if date is None else pd.Timestamp(date)
    age_days = (d - st["birth_date"]).dt.days
    st["age"] = age_days / 365.25
    st["tenure"] = (d - st["hire_date"]).dt.days / 365.25
    st["age_at_hire"] = (st["hire_date"] - st["birth_date"]).dt.days / 365.25
    rules = _retirement_ages()
    # rules cover birth years 1940-1995; younger cohorts keep the last (current) rule
    st["birth_year"] = st["birth_date"].dt.year.clip(rules["birth_year"].min(),
                                                     rules["birth_year"].max())
    st = st.drop(columns=[c for c in ("regular_age_m", "long_insured_age_m") if c in st]).merge(
        rules, on="birth_year", how="left")
    age_m = st["age"] * 12
    st["months_to_regular_age"] = st["regular_age_m"] - age_m
    st["months_to_long_insured_age"] = st["long_insured_age_m"] - age_m
    st["career_track"] = st["career_track"].map(TRACK_RANK)
    st["civil_servant"] = (st["employment_status"] == "civil_servant").astype(int)
    st["female"] = (st["gender"] == "f").astype(int)
    st["fixed_term"] = (st["contract_type"] == "fixed_term").astype(int)
    st["part_time"] = (st["fte"] < 1.0).astype(int)
    st["surge_post"] = st["is_fixed_term_funding"].astype(int)
    st["org_unit"] = st["org_unit_id"].astype(int)
    return st


def label_exits(st: pd.DataFrame, months: int = 12) -> pd.Series:
    """Exit class in the ``months`` after the origin: 0 stay, 1 retirement, 2 other exit."""
    end = pd.to_datetime(st["origin"]) + pd.DateOffset(months=months)
    left = st["exit_date"].notna() & (st["exit_date"] < end)
    retire = left & st["exit_reason"].isin(config.RETIREMENT_REASONS)
    y = np.where(retire, config.CLASS_RETIRE, np.where(left, config.CLASS_OTHER, config.CLASS_STAY))
    return pd.Series(y, index=st.index, name="y")


@lru_cache(maxsize=None)
def person_year_panel(first=config.PANEL_FIRST_YEAR, last=config.PANEL_LAST_YEAR) -> pd.DataFrame:
    """One row per employee active on 1 January of each year, labelled with that year's exit."""
    frames = []
    for year in range(first, last + 1):
        st = add_features(state_at(f"{year}-01-01"))
        st["year"] = year
        st["y"] = label_exits(st)
        frames.append(st)
    return pd.concat(frames, ignore_index=True)


def feature_columns(include_sensitive: bool = True) -> list[str]:
    cols = NUMERIC_FEATURES + BINARY_FEATURES + CATEGORICAL_FEATURES
    if not include_sensitive:
        cols = [c for c in cols if c not in SENSITIVE_FEATURES]
    return cols


# --------------------------------------------------------------------------------------
# Workload and capacity
# --------------------------------------------------------------------------------------

def case_series() -> pd.DataFrame:
    """Monthly cases received per case type (long format) with office and standard minutes."""
    cv = load_table("case_volumes_monthly")
    ct = load_table("case_types")[["case_type_id", "code", "org_unit_id", "name",
                                   "standard_minutes_per_case"]]
    return cv.merge(ct, on="case_type_id").sort_values(["case_type_id", "month"])


def effective_fte_monthly() -> pd.DataFrame:
    """Effective FTE per office and month (staff in onboarding count with reduced productivity)."""
    params = planning_parameters()
    onboarding_productivity = float(params["onboarding_productivity"])
    asg = load_table("assignments")
    pos = load_table("positions")[["position_id", "org_unit_id"]]
    asg = asg.merge(pos, on="position_id")
    ev = load_table("employment_events")
    fte_ev = ev[ev["event_type"] != "EXIT"][["employee_id", "event_date", "fte"]].sort_values(
        "event_date")

    months = pd.date_range("2012-01-01", snapshot_date(), freq="MS")
    rows = []
    for m in months:
        a = asg[(asg["start_date"] <= m) & (asg["end_date"].isna() | (asg["end_date"] >= m))]
        f = fte_ev[fte_ev["event_date"] <= m].groupby("employee_id")["fte"].last()
        fte = a["employee_id"].map(f).fillna(a["fte_at_start"])
        factor = np.where(a["onboarding_end_date"] > m, onboarding_productivity, 1.0)
        eff = (fte * factor).groupby(a["org_unit_id"]).sum()
        head = fte.groupby(a["org_unit_id"]).sum()
        for org in ORG_UNITS:
            rows.append((m, org, float(head.get(org, 0.0)), float(eff.get(org, 0.0))))
    return pd.DataFrame(rows, columns=["month", "org_unit_id", "fte", "effective_fte"])


# --------------------------------------------------------------------------------------
# Skills
# --------------------------------------------------------------------------------------

def skill_holders_at(date, min_level: int = 2) -> pd.DataFrame:
    """Active employees holding each skill at ``date`` with at least ``min_level``.

    Proficiency levels are stored once per person (at exit or snapshot), so historical
    levels are approximated by the stored level; ``acquired_date`` controls when a skill
    counts as held.
    """
    date = pd.Timestamp(date)
    st = state_at(date)[["employee_id", "org_unit_id", "birth_date"]]
    es = load_table("employee_skills")
    es = es[(es["acquired_date"] <= date) & (es["proficiency_level"] >= min_level)]
    return es.merge(st, on="employee_id")


def skill_demand_at(date) -> pd.DataFrame:
    """Number of posts valid at ``date`` that require each skill."""
    date = pd.Timestamp(date)
    pos = load_table("positions")
    valid = pos[(pos["valid_from"] <= date) & (pos["valid_to"].isna() | (pos["valid_to"] >= date))]
    req = load_table("position_skill_requirements")
    req = req[req["position_id"].isin(valid["position_id"])]
    return (req.groupby("skill_id").agg(required_posts=("position_id", "nunique"),
                                         required_level=("required_level", "max"))
            .reset_index())
