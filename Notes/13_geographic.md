# Notebook 13 — Geographic robustness (West-territory Weimar) Notes

> **Status: COMPLETE** (2026-06-23). `Notebooks/13_geographic.ipynb`. Built in response to the
> supervisor's feedback (geographic comparability): the Weimar Reichstag spans *all*-German
> territory incl. eastern regions (East Prussia, Silesia, Saxony…) absent from the 1949–69 FRG, so
> the Weimar→FRG gap could in principle be a *geographic* artifact, not a *temporal* one. We tag
> Weimar deputies West/East by Wahlkreis and re-run all four NB09 methods on size-comparable
> subsets. **Headline: geography barely matters — restricting to West-territory does NOT improve FRG
> extrapolation; the gap is temporal + data-quantity-driven, robust to the eastern-territory
> concern.** Self-contained; does not modify NB09.

## What this stage does & why

The lecturer clarified his Presentation-1 point #2 by email: it was a *geographic* comparison —
"look at districts that lie in West Germany and how the classification changes there; if you take
all Weimar MPs you also get the ones from East Prussia, who were different." This notebook tests
exactly that: does training the Weimar classifiers only on West-territory deputies (geographically
matched to the all-West FRG test set) change the extrapolation?

## Geographic tagging (de.wp Wahlkreis lists)

- **Source:** German-Wikipedia per-Wahlperiode deputy lists (`…Reichstagsabgeordneten…(N._Wahlperiode)`,
  N=1–8), each a table with `Abgeordneter | Partei | Wahlkreis`. Scraped (4,516 rows, 1,603
  deputies) and cached to `Data/external/reichstag_wahlkreise.csv`.
- Wikidata was a **dead end** for this — electoral district (P768) coverage is 0% (and 3/1594 as a
  membership qualifier). The Abgeordnetendatenbank is bot-walled (Anubis). The de.wp lists are the
  only structured Wahlkreis source.
- **Classify Wahlkreis name → West (FRG) / East (GDR or lost to Poland/USSR)** by keyword.
  `Reichswahlvorschlag` (national list, no constituency) and **Berlin** (divided post-war) are
  **untaggable and excluded**. Surname → region only when all its geographic Wahlkreise agree
  (precision-first; 1,087 unambiguous surnames, 63 dropped as ambiguous).
- **Coverage: 50.0%** of Weimar deputy speeches (**West 5,976 / East 5,030**) — comparable balance,
  better coverage than the party tag, far cleaner than the earlier 15% name-disambiguator proxy.

## Design (size-controlled)

Fit each NB09 method (LR, XGBoost, NMF K=30, KMeans K=30 — identical configs) on four Weimar
training sets and predict the **same** FRG (all 42,450, all West Germany). Primary contrast:
**West-territory vs East-territory** (size-comparable). Controls: **full-Weimar** (more data,
≈ NB09 baseline) and a **size-matched random** Weimar subset (n = n_West) — the decisive control,
since it isolates "West-only" from "a same-size sample of everything."

## Results

**Gemini-label drift (TVD):** West-Weimar vs East-Weimar **0.087** (east modestly distinct: more
JUS 0.11 vs 0.06, less FIS/LAB); all-Weimar→FRG 0.163, West→FRG **0.156**, East→FRG **0.192**
(east the more distant half — restricting to West shrinks drift only marginally).

**FRG extrapolation macro-F1 by training region:**

| train set | n | LR | XGB | NMF | KMeans |
|---|---|---|---|---|---|
| full Weimar | 22,033 | **0.507** | 0.505 | 0.338 | 0.210 |
| West-territory | 5,976 | 0.436 | 0.434 | 0.320 | 0.150 |
| East-territory | 5,030 | 0.420 | 0.405 | 0.329 | 0.179 |
| random Weimar | 5,976 | 0.446 | 0.445 | 0.353 | 0.199 |

(NB09 baseline, full-Weimar 80%→FRG: LR 0.500 / XGB 0.499 / NMF 0.361 / KMeans 0.190.)

## Interpretation

1. **Training *size* dominates, not geography.** Full Weimar (LR 0.507) beats every ~6k subset
   (~0.42–0.45) by a wide margin across all methods — a data-quantity effect, not a regional one.
2. **At matched size, West ≈ East ≈ random, and the sign isn't even consistent.** Supervised methods
   give West a faint edge (LR +0.016, XGB +0.029); the **unsupervised methods flip it** — NMF and
   KMeans score East *higher* (0.329 vs 0.320; 0.179 vs 0.150). No method shows a West/East gap
   larger than ~0.03, and they disagree on its direction → noise, not a real confound.
3. **Decisive control: West-trained is *not* better than a random same-size sample** (LR 0.436 vs
   0.446; XGB 0.434 vs 0.445; NMF 0.320 vs 0.353). Dropping eastern deputies buys nothing — you only
   lose training data. The proposed geographic restriction would, if anything, slightly *hurt*.
4. There **is** a faint whisper in the expected direction (East→FRG label drift 0.192 is the most
   distant; supervised West-trained edges East-trained), but it is small and swamped by the size effect.

**Bottom line:** the Weimar→FRG gap is **robust to geographic composition**. The east is marginally
more topically distinct, but the extrapolation difficulty is temporal + data-driven, not an artifact
of including lost/eastern territories — and restricting the training set to West-territory is
unnecessary (and counterproductive). A clean, defensible answer to the supervisor's point.

## Caveats

- **Coverage 50%, surname-matched, precision-first** — the tagged set excludes `Reichswahlvorschlag`
  (national-list deputies) and Berlin, so it's the *constituency-elected, unambiguously-placeable*
  deputies. Ministers (no Wahlkreis) are untagged → present in full/random but not West/East.
- Block-1 (NMF/KMeans) still cannot map SEC (and KMeans ECO), so those classes stay recall-0 on the
  FRG regardless of region — a structural floor, not a geographic effect. KMeans is noisy throughout.
- The FRG needs no geographic restriction (already all West Germany); the asymmetry is only on the
  Weimar (training) side — exactly the supervisor's point.
- `random Weimar` is a single seeded draw; read West ≈ East ≈ random as "indistinguishable at this
  scale," not a precise ordering.

## Outputs

- `Data/external/reichstag_wahlkreise.csv` — scraped Wahlkreis lists (cache; small public data, track).
- `Data/eval/geographic_report.txt` — coverage, label drift, the four-method board (gitignored).

## What comes next

**Notebook 14** (`14_analysis.ipynb`) — assemble final figures + numbers (headline: all-method
category-share time series 1919–1932 + 1949–1969); fold in the NB12 party figure + composition
control and this geographic-robustness result (limitations section). Read all scores against the
NB11 noise ceiling.