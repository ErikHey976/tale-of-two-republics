# Notebook 12 — Cross-era party priorities: SPD (with KPD contrast) Notes

> **Status: COMPLETE** (2026-06-23). `Notebooks/12_party_shift.ipynb`. The former "NB13 SPD
> satellite" — **promoted to NB12** (the analysis/paper notebook becomes NB13). Isolates the
> parties present in **both** republics — **SPD** (focus) and **KPD** (secondary contrast) — and
> measures how their topic priorities shifted across the 1919–1932 → 1949–1969 rupture, using the
> Gemini labels (NB10 κ=0.74). **Headline: the SPD's cross-era shift is real and is *not* a
> party-composition artifact (Step 6) nor mainly an office artifact (Step 7); it is era change +
> the Godesberg turn.**

## What this stage does & why

A single-actor satellite to the main extrapolation study. The main notebooks compare two *different*
parliaments; restricting to one continuous party (a) removes party composition as an explanation
for cross-era topic differences (a confound the aggregate corpus can't rule out), and (b) yields a
substantive content finding for a political-science readership. Three deliverables: the SPD
substantive shift, the SPD↔KPD contrast (integrating vs rejecting left), and the methodological
composition control.

## The hard part — Weimar party identification (solved by fusion)

FRG tags party inline (`Wehner (SPD)`, trivial regex). **Weimar `speaker_name` has no clean party**
— but it *does* carry an OCR-garbled party code in parentheses (`Leicht (DV)`→DVP, `Hoernle (KD)`→
KPD, the `8*` cluster→SPD, `2`→Z), mixed with district disambiguators (`Müller (Franken)`).

We **fuse two independent signals**:
1. **Wikidata** — every holder of *member of the Reichstag of the Weimar Republic* (`wd:Q17850767`)
   with party `P102`, restricted to a **Weimar-era party whitelist** (kills the anachronism where a
   Weimar KPD deputy who later joined the SED carries both). Surname → party, accepted only when
   **unambiguous** (single Weimar-era party); cached to `Data/external/weimar_reichstag_wikidata.csv`.
2. **The OCR party codes** — *learned* from the unambiguous-surname speeches (calibration): a code
   is accepted if ≥90% pure with support ≥4; place-names excluded (the first of two parentheticals
   is the district). The `8*`/`KD`/`2` clusters decode cleanly.

Fuse = prefer the contemporaneous code, else the unambiguous surname.

- **Source notes:** the dedicated **Reichstag-Abgeordnetendatenbank** is behind an Anubis
  proof-of-work bot wall → manual reference only, not programmatic. The **de.wp per-Wahlperiode
  lists** are a time-accurate scrapeable supplement/fallback. **Wikidata is the programmatic
  backbone.**
- **Encoding:** Weimar label file is **cp1252**, not UTF-8 (`Müller`, not `M�ller`) — read with
  `encoding="cp1252"`, normalise diacritics for matching.

## Linking quality

- **Weimar coverage: 46.5%** of deputy speeches get a confident party (the rest are
  ambiguous-surname-with-no-code, dropped — precision over recall).
- **Cross-signal precision: 98.9%** — the decoded OCR code and the unambiguous Wikidata surname
  agree on 2,085 overlapping speeches. This is the cross-check that makes the assignment trustworthy.
- Samples ample in all four cells: **SPD 2,295 (Weimar) / 10,635 (FRG); KPD 1,244 / 1,351.**

## Results

**Cross-era shift (Weimar→FRG), Gemini labels:**

| | SPD Δ | KPD Δ |
|---|---|---|
| **LAB** (labor) | +0.01 (flat, stays #1 ≈0.25) | **+0.08** (0.28→0.36) |
| **FIS** (fiscal) | −0.06 | −0.10 |
| INT / GOV | +0.01 / +0.01 | +0.05 / +0.04 |
| **TVD (total shift)** | **0.128** | **0.198** |

The *integrating* SPD **diversifies** (modest, spread into INF/EDU/ECO/MIL); the *rejecting* KPD
**concentrates on labor** and shifts more overall. Both abandon fiscal talk. Both χ² p≪1e-20.

**Composition control (Step 6):** aggregate (all deputies) Weimar→FRG TVD = **0.137**; within-SPD
**0.129** (≈ aggregate); within-KPD **0.198** (> aggregate). Holding party fixed does *not* shrink
the shift ⇒ **party turnover is not the driver** — backs RQ#1 (the gap is linguistic, not a change
in topic mix).

**Difference-in-differences (Step 7) — party-specific vs universal drift.** The whole chamber
drifted Weimar→FRG; subtract the background (all *other* deputy speeches) from each party's drift.
Residual = ΔP − Δrest:

| | raw TVD | background TVD | **DiD residual** | corr(ΔP, Δrest) |
|---|---|---|---|---|
| **SPD** | 0.129 | 0.134 | **0.087** | 0.70 |
| **KPD** | 0.198 | 0.141 | **0.163** | 0.63 |

So **~⅓ of the SPD's raw shift is universal drift** — it largely moves *with* the chamber (corr
0.70). The standout SPD-specific signal is hidden by the raw numbers: **LAB residual −0.054** — the
whole chamber's labor/social-policy talk *surged* in the FRG welfare consensus (Δrest_LAB +0.06) and
the SPD **did not keep pace**, so the labor party's relative ownership of its signature topic eroded
as it diversified toward governance (**GOV residual +0.035**). KPD is far more distinctive (0.163 of
its 0.198): GOV +0.070, INT +0.052, FIS −0.061 — the rejectionist party did not converge to the
chamber.

