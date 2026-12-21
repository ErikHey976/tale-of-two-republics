"""Canonical in-period (Weimar) held-out test split — single source of truth.

Every evaluation notebook (Notebook 06 LR, Notebook 07 KMeans/NMF, Notebook 08 propagation) must score on
the *same* held-out speeches. Rather than each notebook re-deriving the split (identical only as
long as the code + inputs stay in lockstep), they all call `weimar_inperiod_test_mask`, which:

  - creates the split ONCE (deterministic year x category 20% holdout, seed 711) and persists the
    held-out (session_id, speech_index) keys to Data/eval/inperiod_test_split.csv, then
  - on every later call LOADS that file and rebuilds the boolean mask by *speech identity*
    (membership of (session_id, speech_index)), so the test set is fixed and immune to row-order
    drift or a copy-paste divergence.

The split is keyed to speech identity, not row position, so the returned mask is always aligned
to the caller's feature-row order regardless of how the file was created.
"""
from pathlib import Path
import numpy as np
import pandas as pd

SPLIT_FILENAME = "inperiod_test_split.csv"


def weimar_inperiod_test_mask(meta: pd.DataFrame, eval_dir, seed: int = 711,
                              test_size: float = 0.20) -> np.ndarray:
    """Return a boolean mask (len == len(meta)) marking the canonical held-out test rows.

    `meta` must have columns: session_id, speech_index, year, code — in feature-row order.
    Creates Data/eval/inperiod_test_split.csv on first call; loads it thereafter.
    """
    for col in ("session_id", "speech_index", "year", "code"):
        if col not in meta.columns:
            raise ValueError(f"meta missing required column: {col}")
    path = Path(eval_dir) / SPLIT_FILENAME

    if path.exists():
        held = pd.read_csv(path)
    else:
        df = meta[["session_id", "speech_index", "year", "code"]].copy()
        df["i"] = np.arange(len(df))
        rng = np.random.RandomState(seed)
        idx = []
        for _, g in df.groupby(["year", "code"]):           # deterministic group order (sorted keys)
            cell = g["i"].values.copy()
            rng.shuffle(cell)
            idx.extend(cell[:int(round(test_size * len(cell)))])
        held = df.iloc[sorted(idx)][["session_id", "speech_index"]].reset_index(drop=True)
        path.parent.mkdir(parents=True, exist_ok=True)
        held.to_csv(path, index=False)

    held_set = set(zip(held["session_id"].tolist(), held["speech_index"].tolist()))
    return np.fromiter(
        ((s, i) in held_set for s, i in zip(meta["session_id"], meta["speech_index"])),
        dtype=bool, count=len(meta),
    )