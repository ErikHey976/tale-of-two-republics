#!/usr/bin/env python3
"""run_all.py -- single entry point for "A Tale of Two Republics".

Executes the numbered notebooks in ``Notebooks/`` in order, reproducing every
number and figure in the paper from the raw GerParCor corpus. The pipeline is
deterministic under the project-wide seed (711).

Requirements
------------
* the packages in ``Notebooks/requirements.txt`` (includes the ``nbconvert`` /
  ``ipykernel`` stack used to execute the notebooks)
* Notebook 01 downloads GerParCor (large); Notebook 05 (Gemini labelling)
  needs ``GEMINI_API_KEY`` in ``.env``. Both are expensive, so ``--from`` lets
  you resume once the labelled data already exists.

Usage
-----
    python run_all.py            # run the whole pipeline, 01 -> 14
    python run_all.py --from 6   # resume at notebook 06 (skip acquire/label)
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NB_DIR = ROOT / "Notebooks"


def notebooks() -> list[Path]:
    """The numbered notebooks, in execution order."""
    return sorted(NB_DIR.glob("[0-9][0-9]_*.ipynb"))


def run(nb: Path) -> None:
    print(f"\n=== executing {nb.name} ===", flush=True)
    subprocess.run(
        [sys.executable, "-m", "jupyter", "nbconvert",
         "--to", "notebook", "--execute", "--inplace",
         "--ExecutePreprocessor.timeout=-1", str(nb)],
        check=True,
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="Run the full pipeline in order.")
    ap.add_argument("--from", dest="start", type=int, default=1,
                    help="notebook number to start from (default: 1)")
    args = ap.parse_args()

    nbs = [nb for nb in notebooks() if int(nb.name[:2]) >= args.start]
    if not nbs:
        sys.exit(f"no notebooks found in {NB_DIR}")

    print(f"pipeline: {len(nbs)} notebooks, {nbs[0].name} -> {nbs[-1].name}")
    for nb in nbs:
        run(nb)
    print("\ndone -- all numbers and figures regenerated.")


if __name__ == "__main__":
    main()
