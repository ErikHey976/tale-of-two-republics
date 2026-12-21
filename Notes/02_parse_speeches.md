# Notebook 02 — Speech Parser Notes

## What this stage does

Splits each session-level `.txt` from Notebook 01 into individual **speeches**: detect
speaker-turn headers, classify the speaker role, clean OCR/layout noise from the body,
and apply the project filters (drop chair turns; drop speeches under 100 words; drop
exact-duplicate texts).

Output (one row per speech, columns
`session_id, date, era, speech_index, speaker_name, role, word_count, raw_text`):
- `Data/speeches/speeches_weimar.csv` — **22,230 speeches** from 1,325 sessions
- `Data/speeches/speeches_frg.csv` — **42,450 speeches** from 1,122 sessions
- Combined ~**64,680** speeches

Code:
- `Notebooks/02_parse_speeches.ipynb` — **self-contained** (no external module): the parser
  logic (Weimar detection, body cleaning, FRG parser, unified `parse_file`) is inlined as
  notebook cells, followed by driver cells that parse both eras, print validation stats,
  hand-read samples, write the CSVs, and assert the output is well-formed. Executes clean
  end-to-end (verified via `nbconvert --execute`).

> Development note: the logic was first built and validated as a standalone module
> (`parse_speeches.py`) driven from a CLI for fast full-corpus stats runs, then inlined into
> the notebook as the final deliverable. The CLI module is no longer kept in the repo.

## The two eras need two different parsers

The transcripts are structurally different, so there is almost no shared splitting logic —
only the downstream role filter, the 100-word cut, and the output schema are common.

| | Weimar Reichstag | FRG Bundestag |
|---|---|---|
| Layout | **line-anchored** (newlines at paragraph/column boundaries) | **one inline blob** (few newlines) |
| Header position | line *prefix*; speech body may continue on the same line | inline, mid-stream |
| Text quality | Fraktur OCR noise (garbled tags, `:`→`rr`, marginal junk, broken words) | clean UTF-8, no Fraktur |
| Front matter | per-session ToC with dot-leaders | `Inhalt:` ToC block |
| In-body noise | page headers, `(Speaker.)` continuation markers, interjections | per-page running header, interjections |

Per the agreed plan, **Weimar was built and fully validated first** (it is the training era
and the harder OCR case), then the FRG branch was added.

## Weimar parser

### Header grammars (three, across 1919–1932)

Speaker turns begin a line as a prefix. Three distinct grammars were found:

1. **Leading role** — `Präsident Löbe:`, `Vizepräsident von Kardorff:`, `Reichsminister des
   Innern Dr. Preuß:`, bare `Präsident:`.
2. **Leading `Abg.`** (1919 Nationalversammlung style) — `Abg. Dr. Beyerle:`,
   `Abg. Koch (Cassel):`, plus `Vorsitzender:`, `Berichterstatter Dr. Spahn:`.
3. **Trailing role** — `v. Graefe (Mecklenburg) (DNVP), Abgeordneter:`,
   `Wegmann (Z), Abgeordneter, Berichterstatter:`, female form `Nemitz, Abgeordnete:`,
   and ministerial `Dr. Köhler, Reichsminister der Finanzen:`.

ToC lines mimic headers but carry dot-leaders / `1...1...` page references and are rejected.

### Role classification

`chair` (Präsident / Vizepräsident / Schriftführer / Vorsitzender), `minister`
(Reichskanzler / Reichsminister / Staatssekretär / … in either leading or trailing form),
`deputy` (everything else that speaks: Abgeordneter, Berichterstatter, Interpellant). Only
chair turns are filtered; minister vs deputy is kept for the Gemini prompt's role field.

### Issues found and how they were fixed

- **First guess was wrong (end-of-line colon).** Most headers are a *prefix* with the
  speech continuing on the same line (`Stoecker (L?), Abgeordneter: Der Reichstag …`), so
  an end-of-line-colon anchor missed them. Switched to prefix matching with role/party
  cues, which also naturally excludes sentence-fragment false positives like
  `Er schreibt dort:` / `Wir treten in die Tagesordnung ein:`.
- **1919 era was almost entirely missed.** The Nationalversammlung uses the leading-`Abg.`
  grammar; adding it (plus `Vorsitzender`/`Berichterstatter`) recovered early-Weimar speeches.
