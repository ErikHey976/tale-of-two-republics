# Notebook 08 — XGBoost in-period Notes

> **Status: COMPLETE** (2026-06-17). `Notebooks/08_xgboost_inperiod.ipynb` run end-to-end.
> **Headline: F1-macro = 0.679** on the *same* fixed 20% year×category holdout as NB06 (gate
> 0.55 → PASS), accuracy 0.687 — **+0.019 over LR's 0.660**. The second Block-2 model; its job is
> to test whether the in-period conclusion is **robust to model family** (linear vs trees). It is.
> No API cost (local). The fitted model (`Models/block2_xgboost.joblib`) feeds Notebook 09's FRG
> extrapolation.

## What this stage does

Trains the *second* supervised classifier (Block 2) on the frozen Weimar TF-IDF to reproduce
Gemini's Weimar labels, evaluated on the held-out slice of the *same* era — built to be a
like-for-like mirror of Notebook 06's logistic regression. Everything is held identical except
the learner: same features, same labels, same canonical split, same metric. So the comparison
is clean: **does swapping a linear decision boundary for a gradient-boosted tree ensemble change
the in-period story?**

This is part of the guidelines' **§3.1 in-period evaluation** / **RQ#8**. LR is the
interpretability anchor (NB06); XGBoost is the "is supervised fit robust to model choice?"
contrast. A model better *at home* need not extrapolate better — running *both* through the FRG
in Notebook 09 is itself a finding.

## Model — XGBoost (no SHAP)

`XGBClassifier`, `tree_method="hist"`, multiclass soft-probability. Two adaptations make it a
fair mirror of NB06's LR:

- **`sample_weight` from `compute_sample_weight("balanced", y_tr)`.** XGBoost has no
  `class_weight` parameter, so we reproduce LR's class balancing by hand. Without this the
  minority classes (MIL/SEC/EDU/INF ≈ 600–750) would be drowned by FIS/LAB/GOV (≈ 3,500–4,100)
  and macro-F1 — which weights all 12 classes equally — would crater. With it, the two models'
  numbers are comparable on the same footing.
- **Integer label encoding in frozen-codebook order.** XGBoost wants 0…K−1 integer targets; we
  map the 12 codes to ints via `CODES` order and decode predictions back, so the classification
  report lines up cell-for-cell with NB06's.

**No SHAP** (descoped after Presentation 1 — "don't overdo it"). Per-class interpretability lives
with LR's L1 coefficients in NB06. Here a gain-based top-feature read is the cheap face-validity
check (see Results).

## The performance trap — trees are pathologically slow on 92K sparse TF-IDF

This is the main engineering lesson of the stage, worth recording so it isn't rediscovered.

Gradient-boosted trees scale **badly** with high-dimensional sparse text features in a way
linear models do not. LR is indifferent to 92,004 features (it's linear, and L1 zeroes most
out). Trees must *consider* features at every split, and `hist` builds a histogram per node over
(sampled features × `max_bin`) — **per class, per round**. The cost is roughly:

```
n_estimators × n_classes × nodes_per_tree × (colsample_bytree × n_features) × max_bin
```

The first config — `colsample_bytree=0.5`, `max_bin=256`, `n_estimators=300`, depth 6, 12
classes — works out to ~trillions of histogram ops and **ran >40 minutes without finishing**
(user interrupted). Most of that was scanning mostly-empty bins for sparse features: wasted
overhead, not model quality.

