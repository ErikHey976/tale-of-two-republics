# Notebook 05 — Bulk labeling Notes

> **Status: COMPLETE** (2026-06-12). `Notebooks/05_label.ipynb` ran clean — 64,483 labeled,
> 0 failures. Model + truncation decided empirically (calibration experiment below).
> **Actual cost €7.78** (prepaid balance 18.32 → 10.54 €; estimate was ~$7–8), **~49 min**
> wall time. Validation (run result + OTH audit) recorded below.

## What this stage does

Labels **every** parsed speech (~64.5K, both eras) against the frozen
`Data/taxonomy/taxonomy_codebook.json` — exactly one of the 12 categories per speech. The
output is the supervised target for Notebook 06 / Block 2 (Weimar), the native ground truth for
the extrapolation evaluation (FRG), and the cluster→category mapping source for Block 1.

Labeling is a single Gemini call per speech: enum-constrained to the 12 category names
(zero parse drift), temperature 0, thinking off — deterministic, cheap, reproducible. The
fixed prefix (instructions + rubric + boundary rules) is identical across all calls; the only
variable is the truncated speech text.

## The framing that governs everything here: labels are judgments, not truth

There is **no ground-truth categorization** of a political speech — assigning one of 12
policy topics is an interpretive judgment, and Gemini, a human coder, and a second model will
each draw some boundaries differently. So this stage does **not** chase "correctness." What
makes the label set a valid *measurement instrument* for a drift study is **consistency**:
one model applies one frozen rubric uniformly to all 64K speeches across the era rupture. The
codebook's boundary rules exist to *reduce variance between judgment calls*, not to reach a
true label. Consequently every downstream validation reports **agreement** (human–model,
model–model, run–run κ), never "accuracy."

A direct corollary drove the model choice: if even a strong third-party judge cannot
meaningfully separate two candidate labelers, then paying more for the "better" one buys
nothing — the choice collapses to cost and consistency.