- **Trailing-form ministers were dropped — the biggest single defect.** In budget/Etat
  sessions the keynote is `Dr. Köhler, Reichsminister der Finanzen:` — a trailing role with
  a *portfolio qualifier* (`der Finanzen`, `des Auswärtigen`, `im Reichsjustizministerium`).
  The original trailing pattern required the colon immediately after the role word, so these
  failed and entire ministerial keynotes were lost (e.g. Köhler's 11,696-word 1928 budget
  speech). Fixed by allowing a bounded qualifier and classifying trailing ministerial roles
  as `minister`. Minister count rose 260 → 1,480.
- **Colon OCR'd as `rr`** (Fraktur confusion). `Vizepräsident Hautzmann rr Das Wort …`
  silently merged the chair turn into the previous speech (~1.1% of role-headers). Handled
  with (a) a scoped `rr`→`:` repair in header position, and (b) a stock-phrase chair
  fallback: a chair role word followed by a canonical opener (`Das Wort hat`, `Die Sitzung
  ist`, `Ich eröffne`, …) is a chair turn regardless of colon garble (catches the
  name-glued variant `Rietzerr Das Wort`).
- **Marginal column tags glued to line starts** (`(LI Vizepräsident Riester:`,
  `O) Vizepräsident Dittmann.`, `ll Präsident Löbe:`) blocked the `^` anchor. A leading-junk
  stripper removes one such tag before detection. These three fixes cut the chair-phrase
  "leak" metric (a chair sentence bleeding into a deputy speech) from 4.1% → 2.1%; the
  residual ~2% is partly *legitimate* (deputies do quote "Das Wort hat der Herr Kollege …").
- **Body cleaning:** rejoin hyphenated word-breaks (`Straf-⏎verfahren`), **rejoin
  non-hyphenated OCR line-wrap splits** (see next section), drop standalone and inline
  page-break continuation markers (`(Dingeldey (DVP), Abgeordneter.)`), running page headers,
  stray marginal tags, and leaked page numbers; collapse whitespace.

## FRG parser

### Approach

FRG sofaStrings are one inline blob, so the parser strips the front `Inhalt:` ToC, then
segments on inline header regex matches (`finditer`), with overlap resolution left-to-right.

Header forms:
- chair — `Präsident D. Dr. Gerstenmaier:`, `Vizepräsident Dr. Jaeger:`
- minister — `Etzel, Bundesminister der Finanzen:`, `Erhard, Bundeskanzler:`
- deputy — `Schoettle (SPD):`, `Dr. Vogel (CDU/CSU):`, two-paren `Lenz (Trossingen) (FDP):`

ToC rows have **no colon** (`Schoettle (SPD) … 2909 D`), so they cannot become false
headers even if the ToC strip is imperfect.

### Issues found and how they were fixed

- **`strip_toc` discarded whole transcripts — the worst FRG bug.** It keyed on
  "Stenographischer Bericht", but in some sessions that string appears only in an *end*
  appendix (Anlagen), so the marker matched near the file end and the entire transcript was
  thrown away (an 882 KB session → 0 speeches). Rewritten to anchor on the **session-opening
  phrase** (`Die Sitzung ist eröffnet`, `Beginn: 9.00`, `durch den Präsidenten … eröffnet`,
  `Ich eröffne die N. Sitzung`), which reliably sits at the top. This also drops the front
  ToC.
- **Deputy headers with a space before the colon** (`Jahn (SPD) :`) were missed because the
  pattern required `):` adjacency. Early years wrote `(SPD):`, later years `(SPD) :` — so
  deputy counts *collapsed to ~2 from 1962 on* until `\s*:` was allowed. This was the most
  misleading symptom (it looked like ministers had taken over parliament).
- **Government-minister name grabbed leftward** (`Finanzen zu einer Schlußbemerkung, Etzel,
  Bundesminister der`) because the name part allowed arbitrary preceding text. Tightened the
  name to `[Dr.] [von] Surname` immediately before `, Bundesminister…`.
- **Per-page running header** `Deutscher Bundestag — 3. Wahlperiode — 53. Sitzung. Bonn, …
  1958` repeats ~once per page inside the body. First pattern required "Wahlperiode", but
  1. Wahlperiode (1949) sessions omit it (`Deutscher Bundestag — 8. Sitzung. Bonn, …`), and
  OCR garbles "Sitzung"/"Bonn" (`Sitzurig`, `Setzung`, `Donn`, `Bann`). Final pattern
  anchors on the trailing `Month YYYY`, leaving 0.14% residue.
