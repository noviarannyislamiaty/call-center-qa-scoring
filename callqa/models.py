"""Core data structures shared by every module."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Optional

AGENT = "AGENT"
CUSTOMER = "CUSTOMER"


def fmt_ts(seconds: float) -> str:
    """Format seconds as mm:ss (or h:mm:ss for long calls)."""
    seconds = max(0, int(round(seconds)))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


@dataclass
class Turn:
    speaker: str  # "AGENT" or "CUSTOMER"
    start: float  # seconds from call start
    end: float
    text: str

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)

    @classmethod
    def from_dict(cls, d: dict) -> "Turn":
        return cls(
            speaker=str(d["speaker"]).upper(),
            start=float(d["start"]),
            end=float(d["end"]),
            text=str(d["text"]),
        )


@dataclass
class Call:
    call_id: str
    turns: list[Turn]
    agent_id: str = "UNKNOWN"
    agent_name: str = ""
    scenario: str = ""
    ground_truth: Optional[dict[str, Any]] = None

    def to_dict(self) -> dict:
        d = asdict(self)
        if d.get("ground_truth") is None:
            d.pop("ground_truth", None)
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Call":
        return cls(
            call_id=str(d.get("call_id", "call")),
            turns=[Turn.from_dict(t) for t in d["turns"]],
            agent_id=str(d.get("agent_id", "UNKNOWN")),
            agent_name=str(d.get("agent_name", "")),
            scenario=str(d.get("scenario", "")),
            ground_truth=d.get("ground_truth"),
        )


@dataclass
class Evidence:
    turn_index: int
    timestamp: str
    speaker: str
    quote: str


@dataclass
class CriterionResult:
    name: str
    met: Optional[bool]  # None = not applicable
    weight: float
    evidence: list[Evidence] = field(default_factory=list)
    note: str = ""


@dataclass
class ComplianceResult:
    name: str
    passed: bool
    severity: str  # "critical" | "major"
    evidence: list[Evidence] = field(default_factory=list)
    note: str = ""
