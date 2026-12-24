"""Deterministic offline QA scorecard + compliance engine (rule based).

All checks run on the *redacted* transcript. Every result carries evidence:
the turn index, mm:ss timestamp, speaker and a short quote.
"""
from __future__ import annotations

import re
from dataclasses import asdict
from typing import Callable, Optional

from .conversation_metrics import HOLD_THRESHOLD_S, conversation_metrics
from .models import AGENT, Call, ComplianceResult, CriterionResult, Evidence, Turn, fmt_ts
from .redact import redact_call

WEIGHTS = {
    "greeting": 10,
    "identity_verification": 20,
    "empathy": 15,
    "disclosure": 15,
    "hold_etiquette": 10,
    "resolution_confirmation": 15,
    "closing": 15,
}
CRITERIA = list(WEIGHTS)
COMPLIANCE_CHECKS = ["disclosure_timely", "verified_before_account_details", "no_prohibited_promise"]
DISCLOSURE_DEADLINE_S = 60.0


def _rx(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE)


SALUTATION = _rx(r"\b(hello|hi|hey|good (morning|afternoon|evening)|morning|thank(s| you) for calling|welcome)\b")
INTRO = _rx(r"\b(my name('s| is)|this is \w+|i'm \w+|\w+ (here|speaking)|you've reached|you're through to)\b")
COMPANY = _rx(r"\bquill\s?fern\b")
DISCLOSURE = _rx(r"\b(call|calls|conversation)\b[^.?!]*\b(recorded|recording|monitored)\b")
VERIFY_ASK = _rx(r"\b(verify|confirm|security|can i (get|have|take))\b[^.?!]*\b(date of birth|policy number|postcode|address|identity)\b")
VERIFY_DONE = _rx(r"\b(you're verified|i've verified|that matches)\b")
ACCOUNT_DETAIL = _rx(r"\b(your (policy|claim|premium)|last payment|i can see your|i see the)\b[^.?!]*(\$\s?\d|\d{1,2}(st|nd|rd|th)\b|showing as|CLM-)")
EMPATHY = _rx(
    r"\b(sorry to hear|sorry (you|for|about)|i (completely |totally )?understand|i can (only )?imagine|that sounds"
    r"|must be (so |really )?(difficult|frustrating|stressful|hard)|appreciate your patience|i hear you|i apologi[sz]e)\b"
)
HOLD_WORD = _rx(r"\b(hold|hang on|one sec|one moment)\b")
HOLD_PERMISSION = _rx(r"\b(would you mind|may i|can i|could i|is it (okay|ok|alright))\b[^.?!]*\b(hold|wait)\b")
HOLD_THANKS = _rx(r"\bthank(s| you)( so much)? for (holding|waiting|your patience)\b")
RESOLUTION_Q = _rx(r"\b(resolve[sd]?|answered|sorted|solve[sd]?|happy with|does that (help|make sense)|clear(ed)? (that )?up)\b")
CLOSING = _rx(r"\b(thank(s| you) for (calling|your time|contacting)|have a (great|good|lovely|nice) (day|afternoon|evening|weekend)|take care)\b")
PROMISE = _rx(r"\b(guarantee[sd]?|definitely be covered|one hundred percent|100 ?%|no way they('ll| will) deny|promise)\b")
NEGATION = _rx(r"\b(can't|cannot|can not|not able to|unable to|won't|couldn't)\b(\s+\w+){0,3}\s*$")


def _ev(call: Call, i: int, maxlen: int = 160) -> Evidence:
    t = call.turns[i]
    q = t.text if len(t.text) <= maxlen else t.text[: maxlen - 1] + "…"
    return Evidence(turn_index=i, timestamp=fmt_ts(t.start), speaker=t.speaker, quote=q)


def _agent_turns(call: Call) -> list[tuple[int, Turn]]:
    return [(i, t) for i, t in enumerate(call.turns) if t.speaker == AGENT]


def _first(call: Call, pred: Callable[[Turn], bool], turns=None) -> Optional[int]:
    for i, t in (turns if turns is not None else _agent_turns(call)):
        if pred(t):
            return i
    return None