- **Stray leading colon** in some bodies (`: Herr Präsident!`) when the header had a space
  before the colon; fixed by stripping an optional leading `\s*:\s*` per speech.
- **Body cleaning:** remove the running page header and stage-direction interjections
  (parentheticals beginning `Beifall`, `Heiterkeit`, `Zuruf`, `Unruhe`, …, which keeps real
  parens like `(SPD)` / `(Drucksache 706)`), strip leaked page numbers, collapse whitespace.

## OCR line-wrap repair (non-hyphenated splits) — Weimar only

Fraktur OCR frequently **drops the Silbentrennung hyphen**, so a word wrapped across two
lines arrives as two fragments joined by a newline: `Vize⏎präsidenten`, `be⏎stehenden`,
`Han⏎delsvertrag`. The hyphenated case (`Straf-⏎verfahren`) was already rejoined; this is the
non-hyphenated case, which shreds exactly the policy compounds the classifier needs
(`Handelsvertrag`, `Abkommen`, `Anerkennung`, `Reichsverfassung`).

**Why in Notebook 02, not 03:** the line-break information — *which* spaces are newline-joins
— exists only before `clean_body` joins lines. After joining, `"Vize präsidenten"` (a split)
is indistinguishable from `"der Wahl"` (a real space). Repairing in 02 restricts candidates to
line-break-adjacent pairs, where splits actually occur, keeping false positives low.

**Method — corpus self-dictionary rejoin.** For each non-hyphen line break where the next line
starts lowercase, join `a`+`b` iff the concatenation is an established corpus word
(`WEIMAR_DICT[a+b] ≥ MIN_JOIN_FREQ`, **10**). The dictionary is built from **line-interior
tokens only** (never the first/last token of a line) so coincidental OCR *fragments* (`ander`,
`dener`) don't accumulate counts that would validate bad merges — this was the key fix
(interior-only dropped `ander` 500k-dict→19, killing the `an der`→`ander` false positive).
Two guards block the remaining ambiguous cases:
- **`_JOIN_A_GUARD`** (pronouns `er/sie/es/…`) prevents `Er folgt`→`erfolgt`.
- **`_JOIN_B_GUARD`** (function-word continuations `der/die/dem/an/in/…`) prevents `an der`→`ander`.

FRG is an inline blob with no line breaks, so it is untouched. No new dependency (pure
`re`/`Counter`). Implementation: `build_weimar_dict`, `rejoin_split_words`, wired into
`clean_body` step (2); the dict is built once per run (~40 s over 1,325 files).

**Threshold choice (`MIN_JOIN_FREQ = 10`):** started at 25, lowered to 10 after auditing the
marginal `[10,25)` band — it is >90% correct content recoveries that 25 would otherwise leave
shredded (`Eiweiß`, `Neujahr`, `Lektion`, `ominöse`, `feudale`, …). Frequency doesn't separate
good from bad in that band, so a middle value wouldn't improve precision. The few false
positives (`zu weit`→`zuweit`, `in acht`→`inacht`, OCR junk like `ilmfang`) are rare and largely
removed by Notebook 03's `min_df=10`. Bump back up if the Step 8 diagnostic shows junk.

**Validation:** ~600 high-precision joins/session; hand-audited short joins were correct content
recoveries (`Vertrag`, `Antrag`, `Provinz`, `während`, …). End-to-end check on the opening
session: `Vize präsidenten`→`Vizepräsidenten`, `Geschäftsord nung`→`Geschäftsordnung`.

**Post-repair counts (re-run, `MIN_JOIN_FREQ=10`):** Weimar 22,230 → **22,033 speeches**
(−197, 0.9%); mean word count 1263 → 1242 (fragments no longer double-counted, so a few
borderline ~100-word turns fall under the floor — a quality gain, not a loss). FRG **unchanged**
at 42,450, confirming the repair is correctly Weimar-only. Spot-checks clean; the thr=10 risk
case behaves (`sehr weit hinten` keeps `weit` separate, no `zuweit` merge).

**Confirmed after the Notebook 03 re-run:** the repair lifted cross-era TF-IDF overlap
81.5% → 86.7% and shrank the vocabulary 116,097 → 97,906 features (−15.7%, mostly fragment
tokens). `ver`/`lich` dropped out of the high-DF list entirely, so they were removed from
`EXTRA_STOP` in Notebook 03.

## Decisions made (and why)

