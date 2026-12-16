"""One command that reproduces every number, table and figure of the paper.

    python -m src.reproduce

Steps (all settings come from config.yaml, data mode forced to "full"):
  1. src.main          panel + models M0, M1, R1-R7, S1-S2, B1 + guardrails -> results/
  2. src.collector     cluster bootstrap, 1000 replicates of M0 and M1      -> data/raw/test_run.jsonl
  3. src.process_data  cleaned bootstrap metrics and descriptive statistics -> data/processed/
  4. src.paper_figures Figs. 1-4 and Tables II-III of the paper            -> reports/
"""

from __future__ import annotations

import shutil
import sys

from . import collector, main as pipeline, paper_figures, process_data
from .config import load_config, resolve


def run(config: str = "config.yaml") -> int:
    cfg = load_config(config)
    steps = [
        ("regressions", lambda: pipeline.main(["--config", config, "--mode", "full"])),
        ("copy panel", lambda: shutil.copyfile(resolve(cfg, "results/panel_used.csv"),
                                               resolve(cfg, "data/processed/panel.csv")) and 0),
        ("bootstrap", lambda: collector.main(["--config", config, "--mode", "full"])),
        ("process bootstrap log", lambda: process_data.main(["--config", config])),
        ("paper figures and tables", lambda: paper_figures.main(["--config", config])),
    ]
    for name, step in steps:
        print(f"\n=== {name} ===", flush=True)
        code = step()
        if code:
            print(f"step '{name}' failed with exit code {code}")
            return int(code)
    print("\nDone. Compare results/results_table.csv and reports/tables/ with Table III of the paper.")
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1] if len(sys.argv) > 1 else "config.yaml"))
