# Notebook 10 — Hand-validation of the FRG reference Notes

> **Status: COMPLETE** (2026-06-18). `Notebooks/10_handjudge.ipynb`. The author hand-labelled
> **156 FRG speeches** (13 per Gemini category, **blind**) with the 12-category codebook; Phase B
> scores agreement vs Gemini and vs each model. **Headline: κ(human, Gemini) = 0.741, accuracy
> 0.76 → SUBSTANTIAL ⇒ Gemini-on-FRG is defensible as the primary reference.** No API cost.

## What this stage does & why

Everything in NB09 is scored against Gemini's FRG labels. This notebook checks that the reference
is trustworthy by comparing it to an independent human gold on a stratified sample. It also,
for free, scores each of the four models against that human gold — which tells us whether the
NB09 extrapolation gap is *genuine model degradation* or merely noise in the Gemini reference.

## Protocol (decided this stage)

- **Human assigns a category** (not a 0/1/2 score on model output — that was the older descoped
  idea). Assigning the code validates the reference *and* yields a true-gold model evaluation in
  one pass.
- **Blind:** the worksheet omits the Gemini/model columns; they are re-joined only in Phase B, so
  the judgment can't be anchored.
- **Stratified by Gemini label, 13/category (~156):** covers rare classes (SEC, MIL) and gives
  per-category reliability. Reported both raw and prevalence-weighted.
- **Same input as Gemini:** first 500 words shown (NB05 truncation).

## Tooling — formatted Excel workbook (openpyxl)

Reading a collapsed one-line speech in a CSV cell was too tedious, so Phase A emits a formatted
`handval_worksheet.xlsx`: a **data-validation dropdown** on `human_code` (only the 12 codes), the
speech **wrapped and split one-sentence-per-line** in a wide auto-height column, hidden join-key
columns, a frozen header, and a **`rubric` tab** with the codebook. xlsx is Unicode-native, which
also eliminated the cp1252/`�` umlaut corruption Excel introduced into the earlier CSV worksheet.

- **Incremental & label-safe:** Phase A is keyed by speech identity — re-running tops each category
  up to `N_PER_CAT` and never disturbs existing labels; bump `N_PER_CAT` to add more later
  (without-replacement-in-steps == one unbiased stratified draw). `FORCE_REGEN=True` rebuilds.
- **Dependency:** `openpyxl==3.1.5` (prebuilt, fine on Py3.14). Added to requirements.
- **pandas-2.2.2 quirk:** this build spuriously flags ordinary single-step `df[col]=...` (even
  inside its own `merge.py`) as chained assignment. Enabling Copy-on-Write made it *worse*; the
  fix is two targeted `warnings.filterwarnings` (FutureWarning + ChainedAssignmentError forms),
  verified to leave no leaks. Results were never affected.

## Git-tracking the one non-regenerable artifact

Hand labels can't be reproduced, so they are version-controlled — but **text-free** to keep
GerParCor speech text out of git (consistent with all other speech text being ignored):
- `.gitignore`: `Data/eval/*` ignored **except** `!Data/eval/handval_labels.csv`.
- Phase B writes `handval_labels.csv` = `row_id, session_id, speech_index, human_code` each run.
- Phase A can **recover** the (gitignored) worksheet from the tracked labels by rejoining the
  regenerable speech text — so a fresh clone can continue labeling / re-score with no data loss.

## Results (n=156)

**Agreement with the human gold:**

| vs human gold | accuracy | Cohen's κ |
|---|---|---|
| **Gemini (reference)** | **0.763** | **0.741** |
| LR (Block 2) | 0.590 | 0.550 |
| XGBoost (Block 2) | 0.532 | 0.486 |
| NMF (Block 1) | 0.333 | 0.277 |
| KMeans (Block 1) | 0.218 | 0.135 |

human-vs-Gemini agreement: raw **0.763** | prevalence-weighted **0.718** (both substantial).

**Interpretation:**

1. **The reference is sound** — κ=0.741 is squarely in the *substantial* range. NB09's gap
   analysis rests on solid ground.
2. **The gap is genuine.** The models agree with the human gold *noticeably less* than Gemini
   does (LR 0.55 vs Gemini 0.74). Had they matched Gemini, the gap would be suspect; they don't,
   so the FRG extrapolation cost is real model degradation, not reference noise.
3. **Model ranking is reference-robust** — LR > XGB > NMF > KMeans against the human gold,
   identical to the NB09 ranking vs Gemini. Note LR pulls clearly ahead of XGBoost here
   (0.55 vs 0.49) where they were tied vs Gemini — a small point in the interpretable model's
   favour (n=156, don't over-read).

**Per-category (human agrees with Gemini | n=13 each) — a two-axis difficulty story:**
- High: AGR 0.92, MIL 0.92, OTH 0.92, SEC 0.92, ECO 0.85; mid INT/JUS/LAB 0.77.
- Low: **GOV 0.38**, FIS/INF 0.62, EDU 0.69.
- **SEC vs GOV are hard for opposite reasons.** SEC is the hardest class for the *models* (no
  Block-1 cluster, lowest in-period F1) yet human↔Gemini agree 0.92 → SEC labels are *reliable*,
  SEC is just hard to *learn/extrapolate* (vocabulary turnover). **GOV** is the opposite — a
  *label-ambiguity* problem: Gemini over-applies GOV where the human sees INT/JUS/OTH (see the
  g:GOV confusion column). Good paragraph for the paper.

n=156 is ample for the headline κ; per-category n=13 is thin (wide CIs) — treat per-class numbers
as indicative. No top-up needed unless tighter per-category CIs are wanted.

## Outputs

- `Data/eval/handval_labels.csv` — **git-tracked**, text-free (keys + human_code), 156 rows.
- `Data/eval/handval_worksheet.xlsx` — formatted labeling workbook (gitignored).
- `Data/eval/handval_rubric.txt` — rubric (gitignored; also a tab in the workbook).
- `Data/eval/handval_report.txt` — κ summary, agreement table, confusion (gitignored).

## What comes next

**Notebook 11** (`11_noise_check.ipynb`) — cheap Gemini label-noise floor (re-label ~100 Weimar
speeches at T=0 vs T=0.7) to bound how much of the gap is irreducible label noise. Then
**Notebook 12** (analysis + figures + paper). NB13 (SPD satellite) remains conditional.