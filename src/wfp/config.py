"""Paths and global settings for the forecasting pipeline."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "musterstadt_hr.db"

OUTPUT_DIR = ROOT / "outputs"          # forecast tables the dashboard reads
FIGURE_DIR = ROOT / "reports" / "figures"
METRICS_DIR = ROOT / "reports" / "metrics"
MODEL_DIR = ROOT / "models"            # fitted models (not versioned)

SEED = 42

# Exit model: person-year panel with annual forecast origins on 1 January.
PANEL_FIRST_YEAR = 2012
PANEL_LAST_YEAR = 2025                 # last full calendar year before the snapshot
EXIT_TEST_YEARS = (2023, 2024, 2025)   # temporal hold-out
FORECAST_FIRST_YEAR = 2027
FORECAST_YEARS = 10                    # 2027 to 2036

# Exit classes of the multiclass model.
CLASS_STAY, CLASS_RETIRE, CLASS_OTHER = 0, 1, 2
CLASS_NAMES = {CLASS_STAY: "stay", CLASS_RETIRE: "retirement", CLASS_OTHER: "other_exit"}
RETIREMENT_REASONS = ("RETIREMENT_REGULAR", "RETIREMENT_EARLY")

# Workload model.
WORKLOAD_HORIZON = 24                  # months ahead for the final forecast
BACKTEST_HORIZON = 12
BACKTEST_ORIGINS = ("2021-11-01", "2022-11-01", "2023-11-01", "2024-11-01", "2025-11-01")

# Monte Carlo.
N_SIMULATIONS = 2000
INTERVAL = (0.10, 0.90)                # 80 % prediction interval used throughout


def ensure_dirs() -> None:
    for d in (OUTPUT_DIR, FIGURE_DIR, METRICS_DIR, MODEL_DIR):
        d.mkdir(parents=True, exist_ok=True)
