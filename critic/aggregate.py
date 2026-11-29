"""Mechanical aggregation — the Critic's factual half.

Pure functions over a run's observations (bus-shaped event dicts:
state · purpose · tokens_in · tokens_out · cost_amount · ts ·
delta). Facts are COMPUTED here, never narrated: the judgment
half (judge.py) receives these numbers and may interpret them,
but may not restate different ones — the report binds the two
halves together and the facts are the half that cannot drift.
"""
from __future__ import annotations

from collections import Counter


def aggregate_facts(observations: list[dict]) -> dict:
    """Compute the factual record of a run from its observations."""
    states = Counter(o.get("state", "note") for o in observations)
    purposes = Counter(o.get("purpose", "ops") for o in observations)
    tokens_in = sum(o.get("tokens_in") or 0 for o in observations)
    tokens_out = sum(o.get("tokens_out") or 0 for o in observations)
    cost = sum(o.get("cost_amount") or 0.0 for o in observations)
    failures = [o for o in observations if o.get("state") == "failed"]
    stamps = sorted(o["ts"] for o in observations if o.get("ts"))
    return {
        "observations": len(observations),
        "states": dict(states),
        "purposes": dict(purposes),
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "cost_amount": round(cost, 6),
        "failures": len(failures),
        "failure_tasks": sorted({o.get("task", "") for o in failures}),
        "first_ts": stamps[0] if stamps else None,
        "last_ts": stamps[-1] if stamps else None,
        # The watermark: the run's advancement point. A finalizer
        # produces a new report only when this moves.
        "watermark": stamps[-1] if stamps else None,
    }
