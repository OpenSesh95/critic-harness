"""Proofs for the evaluation harness (shortlist item 13)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from critic.evals import EvalError, MetricRegistry, run_eval

EVAL_SET = {
    "id": "greeting-v1",
    "cases": [
        {"id": "c1", "input": "say hi",
         "expected": {"response": "hi", "trajectory": ["greet"]},
         "criteria": ["exact_match@1", "trajectory_match@1"]},
        {"id": "c2", "input": "say hello world",
         "expected": {"contains": ["hello", "world"]},
         "criteria": ["contains@1"]},
    ],
}


def subject(inp):
    return {"say hi": {"response": "hi", "trajectory": ["greet"]},
            "say hello world": {"response": "hello there", "trajectory": []}}[inp]


def test_run_scores_and_aggregates():
    rec = run_eval(EVAL_SET, subject, MetricRegistry(), runs=2)
    c1 = rec["cases"][0]
    assert c1["aggregates"]["exact_match@1"]["mean"] == 1.0
    assert c1["aggregates"]["trajectory_match@1"]["mean"] == 1.0
    c2 = rec["cases"][1]
    assert c2["aggregates"]["contains@1"]["mean"] == 0.5  # 'hello' yes, 'world' no
    assert rec["aggregates"]["contains@1"]["cases"] == 1


def test_metric_version_pinning():
    reg = MetricRegistry()
    with pytest.raises(EvalError):
        reg.register("exact_match", "1", lambda c, o: 0.0)   # same name+version
    reg.register("exact_match", "2", lambda c, o: 0.0)       # a new version is fine
    with pytest.raises(EvalError):
        reg.get("exact_match")                               # unpinned reference
    with pytest.raises(EvalError):
        reg.get("nope@1")


def test_unregistered_criterion_refuses_before_running():
    bad = {"id": "x", "cases": [{"id": "c", "input": "i", "expected": {},
                                 "criteria": ["ghost@1"]}]}
    with pytest.raises(EvalError):
        run_eval(bad, subject, MetricRegistry())


def test_a_bad_ref_in_case_two_refuses_before_any_subject_call():
    calls = []

    def counting_subject(inp):
        calls.append(inp)
        return {"response": "hi", "trajectory": ["greet"]}

    bad_second = {"id": "x", "cases": [
        {"id": "c1", "input": "say hi",
         "expected": {"response": "hi"}, "criteria": ["exact_match@1"]},
        {"id": "c2", "input": "anything",
         "expected": {}, "criteria": ["ghost@1"]},
    ]}
    with pytest.raises(EvalError):
        run_eval(bad_second, counting_subject, MetricRegistry())
    assert calls == []  # the subject was NEVER called — the refusal precedes the loop
