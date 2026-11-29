"""Proofs for the Critic + Verifier patterns (shortlist item 9)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from critic.aggregate import aggregate_facts
from critic.finalizer import Finalizer
from critic.judge import validate_judgment, JudgmentError
from critic.report import ReportStore
from critic.verifier import Verifier, VerifierError

OBS = [
    {"state": "started", "purpose": "build", "ts": "2026-11-29T10:00:00Z", "task": "a"},
    {"state": "completed", "purpose": "build", "ts": "2026-11-29T10:05:00Z", "task": "a",
     "tokens_in": 100, "tokens_out": 50, "cost_amount": 0.01},
    {"state": "failed", "purpose": "ops", "ts": "2026-11-29T10:06:00Z", "task": "b"},
]


def judge_ok(facts):
    return {"summary": "ran", "achievements": ["a done"], "failures": ["b failed"],
            "verdict": "pass_with_findings"}


def test_facts_are_computed():
    f = aggregate_facts(OBS)
    assert f["observations"] == 3 and f["tokens_in"] == 100 and f["tokens_out"] == 50
    assert f["failures"] == 1 and f["failure_tasks"] == ["b"]
    assert f["watermark"] == "2026-11-29T10:06:00Z" and f["cost_amount"] == 0.01


def test_judgment_is_schema_bound():
    validate_judgment(judge_ok(None))
    with pytest.raises(JudgmentError):
        validate_judgment({**judge_ok(None), "score": 9})  # off-schema key refuses
    with pytest.raises(JudgmentError):
        validate_judgment({"summary": "x", "achievements": [], "failures": []})  # no verdict


def test_finalizer_is_watermark_idempotent(tmp_path):
    fin = Finalizer(ReportStore(tmp_path))
    r1, created = fin.finalize("run-1", OBS, judge_ok)
    assert created and r1["version"] == 1 and ReportStore.verify(r1)
    r2, created = fin.finalize("run-1", OBS, judge_ok)  # double-trigger
    assert not created and r2["version"] == 1
    advanced = OBS + [{"state": "completed", "purpose": "ops", "ts": "2026-11-29T10:09:00Z", "task": "b"}]
    r3, created = fin.finalize("run-1", advanced, judge_ok)
    assert created and r3["version"] == 2


def test_verifier_concludes_only_after_inspecting(tmp_path):
    v = Verifier(tmp_path, "run-1")
    with pytest.raises(VerifierError):
        v.conclude("pass", criterion="tests green")
    v.inspect(lambda: "proof: suite output line 12")
    out = v.conclude("pass", criterion="tests green")
    assert out["state"] == "concluded" and out["verdict"]["evidence"]
    with pytest.raises(VerifierError):
        v.conclude("fail", criterion="tests green")  # a concluded verdict is final
