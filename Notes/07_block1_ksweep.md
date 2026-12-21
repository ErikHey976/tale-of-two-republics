# Notebook 07 — Block 1: unsupervised K-sweep Notes

> **Status: COMPLETE** (2026-06-13). `Notebooks/07_block1_ksweep.ipynb` run end-to-end.
> **KMeans + NMF** on the frozen Weimar TF-IDF, K∈{10,15,20,25,30,40}, **K selected by held-out
> F1-macro**. Locked: **NMF K=30 (F1-macro 0.436) = primary Block-1; KMeans K=30 (0.389) =
> robustness check.** Both below Block 2's LR (0.66) — expected; RQ#4 is about the *gap* on the
> FRG, not the in-period level. No API cost. Models saved to `Models/` for Notebook 08.

## What this stage does

The **unsupervised half** (Block 1). Fits topic models on the frozen Weimar TF-IDF, maps each
cluster/topic to one of the 12 codebook categories by its members' **modal Gemini label** (the
bridge that puts Block 1's predictions in the same 12-category space as Block 2), and is scored
**exactly like Block 2** so the numbers share one table. RQ#4: does unsupervised *structure* (fit
on Weimar) extrapolate to the FRG better than a supervised *decision boundary* (also fit on
Weimar)?

## Method — KMeans + NMF (LDA dropped)

Two unsupervised algorithms (guidelines §2.1: ≥2 of {KMeans, LDA, NMF, embeddings+HDBSCAN}, ≥3 K):
- **KMeans** — hard single assignment, on the frozen TF-IDF.
- **NMF** (`sklearn.decomposition.NMF`) — on the *same* frozen TF-IDF; `argmax` of the doc-topic
  weights = dominant topic.

**LDA was dropped → NMF**, for two independent reasons:
1. **gensim won't build on Python 3.14** (no cp314 wheel, C-API breakage — [[env-gensim-py314-unavailable]]).
2. Even sklearn-LDA **underperformed**: it is a generative *count* model, fits TF-IDF awkwardly
   (needs a parallel count matrix), and its coherence-optimal K covered only 6/12 categories.
   NMF factorises the TF-IDF directly, is faster (~10s–2min/K vs LDA's ~2–3min), gives crisper,
   higher-coherence topics (NPMI ~0.33 vs LDA ~0.26), and — the decisive result — **beats both
   LDA and KMeans on the metric that matters** (held-out F1-macro).

## K selection — by held-out F1-macro, not silhouette/NPMI

The selector is the metric the head-to-head uses: **held-out F1-macro**, computed identically to
Block 2 — fit + map clusters→category on the **train** split, predict the held-out **test**, score
vs Gemini labels, on the *same fixed* year×category 20% split as Notebook 06 (loaded from the shared
`utils/eval_split.py` → `Data/eval/inperiod_test_split.csv`, 4,404 speeches). NPMI (NMF) and
silhouette+inertia (KMeans) are reported only as the guidelines' topic-quality diagnostics —
silhouette is ≈0 at 92K dims (uninformative), NPMI favours coarse topics, so neither is used to
pick K.

**Both algorithms peak at K=30** (F1 rises then plateaus to K=40), and both auto-selected it.

| K | KMeans F1 | NMF F1 |
|---|---|---|
| 10 | 0.280 | 0.273 |
| 15 | 0.257 | 0.297 |
| 20 | 0.303 | 0.405 |
| 25 | 0.372 | 0.418 |
| **30** | **0.389** | **0.436** |
| 40 | 0.387 | 0.424 |

NMF beats KMeans at every K≥20.

## Split-consistency check (passed)

KMeans K=40 held-out F1-macro = **0.387**, *identical* to a standalone re-derivation computed
earlier — confirming the canonical persisted split returns the same 4,404 held-out speeches across
notebooks (keyed by `(session_id, speech_index)`, immune to row-order drift). See [[pipeline-status]].

## Results (final models, all Weimar)

**In-period F1-macro: LR 0.660 ≫ NMF 0.436 > KMeans 0.389.** Block 1 is clearly weaker at home
(unsupervised structure is a cruder proxy for the labels) — but that is the *premise* of RQ#4, not
a failure: the question is which method *drops less* on the FRG.

- **Coverage:** NMF 11/12 (missing **SEC**), KMeans 10/12 (missing **SEC** and **ECO**). NMF's
  parts-based factorisation carves out a (weak) ECO topic (handwerk/gewerbe/industrie, purity
  0.33) that KMeans dissolves into AGR/FIS.
- **SEC has no cluster in ANY method** (LDA, KMeans, NMF; all K) — robust convergent finding:
  "internal security" is not a separable unsupervised vocabulary; it scatters into JUS/GOV/MIL.
  Ties directly to SEC being Notebook 06's hardest *supervised* class. **This previews where Block 1
  will fail to extrapolate.**
- **Clean clusters are genuinely clean** (purity ≥0.8): FIS·umsatzsteuer 0.94, LAB·rente/
  versicherung 0.91, JUS·richter/amnestie 0.82, GOV·verfassung 0.78, INT·völkerbund/locarno
  0.56–0.80, MIL·reichswehr, AGR·landwirtschaft.
- **~25–30% generic mass**: a few large low-purity clusters (KMeans cluster 1 n=5453 @ 0.19; NMF
  topic 25 n=2837 @ 0.34) absorb general political/legislative/procedural boilerplate — the
  unsupervised analogue of the OTH/procedural mass. NMF spreads it less lumpily → higher weighted
  purity (0.447 vs 0.419).
- **Minor (no action):** an OCR-junk topic persists (NMF topic 28: *v.v / v.vp / v.8. / franken*),
  leftover OCR-abbreviation artifacts; small, doesn't affect the comparison.

## NMF convergence

`max_iter=300` left K≥25 **unconverged** (`ConvergenceWarning`). Bumped to **600** — warning
gone, and the F1s were essentially unchanged (NMF K=30 stayed 0.436), confirming the result was
already near-optimal and is stable.

## Parameters

| Param | Value |
|---|---|
| algorithms | KMeans (hard) + NMF (`init="nndsvda"`, `max_iter=600`) |
| features | frozen Weimar TF-IDF (92,004; same as Block 2) |
| `K_GRID` | {10,15,20,25,30,40}; **chosen K=30** (both) |
| selector | held-out F1-macro (same fixed split as Notebook 06) |
| mapping | cluster → modal Gemini label (train only); many→one |
| diagnostics | NPMI (NMF), silhouette+inertia (KMeans) — reported, not used to select |
| seed | 711 |

## Outputs

- `Models/block1_nmf_K30.joblib`, `Models/block1_kmeans_K30.joblib` (gitignored) — refit on all
  Weimar; Notebook 08 applies them to the FRG TF-IDF (`transform`→argmax / `predict`) → mapped category.
- `Data/eval/block1_{nmf,kmeans}_map_K30.csv`, `block1_{nmf,kmeans}_sweep.csv`,
  `methods_comparison.csv` (gitignored).

## What comes next

**Notebook 08** (`08_extrapolate.ipynb`): propagate NMF + KMeans (Block 1) and LR + XGBoost (Block 2)
to all FRG speeches with the frozen Weimar machinery, score vs the native FRG Gemini labels, fill
the **FRG_F1 / gap** columns of the methods table, and decompose the gap into category-mix shift
vs within-category vocabulary drift (RQ#1).