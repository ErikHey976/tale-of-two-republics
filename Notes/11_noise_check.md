# Notebook 11 — Gemini label-noise floor Notes

> **Status: COMPLETE** (2026-06-23, ~$0.15). `Notebooks/11_noise_check.ipynb`. Re-labelled a
> stratified **96-speech Weimar sample** (8 per code) with the *verbatim* NB05 process at T=0 and
> T=0.7. **Headline: T=0 is fully reproducible (κ=1.000, 96/96 → ~0% stochastic label noise); at
> T=0.7 ~5% of labels flip (κ≈0.94), within-T=0.7 ≈0.91; flips concentrate on GOV/FIS.** The
> imperfect downstream scores are therefore model limitation + boundary ambiguity, **not** labeling
> randomness — and the T=0 labeling choice (NB05) is validated.

## What this stage does & why

The cheap survivor of the descoped temperature ablation (former RQ#6). Everything downstream is
scored against Gemini's labels, so this asks how *noisy that reference signal itself* is, by
re-labelling a small sample and measuring Gemini's agreement with its own earlier labels. The
self-agreement is a soft **ceiling**: a classifier can't be expected to reproduce labels better
than the labels reproduce themselves, and `1 − self-agreement` estimates the irreducible noise
sitting under both the in-period fit and the FRG gap.

## Design (faithful to NB05)

- Sample 8 speeches per **original NB05 code** (seed 711) from `labels_weimar.csv` → 96 speeches.
- Re-label each under three passes: **t0_b** (T=0), **t07_a** / **t07_b** (T=0.7) — reusing NB05's
  prompt, rubric, boundary rules, `CatEnum` schema, 500-word truncation, `gemini-2.5-flash-lite`,
  thinking off, and the async/resumable runner *verbatim*. Only the temperature varies, so any
  disagreement is attributable to Gemini's stochasticity, not a changed instrument.
- ~290 calls, ~$0.15. Resumable by `(key, run)` (re-runs free). Weimar (not FRG) because the
  labeling *process* is identical across eras, so its noise is a shared property; Weimar is the
  cheaper probe.

## Results (n=96)

| comparison | agreement | Cohen's κ |
|---|---|---|
| **determinism** (T=0 vs T=0) | **1.000** | **1.000** |
| temperature (T=0 vs T=0.7, run a) | 0.948 | 0.943 |
| temperature (T=0 vs T=0.7, run b) | 0.958 | 0.955 |
| within-T=0.7 (T=0.7 vs T=0.7) | 0.917 | 0.909 |

Per-category flip rate vs T=0 (mean over the three re-label runs; the T=0 run contributes 0):
**GOV 0.12, FIS 0.12**, LAB/SEC/OTH 0.04, all others 0.00.

## Interpretation

1. **Zero stochastic noise at the operating point.** T=0 + enum + thinking-off is fully
   deterministic on the audited sample (κ=1.000). So the reference labels are *reproducible*; the
   gap between any model and the labels is not inflated by labeling randomness.
2. **Determinism ≠ correctness — read alongside NB10.** Reproducible does not mean *right*.
   NB10's human validation (κ=0.74 vs an independent human gold) is the *validity* axis; NB11 is
   the *reliability/reproducibility* axis. Together: the reference is stable **and** substantively
   sound, with the residual ~26% human-disagreement being genuine boundary ambiguity rather than
   coin-flips.
3. **Temperature would have cost ~5%.** At T=0.7, ~5% of labels flip vs T=0 and two T=0.7 runs
   agree only ~92% — retroactively justifying NB05's choice to label the 64K corpus at T=0
   (running hot would have injected 5–8% noise into the Block-2 targets for free).
4. **Instability is where everything else struggled.** The only classes that move are **GOV** and
   **FIS** (then a little LAB/SEC/OTH). GOV being the top flipper matches NB10 (human↔Gemini GOV
   agreement only 0.38) — convergent evidence that GOV is a real taxonomy-boundary ambiguity, not
   a model or labeler defect.

**Caveat:** κ=1.0 is on n=96, so "perfectly deterministic" = "fully reproducible on the audited
sample" (consistent with enum + T=0 being deterministic by construction), not a population proof.

## Outputs

- `Data/labels/noise_relabel.csv` — re-labels: `session_id, speech_index, run, temp, code` (gitignored).
- `Data/eval/noise_floor_report.txt` — self-agreement table + per-category flip rates (gitignored).

## What comes next

**Notebook 12** (`12_analysis.ipynb`) — assemble the final figures + numbers (headline: the
all-method category-share time series 1919–1932 + 1949–1969) and write up, reading every score
against this noise ceiling. **NB13** (SPD cross-era satellite) remains conditional, after 12.