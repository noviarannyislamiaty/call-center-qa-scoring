from callqa.conversation_metrics import conversation_metrics
from tests.conftest import make_call


def test_talk_ratio_and_durations():
    call = make_call([("AGENT", 0, 6, "a"), ("CUSTOMER", 6.5, 8.5, "b"), ("AGENT", 9, 11, "c")])
    m = conversation_metrics(call)
    assert m["agent_talk_s"] == 8.0 and m["customer_talk_s"] == 2.0
    assert m["agent_talk_ratio"] == 0.8
    assert m["duration_s"] == 11.0


def test_interruptions_attributed_to_interrupter():
    call = make_call([("CUSTOMER", 0, 6, "long complaint"), ("AGENT", 4.5, 7, "cuts in"),
                      ("CUSTOMER", 7.1, 9, "ok"), ("AGENT", 9.5, 10, "fine")])
    m = conversation_metrics(call)
    assert m["agent_interruptions"] == 1 and m["customer_interruptions"] == 0


def test_small_overlap_is_not_interruption():
    call = make_call([("CUSTOMER", 0, 6, "x"), ("AGENT", 5.85, 8, "y")])
    assert conversation_metrics(call)["agent_interruptions"] == 0


def test_silence_and_hold_split():
    call = make_call([("AGENT", 0, 2, "a"), ("CUSTOMER", 7, 9, "b"),   # 5s silence
                      ("AGENT", 49, 50, "c")])                         # 40s hold
    m = conversation_metrics(call)
    assert m["silence_events"] == 1 and m["longest_silence_s"] == 5.0
    assert m["hold_events"] == 1 and m["hold_total_s"] == 40.0


def test_interruption_count_matches_generator(synth_calls):
    from callqa.scorecard import OfflineScorer
    s = OfflineScorer()
    ok = sum(s.score(c)["metrics"]["agent_interruptions"] == c.ground_truth["agent_interruptions"] for c in synth_calls)
    assert ok / len(synth_calls) >= 0.95