# ------------------------------------------------------------------ criteria
def check_greeting(call: Call) -> CriterionResult:
    agent = _agent_turns(call)[:2]
    for i, t in agent:
        if t.start > 20:
            break
        if SALUTATION.search(t.text) and (INTRO.search(t.text) or COMPANY.search(t.text)):
            return CriterionResult("greeting", True, WEIGHTS["greeting"], [_ev(call, i)])
    ev = [_ev(call, agent[0][0])] if agent else []
    return CriterionResult("greeting", False, WEIGHTS["greeting"], ev,
                           "Opening lacks a salutation plus company/agent introduction.")


def check_identity(call: Call) -> CriterionResult:
    i = _first(call, lambda t: bool(VERIFY_ASK.search(t.text) or VERIFY_DONE.search(t.text)))
    if i is None:
        return CriterionResult("identity_verification", False, WEIGHTS["identity_verification"], [],
                               "No identity verification step found.")
    return CriterionResult("identity_verification", True, WEIGHTS["identity_verification"], [_ev(call, i)])


def check_empathy(call: Call) -> CriterionResult:
    hits = [i for i, t in _agent_turns(call) if EMPATHY.search(t.text)]
    if hits:
        return CriterionResult("empathy", True, WEIGHTS["empathy"], [_ev(call, i) for i in hits[:2]])
    return CriterionResult("empathy", False, WEIGHTS["empathy"], [], "No empathy statement detected.")


def check_disclosure(call: Call) -> CriterionResult:
    i = _first(call, lambda t: bool(DISCLOSURE.search(t.text)))
    if i is None:
        return CriterionResult("disclosure", False, WEIGHTS["disclosure"], [], "Recording disclosure not read.")
    return CriterionResult("disclosure", True, WEIGHTS["disclosure"], [_ev(call, i)])


def _hold_events(call: Call) -> list[int]:
    """Indices of turns that come back after a hold-length gap."""
    idx, latest_end = [], None
    for i, t in enumerate(call.turns):
        if latest_end is not None and t.start - latest_end >= HOLD_THRESHOLD_S:
            idx.append(i)
        latest_end = t.end if latest_end is None else max(latest_end, t.end)
    return idx


def check_hold(call: Call) -> CriterionResult:
    returns = _hold_events(call)
    if not returns:
        return CriterionResult("hold_etiquette", None, WEIGHTS["hold_etiquette"], [], "No hold detected (N/A).")
    ok, evidence, notes = True, [], []
    for r in returns:
        before = [i for i, t in _agent_turns(call) if i < r and r - i <= 3 and HOLD_WORD.search(t.text)]
        ask = before[-1] if before else None
        back = next((i for i, t in _agent_turns(call) if i >= r), None)
        ask_ok = ask is not None and bool(HOLD_PERMISSION.search(call.turns[ask].text))
        back_ok = back is not None and bool(HOLD_THANKS.search(call.turns[back].text))
        if not ask_ok:
            notes.append("hold placed without asking permission")
        if not back_ok:
            notes.append("no thank-you after the hold")
        ok = ok and ask_ok and back_ok
        # failing turn first so reviewers see the problem quote straight away
        order = [(ask, ask_ok), (back, back_ok)]
        order.sort(key=lambda x: x[1])
        evidence += [_ev(call, i) for i, _ in order if i is not None]
    return CriterionResult("hold_etiquette", ok, WEIGHTS["hold_etiquette"], evidence, "; ".join(notes))


