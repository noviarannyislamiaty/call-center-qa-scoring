"""Command-line interface.

    python -m callqa generate --n 300 --seed 42 --out data/synthetic_calls.jsonl
    python -m callqa score data/sample_transcript.txt
    python -m callqa evaluate data/synthetic_calls.jsonl
    python -m callqa coach data/synthetic_calls.jsonl --out reports/coaching_report.md
    python -m callqa demo            # everything + charts + docs/metrics.json
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from .coaching import agent_summary, coaching_markdown
from .evaluate import evaluate_redaction, evaluate_scores
from .models import Call
from .scorecard import OfflineScorer
from .synth import generate_calls, load_jsonl, save_jsonl
from .transcript_io import parse_text_transcript


def _scorer(engine: str):
    if engine == "claude":
        from .llm import ClaudeScorer

        return ClaudeScorer()
    return OfflineScorer()


def _load_any(path: str) -> list[Call]:
    p = Path(path)
    if p.suffix == ".jsonl":
        return load_jsonl(p)
    if p.suffix == ".json":
        data = json.loads(p.read_text(encoding="utf-8"))
        return [Call.from_dict(d) for d in (data if isinstance(data, list) else [data])]
    return [parse_text_transcript(p.read_text(encoding="utf-8"), call_id=p.stem)]


def _summary_line(r: dict) -> str:
    flags = [k for k, v in r["criteria"].items() if v["met"] is False]
    viol = [k for k, v in r["compliance"].items() if not v["passed"]]
    return (f'{r["call_id"]} agent={r["agent_id"]} score={r["score"]} final={r["final_score"]} '
            f'missed={flags or "-"} violations={viol or "-"}')


def run_demo(root: Path, n: int = 300, seed: int = 42) -> dict:
    from .charts import plot_agent_heatmap, plot_agreement, plot_holdout_gap

    calls = generate_calls(n, seed)
    save_jsonl(calls, root / "data" / "synthetic_calls.jsonl")
    scorer = OfflineScorer()
    reports = [scorer.score(c) for c in calls]
    ev = evaluate_scores(calls, reports)
    ev["redaction"] = evaluate_redaction(calls)
    # stress test: same pipeline on phrasings the rules were never tuned on
    hold_calls = generate_calls(n, seed + 1000, holdout=True)
    hold_reports = [scorer.score(c) for c in hold_calls]
    ev["holdout_phrasing"] = evaluate_scores(hold_calls, hold_reports)
    rows = agent_summary(reports)
    (root / "docs").mkdir(exist_ok=True)
    (root / "reports").mkdir(exist_ok=True)
    (root / "docs" / "metrics.json").write_text(json.dumps(ev, indent=2), encoding="utf-8")
    (root / "reports" / "coaching_report.md").write_text(coaching_markdown(reports), encoding="utf-8")
    with (root / "reports" / "agent_summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (root / "reports" / "example_scorecard.json").write_text(json.dumps(reports[0], indent=2), encoding="utf-8")
    plot_agreement(ev, root / "docs" / "precision_recall_by_criterion.png")
    plot_agent_heatmap(rows, root / "docs" / "agent_pass_rate_heatmap.png")
    plot_holdout_gap(ev, root / "docs" / "holdout_phrasing_gap.png")
    return ev


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="callqa", description="Call Center QA Scorecard & Compliance AI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate", help="generate synthetic labelled calls")
    g.add_argument("--n", type=int, default=300)
    g.add_argument("--seed", type=int, default=42)
    g.add_argument("--out", default="data/synthetic_calls.jsonl")

    s = sub.add_parser("score", help="score a .txt/.json/.jsonl transcript")
    s.add_argument("path")
    s.add_argument("--engine", choices=["offline", "claude"], default="offline")
    s.add_argument("--out", help="write full JSON reports here")

    e = sub.add_parser("evaluate", help="agreement vs ground truth")
    e.add_argument("path")

    c = sub.add_parser("coach", help="per-agent coaching report")
    c.add_argument("path")
    c.add_argument("--out", default="reports/coaching_report.md")

    d = sub.add_parser("demo", help="generate, score, evaluate, chart")
    d.add_argument("--n", type=int, default=300)
    d.add_argument("--seed", type=int, default=42)
    d.add_argument("--root", default=".")

    a = ap.parse_args(argv)
    if a.cmd == "generate":
        save_jsonl(generate_calls(a.n, a.seed), a.out)
        print(f"wrote {a.n} calls to {a.out}")
    elif a.cmd == "score":
        scorer = _scorer(a.engine)
        reports = [scorer.score(call) for call in _load_any(a.path)]
        for r in reports:
            print(_summary_line(r))
        if a.out:
            Path(a.out).write_text(json.dumps(reports if len(reports) > 1 else reports[0], indent=2), encoding="utf-8")
        elif len(reports) == 1:
            print(json.dumps({k: reports[0][k] for k in ("criteria", "compliance", "metrics", "redactions")}, indent=2))
    elif a.cmd == "evaluate":
        calls = _load_any(a.path)
        if not all(c.ground_truth for c in calls):
            print("evaluate needs calls with ground_truth", file=sys.stderr)
            return 2
        reports = [OfflineScorer().score(cl) for cl in calls]
        ev = evaluate_scores(calls, reports)
        ev["redaction"] = evaluate_redaction(calls)
        print(json.dumps(ev, indent=2))
    elif a.cmd == "coach":
        reports = [OfflineScorer().score(cl) for cl in _load_any(a.path)]
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(coaching_markdown(reports), encoding="utf-8")
        print(f"wrote {a.out}")
    elif a.cmd == "demo":
        ev = run_demo(Path(a.root), a.n, a.seed)
        print(f'{"criterion":28s} precision recall  f1')
        for k, v in list(ev["criteria"].items()) + list(ev["compliance"].items()):
            print(f'{k:28s} {v["precision"]:.3f}     {v["recall"]:.3f}   {v["f1"]:.3f}')
        print("redaction recall:", ev["redaction"]["recall"], "precision:", ev["redaction"]["precision"])
        print("held-out phrasing (unseen wording):")
        ho = ev["holdout_phrasing"]
        for k, v in list(ho["criteria"].items()) + list(ho["compliance"].items()):
            print(f'{k:28s} {v["precision"]:.3f}     {v["recall"]:.3f}   {v["f1"]:.3f}')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
