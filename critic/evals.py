"""Evaluation harness — ADK's eval stack mined to its
schema (teardown C §1e) under the Critic's discipline
(shortlist item 13).

The takeable parts: an EvalSet is DATA (cases with inputs,
expected properties, and criteria bound to metrics BY
NAME AND VERSION) · a metric registry (metrics are
declared, versioned callables — re-registering a name at
the same version refuses; a case pins name@version, so a
metric's meaning cannot drift under a recorded run) ·
multi-run aggregation (a case runs N times; the record
carries per-metric mean/min/max, computed mechanically).

The subject under evaluation is an injected callable —
this module holds no model call, like the rest of the
harness. The run record is facts; judgment over it is the
Critic's job, through the same report shape.
"""
from __future__ import annotations

import statistics
import time


class EvalError(ValueError):
    pass


# -- built-in metrics: fn(case, output) -> float in [0, 1] ------
def _exact_match(case: dict, output: dict) -> float:
    return 1.0 if output.get("response") == case["expected"].get("response") else 0.0


def _contains(case: dict, output: dict) -> float:
    needles = case["expected"].get("contains", [])
    text = output.get("response", "")
    if not needles:
        return 1.0
    return sum(1 for n in needles if n in text) / len(needles)


def _trajectory_match(case: dict, output: dict) -> float:
    expected = case["expected"].get("trajectory", [])
    actual = output.get("trajectory", [])
    if not expected:
        return 1.0
    return 1.0 if list(actual) == list(expected) else 0.0


class MetricRegistry:
    def __init__(self, with_builtins: bool = True):
        self._metrics: dict[tuple[str, str], object] = {}
        if with_builtins:
            self.register("exact_match", "1", _exact_match)
            self.register("contains", "1", _contains)
            self.register("trajectory_match", "1", _trajectory_match)

    def register(self, name: str, version: str, fn) -> None:
        key = (name, str(version))
        if key in self._metrics:
            raise EvalError(
                f"metric {name}@{version} is already registered — a metric's "
                "meaning is pinned by its version; register a new version instead")
        self._metrics[key] = fn

    def get(self, ref: str):
        if "@" not in ref:
            raise EvalError(f"metric reference {ref!r} must pin a version (name@version)")
        name, version = ref.rsplit("@", 1)
        fn = self._metrics.get((name, version))
        if fn is None:
            raise EvalError(f"no metric registered as {ref!r}")
        return fn


def run_eval(eval_set: dict, subject, registry: MetricRegistry, *, runs: int = 1) -> dict:
    """Run an EvalSet against subject(input) -> {response, trajectory}.

    eval_set: {id, cases: [{id, input, expected, criteria: [metric refs]}]}
    Returns the run record: per-case per-metric scores per
    run, plus aggregates (mean/min/max across runs).
    """
    if runs < 1:
        raise EvalError("runs must be >= 1")
    # Resolve EVERY case's criteria before the loop: an
    # unregistered ref anywhere in the set refuses the run
    # before ANY subject call — not merely before its own
    # case. (Gate finding, 2026-11-29: per-case resolution
    # let case 1 run before case 2's bad ref refused.)
    resolved = []
    for case in eval_set.get("cases", []):
        criteria = case.get("criteria", [])
        resolved.append((case, {ref: registry.get(ref) for ref in criteria}))
    case_records = []
    for case, fns in resolved:
        criteria = case.get("criteria", [])
        per_metric: dict[str, list[float]] = {ref: [] for ref in criteria}
        for _ in range(runs):
            output = subject(case["input"])
            for ref, fn in fns.items():
                per_metric[ref].append(float(fn(case, output)))
        aggregates = {}
        for ref, values in per_metric.items():
            aggregates[ref] = {
                "mean": statistics.fmean(values),
                "min": min(values), "max": max(values), "runs": len(values),
            }
        case_records.append({"case_id": case["id"], "scores": per_metric,
                             "aggregates": aggregates})
    metric_names = sorted({ref for c in case_records for ref in c["aggregates"]})
    set_aggregates = {}
    for ref in metric_names:
        means = [c["aggregates"][ref]["mean"] for c in case_records if ref in c["aggregates"]]
        set_aggregates[ref] = {"mean_of_means": statistics.fmean(means), "cases": len(means)}
    return {"eval_set": eval_set.get("id"), "runs": runs, "ts": time.time(),
            "cases": case_records, "aggregates": set_aggregates}
