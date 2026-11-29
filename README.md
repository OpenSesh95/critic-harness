# critic-harness

A separate, structured, after-the-fact evaluation seat for
finished runs — the evaluator is never the actor.

- **Facts are computed, not narrated** (`critic/aggregate.py`):
  counts, tokens, cost, failures, and the run's watermark are
  mechanically aggregated from its observations.
- **Judgment is schema-bound** (`critic/judge.py`): the judge
  (any callable — a panel seat, a model lane) returns a dict
  that must match the schema exactly; off-schema output and a
  missing verdict refuse at the boundary. The judgment travels
  in the report beside the facts, never instead of them.
- **Reports are versioned and self-verifying**
  (`critic/report.py`): append-only, content-hashed; a later
  evaluation is the next version, never an edit.
- **The Finalizer is watermark-idempotent**
  (`critic/finalizer.py`): a new report is produced only when
  the run advanced past the last report's watermark, so
  double-triggering and crash recovery converge on one report
  per advancement.
- **The Verifier is a verdict-concluding seat**
  (`critic/verifier.py`): inspect-only by construction (it
  receives read callables, no write handle), a persisted
  PENDING → INSPECTING → CONCLUDED state machine, and a
  concluded verdict is final.

Pattern source: Amplio's Critic + Verifier (see
PROVENANCE.md). Item 10's memory runs are scored by this
harness.
