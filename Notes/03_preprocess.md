# Notebook 03 — Preprocessing Notes

> **Status: COMPLETE** (2026-06-11). Notebook run end-to-end; final numbers
> (92,004 features, 86% cross-era overlap, 48 curated stopwords) recorded below.

## What this stage does

Turns the two per-speech CSVs from Notebook 02 into model-ready features:

1. **Lemmatize** `raw_text` for both eras (GerParCor's own annotations are
   session-level, not per-speech, so we re-process).
2. **Stopword + procedural-list removal** (German stopwords + a Weimar/FRG
   parliamentary-procedural list).
3. **TF-IDF vectorizer fit on Weimar only**, frozen and reused for FRG — this is
   the load-bearing design choice: fitting on FRG's own vocabulary would defeat the
   temporal-extrapolation experiment.

Input: `Data/speeches/speeches_weimar.csv` (22,230), `Data/speeches/speeches_frg.csv` (42,450).
Output (planned): lemmatized text column per speech, a persisted
`vectorizer.joblib` (Weimar-fit), and the two transformed TF-IDF matrices reused by
Block 1 (LDA/KMeans) and Block 2 (LR/XGBoost).

## Lemmatizer decision: spaCy `de_core_news_md` (deviation from the plan)

The plan (§Methods, §Reproducibility) pinned **UDPipe** (`german-hdt-ud-2.5-191206`).
A four-way smoke test on identical Weimar + FRG speeches reversed that choice:
**we use spaCy `de_core_news_md` instead.** UDPipe is the weakest of the
model-based options *for this corpus*, on the quality axis that matters most here.

### The smoke test (same speeches, same targets)

Quality on diagnostic tokens (`=` means lemma unchanged from surface form):

| Token | UDPipe | spaCy md | stanza | Snowball |
|---|---|---|---|---|
| `Sozialdemokraten` | **`Demokrat`** (drops *Sozial*) | `Sozialdemokrat` ✓ | `Sozialdemokrat` ✓ | `sozialdemokrat` |
| `Geschäftsordnung` | **`Ordnung`** (drops *Geschäft*) | `Geschäftsordnung` ✓ | `Geschäftsordnung` ✓ | `geschaftsordn` |
| `Notverordnungsrecht` | =, POS=ADJ | =, POS=VERB | =, POS=NOUN | `notverordnungsrecht` |
| `Wirtschaftswunder` | =, NOUN | =, NOUN | =, PROPN | `wirtschaftswund` |
| `aufgehoben` | `aufheben`, ADJ | `aufheben`, VERB | `aufheben`, ADJ | `aufgehob` |
| `Vizepräsidenten` | `Vizepräsident` ✓ | `Vizepräsident` ✓ | `Vizepräsident` ✓ | `vizeprasident` (ü lost) |

Throughput (single-thread, full 64,680 speeches):

| Tool | ms/speech | Full run | POS tags | Notes |
|---|---|---|---|---|
| Snowball stem | 5.5 | **~6 min** | none | truncates to non-words; strips umlauts |
| **spaCy md** | 94 | **~100 min** | yes | `nlp.pipe` batches; `n_process` parallelizes |
| UDPipe | 749 | ~13.5 h | yes | erratic compound-prefix stripping |
| stanza | 2172 | ~39 h (CPU) | yes | best quality, impractical without GPU |

### Why spaCy wins

- **Keeps compound nouns intact.** UDPipe erratically strips compound prefixes
  (`Sozialdemokraten→Demokrat`, `Geschäftsordnung→Ordnung`). That is *actively
  harmful* here: this is a **vocabulary-drift study**, and those compounds are
  exactly the distinctive political vocabulary we want to measure. spaCy and stanza
  preserve them.
- **8× faster than UDPipe** (~100 min vs ~13.5 h single-thread), and parallelizes
  via `nlp.pipe(n_process=…)`.
