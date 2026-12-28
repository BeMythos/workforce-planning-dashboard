"""Run the whole forecasting pipeline: exits -> workload and gap -> skills -> results report."""

from __future__ import annotations

import argparse
import time
import warnings

from . import config, report


def run_all() -> None:
    warnings.filterwarnings("ignore")
    config.ensure_dirs()
    from .stages import exits, skills, workload

    t0 = time.time()
    exit_result = exits.run()
    workload.run(exit_result)
    skills.run(exit_result)
    report.write_results()
    print(f"[pipeline] finished in {time.time() - t0:.0f} s; outputs in {config.OUTPUT_DIR}")


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    run_all()


if __name__ == "__main__":
    main()
