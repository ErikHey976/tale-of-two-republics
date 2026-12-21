# Notebook 04 — Taxonomy induction Notes

> **Status: COMPLETE 2026-06-11** (gemini-2.5-pro, actual cost **€1.33**: 5 induction runs +
> 1 synthesis + smoke test). Induction → consensus → documented author split → 3-letter codes
> → frozen to `Data/taxonomy/taxonomy_codebook.json` (12 categories). **Step 8 validation gate passed**
> (30 hand-read speeches: every speech had a clean home, the Agriculture/Infrastructure split
> caught real content — housing, traffic, construction, food relief — and `Other` absorbed only
> procedural/personal fragments). Notebook: `Notebooks/04_taxonomy.ipynb`.

## What this stage does

Produces the **topic codebook** the project labels against: ~10 abstract policy
categories, **induced by Gemini 2.5 Pro from a both-era sample**, then frozen. It is the
"commit to a taxonomy before Notebook 06" gate the plan calls for.

## Why induce (and not a fixed schema)

Three options were on the table:
- **Translated 1905 Canadian schema** — dropped. No reason to force a Canadian-designed
  10-class schema onto German policy space; it fits Weimar/FRG awkwardly.
- **CAP-21 cross-national codebook** — scientifically grounded and transferable, but 21
  classes are (a) hard to evaluate with a 500-item gold set (~24/class), (b) vaguely
  bounded (CAP human inter-coder reliability is only ~70–80%), and (c) several classes
  are near-empty in German parliamentary debate.
- **Induced from our data** — chosen. Empirically grounded, the supervisor's demonstrated
  method, and a substantive contribution ("here is what these parliaments debated"). We
  cross-walk the result to CAP codes in the appendix for defensibility without committing
  to CAP's 21 classes.

## The two failure modes the design must avoid

The taxonomy is a **fixed, era-neutral measurement instrument**. If the *schema* itself
is era-bound, "classifier failure" gets confounded with "schema mismatch," destroying the
extrapolation measurement. Two ways that happens:

1. **Era-specific naming.** `Reichswehr` instead of `Military`, `Hyperinflation` instead
   of `Monetary policy`. FRG speeches then have no clean home. → avoided by the prompt's
   **abstraction guardrail** (forbid period-specific entity names; categories must be
   equally usable for a 1923 and a 1960 speech). Small K (~10) also self-corrects: with
   only ~10 categories over the whole corpus there is no room for "Hyperinflation" — it
   necessarily folds into "Economy & Finance."
2. **Coverage gap.** Inducing from **Weimar only** would miss topics that are minor in
   Weimar but major in FRG (European integration, Westbindung/NATO, rearmament,
   Wirtschaftswunder) → those FRG speeches land in `Other` or get mismapped. → avoided by
   **inducing from BOTH eras**, so the schema covers what either era debated.

Drift should surface as **within-category vocabulary change** (`Reichswehr`→`Bundeswehr`
inside "Military") and **between-category mix shift** — RQ#1 — not as schema breakage.

## taxonomy-K ≠ LDA-K (a deliberate non-conflation)

The taxonomy count (~10) is a *semantic* choice, fixed by meaning + evaluation budget. It
is **not** set by LDA/KMeans. The Block-1 K-sweep ({10,15,20,25,30,40}, NPMI coherence)
finds *statistical* clusters that are then **mapped onto** the taxonomy via each cluster's
modal Gemini label (many clusters → one category). LDA may optionally be eyeballed as a
discovery aid, but it does not define the schema.

## Sampling — 50/50 era, year-equalized within era

- **50/50 Weimar/FRG** so neither era dominates the induced categories (a flat draw is
  ~⅓/⅔ by speech count).
- **Equal speeches per year** within each era (Weimar ~18/yr × 14 yrs, FRG ~12/yr × 21
  yrs → 250 each, 500 total). Induction discovers *what categories exist* (breadth), so we
  deliberately **down-weight speech-heavy crisis years** (Weimar 1923 inflation had 1,660
  speeches, 1932 only 286; FRG 1950s rearmament years are session-heavy). Equal-per-year
  ensures the full temporal span — and its full topic range — is represented. Thin/partial
  years (Weimar 1919 starts Feb, 1932 ends Sept; FRG 1949 starts Sept) all clear their
  quota here, so the shortfall-redistribution safety net never triggers.
