"""The selection a user made in the sidebar, shared by all pages."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from store import ORDER
from texts import CASE_DE, SKILL_DE, TEXT


@dataclass
class Ctx:
    lang: str
    org: object  # "all" or an org_unit_id
    scen: str
    data: dict
    T: dict = field(init=False)
    org_names: dict = field(init=False)

    def __post_init__(self):
        self.T = TEXT[self.lang]
        col = "name_de" if self.lang == "de" else "name_en"
        self.org_names = {int(r.org_unit_id): f"{r.org_unit_id} {getattr(r, col).split(' (')[0]}"
                          for r in self.data["orgs"].itertuples()}

    @property
    def org_key(self) -> str:
        return "all" if self.org == "all" else str(self.org)

    @property
    def offices(self) -> list[int]:
        return list(ORDER) if self.org == "all" else [int(self.org)]

    @property
    def org_label(self) -> str:
        return self.T["all_org"] if self.org == "all" else self.org_names[int(self.org)]

    def fmt(self, v, d: int = 0) -> str:
        if v is None or pd.isna(v):
            return "–"
        s = f"{v:,.{d}f}"
        return s.replace(",", "X").replace(".", ",").replace("X", ".") if self.lang == "de" else s

    def pct(self, v, d: int = 0) -> str:
        return f"{self.fmt(v * 100, d)} %"

    def rng(self, lo, hi, d: int = 0) -> str:
        return f"{self.fmt(lo, d)}–{self.fmt(hi, d)}"

    def skill(self, code: str, fallback: str) -> str:
        return SKILL_DE.get(code, fallback) if self.lang == "de" else fallback

    def case(self, code: str, fallback: str) -> str:
        return CASE_DE.get(code, fallback) if self.lang == "de" else fallback

    @property
    def fte(self) -> str:
        return self.T["fte"]
