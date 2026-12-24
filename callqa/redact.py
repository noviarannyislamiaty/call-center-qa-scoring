"""PII redaction applied to every transcript BEFORE any scoring or LLM call.

Covers: e-mail addresses (written and spoken "dot/at" form), payment-card-like
numbers (13-19 digits, Luhn-validated so policy/claim numbers survive),
phone numbers (NANP-style written forms and runs of spoken digit words).
Not covered (documented in README): names, dates of birth, street addresses.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, replace

from .models import Call, Turn

_DIGIT_WORD = {"zero": "0", "oh": "0", "one": "1", "two": "2", "three": "3", "four": "4",
               "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9"}

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
SPOKEN_EMAIL_RE = re.compile(
    r"\b[a-z0-9]+(?: (?:dot|underscore|dash) [a-z0-9]+)* at [a-z0-9]+(?: dot [a-z0-9]+)*(?: dot (?:com|org|net|edu|io|co|uk|test))\b",
    re.IGNORECASE,
)
CARD_CANDIDATE_RE = re.compile(r"(?<![\d])(?:\d[ -]?){12,18}\d(?![\d])")
PHONE_RE = re.compile(r"(?<![\d])(?:\+?1[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]?\d{3}[ .-]?\d{4}(?![\d])")
_DW = "|".join(_DIGIT_WORD)
SPOKEN_DIGITS_RE = re.compile(rf"\b(?:{_DW})(?:[ ,-]+(?:{_DW})){{6,}}\b", re.IGNORECASE)


def luhn_ok(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d *= 2
            if d > 9:
                d -= 9
        total += d
        alt = not alt
    return total % 10 == 0


@dataclass
class Redaction:
    start: int
    end: int
    type: str  # EMAIL | CARD | PHONE
    original_len: int


def find_pii(text: str) -> list[Redaction]:
    """Return non-overlapping PII spans in *original* text coordinates."""
    found: list[Redaction] = []

    def add(s: int, e: int, typ: str) -> None:
        if any(not (e <= r.start or s >= r.end) for r in found):
            return
        found.append(Redaction(s, e, typ, e - s))

    for m in EMAIL_RE.finditer(text):
        add(m.start(), m.end(), "EMAIL")
    for m in SPOKEN_EMAIL_RE.finditer(text):
        add(m.start(), m.end(), "EMAIL")
    for m in CARD_CANDIDATE_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group())
        if 13 <= len(digits) <= 19 and luhn_ok(digits):
            add(m.start(), m.end(), "CARD")
    for m in SPOKEN_DIGITS_RE.finditer(text):
        words = re.findall(r"[a-z]+", m.group().lower())
        digits = "".join(_DIGIT_WORD[w] for w in words)
        typ = "CARD" if len(digits) >= 13 and luhn_ok(digits) else "PHONE"
        add(m.start(), m.end(), typ)
    for m in PHONE_RE.finditer(text):
        add(m.start(), m.end(), "PHONE")
    return sorted(found, key=lambda r: r.start)


def redact_text(text: str) -> tuple[str, list[Redaction]]:
    spans = find_pii(text)
    out, pos = [], 0
    for r in spans:
        out.append(text[pos:r.start])
        out.append(f"[{r.type}]")
        pos = r.end
    out.append(text[pos:])
    return "".join(out), spans


def redact_call(call: Call) -> tuple[Call, list[dict]]:
    """Return a redacted copy of the call and the list of spans removed.

    Span offsets refer to the original (un-redacted) text of each turn; the
    original characters themselves are never stored in the result.
    """
    new_turns: list[Turn] = []
    log: list[dict] = []
    for i, t in enumerate(call.turns):
        red, spans = redact_text(t.text)
        new_turns.append(replace(t, text=red))
        log.extend({"turn": i, "start": r.start, "end": r.end, "type": r.type} for r in spans)
    return replace(call, turns=new_turns), log