**Prompt guard against year-priors.** The same instrument-integrity logic shapes the prompt.
The model is told the speeches are *historical German parliamentary speeches from the 20th
century* (period orthography + possible OCR errors) so it reads archaic spelling and garbled
tokens charitably and interprets period vocabulary (Reichsbahn, Osthilfe, Lastenausgleich) in
context. But it is **explicitly instructed to classify by the speech's actual content, not to
infer the topic from the year or from assumptions about what was prominent in that era.** This
matters because the study *measures* topic drift over time (RQ#1): a labeler that used the year
as a cue ("1923 → hyperinflation → FIS") would manufacture part of the drift it is meant to
measure — a systematic, directional confound. The per-speech `[ERA YEAR]` tag is kept (the
model would infer the era from the text anyway, so dropping it loses the orthography/vocab
benefit without buying purity), but the deliberately vague "20th century" framing avoids
pinning the model to the exact 1919–1969 windows.

## Calibration experiment (the basis for the two knobs)

A scratch notebook (`tmp_model_truncation_explore.ipynb`, since deleted) labeled **one shared
90-speech calibration sample** (45/era, year-equalized) under a full grid: **2 models**
(`gemini-2.5-flash-lite`, `gemini-2.5-flash`) × **3 truncations** (full / 500w / 250w) = 540
calls, with measured token usage and latency. Results were written to `Data/eval/`
(gitignored).

### Truncation → **first 500 words (w500)**

| cap | agreement vs full text | `Other`-rate inflation |
|---|---|---|
| **w500** | **95.6% (lite) / 96.7% (flash)** | none (3.3 / 5.6, identical to full) |
| w250 | 86.7 / 87.8 | none, but ~9–12 pts fidelity lost |

w500 reproduces ~96% of full-text labels for ~45% less input cost, and — because it caps
length — makes per-call cost **independent of corpus composition** (the full-text mean of
2,148 input tokens was itself an underestimate: the year-equalized calibration sample
under-weights the long crisis-year speeches). w250 saved only ~$1.50 more but discarded a
tenth of the fidelity. The opening of a parliamentary speech states its subject, so 500 words
is ample. **Decision: w500.**

### Model → **gemini-2.5-flash-lite**

- **Raw agreement** flash-lite vs flash: **84.4% / 83.3% / 85.6%** at full / w500 / w250.
- That 16% disagreement is *not* self-evidently "lite being wrong." To test it, an
  **independent `gemini-2.5-pro` arbiter** judged each of the 14 full-text disagreements
  (codebook + speech; the two candidate labels shown anonymized as A/B in **randomized order**
  to kill identity/position bias) and picked the better label.
- **Arbiter verdict: 8 flash-correct, 6 lite-correct, 0 both-wrong.** Projected onto the full
  90: flash ~93.3% vs lite ~91.1% agreement with Pro — a **2-speech-in-90 gap, i.e. statistical
  noise**. `both-wrong = 0` means no shared blind spot, and the wins were *scattered* across
  categories (lite won GOV/JUS/ECO cases, flash won AGR/OTH/SEC) — **no systematic bias** in
  either. (An earlier eyeball read had wrongly suspected lite of an over-GOV/under-OTH bias;
  the arbiter dissolved that — e.g. Pro sided with lite's GOV call on the broadcasting-law
  speech.)
- Crucially, **Pro is itself a judgment-maker, not an oracle** — the arbiter measures
  inter-rater agreement, not correctness. A near-even 8–6 split is exactly the signature of
  "two comparably-competent annotators disagreeing on inherently fuzzy boundary cases"
  (ECO↔AGR trade, JUS↔SEC *Schutz der Republik*, JUS↔EDU copyright). There is no quality
  signal to pay for.

With quality tied, the decision is cost + speed + consistency, all of which favor flash-lite:

| (w500) | agreement vs Pro | cost, full corpus | latency/call |
|---|---|---|---|
| **gemini-2.5-flash-lite** | ~91% | **~$7.5** | 0.46 s |
| gemini-2.5-flash | ~93% | ~$22.7 | 0.80 s |

flash-lite is **3× cheaper on input** (the only price axis that matters — output is a ~4-token
enum), **~40% faster** (material across 64K calls), and is the model the project already
earmarked for bulk labeling. **Decision: flash-lite.**

## Cost: why the realistic figure is the *uncached* one

The fixed prefix (instructions + 12-line rubric + boundary rules) measured **546 tokens**.
Gemini's implicit prefix-caching only triggers above a ~1,024-token minimum, so the shared
prefix here is **below the cache threshold** and effectively bills at full price every call.
The honest estimate is therefore the **uncached** number, not the cached one:

| | speeches | est. input tok/call (w500) | est. cost |
|---|---|---|---|
| Weimar | 22,033 | ~1,250 (longer; mostly capped at 500w) | ~$3 |
| FRG | 42,450 | ~1,050 (shorter; many < 500w, uncapped) | ~$4.5 |
| **Total** | **64,483** | — | **~$7–8 (actual €7.78)** |

(Output is ~4 tokens/call → < $0.10 total, negligible.) Engineering the prefix up past 1,024
tokens to enable caching would *add* per-call input cost and save only 75% of the prefix on
hits — not worth the complexity for a ~$7 job. This supersedes the plan's stale ~$2 + ~$3
figure, which assumed full-text on a much smaller word-count guess.

## Run-time & throughput

At `CONCURRENCY = 10` and ~0.5 s/call, throughput is ~20 calls/s → **~30–60 min** for 64K
speeches. flash-lite on the paid (billing-enabled) tier has high RPM/TPM and unlimited
requests-per-day, so requests-per-day is not a constraint (regular Flash's 10K/day cap would
have stretched this across days). Concurrency can be raised if rate limits allow; the runner
backs off exponentially on 429s. **The run is resumable** — results append per-speech, and a
re-run skips finished speeches and retries any `code="ERR"` rows.

## Parameters

| Param | Value |
|---|---|
| `MODEL` | `gemini-2.5-flash-lite` |
| `TRUNC_WORDS` | 500 |
| `TEMP` | 0.0 |
| `THINK_BUDGET` | 0 (thinking off) |
| `CONCURRENCY` | 10 (in-flight async requests) |
| output schema | enum over the 12 category **names** → mapped to 3-letter `code` |
| retries | 6, exponential backoff + jitter |
| seed | 711 |

## Outputs

- `Data/labels/labels_weimar.csv`, `Data/labels/labels_frg.csv` — one row per speech:
  `session_id, speech_index, era, date, speaker_name, role, word_count, truncated, label,
  code`. Both gitignored.

## Validation (Step 8, agreement-style)

Per-era counts, `ERR` check, `Other`-rate, truncation share, and the per-category era mix
(a first look at the between-category shift RQ#1 quantifies). A spike in `Other` or any `ERR`
rows is the signal to investigate before spending downstream effort. The deeper agreement
check (human–model κ on a gold set) is Notebook 09, by design.

### Run result (2026-06-12)

Full run completed clean: **64,483 labeled, 0 failures**, ~49 min wall (Weimar 16:41 @ 22/s,
FRG 32:02 @ 22/s). `Other` = 8.2% (Weimar) / 4.6% (FRG); truncated = 53% / 40%.

**Era mix is historically coherent** (a strong sanity signal), with drift in the expected
directions: FIS 18.7→13.8 and GOV 15.8→11.9 and SEC 3.3→1.3 *down* (Weimar reparations/
constitution-building/internal-instability fade); LAB 17.4→21.2, INF 3.4→8.6, ECO 7.3→10.6,
MIL 2.8→5.1 *up* (FRG welfare state, reconstruction, Wirtschaftswunder, rearmament). AGR and
INT ≈ flat.

**Spot-check (8 random/era):** labels track content well. One clear miss surfaced — a 1961
*Fernsehstreit* speech (the unconstitutional government-TV experiment) → `OTH` instead of
EDU/GOV, because it is framed procedurally/sarcastically (complaint about approving a funding
*Leertitel*). The failure mode is "substantive topic in procedural wrapping."

**`OTH` audit (12 random/era, deeper read):** `OTH` is a **clean catch-all**, not a dumping
ground. OTH speeches are 2–3× shorter than typical (median 164w/157w vs corpus 565w/361w; even
OTH p90 sits below the corpus median), and all 24 read were genuine procedure/personal:
Geschäftsordnung disputes, quorum challenges, refer-back-to-committee motions, chair
vote-calling, redaktionelle Änderungen, personal rebuttals/attacks. Notably, several *mention*
real policy items (Entwaffnungsgesetz, ERP-Wirtschaftsplan, Umsatzsteuer, Kriegsopferfragen)
but only as procedural objects — the model correctly labeled by communicative *function*, not
keyword (the opposite of the year-prior failure mode we guarded against). **Decision: do not
tighten the OTH rule** — that would risk pulling genuine procedural turns into substantive
categories (the worse error, inflating policy counts). The Fernsehstreit-type inverse error
(0/24 here) is rare, within the consistent-judgment tolerance, and Notebook 09 will quantify the
residual. (Audit dumped to `Data/eval/oth_audit.txt`, gitignored.)

## What comes next

Notebook 06 — `06_inperiod_baseline.ipynb`: logistic regression on the frozen Weimar TF-IDF × these Weimar
labels, 80/20 stratified-by-year holdout, headline F1-macro (the in-period floor).