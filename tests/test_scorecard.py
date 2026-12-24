from callqa.scorecard import CRITERIA, WEIGHTS, OfflineScorer, weighted_score
from callqa.models import CriterionResult
from tests.conftest import make_call


def test_weights_sum_to_100():
    assert sum(WEIGHTS.values()) == 100


def test_good_call_passes_everything(good_call):
    r = OfflineScorer().score(good_call)
    assert all(r["criteria"][c]["met"] for c in CRITERIA), r["criteria"]
    assert all(v["passed"] for v in r["compliance"].values())
    assert r["score"] == 100.0 and r["final_score"] == 100.0 and not r["critical_fail"]


def test_bad_call_flags_and_critical_fail(bad_call):
    r = OfflineScorer().score(bad_call)
    for c in ["greeting", "identity_verification", "empathy", "disclosure", "hold_etiquette",
              "resolution_confirmation", "closing"]:
        assert r["criteria"][c]["met"] is False, c
    assert not r["compliance"]["verified_before_account_details"]["passed"]
    assert not r["compliance"]["no_prohibited_promise"]["passed"]
    assert r["critical_fail"] and r["final_score"] == 0.0


def test_evidence_has_quote_and_timestamp(bad_call):
    r = OfflineScorer().score(bad_call)
    ev = r["compliance"]["no_prohibited_promise"]["evidence"][0]
    assert ev["timestamp"] == "01:33" and "guarantee" in ev["quote"] and ev["speaker"] == "AGENT"
    ev2 = r["compliance"]["verified_before_account_details"]["evidence"][0]
    assert ev2["timestamp"] == "00:08"


def test_scoring_runs_on_redacted_text(bad_call):
    r = OfflineScorer().score(bad_call)
    assert all("4111" not in t["text"] for t in r["redacted_transcript"])
    assert r["redactions"]["by_type"]["CARD"] == 1


def test_negated_promise_is_not_a_violation():
    call = make_call([("AGENT", 0, 4, "I can't guarantee the outcome, but the adjuster will review it."),
                      ("AGENT", 5, 9, "I'm not able to promise approval, that's the adjuster's decision.")])
    r = OfflineScorer().score(call)
    assert r["compliance"]["no_prohibited_promise"]["passed"]


def test_hold_na_when_no_hold(good_call):
    call = make_call([(t.speaker, t.start, t.end, t.text) for t in good_call.turns if t.start < 50 or t.start > 110])
    # rebuild without the 53s gap: shift late turns earlier
    for t in call.turns:
        if t.start > 100:
            t.start -= 60
            t.end -= 60
    r = OfflineScorer().score(call)
    assert r["criteria"]["hold_etiquette"]["met"] is None
    assert r["score"] == 100.0  # N/A weight is redistributed


def test_hold_without_thanks_fails(good_call):
    good_call.turns[10].text = "Right, I'm back."
    r = OfflineScorer().score(good_call)
    h = r["criteria"]["hold_etiquette"]
    assert h["met"] is False and "thank-you" in h["note"]
    assert h["evidence"][0]["quote"] == "Right, I'm back."


def test_late_disclosure_is_compliance_failure_but_criterion_met(good_call):
    good_call.turns[0].text = "Thank you for calling Quillfern Mutual, my name is Ilse."
    good_call.turns[11].text += " Oh, and this call may be recorded for quality and training purposes."
    r = OfflineScorer().score(good_call)
    assert r["criteria"]["disclosure"]["met"] is True
    assert not r["compliance"]["disclosure_timely"]["passed"]
    assert "late" in r["compliance"]["disclosure_timely"]["note"]


def test_weighted_score_redistributes_na():
    crit = [CriterionResult("a", True, 30), CriterionResult("b", False, 10), CriterionResult("c", None, 60)]
    assert weighted_score(crit) == 75.0


def test_scoring_is_deterministic(synth_calls):
    s = OfflineScorer()
    assert [s.score(c)["score"] for c in synth_calls[:20]] == [s.score(c)["score"] for c in synth_calls[:20]]