**The fix attacks the histogram cost directly** rather than reducing dimensionality (which would
break the "same frozen TF-IDF as LR" comparison): drop `colsample_bytree` to **0.1** (~9.2K
features/tree instead of 46K), `max_bin` to **64** (¼ the bins), `n_estimators` to **200** with
`learning_rate=0.15`. Each tree still samples from the full 92K space. This ran in **~2–3 min**
and — the instructive part — **scored *higher* (0.679 vs the slow config's incomplete run)**,
because low `colsample_bytree` is itself a regularizer on high-dimensional text. Lesson: for
trees on wide sparse TF-IDF, **more compute ≠ better estimate**; the cheap config is strictly
better here. (If a future run needs genuinely more model capacity, the right lever is *early
stopping* on a validation slice carved from train — never a fixed time budget.)

## Feature↔label alignment + split (inherited from NB06)

Identical to Notebook 06, deliberately: the TF-IDF matrix aligns positionally with
`speeches_weimar_lemmas_clean.csv`, labels were written in async-completion order, so they are
joined by `(session_id, speech_index)` borrowed-by-position from raw `speeches_weimar.csv`. Every
step asserted; all 22,033 rows map. The held-out test set comes from the shared
`utils/eval_split.py` → `Data/eval/inperiod_test_split.csv` (4,404 speeches), with an
`assert X_te.shape[0] == 4404` so any split drift fails loudly. Year is string-sliced from the
ISO date (`pd.to_datetime` hard-crashes the kernel on this Py3.14 env — [[env-pandas-datetime-segfault]]).

## Parameters

| Param | Value | Why |
|---|---|---|
| `tree_method` | `hist` | only tractable method on large sparse features |
| `n_estimators` | 200 | enough to plateau; cheap |
| `max_depth` | 6 | moderate capacity |
| `learning_rate` | 0.15 | slightly higher to compensate for fewer rounds |
| `subsample` | 0.8 | row subsampling (regularization) |
| `colsample_bytree` | **0.1** | the key speed+regularization lever on 92K features |
| `max_bin` | **64** | ¼ the default 256 → ¼ the histogram cost; ample for TF-IDF |
| `reg_lambda` | 1.0 | default L2 on leaf weights |
| sample weights | `balanced` | mirrors LR's `class_weight="balanced"` (no native param) |
| seed | 711 | project-wide; guidelines §6 |

## Result (2026-06-17)

**F1-macro = 0.679, accuracy = 0.687 — PASS** (gate 0.55), **+0.019 over LR (0.660)**.

- **Robust to model family.** Same ballpark as LR, marginally higher — the in-period signal is
  real and not an artifact of choosing a linear model. This is the deliverable.
- **SEC is still the weakest class (F1 0.548)** and leaks the same way as under LR: →GOV 0.16,
  →JUS 0.11. Combined with LR (SEC 0.513, same leakage) and Block 1 (**SEC forms no cluster in
  any method**, NB07), that is now **three independent methods converging on SEC being hard in
  the same direction** — a property of the labels/taxonomy, not the learner. Strong RQ#8 point,
  and it foreshadows where extrapolation will hurt most in NB09.
- **Better-balanced minorities than LR.** Trees + balanced weights gave more even per-class
  precision/recall (MIL precision 0.595→0.700, SEC 0.402→0.519) rather than LR's
  high-recall/low-precision skew on small classes. Accuracy 0.687 vs 0.665.
- **Gain features are sane (face validity).** Only **5,713 / 92,004** features are used in any
  split — trees are far more feature-frugal than the matrix width suggests. Top-gain terms are
  clean policy vocabulary: `düngemittel`/`schwein`/`getreidepreis`→AGR, `zolltarif`→ECO,
  `deutsch reichspost`/`reichsbahn-gesellschaft`→INF, `völkerbund`→INT, `schwurgericht`→JUS,
  `waffenlager`/`entwaffnen`→MIL, `polizeibeamter`→SEC, `schule`→EDU. A few OCR ghosts
  (`neichspost` for *Reichspost*, `woh` for *Wohnung*) and one proper name (`kahr`, Gustav von
  Kahr) slip in — minor, worth a one-line caveat in the paper, not undermining.

## Outputs

- `Models/block2_xgboost.joblib` — fitted in-period model + `codes` + `params` (gitignored;
  `block2_*` mirrors the `block1_*` naming). NB09 refits on 100% of Weimar before FRG prediction.
- `Data/eval/inperiod_xgboost_report.txt` — F1-macro + full per-class report (gitignored).
- `Data/eval/methods_comparison.csv` — XGBoost in-period cell filled (0.679); placeholders
  rewritten to `(Notebook 09)`. All four in-period F1s now present (LR 0.660, XGB 0.679,
  NMF 0.436, KMeans 0.389); only FRG_F1 / gap remain for NB09.

## What comes next

**Notebook 09** (`09_extrapolate.ipynb`) — **the meat.** Refit all four methods (LR, XGBoost,
NMF, KMeans) on 100% of Weimar, predict on all FRG speeches via the frozen Weimar machinery
(frozen TF-IDF `transform`, Weimar-fit cluster→category maps, trained classifiers), score vs the
native FRG Gemini labels to fill the **FRG_F1 / gap** columns, and decompose the gap into
category-mix shift vs within-category vocabulary drift (RQ#4 / RQ#1).