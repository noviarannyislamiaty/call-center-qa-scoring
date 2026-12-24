from callqa.evaluate import evaluate_scores, prf
from callqa.scorecard import COMPLIANCE_CHECKS, CRITERIA, OfflineScorer
from callqa.synth import generate_calls, luhn_ok


def test_generator_is_seeded():
    a = [c.to_dict() for c in generate_calls(15, seed=3)]
    b = [c.to_dict() for c in generate_calls(15, seed=3)]
    c = [c.to_dict() for c in generate_calls(15, seed=4)]
    assert a == b and a != c


def test_ground_truth_schema_and_pii_offsets(synth_calls):
    for call in synth_calls:
        gt = call.ground_truth
        assert set(CRITERIA) <= set(gt) and set(COMPLIANCE_CHECKS) == set(gt["compliance"])
        for s in gt["pii"]:
            span = call.turns[s["turn"]].text[s["start"]:s["end"]]
            assert span and s["type"] in {"PHONE", "EMAIL", "CARD"}
            if s["type"] == "CARD":
                assert luhn_ok("".join(ch for ch in span if ch.isdigit()))


def test_turns_are_time_ordered(synth_calls):
    for call in synth_calls:
        starts = [t.start for t in call.turns]
        assert starts == sorted(starts)
        assert all(t.end > t.start for t in call.turns)


def test_prf_math():
    m = prf(tp=8, fp=2, fn=2, tn=88)
    assert m["precision"] == 0.8 and m["recall"] == 0.8 and m["f1"] == 0.8 and m["accuracy"] == 0.96


def test_agreement_floor_on_template_wording(synth_calls):
    reports = [OfflineScorer().score(c) for c in synth_calls]
    ev = evaluate_scores(synth_calls, reports)
    for name in ["greeting", "identity_verification", "disclosure", "closing", "resolution_confirmation"]:
        assert ev["criteria"][name]["f1"] >= 0.9, name
    assert ev["compliance"]["verified_before_account_details"]["recall"] >= 0.9


def test_holdout_wording_degrades_rules():
    """Honesty check: rules were not tuned to the held-out phrasings."""
    calls = generate_calls(120, seed=11, holdout=True)
    ev = evaluate_scores(calls, [OfflineScorer().score(c) for c in calls])
    assert ev["criteria"]["greeting"]["precision"] < 0.6
