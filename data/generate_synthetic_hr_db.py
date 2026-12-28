#!/usr/bin/env python3
"""Generate the synthetic HR and workload database of "Stadtverwaltung Musterstadt".

Musterstadt is a fictional "kreisfreie Stadt" in North Rhine-Westphalia (about 250,000
inhabitants). The database mimics a pseudonymised export from an HR system (SAP HCM / LOGA)
and a case-management reporting system for six selected offices of the administration.

The data is produced by a monthly agent-based simulation from 2012-01 (migration of the HR
system, start of the event history) to the snapshot month 2026-11:

* positions (Stellen) are created and abolished (kw-Vermerk) over time,
* employees are hired, promoted, change their working time, move internally and leave
  (retirement following the German statutory rules, early retirement, disability,
  resignation, transfer to another public employer, end of fixed-term contract, death),
* every vacancy goes through a recruitment process with a realistic time-to-fill,
* new hires need an onboarding period before they are fully productive,
* monthly case numbers per office are driven by seasonality, trends and real-world shocks
  (refugee migration 2015/16, COVID-19, Ukraine 2022, Wohngeld-Plus 2023, nationality law
  reform 2024), and the backlog depends on the simulated staffing.

Only the Python standard library is used. The fixed seed makes the output reproducible.

Usage:
    python data/generate_synthetic_hr_db.py [--out data/musterstadt_hr.db] [--seed 20261210]
"""
from __future__ import annotations

import argparse
import calendar
import math
import random
import sqlite3
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

DEFAULT_SEED = 20261210
DEFAULT_OUT = Path(__file__).resolve().parent / "musterstadt_hr.db"

START_YEAR, START_MONTH = 2012, 1
SNAP_YEAR, SNAP_MONTH = 2026, 11

PRODUCTIVE_MINUTES_PER_FTE_MONTH = 7950  # about 1,590 productive hours per year (KGSt-style)
TARGET_UTILISATION_BASELINE = 0.92  # demand / capacity in the calibration years 2012-2014
ONBOARDING_PRODUCTIVITY = 0.5  # share of full productivity during the onboarding period


# --------------------------------------------------------------------------------------
# Date helpers (months are handled as integer indices: year * 12 + month - 1)
# --------------------------------------------------------------------------------------

def mi(year: int, month: int) -> int:
    return year * 12 + month - 1


START_MI = mi(START_YEAR, START_MONTH)
SNAP_MI = mi(SNAP_YEAR, SNAP_MONTH)