**Decomposition of the SPD shift (Step 8), TVD:**

| effect | TVD | reading |
|---|---|---|
| era (full SPD) | 0.129 | the raw cross-era shift |
| **era (opposition-only)** | **0.148** | survives controlling for office ⇒ the *rupture* drives it |
| office (Weimar gov v opp) | 0.068 | small — Weimar SPD nearly office-invariant |
| office (FRG gov v opp) | 0.127 | sizable but **time-confounded** (SPD governed only 1966–69) |
| Godesberg (FRG pre/post '59) | 0.094 | the *Volkspartei* turn (LAB −0.05, EDU +0.04, INF +0.03) |

Office cut uses a small **hand-coded cabinet table** (Reich/Federal cabinets with SPD
participation). Governing share of SPD speeches: Weimar 28%, FRG 13%. The striking raw number —
**FRG SPD labor 0.27→0.18 on entering government** — is real but confounded with the late-1960s, so
flagged not claimed.

## Interpretation

1. **The SPD story is era + Godesberg, not composition or office.** The opposition-only era effect
   (0.148) is *as large* as the full one (0.129), so the rupture — not governing status — drives the
   shift; and Weimar SPD discourse was nearly office-invariant (0.068).
2. **Most of the SPD's raw shift is universal drift; the distinctive part is a *relative LAB
   retreat*.** Net of background, only ~0.087 of the 0.129 is SPD-specific. The SPD didn't keep pace
   with the chamber-wide surge in labor talk and instead moved toward governance — a sharper, less
   obvious finding than the raw "LAB flat" number suggested.
3. **SPD↔KPD contrast.** Integrating left diversifies (and is largely carried by the general tide);
   rejecting left stays distinctive — doubles down on labor/foreign/government net of background.
4. **Composition control.** Within-party shift ≥ aggregate ⇒ the cross-era topic differences are not
   a party-turnover artifact (KPD the second, independent witness).

## Caveats

- **Coverage ~47%, speech-weighted** → the identified set leans to prolific named speakers; verbose
  deputies can tilt a profile. Read TVD as indicative.
- **FRG office effect is time-confounded** (SPD governed only 1966–69 ↔ post-Godesberg/late-60s).
- **KPD is secondary & thinner** — FRG KPD is one legislature (1949–1953; lost all seats then banned
  1956). Contrast + control witness, not a standalone result.
- **Cabinet table hand-coded**; short transition gaps approximate (immaterial to speech-weighted shares).
- **Labels are Gemini's** (NB10 κ=0.74); GOV ambiguity / SEC learnability carry over.

## Outputs

- `Figures/party_shift_spd_kpd.png` — headline figure (per-panel data-driven era labels: SPD
  1919–1932 vs 1949–1969; KPD 1922–1932 vs 1949–1953; slate-blue/coral palette).
- `Data/eval/party_shift_report.txt` — profiles, shift, composition control, decomposition (gitignored).
- `Data/external/weimar_reichstag_wikidata.csv` — cached SPARQL pull (small public data; track for
  reproducibility).

## What comes next

**Notebook 13** (`13_analysis.ipynb`) — assemble the final figures + numbers (headline: the
all-method category-share time series 1919–1932 + 1949–1969) and write up, reading every score
against the NB11 noise ceiling; fold in this party figure + the composition control. Erik may email
the supervisor now that the SPD satellite has results.
