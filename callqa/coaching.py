"""Per-agent aggregation and coaching report (Markdown + CSV rows)."""
from __future__ import annotations

from collections import defaultdict
from statistics import mean

from .scorecard import COMPLIANCE_CHECKS, CRITERIA

TIPS = {
    "greeting": "Open every call with a salutation, the company name and your first name.",
    "identity_verification": "Run the two-factor ID check (name + DOB/postcode/policy no.) before touching the account.",
    "empathy": "Acknowledge the customer's feeling in one sentence before moving to the fix.",
    "disclosure": "Read the recording disclosure word for word in the opening.",
    "hold_etiquette": "Ask permission before a hold and thank the customer when you return.",
    "resolution_confirmation": "Ask 'Does that fully resolve your question?' before closing.",
    "closing": "Close with a thank-you and the company name; avoid abrupt 'bye'.",
    "disclosure_timely": "Disclosure must be read within the first 60 seconds.",
    "verified_before_account_details": "Never read policy, claim or payment details before ID is verified.",
    "no_prohibited_promise": "Do not guarantee claim outcomes; say the adjuster decides.",
}


def agent_summary(reports: list[dict]) -> list[dict]:
    by_agent: dict[str, list[dict]] = defaultdict(list)
    for r in reports:
        by_agent[r["agent_id"]].append(r)
    rows = []
    for agent_id, rs in sorted(by_agent.items()):
        row = {
            "agent_id": agent_id,
            "agent_name": rs[0].get("agent_name", ""),
            "calls": len(rs),
            "avg_score": round(mean(r["score"] for r in rs), 1),
            "avg_final_score": round(mean(r["final_score"] for r in rs), 1),
            "critical_fail_rate": round(sum(r["critical_fail"] for r in rs) / len(rs), 3),
            "avg_agent_talk_ratio": round(mean(r["metrics"]["agent_talk_ratio"] for r in rs), 3),
            "interruptions_per_call": round(mean(r["metrics"]["agent_interruptions"] for r in rs), 2),
            "silence_s_per_call": round(mean(r["metrics"]["silence_total_s"] for r in rs), 1),
        }
        for c in CRITERIA:
            vals = [r["criteria"][c]["met"] for r in rs if r["criteria"][c]["met"] is not None]
            row[f"pass_{c}"] = round(sum(vals) / len(vals), 3) if vals else None
        for c in COMPLIANCE_CHECKS:
            row[f"violations_{c}"] = sum(not r["compliance"][c]["passed"] for r in rs)
        rows.append(row)
    return rows


def _example(rs: list[dict], key: str, compliance: bool) -> str:
    for r in rs:
        item = r["compliance" if compliance else "criteria"][key]
        failed = (not item["passed"]) if compliance else item["met"] is False
        if failed:
            ev = item["evidence"][0] if item["evidence"] else None
            if ev:
                return f'{r["call_id"]} @ {ev["timestamp"]} — "{ev["quote"]}"'
            return f'{r["call_id"]} — {item["note"]}'
    return ""


def coaching_markdown(reports: list[dict]) -> str:
    rows = agent_summary(reports)
    by_agent: dict[str, list[dict]] = defaultdict(list)
    for r in reports:
        by_agent[r["agent_id"]].append(r)
    team = {c: mean(row[f"pass_{c}"] for row in rows if row[f"pass_{c}"] is not None) for c in CRITERIA}
    lines = ["# Agent coaching report", "",
             "Client: Quillfern Mutual help desk (fictional). Data: synthetic transcripts.", "",
             "| Agent | Calls | Avg QA score | Critical-fail rate | Talk ratio | Interruptions/call |",
             "|---|---|---|---|---|---|"]
    for row in rows:
        lines.append(f'| {row["agent_id"]} {row["agent_name"]} | {row["calls"]} | {row["avg_score"]} | '
                     f'{row["critical_fail_rate"]:.0%} | {row["avg_agent_talk_ratio"]:.2f} | {row["interruptions_per_call"]} |')
    for row in rows:
        rs = by_agent[row["agent_id"]]
        gaps = sorted(((row[f"pass_{c}"] - team[c], c) for c in CRITERIA if row[f"pass_{c}"] is not None))
        focus = [c for d, c in gaps if row[f"pass_{c}"] < 0.9][:2]
        lines += ["", f'## {row["agent_id"]} — {row["agent_name"]}', ""]
        if not focus and not any(row[f"violations_{c}"] for c in COMPLIANCE_CHECKS):
            lines.append("- No coaching focus: all criteria at or above 90% pass rate. Use as a peer mentor.")
        for c in focus:
            lines.append(f'- **{c}**: {row[f"pass_{c}"]:.0%} pass (team {team[c]:.0%}). {TIPS[c]}')
            ex = _example(rs, c, compliance=False)
            if ex:
                lines.append(f"  - Example: {ex}")
        for c in COMPLIANCE_CHECKS:
            if row[f"violations_{c}"]:
                lines.append(f'- **Compliance – {c}**: {row[f"violations_{c}"]} call(s). {TIPS[c]}')
                ex = _example(rs, c, compliance=True)
                if ex:
                    lines.append(f"  - Example: {ex}")
        if row["interruptions_per_call"] >= 0.25:
            lines.append(f'- **Listening**: {row["interruptions_per_call"]} interruptions per call. Let the customer finish.')
    return "\n".join(lines) + "\n"
