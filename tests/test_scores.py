"""Proofs for typed scores (shortlist item 14)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from critic.scores import ScoreConfigs, ScoreError, ScoreStore


@pytest.fixture()
def store(tmp_path):
    cfg = ScoreConfigs()
    cfg.register("accuracy", "numeric", min_=0.0, max_=1.0)
    cfg.register("passed", "boolean")
    cfg.register("verdict", "categorical", categories=["pass", "findings", "fail"])
    return ScoreStore(tmp_path, cfg)


def test_typed_validation(store):
    store.score(item_id="i1", run_id="r1", trace_id="t1", name="accuracy", value=0.9, source="critic")
    with pytest.raises(ScoreError):
        store.score(item_id="i1", run_id="r1", trace_id="t1", name="accuracy", value=1.4, source="critic")
    with pytest.raises(ScoreError):
        store.score(item_id="i1", run_id="r1", trace_id="t1", name="passed", value="yes", source="critic")
    with pytest.raises(ScoreError):
        store.score(item_id="i1", run_id="r1", trace_id="t1", name="verdict", value="meh", source="critic")
    with pytest.raises(ScoreError):
        store.score(item_id="i1", run_id="r1", trace_id="t1", name="unconfigured", value=1, source="critic")


def test_linkage_queries(store):
    store.score(item_id="i1", run_id="r1", trace_id="t1", name="passed", value=True, source="verifier")
    store.score(item_id="i1", run_id="r2", trace_id="t2", name="passed", value=False, source="verifier")
    store.score(item_id="i2", run_id="r1", trace_id="t3", name="passed", value=True, source="verifier")
    assert len(store.scores_for_item("i1")) == 2
    assert len(store.scores_for_run("r1")) == 2
    row = store.scores_for_item("i2")[0]
    assert (row["run_id"], row["trace_id"]) == ("r1", "t3")  # the full chain on the row


def test_gold_is_curation_only(store):
    with pytest.raises(ScoreError):
        store.add_gold(item_id="i1", run_id="r1", trace_id="t1", expected={}, curated_by="")
    entry = store.add_gold(item_id="i1", run_id="r1", trace_id="t1",
                           expected={"verdict": "pass"}, curated_by="operator")
    assert entry["curated_by"] == "operator" and len(store.gold()) == 1
    import critic.scores as m
    public = [n for n in dir(m.ScoreStore) if not n.startswith("_")]
    assert not any("harvest" in n or "import" in n or "collect" in n for n in public), public
