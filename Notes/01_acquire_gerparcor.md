# Notebook 01 — Data Acquisition Notes

## What this stage does

Downloads the 2022 GerParCor bulk tar archives from the LREC-2022 server into
`Data/source/` if they are not already present (resumable, with a free-disk check),
then extracts plain text from them and saves it as plain `.txt` files for downstream
processing.

Output:
- `Data/raw_text/session_index.csv` — one row per session with `date`, `era` (weimar / frg)
- `Data/raw_text/weimar/YYYY-MM-DD_NNN.txt` — **1,325 files** (verified)
- `Data/raw_text/frg/YYYY-MM-DD_NNN.txt` — **1,122 files** (verified)

## Why GerParCor 2022 tars (and not the 2024 Reloaded API)

Only GerParCor (Abrami, Bagci & Mehler) spans both eras in one consistent format:
- SpeakGer doesn't cover Weimar
- ParlSpeech V2 starts at 1991
- Open Discourse is Bundestag-only

We use the **2022 bulk tar exports** from `lrec2022.gerparcor.texttechnologylab.org`,
not the 2024 Reloaded REST API at `gerparcor.texttechnologylab.org`.

**Why not the 2024 API:** It returns HTTP 500 for 1,393 of 2,443 sessions (57%),
spread across both eras and all date ranges. Failures are persistent and reproducible
— manually downloading a session through the 2024 web UI also returns an internal
server error. Final result after two full download attempts: 678 Weimar + 372 FRG
= 1,050 sessions. These extractions are preserved in `Data/source/GerParCor_Reloaded/`.

**The 2022 encoding situation:** An earlier version of these notes claimed the 2022
corpus had an encoding bug (all umlauts → U+FFFD). This was incorrect. Probe of the
2022 XMI files confirmed clean UTF-8 encoding: 3,905 proper umlauts and 0 U+FFFD
replacement characters in a sample session. The 2024 paper (re-read in full) makes
no mention of fixing an encoding bug — the main changes between 2022 and 2024 are
NLP pipeline updates (TEXTIMAGER → DUUI), new export formats, and additional sessions.

**Why consistency matters:** Mixing 2024 (for the 1,050 working sessions) and 2022
(for the 1,393 failing ones) would introduce a systematic text-quality difference
potentially correlated with era or date — exactly what to avoid in a temporal
classifier. Single source = cleaner provenance statement in the paper.

## Date boundaries and why

| Boundary | Date | Reason |
|---|---|---|
| Weimar start | 1919-02-06 | First session of the Weimar Reichstag (corpus coverage start) |
| Weimar end | 1932-09-12 | Last substantive session before Nazi consolidation |
| FRG start | 1949-09-07 | First Bundestag session |
| FRG end | 1969-10-20 | Day the Brandt government begins (Ostpolitik era) |

The 1933–1949 gap is deliberately excluded. GerParCor has only 9 sessions from the
Nazi-era Reichstag (a rubber-stamp body). Including them would contaminate both
train and test signals without contributing information.

The 1969 cutoff keeps the test era thematically coherent (Adenauer → Erhard →
Kiesinger; CDU-led governments throughout; Wirtschaftswunder period) and avoids
entangling Ostpolitik's distinctive vocabulary.

## Tar file structure

### Weimar_Republic.tar (5.4 GB)

```
Weimar_Republic/
  Nationalversammlung/          ← 1919 sessions (pre-Reichstag National Assembly)
  1. Wahlperiode 1920/
  2. Wahlperiode 1924/
  3. Wahlperiode 1924/
  3. Wahlperiode 1936/          ← anomaly: 3 Third Reich sessions mislabelled
  4. Wahlperiode 1928/
  5. Wahlperiode 1930/
  6. Wahlperiode 1932/
  7. Wahlperiode 1932/
```

Total members: 1,331. The `3. Wahlperiode 1936` folder contains 3 sessions dated
1937–1938 (Third Reich rubber-stamp Reichstag) that are mislabelled as Weimar.
These are excluded automatically by the date filter (end date 1932-09-12),
leaving 1,328 legitimate Weimar sessions.

### Bundestag.tar (31.9 GB)

Contains all 3,737 Bundestag sessions 1949–2021 (as of 2022 export), organised
by Wahlperiode number: `Bundestag/{wp}/{id}.xmi.gz.xmi.gz` or
`Bundestag/{wp}/{id}.xml.xmi.gz.xmi.gz` (later periods use `.xml.xmi.gz.xmi.gz`).
We extract only Wahlperiode 1–5 (1949–1969), yielding **1,122 sessions** after
applying the exact date filter. The remaining Wahlperioden are skipped without
decompression during the first-pass member scan.

