# A Tale of Two Republics

**Continuity of Agenda, Rupture of Language in the German Parliament, 1919–1969**

Erik Heyden · Seminar paper, LMU Munich, 2026 · Supervisor: Mathias Bühler ·
**[Read the paper (PDF)](Paper/main.pdf)**

A topic classifier trained on the Weimar *Reichstag* (1919–1932) is applied to the
early *Bundestag* (1949–1969). It reproduces the **subject** of a Bonn debate well
but the **language** poorly: macro-F1 falls from 0.66 in-period to 0.50 out-of-period,
and almost the entire drop is within-category vocabulary drift, not a change in what
parliament debates. The paper measures where the model fails and what that failure
says about how political language changed across the 1933–1949 rupture.

The paper is in [`Paper/`](Paper/); the analysis is fourteen numbered notebooks in
[`Notebooks/`](Notebooks/), reproducible from a single entry point.

> **Course context and AI use.** This paper was written for Mathias Bühler's LMU seminar
> *Evaluating Econometric Methods with Simulations* (2026), on the use of large language
> models in empirical research; the course required AI tools at every stage. The task (train
> a topic classifier on one parliamentary era, apply it to another, and analyse where it
> fails), the candidate research questions and the menu of methods come from the course
> guidelines, and the Gemini labelling and taxonomy induction follow pipelines demonstrated
> in class. My contributions: moving the task from the default Canadian data to the Weimar
> Reichstag and early Bundestag, across the 1933–1949 rupture; selecting and scoping the
> questions; the final adjustment of the taxonomy; and hand-coding a blind validation sample
> of 156 speeches. Gemini is part of the method (it induces the taxonomy and labels the
> speeches). As an assistant I used Claude Code, which wrote most of the code. I wrote the paper
> myself with the assistance of Claude Code.

---

## Repository layout

| Path | Contents |
|---|---|
| `Notebooks/` | The pipeline: `01_*` … `14_*.ipynb`, plus `requirements.txt` |
| `run_all.py` | Single entry point — executes the notebooks in order |
| `Data/` | Staged data (most large files are regenerated, not tracked — see below) |
| `Models/` | Fitted/downloaded models (regenerable; not tracked) |
| `Figures/` | Paper figures as PNGs (tracked) |
| `Paper/` | LaTeX source (`main.tex`, `sections/`, `references.bib`, `figures/`) |
| `Notes/` | Per-notebook design notes |

## Requirements

* **Python 3.12.** pandas 2.2.2 (pinned) ships no wheels for Python 3.13/3.14, so a
  clean `pip install -r` fails on those interpreters (this bit a replication attempt
  on another machine). Use 3.12, the newest version with a wheel for every pinned
  package; it reproduces the results under the pinned versions and the fixed seed 711.
  (Development itself happened on Python 3.14 with locally available package builds.)
* Dependencies with pinned versions: `python -m pip install -r Notebooks/requirements.txt`
  (this also installs the spaCy German model `de_core_news_md` and the Jupyter
  execution stack — `nbconvert`/`ipykernel` — that `run_all.py` needs to run the
  notebooks; no separate Jupyter install required).
* **Disk + network for the corpus.** Notebook 01 downloads the GerParCor 2022 tars
  (~37 GB) from the LREC-2022 server on first run, unless they are already in
  `Data/source/` — a one-time, **resumable** download. Budget roughly **40 GB free disk**.
* **Gemini API key — optional.** The committed taxonomy and labels mean the default
  reproduction needs **no key**: notebooks 04, 05, and 11 detect the frozen artifacts
  and skip the API. A key is required only to re-derive from scratch — after deleting
  `Data/taxonomy/taxonomy_codebook.json` (re-runs the induction in 04) or `Data/labels/`
  (re-runs labeling in 05/11). If so, put it in a gitignored `.env` at the repo root
  (or supply it at the interactive prompt):

  ```
  GEMINI_API_KEY=your-key-here
  ```
* A LaTeX distribution (MiKTeX/TeX Live) with `latexmk` to build the paper.

## Reproducing the results

The whole pipeline is deterministic under the project-wide seed **711**.

```bash
python run_all.py            # full pipeline, notebooks 01 -> 14
python run_all.py --from 6   # resume at notebook 06 (skip download + labeling)
```

The reference labels are committed to the repository (see below), so **the pipeline
reproduces without any API access.** A full `python run_all.py` downloads the GerParCor
tars if they are not already present (~37 GB, one-time and resumable) and rebuilds the
speeches and features (notebooks 01–03) only where outputs are missing: 02 skips the
re-parse and 03 skips the ~50-min lemmatization when their CSVs already exist (delete
the files or set `FORCE_REBUILD=1` to force a rebuild). The two Gemini steps are
likewise skipped: notebook 04 keeps the committed taxonomy, and notebook 05 finds the
labels already present. With all intermediates in place a full run therefore only
re-executes the cheap analysis; `--from 6` additionally skips the 01–03 checks and
reruns just the analysis (06 → 14) from the existing labels.