1. **Committee / Enquete protocols excluded** (~14 Weimar sessions, <1%). These are a
   different genre — indirect *summarized* minutes ("Nach längerer Aussprache … beschließt
   der Ausschuß …") with expert witnesses (`Sachv. Dr. Ritter:`) — not verbatim plenary
   speeches. The Bundestag test side is plenary, so including them would mix genres on the
   training side only. Detected by `Ausschuß … Verhandelt / Der Vorsitzende` or `Sachv.`
   markers near the top. Reversible (one filter).
2. **Exact-duplicate speech texts dropped** (275 in FRG, 0 in Weimar). Some FRG plenary days
   are stored under two adjacent session-id files in the source tar (e.g. `1966-06-16_5047`
   *and* `_5048`), so the same speech appears twice. This is a Stage-1a acquisition artifact
   surfacing here; deduping by text keeps the first occurrence. (Mirrors the teaching code's
   `drop_duplicates(subset=['speechtext'])`.)
3. **No SymSpell OCR repair.** The plan flagged SymSpell-based Fraktur repair *if* pulling
   XMI; we pulled plain text in Notebook 01, so per-token suggestions aren't available. Residual
   OCR noise (~5–8% of Weimar words) is acceptable for topic classification — both Gemini and
   TF-IDF tolerate it — and is documented as a limitation rather than fixed here.
4. **`minister` vs `deputy` kept but `chair` is the only filter.** Role feeds the Gemini
   prompt; only procedural chair turns are removed.

## Speech counts vs the plan's estimate

The plan guessed ~80–150K Weimar and ~60–100K FRG speeches. **Actual: 22,230 + 42,450 =
64,680.** The estimate was optimistic — it implied 60–110 substantive speeches per session.
Reality is ~17/session for Weimar and ~39/session for FRG (≥100 words, non-chair), which is
correct for parliamentary sittings: many turns are short interventions, points of order, or
question-time one-liners that the 100-word filter removes (60K such short turns dropped in
FRG alone). 65K speeches is ample for the LDA / classifier work, and it lowers the Gemini
labelling budget (plan §Budget updated: subtotal ~$16, ceiling ~$70).

## Validation performed

- **Per-session counts** across one session per year, both eras — chair≈deputy alternation
  in Weimar confirms the chair→speaker→chair rhythm is captured (a sign speakers aren't being
  dropped).
- **Zero-speech audit by file size**, both eras — every large zero-speech file was opened and
  explained (committee protocols, Enquete hearings, roll-call/ceremonial sessions, the Erhard
  chancellor investiture). No large *normal* session yields zero. Remaining zero-speech
  sessions: 22 Weimar (short procedural), 18 FRG (joint Bundestag–Bundesrat / ceremonial).
- **Hand-read 20+ random speeches per era**, checking the start *and* end of each — clean
  openings, natural endings, no mid-sentence truncation, no two speeches merged.
- **Residue metrics** — chair-phrase leak (Weimar) 2.1%, page-header residue (FRG) 0.14%,
  leading-colon bodies 2/42,450.
- **CSV sanity** — 0 null texts, all word counts ≥100, no chair rows, expected date ranges
  (Weimar 1919-02-07 → 1932-09-12; FRG 1949-09-07 → 1969-07-03).
- The notebook ran end-to-end via `nbconvert --execute` and reproduced these numbers.

## Known residual limitations

- ~2% of Weimar speeches carry a short trailing chair sentence (garbled-colon misses not
  caught by the stock-phrase fallback); negligible for topic classification.
- Bare-surname resumptions (`Torgler:` after an interruption) are not detected as new
  boundaries, so a speaker's resumed turn occasionally merges with their earlier one — same
  speaker, same topic, so harmless.
- Word-internal OCR breaks without a hyphen (`Vize⏎präsidenten`) are now **repaired** by a
  corpus-dictionary rejoin (see "OCR line-wrap repair" below). Residual misses: rare words
  below the frequency threshold, and pure intra-line splits (a space inserted mid-word, not
  at a line break) which carry no line-break signal and remain as accepted OCR noise.
- FRG minister share is high (~26% of kept speeches) because Fragestunde answers ≥100 words
  survive; this is real content, not a misclassification.

## What comes next

Notebook 03 (`03_preprocess.ipynb`): UDPipe lemmatization of `raw_text` for both eras, a German
stopword + parliamentary-procedural list, and a TF-IDF vectorizer **fit on Weimar only**
(frozen and reused for FRG, to preserve the temporal-extrapolation design). Input is the two
CSVs produced here.