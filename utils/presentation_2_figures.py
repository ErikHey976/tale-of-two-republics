"""Generate the figures for the Second Presentation.

Two kinds live here:
  * tfidf_mock()        -- an *illustrative* teaching visual; the TF-IDF weights are
                           hand-set to make the mechanism legible, NOT computed.
  * gap_decomposition() -- a presentation-tuned (wide, large-font) replot of the REAL
                           RQ#1 decomposition, read from Data/eval/gap_decomposition.csv.
                           Overwrites the paper-figure copy in the deck's figures/ folder.

Run from the repo root:

    python utils/presentation_2_figures.py

Writes PNGs into 'Presentations/Second Presentation/figures/'.
"""
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Presentations" / "Second Presentation" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

WEIMAR = "#8C2D04"   # Speech A (Weimar era)
FRG = "#1F6F8B"      # Speech B (FRG era)


def tfidf_mock():
    """Mock TF-IDF heatmap in canonical DTM orientation: documents (rows) x terms (cols),
    matching sklearn's TfidfVectorizer / the matrix LDA ingests."""
    terms = ["imperial", "railway", "imperial railway", "raise",
             "freight", "charge", "coal", "oil"]
    docs = ["Speech A", "Speech B"]
    # illustrative weights; rows = documents, cols = terms; 0 = term absent (blank cell)
    W = np.array([
        # imp.  rail  imp.rail  raise freight charge  coal   oil
        [0.50, 0.20, 0.60,    0.15, 0.30,   0.15,  0.40,  0.00],   # Speech A
        [0.00, 0.20, 0.00,    0.15, 0.30,   0.15,  0.00,  0.40],   # Speech B
    ])
    masked = np.ma.masked_where(W == 0, W)

    fig, ax = plt.subplots(figsize=(8.4, 2.4))
    cmap = plt.cm.Greys.copy()
    cmap.set_bad(color="white")
    ax.imshow(masked, cmap=cmap, vmin=0, vmax=0.65, aspect="auto")

    ax.set_xticks(range(len(terms)))
    ax.set_xticklabels(terms, fontsize=10, family="monospace",
                       rotation=35, ha="left", rotation_mode="anchor")
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(docs)))
    ax.set_yticklabels(docs, fontsize=13, fontweight="bold")
    ax.get_yticklabels()[0].set_color(WEIMAR)
    ax.get_yticklabels()[1].set_color(FRG)

    # annotate present cells with the weight
    for i in range(len(docs)):
        for j in range(len(terms)):
            w = W[i, j]
            if w > 0:
                ax.text(j, i, f"{w:.2f}", ha="center", va="center",
                        color="white" if w > 0.42 else "black", fontsize=9)

    # thin gridlines
    ax.set_xticks(np.arange(-.5, len(terms), 1), minor=True)
    ax.set_yticks(np.arange(-.5, len(docs), 1), minor=True)
    ax.grid(which="minor", color="0.8", linewidth=0.8)
    ax.tick_params(which="minor", length=0)
    ax.tick_params(which="major", length=0)
    for s in ax.spines.values():
        s.set_visible(False)

    fig.tight_layout()
    fig.savefig(OUT / "tfidf_mock.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {OUT / 'tfidf_mock.png'}")


def gap_decomposition():
    """Presentation-tuned replot of the RQ#1 accuracy-gap decomposition (slide 20):
    stacked bars, within-category drift (red) + topic-mix shift (blue), from real data
    in Data/eval/gap_decomposition.csv. Wide + large fonts for slide legibility."""
    rows = []
    with open(ROOT / "Data" / "eval" / "gap_decomposition.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    short  = [r["Method"].split(" (")[0] for r in rows]   # "LR", "XGBoost", "NMF K=30", ...
    within = [float(r["within_drift"]) for r in rows]
    mix    = [float(r["mix_shift"]) for r in rows]

    fig, ax = plt.subplots(figsize=(11, 4.7))
    ax.bar(short, within, color="#EE6C4D", label="within-category vocab drift")
    ax.bar(short, mix, bottom=within, color="#98C1D9", label="topic-mix shift")
    ax.set_ylabel("accuracy gap (in-period $-$ FRG)", fontsize=16)
    ax.set_title("In-Period vs. Out-of-Period Accuracy Gap Decomposition",
                 fontsize=19, fontweight="bold", pad=12)
    ax.tick_params(axis="x", labelsize=17)
    ax.tick_params(axis="y", labelsize=13)
    ax.set_ylim(top=max(w + m for w, m in zip(within, mix)) * 1.18)  # headroom for the legend
    ax.legend(frameon=False, fontsize=15, ncol=2, loc="upper center")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "gap_decomposition.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {OUT / 'gap_decomposition.png'}")


def spd_did():
    """SPD difference-in-differences (slide 23): for each topic, the SPD's Weimar->FRG
    change MINUS all-other-parties' change. Isolates what is SPD-specific from the
    chamber-wide drift. Values computed by NB12 (12_party_shift.ipynb; see
    Data/eval/party_shift_report.txt -- residual TVD = 0.087)."""
    did = {  # SPD delta - all-other-parties delta, per category (Weimar -> FRG)
        "GOV": +0.035, "INF": +0.012, "AGR": +0.011, "INT": +0.008, "SEC": +0.008,
        "EDU": +0.007, "MIL": +0.004, "OTH": +0.003, "ECO": -0.004, "JUS": -0.007,
        "FIS": -0.023, "LAB": -0.054,
    }
    items = sorted(did.items(), key=lambda kv: kv[1])   # ascending: LAB (most neg) at bottom
    labels = [k for k, _ in items]
    vals   = [v for _, v in items]
    POS, NEG = "#2A9D8F", "#E76F51"   # teal = did more than others, coral = less
    key = {"GOV", "LAB"}
    colors = [(POS if v >= 0 else NEG) for v in vals]
    alphas = [1.0 if k in key else 0.5 for k in labels]

    fig, ax = plt.subplots(figsize=(8.6, 4.2))
    y = np.arange(len(labels))
    for yi, (v, c, a) in enumerate(zip(vals, colors, alphas)):
        ax.barh(yi, v, color=c, alpha=a, edgecolor="white", linewidth=0.6)
    ax.axvline(0, color="0.3", linewidth=1)
    ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=14)
    ax.set_xlim(-0.075, 0.115)
    ax.set_xlabel(r"SPD change $-$ all-other-parties change (share)", fontsize=14)
    # no in-figure title: the slide's frame title carries it (avoids a redundant double title)
    ax.tick_params(axis="x", labelsize=11.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ann = {"GOV": "toward governing", "LAB": "kept labour, but others caught up"}
    for yi, k in enumerate(labels):
        if k in ann:
            v = did[k]
            ax.text(max(v, 0.0) + 0.004, yi, ann[k], va="center", ha="left",
                    fontsize=13, fontweight="bold", color="0.15")
    fig.tight_layout()
    fig.savefig(OUT / "spd_did.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {OUT / 'spd_did.png'}")


if __name__ == "__main__":
    tfidf_mock()
    gap_decomposition()
    spd_did()