- **This is induction-only sampling.** The later labeling step runs on *all* ~64k speeches
  at their natural frequency — different goal, different sampling. Mixing the two up would
  be a mistake.
- Each speech is truncated to the **first 200 words** (the opening states the subject),
  keeping the 500-speech prompt at ~162k tokens — comfortable in Pro's 1M context.

## Prompt and output

- **8–12 categories** ("about 10," Gemini chooses within the range) + exactly one `Other`.
- Categories must be **mutually exclusive, collectively exhaustive**, abstract, era-neutral.
- Output is a **codebook, not a bare list**: each category returns `name` + one-sentence
  `scope` + 2–3 `examples_weimar` + 2–3 `examples_frg`. The scope/examples pin the
  abstraction level and become the rubric for the per-speech labeling prompt; a list of
  names alone would leave boundaries undefined and make labeling noisy.

## Robustness via resampling + consensus synthesis (not "pick the best run")

Induction is run **N_RUNS=5 times, each over a *different* both-era sample** (`seed = SEED
+ i`). This is deliberate: re-rolling the *same* prompt at temperature would only test
*decoder* randomness; resampling tests the question that actually matters — **does the
taxonomy depend on *which* speeches were drawn?** If the same ~10 categories emerge across
different samples, that is real evidence they are inherent to the corpus, not a seed
artifact.