def m_start(i: int) -> date:
    return date(i // 12, i % 12 + 1, 1)


def m_end(i: int) -> date:
    y, m = i // 12, i % 12 + 1
    return date(y, m, calendar.monthrange(y, m)[1])


def d2mi(d: date) -> int:
    return d.year * 12 + d.month - 1


def add_months(d: date, n: int) -> date:
    i = d2mi(d) + n
    y, m = i // 12, i % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def age_years(birth: date, d: date) -> float:
    return (d - birth).days / 365.25


def monthly(p_annual: float) -> float:
    return 1.0 - (1.0 - min(p_annual, 0.99)) ** (1 / 12)


# --------------------------------------------------------------------------------------
# German retirement rules (SGB VI; identical age limits for civil servants in NRW, LBG NRW)
# --------------------------------------------------------------------------------------

def regular_retirement_age_months(birth_year: int) -> int:
    """Regelaltersgrenze: 65 for cohorts up to 1946, then a stepwise rise to 67 (1964+)."""
    if birth_year <= 1946:
        return 65 * 12
    if birth_year <= 1958:
        return 65 * 12 + (birth_year - 1946)
    if birth_year <= 1963:
        return 66 * 12 + 2 * (birth_year - 1958)
    return 67 * 12


def long_insured_age_months(birth_year: int) -> int:
    """Rente für besonders langjährig Versicherte (45 years, no deductions), §236b SGB VI."""
    if birth_year <= 1952:
        return 63 * 12
    if birth_year <= 1963:
        return 63 * 12 + 2 * (birth_year - 1952)
    return 65 * 12


EARLY_WITH_DEDUCTIONS_MONTHS = 63 * 12  # langjährig Versicherte / Antragsruhestand
DEDUCTION_PER_MONTH_PCT = 0.3  # pension deduction per month of early retirement


def exit_month_for_age(birth: date, age_months: int) -> int:
    """Employment ends at the end of the month in which the age limit is reached."""
    return d2mi(add_months(birth, age_months))


# --------------------------------------------------------------------------------------
# Pay grades
# --------------------------------------------------------------------------------------

CS_LADDER = {  # Besoldungsgruppen per career track (Laufbahngruppe)
    "mD": ["A6", "A7", "A8", "A9"],
    "gD": ["A9", "A10", "A11", "A12", "A13"],
    "hD": ["A13", "A14", "A15", "A16"],
}
E_RANK = {"E9a": 9.0, "E9b": 9.33, "E9c": 9.67}


def grade_rank(g: str) -> float:
    if g.startswith("A"):
        return float(g[1:])
    return E_RANK[g] if g in E_RANK else float(g[1:])


# --------------------------------------------------------------------------------------
# Organisation and position templates
# --------------------------------------------------------------------------------------

ORG_UNITS = [
    # id, code, name_de, name_en, department, time_to_fill_target_months
    (10, "ZD", "Amt für Zentrale Dienste (Personal, IT, Organisation)",
     "Central Services Office (HR, IT, Organisation)", "Dezernat I", 6),
    (32, "OA", "Ordnungsamt", "Public Order Office", "Dezernat II", 6),
    (33, "BA", "Bürgeramt", "Citizens' Services Office", "Dezernat II", 6),
    (34, "ABH", "Ausländerbehörde", "Immigration Office", "Dezernat II", 6),
    (50, "SOZ", "Amt für Soziales", "Social Services Office", "Dezernat III", 6),
    (63, "BOA", "Bauordnungsamt", "Building Control Office", "Dezernat IV", 6),
]


@dataclass
class Template:
    key: str
    org: int
    sub: int
    title: str
    title_de: str
    track: str  # eD / mD / gD / hD (einfacher / mittlerer / gehobener / höherer Dienst)
    cs_share: float  # share of posts designated for civil servants (Beamtenstellen)
    grade_cs: str | None
    grade_pe: str
    n2012: int
    lead: bool = False
    key_pos: bool = False
    female: float = 0.6
    training: int | None = None
    ttf: float = 5.0  # median time-to-fill in months (external recruitment)
    quit: float = 1.0  # resignation risk multiplier
    skills: tuple = ()
    kw: int = 0  # posts with kw-Vermerk at start (abolished when vacated)
    changes: tuple = ()  # (year, month, n, kw, fixed_term)

    def training_months(self) -> int:
        if self.training is not None:
            return self.training
        if self.lead:
            return 6
        return {"eD": 3, "mD": 6, "gD": 12, "hD": 12}[self.track]


TEMPLATES = [
    # ---- 10 Central Services -----------------------------------------------------------
    Template("zd_head", 10, 0, "Head of Office", "Amtsleitung", "hD", 1.0, "A15", "E15", 1,
             lead=True, key_pos=True, female=0.45, ttf=7, skills=(("LEADERSHIP", 3),)),
    Template("zd_hr_head", 10, 1, "Head of HR Division", "Abteilungsleitung Personal", "hD", 1.0,
             "A14", "E14", 1, lead=True, key_pos=True, female=0.6, ttf=7,
             skills=(("LEADERSHIP", 3), ("PAYROLL_TVOD", 3))),
    Template("zd_hr_off", 10, 1, "HR Officer (Personnel Administration & Payroll)",
             "Sachbearbeitung Personal und Entgelt", "gD", 0.4, "A10", "E9c", 16, female=0.75,
             skills=(("PAYROLL_TVOD", 2),), changes=((2019, 7, 2, False, False),)),
    Template("zd_hr_asst", 10, 1, "HR Assistant", "Personalassistenz", "mD", 0.2, "A8", "E8", 7,
             female=0.8, skills=(("PAYROLL_TVOD", 2),)),
    Template("zd_it_head", 10, 2, "Head of IT Division", "Abteilungsleitung IT", "hD", 0.0, None,
             "E14", 1, lead=True, key_pos=True, female=0.2, ttf=8, quit=1.4,
             skills=(("LEADERSHIP", 3), ("IT_NETWORK", 3))),
    Template("zd_it_admin", 10, 2, "IT Systems Administrator", "IT-Systemadministration", "gD", 0.0,
             None, "E11", 11, female=0.2, ttf=7, quit=1.7, skills=(("IT_NETWORK", 2),),
             changes=((2019, 1, 3, False, False), (2021, 1, 2, False, False))),
    Template("zd_it_supp", 10, 2, "IT Support Technician", "IT-Anwenderbetreuung", "mD", 0.0, None,
             "E8", 9, female=0.25, ttf=6, quit=1.5, skills=(("IT_NETWORK", 2),),
             changes=((2020, 6, 2, False, False),)),
    Template("zd_org", 10, 3, "Organisation & Digitalisation Officer",
             "Sachbearbeitung Organisation und Digitalisierung", "gD", 0.5, "A11", "E10", 3,
             female=0.5, ttf=6, quit=1.2, skills=(("PROJECT_MGMT", 2), ("E_FILE", 3)),
             changes=((2019, 1, 2, False, False), (2022, 1, 2, False, False))),
    Template("zd_clerk", 10, 3, "Mail & Messenger Service", "Post- und Botendienst", "eD", 0.0,
             None, "E3", 5, female=0.5, ttf=3, kw=3),
    # ---- 32 Public Order Office ----------------------------------------------------------
    Template("oa_head", 32, 0, "Head of Office", "Amtsleitung", "hD", 1.0, "A15", "E15", 1,
             lead=True, key_pos=True, female=0.35, ttf=7,
             skills=(("LEADERSHIP", 3), ("POLICE_ORDER_LAW", 3))),
    Template("oa_lead", 32, 1, "Division Head (Trade, Public Order, Enforcement)",
             "Abteilungsleitung", "gD", 0.7, "A12", "E11", 3, lead=True, key_pos=True,
             female=0.4, skills=(("LEADERSHIP", 3), ("POLICE_ORDER_LAW", 3))),
    Template("oa_case", 32, 1, "Public Order Case Officer", "Sachbearbeitung Ordnungsrecht", "gD",
             0.5, "A10", "E9c", 16, female=0.55,
             skills=(("POLICE_ORDER_LAW", 2), ("TRADE_LAW", 2))),
    Template("oa_fines", 32, 2, "Fines Administration Officer", "Sachbearbeitung Bußgeldstelle",
             "mD", 0.3, "A8", "E8", 26, female=0.65, training=9,
             skills=(("ADMIN_OFFENCES", 2),)),
    Template("oa_kod", 32, 3, "Municipal Enforcement Officer (Field Service)",
             "Kommunaler Ordnungsdienst", "mD", 0.0, None, "E7", 34, female=0.35, training=9,
             quit=1.2, skills=(("POLICE_ORDER_LAW", 2), ("DEESCALATION", 2)),
             changes=((2017, 4, 6, False, False), (2020, 5, 4, True, True))),
    Template("oa_park", 32, 3, "Parking Enforcement Officer", "Verkehrsüberwachung ruhender Verkehr",
             "mD", 0.0, None, "E5", 16, female=0.45, training=3, ttf=3, quit=1.3, kw=2,
             skills=(("ADMIN_OFFENCES", 2),)),
    # ---- 33 Citizens' Services -----------------------------------------------------------
    Template("ba_head", 33, 0, "Head of Office", "Amtsleitung", "hD", 1.0, "A14", "E14", 1,
             lead=True, key_pos=True, female=0.6, ttf=6,
             skills=(("LEADERSHIP", 3), ("REG_LAW", 3))),
    Template("ba_lead", 33, 1, "Team Lead Citizens' Services", "Teamleitung Bürgerservice", "gD",
             0.5, "A11", "E10", 4, lead=True, female=0.7,
             skills=(("LEADERSHIP", 2), ("REG_LAW", 3))),
    Template("ba_off", 33, 1, "Citizens' Services Officer", "Sachbearbeitung Bürgerservice", "mD",
             0.25, "A8", "E8", 52, female=0.78, skills=(("REG_LAW", 2),),
             changes=((2020, 9, 3, False, False),)),
    Template("ba_reg", 33, 2, "Registration & Civil Status Specialist",
             "Sachbearbeitung Melde- und Personenstandswesen", "gD", 0.4, "A10", "E9b", 6,
             female=0.7, skills=(("REG_LAW", 3), ("CIVIL_STATUS", 2))),
    Template("ba_info", 33, 1, "Front Desk & Appointment Service", "Infotheke und Terminservice",
             "mD", 0.0, None, "E5", 6, female=0.8, training=3, ttf=3, kw=2),
    # ---- 34 Immigration Office -----------------------------------------------------------
    Template("abh_head", 34, 0, "Head of Office", "Amtsleitung", "hD", 1.0, "A14", "E14", 1,
             lead=True, key_pos=True, female=0.5, ttf=8,
             skills=(("LEADERSHIP", 3), ("RESIDENCE_LAW", 3))),
    Template("abh_lead", 34, 1, "Team Lead Immigration", "Teamleitung Aufenthaltsrecht", "gD", 0.5,
             "A12", "E11", 2, lead=True, female=0.6,
             skills=(("LEADERSHIP", 2), ("RESIDENCE_LAW", 3)),
             changes=((2016, 1, 1, False, False),)),
    Template("abh_case", 34, 1, "Immigration Case Officer", "Sachbearbeitung Aufenthaltsrecht",
             "gD", 0.4, "A10", "E9c", 22, female=0.68, quit=1.6, ttf=6,
             skills=(("RESIDENCE_LAW", 2),),
             changes=((2015, 11, 8, True, True), (2022, 7, 8, False, False),
                      (2023, 4, 6, False, False), (2024, 9, 3, False, False))),
    Template("abh_nat", 34, 2, "Naturalisation Officer", "Sachbearbeitung Einbürgerung", "gD", 0.5,
             "A10", "E9c", 3, female=0.7, quit=1.3, skills=(("NATIONALITY_LAW", 2),),
             changes=((2024, 8, 4, False, False), (2025, 3, 3, False, False))),
    Template("abh_asst", 34, 1, "Clerical Assistant", "Assistenz / Schreibdienst", "mD", 0.1, "A7",
             "E6", 6, female=0.8, quit=1.3, changes=((2016, 3, 3, False, False),)),
    # ---- 50 Social Services --------------------------------------------------------------
    Template("soz_head", 50, 0, "Head of Office", "Amtsleitung", "hD", 1.0, "A15", "E15", 1,
             lead=True, key_pos=True, female=0.6, ttf=7,
             skills=(("LEADERSHIP", 3), ("SOCIAL_LAW_SGB12", 3))),
    Template("soz_lead", 50, 1, "Division Head Social Benefits", "Abteilungsleitung", "gD", 0.6,
             "A12", "E11", 4, lead=True, female=0.7,
             skills=(("LEADERSHIP", 2), ("SOCIAL_LAW_SGB12", 3))),
    Template("soz_sgb12", 50, 1, "Social Assistance Officer (SGB XII)",
             "Sachbearbeitung Hilfe zum Lebensunterhalt / Grundsicherung", "gD", 0.35, "A10",
             "E9c", 46, female=0.8, skills=(("SOCIAL_LAW_SGB12", 2),),
             changes=((2018, 1, 4, False, False),)),
    Template("soz_asyl", 50, 2, "Asylum Seeker Benefits Officer (AsylbLG)",
             "Sachbearbeitung Asylbewerberleistungen", "gD", 0.2, "A9", "E9b", 5, female=0.7,
             quit=1.2, skills=(("ASYLUM_BENEFITS_LAW", 2),),
             changes=((2015, 10, 6, True, True), (2022, 4, 3, True, True))),
    Template("soz_wg", 50, 3, "Housing Benefit Officer (Wohngeld)", "Sachbearbeitung Wohngeld", "gD",
             0.2, "A9", "E9b", 10, female=0.75, skills=(("HOUSING_BENEFIT_LAW", 2),),
             changes=((2023, 1, 7, False, False), (2023, 7, 3, False, False))),
    Template("soz_asst", 50, 1, "Administrative Assistant", "Verwaltungsassistenz", "mD", 0.2, "A7",
             "E6", 16, female=0.85),
    # ---- 63 Building Control -------------------------------------------------------------
    Template("boa_head", 63, 0, "Head of Office", "Amtsleitung", "hD", 1.0, "A15", "E15", 1,
             lead=True, key_pos=True, female=0.35, ttf=9,
             skills=(("LEADERSHIP", 3), ("BUILDING_LAW", 3))),
    Template("boa_lead", 63, 1, "Division Head Building Control", "Abteilungsleitung", "hD", 0.5,
             "A14", "E14", 2, lead=True, key_pos=True, female=0.35, ttf=9,
             skills=(("LEADERSHIP", 2), ("BUILDING_LAW", 3))),
    Template("boa_eng", 63, 1, "Building Control Engineer", "Ingenieur/in Bauaufsicht", "gD", 0.3,
             "A11", "E11", 20, female=0.4, ttf=8, quit=1.4, skills=(("BUILDING_LAW", 2),),
             changes=((2019, 4, 2, False, False),)),
    Template("boa_senior", 63, 2, "Senior Structural & Fire Safety Engineer",
             "Prüfingenieur/in Standsicherheit und Brandschutz", "hD", 0.3, "A13", "E13", 3,
             key_pos=True, female=0.3, ttf=10, quit=1.2,
             skills=(("BUILDING_LAW", 3), ("STRUCTURAL_REVIEW", 3))),
    Template("boa_law", 63, 2, "Building Law Officer", "Sachbearbeitung Bauordnungsrecht", "gD", 0.5,
             "A10", "E10", 10, female=0.6, skills=(("BUILDING_LAW", 2),)),
    Template("boa_tech", 63, 1, "Technical Draughtsperson", "Bauzeichner/in", "mD", 0.0, None, "E7", 6,
             female=0.5, kw=1),
    Template("boa_asst", 63, 1, "Administrative Assistant", "Verwaltungsassistenz", "mD", 0.2, "A7",
             "E6", 7, female=0.85),
]
TEMPLATE_BY_KEY = {t.key: t for t in TEMPLATES}

SKILLS = [
    # code, name, category, is_critical
    ("REG_LAW", "Registration and identity document law (PAuswG, PassG, BMG)", "domain", 0),
    ("CIVIL_STATUS", "Civil status law (PStG)", "domain", 1),
    ("RESIDENCE_LAW", "Residence law (AufenthG)", "domain", 0),
    ("NATIONALITY_LAW", "Nationality law and naturalisation (StAG)", "domain", 1),
    ("ADMIN_OFFENCES", "Administrative offences procedure (OWiG)", "domain", 0),
    ("TRADE_LAW", "Trade law (GewO)", "domain", 0),
    ("POLICE_ORDER_LAW", "Public order law (OBG NRW)", "domain", 0),
    ("SOCIAL_LAW_SGB12", "Social assistance law (SGB XII)", "domain", 0),
    ("ASYLUM_BENEFITS_LAW", "Asylum seekers' benefits law (AsylbLG)", "domain", 0),
    ("HOUSING_BENEFIT_LAW", "Housing benefit law (WoGG)", "domain", 0),
    ("BUILDING_LAW", "Building law (BauO NRW, BauGB)", "domain", 0),
    ("STRUCTURAL_REVIEW", "Structural and fire safety review", "technical", 1),
    ("PAYROLL_TVOD", "Payroll, TVöD and civil service pay law", "domain", 0),
    ("SAP_HCM", "SAP HCM system administration and payroll configuration", "it", 1),
    ("IT_NETWORK", "Network and server administration", "it", 0),
    ("IT_SECURITY", "Information security management (BSI IT-Grundschutz)", "it", 1),
    ("SPECIALIST_SOFTWARE", "Administration of specialist software (VOIS, ADVIS)", "it", 1),
    ("PUBLIC_PROCUREMENT", "Public procurement law (GWB, UVgO)", "domain", 1),
    ("E_FILE", "Electronic records management (E-Akte)", "digital", 0),
    ("PROJECT_MGMT", "Project and change management", "methodical", 0),
    ("LEADERSHIP", "Leadership and personnel management", "methodical", 0),
    ("DEESCALATION", "Conflict management and de-escalation", "methodical", 0),
    ("LANG_ENGLISH", "English (business level)", "language", 0),
    ("LANG_TURKISH", "Turkish", "language", 0),
    ("LANG_ARABIC", "Arabic", "language", 0),
    ("LANG_UKRAINIAN_RUSSIAN", "Ukrainian / Russian", "language", 0),
]
SKILL_ID = {code: i + 1 for i, (code, *_rest) in enumerate(SKILLS)}

# Critical extra skills held by only a few people: (skill, eligible templates, holders)
CRITICAL_HOLDERS = [
    ("SPECIALIST_SOFTWARE", ("abh_case", "abh_lead"), 2),
    ("SPECIALIST_SOFTWARE", ("ba_off", "ba_reg"), 2),
    ("SAP_HCM", ("zd_hr_off", "zd_hr_head"), 2),
    ("IT_SECURITY", ("zd_it_admin", "zd_it_head"), 2),
    ("PUBLIC_PROCUREMENT", ("zd_org", "zd_it_head", "boa_law"), 3),
    ("CIVIL_STATUS", ("ba_lead",), 1),
]

# --------------------------------------------------------------------------------------
# Case types and demand model
# --------------------------------------------------------------------------------------


def ramp(i: int, start: tuple, end: tuple, level: float) -> float:
    a, b = mi(*start), mi(*end)
    if i < a:
        return 0.0
    if i >= b:
        return level
    return level * (i - a) / (b - a)


def pulse(i: int, start: tuple, peak: tuple, end: tuple, level: float, after: float = 0.0) -> float:
    """Rise to `level` at `peak`, then fall to `after` at `end` and stay there."""
    a, p, e = mi(*start), mi(*peak), mi(*end)
    if i < a:
        return 0.0
    if i < p:
        return level * (i - a) / max(p - a, 1)
    if i < e:
        return level + (after - level) * (i - p) / max(e - p, 1)
    return after


def covid(i: int, depth: float = 1.0) -> float:
    shock = {mi(2020, 3): 0.25, mi(2020, 4): 0.6, mi(2020, 5): 0.4, mi(2020, 6): 0.15,
             mi(2020, 11): 0.1, mi(2020, 12): 0.15, mi(2021, 1): 0.15, mi(2021, 2): 0.1}
    return 1.0 - depth * shock.get(i, 0.0)


def trend(i: int, rate: float) -> float:
    return (1.0 + rate) ** ((i - START_MI) / 12)


def season(i: int, factors: list) -> float:
    return factors[i % 12]


def _build_permit_cycle(i: int) -> float:
    boom = trend(min(i, mi(2021, 12)), 0.03)
    slump = 1.0 - ramp(i, (2022, 7), (2024, 6), 0.25) + ramp(i, (2025, 1), (2026, 6), 0.10)
    return boom * slump


CASE_TYPES = [
    # (code, org, name, relative minutes, base processing days, initial backlog months, demand fn)
    ("ID_DOCUMENTS", 33, "Identity cards and passports", 20, 21, 0.3,
     lambda i: 3100 * trend(i, 0.005)
     * season(i, [0.85, 0.95, 1.1, 1.15, 1.15, 1.1, 1.0, 0.9, 0.9, 0.95, 0.95, 0.8])
     * (1 + pulse(i, (2017, 9), (2018, 3), (2018, 12), 0.12)
        + pulse(i, (2020, 7), (2021, 4), (2022, 6), 0.32))
     * covid(i)),
    ("RESIDENCE_REGISTRATION", 33, "Residence registration (moving in/out/within)", 12, 1, 0.05,
     lambda i: 3600 * trend(i, 0.004)
     * season(i, [1.05, 0.9, 0.95, 0.95, 0.95, 0.95, 1.0, 1.15, 1.25, 1.15, 0.95, 0.8])
     * (1 + pulse(i, (2015, 8), (2016, 1), (2016, 12), 0.15)
        + pulse(i, (2022, 3), (2022, 4), (2022, 10), 0.22))
     * covid(i, 0.8)),
    ("CERTIFICATES", 33, "Certificates and authentications", 8, 5, 0.1,
     lambda i: 1900 * season(i, [1.05, 1.0, 1.05, 1.0, 1.0, 1.0, 0.95, 0.95, 1.0, 1.0, 1.0, 0.95])
     * (1 - ramp(i, (2019, 1), (2026, 12), 0.30)) * covid(i)),
    ("RESIDENCE_PERMITS", 34, "Residence permits and extensions", 75, 28, 0.6,
     lambda i: 520 * trend(i, 0.03)
     * season(i, [1.05, 1.0, 1.0, 1.0, 1.0, 0.95, 0.95, 1.0, 1.05, 1.05, 1.0, 0.9])
     * (1 + pulse(i, (2015, 8), (2016, 4), (2019, 1), 1.3, 0.45)
        + pulse(i, (2022, 3), (2022, 5), (2023, 6), 0.75, 0.3)
        + ramp(i, (2024, 3), (2025, 6), 0.12))
     * covid(i, 0.6)),
    ("NATURALISATIONS", 34, "Naturalisation applications", 420, 120, 5.0,
     lambda i: 45 * trend(i, 0.04)
     * season(i, [1.1, 1.05, 1.0, 1.0, 1.0, 0.95, 0.95, 0.9, 1.0, 1.05, 1.0, 0.95])
     * (1 + ramp(i, (2023, 1), (2024, 5), 0.25) + pulse(i, (2024, 6), (2024, 9), (2025, 9), 1.5, 1.0))
     * covid(i, 0.5)),
    ("SKILLED_WORKER_ENTRY", 34, "Skilled worker immigration (pre-approvals)", 110, 21, 0.5,
     lambda i: 0.0 if i < mi(2020, 3) else (15 + ramp(i, (2020, 3), (2026, 12), 75)) * covid(i)),
    ("TRAFFIC_OFFENCES", 32, "Traffic and parking offences", 10, 14, 0.4,
     lambda i: 5200 * trend(i, 0.015)
     * season(i, [0.9, 0.92, 1.0, 1.02, 1.05, 1.05, 1.08, 1.05, 1.05, 1.02, 0.95, 0.86])
     * covid(i, 1.0)),
    ("TRADE_NOTIFICATIONS", 32, "Trade registrations and notifications", 25, 7, 0.2,
     lambda i: 280 * trend(i, -0.01)
     * season(i, [1.4, 1.05, 1.0, 0.95, 0.95, 0.9, 0.95, 0.9, 0.95, 1.0, 0.95, 1.0]) * covid(i)),
    ("PUBLIC_ORDER_COMPLAINTS", 32, "Public order complaints and inspections", 75, 10, 0.3,
     lambda i: 340 * trend(i, 0.02)
     * season(i, [0.75, 0.75, 0.9, 1.0, 1.15, 1.25, 1.3, 1.25, 1.05, 0.95, 0.85, 0.8])
     * (1 + pulse(i, (2020, 3), (2020, 5), (2021, 7), 0.7))),
    ("SOCIAL_ASSISTANCE", 50, "Social assistance and basic income support (SGB XII)", 260, 30, 1.0,
     lambda i: 430 * trend(i, 0.025)
     * season(i, [1.08, 1.0, 1.0, 0.98, 0.98, 0.97, 0.98, 0.98, 1.0, 1.0, 1.0, 1.03])
     * (1 + ramp(i, (2022, 6), (2022, 10), 0.12))),
    ("ASYLUM_BENEFITS", 50, "Asylum seekers' benefits (AsylbLG)", 200, 14, 0.5,
     lambda i: 90 * (1 + pulse(i, (2015, 8), (2016, 2), (2018, 6), 3.5, 0.5)
                     + (3.0 if mi(2022, 3) <= i <= mi(2022, 5) else 0.0))
     * season(i, [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.05, 1.05, 1.0, 0.95])),
    ("HOUSING_BENEFIT", 50, "Housing benefit applications (Wohngeld)", 150, 45, 1.0,
     lambda i: 320 * season(i, [1.15, 1.05, 1.0, 0.95, 0.95, 0.9, 0.9, 0.95, 1.0, 1.05, 1.05, 1.05])
     * (1.25 if i >= mi(2016, 1) else 1.0) * (1.15 if i >= mi(2020, 1) else 1.0)
     * (1 + pulse(i, (2022, 11), (2023, 2), (2023, 9), 1.6, 0.95) + ramp(i, (2025, 1), (2025, 3), 0.1))),
    ("BUILDING_PERMITS", 63, "Building permit applications", 900, 60, 2.0,
     lambda i: 125 * _build_permit_cycle(i)
     * season(i, [0.75, 0.85, 1.15, 1.2, 1.15, 1.05, 1.0, 0.95, 1.0, 1.0, 0.95, 0.95])),
    ("SITE_INSPECTIONS", 63, "Construction site inspections and acceptances", 200, 14, 0.5,
     lambda i: 170 * _build_permit_cycle(i - 9)
     * season(i, [0.7, 0.75, 0.95, 1.05, 1.1, 1.15, 1.15, 1.1, 1.1, 1.05, 0.95, 0.85])),
    ("PRE_APPLICATION_ADVICE", 63, "Pre-application consultations", 120, 10, 0.3,
     lambda i: 95 * _build_permit_cycle(i + 3)
     * season(i, [0.95, 1.05, 1.1, 1.05, 1.0, 1.0, 0.85, 0.85, 1.05, 1.05, 1.0, 0.85]) * covid(i, 0.5)),
    ("IT_SERVICE_TICKETS", 10, "IT service desk tickets", 40, 2, 0.1,
     lambda i: 950 * trend(i, 0.035)
     * season(i, [1.1, 1.0, 1.0, 1.0, 1.0, 0.95, 0.85, 0.85, 1.05, 1.05, 1.05, 1.0])
     * (1 + pulse(i, (2020, 3), (2020, 4), (2020, 10), 0.6) + ramp(i, (2021, 3), (2023, 6), 0.15))),
    ("HR_CASES", 10, "Personnel administration cases", 110, 10, 0.4,
     lambda i: 260 * trend(i, 0.015)
     * season(i, [1.3, 1.0, 0.95, 0.95, 0.95, 0.95, 1.05, 1.25, 1.0, 0.95, 0.9, 0.8])),
]


# --------------------------------------------------------------------------------------
# Simulation
# --------------------------------------------------------------------------------------

@dataclass
class Position:
    id: int
    tpl: Template
    code: str
    cs_designated: bool
    valid_from: date
    kw: bool = False
    fixed_term_surge: bool = False
    valid_to: date | None = None
    holder: int | None = None

    def grade_for(self, status: str) -> str:
        if status == "civil_servant" and self.tpl.grade_cs:
            return self.tpl.grade_cs
        return self.tpl.grade_pe


@dataclass
class Employee:
    id: int
    gender: str
    birth: date
    status: str  # civil_servant (Beamte) / public_employee (Tarifbeschäftigte)
    track: str
    hire: date
    contract: str  # permanent / fixed_term
    fixed_end_mi: int | None
    ret_mi: int
    ret_type: str
    fte: float
    grade: str
    position: int
    pos_start_mi: int
    onboarding_end_mi: int
    last_grade_mi: int
    personnel_no: str = ""
    exit_mi: int | None = None
    exit_reason: str | None = None


@dataclass
class Sim:
    rng: random.Random
    positions: dict = field(default_factory=dict)
    employees: dict = field(default_factory=dict)
    events: list = field(default_factory=list)
    assignments: list = field(default_factory=list)
    recruitments: list = field(default_factory=list)
    fills: dict = field(default_factory=dict)
    capacity: dict = field(default_factory=dict)  # (org, month) -> effective FTE
    open_assignment: dict = field(default_factory=dict)  # employee -> assignment index
    next_pos_seq: dict = field(default_factory=dict)

    # ---------------------------------------------------------------- positions
    def new_position(self, tpl: Template, valid_from: date, kw=False, surge=False) -> Position:
        pid = len(self.positions) + 1
        seq = self.next_pos_seq.get(tpl.org, 0) + 1
        self.next_pos_seq[tpl.org] = seq
        cs = (not surge) and self.rng.random() < tpl.cs_share
        pos = Position(pid, tpl, f"{tpl.org}.{tpl.sub}.{seq:03d}", cs, valid_from, kw, surge)
        self.positions[pid] = pos
        return pos

    # ---------------------------------------------------------------- employees
    def sample_fte(self, gender: str, age: float, lead: bool) -> float:
        p_part = (0.42 if gender == "f" else 0.08) * (0.5 if lead else 1.0)
        if gender == "f" and 30 <= age <= 45:
            p_part *= 1.25
        if self.rng.random() < p_part:
            return self.rng.choices([0.5, 0.6, 0.75, 0.8, 0.9], [35, 10, 30, 15, 10])[0]
        return 1.0

    def sample_hire_age(self, track: str, year: int) -> float:
        r = self.rng
        lateral = {"eD": 0.7, "mD": 0.4, "gD": 0.4, "hD": 1.0}[track] + (0.15 if year >= 2020 else 0.0)
        if track == "hD":
            return r.triangular(27, 52, 32)
        if r.random() < lateral:
            return r.triangular(24, 56, 31)
        return {"eD": r.uniform(18, 25), "mD": r.triangular(19, 26, 21),
                "gD": r.triangular(21, 28, 23.5)}[track]

    def plan_retirement(self, birth: date, status: str, hire_age: float) -> tuple[int, str]:
        r = self.rng
        by = birth.year
        reg = regular_retirement_age_months(by)
        if status == "civil_servant":
            x = r.random()
            if x < 0.22:
                return exit_month_for_age(birth, r.randint(63 * 12, reg - 1)), "RETIREMENT_EARLY"
            if x < 0.25:  # Hinausschieben des Ruhestands
                return exit_month_for_age(birth, reg + r.randint(3, 24)), "RETIREMENT_REGULAR"
            return exit_month_for_age(birth, reg), "RETIREMENT_REGULAR"
        p_long = 0.75 if hire_age <= 22 else 0.4 if hire_age <= 30 else 0.12
        if r.random() < p_long:
            long_age = long_insured_age_months(by)
            x = r.random()
            if x < 0.55:
                return exit_month_for_age(birth, long_age), "RETIREMENT_EARLY"
            if x < 0.65 and long_age > 63 * 12:
                return exit_month_for_age(birth, r.randint(63 * 12, long_age - 1)), "RETIREMENT_EARLY"
            return exit_month_for_age(birth, reg), "RETIREMENT_REGULAR"
        if r.random() < 0.28:
            return exit_month_for_age(birth, r.randint(63 * 12, reg - 1)), "RETIREMENT_EARLY"
        return exit_month_for_age(birth, reg), "RETIREMENT_REGULAR"

    def create_employee(self, pos: Position, hire_mi: int, initial: bool = False) -> Employee:
        r = self.rng
        tpl = pos.tpl
        gender = "f" if r.random() < tpl.female else "m"
        if r.random() < 0.002:
            gender = "d"
        hire = m_start(hire_mi)
        if initial:
            # age on 2012-01-01: baby-boomer heavy mixture
            while True:
                age = r.gauss(50, 6.5) if r.random() < 0.6 else r.uniform(20, 63)
                if tpl.lead:
                    age = max(age, r.uniform(36, 45))
                min_age = {"eD": 18, "mD": 19, "gD": 22, "hD": 29}[tpl.track]
                if min_age <= age <= 64.5:
                    break
            birth = date.fromordinal(m_start(START_MI).toordinal() - int(age * 365.25))
            hire_age = self.sample_hire_age(tpl.track, 2000)
            if hire_age > age - 0.2:
                hire_age = r.uniform(min_age - 1, max(min_age - 0.5, age - 0.2))
            hire = m_start(d2mi(add_months(birth, int(hire_age * 12))) + 1)
            if hire >= m_start(START_MI):
                hire = m_start(START_MI - r.randint(1, max(1, int((age - min_age) * 12))))
        else:
            hire_age = self.sample_hire_age(tpl.track, hire.year)
            if tpl.lead:
                hire_age = max(hire_age, r.uniform(34, 50))
            birth = date.fromordinal(hire.toordinal() - int(hire_age * 365.25) - r.randint(0, 200))
        hire_age = age_years(birth, hire)

        status = "civil_servant" if pos.cs_designated else "public_employee"
        if status == "civil_servant" and (hire_age > 42 and not initial):
            status = "public_employee"  # NRW age limit for appointment as civil servant
        if initial and pos.cs_designated and r.random() < 0.1:
            status = "public_employee"

        ret_mi, ret_type = self.plan_retirement(birth, status, hire_age)
        if initial and ret_mi <= START_MI + 1:
            ret_mi, ret_type = START_MI + r.randint(2, 30), "RETIREMENT_REGULAR"

        contract, fixed_end = "permanent", None
        if status == "public_employee":
            p_fixed = 1.0 if pos.fixed_term_surge else (0.12 if hire.year < 2019 else 0.08)
            if initial:
                p_fixed = 0.0 if d2mi(hire) < START_MI - 24 else 0.15
            if r.random() < p_fixed:
                contract = "fixed_term"
                fixed_end = d2mi(hire) + r.choice([12, 24, 24, 24]) - 1
                if fixed_end < START_MI:
                    fixed_end = START_MI + r.randint(0, 11)

        if status == "civil_servant":
            ladder = CS_LADDER[tpl.track]
            top = ladder.index(tpl.grade_cs) if tpl.grade_cs in ladder else len(ladder) - 1
            if initial:
                tenure = age_years(hire, m_start(START_MI))
                steps = min(top, int(tenure / r.uniform(4, 9)))
                grade = ladder[steps]
            elif hire_age > 30:
                grade = ladder[r.randint(0, top)]
            else:
                grade = ladder[0]
        else:
            grade = tpl.grade_pe

        age_now = age_years(birth, m_start(max(hire_mi, START_MI)))
        fte = self.sample_fte(gender, age_now, tpl.lead)
        eid = len(self.employees) + 1
        if initial:
            tenure_months = START_MI - d2mi(hire)
            pos_start = START_MI - (tenure_months if tenure_months < 60 else r.randint(1, tenure_months))
        else:
            pos_start = hire_mi
        emp = Employee(eid, gender, birth, status, tpl.track, hire, contract, fixed_end, ret_mi,
                       ret_type, fte, grade, pos.id, pos_start, pos_start + tpl.training_months(),
                       pos_start if not initial else START_MI - r.randint(0, 48))
        self.employees[eid] = emp
        pos.holder = eid
        self.start_assignment(emp, pos, pos_start, emp.onboarding_end_mi)
        if initial:
            self.event(emp, START_MI, "INITIAL_STATE", None, start=True)
        else:
            self.event(emp, hire_mi, "HIRE", None, start=True)
        return emp

    # ---------------------------------------------------------------- bookkeeping
    def event(self, emp: Employee, month: int, etype: str, reason: str | None, start=True):
        d = m_start(month) if start else m_end(month)
        pos = self.positions[emp.position]
        self.events.append((emp.id, d.isoformat(), etype, pos.tpl.org, pos.id, emp.grade, emp.fte,
                            emp.contract, reason))

    def start_assignment(self, emp: Employee, pos: Position, start_mi: int, onboarding_end_mi: int):
        self.assignments.append([emp.id, pos.id, m_start(start_mi).isoformat(), None,
                                 m_start(onboarding_end_mi).isoformat(), emp.fte])
        self.open_assignment[emp.id] = len(self.assignments) - 1

    def end_assignment(self, emp: Employee, end_mi: int):
        self.assignments[self.open_assignment.pop(emp.id)][3] = m_end(end_mi).isoformat()

    # ---------------------------------------------------------------- vacancies
    def sample_ttf(self, pos: Position, month: int) -> int:
        if pos.fixed_term_surge:
            return self.rng.randint(2, 4)
        year = month // 12
        period = 0.85 if year <= 2016 else 1.0 if year <= 2020 else 1.25
        months = self.rng.lognormvariate(math.log(pos.tpl.ttf * period), 0.35)
        if self.rng.random() < 0.06:  # failed first posting, re-advertised
            months += self.rng.uniform(3, 6)
        return max(2, round(months))

    def applicants(self, pos: Position, month: int) -> int:
        year = month // 12 + (month % 12) / 12
        lam = 28 * (0.94 ** (year - 2012))
        if pos.tpl.key in ("zd_it_admin", "zd_it_supp", "zd_it_head", "boa_eng", "boa_senior"):
            lam *= 0.35
        elif pos.tpl.lead:
            lam *= 0.4
        # Poisson sample (Knuth)
        limit, k, p = math.exp(-lam), 0, 1.0
        while True:
            p *= self.rng.random()
            if p <= limit:
                return k
            k += 1

    def open_vacancy(self, pos: Position, vac_mi: int, reason: str, pre_posted: bool = False):
        ttf = self.sample_ttf(pos, vac_mi)
        if pre_posted:
            posting_mi = vac_mi - 6
            fill_mi = vac_mi + max(0, ttf - 6)
        else:
            posting_mi = vac_mi + (0 if self.rng.random() < 0.6 else 1)
            fill_mi = vac_mi + ttf
        rec = {"id": len(self.recruitments) + 1, "position_id": pos.id, "reason": reason,
               "vacancy_date": m_start(vac_mi).isoformat(),
               "posting_date": m_start(min(posting_mi, SNAP_MI)).isoformat(),
               "filled_date": None, "employee_id": None, "internal": None,
               "applicants": None, "status": "OPEN", "fill_mi": fill_mi}
        if posting_mi > SNAP_MI:
            rec["posting_date"] = None
        self.recruitments.append(rec)
        if fill_mi <= SNAP_MI:
            self.fills.setdefault(fill_mi, []).append(rec)

    def find_internal_candidate(self, pos: Position, month: int) -> Employee | None:
        tpl = pos.tpl
        target_rank = grade_rank(pos.tpl.grade_pe)
        pool_same, pool_other = [], []
        for e in self.employees.values():
            if e.exit_mi is not None or e.position == pos.id or e.contract == "fixed_term":
                continue
            cur = self.positions[e.position]
            if e.track != tpl.track or month - e.pos_start_mi < 24 or e.ret_mi - month < 24:
                continue
            if cur.tpl.lead and not tpl.lead:
                continue
            if (e.status == "civil_servant") != pos.cs_designated:
                continue
            if grade_rank(cur.tpl.grade_pe) > target_rank:
                continue
            if tpl.lead and grade_rank(cur.tpl.grade_pe) >= target_rank and cur.tpl.lead:
                continue
            (pool_same if cur.tpl.org == tpl.org else pool_other).append(e)
        if pool_same and (self.rng.random() < 0.75 or not pool_other):
            return self.rng.choice(pool_same)
        if pool_other:
            return self.rng.choice(pool_other)
        return None

    def fill(self, rec: dict, month: int):
        pos = self.positions[rec["position_id"]]
        if pos.holder is not None or pos.valid_to is not None:
            rec["status"] = "CANCELLED"
            return
        p_internal = 0.6 if pos.tpl.lead else 0.15
        cand = self.find_internal_candidate(pos, month) if self.rng.random() < p_internal else None
        if cand is not None:
            old = self.positions[cand.position]
            self.end_assignment(cand, month - 1)
            old.holder = None
            cand.position = pos.id
            cand.pos_start_mi = month
            same_org = old.tpl.org == pos.tpl.org
            cand.onboarding_end_mi = month + (3 if same_org else 6)
            if cand.status == "public_employee" and cand.grade != pos.tpl.grade_pe:
                cand.grade = pos.tpl.grade_pe
                cand.last_grade_mi = month
            pos.holder = cand.id
            self.start_assignment(cand, pos, month, cand.onboarding_end_mi)
            self.event(cand, month, "INTERNAL_TRANSFER", None)
            emp = cand
            if old.kw:
                old.valid_to = m_end(month - 1)
            else:
                self.open_vacancy(old, month, "INTERNAL_MOVE")
            rec["internal"] = 1
        else:
            emp = self.create_employee(pos, month)
            rec["internal"] = 0
        rec.update(status="FILLED", filled_date=m_start(month).isoformat(), employee_id=emp.id,
                   applicants=max(1, self.applicants(pos, month)) if not rec["internal"] else
                   self.rng.randint(1, 4))

    # ---------------------------------------------------------------- exits
    def exit(self, emp: Employee, month: int, reason: str):
        emp.exit_mi, emp.exit_reason = month, reason
        self.event(emp, month, "EXIT", reason, start=False)
        self.end_assignment(emp, month)
        pos = self.positions[emp.position]
        pos.holder = None
        if pos.kw:
            pos.valid_to = m_end(month)
            return
        pre = reason == "RETIREMENT_REGULAR" and self.rng.random() < 0.45
        rec_reason = "RETIREMENT" if reason.startswith("RETIREMENT") else "EXIT"
        self.open_vacancy(pos, month + 1, rec_reason, pre_posted=pre)

    def hazards(self, emp: Employee, month: int) -> str | None:
        r = self.rng
        age = age_years(emp.birth, m_start(month))
        tpl = self.positions[emp.position].tpl
        if r.random() < monthly(0.0008 * math.exp(0.085 * (age - 40))):
            return "DEATH"
        if r.random() < monthly(0.001 * math.exp(0.11 * (age - 40))):
            return "RETIREMENT_DISABILITY"
        cs = emp.status == "civil_servant"
        p_transfer = (0.02 if age < 45 else 0.007) if cs else 0.005
        if r.random() < monthly(p_transfer):
            return "TRANSFER_OUT"
        p_quit = 0.045 if age < 30 else 0.03 if age < 40 else 0.015 if age < 50 else 0.007
        if cs:
            p_quit *= 0.25
        if month - d2mi(emp.hire) < 24:
            p_quit *= 1.6
        year = month // 12
        if year >= 2019:
            p_quit *= 1.35
        if mi(2020, 4) <= month <= mi(2021, 6):
            p_quit *= 0.7
        p_quit *= tpl.quit
        if age > 60:
            p_quit *= 0.3
        if r.random() < monthly(p_quit):
            return "RESIGNATION"
        return None

    # ---------------------------------------------------------------- main loop
    def run(self):
        r = self.rng
        # initial positions and staff (state at 2012-01-01)
        initial_vacancies = []
        for tpl in TEMPLATES:
            for k in range(tpl.n2012):
                pos = self.new_position(tpl, date(r.randint(1995, 2011), 1, 1), kw=k < tpl.kw)
                if r.random() < 0.95 or tpl.lead:
                    self.create_employee(pos, START_MI, initial=True)
                else:
                    initial_vacancies.append(pos)
        for pos in initial_vacancies:
            rec_mi = START_MI - r.randint(0, 3)
            self.open_vacancy(pos, rec_mi, "EXIT")
            rec = self.recruitments[-1]
            if rec["fill_mi"] < START_MI + 1:
                rec["fill_mi"] = START_MI + 1
                for lst in self.fills.values():
                    if rec in lst:
                        lst.remove(rec)
                self.fills.setdefault(START_MI + 1, []).append(rec)

        changes = {}
        for tpl in TEMPLATES:
            for (y, m, n, kw, surge) in tpl.changes:
                changes.setdefault(mi(y, m), []).append((tpl, n, kw, surge))

        for month in range(START_MI, SNAP_MI + 1):
            for tpl, n, kw, surge in changes.get(month, []):
                for _ in range(n):
                    pos = self.new_position(tpl, m_start(month), kw=kw, surge=surge)
                    self.open_vacancy(pos, month, "NEW_POST")
            for rec in self.fills.pop(month, []):
                self.fill(rec, month)

            # effective capacity of case-handling staff at the start of the month
            for e in self.employees.values():
                if e.exit_mi is not None:
                    continue
                pos = self.positions[e.position]
                if pos.tpl.lead:
                    continue
                eff = e.fte * (ONBOARDING_PRODUCTIVITY if month < e.onboarding_end_mi else 1.0)
                key = (pos.tpl.org, month)
                self.capacity[key] = self.capacity.get(key, 0.0) + eff

            for e in list(self.employees.values()):
                if e.exit_mi is not None or d2mi(e.hire) > month:
                    continue
                if month == e.ret_mi:
                    self.exit(e, month, e.ret_type)
                    continue
                if e.contract == "fixed_term" and month == e.fixed_end_mi:
                    if r.random() < (0.45 if self.positions[e.position].fixed_term_surge else 0.65):
                        e.contract, e.fixed_end_mi = "permanent", None
                        self.event(e, month, "CONTRACT_CONVERSION", None, start=False)
                    else:
                        self.exit(e, month, "FIXED_TERM_END")
                        continue
                reason = self.hazards(e, month)
                if reason:
                    self.exit(e, month, reason)
                    continue
                age = age_years(e.birth, m_start(month))
                if e.fte == 1.0:
                    p = 0.06 if (e.gender == "f" and 28 <= age <= 42) else 0.01
                    if r.random() < monthly(p):
                        e.fte = self.sample_fte("f", 35, False) if e.gender == "f" else 0.8
                        if e.fte < 1.0:
                            self.event(e, month, "FTE_CHANGE", None)
                elif r.random() < monthly(0.08 if e.gender == "f" else 0.15):
                    e.fte = 1.0 if r.random() < 0.6 else min(1.0, e.fte + 0.25)
                    self.event(e, month, "FTE_CHANGE", None)
                # annual promotion round for civil servants (April)
                if month % 12 == 3 and e.status == "civil_servant":
                    pos = self.positions[e.position]
                    ladder = CS_LADDER[e.track]
                    cap = pos.tpl.grade_cs if pos.tpl.grade_cs in ladder else ladder[-1]
                    if (grade_rank(e.grade) < grade_rank(cap) and month - e.last_grade_mi >= 24
                            and r.random() < 0.45):
                        e.grade = ladder[ladder.index(e.grade) + 1]
                        e.last_grade_mi = month
                        self.event(e, month, "PROMOTION", None)

        # personnel numbers: ascending by hire date, with gaps
        nr = 100000
        for e in sorted(self.employees.values(), key=lambda x: (x.hire, x.id)):
            nr += r.randint(1, 9)
            e.personnel_no = f"{nr:08d}"


# --------------------------------------------------------------------------------------
# Case volumes
# --------------------------------------------------------------------------------------

def productivity(month: int) -> float:
    """Gradual productivity gain from digitalisation (online services, E-Akte) since 2016."""
    return 1.015 ** max(0.0, (month - mi(2016, 1)) / 12)


def simulate_cases(sim: Sim, rng: random.Random):
    demand = {}
    for code, org, _name, _rel, _days, _bl, fn in CASE_TYPES:
        for month in range(START_MI, SNAP_MI + 1):
            base = max(0.0, fn(month))
            sd = max(0.04, 1 / math.sqrt(base)) if base > 0 else 0
            demand[(code, month)] = round(base * math.exp(rng.gauss(0, sd))) if base > 0 else 0

    holiday = [1.0, 1.0, 1.0, 0.97, 0.97, 0.95, 0.85, 0.85, 0.97, 0.97, 0.97, 0.88]
    calib_months = range(START_MI, mi(2015, 1))
    minutes = {}
    for org, *_rest in ORG_UNITS:
        types = [c for c in CASE_TYPES if c[1] == org]
        dem_rel = sum(demand[(c[0], m)] * c[3] for c in types for m in calib_months)
        cap = sum(sim.capacity.get((org, m), 0.0) * PRODUCTIVE_MINUTES_PER_FTE_MONTH * holiday[m % 12]
                  for m in calib_months)
        scale = TARGET_UTILISATION_BASELINE * cap / dem_rel
        for c in types:
            minutes[c[0]] = c[3] * scale

    rows = []
    for org, *_rest in ORG_UNITS:
        types = [c for c in CASE_TYPES if c[1] == org]
        backlog = {c[0]: demand[(c[0], START_MI)] * c[5] for c in types}
        for month in range(START_MI, SNAP_MI + 1):
            cap_min = (sim.capacity.get((org, month), 0.0) * PRODUCTIVE_MINUTES_PER_FTE_MONTH
                       * holiday[month % 12] * productivity(month) * rng.gauss(1.0, 0.03))
            work = {c[0]: (backlog[c[0]] + demand[(c[0], month)]) * minutes[c[0]] for c in types}
            normal = {c[0]: demand[(c[0], month)] * (1 + c[5]) * minutes[c[0]] for c in types}
            pressure = sum(work.values()) / max(sum(normal.values()), 1.0)
            if pressure > 1.5:
                cap_min *= 1.15  # overtime, prioritisation and support from other units
            elif pressure > 1.15:
                cap_min *= 1.08  # overtime when backlog builds up
            total = sum(work.values()) or 1.0
            for code, _org, _name, _rel, base_days, _bl, _fn in types:
                received = demand[(code, month)]
                alloc = cap_min * work[code] / total
                avail = backlog[code] + received
                closed = int(min(avail, alloc / minutes[code]))
                new_backlog = avail - closed
                proc_days = base_days + 30.4 * backlog[code] / max(closed, 1)
                rows.append((code, m_start(month).isoformat(), received, closed, round(new_backlog),
                             round(min(proc_days, 540), 1)))
                backlog[code] = new_backlog
    return rows, minutes


# --------------------------------------------------------------------------------------
# Skills (snapshot at exit or at the snapshot date)
# --------------------------------------------------------------------------------------

def build_skills(sim: Sim, rng: random.Random):
    rows = {}
    by_emp = {}
    for (eid, pid, start, end, onb, _fte) in sim.assignments:
        by_emp.setdefault(eid, []).append((pid, start, onb))
    snap = m_end(SNAP_MI)

    def level_for(eid: int, first_start: str, onboarding: str, base: int) -> int:
        e = sim.employees[eid]
        ref = m_end(e.exit_mi) if e.exit_mi is not None else snap
        if ref.isoformat() < onboarding:
            return 1
        months = d2mi(ref) - d2mi(date.fromisoformat(first_start))
        lvl = 2 if months < 36 else 3
        if months >= 120 and rng.random() < 0.3:
            lvl = 4
        return max(lvl, min(base, lvl + 1)) if base > 2 and months >= 36 else lvl

    for eid, items in by_emp.items():
        e = sim.employees[eid]
        for pid, start, onb in items:
            tpl = sim.positions[pid].tpl
            for code, base in tpl.skills:
                lvl = level_for(eid, start, onb, base)
                key = (eid, SKILL_ID[code])
                if key not in rows or rows[key][1] < lvl:
                    acquired = rows[key][2] if key in rows else start
                    rows[key] = (eid, lvl, acquired)
        ref = m_end(e.exit_mi) if e.exit_mi is not None else snap
        # E-file rollout 2021-2023
        if ref >= date(2021, 3, 1) and e.hire < date(2023, 6, 1):
            d = max(e.hire, date(2021, 3, 1) + (date(2023, 6, 1) - date(2021, 3, 1)) * rng.random())
            if d <= ref:
                rows.setdefault((eid, SKILL_ID["E_FILE"]), (eid, 2, d.isoformat()))
        org = sim.positions[items[0][0]].tpl.org
        langs = [("LANG_ENGLISH", 0.35), ("LANG_TURKISH", 0.05),
                 ("LANG_ARABIC", 0.08 if org in (34, 50) else 0.025),
                 ("LANG_UKRAINIAN_RUSSIAN",
                  0.15 if org in (34, 50) and e.hire >= date(2022, 3, 1) else 0.03)]
        for code, p in langs:
            if rng.random() < p:
                rows[(eid, SKILL_ID[code])] = (eid, rng.choice([2, 3, 3, 4]), e.hire.isoformat())

    # critical skills concentrated in few (mostly senior) employees
    active = [e for e in sim.employees.values() if e.exit_mi is None]
    for code, tpls, n in CRITICAL_HOLDERS:
        pool = [e for e in active if sim.positions[e.position].tpl.key in tpls
                and (e.id, SKILL_ID[code]) not in rows]
        for _ in range(min(n, len(pool))):
            weights = [max(1.0, age_years(e.birth, snap) - 25) ** 2 for e in pool]
            e = rng.choices(pool, weights)[0]
            pool.remove(e)
            start = max(e.hire, date(2008, 1, 1))
            acq = date.fromordinal(start.toordinal() + int((date(2020, 1, 1) - start).days
                                                          * rng.random())) if start < date(2020, 1, 1) else start
            rows[(e.id, SKILL_ID[code])] = (e.id, 4, acq.isoformat())
    return [(eid, sid, lvl, acq) for (eid, sid), (_e, lvl, acq) in sorted(rows.items())]


# --------------------------------------------------------------------------------------
# Database
# --------------------------------------------------------------------------------------

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE org_units (
    org_unit_id            INTEGER PRIMARY KEY,   -- KGSt office number
    code                   TEXT NOT NULL UNIQUE,
    name_de                TEXT NOT NULL,
    name_en                TEXT NOT NULL,
    department             TEXT NOT NULL,         -- Dezernat
    target_time_to_fill_months INTEGER NOT NULL
);

CREATE TABLE positions (
    position_id            INTEGER PRIMARY KEY,
    position_code          TEXT NOT NULL UNIQUE,  -- Stellennummer <office>.<unit>.<seq>
    org_unit_id            INTEGER NOT NULL REFERENCES org_units(org_unit_id),
    job_family             TEXT NOT NULL,
    title                  TEXT NOT NULL,
    title_de               TEXT NOT NULL,
    career_track           TEXT NOT NULL CHECK (career_track IN ('eD','mD','gD','hD')),
    designation            TEXT NOT NULL CHECK (designation IN ('civil_servant','public_employee')),
    grade_civil_servant    TEXT,                  -- Besoldungsgruppe (A-scale)
    grade_public_employee  TEXT NOT NULL,         -- Entgeltgruppe TVöD (E-scale)
    fte_budget             REAL NOT NULL,
    is_leadership          INTEGER NOT NULL,
    is_key_position        INTEGER NOT NULL,
    kw_flag                INTEGER NOT NULL,      -- 'künftig wegfallend': abolished when vacated
    is_fixed_term_funding  INTEGER NOT NULL,      -- temporary surge post
    training_months        INTEGER NOT NULL,      -- onboarding until fully productive
    valid_from             TEXT NOT NULL,
    valid_to               TEXT
);

CREATE TABLE employees (
    employee_id            INTEGER PRIMARY KEY,
    personnel_number       TEXT NOT NULL UNIQUE,  -- pseudonymised, no names stored
    gender                 TEXT NOT NULL CHECK (gender IN ('f','m','d')),
    birth_date             TEXT NOT NULL,
    hire_date              TEXT NOT NULL,
    employment_status      TEXT NOT NULL CHECK (employment_status IN ('civil_servant','public_employee')),
    career_track           TEXT NOT NULL,
    contract_type          TEXT NOT NULL CHECK (contract_type IN ('permanent','fixed_term')),
    fixed_term_end_date    TEXT,
    exit_date              TEXT,
    exit_reason            TEXT CHECK (exit_reason IN ('RETIREMENT_REGULAR','RETIREMENT_EARLY',
                               'RETIREMENT_DISABILITY','RESIGNATION','TRANSFER_OUT',
                               'FIXED_TERM_END','DEATH')),
    current_position_id    INTEGER REFERENCES positions(position_id),  -- last position if left
    current_org_unit_id    INTEGER REFERENCES org_units(org_unit_id),
    current_pay_grade      TEXT NOT NULL,
    current_fte            REAL NOT NULL
);

CREATE TABLE assignments (
    assignment_id          INTEGER PRIMARY KEY,
    employee_id            INTEGER NOT NULL REFERENCES employees(employee_id),
    position_id            INTEGER NOT NULL REFERENCES positions(position_id),
    start_date             TEXT NOT NULL,
    end_date               TEXT,
    onboarding_end_date    TEXT NOT NULL,
    fte_at_start           REAL NOT NULL
);

CREATE TABLE employment_events (
    event_id               INTEGER PRIMARY KEY,
    employee_id            INTEGER NOT NULL REFERENCES employees(employee_id),
    event_date             TEXT NOT NULL,
    event_type             TEXT NOT NULL CHECK (event_type IN ('INITIAL_STATE','HIRE','PROMOTION',
                               'INTERNAL_TRANSFER','FTE_CHANGE','CONTRACT_CONVERSION','EXIT')),
    org_unit_id            INTEGER NOT NULL REFERENCES org_units(org_unit_id),
    position_id            INTEGER NOT NULL REFERENCES positions(position_id),
    pay_grade              TEXT NOT NULL,          -- state after the event
    fte                    REAL NOT NULL,
    contract_type          TEXT NOT NULL,
    exit_reason            TEXT
);

CREATE TABLE recruitments (
    recruitment_id         INTEGER PRIMARY KEY,
    position_id            INTEGER NOT NULL REFERENCES positions(position_id),
    trigger_reason         TEXT NOT NULL CHECK (trigger_reason IN ('RETIREMENT','EXIT','INTERNAL_MOVE','NEW_POST')),
    vacancy_date           TEXT NOT NULL,
    posting_date           TEXT,
    filled_date            TEXT,
    status                 TEXT NOT NULL CHECK (status IN ('OPEN','FILLED','CANCELLED')),
    filled_by_employee_id  INTEGER REFERENCES employees(employee_id),
    internal_candidate     INTEGER,
    applicant_count        INTEGER
);

CREATE TABLE skills (
    skill_id               INTEGER PRIMARY KEY,
    code                   TEXT NOT NULL UNIQUE,
    name                   TEXT NOT NULL,
    category               TEXT NOT NULL,
    is_critical            INTEGER NOT NULL
);

CREATE TABLE employee_skills (
    employee_id            INTEGER NOT NULL REFERENCES employees(employee_id),
    skill_id               INTEGER NOT NULL REFERENCES skills(skill_id),
    proficiency_level      INTEGER NOT NULL CHECK (proficiency_level BETWEEN 1 AND 4),
    acquired_date          TEXT NOT NULL,
    PRIMARY KEY (employee_id, skill_id)
);

CREATE TABLE position_skill_requirements (
    position_id            INTEGER NOT NULL REFERENCES positions(position_id),
    skill_id               INTEGER NOT NULL REFERENCES skills(skill_id),
    required_level         INTEGER NOT NULL,
    PRIMARY KEY (position_id, skill_id)
);

CREATE TABLE case_types (
    case_type_id           INTEGER PRIMARY KEY,
    code                   TEXT NOT NULL UNIQUE,
    org_unit_id            INTEGER NOT NULL REFERENCES org_units(org_unit_id),
    name                   TEXT NOT NULL,
    standard_minutes_per_case REAL NOT NULL,      -- incl. distributed overhead
    base_processing_days   INTEGER NOT NULL
);

CREATE TABLE case_volumes_monthly (
    case_type_id           INTEGER NOT NULL REFERENCES case_types(case_type_id),
    month                  TEXT NOT NULL,          -- first day of month
    cases_received         INTEGER NOT NULL,
    cases_closed           INTEGER NOT NULL,
    backlog_end_of_month   INTEGER NOT NULL,
    avg_processing_days    REAL NOT NULL,
    PRIMARY KEY (case_type_id, month)
);

CREATE TABLE retirement_rules (
    birth_year             INTEGER PRIMARY KEY,
    regular_age_years      INTEGER NOT NULL,
    regular_age_months     INTEGER NOT NULL,
    long_insured_age_years INTEGER NOT NULL,       -- 45 contribution years, no deductions
    long_insured_age_months INTEGER NOT NULL,
    earliest_early_age_years INTEGER NOT NULL,     -- with deductions
    deduction_pct_per_month REAL NOT NULL
);

CREATE TABLE planning_parameters (
    parameter              TEXT PRIMARY KEY,
    value                  TEXT NOT NULL,
    unit                   TEXT,
    description            TEXT NOT NULL
);

CREATE INDEX idx_events_emp ON employment_events(employee_id, event_date);
CREATE INDEX idx_events_type ON employment_events(event_type, event_date);
CREATE INDEX idx_assign_emp ON assignments(employee_id);
CREATE INDEX idx_assign_pos ON assignments(position_id);
CREATE INDEX idx_recruit_pos ON recruitments(position_id);

CREATE VIEW v_active_employees AS
SELECT e.*, p.position_code, p.title, p.is_leadership, p.is_key_position, o.code AS org_unit_code,
       o.name_en AS org_unit_name,
       CAST((julianday((SELECT value FROM planning_parameters WHERE parameter = 'snapshot_date'))
             - julianday(e.birth_date)) / 365.25 AS INTEGER) AS age_at_snapshot
FROM employees e
JOIN positions p ON p.position_id = e.current_position_id
JOIN org_units o ON o.org_unit_id = e.current_org_unit_id
WHERE e.exit_date IS NULL;
"""


def write_db(sim: Sim, case_rows, minutes, skill_rows, out: Path, seed: int):
    if out.exists():
        out.unlink()
    con = sqlite3.connect(out)
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO org_units VALUES (?,?,?,?,?,?)", ORG_UNITS)
    con.executemany(
        "INSERT INTO positions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [(p.id, p.code, p.tpl.org, p.tpl.key, p.tpl.title, p.tpl.title_de, p.tpl.track,
          "civil_servant" if p.cs_designated else "public_employee", p.tpl.grade_cs,
          p.tpl.grade_pe, 1.0, int(p.tpl.lead), int(p.tpl.key_pos), int(p.kw),
          int(p.fixed_term_surge), p.tpl.training_months(), p.valid_from.isoformat(),
          p.valid_to.isoformat() if p.valid_to else None) for p in sim.positions.values()])
    con.executemany(
        "INSERT INTO employees VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [(e.id, e.personnel_no, e.gender, e.birth.isoformat(), e.hire.isoformat(), e.status,
          e.track, e.contract, m_end(e.fixed_end_mi).isoformat() if e.fixed_end_mi else None,
          m_end(e.exit_mi).isoformat() if e.exit_mi is not None else None, e.exit_reason,
          e.position, sim.positions[e.position].tpl.org, e.grade, e.fte)
         for e in sim.employees.values()])
    con.executemany("INSERT INTO assignments VALUES (?,?,?,?,?,?,?)",
                    [(i + 1, *a) for i, a in enumerate(sim.assignments)])
    events = sorted(sim.events, key=lambda ev: (ev[1], ev[0]))
    con.executemany("INSERT INTO employment_events VALUES (?,?,?,?,?,?,?,?,?,?)",
                    [(i + 1, *ev) for i, ev in enumerate(events)])
    con.executemany(
        "INSERT INTO recruitments VALUES (?,?,?,?,?,?,?,?,?,?)",
        [(r["id"], r["position_id"], r["reason"], r["vacancy_date"], r["posting_date"],
          r["filled_date"], r["status"], r["employee_id"], r["internal"], r["applicants"])
         for r in sim.recruitments])
    con.executemany("INSERT INTO skills VALUES (?,?,?,?,?)",
                    [(SKILL_ID[c], c, n, cat, crit) for c, n, cat, crit in SKILLS])
    con.executemany("INSERT INTO employee_skills VALUES (?,?,?,?)", skill_rows)
    req = []
    for p in sim.positions.values():
        for code, lvl in p.tpl.skills:
            req.append((p.id, SKILL_ID[code], max(2, lvl)))
    con.executemany("INSERT INTO position_skill_requirements VALUES (?,?,?)", req)
    ct_id = {c[0]: i + 1 for i, c in enumerate(CASE_TYPES)}
    con.executemany("INSERT INTO case_types VALUES (?,?,?,?,?,?)",
                    [(ct_id[c[0]], c[0], c[1], c[2], round(minutes[c[0]], 1), c[4])
                     for c in CASE_TYPES])
    con.executemany("INSERT INTO case_volumes_monthly VALUES (?,?,?,?,?,?)",
                    [(ct_id[r[0]], *r[1:]) for r in case_rows])
    rules = []
    for by in range(1940, 1996):
        reg, lng = regular_retirement_age_months(by), long_insured_age_months(by)
        rules.append((by, reg // 12, reg % 12, lng // 12, lng % 12, 63, DEDUCTION_PER_MONTH_PCT))
    con.executemany("INSERT INTO retirement_rules VALUES (?,?,?,?,?,?,?)", rules)
    params = [
        ("snapshot_date", m_end(SNAP_MI).isoformat(), "date", "Date of the HR data export"),
        ("history_start_date", m_start(START_MI).isoformat(), "date",
         "Start of the event history (HR system migration); earlier careers only via hire_date"),
        ("target_time_to_fill_months", "6", "months", "Planning assumption: vacancy to start date"),
        ("training_months_case_officer", "12", "months",
         "Planning assumption: onboarding of gD/hD case officers until fully productive"),
        ("onboarding_productivity", str(ONBOARDING_PRODUCTIVITY), "share",
         "Productivity during onboarding relative to an experienced employee"),
        ("productive_minutes_per_fte_month", str(PRODUCTIVE_MINUTES_PER_FTE_MONTH), "minutes",
         "Net productive working time per full-time equivalent and month"),
        ("civil_servant_max_appointment_age", "42", "years", "NRW age limit for appointment"),
        ("generator_seed", str(seed), None, "Random seed of the synthetic data generator"),
    ]
    con.executemany("INSERT INTO planning_parameters VALUES (?,?,?,?)", params)
    con.commit()
    con.execute("VACUUM")
    con.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    sim = Sim(rng)
    sim.run()
    case_rows, minutes = simulate_cases(sim, random.Random(args.seed + 1))
    skill_rows = build_skills(sim, random.Random(args.seed + 2))
    write_db(sim, case_rows, minutes, skill_rows, args.out, args.seed)

    active = [e for e in sim.employees.values() if e.exit_mi is None]
    print(f"Wrote {args.out}")
    print(f"  employees total: {len(sim.employees)}, active at snapshot: {len(active)}")
    print(f"  positions: {len(sim.positions)}, events: {len(sim.events)}, "
          f"recruitments: {len(sim.recruitments)}, case rows: {len(case_rows)}")


if __name__ == "__main__":
    main()
