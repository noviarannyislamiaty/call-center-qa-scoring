import json
import os

import pytest
from fastapi.testclient import TestClient

from callqa.api import app
from callqa.cli import main
from callqa.llm import ClaudeScorer, DEFAULT_MODEL, build_prompt, parse_response
from callqa.redact import redact_call
from callqa.transcript_io import parse_text_transcript

client = TestClient(app)
SAMPLE = os.path.join(os.path.dirname(__file__), "..", "data", "sample_transcript.txt")


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_score_endpoint_with_turns(good_call):
    payload = {"call_id": "X", "turns": [t.__dict__ for t in good_call.turns]}
    r = client.post("/score", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body["score"] == 100.0 and body["engine"] == "offline-rules"
    assert "[PHONE]" in body["redacted_transcript"][3]["text"]


def test_score_endpoint_with_text():
    text = open(SAMPLE, encoding="utf-8").read()
    r = client.post("/score", json={"transcript_text": text})
    assert r.status_code == 200 and r.json()["redactions"]["count"] == 2


def test_score_endpoint_validation():
    assert client.post("/score", json={"call_id": "empty"}).status_code == 422
    assert client.post("/score", json={"transcript_text": "no timestamps here"}).status_code == 422


def test_claude_engine_refused_without_key(monkeypatch, good_call):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    r = client.post("/score", json={"turns": [t.__dict__ for t in good_call.turns], "engine": "claude"})
    assert r.status_code == 400
    with pytest.raises(RuntimeError):
        ClaudeScorer()


def test_claude_prompt_is_redacted_and_parsing_works(bad_call):
    red, _ = redact_call(bad_call)
    prompt = build_prompt(red)
    assert "4111" not in prompt and "[CARD]" in prompt
    assert DEFAULT_MODEL == "claude-sonnet-5-5"
    canned = 'Sure: {"criteria": {"greeting": {"met": false, "evidence_turn": 0, "reason": "no intro"},' \
             ' "hold_etiquette": {"met": null}}}'
    res = {c.name: c for c in parse_response(canned, red)}
    assert res["greeting"].met is False and res["greeting"].evidence[0].timestamp == "00:00"
    assert res["hold_etiquette"].met is None
    assert len(res) == 7


def test_text_transcript_parser():
    call = parse_text_transcript("[00:01] AGENT: hi\n[00:04 - 00:06] caller: hello\nnoise line")
    assert [t.speaker for t in call.turns] == ["AGENT", "CUSTOMER"]
    assert call.turns[0].end == 4.0


def test_cli_score_and_demo(tmp_path, capsys):
    assert main(["score", SAMPLE]) == 0
    assert "score=100.0" in capsys.readouterr().out
    assert main(["demo", "--n", "40", "--root", str(tmp_path)]) == 0
    metrics = json.loads((tmp_path / "docs" / "metrics.json").read_text())
    assert "redaction" in metrics and "holdout_phrasing" in metrics
    assert (tmp_path / "docs" / "precision_recall_by_criterion.png").stat().st_size > 10_000
    assert "## A0" in (tmp_path / "reports" / "coaching_report.md").read_text()


def test_asr_adapter_is_optional():
    try:
        import faster_whisper  # noqa: F401
        pytest.skip("faster-whisper installed")
    except ImportError:
        from callqa.asr import FasterWhisperAdapter
        with pytest.raises(ImportError, match="optional"):
            FasterWhisperAdapter()