Because varied samples produce more variation, we do **not select a single "best" run** —
the runs are noisy measurements of one underlying taxonomy. Instead, a **meta-synthesis
call** (Step 6.5, Pro at low `SYNTH_TEMP=0.2`) reads all 5 codebooks and reconciles them:
keep categories that recur (merging synonyms like "Military & Defense" ≈ "Defense & Armed
Forces"), drop one-off idiosyncrasies *unless* substantively important, and re-impose the
abstraction / MECE / `Other` constraints. The **consensus** codebook is what gets reviewed
and **frozen** (`Data/taxonomy/taxonomy_codebook.json`); that exact file drives all 64k labeling
calls. Induction is a one-time design step — never re-run per labeling pass.

*Why stop at 5:* cost is negligible at any N (~$0.24/run, so 5 ≈ $1.25 incl. synthesis),
but information saturates fast — for ~10 *distinct* policy domains the major categories
recur in essentially every run; variation is only at the margins, which 5 runs resolve.
The higher-leverage check on correctness is the Step 8 validation gate, not more runs.
A consensus risk to watch: lowest-common-denominator mush — the synthesis prompt is told
to keep substantively important categories even at low recurrence to counter this.

## Validation gate (before spending the labeling budget)

Step 8 prints ~30 speeches/era to hand-read against the frozen codebook: does each have a
clean home? Is `Other` overused? If a recurring topic has no category, revise before the
full labeling run.

## Why both-era induction is not "cheating"

The taxonomy is the **evaluation rubric, not a model parameter**. Blocks 1 (LDA/KMeans)
and 2 (LR/XGBoost) still *train* only on Weimar; the frozen Weimar TF-IDF vectorizer is
untouched. A shared label space is the **control** that makes cross-era comparison
possible at all — with different per-era schemas you could not measure drift. Defining a
schema both eras can be coded into leaks no training signal. (The purist Weimar-only
alternative is *more* biased here, via the coverage gap.)

## Induction result + author curation (2026-06-11)

**Stability was high.** The 5 resampled runs returned 10, 11, 12, 11, 11 categories. Five
categories appeared in **all 5** runs (Military & Defense, International Relations &
Treaties, Government & Constitution, Labor & Social Policy, Justice & Legal System); several
more in 4/5. **No era-specific names leaked** (all abstract — the guardrail held). The
variation was confined to expected margins: the Economy↔Monetary split (4/5 keep separate),
Agriculture as standalone (3/5), Internal Security as standalone (4/5), Education naming,
and a one-off "Parliamentary & Administrative Affairs" (Run 1 only).

**Consensus (Step 6.5) returned 10 categories** but **over-merged**: it folded Agriculture
*and* Infrastructure/Transport into one broad "Economic & Structural Policy" bucket
(industry + agriculture + trade + transport + housing + energy).

**Author curation → 12 categories (documented, transparent).** We split that merged category
back into **Economic Policy & Trade**, **Agriculture & Food**, and **Infrastructure &
Transport**. This is an explicit *author* decision, not a re-prompt of the model:
Infrastructure recurred standalone in **4/5** induction runs (merging a 4/5 category
contradicts the model's own majority) and Agriculture in **3/5**, and both carry the most
era-distinct vocabularies in the corpus (Weimar Osthilfe/Reichsbahn vs FRG Grüner
Plan/Bundesbahn) — burying them would obscure the within-category drift that is RQ#1. The
other 9 categories are kept **verbatim from Gemini** (scope + examples). The raw 5 runs and
the pure 10-category consensus remain on record in the notebook, so provenance is fully
transparent — we did *not* nudge the prompt to manufacture the split.

**Provenance statement for the paper:** *"The taxonomy was induced by Gemini 2.5 Pro (five
resampled both-era runs reconciled into a consensus). The authors then split Agriculture &
Food and Infrastructure & Transport out of the consensus's merged economic category —
Infrastructure recurred as a standalone category in 4 of 5 induction runs, and both domains
carry era-distinct vocabularies central to the drift analysis."*

**Final 12 categories** (each carries a stable 3-letter `code` in the codebook):

| code | category | code | category |
|---|---|---|---|
| GOV | Government & Constitution | INT | International Relations & Treaties |
| FIS | Fiscal & Monetary Policy | MIL | Military & Defense |
| ECO | Economic Policy & Trade | SEC | Internal Security & Public Order |
| AGR | Agriculture & Food | JUS | Justice & Legal System |
| INF | Infrastructure & Transport | EDU | Education & Culture |
| LAB | Labor & Social Policy | OTH | Other |

**Codes vs Gemini output (deliberate split):** the `code` is for downstream convenience
(CSVs, confusion matrices, plots, stable identity). It is **not** what Gemini emits — during
labeling Gemini returns the category **name** via a constrained `response_schema` *enum*
(semantic labels classify better than opaque codes; the enum guarantees a valid label with
zero parse drift), and we map name → code in post-processing. The bulk-labeling output-token
saving from codes would be a rounding error, so there is no reason to trade away accuracy.

> Minor boundary noted for label spot-checks: the consensus places **reparations** under
> Fiscal & Monetary, though it is also a foreign-policy theme — fine if applied consistently.

## Parameters

| Param | Value |
|---|---|
| `N_PER_ERA` | 250 (500 total, 50/50) |
| `MAX_WORDS` | 200 (truncation for the prompt) |
| `MIN_CAT` / `MAX_CAT` | 8 / 12 |
| `MODEL` | `gemini-2.5-pro` (induction quality; bulk labeling later uses Flash) |
| `TEMP` / `N_RUNS` | 0.7 / 5 (each run a **different** sample, `seed = SEED + i`) |
| `SYNTH_TEMP` | 0.2 (consensus merge — faithful, not creative) |
| prompt size | ~162k tokens/run |
| **actual cost** | **€1.33** (5 induction runs + 1 synthesis + smoke test) |
| seed | 711 |

## Outputs

- `Data/taxonomy/taxonomy_codebook.json` — frozen **consensus** taxonomy (the rubric).
- `Data/taxonomy/taxonomy_induction_samples.csv` — the 5 per-run samples (with `run` id) (reproducibility).

## What comes next

Notebook 05 labeling proper: per-speech classification of all ~64k speeches against the frozen
codebook (Gemini Flash, async/resumable), yielding in-period Weimar labels and native FRG
labels — the targets for Block 2 and the cluster→category mapping for Block 1.