- **stanza** matches spaCy's quality but is ~39 h on CPU — impractical without a GPU.
- **Snowball** is fast but produces non-word stems (`wirtschaftswund`,
  `geschaftsordn`) and strips umlauts — bad for RQ#8's interpretable LR
  coefficients, where features must be readable words.

### Cost of the deviation

One reproducibility line changes: pin `spacy==3.8.x` + `de_core_news_md==3.8.0`
(versioned, content-hashable) in place of the UDPipe model SHA. The plan's
"~45 min" preprocessing estimate was also wrong by ~16× for UDPipe; spaCy's
~100 min single-thread (less parallelized) is the corrected figure.

## Old German / alte Rechtschreibung handling

Both eras are **post-1901-reform** orthography, so the text is not deeply archaic
(no `Thür`/`Cultur`/`-iren` verbs). The "old" signal is almost entirely **pre-1996
`ß`-usage** (`daß`, `muß`, `Beschluß`, `Kongreß`) plus a few `ph`-words
(`Photographie`, `Telephon`).

Probe of spaCy on exactly these forms (in sentence context):

- **Old-spelling verb inflection collapses correctly:** `muß`/`mußte`→`müssen`,
  `gefaßt`→`fassen`, `ließ`→`lassen`. The morphological guesser generalizes past
  the spelling.
- **Old-spelling nouns/adverbs are NOT normalized:** `Beschluß`, `Einfluß`,
  `Kongreß`, `Ausschuß`, `Schluß` keep `ß` (not `ss`); `Photographie`/`Telephon`
  keep `ph`. The surface form becomes the lemma.

**Why this is fine for this project:** both the training era and the test era are
pre-1996, so old orthography is a **constant across the extrapolation boundary, not
a confound**. `Beschluß` is in the Weimar-fit vocabulary *and* in FRG speeches — the
feature matches across the 16-year gap; there is no orthography-driven train/test
vocabulary split. The genuine era-correlated confound is Weimar **Fraktur OCR
noise** (a data property, identical under any lemmatizer), not orthography.

**The one scenario where it would bite:** extending the test era past 1996 (modern
Bundestag) would make `Beschluß`(old) vs `Beschluss`(new) a real vocabulary split,
which would then need a `ß→ss` / `ph→f` normalization pass. The 1919–1969 design is
fixed and will not be extended to recent data, so **no orthography normalization is
applied** — it is unnecessary here and risks over-merging. (A prototype toggle was
built and then removed once the scope was confirmed fixed.)

## Upstream effects of the switch (UDPipe → spaCy)

Lemmas feed: stopwords → TF-IDF (Weimar-fit, frozen) → Block 1 + Block 2 + all
evaluation. Consequences:

1. **Feature vocabulary shifts toward intact compounds** — more specific, slightly
   sparser features; better for a vocabulary-drift study. A few rare compounds may
   fall below `min_df=10`.
2. **POS filtering keeps a different token set** — spaCy's UD tagset ≠ UDPipe's
   MorphoDiTa tags. Because spaCy occasionally mis-tags a content compound
   (`Notverordnungsrecht→VERB`), the keep-set is **NOUN + PROPN + ADJ + VERB**, not
   nouns-only, to avoid dropping content words.
3. **Different OOV behavior on Fraktur-garbled tokens** — junk is rare and `min_df`
   filters it.
4. **Reproducibility pin changes** — `spacy` + `de_core_news_md` versions replace
   the UDPipe model SHA. Deterministic given the fixed model.
5. **Cross-era consistency preserved** — same model on both eras; systematic quirks
   cancel to first order in the extrapolation-gap measurement. No design change.
6. **8× faster** — iteration speed only.

Net: upstream-safe; improves feature quality without altering the experiment.

## Final parameters

