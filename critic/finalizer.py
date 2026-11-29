"""The Finalizer — watermark-idempotent report production.

Fires when a run concludes or on operator demand. The rule
(Amplio's, adopted): a new report is produced ONLY if the run
advanced past the last report's watermark. Double-triggering,
crash recovery, and replays therefore converge on exactly one
report per advancement — "score this run once per advancement"
is a property of the machinery, not of operator care.
"""
from __future__ import annotations

from .aggregate import aggregate_facts
from .judge import validate_judgment
from .report import ReportStore


class Finalizer:
    def __init__(self, store: ReportStore):
        self.store = store

    def finalize(self, run_id: str, observations: list[dict], judge_fn) -> tuple[dict, bool]:
        """Return (report, created). judge_fn(facts) -> judgment dict.

        created=False means the run had not advanced past the
        last report's watermark and the existing report stands.
        """
        facts = aggregate_facts(observations)
        latest = self.store.latest(run_id)
        if latest is not None and latest.get("watermark") == facts["watermark"]:
            return latest, False
        judgment = validate_judgment(judge_fn(facts))
        return self.store.append(run_id, facts, judgment), True
