"""Static report figures (PNG). Colours follow a fixed categorical order, never cycled."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import config  # noqa: E402

BLUE, ORANGE, AQUA, YELLOW, GREY = "#257de0", "#f47230", "#00b894", "#f2a600", "#8c8c8c"
TEXT, TEXT_2, GRID = "#191919", "#666666", "#e6e6e6"
MODEL_COLORS = {"rule_based": GREY, "rule_extended": YELLOW, "logit": ORANGE, "random_forest": BLUE, "lightgbm": AQUA,
                "seasonal_naive": GREY, "sarima": ORANGE, "prophet": YELLOW,
                "ensemble": BLUE}
MODEL_LABELS = {"rule_based": "Rule-based (statutory age)",
                "rule_extended": "Extended rule (with 45-year pension)", "logit": "Logistic regression",
                "random_forest": "Random Forest", "lightgbm": "LightGBM",
                "seasonal_naive": "Seasonal naive", "sarima": "SARIMA", "prophet": "Prophet",
                "ensemble": "Ensemble (SARIMA + LightGBM)"}

plt.rcParams.update({
    "figure.dpi": 100, "savefig.dpi": 200, "font.size": 10, "axes.edgecolor": GRID,
    "axes.labelcolor": TEXT_2, "xtick.color": TEXT_2, "ytick.color": TEXT_2,
    "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlecolor": TEXT,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "legend.frameon": False,
    "lines.linewidth": 2,
})


def save(fig, name: str) -> None:
    config.FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(config.FIGURE_DIR / f"{name}.png", facecolor="white")
    plt.close(fig)


def calibration_plot(tables: dict[str, pd.DataFrame], name: str, title: str) -> None:
    fig, ax = plt.subplots(figsize=(5.2, 4.4))
    ax.plot([0, 1], [0, 1], color=GRID, lw=1.5, zorder=1)
    for model, t in tables.items():
        ax.plot(t["mean_predicted"], t["observed_rate"], marker="o", ms=6,
                color=MODEL_COLORS.get(model, BLUE), label=MODEL_LABELS.get(model, model),
                markeredgecolor="white", markeredgewidth=1.5)
    ax.set(xlabel="Predicted probability", ylabel="Observed rate", title=title,
           xlim=(0, 1), ylim=(0, 1))
    ax.legend(loc="upper left")
    save(fig, name)


def fan_chart(ax, x, mean, lo, hi, color=BLUE, label=None, actual_x=None, actual=None):
    ax.fill_between(x, lo, hi, color=color, alpha=0.18, lw=0, label="80 % interval")
    ax.plot(x, mean, color=color, label=label)
    if actual is not None:
        ax.plot(actual_x, actual, color=TEXT, lw=1.2, label="Actual")


def bar_h(series: pd.Series, name: str, title: str, xlabel: str, color=BLUE) -> None:
    s = series.sort_values()
    fig, ax = plt.subplots(figsize=(6.4, 0.32 * len(s) + 1.2))
    ax.barh(s.index, s.values, color=color, height=0.6)
    ax.grid(axis="y", visible=False)
    ax.set(xlabel=xlabel, title=title)
    for y, v in enumerate(s.values):
        ax.text(v, y, f" {v:.3g}", va="center", color=TEXT_2, fontsize=8)
    save(fig, name)


def grouped_bars(df: pd.DataFrame, name: str, title: str, ylabel: str) -> None:
    """``df``: index = categories, columns = series (max. five, fixed colour order)."""
    colors = [MODEL_COLORS.get(c, c_) for c, c_ in zip(df.columns, (BLUE, ORANGE, AQUA, GREY, YELLOW))]
    n = len(df.columns)
    width = 0.8 / n
    x = np.arange(len(df))
    fig, ax = plt.subplots(figsize=(max(5, 1.1 * len(df) + 2), 4))
    for i, (col, color) in enumerate(zip(df.columns, colors)):
        ax.bar(x + (i - (n - 1) / 2) * width, df[col], width * 0.92, color=color,
               label=MODEL_LABELS.get(col, col))
    ax.set_xticks(x, df.index, rotation=0)
    ax.grid(axis="x", visible=False)
    ax.set(ylabel=ylabel, title=title)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncols=2, fontsize=8.5)
    save(fig, name)