- Seed 711 everywhere.
- Lemmas lowercased; keep POS ∈ {NOUN, PROPN, ADJ, VERB}; min token length 3.
- Stopwords: spaCy German list + Weimar/FRG procedural list.
- TF-IDF: `ngram_range=(1,2)`, `min_df=10`, **no `max_df`** (the parameter was removed from
  the notebook entirely — confirmed unnecessary; rationale kept below), fit on **Weimar only**.
- Orthography normalization: **none** — not needed for the fixed pre-1996 design
  (justified above).

### Deviation: `max_df` cap disabled (plan said 0.5)

The plan (§Block 2) specified `max_df=0.5`. We disabled the hard high-frequency cap
(`max_df=1.0`), and — after the diagnostic confirmed it was unnecessary — removed the
`max_df` parameter from the notebook entirely, curating the stopword list iteratively
instead. Reasons:

- **TF-IDF already down-weights ubiquitous words softly** via IDF (a term in ~50% of
  docs gets IDF ≈ 1.7 vs ≈ 4.9 for a ~1%-doc term), so a hard delete is redundant and
  blunter than needed.
- **A 0.5 cut risks deleting meaningful frequent words** (e.g. `deutschland`, `volk`,
  `recht`) with no human in the loop. Soft down-weighting keeps them at lower weight —
  the behavior we actually want.
- **Better for RQ#8 interpretability**: we can defend exactly which terms were removed
  (an explicit, documented stopword list) rather than pointing at a magic threshold.

Control surface: the notebook's **Step 8 document-frequency diagnostic** ranks
unigram features by share-of-speeches per era and flags those with `df_share ≥ 0.5`
(what the old cap would have dropped). The loop is: run → read the diagnostic → move
genuinely content-free ubiquitous terms into `EXTRA_STOP` (Step 2) → keep meaningful
ones → re-run Steps 4→8. Stopword additions made this way are logged below.

If LDA (Notebook 07, Block 1) later shows junk topics from ultra-frequent tokens, that is
handled there with gensim `filter_extremes(no_above=…)`, not by reinstating a TF-IDF
cap.

## Pipeline architecture: lemmatize once, filter cheaply

Stopword removal is **decoupled from lemmatization** so curation does not cost a
re-run. Cell order (deliberate): lemmatization comes **first**, the stopword
definition **immediately below it**, then filtering:

- **Step 2 (≈50 min, run once)** produces *raw* lemmas (POS-filtered, lowercased, no
  stopwords removed) and saves `speeches_{era}_lemmas.csv`.
- **Step 3** defines `STOP = spaCy ∪ PROCEDURAL ∪ EXTRA_STOP` (the curation surface).
- **Step 4 (seconds)** reloads the raw lemmas, applies `STOP`, drops empties → `lemmas_clean`.

So a curation pass = edit `EXTRA_STOP`, then **run from Step 3 (stopwords) down to
Step 8** — a contiguous block that rebuilds `STOP`, re-filters, and re-diagnoses while
the expensive Step 2 lemmatization sits above it and is skipped. (The stopword cell was
deliberately placed *below* lemmatization for exactly this: with it above, a "run from
here down" would re-trigger the 50-min pass, and avoiding that required an error-prone
non-contiguous run that skipped the `STOP` rebuild — which silently dropped a batch
once. `STOP` is built in Step 3, so Step 3 must be re-run for `EXTRA_STOP` edits to apply.)

## First run + curation batch 1

First full run (stopwording still inside lemmatization at that point): Weimar 24.8 min
+ FRG 26.9 min ≈ **52 min**; 0 empty-lemma rows; **116,097** TF-IDF features;
**81.5%** of Weimar features also seen in FRG. Top terms were historically coherent and
already showed the rupture (`reich/mark/arbeiter/sozialdemokrat` vs
`spd/bund/grundgesetz/bundesrat`), confirming the spaCy choice (`sozialdemokrat`
survived intact, which UDPipe would have stripped to `demokrat`).

