"""Talk-time ratio, interruptions and silence metrics from timed turns."""
from __future__ import annotations

from .models import AGENT, CUSTOMER, Call

SILENCE_THRESHOLD_S = 3.0     # a gap longer than this counts as silence
HOLD_THRESHOLD_S = 20.0       # a gap longer than this is treated as a hold
INTERRUPT_OVERLAP_S = 0.3     # minimum overlap to count as an interruption


def conversation_metrics(call: Call) -> dict:
    turns = sorted(call.turns, key=lambda t: t.start)
    talk = {AGENT: 0.0, CUSTOMER: 0.0}
    for t in turns:
        talk[t.speaker] = talk.get(t.speaker, 0.0) + t.duration
    total_talk = talk[AGENT] + talk[CUSTOMER]

    interruptions = {AGENT: 0, CUSTOMER: 0}
    silences, holds = [], []
    latest_end = turns[0].end if turns else 0.0
    prev = turns[0] if turns else None
    for t in turns[1:]:
        if t.speaker != prev.speaker and t.start < prev.end - INTERRUPT_OVERLAP_S:
            interruptions[t.speaker] = interruptions.get(t.speaker, 0) + 1
        gap = t.start - latest_end
        if gap >= HOLD_THRESHOLD_S:
            holds.append(round(gap, 1))
        elif gap >= SILENCE_THRESHOLD_S:
            silences.append(round(gap, 1))
        latest_end = max(latest_end, t.end)
        prev = t

    duration = (turns[-1].end - turns[0].start) if turns else 0.0
    return {
        "duration_s": round(duration, 1),
        "agent_talk_s": round(talk[AGENT], 1),
        "customer_talk_s": round(talk[CUSTOMER], 1),
        "agent_talk_ratio": round(talk[AGENT] / total_talk, 3) if total_talk else 0.0,
        "agent_interruptions": interruptions[AGENT],
        "customer_interruptions": interruptions[CUSTOMER],
        "silence_events": len(silences),
        "silence_total_s": round(sum(silences), 1),
        "longest_silence_s": max(silences) if silences else 0.0,
        "hold_events": len(holds),
        "hold_total_s": round(sum(holds), 1),
    }
