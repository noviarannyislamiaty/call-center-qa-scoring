"""Read plain-text transcripts like:

    [00:00 - 00:05] AGENT: Thank you for calling ...
    [00:05] CUSTOMER: Hi, I ...

If only a start time is given, the end time is the next line's start (or
start + words/2.5 s for the last line).
"""
from __future__ import annotations

import re

from .models import Call, Turn

LINE_RE = re.compile(
    r"^\s*\[(?P<start>[\d:.]+)(?:\s*-\s*(?P<end>[\d:.]+))?\]\s*(?P<spk>[A-Za-z_]+)\s*:\s*(?P<text>.*)$"
)
SPEAKER_MAP = {"AGENT": "AGENT", "REP": "AGENT", "A": "AGENT", "CUSTOMER": "CUSTOMER", "CALLER": "CUSTOMER", "C": "CUSTOMER"}


def parse_ts(s: str) -> float:
    parts = [float(p) for p in s.split(":")]
    secs = 0.0
    for p in parts:
        secs = secs * 60 + p
    return secs


def parse_text_transcript(text: str, call_id: str = "call", agent_id: str = "UNKNOWN") -> Call:
    rows = []
    for ln in text.splitlines():
        m = LINE_RE.match(ln)
        if not m:
            continue
        spk = SPEAKER_MAP.get(m["spk"].upper())
        if spk is None:
            raise ValueError(f"Unknown speaker label: {m['spk']}")
        rows.append([parse_ts(m["start"]), parse_ts(m["end"]) if m["end"] else None, spk, m["text"].strip()])
    if not rows:
        raise ValueError("No transcript lines found")
    turns = []
    for i, (s, e, spk, txt) in enumerate(rows):
        if e is None:
            e = rows[i + 1][0] if i + 1 < len(rows) else s + max(1.0, len(txt.split()) / 2.5)
        turns.append(Turn(spk, s, e, txt))
    return Call(call_id=call_id, turns=turns, agent_id=agent_id)
