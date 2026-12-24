"""Optional Anthropic Claude adapter for the QA scorecard.

* Only used when ANTHROPIC_API_KEY is set AND the caller picks engine="claude".
* The transcript is PII-redacted before the prompt is built.
* Conversation metrics and compliance checks stay deterministic; Claude only
  judges the seven scorecard criteria, and must return turn indices as evidence.
* Never called in the test-suite (tests cover prompt building and parsing only).
"""
from __future__ import annotations

import json
import os
import re
from typing import Optional

from .models import Call, CriterionResult, Evidence, fmt_ts
from .redact import redact_call
from .scorecard import CRITERIA, WEIGHTS, build_report, compliance_checks

DEFAULT_MODEL = "claude-sonnet-5-5"
API_URL = "https://api.anthropic.com/v1/messages"

RUBRIC = {
    "greeting": "Agent opens with a salutation AND introduces the company or themselves.",
    "identity_verification": "Agent verifies the caller's identity (e.g. name + DOB/postcode/policy no.).",
    "empathy": "Agent makes at least one genuine empathy statement acknowledging the customer's feelings.",
    "disclosure": "Agent reads a call-recording disclosure.",
    "hold_etiquette": "If a hold happens: agent asks permission first AND thanks the customer after. null if no hold.",
    "resolution_confirmation": "Agent asks whether the issue is resolved / question answered.",
    "closing": "Agent closes politely (thanks for calling / have a good day).",
}


def build_prompt(redacted: Call) -> str:
    lines = [f"[{i}] {fmt_ts(t.start)} {t.speaker}: {t.text}" for i, t in enumerate(redacted.turns)]
    rubric = "\n".join(f"- {k}: {v}" for k, v in RUBRIC.items())
    return (
        "You are a contact-center QA auditor for an insurance help desk.\n"
        "Score the transcript against each criterion. Respond with JSON only, shaped as\n"
        '{"criteria": {"<name>": {"met": true|false|null, "evidence_turn": <int or null>, "reason": "<short>"}}}\n\n'
        f"Criteria:\n{rubric}\n\nTranscript (PII already redacted):\n" + "\n".join(lines)
    )


def parse_response(text: str, redacted: Call) -> list[CriterionResult]:
    """Parse Claude's JSON into CriterionResults. Unknown/missing -> met=False with note."""
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        raise ValueError("No JSON object in model response")
    data = json.loads(m.group())["criteria"]
    out = []
    for name in CRITERIA:
        item = data.get(name, {})
        met = item.get("met", False)
        met = None if met is None else bool(met)
        ev = []
        idx = item.get("evidence_turn")
        if isinstance(idx, int) and 0 <= idx < len(redacted.turns):
            t = redacted.turns[idx]
            ev.append(Evidence(idx, fmt_ts(t.start), t.speaker, t.text[:160]))
        out.append(CriterionResult(name, met, WEIGHTS[name], ev, str(item.get("reason", ""))))
    return out


class ClaudeScorer:
    name = "claude"

    def __init__(self, model: str = DEFAULT_MODEL, api_key: Optional[str] = None, timeout: float = 60.0):
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set; use the offline engine instead.")
        self.model = model
        self.timeout = timeout

    @staticmethod
    def available() -> bool:
        return bool(os.environ.get("ANTHROPIC_API_KEY"))

    def _complete(self, prompt: str) -> str:
        try:  # prefer the official SDK if installed
            import anthropic  # type: ignore

            client = anthropic.Anthropic(api_key=self.api_key, timeout=self.timeout)
            msg = client.messages.create(model=self.model, max_tokens=1500,
                                         messages=[{"role": "user", "content": prompt}])
            return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        except ImportError:
            import httpx

            r = httpx.post(API_URL, timeout=self.timeout, headers={
                "x-api-key": self.api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                json={"model": self.model, "max_tokens": 1500, "messages": [{"role": "user", "content": prompt}]})
            r.raise_for_status()
            return "".join(b.get("text", "") for b in r.json()["content"] if b.get("type") == "text")

    def score(self, call: Call) -> dict:
        red, log = redact_call(call)
        criteria = parse_response(self._complete(build_prompt(red)), red)
        return build_report(red, criteria, compliance_checks(red), log, f"claude:{self.model}")
