# Notebook 06 — In-period baseline Notes

> **Status: COMPLETE** (2026-06-12). `Notebooks/06_inperiod_baseline.ipynb` run end-to-end.
> **Headline: F1-macro = 0.660** on a fixed 20% year×category holdout (gate 0.55 → PASS),
> accuracy 0.665. SEC is the hardest class (F1 0.51); top features are clean and historically
> sensible for every category. No API cost (local scikit-learn). This is **Block 2 at home**
> and the **floor** the out-of-period extrapolation (Notebook 08) is measured against.

## What this stage does

Trains a supervised classifier on the frozen Weimar TF-IDF features to reproduce Gemini's
Weimar labels, evaluated on a held-out slice of the *same* era. It is both:

1. A **feasibility gate** — can TF-IDF + a linear model recover the topic signal Gemini sees
   *at home*? If not, no FRG (out-of-period) result would be interpretable, because you could
   not separate "failed to extrapolate across 1933→1949" from "cannot do the task at all."
2. The **in-period floor** — the anchor against which the FRG accuracy drop is the headline
   *extrapolation gap* (Notebook 08). Even at home a linear bag-of-words model cannot perfectly
   mirror a frozen LLM's fuzzy judgments, so this number bounds the ceiling.

This is the guidelines' **§3.1 in-period evaluation** and **RQ#8** ("How well does a logistic
regression approximate Gemini, and where does it fail systematically?"). Per the guidelines,
the point is *not* to prove the model works — with 22k labeled examples it will — but to
**characterize which categories are easy and which are hard, because the hard ones dominate the
out-of-period failure later.**

## Model — L1 logistic regression (XGBoost deferred)

Multinomial **logistic regression with an L1 penalty** (`saga` solver, `l1_ratio=1`). Chosen as
the *first* model deliberately, not as the weaker one:

- **Interpretability is the deliverable.** L1 drives most of the 92,004 coefficients to exactly
  zero (here 126–212 non-zero per class), leaving a short, readable per-class word list — the
  "top features per class" §3.1 asks for. L2 would keep all 92k features and obscure this.
- **Fast, no new dependencies.** Already in scikit-learn; the `saga` fit converges in ~60–80
  iterations. The guidelines name exactly this as the **baseline** (§2.2).
- **`class_weight="balanced"`** reweights classes inversely to frequency so the minority
  categories (MIL/SEC/EDU/INF ≈ 600–750) are not drowned by FIS/LAB/GOV (≈ 3,500–4,100). This
  matters because **macro-F1 averages all 12 classes equally**; without balancing the model
  would chase overall accuracy by favouring big classes and crush minority recall. The visible
  effect: minorities get high recall / low precision, majorities the reverse — a deliberate
  trade for the floor.

**XGBoost + SHAP are deferred** to the full RQ#8 / extrapolation pass (Notebook 08), where the
*headline* F1 and nonlinear feature interactions matter and where running *both* models through
the FRG is itself a finding (a model better at home need not extrapolate better). For a
feasibility gate, the marginal F1 of a tuned ensemble is beside the point — if the signal is
there, plain LR shows it; if not, XGBoost would not rescue it. This avoids installing/tuning
`xgboost`+`shap` before the cheap check confirms the signal exists.

## Feature↔label alignment (the one subtle, reproducibility-critical step)

The TF-IDF matrix `tfidf_weimar.npz` aligns **positionally** with
`speeches_weimar_lemmas_clean.csv` (both produced in row order by `03_preprocess`). But the
labels in `labels_weimar.csv` were written in **async-completion order** by `05_label.ipynb`,
*not* row order, and the clean CSV dropped `speech_index`. So a naive row-wise pairing would
silently mismatch labels.

Bridge: the clean rows also align positionally with raw `speeches_weimar.csv` (verified on
`session_id, date, speaker_name, word_count`), so we **borrow `speech_index` from the raw file
by position**, then map labels via the unique key `(session_id, speech_index)`. Every step is
asserted; a `KeyError`/assert fires loudly rather than mispairing. All 22,033 rows map with zero
misses.

## Split — fixed 20% holdout, stratified by year×category (no CV)

The guidelines (§3.1) are explicit: *"Hold out a **fixed** 20% test set (stratified by **year
and category**)."* "Fixed" → a single holdout, **not** cross-validation, for this stage; and the
stratification variable is year×category, not year alone.

- **Why year×category, not year-only.** macro-F1 weights every class equally, so the small
  classes drive its variance. Stratifying on year×category puts ~20% of *every* class in the
  test set, so the small-class F1s (and hence the headline) don't ride on sampling luck.
  Empirically this moved the result **0.640 (year-only) → 0.660 (year×category)** and tightened
  several classes (ECO 0.55→0.62, SEC 0.46→0.51, FIS 0.68→0.71). The substantive conclusion
  (SEC is the hard class) is robust to the choice.