The Step 8 diagnostic showed the high-DF region is **era-invariant** (the same light
verbs at similar `df_share` in both eras, e.g. `sagen` 0.481/0.492) — so removing it is
symmetric and does not bias the extrapolation gap. Only **6** Weimar terms crossed
`df_share ≥ 0.5`, and one was `deutsch` (0.552) — which a `max_df=0.5` cut would have
wrongly deleted, vindicating the cap-off decision.

`EXTRA_STOP` batch 1 (originally 29 terms):
- **Title:** `dr.` — kept. (`ver`, `lich` were also in batch 1 as OCR line-wrap orphans, but
  were **removed** once Notebook 02's line-wrap repair fixed those splits at the source; the
  next Step 8 diagnostic will confirm they no longer rank high.)
- **Content-free light verbs:** `stellen, stehen, geben, nehmen, lassen, sagen,
  bringen, wissen, halten, liegen, sprechen, sehen, glauben, handeln, finden, führen,
  bleiben, bestehen, schaffen, erklären, feststellen, hinweisen`
- **Generic shell nouns/adj:** `ding, weise, seite, letzter`
- **Deliberately kept** (more contentful): `fall, art, möglichkeit, lage`, plus all
  real-signal terms (`deutsch, deutschland, reich, regierung, partei, gesetz, land,
  grund, volk, sozialdemokrat, politisch, interesse, meinung, auffassung, problem`).

**Re-run after Notebook 02's line-wrap repair + batch-1 stopwords:** vocabulary
116,097 → **97,906** features; cross-era overlap 81.5% → **86.7%**; only **2** Weimar terms
≥ 0.5 df_share (`anderer` 0.555, `deutsch` 0.546). Batch-1 light verbs and `ver`/`lich` are
gone from the top of the diagnostic, confirming both the repair and batch 1 worked.

**Batch-2 (21 terms, applied)** — surfaced once batch 1 cleared the top (era-invariant,
content-free): `anderer` (the new #1, generic "other"), abbreviation artifacts `nr.`/`abs.`
(like `dr.`), `verehrt` (greeting lemma slipping past `verehrte`), a second tier of generic
light verbs (`annehmen, brauchen, geschehen, heißen, zeigen, eintreten, gehören, zustimmen,
tragen`), and generic adjectives/shell-nouns (`neu, allgemein, einzeln, besonderer, sache,
weg, stelle, tatsache`). Content terms stay (`deutsch, reich, regierung, partei, gesetz,
volk, sozialdemokrat, kommunist, politisch, gebiet, arbeit, problem, grundgesetz, bund`).
`EXTRA_STOP` is now 48 terms. **Confirmed applied:** vocabulary 97,906 → **92,004**;
all 21 batch-2 terms gone from the diagnostic; only **1** Weimar term ≥ 0.5 (`deutsch`
0.546); cross-era overlap 86.0%. Top-by-mass lists are now content-dominated and show
the era drift cleanly (Weimar `mark/arbeiter/sozialdemokrat/reich/landwirtschaft` vs FRG
`spd/bund/grundgesetz/europäisch/haushalt`).

**Curation stopped at batch 2** (diminishing returns). Remaining high-DF terms
(`verlangen, setzen, bekommen, gewiß, ausführung, standpunkt, klein, alt`, df_share
0.24–0.31) are moderate, partly content-bearing, and handled downstream by IDF +
`min_df` + LDA frequency filtering. An optional batch 3 was identified but not applied,
to avoid over-pruning real signal.

## Environment note (Python 3.14)

Smoke-tested on Python 3.14.5 / Windows: `spacy 3.8.13`, `de_core_news_md` load OK;
`ufal.udpipe`, `stanza` (+ `torch 2.12.0+cpu`), and `nltk` all install and import
too. spaCy is the chosen path.

## What comes next

Notebook 04 (`04_taxonomy.ipynb`): commit the taxonomy (still open —
induced-from-Weimar vs translated-1905 vs CAP-21), then run Gemini Flash on the
Weimar lemma/text speeches for in-period labels.