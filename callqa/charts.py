"""Demo charts (matplotlib, headless)."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from .scorecard import COMPLIANCE_CHECKS, CRITERIA  # noqa: E402

BLUE, ORANGE, GREY = "#2f6db3", "#e08a2c", "#5f6b7a"


def plot_agreement(evaluation: dict, path: str | Path) -> None:
    names = CRITERIA + COMPLIANCE_CHECKS
    groups = [evaluation["criteria"].get(n) or evaluation["compliance"].get(n) for n in names]
    p = [g["precision"] for g in groups]
    r = [g["recall"] for g in groups]
    y = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(9, 5.6))
    ax.barh(y - 0.2, p, 0.38, color=BLUE, label="Precision")
    ax.barh(y + 0.2, r, 0.38, color=ORANGE, label="Recall")
    for yi, pv, rv in zip(y, p, r):
        ax.text(pv + 0.01, yi - 0.2, f"{pv:.2f}", va="center", fontsize=8, color=GREY)
        ax.text(rv + 0.01, yi + 0.2, f"{rv:.2f}", va="center", fontsize=8, color=GREY)
    labels = [n.replace("_", " ") + (" (compliance)" if n in COMPLIANCE_CHECKS else "") for n in names]
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.12)
    ax.axhline(len(CRITERIA) - 0.5, color="#c9ced6", lw=1)
    ax.set_xlabel("Score (positive class = missed criterion / compliance violation)")
    ax.set_title(f"Offline QA engine vs. seeded ground truth (n={evaluation['n_calls']} synthetic calls)",
                 fontsize=11, loc="left")
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.12), ncol=2, frameon=False)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def plot_agent_heatmap(rows: list[dict], path: str | Path) -> None:
    mat = np.array([[row[f"pass_{c}"] if row[f"pass_{c}"] is not None else np.nan for c in CRITERIA] for row in rows])
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    im = ax.imshow(mat, cmap="Blues", vmin=0.3, vmax=1.0, aspect="auto")
    ax.set_xticks(range(len(CRITERIA)), [c.replace("_", "\n") for c in CRITERIA], fontsize=8)
    ax.set_yticks(range(len(rows)), [f'{r["agent_id"]} (avg {r["avg_score"]:.0f})' for r in rows], fontsize=8)
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            v = mat[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=8,
                        color="white" if v > 0.75 else "#1d2733")
    fig.colorbar(im, ax=ax, label="Pass rate (engine)")
    ax.set_title("Per-agent QA criterion pass rate — coaching targets are the light cells", fontsize=11, loc="left")
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def plot_holdout_gap(evaluation: dict, path: str | Path) -> None:
    names = CRITERIA + COMPLIANCE_CHECKS
    ho = evaluation["holdout_phrasing"]

    def f1(ev, n):
        return (ev["criteria"].get(n) or ev["compliance"].get(n))["f1"]

    a = [f1(evaluation, n) for n in names]
    b = [f1(ho, n) for n in names]
    y = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(9, 5.6))
    ax.barh(y - 0.2, a, 0.38, color=BLUE, label="Template wording (rules written against it)")
    ax.barh(y + 0.2, b, 0.38, color=GREY, label="Held-out wording (never seen by the rules)")
    ax.set_yticks(y, [n.replace("_", " ") for n in names])
    ax.invert_yaxis()
    ax.set_xlim(0, 1.05)
    ax.set_xlabel("F1 for flagging misses / violations")
    ax.set_title("Rule engine is brittle on unseen phrasing: why the Claude adapter exists", fontsize=11, loc="left")
    ax.legend(loc="upper center", bbox_to_anchor=(0.4, -0.12), ncol=2, frameon=False, fontsize=8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)