### Will it cost API money? Will it overwrite my data?

* **API cost — zero, given the committed labels.** Only notebooks **04** (taxonomy),
  **05** (labeling), and **11** (temperature-0.7 noise check) call Gemini. Notebook 04
  skips its LLM induction whenever `taxonomy_codebook.json` is present (the committed
  rubric), leaving that file untouched. Notebooks 05 and 11 **resume** — they load what is
  already labeled and call the API only for items not yet done, so with the committed
  labels they do nothing. A full `run_all.py` (or `--from 6`) therefore makes **no API
  calls**. To deliberately re-derive the taxonomy from scratch, delete
  `Data/taxonomy/taxonomy_codebook.json` first (this re-enables the paid, non-deterministic
  induction).
* **Overwriting.** `--from 6` does not touch the download, parsed speeches, TF-IDF
  features, taxonomy, or labels (notebooks 01–05 outputs). It regenerates only the
  downstream analysis (baselines, predictions, evaluation reports, figures), which is
  deterministic — the content is unchanged. The notebooks execute in place, so their
  stored outputs change; commit first and use `git status` / `git checkout -- .` to
  discard the re-execution churn.
* **Isolated test.** Because the labels are committed, a fresh `git clone` reproduces the
  paper without API access (`python run_all.py`; 01–03 rebuild the local intermediates,
  04/05 skip). To avoid disturbing your working tree, run in a separate `git worktree` or
  a copy of the folder.

## The pipeline

| # | Notebook | Does | API |
|---|---|---|:---:|
| 01 | `acquire_gerparcor` | download (if missing) + extract the GerParCor tars (~37 GB, resumable) | |
| 02 | `parse_speeches` | parse protocols into per-speech tables | |
| 03 | `preprocess` | lemmatize (spaCy) and build the TF-IDF features | |
| 04 | `taxonomy` | induce the 12-category taxonomy, then curate by hand | ✓ |
| 05 | `label` | label every speech with Gemini (the reference labels) | ✓ |
| 06 | `inperiod_baseline` | in-period logistic regression | |
| 07 | `block1_ksweep` | K-Means / NMF k-sweep and mapping | |
| 08 | `xgboost_inperiod` | in-period XGBoost | |
| 09 | `extrapolate` | out-of-period scoring + accuracy-gap decomposition | |
| 10 | `handjudge` | hand-validation vs. a human coder (κ = 0.74) | |
| 11 | `noise_check` | temperature-0.7 re-labeling for the noise floor | ✓ |
| 12 | `party_shift` | SPD difference-in-differences (party robustness) | |
| 13 | `geographic` | West/East robustness | |
| 14 | `analysis` | assemble `paper_numbers.md` and the paper figures | |

## Data availability and provenance

* **Corpus.** German Parliamentary Corpus (GerParCor), Abrami et al. (2022). Notebook 01
  downloads the 2022 bulk tars from the LREC-2022 server
  (`http://lrec2022.gerparcor.texttechnologylab.org/data/`, ~37 GB) into `Data/source/`
  if absent, then extracts them. The tars and everything derived from them
  (`Data/raw_text/`, `Data/speeches/`, `Data/features/`) are large and regenerable, so
  they are **not** tracked.
* **Reference labels.** Produced by Gemini in notebooks 04–05. `Data/labels/` **is
  tracked** — small, text-free (codes + metadata), and only reproducible by re-paying the
  API against a model that may be deprecated, so it is committed for reproducibility.
  `Data/predictions/` is regenerable for free and is not tracked.
* **Frozen / non-regenerable artifacts that _are_ tracked:**
  * `Data/taxonomy/taxonomy_codebook.json` — the hand-curated 12-category rubric.
  * `Data/eval/handval_labels.csv` — the human validation labels (the one
    non-reproducible artifact; keys + codes only, no speech text).
  * `Data/external/` — frozen Wikidata / de.wikipedia snapshots used by notebooks
    12–13 (small, and not deterministically re-scrapable).
  * `Figures/` — the paper's PNGs.

## Building the paper

```bash
cd Paper
latexmk -pdf main.tex        # run twice for cross-references; produces main.pdf
```

## Notes

* Seed 711 is set in every notebook (numpy / scikit-learn); report it if reused.
* `.env` (the API key) and all large regenerable artifacts are gitignored; see
  `.gitignore` for the exact rules.
* Per-notebook design decisions are documented in `Notes/`.