Wahlperiode mapping for our FRG range:
- WP 1: 1949–1953
- WP 2: 1953–1957
- WP 3: 1957–1961
- WP 4: 1961–1965
- WP 5: 1965–1969 (last session 1969-07-03; Bundestag recessed before the Sep. election)

### File format within tars

**Weimar:** each session is a gzip-compressed XMI with a double extension:
`{N}._Sitzung_{DD}.{MM}.{YYYY}.xmi.gz.xmi.gz`

Example: `11._Sitzung_25.06.1924.xmi.gz.xmi.gz`

Date extracted from the filename with `re.search(r'(\d{1,2})\.(\d{2})\.(\d{4})')`.
NNN in the output filename = the Sitzung number from the filename prefix.

**Bundestag:** filenames are 5-digit numeric IDs — no date in the name:
`{WPNNN}.xmi.gz.xmi.gz`  (e.g. `01132.xmi.gz.xmi.gz` = WP 1, session 132)

Date is stored inside the XMI as a `documentTitle` attribute:
`documentTitle="Plenarprotokoll vom DD.MM.YYYY"`.
This attribute sits at ~5,990 bytes into the decompressed XMI (after the namespace
declaration block). Extraction reads the first 8 KB of decompressed content via
`gzip.GzipFile.read(8192)` to avoid full decompression for the date check alone.
NNN in the output filename = last 3 digits of the 5-digit ID (i.e. session number
within the Wahlperiode).

Output filenames: `YYYY-MM-DD_NNN.txt` for both eras.

## XMI structure and sofaString extraction

The raw session text lives in the `sofaString` XML attribute at the **end** of the
file (~96–97% through by byte offset). The preceding content is UIMA standoff
annotations (tokens, lemmas, POS, dependencies, NER, sentiment, SymSpell metadata).

Extraction approach (same as probed on 2024 API, confirmed identical format in 2022):
- Decompress gzip in memory (no disk write of XMI)
- `bytes.rfind(b'sofaString="')` — fast because we know it's near the end
- Slice to the closing `"` — safe because `"` inside the value is `&quot;` in XML
- Decode UTF-8, unescape HTML entities (`html.unescape`)
- Write only the extracted plain text to disk

Observed extraction ratio: ~0.2% of XMI bytes is actual text.
Sample: 266 KB text from 58 MB decompressed XMI (session of 25.06.1924).

## Raw text artefacts

**OCR line-wrapping without hyphen:** Words split across two consecutive lines
without a hyphen (e.g. `Verwal\ntung` instead of `Verwaltung`). This originates
from the OCR of the original scanned documents and is present in the XMI
`sofaString` as delivered. It will be addressed in the cleaning step (Notebook 03),
not here, so that Notebook 01 remains a faithful extraction with no modifications.

**Fraktur OCR noise (Weimar):** Characters like `b↔h`, `J↔I`, `c↔h`, `l↔1`
confusion; table-of-contents dot leaders; session numbers like `!! 019` for `1 919`.
These affect roughly 5–8% of words visually. The 2024 paper reports SymSpell flags
~22.8% of Fraktur tokens as wrong by dictionary. Expected and acceptable for
topic classification.

## Download sizes

| File | Size | Sessions extracted |
|---|---|---|
| Weimar_Republic.tar | 5.4 GB | 1,325 (after date filter) |
| Bundestag.tar | 31.9 GB | 1,122 (WP 1–5, after date filter) |
| Extracted text on disk | ~250 MB | — |

## Verification targets

**Confirmed (extraction complete):**
- Session index: 1,325 Weimar + 1,122 FRG = 2,447 total rows ✓
- 0 empty files; size range 1 KB – 1.1 MB (reasonable variation) ✓
- Weimar median 189 KB, FRG median 289 KB (longer postwar sessions) ✓
- Date range: Weimar 1919-02-06 – 1932-09-12; FRG 1949-09-07 – 1969-07-03 ✓
- Spot-check: Weimar shows speaker-line structure and Fraktur vocabulary ✓
- Spot-check: FRG shows Bundestag structure and postwar vocabulary ✓
- Umlauts render correctly in both eras (UTF-8 clean) ✓

## What comes next

Notebook 02 (speech parser, `02_parse_speeches.ipynb`) will take these session-level
`.txt` files and split them into individual speeches using regex patterns on
speaker-line boundaries (e.g. `Präsident X:`, `Dr. Name (Party), Abgeordneter:`).