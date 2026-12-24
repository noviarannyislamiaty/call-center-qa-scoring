from callqa.evaluate import evaluate_redaction
from callqa.redact import find_pii, luhn_ok, redact_call, redact_text


def test_luhn():
    assert luhn_ok("4111111111111111")
    assert not luhn_ok("4111111111111112")


def test_card_redacted_in_all_formats():
    for card in ["4111 1111 1111 1111", "4111-1111-1111-1111", "4111111111111111"]:
        red, spans = redact_text(f"My card is {card} thanks")
        assert red == "My card is [CARD] thanks"
        assert spans[0].type == "CARD"


def test_policy_number_not_luhn_is_kept():
    # 16 digits but fails Luhn -> must NOT be treated as a card
    text = "the policy number is QM 4111 1111 1111 1112"
    red, spans = redact_text(text)
    assert "[CARD]" not in red and "4111 1111 1111 1112" in red


def test_phone_formats():
    for ph in ["(555) 014 2231", "555-014-2231", "+1 555 014 2231", "555.014.2231"]:
        red, _ = redact_text(f"call me on {ph}.")
        assert red == "call me on [PHONE].", ph


def test_spoken_phone_digits():
    red, spans = redact_text("it's five five five zero one four two two three one okay")
    assert red == "it's [PHONE] okay"


def test_emails_written_and_spoken():
    assert redact_text("mail rowan.ash12@example.com now")[0] == "mail [EMAIL] now"
    assert redact_text("it's rowan dot ash at example dot com")[0] == "it's [EMAIL]"


def test_amounts_dates_claim_refs_survive():
    text = "Claim CLM-48213977 for $142.50 on the 3rd of May 1984."
    assert find_pii(text) == []


def test_redact_call_keeps_timing_and_drops_raw(bad_call):
    red, log = redact_call(bad_call)
    assert [t.start for t in red.turns] == [t.start for t in bad_call.turns]
    assert all("4111" not in t.text for t in red.turns)
    assert log == [{"turn": 3, "start": 20, "end": 39, "type": "CARD"}]


def test_redaction_recall_on_synthetic(synth_calls):
    ev = evaluate_redaction(synth_calls)
    assert ev["gt_spans"] > 50
    assert ev["recall"] >= 0.98
    assert ev["precision"] >= 0.98
