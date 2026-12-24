from callqa.coaching import agent_summary, coaching_markdown
from callqa.scorecard import OfflineScorer


def test_agent_summary_rows(synth_calls):
    reports = [OfflineScorer().score(c) for c in synth_calls]
    rows = agent_summary(reports)
    assert sum(r["calls"] for r in rows) == len(synth_calls)
    assert all(0 <= r["avg_score"] <= 100 for r in rows)


def test_coaching_report_targets_weak_agent(synth_calls):
    reports = [OfflineScorer().score(c) for c in synth_calls]
    md = coaching_markdown(reports)
    a04 = md.split("## A04")[1].split("## A05")[0]
    assert "**" in a04 and "Example:" in a04  # has focus areas with evidence