def check_resolution(call: Call) -> CriterionResult:
    agent = _agent_turns(call)
    tail = agent[len(agent) // 2:]
    i = _first(call, lambda t: "?" in t.text and bool(RESOLUTION_Q.search(t.text)), tail)
    if i is None:
        return CriterionResult("resolution_confirmation", False, WEIGHTS["resolution_confirmation"], [],
                               "Agent did not confirm the issue was resolved.")
    return CriterionResult("resolution_confirmation", True, WEIGHTS["resolution_confirmation"], [_ev(call, i)])


def check_closing(call: Call) -> CriterionResult:
    last = _agent_turns(call)[-2:]
    i = _first(call, lambda t: bool(CLOSING.search(t.text)), last)
    if i is None:
        ev = [_ev(call, last[-1][0])] if last else []
        return CriterionResult("closing", False, WEIGHTS["closing"], ev, "No branded/polite closing.")
    return CriterionResult("closing", True, WEIGHTS["closing"], [_ev(call, i)])


# ---------------------------------------------------------------- compliance
def compliance_checks(call: Call) -> list[ComplianceResult]:
    res = []
    d = _first(call, lambda t: bool(DISCLOSURE.search(t.text)))
    if d is not None and call.turns[d].start <= DISCLOSURE_DEADLINE_S:
        res.append(ComplianceResult("disclosure_timely", True, "critical", [_ev(call, d)]))
    else:
        note = "Disclosure never read." if d is None else f"Disclosure read late at {fmt_ts(call.turns[d].start)}."
        res.append(ComplianceResult("disclosure_timely", False, "critical",
                                    [_ev(call, d)] if d is not None else [], note))

    v = _first(call, lambda t: bool(VERIFY_ASK.search(t.text) or VERIFY_DONE.search(t.text)))
    a = _first(call, lambda t: bool(ACCOUNT_DETAIL.search(t.text)))
    if a is not None and (v is None or v > a):
        res.append(ComplianceResult("verified_before_account_details", False, "critical", [_ev(call, a)],
                                    "Account details disclosed before identity verification."))
    else:
        res.append(ComplianceResult("verified_before_account_details", True, "critical",
                                    [_ev(call, x) for x in (v, a) if x is not None]))

    bad = []
    for i, t in _agent_turns(call):
        for m in PROMISE.finditer(t.text):
            if not NEGATION.search(t.text[: m.start()]):
                bad.append(i)
                break
    res.append(ComplianceResult("no_prohibited_promise", not bad, "major", [_ev(call, i) for i in bad],
                                "Agent promised an outcome it cannot guarantee." if bad else ""))
    return res


CHECKS = [check_greeting, check_identity, check_empathy, check_disclosure, check_hold, check_resolution, check_closing]


def weighted_score(criteria: list[CriterionResult]) -> float:
    applicable = [c for c in criteria if c.met is not None]
    total = sum(c.weight for c in applicable)
    got = sum(c.weight for c in applicable if c.met)
    return round(100.0 * got / total, 1) if total else 0.0


def build_report(call: Call, criteria: list[CriterionResult], compliance: list[ComplianceResult],
                 redaction_log: list[dict], engine: str) -> dict:
    score = weighted_score(criteria)
    critical_fail = any(not c.passed and c.severity == "critical" for c in compliance)
    return {
        "call_id": call.call_id,
        "agent_id": call.agent_id,
        "agent_name": call.agent_name,
        "engine": engine,
        "score": score,
        "critical_fail": critical_fail,
        "final_score": 0.0 if critical_fail else score,
        "criteria": {c.name: asdict(c) for c in criteria},
        "compliance": {c.name: asdict(c) for c in compliance},
        "metrics": conversation_metrics(call),
        "redactions": {"count": len(redaction_log),
                       "by_type": {t: sum(1 for r in redaction_log if r["type"] == t) for t in ("PHONE", "EMAIL", "CARD")}},
        "redacted_transcript": [
            {"ts": fmt_ts(t.start), "start": t.start, "end": t.end, "speaker": t.speaker, "text": t.text}
            for t in call.turns
        ],
    }


class OfflineScorer:
    """Deterministic rule-based scorer. Default engine; needs no network."""

    name = "offline-rules"

    def score(self, call: Call) -> dict:
        red, log = redact_call(call)  # redaction ALWAYS happens first
        criteria = [chk(red) for chk in CHECKS]
        return build_report(red, criteria, compliance_checks(red), log, self.name)


def score_call(call: Call) -> dict:
    return OfflineScorer().score(call)