- **Robust per-cell sampler.** 14 years × 12 categories = 168 cells, one of size 1 (e.g.
  MIL-1932). A global stratified split crashes on size-1 strata, so we draw `round(0.2·n)` per
  cell directly — thin cells degrade gracefully (n=1 → 0 to test) and the total lands at exactly
  20.0% (4,404 test / 17,629 train).

## Environment gotcha — `pd.to_datetime` crashes the kernel

On this machine (Python 3.14.5, pandas 2.2.2, Windows) `pd.to_datetime(...)` causes a **hard
native crash** ("Windows fatal exception: access violation" in
`pandas/.../cast.py:_ensure_nanosecond_dtype`) — uncatchable by `try/except`, kills the kernel.
The year is derived by string-slicing the ISO date instead:
`df["date"].astype(str).str[:4].astype(int)` (same as `04_taxonomy.ipynb`). Applies to all later
notebooks needing dates.

## Parameters

| Param | Value | Why |
|---|---|---|
| `TEST_SIZE` | 0.20 | guidelines-mandated fixed holdout |
| stratify | year × category | guidelines §3.1; stabilises macro-F1 on small classes |
| model | `LogisticRegression` | guidelines baseline (§2.2) |
| `solver` | `saga` | only solver doing L1 + multinomial on large sparse features |
| `l1_ratio` | 1 | pure L1 → sparse, interpretable coefficients (sklearn ≥1.8 API) |
| `C` | 1.0 | sklearn default; untuned by design (floor, not optimised) |
| `class_weight` | `balanced` | minority classes not drowned; macro-F1 weights them equally |
| `MAX_ITER` | 2000 | generous ceiling; converged at ~60–80 iters (non-binding) |
| `tol` | 1e-3 | looser tol, faster stop; adequate for a baseline |
| `GATE` | 0.55 | plan's pre-registered pass bar (≫ 12-class chance ≈ 0.08) |
| seed | 711 | project-wide; guidelines §6 |

## Result (2026-06-12)

**F1-macro = 0.660, accuracy = 0.665 — PASS** (gate 0.55).

- **Easy classes:** AGR 0.77, EDU 0.75, LAB 0.73, INT 0.65/recall 0.78, MIL 0.67 — distinct
  vocabularies, high confusion-diagonal (EDU 0.81, AGR 0.81, INT 0.78, OTH 0.78, MIL 0.77).
- **Hard classes:** **SEC 0.51** (weakest; precision 0.40 — it over-fires), then **OTH 0.59**
  and **ECO 0.62**. These are the categories whose FRG numbers to read most cautiously, since
  "the hard ones dominate the out-of-period failure."
- **Failure structure is interpretable, not random** — all confusion mass sits on semantically
  adjacent categories: the **SEC↔GOV↔JUS↔MIL knot** (security debates overlap government/
  justice/military: *putsch, mord, kommunistisch, waffe*); the **ECO family** (ECO→AGR 0.08,
  →FIS/INT bleed, shared *preis/einfuhr/zoll*); and **→OTH** leakage (GOV→OTH 0.14 etc., the
  substantive-topic-in-procedural-framing edge case also seen in the labeling audit).
- **Top features are clean and historically apt for every class** — GOV→*verfassung/
  reichspräsident*, FIS→*steuer/währung*, LAB→*kriegsbeschädigt/erwerbslose*, MIL→*marine/
  wehrmacht*, AGR→*landwirtschaft/getreide*, INF→*wohnungswesen/eisenbahn*, OTH→*abstimmen/
  geschäftsordnung*. This both proves the model learned real topical signal (not OCR/proper-name
  artefacts) and **cross-validates the Gemini labels** as coherent and separable.

`class_weight="balanced"` produces the precision/recall asymmetry to note in the paper's method
section: minorities high-recall/low-precision (the model "reaches" for them), majorities the
reverse (GOV recall 0.56, FIS 0.64).

## Outputs

- `Data/eval/inperiod_baseline_report.txt` — F1-macro + full per-class report (gitignored).
- No persisted model: Block 2 is retrained on 100% of Weimar at Notebook 08 (no holdout needed once
  the in-period characterisation is done), so the held-out fit here is diagnostic only.

## What comes next

**Notebook 07 — Block 1** (`07_block1_ksweep.ipynb`): the unsupervised half. Topic models on the Weimar
TF-IDF (KMeans + LDA, K ∈ {10,15,20,25,30,40}), selection diagnostics (NPMI coherence,
silhouette/elbow), and each cluster mapped to one of the 12 categories by its members' modal
Gemini label — the bridge that makes Block 1 comparable to Block 2. Then both blocks predict the
FRG and the extrapolation gap is computed (Notebook 08); XGBoost + SHAP join at that full RQ#8 pass.