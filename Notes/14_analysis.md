# Notebook 14 — Analysis, figures & paper synthesis Notes

> **Status: COMPLETE** (2026-06-24). `Notebooks/14_analysis.ipynb`. The capstone: assembles every
> result (NB06–13) into the paper's figures + tables and adds the one remaining analysis, the **LR
> explainer** (supervisor's Presentation-1 point #4). No new models/data; one LR refit (reproduces
> in-period F1 = 0.660). **This is the last analysis notebook — what remains is prose.**

## What this stage produces

- **RQ#8 LR explainer** — top L1 features per category (clean & historically sensible: GOV→
  `verfassung/reichspräsident`, FIS→`steuer`, MIL→`marine/wehrmacht`, SEC→`polizei/putsch/mord`),
  feature sparsity, and the in-period confusion matrix (localises SEC→MIL/JUS leak, GOV
  over-application). This is the "what does the logistic regression look like" deliverable.
- **Figures** (`Figures/`): `topic_evolution_gemini.png` (topic shares both eras, Gemini truth —
  built from labels, not model predictions, to avoid in-sample circularity on Weimar),
  `scoreboard_gap.png` (RQ#4), `gap_decomposition.png` (RQ#1), `frg_shares_pred_vs_true.png`,
  `lr_confusion_inperiod.png`, plus the existing `party_shift_spd_kpd.png`.
- **`Data/eval/paper_numbers.md`** — consolidated scoreboard, decomposition, LR table, validation
  ceiling, and the NB12/NB13 robustness recaps.

---

# Narrative & framing (for the paper / P2)

*This section is the deliverable the framing matters most for. Everything below is scaffolding for
the intro/discussion — the numbers are settled; the job now is to make a reader care.*

## The one-sentence thesis

**Across the 1933→1949 rupture, the substance of parliamentary debate persisted while its language
turned over** — a Weimar-trained classifier still recognises *what* the early Bundestag argues about
(topic mix barely moves) but is tripped up by *how* it is said (vocabulary drift). The break was
lexical and symbolic, not thematic.

## The hook (and its foil)

The motivating image: *can a machine that learned politics in the Weimar Republic understand the
Bonn Republic?* Between them lie democracy's collapse, dictatorship, total war, genocide,
occupation, and partition — arguably the 20th century's starkest political discontinuity. The naïve
expectation is total failure.

The foil is the **"Stunde Null" (zero hour)** trope — the popular idea that 1949 West Germany began
from nothing. Our result contradicts it *at the level of the parliamentary agenda*: the FRG did not
reinvent what a parliament debates; it inherited Weimar's thematic structure almost intact. The
agenda is sticky; the words are not. (That tension — catastrophic political rupture, near-continuous
agenda — is the paper's engine.)

## Why it matters — three audiences, one finding

1. **History / political science.** A *quantitative* measure of institutional-agenda continuity
   across a regime rupture. The decomposition (mix-shift ≈ 0, drift ≈ the whole gap) says the early
   FRG's debate structure is essentially Weimar's, denazified and renamed — evidence against a clean
   "zero hour" and for deep continuity in what a German parliament is *for*.
2. **NLP / computational social science.** A clean, quantified answer to *why* temporal transfer
   fails: **surface-lexical drift, not concept drift.** Practitioners get a concrete decomposition
   and a method contrast (below) for building models that travel through time.
3. **Measurement.** An LLM-as-annotator pipeline for historical political text, *validated* two ways
   — against a human gold (κ=0.74, NB10) and against itself (κ=1.00 at T=0, NB11) — so the
   downstream gap is demonstrably model degradation, not label noise.

## The emblematic example (use it early and often)

**`Reichswehr` → `Bundeswehr`.** The military is debated in both republics (the MIL topic persists),
but the *word* changed, so a Weimar-trained model goes blind to it — MIL is under-predicted from a
5.1% true FRG share down to ~1.5%. One renamed institution, one invisible topic. This single case
crystallises the whole thesis: same subject, new vocabulary, broken model. (Mirror image: `OTH`
balloons from 4.6% to ~21% — unrecognised FRG vocabulary swept into the catch-all.)

## The structure that *earns* the claim: rule out the alternatives

The compelling version is a **detective story** — "the model fails; why?" — where we eliminate every
ordinary suspect until only one explanation stands:

- *Maybe the FRG just debates different topics?* → No: the gap decomposition shows mix-shift ≈ 0
  (drift_share ≈ 1.0). **RQ#1.**
- *Maybe the labels are noise?* → No: Gemini is reproducible (κ=1.0) and human-valid (κ=0.74).
  **NB10/11.**
- *Maybe it's just the model family?* → No: LR and XGBoost agree (0.66/0.68 in-period; both ~0.50
  FRG). **NB08.**
- *Maybe it's party turnover — different people in the room?* → No: the shift survives within a
  single continuous party (SPD), within-party ≥ aggregate. **NB12.**
- *Maybe it's geography — Weimar includes lost eastern territories?* → No: West-trained ≈
  East-trained ≈ random; restricting to West buys nothing; size dominates. **NB13.**

What survives every elimination: **the language changed; the agenda did not.** This investigative
arc is more persuasive than simply reporting a gap, and it shows methodological care.

## The methodological nugget (a genuine tension worth foregrounding)

**Robustness and accuracy are different axes, and they trade off.** The unsupervised structure (NMF)
has the *smallest gap* (0.075 — it travels best) but the *lowest absolute* FRG performance; the
supervised boundary (LR/XGB) is *most accurate* on the FRG (~0.50) but *most brittle* (gap ~0.16).
Reading: methods that abstract away from surface tokens transfer more stably but resolve less; a
decision boundary glued to Weimar vocabulary is sharp but fragile. This both explains the result and
points forward — to bridge the gap you must neutralise surface lexicon (contextual/embedding
representations, vocabulary alignment), because the *concepts* are stable and waiting to be matched.

*(Caveat to state honestly: our classifiers are bag-of-words TF-IDF — by construction maximally
sensitive to surface vocabulary. So "vocabulary drift breaks the model" is partly a property of the
method. The honest claim is the asymmetry: concepts persist, surface forms don't, and a lexical
model is exactly the instrument that makes that asymmetry visible and measurable.)*

## The SPD vignette (continuity, zoomed to one actor)

The party satellite is the same story at micro scale, with a twist worth telling. Holding the *one*
party present in both republics fixed (SPD), the cross-era shift is mostly the universal tide (only
~⅓ is SPD-specific in the difference-in-differences). The distinctive part is poignant: the SPD's
historic ownership of **labor/social policy eroded** — not because the SPD abandoned it, but because
in the FRG welfare consensus *everyone* talks labor, so the party's signature issue stopped being
distinctively theirs as it broadened toward governance. That is the Godesberg *Volkspartei* turn,
measured: a class party dissolving its distinctiveness into the mainstream. The KPD (system-rejecting)
stays distinctive — the contrast sharpens the point.

## What we can and cannot claim (keeps the story honest)

- **Granularity.** "Topic mix barely changed" holds at the **12-category** level. Finer themes
  surely shifted; the continuity claim is about broad governance *domains*, not every sub-issue.
- **What "vocabulary drift" contains.** It bundles genuine lexical innovation, renamed
  institutions/named entities, *and* cosmetic change (Fraktur-era OCR, orthography). We should not
  imply the political *language* was wholly reinvented — much of the drift is surface (names,
  spelling). The robust claim: surface forms turned over enough to break a lexical model while the
  thematic structure did not.
- **Direction of the satellites.** NB12/NB13 are *robustness*, not headline — they remove confounds
  (party, geography) so the temporal claim is clean; frame them as "we checked, it holds."

## Seeds for the title / abstract

- Working title candidates: *"A Tale of Two Republics: Continuity of Agenda, Rupture of Language in
  the German Parliament, 1919–1969"*; or *"The Agenda Persists, the Words Move On."*
- Abstract spine: rupture-scale question → train-Weimar/test-FRG design → the gap → the decomposition
  (drift, not mix) → validated reference → robustness (party, geography) → the dual payoff
  (institutional continuity + a diagnosis of temporal-transfer failure).

---

## What comes next

**No more analysis notebooks.** Remaining work is the **paper**: intro (the hook + Stunde-Null foil),
methods (corpus, LLM-labeling + validation, the four methods, the frozen-vocabulary extrapolation
design), results (RQ#8 → RQ#4 → RQ#1, read against the κ ceiling), the two robustness satellites,
and a discussion/limitations built on the "can/cannot claim" section above. Presentation-2 graphics
can be drawn from this same figure set.