"""Optional speech-to-text adapter interface.

The demo and tests start from text transcripts. This module only shows how an
ASR engine would plug in. faster-whisper is NOT installed or run in this
project, and it does not do speaker diarization by itself: the AGENT/CUSTOMER
labels below come from a naive channel assumption (stereo call recording,
channel 0 = agent) that must be validated on real audio.
"""
from __future__ import annotations

from typing import Protocol

from .models import AGENT, CUSTOMER, Call, Turn


class ASRAdapter(Protocol):
    def transcribe(self, audio_path: str) -> Call: ...


class FasterWhisperAdapter:
    """Sketch of a faster-whisper backed adapter (untested, not installed)."""

    def __init__(self, model_size: str = "small", device: str = "cpu"):
        try:
            from faster_whisper import WhisperModel  # type: ignore
        except ImportError as exc:  # pragma: no cover - exercised only when installed
            raise ImportError(
                "faster-whisper is optional and not installed. "
                "Install it yourself (pip install faster-whisper) to transcribe audio."
            ) from exc
        self._model = WhisperModel(model_size, device=device)

    def transcribe_channel(self, audio_path: str, speaker: str) -> list[Turn]:  # pragma: no cover
        segments, _ = self._model.transcribe(audio_path, vad_filter=True)
        return [Turn(speaker, s.start, s.end, s.text.strip()) for s in segments]

    def transcribe_stereo(self, agent_wav: str, customer_wav: str, call_id: str) -> Call:  # pragma: no cover
        turns = self.transcribe_channel(agent_wav, AGENT) + self.transcribe_channel(customer_wav, CUSTOMER)
        return Call(call_id=call_id, turns=sorted(turns, key=lambda t: t.start))
