"""Usability test: SUS scoring, the answer key for the test tasks and the evaluation report.

The dashboard's "Usability-Test" page appends one row per participant to
``usability/responses.csv``. After the test sessions run::

    python -m wfp.usability            # writes reports/usability/

This module only needs numpy, pandas and matplotlib so that the dashboard can import
``sus_score`` without the modelling stack.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RESPONSES = ROOT / "usability" / "responses.csv"
REPORT_DIR = ROOT / "reports" / "usability"
N_TASKS = 6
N_SUS = 10
SOLVED = ("yes", "partly", "no")

COLUMNS = (["timestamp", "participant", "background", "lang"]
           + [f"t{i}_{k}" for i in range(1, N_TASKS + 1) for k in ("answer", "solved", "seq")]
           + [f"sus{i}" for i in range(1, N_SUS + 1)] + ["sus_score", "comment"])

# Adjective scale after Bangor, Kortum & Miller (2009); grade scale after Sauro & Lewis (2016).
ADJECTIVES = [(0, "worst imaginable"), (25.1, "poor"), (51.7, "ok"), (71.1, "good"), (80.8, "excellent"),
              (100.0, "best imaginable")]
GRADES = [(0, "F"), (51.7, "D"), (62.7, "C"), (72.6, "B"), (78.9, "A"), (84.1, "A+")]


def sus_score(items: list[int]) -> float:
    """Brooke (1996): odd items contribute x - 1, even items 5 - x; the sum is scaled by 2.5."""
    if len(items) != N_SUS or any(not 1 <= int(x) <= 5 for x in items):
        raise ValueError("SUS needs ten answers between 1 and 5")
    total = sum((int(x) - 1) if i % 2 == 0 else (5 - int(x)) for i, x in enumerate(items))
    return total * 2.5


def _band(score: float, scale: list[tuple[float, str]]) -> str:
    label = scale[0][1]
    for lower, name in scale:
        if score >= lower:
            label = name
    return label


def adjective(score: float) -> str:
    return _band(score, ADJECTIVES[:-1]) if score < 100 else ADJECTIVES[-1][1]


def grade(score: float) -> str:
    return _band(score, GRADES)


def mean_ci(x: pd.Series, level: float = 0.95) -> tuple[float, float, float]:
    """Mean with a t-based confidence interval (the usual choice for small SUS samples)."""
    from scipy import stats

    x = pd.Series(x).dropna().astype(float)
    m = float(x.mean()) if len(x) else math.nan
    if len(x) < 2:
        return m, math.nan, math.nan
    half = stats.t.ppf((1 + level) / 2, len(x) - 1) * x.std(ddof=1) / math.sqrt(len(x))
    return m, m - half, m + half


def answer_key() -> list[dict]:
    """Expected answers for the six test tasks, computed from the current pipeline outputs."""
    out = ROOT / "outputs"
    e = pd.read_csv(out / "exit_forecast.csv")
    ml = e[(e["method"] == "ml") & (e["org_unit"] == "all") & (e["measure"] == "headcount") & (e["year"] <= 2031)]
    ret = ml[(ml["scenario"] == "baseline") & (ml["kind"] == "retirement")]
    exits = ml[(ml["scenario"] == "labour_shortage") & (ml["kind"] == "all_exits")]
    gap = pd.read_csv(out / "capacity_gap_forecast.csv", parse_dates=["month"])
    util = (gap[(gap["scenario"] == "baseline") & (gap["month"].dt.year == 2027)]
            .groupby("org_unit_id")["utilisation_p50"].median())
    sk = pd.read_csv(out / "skill_forecast.csv")
    b = sk[(sk["scenario"] == "baseline") & (sk["mode"] == "with_replacement") & (sk["year"] == 2031)
           & (sk["code"] == "BUILDING_LAW")].iloc[0]
    kp = pd.read_csv(out / "key_position_risk.csv")
    head50 = kp[kp["position_code"] == "50.0.001"].iloc[0]
    wl = pd.read_csv(ROOT / "reports" / "metrics" / "workload_backtest_summary.csv").set_index("model")
    return [
        {"task": 1, "page": "Übersicht / Renteneintritte",
         "answer": f"{ret['mean'].sum():.0f} (Spanne {ret['p10'].sum():.0f}–{ret['p90'].sum():.0f})"},
        {"task": 2, "page": "Übersicht (Amtskacheln)",
         "answer": f"Amt {util.idxmax()} ({util.max() * 100:.0f} %)"},
        {"task": 3, "page": "Seitenleiste + Übersicht",
         "answer": f"{exits['mean'].sum():.0f} (Spanne {exits['p10'].sum():.0f}–{exits['p90'].sum():.0f})"},
        {"task": 4, "page": "Kompetenzen",
         "answer": f"{b['holders_p50']:.0f} erwartet ({b['holders_p10']:.0f}–{b['holders_p90']:.0f}), "
                   f"{b['required_posts']:.0f} benötigt"},
        {"task": 5, "page": "Renteneintritte (Schlüsselstellen)",
         "answer": f"{int(head50['likely_from_year'])}"},
        {"task": 6, "page": "Arbeitslast / Modell und Ethik",
         "answer": f"{wl.loc['ensemble', 'wape'] * 100:.1f} %".replace('.', ',')},
    ]


def load_responses(path: Path = RESPONSES) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=COLUMNS)
    return pd.read_csv(path)


def summarise(df: pd.DataFrame) -> dict:
    scores = df[[f"sus{i}" for i in range(1, N_SUS + 1)]].apply(lambda r: sus_score(list(r)), axis=1)
    m, lo, hi = mean_ci(scores)
    tasks = []
    for i in range(1, N_TASKS + 1):
        solved = df[f"t{i}_solved"]
        tasks.append({"task": i, "n": int(solved.notna().sum()),
                      "success": float((solved == "yes").mean()) if len(df) else math.nan,
                      "partly": float((solved == "partly").mean()) if len(df) else math.nan,
                      "seq_mean": float(df[f"t{i}_seq"].mean()) if len(df) else math.nan})
    items = {f"sus{i}": float(df[f"sus{i}"].mean()) for i in range(1, N_SUS + 1)}
    return {"n": len(df), "scores": scores, "mean": m, "ci": (lo, hi),
            "sd": float(scores.std(ddof=1)) if len(df) > 1 else math.nan,
            "median": float(scores.median()) if len(df) else math.nan,
            "adjective": adjective(m) if len(df) else "", "grade": grade(m) if len(df) else "",
            "tasks": pd.DataFrame(tasks), "items": items}


def _figures(s: dict, outdir: Path) -> list[str]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    blue, orange, grey, ink = "#257de0", "#f47230", "#8c96a0", "#17212b"
    names = []
    fig, ax = plt.subplots(figsize=(7.5, 2.6))
    for lower, label in GRADES:
        ax.axvline(lower, color="#e3e8ee", lw=1)
        ax.text(lower + 0.6, 1.42, label, fontsize=8, color=grey)
    ax.axvline(68, color=grey, ls="--", lw=1)
    ax.text(68.6, 0.62, "Ø 68 (Sauro 2011)", fontsize=8, color=grey)
    jitter = np.random.default_rng(1).uniform(-0.12, 0.12, len(s["scores"]))
    ax.scatter(s["scores"], 1 + jitter, s=46, color=blue, edgecolor="white", linewidth=1.5, zorder=3,
               label="Teilnehmende")
    lo, hi = s["ci"]
    if not math.isnan(lo):
        ax.plot([lo, hi], [0.78, 0.78], color=ink, lw=2)
    ax.scatter([s["mean"]], [0.78], marker="D", s=56, color=orange, zorder=4,
               label=f"Mittelwert {s['mean']:.1f} (95-%-KI)")
    ax.set(xlim=(0, 100), ylim=(0.5, 1.6), yticks=[], xlabel="SUS-Score (0–100)")
    ax.legend(loc="lower left", fontsize=8, frameon=False)
    ax.spines[["left", "top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(outdir / "sus_scores.png", dpi=200, facecolor="white")
    plt.close(fig)
    names.append("sus_scores.png")

    t = s["tasks"]
    fig, ax = plt.subplots(figsize=(7.5, 3.0))
    x = np.arange(len(t))
    ax.bar(x, t["success"] * 100, color=blue, width=0.6, label="gelöst")
    ax.bar(x, t["partly"] * 100, bottom=t["success"] * 100, color="#9cc3f0", width=0.6, label="teilweise")
    for xi, v in zip(x, t["seq_mean"]):
        if not math.isnan(v):
            ax.text(xi, 103, f"SEQ {v:.1f}", ha="center", fontsize=8, color=ink)
    ax.set(xticks=x, xticklabels=[f"Aufgabe {i}" for i in t["task"]], ylim=(0, 112), ylabel="Anteil in %")
    ax.legend(loc="lower right", fontsize=8, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(outdir / "task_success.png", dpi=200, facecolor="white")
    plt.close(fig)
    names.append("task_success.png")
    return names


def report(path: Path = RESPONSES, outdir: Path = REPORT_DIR) -> Path:
    outdir.mkdir(parents=True, exist_ok=True)
    df = load_responses(path)
    lines = ["# Usability-Test: Auswertung", ""]
    if df.empty:
        lines += ["Noch keine Antworten in `usability/responses.csv`. Bitte zuerst die Testsitzungen "
                  "durchführen (Dashboard → Usability-Test), dann `python -m wfp.usability` erneut starten.", ""]
    else:
        s = summarise(df)
        lo, hi = s["ci"]
        ci = "–" if math.isnan(lo) else f"{lo:.1f}–{hi:.1f}"
        lines += [f"- Teilnehmende: **{s['n']}**",
                  f"- SUS-Mittelwert: **{s['mean']:.1f}** (SD {s['sd']:.1f}, Median {s['median']:.1f}, "
                  f"95-%-KI {ci})",
                  f"- Einordnung: Note **{s['grade']}** (Sauro & Lewis 2016), Adjektiv „{s['adjective']}“ "
                  f"(Bangor et al. 2009); Durchschnitt vieler Studien: 68",
                  "", "## Aufgaben", "", "| Aufgabe | n | gelöst | teilweise | SEQ (1–7) |", "|---|---|---|---|---|"]
        for r in s["tasks"].itertuples():
            lines.append(f"| {r.task} | {r.n} | {r.success * 100:.0f} % | {r.partly * 100:.0f} % | {r.seq_mean:.1f} |")
        lines += ["", "## SUS-Items (Mittelwert 1–5)", "", "| Item | Mittelwert |", "|---|---|"]
        lines += [f"| {k} | {v:.2f} |" for k, v in s["items"].items()]
        comments = df["comment"].dropna().astype(str).str.strip()
        comments = comments[comments != ""]
        if len(comments):
            lines += ["", "## Kommentare", ""] + [f"- {c}" for c in comments]
        figs = _figures(s, outdir)
        lines += ["", "## Grafiken", ""] + [f"![{f}]({f})" for f in figs]
        pd.DataFrame({"participant": df["participant"], "sus_score": s["scores"]}).to_csv(
            outdir / "sus_scores.csv", index=False)
        s["tasks"].to_csv(outdir / "task_summary.csv", index=False)
    lines += ["", "## Lösungsschlüssel der Aufgaben", "", "| Aufgabe | Wo im Dashboard | Erwartete Antwort |",
              "|---|---|---|"]
    lines += [f"| {k['task']} | {k['page']} | {k['answer']} |" for k in answer_key()]
    out = outdir / "results.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--responses", type=Path, default=RESPONSES)
    ap.add_argument("--out", type=Path, default=REPORT_DIR)
    a = ap.parse_args()
    print(f"written: {report(a.responses, a.out)}")


if __name__ == "__main__":
    main()
