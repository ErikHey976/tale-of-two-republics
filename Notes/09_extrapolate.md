# Notebook 09 — Cross-era extrapolation: the gap Notes

> **Status: COMPLETE** (2026-06-17). `Notebooks/09_extrapolate.ipynb` run end-to-end. **The meat
> of the paper.** All four Weimar-only methods predict the FRG through the frozen Weimar machinery;
> we measure the drop vs native FRG Gemini labels (RQ#4) and decompose it (RQ#1). No API cost.
>
> **Headlines.** RQ#4: **NMF has the smallest gap (0.075) — unsupervised structure is the most
> *robust* to the rupture — but the supervised models give the best *absolute* FRG labels**
> (LR 0.500 ≈ XGB 0.499 vs NMF 0.361; KMeans collapses to 0.190). RQ#1: **the gap is ~100%
> within-category vocabulary drift, ~0% topic-mix shift** (drift_share 0.88–1.04) — extrapolation
> fails on changed *words*, not changed *topics*.

## What this stage does

Every method was trained only on Weimar (NB06/07/08). Here each predicts on the FRG via the
frozen Weimar TF-IDF, scored against the native FRG Gemini labels (NB05). Two questions:

- **RQ#4** — does unsupervised structure (Block 1) travel across the 1933→1949 rupture better
  than a supervised boundary (Block 2)? Operationalized as the **gap** = in-period F1 − FRG F1.
- **RQ#1** — split the gap into **category-mix shift** (FRG debates a different topic mix) vs
  **within-category vocabulary drift** (same topic, unrecognizable FRG vocabulary). The drift
  term is the genuine extrapolation cost.

## Fair-gap design — one 80% model per method, both eras

The key methodological decision (revised mid-build). Each method is fit **once on the 80% Weimar
train split** and used to predict *both* the held-out 20% Weimar (the in-period reference) *and*
all of FRG. Using the **same model on both eras** makes the gap a pure *era* effect.

We explicitly **do not** retrain on 100% Weimar for the FRG pass (the earlier plan language).
Pairing an 80%-trained in-period number with a 100%-trained FRG number would confound the gap
with a training-set-size change; since the 100% model is (weakly) stronger, it would *understate*
the gap. Retraining on 100% only matters for *deployment* (best possible FRG labels), which is a
different question from *measuring* the gap. Consequence: NB09 loads **nothing** from `Models/` —
it refits all four methods itself; the frozen-Weimar vocabulary is inherited from `tfidf_frg.npz`
(transformed through the frozen vectorizer back in NB03), not from a saved model.

Each method's in-period print reproduces the canonical NB06/07/08 held-out F1 **exactly**
(0.660 / 0.679 / 0.436 / 0.389), and the in-period accuracies match too (0.665 / 0.687 / 0.454 /
0.409) — a live confirmation that the persisted year×category split and the positional label-join
are intact (same as NB06/08, asserted on both eras; `assert X_te==4404`).

## Results — RQ#4 (the gap)

| Method | in-period F1 | FRG F1 | gap |
|---|---|---|---|
| **NMF K=30 (Block 1)** | 0.436 | 0.361 | **0.075** |
| LR (Block 2) | 0.660 | **0.500** | 0.161 |
| XGBoost (Block 2) | 0.679 | 0.499 | 0.180 |
| KMeans K=30 (Block 1) | 0.389 | 0.190 | 0.199 |

**Two answers, do not conflate them** (the central interpretive point for the paper):

1. **Smallest gap → NMF (0.075).** Unsupervised structure degrades least across the rupture. But
   this is partly because NMF *started low* (0.436) — the gap metric structurally flatters weak
   methods (less height to fall from). "Travels best" in the relative sense.
2. **Best absolute FRG → LR (0.500) ≈ XGBoost (0.499).** For the practical question — "can a cheap
   Weimar model label the FRG well enough to skip paying Gemini?" — the supervised models clearly
   win (0.50 vs NMF's 0.36).

Report **both** framings; leaning only on "smallest gap" would mislead.

Two secondary findings:
- **Capacity ≠ extrapolation.** XGBoost led in-period (0.679 > 0.660) but ties LR on FRG (0.499 ≈
  0.500) with a *larger* gap (0.180 > 0.161) — its extra flexibility mildly overfit Weimar and
  bought nothing across the rupture. Reinforces NB08's "robust to model family."
- **KMeans goes degenerate on FRG** (0.190): the category-share table shows it dumping 33% into
  FIS and 44% into OTH — a couple of clusters absorb most of the FRG.

## Results — RQ#1 (decomposition, on accuracy)

| Method | acc in-period | acc FRG | acc gap | mix-shift | within-drift | drift_share |
|---|---|---|---|---|---|---|
| LR | 0.665 | 0.516 | 0.149 | −0.006 | 0.155 | 1.04 |
| XGBoost | 0.687 | 0.528 | 0.159 | 0.001 | 0.158 | 0.99 |
| NMF | 0.454 | 0.386 | 0.068 | −0.003 | 0.071 | 1.04 |
| KMeans | 0.409 | 0.225 | 0.183 | 0.023 | 0.161 | 0.88 |

**The money result: the gap is essentially all within-category vocabulary drift; topic-mix shift
is negligible.** `drift_share` (within-drift / acc-gap) sits at 0.88–1.04 for every method.

- This directly validates the project's motivating story: the FRG isn't hard because it debates
  *different* topics — it's hard because the *same* topics are spoken in vocabulary the
  Weimar-trained model can't recognize (`Reichswehr`→`Bundeswehr`, `Reparationen`→`NATO-Beiträge`).
- **Why the decomposition is on accuracy, not macro-F1:** accuracy factors exactly as
  `Σ_c P(true=c)·recall_c`, so it splits cleanly into a mix term and a per-class term. Macro-F1
  *cannot* show a mix effect — it weights every class 1/12 by construction. (That is itself a
  paper point: the headline macro-F1 gap is pure per-class degradation.)
- **Negative mix-shift for LR/NMF** (drift_share just >1): the FRG topic mix is, if anything,
  marginally *easier* than Weimar's, so per-category drift more than accounts for the net gap.
  KMeans is the only method with a non-trivial positive mix term (0.023), still 88% drift.

## Category shares corroborate the drift story

FRG category shares (% of speeches), true (Gemini) vs predicted:

- **OTH explodes**: true 4.6% → LR 21.6%, XGB 21.2%, KMeans 43.9%. Unrecognized FRG vocabulary
  gets swept into the catch-all — drift made visible.
- **MIL craters**: true 5.1% → ~1.5% everywhere — the military-vocabulary turnover, measured.
- **SEC ≈ 0**: NMF/KMeans predict 0.0% (no cluster maps there); the convergent SEC finding from
  NB06/07/08 persists into extrapolation.
- **LAB** (true 21.2%, the largest FRG class — welfare state) is under-predicted by all (~13–14%
  for the supervised models).

## Outputs

- `Data/eval/methods_comparison.csv` — FRG_F1 / gap columns filled (all four methods).
- `Data/eval/gap_decomposition.csv` — per-method acc gap, mix-shift, within-drift, drift_share.
- `Data/predictions/frg_predictions.csv` — 42,450 rows: `session_id, speech_index, date,
  gemini_code, pred_{lr,xgb,nmf,kmeans}` (for NB10 hand-validation + NB12 figures). All gitignored.

## Notes / gotchas

- A benign pandas `FutureWarning` (ChainedAssignmentError preview) appeared on first run from the
  `drift_share` column set; results were correct. Fixed by building `drift_share` inside the loop
  so there is no post-construction column assignment.
- Year derived by string-slice ([[env-pandas-datetime-segfault]]); heavy text columns skipped via
  `usecols` on the FRG CSVs.

## What comes next

**Notebook 10** (`10_handjudge.ipynb`) — hand-validate ~100–200 FRG speeches against
`frg_predictions.csv` to anchor Gemini-on-FRG as the reference (everything above is measured vs
Gemini, so its trustworthiness matters). Then **Notebook 11** (cheap label-noise floor) and
**Notebook 12** (analysis + figures: the all-method category-share time series is the headline).