"""Agreement evaluation of the QA engine against seeded ground truth.

Positive class = "flagged": a scorecard criterion that was MISSED, or a
compliance check that was VIOLATED. That is what a QA reviewer acts on, so
precision answers "when the engine flags, is it right?" and recall answers
"how many real misses does the engine catch?".
"""
from __future__ import annotations

from typing import Iterable, Optional

from .models import Call
from .redact import find_pii
from .scorecard import COMPLIANCE_CHECKS, CRITERIA


def prf(tp: int, fp: int, fn: int, tn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 1.0
    r = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    n = tp + fp + fn + tn
    po = (tp + tn) / n if n else 1.0
    pe = (((tp + fp) * (tp + fn)) + ((fn + tn) * (fp + tn))) / (n * n) if n else 0.0
    kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
    return {"precision": round(p, 3), "recall": round(r, 3), "f1": round(f1, 3), "accuracy": round(po, 3),
            "kappa": round(kappa, 3), "support_flagged": tp + fn, "n": n, "tp": tp, "fp": fp, "fn": fn, "tn": tn}


def _tally(pairs: Iterable[tuple[bool, bool]]) -> dict:
    tp = fp = fn = tn = 0
    for truth_flag, pred_flag in pairs:
        if truth_flag and pred_flag:
            tp += 1
        elif pred_flag:
            fp += 1
        elif truth_flag:
            fn += 1
        else:
            tn += 1
    return prf(tp, fp, fn, tn)


def evaluate_scores(calls: list[Call], reports: list[dict]) -> dict:
    out: dict = {"criteria": {}, "compliance": {}}
    for name in CRITERIA:
        pairs, na_mismatch = [], 0
        for c, r in zip(calls, reports):
            truth: Optional[bool] = c.ground_truth[name]
            pred: Optional[bool] = r["criteria"][name]["met"]
            if truth is None:
                na_mismatch += pred is not None
                continue
            pairs.append((truth is False, pred is False))
        out["criteria"][name] = _tally(pairs) | {"na_mismatch": na_mismatch}
    for name in COMPLIANCE_CHECKS:
        pairs = [(not c.ground_truth["compliance"][name], not r["compliance"][name]["passed"])
                 for c, r in zip(calls, reports)]
        out["compliance"][name] = _tally(pairs)
    interrupt_err = [abs(c.ground_truth["agent_interruptions"] - r["metrics"]["agent_interruptions"])
                     for c, r in zip(calls, reports)]
    out["agent_interruption_exact_match"] = round(sum(e == 0 for e in interrupt_err) / len(calls), 3)
    out["n_calls"] = len(calls)
    return out


def evaluate_redaction(calls: list[Call]) -> dict:
    """Span-level recall (GT span fully covered) and precision of redactions."""
    gt_total = covered = typed = pred_total = pred_true = 0
    by_type: dict[str, list[int]] = {}
    for c in calls:
        gt = c.ground_truth.get("pii", [])
        preds = {i: find_pii(t.text) for i, t in enumerate(c.turns)}
        for g in gt:
            gt_total += 1
            hit = next((p for p in preds[g["turn"]] if p.start <= g["start"] and p.end >= g["end"]), None)
            stats = by_type.setdefault(g["type"], [0, 0])
            stats[0] += 1
            if hit:
                covered += 1
                stats[1] += 1
                typed += hit.type == g["type"]
        for i, plist in preds.items():
            for p in plist:
                pred_total += 1
                pred_true += any(g["turn"] == i and not (p.end <= g["start"] or p.start >= g["end"]) for g in gt)
    return {
        "gt_spans": gt_total,
        "recall": round(covered / gt_total, 4) if gt_total else 1.0,
        "type_accuracy_on_covered": round(typed / covered, 4) if covered else 1.0,
        "predicted_spans": pred_total,
        "precision": round(pred_true / pred_total, 4) if pred_total else 1.0,
        "recall_by_type": {k: {"n": v[0], "recall": round(v[1] / v[0], 4)} for k, v in sorted(by_type.items())},
    }
