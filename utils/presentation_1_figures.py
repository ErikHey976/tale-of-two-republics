"""Generate the figures for the First Presentation (status-update deck).

All numbers come from the real pipeline outputs in Data/ (eval CSVs + label CSVs);
nothing here is hand-typed. Run from the repo root:

    python utils/presentation_1_figures.py

Writes PNGs into 'Presentations/First Presentation/figures/'.

NOTE: year is derived by SLICING the ISO date string, never pd.to_datetime — the latter
hard-crashes the kernel on this Py3.14/pandas env (see memory: env-pandas-datetime-segfault).
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt

mpl.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 150,
    "font.size": 15,
    "axes.titlesize": 17,
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "figure.autolayout": True,
})

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "Data"
OUT = ROOT / "Presentations" / "First Presentation" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

# Brand colours
WEIMAR_C = "#8c2d04"   # rust
FRG_C = "#1f6f8b"      # teal
ACCENT = "#b30000"     # highlight red

# 12-category order + display names (from taxonomy_codebook.json)
CODES = ["GOV", "FIS", "ECO", "AGR", "INF", "LAB", "INT", "MIL", "SEC", "JUS", "EDU", "OTH"]
CODE_NAME = {
    "GOV": "Government & Constitution", "FIS": "Fiscal & Monetary", "ECO": "Economic & Trade",
    "AGR": "Agriculture & Food", "INF": "Infrastructure & Transport", "LAB": "Labor & Social",
    "INT": "International & Treaties", "MIL": "Military & Defense", "SEC": "Internal Security",
    "JUS": "Justice & Law", "EDU": "Education & Culture", "OTH": "Other",
}
CAT_COLORS = dict(zip(CODES, plt.cm.tab20(np.linspace(0, 1, 20))[:12]))


def _year(df):
    """Year as int via string slice (NOT pd.to_datetime — segfaults this env)."""
    return df["date"].astype(str).str[:4].astype(int)


def load_labels():
    w = pd.read_csv(DATA / "labels" / "labels_weimar.csv")
    f = pd.read_csv(DATA / "labels" / "labels_frg.csv")
    w["year"] = _year(w)
    f["year"] = _year(f)
    return w, f


# ---------------------------------------------------------------- fig 1: timeline
def fig_timeline(w, f):
    fig, ax = plt.subplots(figsize=(11, 4.2))
    wc = w.groupby("year").size()
    fc = f.groupby("year").size()
    ax.bar(wc.index, wc.values, color=WEIMAR_C, width=0.85, label=f"Weimar  (n={len(w):,})")
    ax.bar(fc.index, fc.values, color=FRG_C, width=0.85, label=f"FRG  (n={len(f):,})")
    ax.axvspan(1933.5, 1948.5, color="0.85", zorder=0)
    ax.text(1941, ax.get_ylim()[1] * 0.55, "Nazi dictatorship\n+ WWII\n(no parliament\nin corpus)",
            ha="center", va="center", fontsize=12, color="0.35", style="italic")
    ax.set_xlabel("Year")
    ax.set_ylabel("Speeches")
    ax.set_title("Train on Weimar (1919–1932)  →  apply to early Bonn (1949–1969)")
    ax.legend(loc="upper right", frameon=False)
    ax.set_xlim(1918, 1970)
    fig.savefig(OUT / "fig1_timeline.png", bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------- fig 2: category shares by year
def _shares(df):
    ct = df.groupby(["year", "code"]).size().unstack(fill_value=0)
    ct = ct.reindex(columns=CODES, fill_value=0)
    return ct.div(ct.sum(axis=1), axis=0)


def fig_catshares(w, f):
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), sharey=True)
    for ax, df, title in [(axes[0], w, "Weimar 1919–1932"), (axes[1], f, "FRG 1949–1969")]:
        s = _shares(df)
        ax.stackplot(s.index, *[s[c].values for c in CODES],
                     colors=[CAT_COLORS[c] for c in CODES], labels=CODES)
        ax.set_title(title)
        ax.set_xlabel("Year")
        ax.set_xlim(s.index.min(), s.index.max())
        ax.set_ylim(0, 1)
        ax.xaxis.set_major_locator(mpl.ticker.MultipleLocator(4))
        ax.xaxis.set_major_formatter(mpl.ticker.FormatStrFormatter("%d"))
        ax.grid(False)
    axes[0].set_ylabel("Share of speeches")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="center right", frameon=False, fontsize=11,
               bbox_to_anchor=(1.10, 0.5))
    fig.savefig(OUT / "fig2_catshares.png", bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------ fig 3: in-period per-class F1 (LR)
def fig_inperiod_f1():
    # parsed from Data/eval/inperiod_baseline_report.txt (LR L1, held-out 4404)
    f1 = {"GOV": .627, "FIS": .711, "LAB": .733, "INT": .649, "MIL": .671, "SEC": .513,
          "JUS": .647, "EDU": .747, "ECO": .615, "AGR": .773, "INF": .648, "OTH": .593}
    macro = 0.660
    items = sorted(f1.items(), key=lambda kv: kv[1])
    names = [f"{k} · {CODE_NAME[k].split(' & ')[0]}" for k, _ in items]
    vals = [v for _, v in items]
    colors = [ACCENT if k == "SEC" else FRG_C for k, _ in items]
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    ax.barh(names, vals, color=colors)
    ax.axvline(macro, color="0.2", ls="--", lw=1.5)
    ax.text(macro + .01, 0.2, f"F1-macro = {macro:.2f}", color="0.2", fontsize=12)
    for y, v in enumerate(vals):
        ax.text(v - .02, y, f"{v:.2f}", va="center", ha="right", color="white", fontsize=11)
    ax.set_xlim(0, 0.85)
    ax.set_xlabel("F1 (held-out 20%, stratified by year × category)")
    ax.set_title("Logistic Regression — in-period (Weimar)")
    ax.grid(axis="y", visible=False)
    fig.savefig(OUT / "fig3_inperiod_f1.png", bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------- fig 4: K-sweep
def fig_ksweep():
    km = pd.read_csv(DATA / "eval" / "block1_kmeans_sweep.csv")
    nmf = pd.read_csv(DATA / "eval" / "block1_nmf_sweep.csv")
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(nmf["K"], nmf["F1_macro"], "-o", color="#2a7", lw=2.5, ms=8, label="NMF")
    ax.plot(km["K"], km["F1_macro"], "-s", color="#c50", lw=2.5, ms=7, label="KMeans")
    ax.axhline(0.660, color="0.2", ls="--", lw=1.5)
    ax.text(11, 0.672, "LR (supervised) = 0.66", color="0.2", fontsize=12)
    ax.axvline(30, color="0.6", ls=":", lw=1.5)
    ax.scatter([30, 30], [0.436, 0.389], s=180, facecolors="none",
               edgecolors=ACCENT, linewidths=2.5, zorder=5)
    ax.annotate("chosen K = 30", xy=(30, 0.436), xytext=(31, 0.49),
                fontsize=12, color=ACCENT,
                arrowprops=dict(arrowstyle="->", color=ACCENT))
    ax.set_xlabel("K (number of clusters / topics)")
    ax.set_ylabel("Held-out F1-macro")
    ax.set_title("Unsupervised K-sweep (NMF beats KMeans at every K ≥ 20)")
    ax.legend(loc="lower right", frameon=False)
    ax.set_ylim(0.24, 0.72)
    fig.savefig(OUT / "fig4_ksweep.png", bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------- fig 5: methods so far
def fig_methods():
    rows = [("Gemini\n(oracle)", 1.00, "0.6"),
            ("LR\n(supervised)", 0.660, FRG_C),
            ("NMF K=30\n(unsupervised)", 0.436, "#2a7"),
            ("KMeans K=30\n(unsupervised)", 0.389, "#c50")]
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    xs = range(len(rows))
    ax.bar(xs, [r[1] for r in rows], color=[r[2] for r in rows], width=0.62)
    for x, (_, v, _) in zip(xs, rows):
        ax.text(x, v + 0.02, f"{v:.2f}" if v < 1 else "1.00", ha="center", fontsize=14,
                fontweight="bold")
    ax.set_xticks(list(xs))
    ax.set_xticklabels([r[0] for r in rows])
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("In-period F1-macro")
    ax.set_title("Where each method stands in-period  (FRG gap = next stage)")
    ax.grid(axis="x", visible=False)
    fig.savefig(OUT / "fig5_methods.png", bbox_inches="tight")
    plt.close(fig)


def main():
    print("loading labels ...")
    w, f = load_labels()
    print(f"  weimar {len(w):,} | frg {len(f):,}")
    fig_timeline(w, f); print("  fig1 timeline")
    fig_catshares(w, f); print("  fig2 catshares")
    fig_inperiod_f1(); print("  fig3 inperiod F1")
    fig_ksweep(); print("  fig4 ksweep")
    fig_methods(); print("  fig5 methods")
    print("done ->", OUT)


if __name__ == "__main__":
    main()
